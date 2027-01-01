"""The life of a goal: taken up, reviewed, then finished, set aside or given up.

No goal names the next one. Goals meet lasting wants. Success fills a want and builds
confidence; failure leaves the want empty and dents confidence, so another way of
meeting it looks better, or the same one does later on.
"""

import json

from body.brain import mind as minds
from body.brain.choose import pick
from body.diary.record import add_event, pack
from body.heart import nature
from body.heart.closeness import grow_closer
from body.heart.wants import change_inner
from body.outside.clock import DAY
from body.voice.wording import pronouns, say_it

THINK_EVERY = 7 * DAY
REVIEW_EVERY = 14 * DAY
MOST_AT_ONCE = 2
GIVE_UP_BELOW = 0.15
CLOSE_ENOUGH = 6
START_LEVEL = 0.4                # how satisfied each want is when life begins


def begin(db, world, character, minute):
    """Called once, when a world is created."""
    for fact in world.get("common_knowledge", []):
        minds.learn_fact(db, minute, fact["about"], fact["topic"], fact["value"], "common knowledge")
    for name in ["confidence", *world.get("wants", {})]:
        db.execute("INSERT INTO inner_level VALUES (1, ?, ?, ?)",
                   (name, 0.5 if name == "confidence" else START_LEVEL, minute))
    for person, closeness in sorted(character.get("knows", {}).items()):
        db.execute("INSERT INTO relationship VALUES (1, ?, ?, ?)", (person, closeness, minute))
    if "goal" in character:
        first = character["goal"]
        text = f"decides to {template(world, first['name'])['text']}"
        event = add_event(db, minute, "goal", text, {"because": first["reason"]})
        take_up(db, world, minds.load(db, world, minute), minute, first["name"], first["reason"], first["motivation"], event)


def template(world, name):
    """A goal from the world file. 'befriend:X' is 'befriend' filled in for X."""
    base, _, person = name.partition(":")
    goal = {**world["goals"][base], "person": person or None}
    goal["text"] = goal["text"].format(person=person, their=pronouns(world)["their"])
    goal["mine"] = world["goals"][base]["text"].format(person=person, their="my")
    goal["what"] = goal.get("what", "").format(person=person)
    return goal


def last_try(db, name):
    return db.execute("SELECT * FROM goal WHERE person_id = 1 AND name = ? ORDER BY id DESC", (name,)).fetchone()


def take_up(db, world, mind, now, name, reason, motivation, event):
    """Start a goal, or pick an old one up where it was left."""
    goal, before = template(world, name), last_try(db, name)
    fresh = not before or before["status"] == "finished"
    step, hours = (0, 0) if fresh else (before["step"], before["hours"])
    row = {"kind": goal["kind"], "name": name, "step": step, "hours": hours}
    db.execute(
        "INSERT INTO goal (person_id, name, kind, skill, reason, status, motivation, step, hours, review_at,"
        " reviewed_total, event_id) VALUES (1, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?)",
        (name, goal["kind"], goal["what"] if goal["kind"] == "learn" else "", reason, motivation, step, hours,
         now + REVIEW_EVERY, progress(db, world, mind, row), event))


def progress(db, world, mind, row):
    """How far along a goal is, from 0 to 1."""
    goal = template(world, row["name"])
    if goal["kind"] == "learn":
        steps = world["skills"][goal["what"]]["steps"]
        return (sum(s["hours"] for s in steps[:row["step"]]) + row["hours"]) / sum(s["hours"] for s in steps)
    if goal["kind"] == "make":
        return min(1.0, row["hours"] / goal["hours"])
    if goal["kind"] == "save":
        coins = db.execute("SELECT coins FROM person_state WHERE person_id = 1").fetchone()[0]
        return min(1.0, coins / goal["price"])
    return min(1.0, mind["closeness"].get(goal["person"], 0) / goal["closeness"])


def wood(goal):
    return f"wood for {goal['what']}"


def set_motivation(db, goal, change):
    goal["motivation"] = min(1.0, max(0.0, goal["motivation"] + change))
    db.execute("UPDATE goal SET motivation = ? WHERE id = ?", (goal["motivation"], goal["id"]))


