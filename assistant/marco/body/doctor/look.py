"""Looking inside: goals, texts, the friendship and memories, each with its reasons."""

import json

from body.brain import goals, memory
from body.brain import mind as minds
from body.brain.lessons import lessons
from body.heart import friendship
from body.outside.clock import DAY, day_of, show
from body.voice.wording import pronouns


def who(db):
    """The character's name and pronouns."""
    name = db.execute("SELECT name FROM person").fetchone()[0]
    return name, pronouns(json.loads(db.execute("SELECT content FROM world").fetchone()[0]))


def bar(level):
    return f"{'#' * round(level * 20):<20} {level:.0%}"


def show_goals(db):
    world = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
    now = db.execute("SELECT minute FROM world").fetchone()[0]
    mind, lines = minds.load(db, world, now), []
    if mind["inner"]:
        lines += ["Inside (wants: how satisfied each one is)"]
        lines += [f"  {name:<14}{bar(level)}" for name, level in mind["inner"].items()]
    if mind["closeness"]:
        lines += ["", "Closeness"] + [f"  {who:<14}{bar(level)}" for who, level in mind["closeness"].items()]
    rows = db.execute("SELECT g.*, e.minute AS began FROM goal g JOIN event e ON e.id = g.event_id ORDER BY g.id").fetchall()
    lines += ["", "Goals"]
    for row in rows:
        if "goals" in world:
            text = goals.template(world, row["name"])["text"]
            ending = f", {goals.progress(db, world, mind, row):.0%} done" if row["status"] == "active" else ""
        else:                                           # worlds from before there were several goals
            steps = len(world["skills"][row["skill"]]["steps"])
            text, ending = f"learn {row['skill']}", f", {row['step']} of {steps} steps"
        days = f"day {day_of(row['began'])} to {day_of(row['ended']) if row['ended'] else 'now'}"
        lines.append(f"  {text:<36}{days:<18}{row['status']}{ending}, motivation {row['motivation']:.0%}")
    lines += ["", "What happened (./start why NUMBER explains it)"]
    for e in db.execute("SELECT * FROM event WHERE kind IN ('goal', 'told', 'notice', 'step')"
                        " OR (kind = 'review' AND text NOT LIKE '%is pleased%') ORDER BY id"):
        lines.append(f"  {show(e['minute']):<16}{e['text']}  #{e['id']}")
    return "\n".join(lines)


def show_texts(db, day=None, days=7):
    last = db.execute("SELECT minute FROM world").fetchone()[0]
    first = day or max(1, day_of(last) - days + 1)
    lines, seen, name = [], None, who(db)[0]
    for t in db.execute("SELECT * FROM text WHERE minute >= ? AND minute < ? ORDER BY id", ((first - 1) * DAY, (first - 1 + days) * DAY)):
        if day_of(t["minute"]) != seen:
            seen = day_of(t["minute"])
            lines.append(f"\nDay {seen}")
        sender = name if t["sender"] == "me" else "        you"
        lines.append(f"  {show(t['minute'])[-5:]}  {sender}: {t['words']}  #{t['event_id']}")
    return "\n".join(lines) or "No texts then."


def show_friend(db):
    seed, now = db.execute("SELECT seed, minute FROM world").fetchone()
    us = friendship.load(db, seed, now)
    name, them = who(db)
    if not us:
        return "This life began before friendship existed."
    lines = [f"The friendship, as {name} sees it"] + [f"  {name:<14}{bar(level)}" for name, level in us["bond"].items()]
    lines += [f"  {'missing you':<14}{bar(us['missing'])}", "",
              f"{name} expects an answer within about {us['usual_wait'] / 60:.1f} hours. You last wrote {us['silence']:.1f} days ago.",
              "", "Feelings now"]
    strongest = sorted(us["feelings"], key=lambda f: (-f["now"], f["id"]))
    lines += [f"  {f['name']:<10}{f['now']:>5.0%}  day {day_of(f['minute'])}: {f['why']}" for f in strongest[:8]] or ["  nothing strong"]
    kept = db.execute("SELECT * FROM news WHERE weight >= 0.4 AND heard_at IS NULL AND minute > ? ORDER BY weight DESC, id LIMIT 6", (now - 60 * DAY,)).fetchall()
    if kept:
        lines += ["", f"Things that matter to {them['them']} that you have not answered or heard yet"]
        lines += [f"  day {day_of(n['minute'])}: {n['words']}" + (f" (told {n['told_other']})" if n["told_other"] else "") for n in kept]
    turns = db.execute("SELECT * FROM event WHERE kind = 'friend' ORDER BY id DESC LIMIT 12").fetchall()
    if turns:
        lines += ["", "Turning points"] + [f"  {show(e['minute']):<16}{e['text']}  #{e['id']}" for e in reversed(turns)]
    return "\n".join(lines)


def show_memories(db, cue=""):
    """What is remembered, and why each memory comes up now."""
    now = db.execute("SELECT minute FROM world").fetchone()[0]
    name, them = who(db)
    count, faded = db.execute("SELECT count(*) FROM memory").fetchone()[0], 0
    for m in db.execute("SELECT * FROM memory"):
        faded += memory.strength(m, now) < memory.FADED
    lines = [f"{count} memories from {db.execute('SELECT count(*) FROM event').fetchone()[0]} things that happened; {faded} have mostly faded", "",
             f"What life has taught {them['them']}"]
    lines += [f"  ({l['about']}) {l['words']}   learned day {day_of(l['minute'])}, from {len(json.loads(l['sources']))} events" for l in lessons(db)] or ["  nothing yet"]
    changed = db.execute("SELECT * FROM lesson WHERE replaced_at IS NOT NULL ORDER BY replaced_at DESC, id DESC LIMIT 5").fetchall()
    if changed:
        lines += ["", f"What {name} used to think"] + [f"  ({l['about']}) {l['words']}   until day {day_of(l['replaced_at'])}" for l in changed]
    lines += ["", f"What comes to mind when you mention: {cue}" if cue else f"What is on {them['their']} mind"]
    for m in memory.recall(db, now, cue, most=10):
        why = f"strength {m['parts']['strength']:.0%}" + (", fits what you said" if m["parts"]["fits"] else "")
        lines.append(f"  day {day_of(m['minute']):<4} {m['words']}   ({why})  #{m['event_id']}")
    return "\n".join(lines)
