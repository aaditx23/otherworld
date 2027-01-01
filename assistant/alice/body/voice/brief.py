"""What a language model would be told before speaking as this character."""

import json

from body.brain import goals, memory
from body.brain import mind as minds
from body.brain.lessons import lessons
from body.heart import friendship
from body.heart.makeup import ordinary
from body.heart.nature import as_now, deep_things
from body.heart.secrets import kept_from
from body.heart.showing import shown_to
from body.looks.look import in_short
from body.outside.clock import day_of


def show_brief(db, cue=""):
    """Everything a language model would be handed before writing one text. It stays short for life."""
    seed, now = db.execute("SELECT seed, minute FROM world").fetchone()
    profile = as_now(db, json.loads(db.execute("SELECT profile FROM person").fetchone()[0]))
    world = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
    us, mind = friendship.load(db, seed, now), minds.load(db, world, now)
    faces, ways = shown_to(db, "you"), profile["makeup"]["showing"]
    last = db.execute("SELECT * FROM text ORDER BY id DESC LIMIT 10").fetchall()[::-1]
    cue = cue or " ".join(t["words"] for t in last if t["sender"] == "you")[-300:]
    lines = [f"You are {profile['name']}. {profile['about']} {profile['friend']['story']}",
             "Traits: " + ", ".join(f"{k} {v:.0%}" for k, v in profile["traits"].items()),
             *in_their_words(profile), sides_in_words(profile),
             *in_short(db, profile, now),
             "The friendship: " + ", ".join(f"{k} {v:.0%}" for k, v in us["bond"].items()) + f", missing them {us['missing']:.0%}",
             "Goals now: " + ("; ".join(goals.template(world, g["name"])["text"] for g in mind["goals"].values()) or "none"),
             "Feelings now: " + ("; ".join(f"{f['name']} ({f['why'][:80]}{': ' + f['meaning'] if f['meaning'] else ''}){face_of(faces.get(f['id']), ways)}" for f in sorted(us["feelings"], key=lambda f: (-f["now"], f["id"]))[:4]) or "calm"),
             *[f"They do not know: {s['text'][:120]}" for s in kept_from(db, "you")[:2]],
             "What you have learned: " + "; ".join(l["words"] for l in lessons(db)[:8]), "Memories that fit:"]
    lines += [f"- {'day ' + str(day_of(m['minute'])) if m['minute'] >= 0 else 'long ago'}: {m['words'][:160]}" for m in memory.recall(db, now, cue, most=8, trust=us["bond"]["trust"])]
    lines += ["Last texts:"] + [f"- {'you' if t['sender'] == 'me' else 'friend'}: {t['words'][:160]}" for t in last]
    text = "\n".join(lines)
    return f"{text}\n\n[{len(text)} characters, roughly {len(text) // 4} tokens]"


def face_of(face, ways):
    """How a feeling is shown to them, if that has been decided."""
    return f" [{ways[face[1]]['text'].format(person='them')}]" if face and face[1] in ways else ""


def in_their_words(profile):
    """What makes this person more than numbers. Each line is capped, so the whole stays short."""
    deep = sorted(deep_things(profile), key=lambda d: (-d[1]["strength"], d[0]))
    parts = {"What drives and frightens you": [d["text"] for _, d in deep[:5]], **{
        title: profile.get("in_words", {}).get(key, []) for title, key in
        (("Contradictions", "contradictions"), ("Habits", "habits"), ("Opinions", "opinions"))}}
    return [f"{title}: {'; '.join(lines)}"[:330] for title, lines in parts.items() if lines]


def sides_in_words(profile):
    """The sides that set this person apart from most, good and bad."""
    most = sorted(profile["makeup"]["sides"], key=lambda name: (ordinary(name) - profile["sides"][name], name))
    good, bad = ([n for n in most if profile["makeup"]["sides"][n]["good"] == way][:3] for way in (True, False))
    return f"Good sides: {', '.join(good)}. Bad sides: {', '.join(bad)}."