def time_to_think(db, mind, now):
    if len(mind["goals"]) >= MOST_AT_ONCE or not mind["inner"]:
        return False
    last = db.execute("SELECT max(minute) FROM event WHERE kind IN ('goal', 'thought')").fetchone()[0]
    return last is None or now - last >= THINK_EVERY


def possible_goals(db, world, profile, mind, now):
    """Score every goal the character could take up, plus carrying on as they are."""
    names = []
    for name, goal in sorted(world["goals"].items()):
        if "{person}" in goal["text"]:
            names += [f"{name}:{p}" for p, who in sorted(world["people"].items())
                      if not who.get("visitor") or minds.knows_of(mind, p)]
        else:
            names.append(name)
    options = [score_goal(db, world, profile, mind, now, name) for name in names]
    content = round(26 - 10 * profile["traits"]["openness"], 2)
    busy = 12 * len(mind["goals"])
    options.append({"option": "nothing new", "parts": {"contentment": content, "busy": busy},
                    "score": round(content + busy, 2)})
    return options


def score_goal(db, world, profile, mind, now, name):
    goal, before = template(world, name), last_try(db, name)
    needs = goal.get("needs", {})

    def blocked(why):
        return {"option": name, "blocked": why}

    if before and before["status"] == "finished":
        if "again_after" not in goal:
            return blocked("already done")
        if now - before["ended"] < goal["again_after"] * DAY:
            return blocked("did that not long ago")
    if before and before["status"] == "active":
        return blocked("already trying")
    if goal["kind"] in mind["goals"]:
        return blocked(f"busy with something like it: {template(world, mind['goals'][goal['kind']]['name'])['text']}")
    for skill, level in needs.get("skill", {}).items():
        if mind["skills"].get(skill, 0) < level:
            return blocked(f"needs {skill}, up to {world['skills'][skill]['steps'][level - 1]['name']}")
    if "item" in needs and needs["item"] not in mind["owns"]:
        return blocked(f"needs {needs['item']}")
    if mind["closeness"].get(goal["person"], 0) < needs.get("closeness", 0):
        return blocked(f"hardly knows {goal['person']}")
    if goal["kind"] == "befriend" and mind["closeness"][goal["person"]] >= 0.7 * goal["closeness"]:
        return blocked("already friends, or nearly")

    crossed, parts = nature.pulls(profile, name)
    if crossed:
        return blocked(crossed)
    inner = mind["inner"]
    for want, amount in sorted(goal["serves"].items()):
        parts[want] = 80 * profile["wants"][want] * (1 - inner[want]) * amount
    parts["confidence"] = 40 * (inner["confidence"] - goal["hard"])
    if goal["person"]:
        parts["fondness"] = 15 * mind["closeness"][goal["person"]]
    if "skill" in needs or "item" in needs:
        parts["newly possible"] = 6
    if before and before["status"] != "finished":
        ago = max(0, 1 - (now - before["ended"]) / (150 * DAY))
        parts["sore memory"] = -(20 if before["status"] == "set aside" else 40) * ago
        parts["unfinished"] = 15 * progress(db, world, mind, before)
    parts = {k: round(v, 2) for k, v in parts.items()}
    return {"option": name, "parts": parts, "score": round(sum(parts.values()), 2)}


def think(db, seed, world, profile, mind, now):
    options = possible_goals(db, world, profile, mind, now)
    chosen = pick(seed, now, options, CLOSE_ENOUGH, "new goal")
    situation = {"inner": mind["inner"], "closeness": mind["closeness"]}
    decision = db.execute(
        "INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
        (now, json.dumps(situation), pack(options), chosen["option"])).lastrowid
    if chosen["option"] == "nothing new":
        add_event(db, now, "thought", "wonders what to do next, and leaves things as they are", {}, decision)
        return
    goal, before = template(world, chosen["option"]), last_try(db, chosen["option"])
    want = max(sorted(goal["serves"]), key=lambda w: chosen["parts"][w])
    reason = world["wants"][want]["text"].format(their=pronouns(world)["their"])
    text = f"decides to try again to {goal['text']}" if before and before["status"] != "finished" else f"decides to {goal['text']}"
    event = add_event(db, now, "goal", f"{text}: {reason}", {"news": {
        "weight": 0.4, "good": True, "words": say_it(world, "news", "decided", goal=goal["mine"])}, "means": "decided"}, decision)
    take_up(db, world, mind, now, chosen["option"], reason, 0.45 + 0.4 * mind["inner"]["confidence"], event)


