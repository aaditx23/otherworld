"""Growing: what life does to someone's nature, slowly and always for a reason.

Every two weeks the character's recent life is weighed. What happened pushes, their core pulls back, so a
single day changes next to nothing and months of the same do. The core itself follows only over years.
No one person can push further than they matter: being loved by one friend warms the friendship, not
the whole character. That takes many people, or a very long time.
"""

import json
import math

from body.diary.record import add_event
from body.heart.makeup import how_close
from body.heart.nature import add_part, as_now, deep_things
from body.looks.own import SELF, has_looks
from body.looks.words import how_it_changed
from body.outside.clock import DAY

LOOK_BACK_EVERY = 14 * DAY
PUSH, PULL_BACK, CORE_FOLLOWS = 0.02, 0.08, 0.01      # pushed as hard as possible, a level settles 0.25 from the core
PACE = {"values": 0.5, "taste": 3}
WORTH_NOTING = 0.05
NOTED_LATER = {"taste": 0.18, "body": 0.1}        # a taste comes and goes a little all the time
BOTH_WAYS = ("likes", "taste", "body")      # these go from -1 to 1
AT_EASE = {"finished": 0.1, "kindness": 0.08, "gave_up": -0.2, "let_down": -0.15}      # in their own skin
HABIT, REGRET = 0.6, 1.5      # acting on a side feeds it, unless it weighs on them enough
CONTENT = {"finished": {"conscientiousness": 0.5, "neuroticism": -0.3, "confidence": 0.6},
           "gave_up": {"conscientiousness": -0.4, "neuroticism": 0.3, "openness": -0.15, "confidence": -0.6},
           "learned": {"openness": 0.35, "confidence": 0.2},
           "kindness": {"agreeableness": 0.5, "extraversion": 0.3, "neuroticism": -0.2},
           "listened": {"agreeableness": 0.05, "extraversion": 0.1},
           "let_down": {"agreeableness": -0.5, "extraversion": -0.3, "neuroticism": 0.4},
           "gone_quiet": {"neuroticism": 0.4},
           "came_back": {"neuroticism": -0.2}}
BECAME = {"openness": ("more open to new things", "more attached to the familiar"),
          "conscientiousness": ("better at seeing things through", "quicker to let things slide"),
          "extraversion": ("more at ease among people", "more withdrawn"),
          "agreeableness": ("warmer towards people", "harder towards people"),
          "neuroticism": ("more easily shaken", "steadier"),
          "confidence": ("surer of what {they} can do", "less sure of what {they} can do")}


def grow(db, world, profile, now):
    """Called after each night. Updates the profile in place, so the new day is lived with it."""
    last = db.execute("SELECT max(minute) AS minute, max(seen_event) AS seen FROM nature").fetchone()
    if last["minute"] is None or now - last["minute"] < LOOK_BACK_EVERY:
        return
    pushes, newest = what_pushed(db, profile, last["seen"]), db.execute("SELECT max(id) FROM event").fetchone()[0]
    known = {(r["part"], r["name"]) for r in db.execute("SELECT part, name FROM nature")}
    for part, name in sorted(set(pushes) - known):        # a new taste
        add_part(db, part, name, profile["sides"][name] if part == "sides" else 0.0, now, newest)
    for row in db.execute("SELECT * FROM nature ORDER BY part, name").fetchall():
        part, name, reasons = row["part"], row["name"], pushes.get((row["part"], row["name"]), [])
        speed, wide = PACE.get(part, 1), 2 if part in BOTH_WAYS else 1
        push = math.tanh(sum(amount for amount, _, _ in reasons))
        level = row["level"] + speed * (wide * PUSH * push - PULL_BACK * (row["level"] - row["core"]))
        level = min(1.0, max(-1.0 if part in BOTH_WAYS and name not in SELF else 0.0, level))
        core = row["core"] + speed * CORE_FOLLOWS * (level - row["core"])
        noted = row["noted"]
        if reasons:
            reasons.sort(key=lambda r: (-abs(r[0]), r[2]))
            db.execute("INSERT INTO growth (person_id, minute, part, name, change, level, why, sources) VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
                       (now, part, name, level - row["level"], level, reasons[0][1], json.dumps([r[2] for r in reasons[:5]])))
        if abs(level - noted) >= NOTED_LATER.get(part, WORTH_NOTING):
            note_change(db, world, profile, now, row, level)
            noted = level
        db.execute("UPDATE nature SET level = ?, core = ?, noted = ?, minute = ?, seen_event = ? WHERE part = ? AND name = ?",
                   (level, core, noted, now, newest, part, name))
    as_now(db, profile)


