"""What is worth telling: news from the character's own life, and old moments worth bringing up."""

import json
import math

from body.brain import memory
from body.heart.feelings import feel
from body.heart.meaning import take, what_it_was
from body.heart.nature import touch
from body.heart.secrets import keep_quiet_about
from body.outside.chance import draw
from body.outside.clock import DAY, day_of


def collect_news(db, seed, world, profile, us, state):
    """Turn what happened since the last look into feelings and things to tell."""
    last = us["phone"]["seen_event"]
    for event in db.execute("SELECT * FROM event WHERE id > ? ORDER BY id", (last,)).fetchall():
        last = event["id"]
        data = json.loads(event["data"])
        news = data.get("news")
        if event["kind"] == "stirred":                   # the past brings its own feelings along
            for name, share in sorted(data.get("feels", {}).items()):
                feel(db, profile, event["minute"], name, data["weight"] * share, event["text"], event["id"])
        if news:
            db.execute("INSERT INTO news (person_id, event_id, minute, weight, good, words) VALUES (1, ?, ?, ?, ?, ?)",
                       (event["id"], event["minute"], news["weight"], news["good"], news["words"]))
        if (news or "means" in data) and event["kind"] != "stirred" and "already_felt" not in data:
            more = touch(db, profile, us, event["minute"], event["id"], data.get("mark"), event["text"])
            take(db, seed, profile, us, state, event["minute"], what_it_was(event, data), data.get("weight", (news or data)["weight"]) * more,
                 event["text"] + (f", {data['result']}" if "result" in data else ""), event["id"], data.get("with"), data.get("acts_on"))
            keep_quiet_about(db, world, event, data)
    db.execute("UPDATE phone SET seen_event = ? WHERE person_id = 1", (last,))


def freshness(news, now):
    return max(0.55 if news["saved"] else 0, math.exp(-(now - news["minute"]) / DAY / 3))


def something_shared(db, seed, now):
    """An old moment you both know about, or one you missed, that has not come up lately."""
    options = []
    for m in memory.recall(db, now, most=12, older_than=20):
        news = db.execute("SELECT n.* FROM news n JOIN event e ON e.id = n.event_id WHERE e.id = ? AND n.told_at IS NOT NULL"
                          " AND (e.kind = 'moment' OR e.text LIKE 'has managed%')", (m["event_id"],)).fetchone()
        if news and m["tone"] > 0 and (m["recalls"] == 0 or now - m["recalled_at"] > 120 * DAY):
            days = day_of(now) - day_of(m["minute"])
            options.append({"id": news["id"], "memory_id": m["id"], "words": m["words"], "importance": m["importance"],
                            "missed": bool(news["let_go"]), "anniversary": m["importance"] >= 0.6 and (days == 30 or days % 365 == 0)})
    special = [o for o in options if o["anniversary"]] or options
    return special[int(draw(seed, now, "which memory") * len(special))] if special else None
