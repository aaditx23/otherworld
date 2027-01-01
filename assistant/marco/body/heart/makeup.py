"""How someone is put together inside: the base everyone shares, with this person's own differences on top.

The base lies in heart/base/. A character's heart.toml only says what is different, or adds something new.
"""

import tomllib
from functools import lru_cache
from pathlib import Path

PARTS = ("feelings", "meanings", "stirs", "sides", "showing")


@lru_cache
def base():
    folder = Path(__file__).resolve().parent / "base"
    return {part: tomllib.loads((folder / f"{part}.toml").read_text(encoding="utf-8")) for part in PARTS}


def on_top(under, over):
    """The base with changes laid over it. Neither is altered."""
    if not isinstance(under, dict) or not isinstance(over, dict):
        return over
    return {**under, **{key: on_top(under.get(key), value) for key, value in over.items()}}


def makeup(profile):
    own = profile.get("heart", {})
    return {part: {name: thing for name, thing in on_top(base()[part], own.get(part, {})).items() if not thing.get("off")}
            for part in PARTS}


def ordinary(side):
    """How much of a side most people have. What someone has above or below that is what sets them apart."""
    return base()["sides"].get(side, {}).get("level", 0.5)


def sides_at_first(character):
    """How much of each good and bad side someone begins with. Their traits decide, unless heart.toml does."""
    own, levels = character.get("heart", {}).get("sides", {}), {}
    for name, side in makeup(character)["sides"].items():
        level = side.get("level", 0.5)
        if "level" not in own.get(name, {}):
            level += sum(w * (character["traits"].get(t, 0.5) - 0.5) for t, w in sorted(side.get("from", {}).items()))
        levels[name] = min(0.97, max(0.03, level))          # nobody has none of it, and nobody is only that
    return levels


def inner_state(db, profile, us, state, now, person=None):
    """Everything that can tip how something is taken, each around 0 for an ordinary person on an ordinary day."""
    levels = {name: level - 0.5 for name, level in profile["traits"].items()}
    levels |= {name: deep["strength"] for part in ("values", "fears") for name, deep in profile.get(part, {}).items()}
    rest = db.execute("SELECT level FROM inner_level WHERE person_id = 1 AND name = 'confidence'").fetchone()
    levels |= {name: level - ordinary(name) for name, level in profile["sides"].items()}
    levels["confidence"] = (rest[0] if rest else 0.5) - 0.5
    levels["trust"] = us["bond"]["trust"] - 0.5
    levels["closeness"] = us["bond"]["closeness"] - 0.5 if person in (None, "you") else how_close(db, person) - 0.5
    needs = state["needs"]
    levels |= {"tired": short_of(needs["rest"]), "hungry": short_of(needs["food"]),
               "needs_company": short_of(needs["company"]), "needs_fun": short_of(needs["fun"])}
    for name, strength in us["total"].items():
        levels[name] = strength
    return levels


def short_of(level, enough=0.5):
    return max(0.0, enough - level) / enough


def how_close(db, person):
    row = (db.execute("SELECT level FROM bond WHERE name = 'closeness'") if person == "you"
           else db.execute("SELECT closeness FROM relationship WHERE other = ?", (person,))).fetchone()
    return row[0] if row else 0


def lean(leans, levels):
    return sum(weight * levels.get(name, 0) for name, weight in sorted(leans.items()))
