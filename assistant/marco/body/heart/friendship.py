"""The friendship with you: how close, how much trust, and what silence does to it."""

import math

from body.heart.feelings import felt_now, mood_of, summed
from body.outside import pretend_friend
from body.outside.chance import draw
from body.outside.clock import DAY, day_of

OLD_FRIENDS = 0.25                    # closeness never falls below this
EXPECTS_ANSWER = "('share', 'follow_up', 'miss', 'tease', 'worry', 'remember', 'plan', 'confide', 'own_up')"


def begin(db, world, character, minute):
    if "friend" not in character:
        return
    for name in ("closeness", "trust", "forgiving", "teasing"):
        db.execute("INSERT INTO bond VALUES (1, ?, ?, ?)", (name, character["friend"][name], minute))
    seen = db.execute("SELECT coalesce(max(id), 0) FROM event").fetchone()[0]
    db.execute("INSERT INTO phone VALUES (1, ?, ?, 0, ?)", (minute + 30, seen, minute))
    pretend_friend.begin(db, world, minute)


def load(db, seed, now):
    """Everything about the friendship at this moment, or None if there is none."""
    phone = db.execute("SELECT * FROM phone WHERE person_id = 1").fetchone()
    if not phone:
        return None
    bond = {}
    for row in db.execute("SELECT * FROM bond WHERE person_id = 1 ORDER BY name"):
        level = row["level"]
        if row["name"] == "closeness":
            level = max(min(level, OLD_FRIENDS), level - 0.0007 * (now - row["minute"]) / DAY)
        bond[row["name"]] = level
    feelings = felt_now(db, now)
    yours = db.execute("SELECT max(minute) FROM text WHERE sender = 'you'").fetchone()[0]
    last_heard = max(phone["started"], yours or 0)
    waiting = db.execute("SELECT * FROM text WHERE sender = 'me' AND minute > ?"
                         f" AND kind IN {EXPECTS_ANSWER} ORDER BY id", (last_heard,)).fetchall()
    silence = (now - last_heard) / DAY
    ignored = (now - waiting[0]["minute"]) / DAY if waiting else 0     # not the same as silence: there was a text to answer
    return {"phone": dict(phone), "ignored": ignored, "bond": bond, "feelings": feelings, "total": summed(feelings), "mood": mood_of(feelings, now),
            "worried": sum(f["now"] for f in feelings if f["name"] == "worried" and f["about"] == "you"),
            "upset": sum(f["now"] * f["against"] for f in feelings if f["about"] == "you"),     # held against you: hurt, anger and so on
            "waiting": [dict(t) for t in waiting], "silence": silence,
            "missing": bond["closeness"] * (1 - math.exp(-silence / 6)), "usual_wait": usual_wait(db),
            "talkative": 2.5 * draw(seed, "talkative", day_of(now)) ** 1.7}


def usual_wait(db):
    """How long you normally take to answer, in minutes. This is learned from you."""
    waits = [row["wait"] for row in db.execute(
        "SELECT wait FROM text WHERE sender = 'you' AND wait IS NOT NULL ORDER BY minute DESC, id DESC LIMIT 9")]
    waits = sorted(waits + [90] * max(1, 5 - len(waits)))
    return waits[len(waits) // 2]


def change(db, now, us, name, amount):
    """The bond itself shifts, slowly: slower the closer it is to either end."""
    level = us["bond"][name]
    level += amount * (1 - level) * 2 if amount > 0 else amount * level * 2
    us["bond"][name] = level
    db.execute("UPDATE bond SET level = ?, minute = ? WHERE person_id = 1 AND name = ?", (level, now, name))
