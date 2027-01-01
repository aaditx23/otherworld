"""Actions that serve a goal, and what comes of them.

The world file says who could help. The character only acts on facts in the knowledge
table, each of which records where it came from.
"""

from body.brain import goals
from body.brain import mind as minds
from body.brain.goals import wood
from body.brain.mind import fact
from body.diary.record import add_event
from body.heart.closeness import grow_closer
from body.heart.nature import toward
from body.outside.chance import draw
from body.outside.clock import DAY
from body.outside.town import hours_a_week
from body.senses.noticing import notice_visitors
from body.voice.wording import say_it

SERVES = {"ask": "learn", "lesson": "learn", "buy": "learn", "book": "learn", "alone": "learn",
          "materials": "make", "make": "make", "earn": "save", "pay": "save", "help": "befriend"}
ASK_AGAIN_AFTER = 14 * DAY
SPEED = {"lesson": 1.6, "book": 1.0, "alone": 0.4, "make": 1.0}
WENT_WRONG = ("gets stuck", "spoils a piece")
STUCK = {"lesson": 0.15, "book": 0.27, "alone": 0.45, "make": 0.1}


def equip(world, mind, action):
    """Fill in an action for the goal it serves, or None if no such goal is active."""
    row = mind["goals"].get(SERVES[action["goal"]])
    if not row:
        return None
    goal = goals.template(world, row["name"])
    action = {**action, "what": goal.get("what")}
    if action["goal"] == "make":
        action["place"] = goal.get("place", action["place"])
    if action["goal"] == "materials":
        action["cost"] = goal["materials"]
    if action["goal"] == "pay":
        action["cost"] = goal["price"]
    return action


def consider(world, profile, mind, now, name, action, recent):
    """Return (why it is impossible, None) or (None, score parts) for a goal action."""
    way, person = action["goal"], action.get("person")
    row = mind["goals"][SERVES[way]]
    goal = goals.template(world, row["name"])
    if goal["kind"] == "learn":
        problem, useful = consider_learning(world, mind, now, way, person, goal["what"], row["step"] + 1)
    elif way == "materials":
        problem, useful = ("already has the wood" if wood(goal) in mind["owns"] else None), 1.5
    elif way == "make":
        problem, useful = (None if wood(goal) in mind["owns"] else "has no wood for it"), 1.0
    elif way == "help":
        problem, useful = (None if person == goal["person"] else "is not the one to get to know now"), 1.0
    else:
        problem, useful = None, 3.0 if way == "pay" else 1.0
    if problem:
        return problem, None

    tries = mind["tries"].get(name, [])
    if len(tries) >= 3:                         # trust experience over expectation
        useful = sum(t["gain"] for t in tries[-5:]) / sum(t["minutes"] / 60 for t in tries[-5:])
    parts = {"goal": 30 * row["motivation"] * useful}
    if person and way in ("lesson", "help"):    # someone rarely around is worth going out for
        parts["rare chance"] = 20 * row["motivation"] * max(0, 1 - hours_a_week(world["people"][person]) / 40)
    if way in SPEED or way in ("earn", "help"):
        same = other = 0
        for done, times in recent.items():
            serves = SERVES.get(world["actions"][done.split(":")[0]].get("goal"))
            count = sum(1 for t in times if now - t < 16 * 60)
            same += count if serves == SERVES[way] else 0
            other += count if serves and serves != SERVES[way] else 0
        parts["had enough"] = -22 * same - 14 * other
    sting = 10 * (0.5 + profile["traits"]["neuroticism"])
    parts["frustration"] = -sting * sum(max(0, 1 - (now - t["minute"]) / (3 * DAY)) for t in tries if t["stuck"])
    return None, parts


def consider_learning(world, mind, now, way, person, what, level):
    skill = world["skills"][what]
    teaches, agreed, book = f"teaches {what}", f"agreed {what}", skill.get("book")
    has_book = book in mind["owns"] and skill["book_covers"] >= level
    has_help = has_book or any(fact(mind, who, agreed) and fact(mind, who, teaches) >= level for who in world["people"])
    if way == "ask":
        if fact(mind, person, teaches) is not None:
            if fact(mind, person, teaches) < level:
                return f"{person} cannot explain this part", None
            if fact(mind, person, agreed):
                return f"{person} has already agreed", None
            if now - mind["known"][person, agreed][1] < ASK_AGAIN_AFTER:
                return f"{person} said no recently", None
        return None, (1.5 if fact(mind, person, f"might teach {what}") else 1.0) * (0.4 if has_help else 1)
    if way == "lesson":
        if not fact(mind, person, agreed):
            return f"{person} has not agreed to teach", None
        if fact(mind, person, teaches) < level:
            return f"{person} has taught all they know", None
        return None, 1.3
    if way == "buy":
        if not book or fact(mind, person, "sells") is None:
            return f"does not know of a {what} book from {person}", None
        return ("already has the book", None) if book in mind["owns"] else (None, 2.0)
    if way == "book":
        if not book or book not in mind["owns"]:
            return f"has no {what} book", None
        return (None, 1.0) if has_book else ("the book stops before this part", None)
    return None, 0.6 / (1 if "alone" in skill else level)


