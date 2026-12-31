"""Lessons: patterns the character could notice, each linked to the events behind it."""

import json
import re

from body.outside.clock import DAY
from body.voice.wording import pronouns, say_it


def lessons(db):
    return db.execute("SELECT * FROM lesson WHERE replaced_at IS NULL ORDER BY strength DESC, id").fetchall()


def has_learned(db, topic):
    row = db.execute("SELECT words, verdict FROM lesson WHERE topic = ? AND replaced_at IS NULL", (topic,)).fetchone()
    return row["verdict"] if row else 0


def settle(db, now, about, topic, words, verdict, weight, sources):
    """Keep one current lesson per topic. An old one is replaced, not erased."""
    old = db.execute("SELECT * FROM lesson WHERE topic = ? AND replaced_at IS NULL", (topic,)).fetchone()
    if old and (old["words"] == words or now - old["minute"] < 30 * DAY):
        return                                          # nobody changes their mind about someone every week
    if old:
        db.execute("UPDATE lesson SET replaced_at = ? WHERE id = ?", (now, old["id"]))
    db.execute("INSERT INTO lesson (person_id, minute, about, topic, words, verdict, strength, sources) VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
               (now, about, topic, words, verdict, weight, json.dumps(sources[-10:])))


def learn_lessons(db, world, now):
    """Patterns anyone could notice in their own life. Every lesson lists the events behind it."""
    lately = now - 90 * DAY
    answers = db.execute("SELECT event_id, kind, wait FROM text WHERE sender = 'you' AND minute > ? ORDER BY minute DESC, id DESC LIMIT 60",
                         (lately,)).fetchall()
    timed = [a for a in answers if a["wait"] is not None]
    if len(timed) >= 8:
        usual_wait = sorted(a["wait"] for a in timed)[len(timed) // 2]
        words, verdict = (("answers_fast", 1) if usual_wait <= 75 else
                          ("answers_same_day", 0.5) if usual_wait <= 600 else
                          ("answers_slowly", 0))
        settle(db, now, "you", "answering", say_it(world, "lessons", words), verdict, 0.6, [a["event_id"] for a in timed])
    big = db.execute("SELECT * FROM news WHERE weight >= 0.4 AND told_at IS NOT NULL AND minute > ? AND (heard_at IS NOT NULL OR let_go = 1)"
                     " ORDER BY id", (now - 150 * DAY,)).fetchall()
    if len(big) >= 5:
        there = sum(1 for n in big if not n["let_go"]) / len(big)
        words, verdict = (("there_for_me", 1) if there >= 0.75 else
                          ("not_there", -1) if there <= 0.35 else
                          ("sometimes_there", 0))
        settle(db, now, "you", "big moments", say_it(world, "lessons", words), verdict, 0.9, [n["event_id"] for n in big])
    if len(answers) >= 20:
        flat = sum(a["kind"] == "flat" for a in answers) / len(answers)
        if flat >= 0.5 or flat <= 0.25:
            settle(db, now, "you", "humour",
                   say_it(world, "lessons", "few_words" if flat >= 0.5 else "gets_my_jokes"), -0.5 if flat >= 0.5 else 1, 0.5,
                   [a["event_id"] for a in answers])
    sorry = db.execute("SELECT event_id FROM text WHERE sender = 'you' AND kind = 'sorry' ORDER BY id").fetchall()
    if len(sorry) >= 2:
        settle(db, now, "you", "making up", say_it(world, "lessons", "says_sorry"), 1, 0.6, [s["event_id"] for s in sorry])
    for name, n, last in db.execute("SELECT name, count(*), max(event_id) FROM goal WHERE status IN ('dropped', 'set aside')"
                                    " GROUP BY name ORDER BY name").fetchall():
        done = db.execute("SELECT 1 FROM goal WHERE name = ? AND status = 'finished'", (name,)).fetchone()
        what = db.execute("SELECT text FROM event WHERE id = ?", (last,)).fetchone()[0]
        what = re.sub(r"^decides to (try again to )?|:.*$", "", what).replace(pronouns(world)["their"] + " own", "my own")
        kind = "managed_after_all" if done else "wanting_not_enough" if n > 1 else "harder_than_it_looks"
        words = say_it(world, "lessons", kind, goal=what, times=n)
        settle(db, now, "me", f"goal {name}", words, 1 if done else -1, 0.7, [last])
    made = db.execute("SELECT event_id FROM goal WHERE kind = 'make' AND status = 'finished' ORDER BY id").fetchall()
    if len(made) >= 3:
        settle(db, now, "me", "making", say_it(world, "lessons", "good_at_making"), 1, 0.7, [m["event_id"] for m in made])
    who = db.execute("SELECT told_other, count(*) AS n FROM news WHERE told_other IS NOT NULL AND minute > ? GROUP BY told_other"
                     " ORDER BY n DESC, told_other LIMIT 1", (lately,)).fetchone()
    if who and who["n"] >= 5:
        settle(db, now, who["told_other"], "confidant", say_it(world, "lessons", "confidant", person=who["told_other"]), 1, 0.5,
               [r[0] for r in db.execute("SELECT event_id FROM news WHERE told_other = ? ORDER BY id", (who["told_other"],))])
