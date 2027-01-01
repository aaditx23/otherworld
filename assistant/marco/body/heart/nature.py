"""Who the character is right now: traits, tastes, wants, values and fears.

The character file says how each of these starts. Life moves them slowly (see brain/growth.py),
so everything here works with the current level, never with the file.
"""

from body.brain.memory import tags
from body.brain.past import stir
from body.heart.makeup import makeup, sides_at_first
from body.looks.own import starts

PARTS = ("traits", "wants", "likes", "values", "fears")
DEEP = ("values", "fears")
# What an event can mean to someone. Values and fears name these under touched_by and eased_by.
MARKS = ("finished", "gave_up", "learned", "kindness", "listened", "let_down", "gone_quiet", "came_back", "did_wrong", "did_right", "refused")
PULL = 12                        # points a value or fear held at full strength adds to a choice
HARD_LINE = 0.5                  # a "never" only holds while the value or fear is at least this strong


def begin(db, character, minute):
    """Write down how everything starts. Also gives older lives a nature that can grow."""
    levels = {("self", "confidence"): character.get("confidence", 0.5)}
    for part in PARTS:
        for name, start in sorted(character.get(part, {}).items()):
            levels[part, name] = start["strength"] if part in DEEP else start
    levels |= {("sides", name): level for name, level in sides_at_first(character).items()} | starts(character)
    seen = db.execute("SELECT coalesce(max(id), 0) FROM event").fetchone()[0]
    for (part, name), level in levels.items():
        add_part(db, part, name, level, minute, seen)


def add_part(db, part, name, level, minute, seen):
    db.execute("INSERT INTO nature (person_id, part, name, start, core, level, noted, minute, seen_event)"
               " VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)", (part, name, level, level, level, level, minute, seen))


def as_now(db, profile):
    """Put the current levels into the profile, in place."""
    for row in db.execute("SELECT part, name, level FROM nature WHERE person_id = 1 ORDER BY part, name"):
        if row["part"] in DEEP:
            profile[row["part"]][row["name"]]["strength"] = row["level"]
        elif row["part"] != "self":
            profile.setdefault(row["part"], {})[row["name"]] = row["level"]
    profile["makeup"] = makeup(profile)
    profile["sides"] = {**sides_at_first(profile), **profile.get("sides", {})}
    return profile


def deep_things(profile):
    for part in DEEP:
        for name, deep in sorted(profile.get(part, {}).items()):
            yield name, deep


def pulls(profile, option):
    """What values and fears say about one option: (the line it would cross, or None, and score parts)."""
    names, parts = {option, option.split(":")[0]}, {}
    for name, deep in deep_things(profile):
        if names & set(deep.get("never", ())) and deep["strength"] >= HARD_LINE:
            return f"would never: {deep['text']}", {}
        way = bool(names & set(deep.get("towards", ()))) - bool(names & set(deep.get("away", ())))
        if way:
            parts[name] = PULL * way * deep["strength"]
    return None, parts


def toward(profile, trait, closeness):
    """Some people are different with the few who are close to them."""
    usual = profile["traits"][trait]
    return usual + (profile.get("traits_when_close", {}).get(trait, usual) - usual) * closeness


def touch(db, profile, us, now, event_id, mark=None, text=""):
    """Something hits an old wound, or what matters most. Returns how much harder it lands."""
    words, more = set(tags(text)), 1.0
    for name, deep in deep_things(profile):
        if mark in deep.get("touched_by", ()) or words & set(deep.get("reminded_by", ())):
            more += 0.5 * deep["strength"]
            stir(db, profile, us, now, name, event_id)
    return min(2.0, more)
