"""One person's looks and taste: the base everyone shares, with their own on top.

The base lies in looks/base/. What is theirs comes from looks.toml and clothes.toml in their character folder.
Someone without those files has no body to look at, and lives on without noticing.
"""

import tomllib
from functools import lru_cache
from pathlib import Path

from body.heart.makeup import on_top

TASTES = {"colours": "colour", "styles": "style", "kinds": "kind"}
NEVER_MIND = -0.9                 # liked less than this, it is not even considered
SELF = ("at_ease", "cares")       # how someone feels about the whole of it, next to the single parts


@lru_cache
def base():
    folder = Path(__file__).resolve().parent / "base"
    return {name: tomllib.loads((folder / f"{name}.toml").read_text(encoding="utf-8")) for name in ("body", "clothes")}


def has_looks(profile):
    return bool(profile.get("looks"))


def body_of(profile):
    """Every part with how it looks on this person, from head to toe."""
    own = profile.get("looks", {})
    parts = on_top(base()["body"]["parts"], own.get("parts", {}))
    return {name: part for name, part in parts.items() if not part.get("off")}


def things(profile, what):
    """changes, injuries, cuts and worn for the body; colours, styles, occasions and kinds for clothes."""
    source, file = ("body", "looks") if what in base()["body"] else ("clothes", "clothes")
    own = profile.get(file, {}).get(what, {})
    own = {name: thing for name, thing in own.items() if isinstance(thing, dict)}      # a bare number is only how much it is liked
    return {name: thing for name, thing in on_top(base()[source][what], own).items() if not thing.get("off")}


def a_piece(profile, kind, colour=""):
    """With the right word in front of it: a red jumper, an orange cap, blue jeans."""
    thing = things(profile, "kinds").get(kind, {"called": kind})
    words = f"{colour} {thing['called']}".strip()
    return words if thing.get("many") else f"{'an' if words[0] in 'aeiou' else 'a'} {words}"


def taste_at_first(character):
    """How much each colour, style and kind of clothes is liked, from -1 to 1. Traits decide, unless clothes.toml does."""
    levels = {}
    for group, short in TASTES.items():
        own = character.get("clothes", {}).get(group, {})
        for name, thing in things(character, group).items():
            level = sum(w * (character["traits"].get(t, 0.5) - 0.5) for t, w in sorted(thing.get("from", {}).items()))
            given = own.get(name)
            given = given.get("likes") if isinstance(given, dict) else given
            levels[f"{short}:{name}"] = level if given is None else given
    return levels


def body_at_first(character):
    """How someone feels about each part of their body, and about having one. Left out: nothing in particular."""
    looks = character["looks"]
    traits = character["traits"]
    levels = {name: part.get("likes", 0) for name, part in body_of(character).items()}
    levels["at_ease"] = looks.get("at_ease", 0.6 - 0.3 * (traits["neuroticism"] - 0.5))
    levels["cares"] = looks.get("cares", 0.4 + 0.3 * (traits["extraversion"] - 0.5))
    return levels


def starts(character):
    """What goes into their nature, where life can move it: {(part, name): level}."""
    if not has_looks(character):
        return {}
    return ({("taste", name): level for name, level in taste_at_first(character).items()}
            | {("body", name): level for name, level in body_at_first(character).items()})
