"""Reading what you wrote, and what it does to the friendship."""

from body.brain import memory
from body.brain.memory import remembered
from body.brain.texting import send_face, tell_you
from body.diary.record import add_event
from body.heart.feelings import ease, reset, reshape
from body.heart.friendship import change
from body.heart.meaning import take
from body.heart.nature import touch
from body.heart.secrets import behind
from body.heart.showing import let_slip, show_or_hide, upset_you_can_see
from body.heart.sides import acted_on
from body.heart.temper import behind_it, hold_back, snaps
from body.outside.chance import draw
from body.outside.clock import DAY
from body.voice.speak import send
from body.voice.wording import pronouns, say_it


def read_and_answer(db, seed, world, profile, state, us, now, unread):
    db.execute("UPDATE text SET read_at = ? WHERE sender = 'you' AND read_at IS NULL", (now,))
    message, me = unread[-1], pronouns(world)
    tone, cause, wait = message["kind"], message["event_id"], max(m["wait"] or 0 for m in unread)
    state["needs"]["company"] = min(1.0, state["needs"]["company"] + 0.04)
    before = message["minute"] - unread[0]["minute"]
    gone = max(wait - before, 0) / DAY
    pending = db.execute("SELECT * FROM news WHERE told_at IS NOT NULL AND heard_at IS NULL ORDER BY weight DESC, id").fetchall()
    opened = [n for n in pending if db.execute("SELECT kind FROM event WHERE id = ?", (n["event_id"],)).fetchone()[0] == "face"]
    pending = [n for n in pending if n not in opened]
    matter = pending[0]["weight"] if pending else 0
    db.execute("UPDATE news SET heard_at = ? WHERE told_at IS NOT NULL AND heard_at IS NULL", (now,))
    hurt, voice, texts = us["upset"], "answer_warm", world["voice"]["texts"]
    seen = upset_you_can_see(db, us["feelings"])          # what can be read between the lines

    def means(what, weight, why, event):
        return take(db, seed, profile, us, state, now, what, weight, why, event, "you")

    if tone in ("warm", "ask"):
        voice = "answer_gentle" if us["worried"] > 0.35 else "answer_thaw" if seen >= 0.2 else voice
        ease(db, us, now, keep=0.8, half_life=5)
        change(db, now, us, "closeness", 0.004 + 0.01 * matter)
        change(db, now, us, "trust", 0.03 * matter if gone < 1 else 0.005)
        change(db, now, us, "teasing", 0.003)
        if matter:
            if matter >= 0.35:
                add_event(db, now, "heard", f"is glad you cared about: {pending[0]['words']}", {"mark": "kindness", "with": "you"}, cause_id=cause)
            means("cared", 0.5 * matter, f"you were happy for {me['them']}: {pending[0]['words']}", cause)
    elif tone == "flat":
        voice = "answer_flat"
        change(db, now, us, "teasing", -0.005)
        change(db, now, us, "closeness", -0.003)
        if matter >= 0.35:
            note = add_event(db, now, "friend", "feels brushed off", remembered(
                say_it(world, "memories", "brushed_off", news=pending[0]["words"]), pending[0]["words"], 0.6 * matter, -1)
                | {"mark": "let_down", "with": "you"}, cause_id=cause)
            taken = means("brushed_off", 0.45 * matter * touch(db, profile, us, now, note, "let_down"), f"you barely reacted to: {pending[0]['words']}", note)
            change(db, now, us, "trust", -0.03 * matter * taken.get("trust", 1))
    elif tone == "sorry":
        # Small things are over at once. Bigger ones depend on who it is, on trust, and on the day.
        taken = means("your_apology", min(0.6, hurt), "you said sorry", cause) if hurt >= 0.12 else {}
        quick = hurt < 0.12 or draw(seed, now, "forgives") < (us["bond"]["forgiving"] * us["bond"]["trust"] * (1.5 - hurt)
                                                              * taken.get("forgives", 1) / (1 + gone / 15))
        voice = "answer_sorry_quick" if quick else "answer_sorry_slow"
        ease(db, us, now, keep=0.1 if quick else 0.65, half_life=1 if quick else 2 / (0.5 + us["bond"]["forgiving"]))
        change(db, now, us, "forgiving", 0.01)
        change(db, now, us, "trust", 0.01)
        if hurt >= 0.12:
            text = "forgives you on the spot" if quick else "accepts your apology, but needs a little time"
            add_event(db, now, "friend", text, remembered(say_it(world, "memories", "sorry"), "sorry apology", 0.5, 1)
                      | {"mark": "kindness", "with": "you"}, cause_id=cause)
    elif tone == "hard_time":
        voice = "answer_hard_time"
        ease(db, us, now, keep=0.1, half_life=1)
        change(db, now, us, "closeness", 0.02)
        change(db, now, us, "trust", 0.03)
        note = add_event(db, now, "friend", "stops being upset and starts worrying about you" if hurt >= 0.12
                         else "worries about you", {"mark": "kindness", "with": "you"}, cause_id=cause)
        means("your_hard_time", 0.8, f"you told {me['them']} things are hard", note)
    elif tone == "good_news":
        voice = "answer_good_news"
        ease(db, us, now, keep=0.7, half_life=4)
        change(db, now, us, "closeness", 0.012)
        means("your_good_news", 0.5, "your good news", cause)

    if gone >= 3 or (not us["waiting"] and silence_before(db, message) >= 5):
        if tone in ("warm", "flat", "ask"):
            voice = "answer_guarded" if seen >= 0.25 else "answer_glad"
        away = max(gone, silence_before(db, message))
        note = add_event(db, now, "friend", f"is glad to hear from you after {away:.0f} days"
                         + (", and a bit guarded" if hurt >= 0.25 else ""), remembered(
            say_it(world, "memories", "came_back", days=f"{away:.0f}"), "gone away back", min(0.8, 0.2 + 0.02 * away), 1)
            | {"mark": "came_back", "with": "you"}, cause_id=cause)
        means("came_back", min(0.8, 0.1 * away * us["bond"]["closeness"]), "you came back", note)
        for f in us["feelings"]:                        # nothing to worry about any more
            if f["about"] == "you" and f["why"] == "you have gone quiet":
                reset(db, f, now, 0, f["half_life"])
        # Everything that mattered and never got an answer is worth telling again.
        db.execute("UPDATE news SET told_at = NULL, saved = 1 WHERE weight >= 0.4 AND minute > ? AND (let_go = 1 OR told_at IS NULL)"
                   " AND event_id NOT IN (SELECT id FROM event WHERE kind = 'face')",
                   (now - 60 * DAY,))
    if opened:
        voice = how_it_was_received(db, world, us, now, opened[0], tone, cause, means, voice, late=gone >= 3)
    plan = db.execute("SELECT * FROM your_plan WHERE event_id = ?", (cause,)).fetchone()
    if plan and tone != "hard_time":
        voice = "answer_plan"                           # you first, their own news later
    elif tone in ("warm", "flat", "sorry", "ask") and "snap" in world["voice"]["texts"] and snaps(
            db, seed, profile, now, us["feelings"], "you", us["bond"]["closeness"]):
        voice = "snap"
        add_event(db, now, "friend", "snaps at you", {"because": behind_it(us["feelings"], "you"), **acted_on(
            profile, "temper", (0.5 + 0.5 * us["bond"]["closeness"]) * (0.5 if tone == "flat" else 1), "you", us["bond"]["closeness"])}, cause_id=cause)
        for f in us["feelings"]:
            if f["name"] == "angry":                    # it is out now
                reset(db, f, now, 0.5 * f["now"], f["half_life"])
    elif tone in ("warm", "flat", "ask"):
        hold_back(db, profile, now, us["feelings"], "you", cause)
    phone = us["phone"]
    if phone["chat_left"] <= 0 and (wait or us["silence"] > 0.1 or len(unread) > 0) and not recently_said_bye(db, now):
        phone["chat_left"] = 1 + int((1 + 6 * us["talkative"]) * (0.3 + draw(seed, now, "chat length")) * (1 - min(0.8, hurt)))
    if plan or voice == "snap" or tone in ("sorry", "hard_time", "good_news", "ask") or opened:
        phone["chat_left"] = max(1, phone["chat_left"])           # these always deserve an answer
    if phone["chat_left"] > 0:
        phone["chat_left"] -= 1
        if tone in ("warm", "ask") and not plan and not opened and voice != "snap" and show_something(
                db, seed, world, profile, state, us, now, tone == "ask", cause):
            return db.execute("UPDATE phone SET chat_left = ? WHERE person_id = 1", (phone["chat_left"],))
        if tone == "ask" and voice in ("answer_warm", "answer_glad") and "answer_asked" in texts:
            voice = "answer_asked"
        ending = phone["chat_left"] == 0 and voice == "answer_warm"
        also = db.execute("SELECT * FROM news WHERE told_at IS NULL AND saved = 0 AND minute > ?"
                          " AND event_id NOT IN (SELECT id FROM event WHERE kind = 'stirred') ORDER BY weight DESC, id",
                          (now - 3 * DAY,)).fetchone()
        reminded = None
        said = set(memory.tags(message["words"]))
        if voice == "answer_warm" and said:             # do your words bring something back?
            reminded = next((m for m in memory.recall(db, now, cue=message["words"], most=4, trust=us["bond"]["trust"]) if m["parts"]["fits"] > 0.5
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


def show_something(db, seed, world, profile, state, us, now, asked, cause):
    """Talking to you with something going on inside. Returns whether the answer became about that."""
    texts, close = world["voice"]["texts"], us["bond"]["closeness"]
    if not asked and "slip" in texts and let_slip(db, seed, profile, now, us["feelings"], "you", cause):
        return bool(send(db, seed, world, now, "slip", "slip", cause=cause))
    face = show_or_hide(db, seed, profile, us, state, now, "you", close, cause, asked=int(asked))
    if not face:
        return False
    secret = behind(db, face["feeling"], "you") if face["way"] == "say_it" and "own_up" in texts else None
    if secret:
        return tell_you(db, seed, world, profile, us, now, secret, cause=face["event"]) or True
    return send_face(db, seed, world, now, face, "answer", cause=cause)


def how_it_was_received(db, world, us, now, told, tone, cause, means, voice, late):
    """They showed you something. What you do with that decides whether they will again."""
    kind, me = "judged" if tone == "flat" else "understood", pronouns(world)
    text = "you hardly reacted when it took courage to say" if kind == "judged" else f"you listened when {me['they']} told you something hard to say"
    words = world["voice"]["memories"].get(kind)
    event = add_event(db, now, "friend", text, {"because": f"{me['they']} had told you: {told['words']}", "mark": "let_down" if kind == "judged" else "kindness", "with": "you",
                      **(remembered(words.format(news=told["words"]), told["words"], 0.7 * told["weight"], -1 if kind == "judged" else 1) if words else {})}, cause_id=cause)
    means(kind, told["weight"], text, event)
    change(db, now, us, "trust", -0.05 * told["weight"] if kind == "judged" else 0.05 * told["weight"])
    change(db, now, us, "closeness", -0.01 if kind == "judged" else 0.015)
    if kind == "understood":
        for f in us["feelings"]:
            if db.execute("SELECT 1 FROM shown WHERE feeling_id = ? AND event_id = ?", (f["id"], told["event_id"])).fetchone():
                reshape(db, f, now, keep=0.7)
    better = f"answer_{kind}"
    return better if better in world["voice"]["texts"] and not late and tone in ("warm", "ask", "flat") else voice


def silence_before(db, message):
    earlier = db.execute("SELECT max(minute) FROM text WHERE sender = 'you' AND id < ?", (message["id"],)).fetchone()[0]
    started = db.execute("SELECT started FROM phone").fetchone()[0]
    return (message["minute"] - (earlier if earlier is not None else started)) / DAY


def recently_said_bye(db, now):
    return db.execute("SELECT 1 FROM text WHERE kind = 'bye' AND minute > ?", (now - 45,)).fetchone() is not None
