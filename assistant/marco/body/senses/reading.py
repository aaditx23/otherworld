"""Reading what you wrote, and what it does to the friendship."""

from body.brain import memory
from body.brain.memory import remembered
from body.diary.record import add_event
from body.heart.feelings import ease, feel
from body.heart.friendship import change
from body.outside.chance import draw
from body.outside.clock import DAY
from body.voice.speak import send
from body.voice.wording import pronouns, say_it


def read_and_answer(db, seed, world, state, us, now, unread):
    db.execute("UPDATE text SET read_at = ? WHERE sender = 'you' AND read_at IS NULL", (now,))
    message, me = unread[-1], pronouns(world)
    tone, cause, wait = message["kind"], message["event_id"], max(m["wait"] or 0 for m in unread)
    state["needs"]["company"] = min(1.0, state["needs"]["company"] + 0.04)
    before = message["minute"] - unread[0]["minute"]
    gone = max(wait - before, 0) / DAY
    pending = db.execute("SELECT * FROM news WHERE told_at IS NOT NULL AND heard_at IS NULL ORDER BY weight DESC, id").fetchall()
    matter = pending[0]["weight"] if pending else 0
    db.execute("UPDATE news SET heard_at = ? WHERE told_at IS NOT NULL AND heard_at IS NULL", (now,))
    hurt, voice = us["total"]["hurt"], "answer_warm"

    if tone == "warm":
        voice = "answer_gentle" if us["total"]["worried"] > 0.35 else "answer_thaw" if hurt >= 0.2 else voice
        ease(db, us, now, keep=0.8, half_life=5)
        change(db, now, us, "closeness", 0.004 + 0.01 * matter)
        change(db, now, us, "trust", 0.03 * matter if gone < 1 else 0.005)
        change(db, now, us, "teasing", 0.003)
        if matter:
            feel(db, now, "happy", 0.5 * matter, f"you were happy for {me['them']}: {pending[0]['words']}", cause)
    elif tone == "flat":
        voice = "answer_flat"
        change(db, now, us, "teasing", -0.005)
        change(db, now, us, "closeness", -0.003)
        if matter >= 0.35:
            change(db, now, us, "trust", -0.03 * matter)
            note = add_event(db, now, "friend", "feels brushed off", remembered(
                say_it(world, "memories", "brushed_off", news=pending[0]["words"]), pending[0]["words"], 0.6 * matter, -1), cause_id=cause)
            feel(db, now, "hurt", 0.45 * matter, f"you barely reacted to: {pending[0]['words']}", note)
    elif tone == "sorry":
        # Small things are over at once. Bigger ones depend on who it is, on trust, and on the day.
        quick = hurt < 0.12 or draw(seed, now, "forgives") < us["bond"]["forgiving"] * us["bond"]["trust"] * (1.5 - hurt) / (1 + gone / 15)
        voice = "answer_sorry_quick" if quick else "answer_sorry_slow"
        ease(db, us, now, keep=0.1 if quick else 0.65, half_life=1 if quick else 2 / (0.5 + us["bond"]["forgiving"]))
        change(db, now, us, "forgiving", 0.01)
        change(db, now, us, "trust", 0.01)
        if hurt >= 0.12:
            text = "forgives you on the spot" if quick else "accepts your apology, but needs a little time"
            add_event(db, now, "friend", text, remembered(say_it(world, "memories", "sorry"), "sorry apology", 0.5, 1), cause_id=cause)
    elif tone == "hard_time":
        voice = "answer_hard_time"
        ease(db, us, now, keep=0.1, half_life=1)
        change(db, now, us, "closeness", 0.02)
        change(db, now, us, "trust", 0.03)
        note = add_event(db, now, "friend", "stops being upset and starts worrying about you" if hurt >= 0.12
                         else "worries about you", {}, cause_id=cause)
        feel(db, now, "worried", 0.8, f"you told {me['them']} things are hard", note)
    elif tone == "good_news":
        voice = "answer_good_news"
        ease(db, us, now, keep=0.7, half_life=4)
        change(db, now, us, "closeness", 0.012)
        feel(db, now, "happy", 0.5, "your good news", cause)

    if gone >= 3 or (not us["waiting"] and silence_before(db, message) >= 5):
        if tone in ("warm", "flat"):
            voice = "answer_guarded" if hurt >= 0.25 else "answer_glad"
        away = max(gone, silence_before(db, message))
        note = add_event(db, now, "friend", f"is glad to hear from you after {away:.0f} days"
                         + (", and a bit guarded" if hurt >= 0.25 else ""), remembered(
            say_it(world, "memories", "came_back", days=f"{away:.0f}"), "gone away back", min(0.8, 0.2 + 0.02 * away), 1), cause_id=cause)
        feel(db, now, "relieved", min(0.8, 0.1 * away * us["bond"]["closeness"]), "you came back", note)
        db.execute("DELETE FROM feeling WHERE name = 'worried' AND why LIKE '%gone quiet%'")
        # Everything that mattered and never got an answer is worth telling again.
        db.execute("UPDATE news SET told_at = NULL, saved = 1 WHERE weight >= 0.4 AND minute > ? AND (let_go = 1 OR told_at IS NULL)",
                   (now - 60 * DAY,))
    plan = db.execute("SELECT * FROM your_plan WHERE event_id = ?", (cause,)).fetchone()
    if plan and tone != "hard_time":
        voice = "answer_plan"                           # you first, their own news later
    phone = us["phone"]
    if phone["chat_left"] <= 0 and (wait or us["silence"] > 0.1 or len(unread) > 0) and not recently_said_bye(db, now):
        phone["chat_left"] = 1 + int((1 + 6 * us["talkative"]) * (0.3 + draw(seed, now, "chat length")) * (1 - min(0.8, hurt)))
    if plan or tone in ("sorry", "hard_time", "good_news"):
        phone["chat_left"] = max(1, phone["chat_left"])           # these always deserve an answer
    if phone["chat_left"] > 0:
        phone["chat_left"] -= 1
        ending = phone["chat_left"] == 0 and voice == "answer_warm"
        also = db.execute("SELECT * FROM news WHERE told_at IS NULL AND saved = 0 AND minute > ? ORDER BY weight DESC, id",
                          (now - 3 * DAY,)).fetchone()
        reminded = None
        said = set(memory.tags(message["words"]))
        if voice == "answer_warm" and said:             # do your words bring something back?
            reminded = next((m for m in memory.recall(db, now, cue=message["words"], most=4) if m["parts"]["fits"] > 0.5
                             and message["words"] not in m["words"]          # not just what you said, again
                             and (m["recalls"] == 0 or now - m["recalled_at"] > 3 * DAY)), None)
        if reminded:
            memory.renew(db, now, reminded["id"])
            send(db, seed, world, now, "answer", "recall", news={"id": None, "words": reminded["words"]}, cause=cause)
        elif voice == "answer_plan":
            send(db, seed, world, now, "answer", voice, cause=cause, plan=plan["words"])
        elif voice == "answer_warm" and not ending and also and draw(seed, now, "speaking of which") < 0.5:
            send(db, seed, world, now, "share", "share_also", news=also, cause=cause)
        else:
            send(db, seed, world, now, "bye" if ending else "answer", "bye" if ending else voice, cause=cause)
    db.execute("UPDATE phone SET chat_left = ? WHERE person_id = 1", (phone["chat_left"],))


def silence_before(db, message):
    earlier = db.execute("SELECT max(minute) FROM text WHERE sender = 'you' AND id < ?", (message["id"],)).fetchone()[0]
    started = db.execute("SELECT started FROM phone").fetchone()[0]
    return (message["minute"] - (earlier if earlier is not None else started)) / DAY


def recently_said_bye(db, now):
    return db.execute("SELECT 1 FROM text WHERE kind = 'bye' AND minute > ?", (now - 45,)).fetchone() is not None
