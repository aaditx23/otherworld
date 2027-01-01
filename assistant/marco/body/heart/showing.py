"""What someone lets others see of what they feel, and what they keep to themselves.

What is shown is its own choice, made for each feeling and each person. Hiding a feeling does not make it
go away: it lasts a little longer, and it can slip out. Saying it takes some of the weight off.
"""

import json

from body.brain.choose import pick
from body.diary.record import add_event, pack
from body.heart.feelings import reshape
from body.heart.makeup import inner_state, lean
from body.heart.nature import pulls
from body.heart.sides import acted_on
from body.outside.chance import draw
from body.outside.clock import DAY

WORTH_SHOWING = 0.15              # weaker than this, nobody would notice anyway
WORTH_ASKING = 0.07               # unless they are asked
HIDDEN = 0.3                      # showing less than this is hiding it
LINGERS = 1.2                     # how much longer something hidden lasts
FOND_WORDS = 21 * DAY             # said too often, they wear out
WHITE_LIE = 0.25                  # how much "I'm fine" matters, when someone really asked
NEAR = 12


def shown_to(db, person):
    """What this person has been shown of each feeling so far: {feeling: (how much, which way)}."""
    return {r["feeling_id"]: (r["shows"], r["way"]) for r in db.execute(
        "SELECT * FROM shown WHERE person = ? AND feeling_id IN (SELECT id FROM feeling WHERE gone_at > (SELECT minute FROM world)) ORDER BY id", (person,))}


def upset_you_can_see(db, feelings):
    shown = shown_to(db, "you")
    return sum(f["now"] * f["against"] * shown.get(f["id"], (1,))[0] for f in feelings if f["about"] == "you")


def kept_inside(db, feelings):
    """How much is felt that nobody has been told about."""
    best = dict(db.execute("SELECT feeling_id, max(shows) FROM shown GROUP BY feeling_id").fetchall()) if feelings else {}
    return min(1.0, sum(f["now"] for f in feelings if f["pleasant"] < 0 and best.get(f["id"], 1) < HIDDEN))


def what_there_is_to_show(db, profile, feelings, now, person, again=False):
    """The strongest feeling this person has not been shown yet. `again` also counts what was hidden from them, or only half told."""
    shown, possible = shown_to(db, person), []
    for f in feelings:
        kind = profile["makeup"]["feelings"].get(f["name"], {})
        if "says" not in kind or f["now"] < (WORTH_ASKING if again else WORTH_SHOWING) or shown.get(f["id"], (-1,))[0] >= (1 if again else 0):
            continue
        own = f["about"] == person
        if (f["pleasant"] > 0) != (kind["says"] == "fond") or (kind["says"] == "fond" and not own):
            continue
        if own and f["name"] in ("guilty", "ashamed", "angry", "bitter", "frustrated", "worried"):
            continue                                      # that is for saying sorry, for losing their temper, or for asking
        if db.execute("SELECT 1 FROM event e LEFT JOIN news n ON n.event_id = e.id WHERE e.id = ? AND (e.kind = 'face' OR (? = 'you' AND n.told_at IS NOT NULL))",
                      (f["event_id"], person)).fetchone():
            continue                                      # already told as news
        if own and f["pleasant"] > 0 and db.execute("SELECT 1 FROM shown s JOIN feeling f ON f.id = s.feeling_id WHERE s.person = ? AND f.pleasant > 0 AND s.minute > ?",
                                                    (person, now - FOND_WORDS)).fetchone():
            continue
        possible.append(f)
    return max(possible, key=lambda f: (f["now"], f["id"]), default=None)


def show_or_hide(db, seed, profile, us, state, now, person, closeness, cause=None, asked=0, feelings=None):
    """Decide what this person gets to see of the strongest thing inside. None if there is nothing to show."""
    feelings = us["feelings"] if feelings is None else feelings
    f = what_there_is_to_show(db, profile, feelings, now, person, again=asked == 1)
    if not f:
        return None
    kind = profile["makeup"]["feelings"][f["name"]]
    levels = inner_state(db, profile, us, state, now, person) | {
        "private": kind.get("private", 0), "about_them": f["about"] == person, "asked": asked, f"of_{f['name']}": 1}
    if person != "you":
        levels["trust"] = closeness - 0.5                 # the trust that is kept track of is about you
    options = []
    for name, way in sorted(profile["makeup"]["showing"].items()):
        if f["pleasant"] > 0 and not way.get("good"):
            continue
        crossed, deep = pulls(profile, name)
        if crossed:
            options.append({"option": name, "blocked": crossed})
            continue
        parts = {"usual": 10 * way.get("usual", 0)} | {source: 10 * lean({source: weight}, levels) for source, weight in way.get("leans", {}).items()}
        parts = {k: round(v, 2) for k, v in (parts | deep).items() if abs(v) >= 0.05}
        options.append({"option": name, "parts": parts, "score": round(sum(parts.values()), 2)})
    if not any("score" in o for o in options):
        return None
    name = pick(seed, now, options, NEAR, f"shows {person}")["option"]
    way = profile["makeup"]["showing"][name]
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps({"inner": {f["name"]: f["now"], "closeness": closeness}}), pack(options), name)).lastrowid
    lied = acted_on(profile, "deceit", WHITE_LIE, person, closeness) if asked == 1 and way["shows"] == 0 and f["pleasant"] < 0 else {}
    event = add_event(db, now, "face", f"feels {f['name'].replace('_', ' ')}, and {way['text'].format(person=person)}", lied, decision, cause)
    for same in feelings:
        if (same["name"], same["about"]) == (f["name"], f["about"]):      # all of it gets the same face
            mark_shown(db, same, now, person, name, way["shows"], event)
            if same["pleasant"] < 0:
                reshape(db, same, now, keep=way.get("eases", 1), slower=LINGERS if way["shows"] < HIDDEN else 1)
    return {"way": name, "shows": way["shows"], "feeling": f, "event": event, "says": "low" if kind["says"] == "hurt" and f["about"] != person else kind["says"]}


def mark_shown(db, feeling, now, person, way, shows, event):
    db.execute("INSERT INTO shown (feeling_id, person, minute, way, shows, event_id) VALUES (?, ?, ?, ?, ?, ?)",
               (feeling["id"], person, now, way, shows, event))


def let_slip(db, seed, profile, now, feelings, person, cause=None, notices=1):
    """Something hidden shows after all. At most one chance a day. Returns the event, or None."""
    shown = shown_to(db, person)
    hidden = [f for f in feelings if f["pleasant"] < 0 and f["now"] >= WORTH_SHOWING and shown.get(f["id"], (1,))[0] < HIDDEN]
    if not hidden:
        return None
    worst = max(hidden, key=lambda f: (f["now"], f["id"]))
    chance = worst["now"] * (0.2 + 0.6 * profile["traits"]["neuroticism"]) * (1.2 - profile["sides"].get("deceit", 0)) * notices
    if draw(seed, now // DAY, person, worst["id"], "slips") >= chance:
        return None
    event = add_event(db, now, "face", f"lets slip to {person} that something is wrong", {"because": f"still {worst['name']}, and hiding it: {worst['why']}"}, cause_id=cause)
    for f in hidden:
        if (f["name"], f["about"]) == (worst["name"], worst["about"]):
            mark_shown(db, f, now, person, "slip", 0.5, event)
    return event
