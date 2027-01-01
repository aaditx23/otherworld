"""The good and bad sides of someone: how much of each there is, and what acting on one leaves behind."""

from body.heart.makeup import ordinary
from body.heart.nature import deep_things, toward

DAILY = 8                        # points a side at full strength adds to an everyday choice it pulls towards
ONLY_HUMAN = 0.3                 # how much acting on a bad side weighs on someone with no values about it


def conscience(profile, side, closeness=0):
    """How much they mind, from 0 to 1. It comes from what they believe and who was hurt, and everyone has a little."""
    sides = profile["makeup"]["sides"]
    opposite, minds = sides[side].get("against"), ONLY_HUMAN + 0.3 * (toward(profile, "agreeableness", closeness) - 0.5) + 0.3 * closeness
    for _, value in deep_things(profile):
        if side in value.get("away", ()) or side in value.get("never", ()) or opposite in value.get("towards", ()):
            minds += 0.6 * value["strength"]
    return max(0.05, min(1.0, minds))


def acted_on(profile, side, weight, person=None, closeness=0):
    """What to write on an event in which someone acted on a side of theirs."""
    if side not in profile["makeup"]["sides"]:
        return {}                                       # taken away for this person
    good = profile["makeup"]["sides"][side]["good"]
    kind = "did_right" if good else "did_wrong"
    minds = conscience(profile, side, closeness)
    felt = weight * (0.4 + 0.6 * minds if good else minds)
    return {"acts_on": side, "mark": kind, "means": kind, "weight": round(felt, 3), **({"with": person} if person else {})}


def daily_urges(profile):
    """What their sides want from an ordinary day. Someone in the middle is not moved either way."""
    general = {}
    for name, side in sorted(profile["makeup"]["sides"].items()):
        for want, way in side.get("moves", {}).items():
            general.setdefault(want, {})[name] = DAILY * way * (profile["sides"][name] - ordinary(name))
    return general


def hot_headed(profile):
    """Around 0 for someone ordinary. Above it, anger comes out sooner."""
    return 0.8 * more_than_most(profile, "temper") - 0.6 * more_than_most(profile, "patience")


def more_than_most(profile, side):
    return profile["sides"].get(side, ordinary(side)) - ordinary(side)
