"""What the brain does at night: turn the day into memories, then look for patterns."""

import json

from body.brain.lessons import learn_lessons
from body.brain.memory import keep, tags
from body.outside.clock import day_of


def tidy_the_day(db, world, now):
    """Once a night: turn the day into memories, then look for patterns."""
    state = db.execute("SELECT * FROM memory_state WHERE person_id = 1").fetchone()
    if not state:
        db.execute("INSERT INTO memory_state VALUES (1, 0, 0)")
        state = {"seen_event": 0, "last_night": 0}
    if day_of(now) == state["last_night"]:
        return
    last = state["seen_event"]
    for event in db.execute("SELECT id, minute, kind, text, data FROM event WHERE id > ? AND"
                            " (data LIKE '%\"news\"%' OR data LIKE '%\"memory\"%') ORDER BY id", (last,)).fetchall():
        data = json.loads(event["data"])
        if "memory" in data:
            m = data["memory"]
            keep(db, event, m["words"], m["about"], m["importance"], m["tone"])
        else:
            news = data["news"]
            keep(db, event, news["words"], tags(event["text"] + " " + news["words"]) + ["me"], news["weight"], 1 if news["good"] else -1)
    db.execute("UPDATE memory_state SET seen_event = (SELECT coalesce(max(id), 0) FROM event), last_night = ? WHERE person_id = 1",
               (day_of(now),))
    learn_lessons(db, world, now)
