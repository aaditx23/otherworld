"""Saying it: the last step from what is meant to actual words.

The brain has already decided what to say and why. A language model will plug in here.
"""

from body.diary.record import add_event
from body.outside import pretend_friend
from body.outside.chance import draw
from body.outside.clock import DAY
from body.voice.wording import pronouns


def send(db, seed, world, now, kind, voice, decision=None, news=None, cause=None, **gaps):
    lines = world["voice"]["texts"][voice]
    recent = [r[0] for r in db.execute("SELECT line FROM text WHERE voice = ? ORDER BY id DESC LIMIT ?", (voice, len(lines) - 1))]
    fresh = [i for i in range(len(lines)) if i not in recent[:max(1, len(lines) // 2)]] or [0]
    line = fresh[int(draw(seed, now, voice, "wording") * len(fresh))]
    words = lines[line].format(news=news["words"] if news else "", **gaps)
    event = add_event(db, now, "text", f"{pronouns(world)['they']}: {words}", {}, decision, cause)
    text = db.execute("INSERT INTO text (minute, sender, kind, words, voice, line, news_id, event_id)"
                      " VALUES (?, 'me', ?, ?, ?, ?, ?, ?)",
                      (now, kind, words, voice, line, news["id"] if news else None, event)).lastrowid
    if kind in ("share", "catch_up") and news:
        db.execute("UPDATE news SET told_at = ?, heard_at = NULL WHERE id = ?", (now, news["id"]))
    pretend_friend.maybe_answer(db, seed, world, now, kind, text)
    return event


def tell_someone_else(db, now, person, cause):
    """Good news does not wait for one friend: others hear it when they meet."""
    news = db.execute("SELECT * FROM news WHERE told_other IS NULL AND weight >= 0.4 AND minute > ?"
                      " AND event_id NOT IN (SELECT id FROM event WHERE kind IN ('stirred', 'face')) ORDER BY weight DESC, id",
                      (now - 5 * DAY,)).fetchone()
    if news and person != "you":
        db.execute("UPDATE news SET told_other = ? WHERE id = ?", (person, news["id"]))
        what = db.execute("SELECT text FROM event WHERE id = ?", (news["event_id"],)).fetchone()[0]
        add_event(db, now, "told_other", f"tells {person} the news: {what}", {"mark": "listened", "with": person}, cause_id=cause)
