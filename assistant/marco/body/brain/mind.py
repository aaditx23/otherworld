"""Everything the character knows and has at one moment."""

import json

from body.heart.closeness import load_closeness
from body.heart.wants import load_inner


def load(db, world, now):
    goals = {row["kind"]: dict(row) for row in
             db.execute("SELECT * FROM goal WHERE person_id = 1 AND status = 'active' ORDER BY id")}
    known = {(row["about"], row["topic"]): (json.loads(row["value"]), row["minute"])
             for row in db.execute("SELECT * FROM knowledge WHERE person_id = 1 ORDER BY id")}
    owns = {row["item"] for row in db.execute("SELECT item FROM belonging WHERE person_id = 1")}
    skills = {row["skill"]: row["step"] for row in
              db.execute("SELECT skill, max(step) AS step FROM goal WHERE kind = 'learn' GROUP BY skill")}
    tries = {}                    # own experience with the current step of each goal
    for goal in goals.values():
        for row in db.execute("SELECT * FROM practice WHERE goal_id = ? AND step = ? ORDER BY id",
                              (goal["id"], goal["step"])):
            tries.setdefault(row["way"], []).append(dict(row))
    return {"goals": goals, "known": known, "owns": owns, "skills": skills, "closeness": load_closeness(db, now),
            "tries": tries, "inner": load_inner(db, world, now)}


def learn_fact(db, minute, about, topic, value, source, event_id=None):
    db.execute(
        "INSERT INTO knowledge (person_id, minute, about, topic, value, source, event_id)"
        " VALUES (1, ?, ?, ?, ?, ?, ?)", (minute, about, topic, json.dumps(value), source, event_id))


def fact(mind, about, topic):
    return mind["known"].get((about, topic), (None, None))[0]


def knows_of(mind, person):
    return any(about == person for about, _ in mind["known"])
