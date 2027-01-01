"""Where this person's things are. Everything personal lies outside the body.

character/  who they are and how they put things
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
    return read_toml("character/who.toml")


def read_world(pretend_you=None):
    """The world as this character will know it: the town, and their own words for it."""
    world = {**read_toml("world/town.toml"), "voice": read_toml("character/voice.toml")}
    if pretend_you:
        world |= {"pretend_you": pretend_you, "pretend_lines": read_toml("world/pretend_you.toml")}
    return world
