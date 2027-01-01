"""One feeling leading to another, or several mixing into something new. Mostly, nothing follows.

Every possible follow-up has one fixed roll of the dice. Whether that is enough depends on how strong the
feeling is, who they are, and the state they are in: the same anger passes on a good day and turns
into something else at the end of a bad one.
"""

from body.diary.record import add_event
from body.heart.feelings import feel, reset
from body.heart.makeup import how_close, inner_state, lean
from body.heart.showing import kept_inside
from body.outside.chance import draw
from body.outside.clock import DAY

STRONG_ENOUGH = 0.15
WEARS_OUT = 3                     # even brooding gets old: how often one thing is gone over, and for how long
BROODS_FOR = 14 * DAY
MATTERS = 0.45                    # how close someone has to be for "close = true"


def mull(db, seed, profile, us, state, now, alone):
    """After each thing done. Being alone with it gives a feeling more room than being with people."""
    strong = [f for f in us["feelings"] if f["now"] >= STRONG_ENOUGH and f["minute"] <= now]
    if not strong:
        return
    levels = inner_state(db, profile, us, state, now) | {"hiding": kept_inside(db, us["feelings"])}
    for name, link in sorted(profile["makeup"]["stirs"].items()):
        for sources in who_could(strong, link["from"]):
            first, newest = sources[0], max(f["id"] for f in sources)
            if link.get("close") and not (first["about"] and how_close(db, first["about"]) >= MATTERS):
                continue
            weakest, depth = min(f["now"] for f in sources), max(f["depth"] for f in sources) + 1
            chance = (link["chance"] * min(3, max(0, 1 + lean(link.get("leans", {}), levels))) * min(1, 2 * weakest)
                      * (1.3 if alone else 0.7) * 0.6 ** (depth - 1))
            if draw(seed, "stirs", newest, name) < chance and not already(db, us, link["to"], name, newest, first, weakest * link["share"]):
                follow(db, profile, now, name, link, sources, newest, weakest, depth)
                return                                    # one thing at a time
    dwell(db, seed, profile, strong, now, alone)


def who_could(strong, names):
    """The feelings a link could start from: each one alone, or the strongest of each for a mixture."""
    if len(names) == 1:
        return [[f] for f in strong if f["name"] == names[0]]
    groups = [[f for f in strong if f["name"] == name] for name in names]
    return [[max(group, key=lambda f: (f["now"], f["id"])) for group in groups]] if all(groups) else []


def already(db, us, to, name, newest, first, strength):
    if any(f["name"] == to and f["about"] == first["about"] and f["now"] >= strength for f in us["feelings"]):
        return True
    return db.execute("SELECT 1 FROM feeling WHERE parent = ? AND stir = ?", (newest, name)).fetchone() is not None


def follow(db, profile, now, name, link, sources, newest, weakest, depth):
    first = sources[0]
    from_what = " and ".join(link["from"])
    about = f" about {first['about']}" if first["about"] else ""
    event = add_event(db, now, "inner", f"feeling {from_what}{about} turns into feeling {link['to']}",
                      {"because": f"{link['text']} ({'; '.join(f['why'] for f in sources)})"}, cause_id=first["event_id"])
    feel(db, profile, now, link["to"], weakest * link["share"], first["why"], event, first["about"], link["text"], newest, name, depth)


def dwell(db, seed, profile, strong, now, alone):
    """Some things get chewed over, and grow instead of fading. More so for some people."""
    if not alone:
        return
    worst = min(strong, key=lambda f: (f["pleasant"] * f["now"], f["id"]))
    if worst["pleasant"] >= -0.5 or worst["now"] < 0.3 or draw(seed, "dwells", worst["id"], now // DAY) > 0.35 * profile["traits"]["neuroticism"]:
        return
    text = f"keeps going over it: {worst['why']}"
    times, last = db.execute("SELECT count(*), max(minute) FROM event WHERE kind = 'inner' AND text = ?", (text,)).fetchone()
    happened = db.execute("SELECT minute FROM event WHERE id = ?", (worst["event_id"],)).fetchone()[0]
    if times < WEARS_OUT and now - happened < BROODS_FOR and (last is None or now - last > 2 * DAY):
        add_event(db, now, "inner", text, {"because": f"still feeling {worst['name']} about it, and alone with it"}, cause_id=worst["event_id"])
        reset(db, worst, now, min(1.0, 1.25 * worst["now"]), worst["half_life"])
