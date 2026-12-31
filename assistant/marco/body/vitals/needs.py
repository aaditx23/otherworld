"""How needs fade over time, and how much relief an action would bring."""


def fade_hours(name, world, traits):
    hours = world["needs"][name]["fade_hours"]
    if name == "company":                       # outgoing people get lonely sooner
        hours *= 4 ** (0.5 - traits["extraversion"])
    return hours


def fade(levels, minutes, world, traits, restoring=(), asleep=False):
    """Levels after some minutes. A need being restored does not fade meanwhile."""
    result = {}
    for name in sorted(levels):
        speed = 0 if name in restoring else 0.5 if asleep else 1
        lost = speed * minutes / 60 / fade_hours(name, world, traits)
        result[name] = max(0.0, levels[name] - lost)
    return result


def add(levels, gains):
    return {name: min(1.0, levels[name] + gains.get(name, 0)) for name in sorted(levels)}


def relief(levels, gains, world):
    """Emptier needs matter much more: the pull grows with the square of the gap."""
    after = add(levels, gains)
    return sum(
        100 * world["needs"][name]["weight"] * ((1 - levels[name]) ** 2 - (1 - after[name]) ** 2)
        for name in sorted(levels)
    )
