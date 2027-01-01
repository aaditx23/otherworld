"""Looking at the phone now and then.

Each time, the character reads what you sent, remembers what you did not answer, and may text.
"""

from body.brain import memory
from body.brain.memory import remembered
from body.brain.news import collect_news
from body.brain.texting import maybe_text
from body.diary.record import add_event
from body.heart.friendship import EXPECTS_ANSWER, load
from body.heart.silence import stop_waiting
from body.outside import pretend_friend
from body.outside.chance import draw
from body.outside.clock import DAY, HOUR
from body.senses.reading import read_and_answer
from body.voice.wording import say_it


def next_moment(db):
    """When the phone next matters: you write, or it gets looked at. None without a friend."""
    looks = db.execute("SELECT next_look FROM phone WHERE person_id = 1").fetchone()
    if not looks:
        return None
    coming = db.execute("SELECT min(minute) FROM coming").fetchone()[0]
    return min(looks[0], coming) if coming is not None else looks[0]


def phone_moment(db, seed, world, profile, state, now):
    coming = db.execute("SELECT * FROM coming WHERE minute <= ? ORDER BY minute, id", (now,)).fetchone()
    if coming:
        db.execute("DELETE FROM coming WHERE id = ?", (coming["id"],))
        you_say(db, seed, world, state, now, coming["words"], coming["tone"], coming["plan"], coming["plan_days"])
        return
    doing = state["doing"]
    if doing and doing["option"] in ("sleep", "nap"):
        set_next_look(db, doing["until"] + 3 + int(25 * draw(seed, now, "after waking")))
        return
    us = load(db, seed, now)
    collect_news(db, seed, world, profile, us, state)
    us = load(db, seed, now)
    unread = db.execute("SELECT * FROM text WHERE sender = 'you' AND read_at IS NULL ORDER BY id").fetchall()
    if unread:
        read_and_answer(db, seed, world, profile, state, us, now, unread)
    else:
        pretend_friend.maybe_write_first(db, seed, world, now)
        stop_waiting(db, seed, world, profile, us, state, now)
        maybe_text(db, seed, world, profile, state, us, now)
    chatting = us["phone"]["chat_left"] > 0 and us["silence"] < 0.05
    gap = 3 + 8 * draw(seed, now, "gap") if chatting else (25 + 110 * draw(seed, now, "gap")) / (0.6 + 0.5 * us["talkative"])
    set_next_look(db, now + max(2, int(gap)))


def set_next_look(db, minute):
    db.execute("UPDATE phone SET next_look = ? WHERE person_id = 1", (minute,))


def you_say(db, seed, world, state, now, words, tone, plan=None, plan_days=None):
    """A message from you arrives. Nobody knows about it until they look."""
    first = db.execute("SELECT min(minute) FROM text WHERE sender = 'me'"
                       f" AND kind IN {EXPECTS_ANSWER}"
                       " AND minute > coalesce((SELECT max(minute) FROM text WHERE sender = 'you'), 0)").fetchone()[0]
    data, telling = {"because": "you wrote it"}, tone in ("hard_time", "good_news") or plan
    if telling or len(memory.tags(words)) >= 5:         # small talk is not worth remembering
        data |= remembered(say_it(world, "memories", "you_said", words=words), f"{words} {plan or ''}", 0.7 if telling else 0.35, -1 if tone == "hard_time" else 1)
    event = add_event(db, now, "text", f"you: {words}", data)
    if plan:
        db.execute("INSERT INTO your_plan (words, due, event_id) VALUES (?, ?, ?)",
                   (plan, (now // DAY + plan_days) * DAY + 18 * HOUR, event))
    db.execute("INSERT INTO text (minute, sender, kind, words, wait, event_id) VALUES (?, 'you', ?, ?, ?, ?)",
               (now, tone, words, now - first if first is not None else None, event))
    doing = state["doing"]
    if not (doing and doing["option"] in ("sleep", "nap")):
        us = load(db, seed, now)
        busy = 12 if doing and doing["option"] == "work" else 4
        set_next_look(db, now + 1 + int(busy * (1 + 6 * us["upset"]) * draw(seed, now, "notices")))