def after_action(db, seed, world, profile, state, action, name, person):
    """What a finished action led to. Returns a note for the finish event."""
    doing, place = state["doing"], state["place"]
    now, cause = doing["until"], doing["event_id"]
    mind = minds.load(db, world, now)
    notice_visitors(db, seed, world, mind, place, now, cause)
    if person and "closer" in action:
        grow_closer(db, mind, now, person, action["closer"] * doing["minutes"] / action["minutes"])
        mind = minds.load(db, world, now)
    note = None
    way = action.get("goal")
    row = mind["goals"].get(SERVES[way]) if way else None
    if row:
        goal = goals.template(world, row["name"])
        if way == "ask":
            note = ask(db, seed, world, profile, mind, row, goal["what"], person, now, cause)
        elif way in ("buy", "materials"):
            item = world["skills"][goal["what"]]["book"] if way == "buy" else wood(goal)
            db.execute("INSERT INTO belonging (person_id, item, minute, event_id) VALUES (1, ?, ?, ?)", (item, now, cause))
            goals.set_motivation(db, row, +0.05)
            note = f"now owns the {item}"
        elif way == "pay":
            goals.finish(db, world, row, now, cause)
        elif way in SPEED:
            note = work(db, seed, world, profile, state, row, goal, way, doing, now, cause)
    friend = mind["goals"].get("befriend")
    if friend and person == goals.template(world, friend["name"])["person"] and goals.progress(db, world, mind, friend) >= 1:
        goals.finish(db, world, friend, now, cause)
    return note


def ask(db, seed, world, profile, mind, row, what, person, now, cause):
    someone = world["people"][person]
    level = someone.get("teaches", {}).get(what, 0)
    chance = (someone.get("agrees", 0) + 0.4 * (toward(profile, "agreeableness", mind["closeness"].get(person, 0)) - 0.5)
              + 0.4 * mind["closeness"].get(person, 0))
    agreed = level > row["step"] and draw(seed, now, person, "agrees") < chance
    if agreed:
        text = f"{person} agrees to teach {what}"
    elif level > row["step"]:
        text = f"{person} knows {what} but would rather not teach"
    else:
        text = f"{person} cannot help with this part of {what}"
    news = {}
    if agreed:
        news = {"news": {"weight": 0.35, "good": True, "words": say_it(world, "news", "teacher", person=person, what=what)},
                "mark": "kindness", "with": person}
    elif level > row["step"]:
        news = {"mark": "refused", "means": "refused", "weight": 0.35, "with": person}
    event = add_event(db, now, "told", text, news, cause_id=cause)
    minds.learn_fact(db, now, person, f"teaches {what}", level, f"told by {person}", event)
    minds.learn_fact(db, now, person, f"agreed {what}", agreed, f"told by {person}", event)
    for tip in someone.get("mentions", []):
        if tip["skill"] == what and (tip["about"], tip["topic"]) not in mind["known"]:
            event = add_event(db, now, "told", f"{person} mentions that {tip['about']} {tip['value']}", {}, cause_id=cause)
            minds.learn_fact(db, now, tip["about"], tip["topic"], tip["value"], f"told by {person}", event)
    goals.set_motivation(db, row, 0.08 if agreed else -0.02 * (0.5 + profile["traits"]["neuroticism"]))
    return text


def work(db, seed, world, profile, state, row, goal, way, doing, now, cause):
    """A session of learning or making."""
    level, speed = row["step"] + 1, SPEED[way]
    if goal["kind"] == "learn":
        skill = world["skills"][goal["what"]]
        needed, step = skill["steps"][row["step"]]["hours"], skill["steps"][row["step"]]["name"]
        speed *= 0.8 + 0.4 * profile["traits"]["openness"]
        if way == "alone":
            speed = speed / SPEED[way] * skill["alone"] if "alone" in skill and level > 1 else speed / level
    else:
        needed = goal["hours"]
    trouble = 0.03 * level if goal["kind"] == "learn" else 0.35 * goal["hard"]
    stuck = draw(seed, now, "stuck") < STUCK[way] + trouble
    gain = doing["minutes"] / 60 * speed
    if stuck:                                   # a bad hour of study is slow; a bad cut has to be redone
        gain *= 0.3 if goal["kind"] == "learn" else -0.7
    hours = max(0, row["hours"] + gain)
    db.execute("INSERT INTO practice (goal_id, minute, way, step, minutes, gain, stuck) VALUES (?, ?, ?, ?, ?, ?, ?)",
               (row["id"], now, doing["option"], row["step"], doing["minutes"], gain, stuck))
    goals.set_motivation(db, row, -0.01 * (0.5 + profile["traits"]["neuroticism"]) if stuck else 0.004)
    db.execute("UPDATE goal SET hours = ? WHERE id = ?", (hours, row["id"]))
    if hours < needed:
        if stuck:
            return "gets stuck" if goal["kind"] == "learn" else "spoils a piece"
        return "goes well" if gain * 60 > doing["minutes"] / 4 else "gets a little further"
    if goal["kind"] == "make":
        state["coins"] += goal.get("earns", 0)
        goals.finish(db, world, row, now, cause)
        return f"finishes it and sells it for {goal['earns']} coins" if "earns" in goal else "finishes it"
    add_event(db, now, "step", f"has learned {step}", {"news": {
        "weight": 0.4, "good": True, "words": say_it(world, "news", "learned", what=goal["what"], step=step)}, "mark": "learned"}, cause_id=cause)
    goals.set_motivation(db, row, 0.12)
    db.execute("UPDATE goal SET step = step + 1, hours = 0 WHERE id = ?", (row["id"],))
    if level == len(skill["steps"]):
        goals.finish(db, world, row, now, cause)
    return f"has it at last: {step}"
