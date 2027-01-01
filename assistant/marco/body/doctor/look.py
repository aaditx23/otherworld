"""Looking inside: goals, texts, the friendship and memories, each with its reasons."""

import json
from collections import Counter

from body.brain import goals, memory
from body.brain import mind as minds
from body.brain.lessons import lessons
from body.brain.past import age_at
from body.heart import friendship
from body.heart.feelings import felt_now
from body.heart.nature import DEEP, as_now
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
    turns = db.execute("SELECT * FROM event WHERE kind = 'friend' OR text LIKE 'owns up to you:%' ORDER BY id DESC LIMIT 12").fetchall()
    if turns:
        lines += ["", "Turning points"] + [f"  {show(e['minute']):<16}{e['text']}  #{e['id']}" for e in reversed(turns)]
    return "\n".join(lines)


def show_memories(db, cue=""):
    """What is remembered, and why each memory comes up now."""
    now = db.execute("SELECT minute FROM world").fetchone()[0]
    name, them = who(db)
    profile = json.loads(db.execute("SELECT profile FROM person").fetchone()[0])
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
        when = f"day {day_of(m['minute'])}" if m["minute"] >= 0 else f"age {age_at(profile, m['minute'])}"
        lines.append(f"  {when:<8} {m['words']}   ({why})  #{m['event_id']}")
    return "\n".join(lines)


def show_nature(db):
    """Who they are now, next to who they were at birth."""
    profile = as_now(db, json.loads(db.execute("SELECT profile FROM person").fetchone()[0]))
    name, lines = who(db)[0], []
    titles = {"traits": "Traits", "self": "Usual confidence", "wants": "What matters", "likes": "Tastes (-100% hates, 100% loves)",
              "values": "Values", "fears": "Fears"}
    for part, title in titles.items():
        rows = db.execute("SELECT * FROM nature WHERE part = ? ORDER BY name", (part,)).fetchall()
        rows = [r for r in rows if part != "likes" or abs(r["level"]) >= 0.03 or r["start"]]
        lines += ["", title] if rows else []
        for r in rows:
            moved = f"  was {r['start']:.0%}" if abs(r["level"] - r["start"]) >= 0.005 else ""
            lines.append(f"  {r['name']:<22}{r['level']:>5.0%}{moved:<10}" + (f"  {profile[part][r['name']]['text']}" if part in DEEP else ""))
    changes = db.execute("SELECT * FROM event WHERE kind = 'growth' ORDER BY id DESC LIMIT 15").fetchall()
    lines += ["", f"How {name} has changed (./start why NUMBER explains it)"]
    lines += [f"  {show(e['minute']):<16}{e['text']}  #{e['id']}" for e in reversed(changes)] or ["  not enough to notice yet"]
    return "\n".join(lines[1:])


def show_past(db):
    profile = json.loads(db.execute("SELECT profile FROM person").fetchone()[0])
    past, trust = profile.get("past", {}), db.execute("SELECT level FROM bond WHERE name = 'trust'").fetchone()
    if not past.get("memories"):
        return "This life began without a past."
    lines = ["People"] + [f"  {name}: {who['who']}" for name, who in past.get("people", {}).items()] if past.get("people") else []
    lines += ["", "Core memories"]
    for m in sorted(past["memories"], key=lambda m: m["age"]):
        told = db.execute("SELECT 1 FROM text WHERE sender = 'me' AND instr(words, ?)", (m["words"],)).fetchone()
        secret = ("you know this" if m.get("known") else "has told you" if told else
                  f"will not tell you yet: needs {m['trust_needed']:.0%} trust" if trust and m.get("trust_needed", 0) > trust[0] else "has not told you")
        lines += [f"  age {m['age']}: {m['what']}  ({secret})"] + [f"          left behind: {name}" for name in m.get("left", [])]
    return "\n".join(lines)