def what_pushed(db, profile, seen):
    """Everything since the last look that could leave a trace: {(part, name): [(how much, why, event)]}."""
    alone, shared = {}, {}
    for event in db.execute("SELECT * FROM event WHERE id > ? AND (data LIKE '%\"mark\"%' OR data LIKE '%\"leaves\"%' OR kind = 'moment') ORDER BY id", (seen,)).fetchall():
        data, effects = json.loads(event["data"]), {}
        mark, person = data.get("mark"), data.get("with")
        for name, amount in CONTENT.get(mark, {}).items():
            effects["self" if name == "confidence" else "traits", name] = amount
        for want, amount in data.get("wants", {}).items():          # what works out comes to matter more
            effects["wants", want] = amount if mark == "finished" else -0.5 * amount
        for name, deep in deep_things(profile):
            way = (mark in deep.get("touched_by", ())) - (mark in deep.get("eased_by", ()))
            if way:
                effects["fears" if name in profile.get("fears", {}) else "values", name] = 0.5 * way
        if event["kind"] == "moment" and "news" in data:            # a good moment rubs off on what led to it
            doing = json.loads(db.execute("SELECT data FROM event WHERE id = ?", (event["cause_id"],)).fetchone()[0])["option"].split(":")[0]
            if doing not in ("sleep", "nap", "eat_at_home", "sit"):
                effects["likes", doing] = (1.5 if data["news"]["good"] else -1.5) * data["news"]["weight"]
        for part, names in data.get("leaves", {}).items():         # what it did to how they see themselves, or to their taste
            effects |= {(part, name): amount for name, amount in names.items()}
        if has_looks(profile) and mark in AT_EASE:
            effects["body", "at_ease"] = AT_EASE[mark]
        for name, side in profile["makeup"]["sides"].items():       # what life does to their good and bad sides
            if mark in side.get("grows", {}):
                effects["sides", name] = side["grows"][mark]
        for name, amount in what_it_feeds(db, profile, event["id"], data):       # and what they do to them themselves
            alone.setdefault(("sides", name), []).append((amount, event["text"], event["id"]))
        for key, amount in effects.items():
            group = shared.setdefault((key, person), []) if person else alone.setdefault(key, [])
            group.append((amount, event["text"], event["id"]))
    for (key, person), reasons in shared.items():                   # nobody pushes further than they matter
        total, most = sum(r[0] for r in reasons), 0.08 + 0.15 * how_close(db, person)
        share = most * math.tanh(total / most) / total if total else 0
        alone.setdefault(key, []).extend((amount * share, text, event) for amount, text, event in reasons)
    return alone


def what_it_feeds(db, profile, event, data):
    """Doing what they always do keeps someone as they are. Acting unlike themselves is what moves them, and regret moves them back."""
    side = profile["makeup"]["sides"].get(data.get("acts_on"))
    if not side:
        return
    sorry = not side["good"] and db.execute("SELECT 1 FROM feeling WHERE event_id = ? AND name IN ('guilty', 'ashamed')", (event,)).fetchone()
    regret, levels = REGRET * data["weight"] if sorry else 0, profile["sides"]
    yield data["acts_on"], HABIT * (1 - levels[data["acts_on"]]) - regret
    if side.get("against") in profile["makeup"]["sides"]:
        yield side["against"], 0.5 * (regret - HABIT * levels[side["against"]])


def note_change(db, world, profile, now, row, level):
    """A change big enough that others could notice."""
    part, name, more = row["part"], row["name"], level > row["noted"]
    if name in BECAME and part in ("traits", "self"):
        text = "has slowly become " + BECAME[name][0 if more else 1].format(they=world.get("pronouns", {}).get("they", "they"))
    elif part in ("taste", "body"):
        text = how_it_changed(world, profile, part, name, more)
    else:
        what = (profile["makeup"]["sides"].get(name, {}).get("text", name) if part == "sides" else profile[part][name]["text"] if part in ("values", "fears") else world["wants"][name]["text"].format(
            their=world.get("pronouns", {}).get("their", "their")) if part == "wants" else world["actions"].get(name.split(":")[0], {}).get("text", name).format(person="people", what="something"))
        text = {"likes": "enjoys this {} than before: ", "fears": "this fear has grown {}: ", "sides": "this side has grown {}: "}.get(part, "this matters {} than before: ").format(
            ("stronger" if more else "weaker") if part in ("fears", "sides") else "more" if more else "less") + what
    way = ">" if more else "<"
    reasons = [r[0] for r in db.execute(f"SELECT why FROM growth WHERE part = ? AND name = ? AND change {way} 0 GROUP BY why"
                                        " ORDER BY max(abs(change)) DESC, max(id) DESC LIMIT 3", (part, name))]
    add_event(db, now, "growth", text, {"because": f"it went from {row['noted']:.0%} to {level:.0%}, and began life at {row['start']:.0%}. "
              + ("Behind it: " + "; ".join(reasons) if reasons else "Nothing kept it up, so it is settling back")})
