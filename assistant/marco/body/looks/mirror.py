"""Seeing oneself. The mirror shows what is there; what they make of it is up to them and the day."""

from body.brain.choose import pick
from body.diary.record import add_event
from body.heart.meaning import take
from body.looks import figure, wardrobe
from body.looks.own import SELF, body_of
from body.outside.chance import draw
from body.outside.clock import DAY

CATCHES = 0.22                    # how strongly something has to strike them before it stays with them
NEAR = 6


def seen_today(db, seed, world, profile, state, now, feelings=(), mood=0):
    """Every part of the body as they see it now: what it looks like, what is different, and how they like it today."""
    found = figure.signals(db, seed, world, profile, state, now, feelings)
    changes, marks, seen = figure.showing_today(profile, found), figure.marks_now(db), {}
    for name, part in body_of(profile).items():
        today = changes.get(name, [])
        likes = profile["body"].get(name, 0) + sum(c["likes"] for c in today)
        sees = likes + 0.2 * mood + 0.3 * (profile["body"]["at_ease"] - 0.5)          # the same face, on a better or worse day
        seen[name] = {**part, "likes_it": profile["body"].get(name, 0), "sees": max(-1.0, min(1.0, sees)), "today": [c["text"] for c in today],
                      "marks": [m for m in marks if m["part"] == name]}
    return seen


def look(db, seed, world, profile, us, state, now, cause=None):
    """After getting dressed. Mostly a glance; now and then something in it stays with them."""
    cares = profile["body"]["cares"]
    if draw(seed, now, "looks in the mirror") > 0.1 + 0.7 * cares:
        return
    outfit, options = wardrobe.wearing(db, profile), []
    for name, part in seen_today(db, seed, world, profile, state, now, us["feelings"], us["mood"]).items():
        new = any(now - m["minute"] < 4 * DAY and m["kind"] != "scar" for m in part["marks"]) or bool(part["today"])
        strikes = abs(part["sees"]) * (1 if part["sees"] > 0 else 1.5) * (0.4 + part.get("seen", 0.3)) + 0.15 * new
        options.append({"option": name, "score": round(20 * strikes, 2), "part": part, "strikes": abs(part["sees"])})
    caught = pick(seed, now, options, NEAR, "what catches the eye")
    part, name = caught["part"], caught["option"]
    lately = db.execute("SELECT 1 FROM event WHERE kind = 'mirror' AND data LIKE ? AND minute > ?", (f'%"part": "{name}"%', now - 35 * DAY)).fetchone()
    if caught["strikes"] < CATCHES or lately or draw(seed, now, "stays with them") > 0.25 + 0.5 * cares:
        return
    good = part["sees"] > 0
    what = f"{part['called']}: {part['looks']}" + "".join(f", {t}" for t in part["today"])
    event = add_event(db, now, "mirror", f"looks in the mirror, and {'likes' if good else 'does not like'} what is there: {part['called']}",
                      {"part": name, "because": f"{what}. {described(part, outfit)}, and {mood_in_words(us['mood'])}"}, cause_id=cause)
    meaning = take(db, seed, profile, us, state, now, "liked_mirror" if good else "disliked_mirror", 0.2 + 0.35 * cares * caught["strikes"],
                   f"saw {part['called']} in the mirror", event)
    sinks_in(db, now, meaning, {name: 1}, f"{part['called']} in the mirror", event)


def described(part, outfit):
    feels = "always liked" if part["likes_it"] > 0.25 else "never much liked" if part["likes_it"] < -0.25 else "no strong opinion about"
    return f"It is something {feels}" + (f", with {wardrobe.named(outfit['pieces'])} on" if outfit and outfit["pieces"] else "")


def mood_in_words(mood):
    return "a good day to look" if mood > 0.25 else "a bad day to look" if mood < -0.25 else "an ordinary day"


def sinks_in(db, now, meaning, parts, what, cause, **more):
    """Some ways of taking it change how they see themselves. Slowly: see brain/growth.py."""
    if meaning.get("sinks_in") or more:
        amount = meaning.get("sinks_in", 0)
        add_event(db, now, "mirror", f"takes it this way: {meaning['text']}", {"because": f"it was about {what}",
                  "leaves": {"body": {**{name: amount * share for name, share in parts.items()}, "at_ease": 0.3 * amount}}, **more}, cause_id=cause)


def in_words(liking):
    return next(word for limit, word in ((-0.5, "hates it"), (-0.2, "does not like it"), (0.2, ""), (0.5, "likes it"), (9, "loves it")) if liking <= limit)


def whole_body(profile):
    return [name for name in profile["body"] if name not in SELF]