def show_heart(db, days=7):
    """What is felt now and why, and what went on inside lately."""
    now = db.execute("SELECT minute FROM world").fetchone()[0]
    felt = sorted(felt_now(db, now), key=lambda f: (-f["now"], f["id"]))
    lines = ["Feelings now"]
    for f in felt[:12]:
        faces = db.execute("SELECT person, way FROM shown WHERE id IN (SELECT max(id) FROM shown WHERE feeling_id = ? GROUP BY person) ORDER BY id", (f["id"],)).fetchall()
        about = f" about {f['about']}" if f["about"] else ""
        parent = db.execute("SELECT name FROM feeling WHERE id = ?", (f["parent"],)).fetchone() if f["parent"] else None
        lines += [f"  {f['now']:>4.0%}  {f['name']}{about}: {f['why']}  #{f['event_id']}"]
        lines += [f"        taken as: {f['meaning']}" + (f"  (came from being {parent[0]})" if parent else "")] if f["meaning"] else []
        lines += ["        shown: " + ", ".join(f"{s['person']} ({s['way'].replace('_', ' ')})" for s in faces)] if faces else []
    lines += [] if felt else ["  nothing much"]
    inside = db.execute("SELECT * FROM event WHERE kind IN ('inner', 'inside', 'temper', 'stirred', 'face') AND minute > ? ORDER BY id DESC LIMIT 25",
                        (now - days * DAY,)).fetchall()
    lines += ["", f"What went on inside in the last {days} days (./start why NUMBER explains it)"]
    lines += [f"  {show(e['minute']):<16}{e['text']}  #{e['id']}" for e in reversed(inside)] or ["  nothing that left a trace"]
    lines += ["", "Everything felt so far, most often first"]
    counts = db.execute("SELECT name, count(*) AS n FROM feeling GROUP BY name ORDER BY n DESC, name").fetchall()
    return "\n".join(lines + [f"  {c['name']:<14}{c['n']:>5} times" for c in counts])


def how_it_was_taken(db, event):
    """The feelings one event led to, in words. Empty if it left none."""
    rows = db.execute("SELECT * FROM feeling WHERE event_id = ? ORDER BY strength DESC, id", (event,)).fetchall()
    if not rows:
        return ""
    felt = ", ".join(f"{f['name']} {f['strength']:.0%}" for f in rows)
    return f"\nFelt: {felt}" + (f"\nTaken as: {rows[0]['meaning']}" if rows[0]["meaning"] else "")


def show_secrets(db):
    """What was done and not told, and who knows by now."""
    now, lines = db.execute("SELECT minute FROM world").fetchone()[0], []
    for s in db.execute("SELECT s.*, e.text FROM secret s JOIN event e ON e.id = s.event_id ORDER BY s.id"):
        knows = [f"{t['person']} since day {day_of(t['minute'])}" for t in db.execute("SELECT * FROM told WHERE secret_id = ? ORDER BY minute", (s["id"],))]
        weighs = sum(f["now"] for f in felt_now(db, now) if f["event_id"] == s["event_id"])
        lines += [f"  {show(s['minute']):<16}{s['text']}  #{s['event_id']}",
                  "                  " + ("knows: " + ", ".join(knows) if knows else "nobody knows") + (f", still weighs {weighs:.0%}" if weighs else "")]
    return "\n".join(["Things done and not proud of (./start why NUMBER explains it)"] + (lines or ["  nothing yet"]))


def show_sides(db):
    """Good and bad next to each other, and the moments that brought them out."""
    profile = as_now(db, json.loads(db.execute("SELECT profile FROM person").fetchone()[0]))
    began = {r["name"]: r["start"] for r in db.execute("SELECT name, start FROM nature WHERE part = 'sides'")}
    done, lines = Counter(), []
    acts = [(e, json.loads(e["data"])) for e in db.execute("SELECT * FROM event WHERE data LIKE '%\"acts_on\"%' ORDER BY id")]
    for _, data in acts:
        done[data["acts_on"]] += 1
    for title, good in (("Good sides", True), ("Bad sides", False)):
        lines += ["", title]
        for name, side in sorted(profile["makeup"]["sides"].items(), key=lambda s: (-profile["sides"][s[0]], s[0])):
            if side["good"] == good:
                level, moved = profile["sides"][name], profile["sides"][name] - began.get(name, profile["sides"][name])
                lines.append(f"  {name:<12}{'#' * round(level * 20):<20}{level:>5.0%}" + (f"  was {began[name]:.0%}" if abs(moved) >= 0.005 else " " * 9)
                             + f"  {side['text']}" + (f" ({done[name]} times)" if done[name] else ""))
    lines += ["", "What brought them out lately (./start why NUMBER explains it)"]
    lines += [f"  {show(e['minute']):<16}{d['acts_on']:<12}{e['text']}  #{e['id']}" for e, d in acts[-15:]] or ["  nothing yet"]
    return "\n".join(lines[1:])
