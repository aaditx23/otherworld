"""When you do not answer: letting go, hurt and worry."""

from body.brain import lessons
from body.diary.record import add_event
from body.heart.friendship import change
from body.heart.meaning import take
from body.heart.nature import touch
from body.brain.memory import remembered
from body.outside.clock import DAY, HOUR
from body.voice.wording import pronouns, say_it


def stop_waiting(db, seed, world, profile, us, state, now):
    """After a while an answer is no longer expected. That is remembered, and it counts."""
    me = pronouns(world)
    worry_first = us["usual_wait"] < 8 * HOUR and us["bond"]["trust"] > 0.5
    for news in db.execute("SELECT * FROM news WHERE told_at IS NOT NULL AND heard_at IS NULL AND let_go = 0 AND told_at < ?",
                           (now - max(1.5 * DAY, 3 * us["usual_wait"]),)).fetchall():
        db.execute("UPDATE news SET let_go = 1 WHERE id = ?", (news["id"],))
        if news["weight"] < 0.35:
            continue                                      # a dog with a baguette is not worth a grudge
        before = db.execute("SELECT count(*) FROM feeling WHERE name = 'hurt' AND minute > ?", (now - 40 * DAY,)).fetchone()[0]
        benefit = 0.6 * us["bond"]["trust"] if before == 0 else 0.2 * us["bond"]["trust"]
        benefit += 0.15 * lessons.has_learned(db, "big moments")       # what life has taught about you colours it
        sting = news["weight"] * (1 - max(0, benefit)) * (0.6 + 0.8 * profile["traits"]["neuroticism"]) * us["bond"]["closeness"]
        note = add_event(db, now, "friend", f"stops waiting for you to answer about: {news['words']}",
                         {"because": f"it mattered {news['weight']:.0%} to {me['them']}, and {me['they']} {me['have']} been let down {before} times in the last 40 days",
                          "mark": "let_down", "with": "you",
                          **remembered(say_it(world, "memories", "ignored", news=news["words"]), news["words"], 0.7 * news["weight"], -1)},
                         cause_id=news["event_id"])
        sting *= touch(db, profile, us, now, note, "let_down")
        taken = take(db, seed, profile, us, state, now, "let_down", sting, f"you never answered: {news['words']}", note, "you")
        change(db, now, us, "trust", -0.05 * news["weight"] * taken.get("trust", 1))
    quiet_for_you = us["ignored"] * DAY > max(3 * DAY, 8 * us["usual_wait"])
    if quiet_for_you and worry_first and us["waiting"] and not db.execute(
            "SELECT 1 FROM event WHERE kind = 'friend' AND text LIKE 'starts to worry%' AND minute > ?", (us["waiting"][0]["minute"],)).fetchone():
        note = add_event(db, now, "friend", "starts to worry, because this is not like you",
                         {"because": f"you usually answer within {us['usual_wait'] / HOUR:.1f} hours and it has been {us['ignored']:.0f} days",
                          "mark": "gone_quiet", "with": "you"})
        take(db, seed, profile, us, state, now, "gone_quiet", 0.6 * us["bond"]["closeness"] * touch(db, profile, us, now, note, "gone_quiet"),
             "you have gone quiet", note, "you")