def review(db, world, profile, mind, row, now):
    """Every two weeks: is this going anywhere? The only place a goal can be left."""
    goal, done, before = template(world, row["name"]), progress(db, world, mind, row), row["motivation"]
    pace = (done - row["reviewed_total"]) / (REVIEW_EVERY / DAY / goal["days"])     # 1 = as fast as is reasonable
    patience = (1.4 - 0.8 * profile["traits"]["conscientiousness"]) * (1 - 0.6 * done)   # hang on when nearly there
    if pace >= 0.7:
        change, verdict = 0.03, "is pleased with how it is going"
    elif pace >= 0.25:
        change, verdict = -0.05 * patience, "finds it slow going"
    else:
        change, verdict = -0.14 * patience, "is getting nowhere"
    worth = matters(profile, mind, goal)
    pull = 0.2 * (worth - before)                   # the first excitement never lasts
    if pull > 0:
        pull *= min(1, max(0, pace))                # wanting it is not enough: it has to be working
    set_motivation(db, row, change + pull)
    because = (f"it still matters {worth:.0%}; it is {done:.0%} done, up from {row['reviewed_total']:.0%} two weeks before; "
               f"motivation went from {before:.0%} to {row['motivation']:.0%}")
    if row["motivation"] < GIVE_UP_BELOW and pace < 0.7:
        leave(db, world, profile, row, goal, done, now, because)
        return
    add_event(db, now, "review", f"thinks about trying to {goal['text']} and {verdict}", {"because": because},
              cause_id=row["event_id"])
    db.execute("UPDATE goal SET review_at = ?, reviewed_total = ? WHERE id = ?", (now + REVIEW_EVERY, done, row["id"]))


def matters(profile, mind, goal):
    """How much a goal still means. Meeting the same want some other way makes it mean less."""
    pull = sum(profile["wants"][want] * (1 - mind["inner"][want]) * amount for want, amount in sorted(goal["serves"].items()))
    return min(1.0, pull / 0.35)


def leave(db, world, profile, row, goal, done, now, because):
    aside = done >= 0.5
    text = (f"sets aside trying to {goal['text']}, for now" if aside else f"gives up trying to {goal['text']}")
    news = {"weight": 0.5 if aside else 0.65, "good": False,
            "words": say_it(world, "news", "on_hold" if aside else "gave_up", goal=goal["mine"])}
    add_event(db, now, "goal", text, {"because": because, "news": news, "mark": "gave_up", "wants": goal["serves"]}, cause_id=row["event_id"])
    db.execute("UPDATE goal SET status = ?, ended = ? WHERE id = ?", ("set aside" if aside else "dropped", now, row["id"]))
    change_inner(db, world, now, "confidence", -0.2 * (0.5 + profile["traits"]["neuroticism"]) * (1 - 0.5 * done))
    for want, amount in goal["serves"].items():         # getting part of the way counts for something
        change_inner(db, world, now, want, 0.3 * amount * done)


def finish(db, world, row, now, cause):
    goal = template(world, row["name"])
    add_event(db, now, "goal", f"has managed to {goal['text']}", {"news": {
        "weight": 0.35 if goal["kind"] == "befriend" else 0.55 + 0.5 * goal["hard"], "good": True,
        "words": say_it(world, "news", "finished", goal=goal["mine"])},
        "mark": "finished", "wants": goal["serves"]}, cause_id=cause)
    db.execute("UPDATE goal SET status = 'finished', ended = ? WHERE id = ?", (now, row["id"]))
    if goal["kind"] == "make":                          # the wood is used up
        db.execute("DELETE FROM belonging WHERE item = ?", (wood(goal),))
    if "item" in goal:
        db.execute("INSERT INTO belonging (person_id, item, minute, event_id) VALUES (1, ?, ?, ?)", (goal["item"], now, cause))
    if "closer" in goal:
        grow_closer(db, minds.load(db, world, now), now, goal["person"], goal["closer"])
    change_inner(db, world, now, "confidence", 0.1 + 0.2 * goal["hard"])
    for want, amount in goal["serves"].items():
        change_inner(db, world, now, want, amount)
