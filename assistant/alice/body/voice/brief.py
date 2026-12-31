"""What a language model would be told before speaking as this character."""

import json

from body.brain import goals, memory
from body.brain import mind as minds
from body.brain.lessons import lessons
from body.heart import friendship
from body.outside.clock import day_of


def show_brief(db, cue=""):
    """Everything a language model would be handed before writing one text. It stays short for life."""
    seed, now = db.execute("SELECT seed, minute FROM world").fetchone()
    profile = json.loads(db.execute("SELECT profile FROM person").fetchone()[0])
    world = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
    us, mind = friendship.load(db, seed, now), minds.load(db, world, now)
    last = db.execute("SELECT * FROM text ORDER BY id DESC LIMIT 10").fetchall()[::-1]
    cue = cue or " ".join(t["words"] for t in last if t["sender"] == "you")[-300:]
    lines = [f"You are {profile['name']}. {profile['about']} {profile['friend']['story']}",
             "Traits: " + ", ".join(f"{k} {v:.0%}" for k, v in profile["traits"].items()),
             "The friendship: " + ", ".join(f"{k} {v:.0%}" for k, v in us["bond"].items()) + f", missing them {us['missing']:.0%}",
             "Goals now: " + ("; ".join(goals.template(world, g["name"])["text"] for g in mind["goals"].values()) or "none"),
             "Feelings now: " + ("; ".join(f"{f['name']} ({f['why'][:80]})" for f in sorted(us["feelings"], key=lambda f: (-f["now"], f["id"]))[:4]) or "calm"),
             "What you have learned: " + "; ".join(l["words"] for l in lessons(db)[:8]), "Memories that fit:"]
    lines += [f"- day {day_of(m['minute'])}: {m['words'][:160]}" for m in memory.recall(db, now, cue, most=8)]
    lines += ["Last texts:"] + [f"- {'you' if t['sender'] == 'me' else 'friend'}: {t['words'][:160]}" for t in last]
    text = "\n".join(lines)
    return f"{text}\n\n[{len(text)} characters, roughly {len(text) // 4} tokens]"
