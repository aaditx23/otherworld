"""Weighing options: score each one, then pick among the best."""

from body.outside.chance import draw

CLOSE_ENOUGH = 8        # options within this many points of the best may be picked


def pick(seed, now, options, near=CLOSE_ENOUGH, purpose="choose"):
    """Choose among the options close to the best; closer ones are likelier."""
    possible = sorted((o for o in options if "score" in o), key=lambda o: (-o["score"], o["option"]))
    best = possible[0]["score"]
    close = [(o, o["score"] - best + near) for o in possible if best - o["score"] < near]
    roll = draw(seed, now, purpose) * sum(weight for _, weight in close)
    for option, weight in close:
        roll -= weight
        if roll < 0:
            return option
    return close[0][0]
