"""Where this person's things are. Everything personal lies outside the body.

character/  who they are, what made them, and how they put things
world/      where they live
life/       what they have lived so far
"""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIFE = ROOT / "life/life.db"


def read_toml(path):
    return tomllib.loads((ROOT / path).read_text(encoding="utf-8"))


def read_character():
    """Who they are when life begins. What happened before that is optional."""
    character = read_toml("character/who.toml")
    for part in ("past", "heart", "looks", "clothes"):
        if (ROOT / f"character/{part}.toml").exists():
            character[part] = read_toml(f"character/{part}.toml")
    return character


def read_world(pretend_you=None):
    """The world as this character will know it: the town, and their own words for it."""
    world = {**read_toml("world/town.toml"), "voice": read_toml("character/voice.toml")}
    if pretend_you:
        world |= {"pretend_you": pretend_you, "pretend_lines": read_toml("world/pretend_you.toml")}
    return world
