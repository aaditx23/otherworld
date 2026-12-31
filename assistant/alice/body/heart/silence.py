"""When you do not answer: letting go, hurt and worry."""

from body.brain import lessons
from body.diary.record import add_event
from body.heart.feelings import feel
from body.heart.friendship import change
from body.brain.memory import remembered
from body.outside.clock import DAY, HOUR
from body.voice.wording import pronouns, say_it


def stop_waiting(db, world, profile, us, now):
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
        change(db, now, us, "trust", -0.05 * news["weight"])
        note = add_event(db, now, "friend", f"stops waiting for you to answer about: {news['words']}",
                         {"because": f"it mattered {news['weight']:.0%} to {me['them']}, and {me['they']} {me['have']} been let down {before} times in the last 40 days",
                          **remembered(say_it(world, "memories", "ignored", news=news["words"]), news["words"], 0.7 * news["weight"], -1)},
                         cause_id=news["event_id"])
        feel(db, now, "hurt", sting, f"you never answered: {news['words']}", note)
    quiet_for_you = us["ignored"] * DAY > max(3 * DAY, 8 * us["usual_wait"])
    if quiet_for_you and worry_first and us["waiting"] and not db.execute(
            "SELECT 1 FROM feeling WHERE why = 'you have gone quiet' AND minute > ?", (us["waiting"][0]["minute"],)).fetchone():
        note = add_event(db, now, "friend", "starts to worry, because this is not like you",
                         {"because": f"you usually answer within {us['usual_wait'] / HOUR:.1f} hours and it has been {us['ignored']:.0f} days"})
        feel(db, now, "worried", 0.6 * us["bond"]["closeness"], "you have gone quiet", note)
