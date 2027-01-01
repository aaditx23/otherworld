"""What strong feelings do to people nearby: snapping at someone, and putting it right afterwards."""

from body.brain import mind as minds
from body.diary.record import add_event
from body.heart.closeness import grow_closer
from body.heart.feelings import anger_at, feel, felt_now, make_up
from body.heart.nature import toward
from body.heart.sides import acted_on, hot_headed, more_than_most
from body.outside.chance import draw
from body.outside.clock import DAY

WEIGHS = 0.15                     # guilt below this is not worth a word, and anger below it stays inside


def snaps(db, seed, profile, now, feelings, person, closeness):
    """Whether it comes out. Warm people hold it in longer, and nobody is above it."""
    anger = anger_at(feelings, person)
    if anger < WEIGHS or "temper" not in profile["makeup"]["sides"] or db.execute("SELECT 1 FROM event WHERE text = ? AND minute > ?", (f"snaps at {person}", now - DAY)).fetchone():
        return False
    chance = anger * max(0.05, 1.1 - toward(profile, "agreeableness", closeness) + hot_headed(profile))
    return draw(seed, now, person, "snaps") < chance


def behind_it(feelings, person):
    """The strongest reason for the anger, in words."""
    cross = [f for f in feelings if f["name"] in ("angry", "bitter", "frustrated")]
    worst = max(cross, key=lambda f: (f["now"] * (1 if f["about"] == person else 0.5), f["id"]))
    return f"still {worst['name']}: {worst['why']}" + (f" ({worst['meaning']})" if worst["meaning"] else "")


def sorry_for(feelings, person):
    return sum(f["now"] for f in feelings if f["name"] == "guilty" and f["about"] == person)


def with_someone(db, seed, world, profile, now, person, cause):
    """After time spent with someone in town. Returns whether it came to words."""
    feelings, mind = felt_now(db, now), minds.load(db, world, now)
    close = mind["closeness"].get(person, 0)
    if sorry_for(feelings, person) >= WEIGHS:
        if draw(seed, now, person, "says sorry") < willing_to_say_sorry(profile, close):
            guilt = max((f for f in feelings if f["name"] == "guilty" and f["about"] == person), key=lambda f: (f["now"], f["id"]))
            event = add_event(db, now, "temper", f"says sorry to {person}", {"because": f"still guilty: {guilt['why']}",
                              **acted_on(profile, "humility", 0.4, person, close)}, cause_id=cause)
            make_up(db, {"feelings": feelings}, now, person)
            grow_closer(db, mind, now, person, 0.02)
            feel(db, profile, now, "relieved", 0.4, f"said sorry to {person}", event, person)
            return True
    elif snaps(db, seed, profile, now, feelings, person, close):
        add_event(db, now, "temper", f"snaps at {person}", {"because": behind_it(feelings, person),
                                                            **acted_on(profile, "temper", 0.5 + 0.5 * close, person, close)}, cause_id=cause)
        grow_closer(db, mind, now, person, -min(0.03, close))
        return True
    else:
        hold_back(db, profile, now, feelings, person, cause)
    return False


def willing_to_say_sorry(profile, closeness):
    return (0.35 + 0.6 * toward(profile, "agreeableness", closeness) + 0.6 * more_than_most(profile, "humility")
            - 0.5 * more_than_most(profile, "vanity"))


def hold_back(db, profile, now, feelings, person, cause):
    """Being properly angry and not letting it out is an act too."""
    text = f"holds back a sharp word with {person}"
    if anger_at(feelings, person) >= 2 * WEIGHS and not db.execute("SELECT 1 FROM event WHERE text = ? AND minute > ?", (text, now - DAY)).fetchone():
        add_event(db, now, "temper", text, {"because": behind_it(feelings, person), **acted_on(profile, "patience", 0.3, person)}, cause_id=cause)
