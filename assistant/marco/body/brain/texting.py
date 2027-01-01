"""Deciding to text you.

Something real always lies behind a text: news, missing you, worry, or a playful mood.
"""

import json
import math

from body.brain import memory
from body.brain.choose import pick
from body.brain.news import freshness, something_shared
from body.diary.record import add_event, pack
from body.heart.feelings import make_up, urge_parts, urges
from body.heart.nature import pulls
from body.heart.secrets import kept_from, own_up, still_weighs
from body.heart.showing import show_or_hide, upset_you_can_see, what_there_is_to_show
from body.heart.sides import acted_on, more_than_most
from body.heart.temper import WEIGHS, sorry_for
from body.outside.chance import draw
from body.outside.clock import DAY, HOUR, hour_of
from body.voice.speak import send
from body.voice.wording import say_it


WRITES = {"share": {"reach_out": 1}, "miss": {"reach_out": 1}, "remember": {"reach_out": 1}, "tease": {"play": 1}}     # what a text holds for a feeling


def reasons_to_text(db, seed, world, state, us, now, profile):
    bond, hurt, options, moods = us["bond"], us["upset"], [], urges(profile, us["feelings"])

    def add(kind, about=None, **parts):
        crossed, deep = pulls(profile, kind)
        if crossed and kind != "not now":
            options.append({"option": kind, "blocked": crossed})
            return
        parts |= deep | urge_parts(moods, WRITES.get(kind, {}))
        parts = {k: round(v, 2) for k, v in parts.items() if round(v, 2)}
        options.append({"option": kind, "parts": parts, "score": round(sum(parts.values()), 2), "news": about})

    def since(kind):
        last = db.execute("SELECT max(minute) FROM text WHERE sender = 'me' AND kind = ?", (kind,)).fetchone()[0]
        return (now - last) / DAY if last is not None else 99

    untold = db.execute("SELECT * FROM news WHERE told_at IS NULL AND minute > ? ORDER BY weight DESC, id",
                        (now - 60 * DAY,)).fetchall()
    best = max(untold, key=lambda n: (n["weight"] * freshness(n, now), -n["id"]), default=None)
    if best:
        add("share", dict(best), excitement=90 * best["weight"] * freshness(best, now), trust=20 * (bond["trust"] - 0.7), hurt=-25 * hurt)
    told = db.execute("SELECT * FROM news WHERE told_at IS NOT NULL AND heard_at IS NULL AND let_go = 0 ORDER BY weight DESC, id").fetchone()
    if told and told["told_at"] < now:
        nudges = db.execute("SELECT count(*), max(minute) FROM text WHERE kind = 'follow_up' AND news_id = ?", (told["id"],)).fetchone()
        waited = now - max(told["told_at"], nudges[1] or 0)
        enough = (20 + 1.5 * us["usual_wait"]) * (1.45 - profile["traits"]["neuroticism"]) * (1 + 3 * nudges[0])
        if waited > enough and nudges[0] < (2 if told["weight"] >= 0.6 else 1 if told["weight"] >= 0.4 else 0):
            add("follow_up", dict(told), excitement=35 + 45 * told["weight"], hurt=-30 * hurt)
    if since("miss") > 1.5 * (1 + len(us["waiting"])):
        add("miss", missing=62 * us["missing"], hurt=-15 * hurt)
    if since("worry") > 0.8 * (1 + 2 * len(us["waiting"])) and us["worried"] > 0.1:
        add("worry", worry=90 * us["worried"])
    add("tease", playful=40 * bond["teasing"] * draw(seed, now, "playful") * (1 + 0.5 * us["mood"]), hurt=-30 * hurt,
        worry=-60 * us["worried"])

    guilt = sorry_for(us["feelings"], "you")
    if guilt >= WEIGHS and since("apology") > 1 and "apology" in world["voice"]["texts"]:
        add("apology", guilty=40 + 60 * guilt, pride=-35 * profile["sides"].get("vanity", 0), humility=15 * profile["sides"].get("humility", 0), hurt=-20 * hurt)

    texts, kinds = world["voice"]["texts"], profile["makeup"]["feelings"]
    inside = what_there_is_to_show(db, profile, us["feelings"], now, "you")
    if inside and inside["pleasant"] < 0 and since("confide") > 1 and "tell_low" in texts:
        add("confide", None, weighs=70 * inside["now"], trust=40 * (bond["trust"] - 0.6), private=-30 * kinds[inside["name"]].get("private", 0), hurt=-15 * hurt)
    secrets = [s for s in kept_from(db, "you") if s["words"]]
    if secrets and since("own_up") > 3 and "own_up" in texts:
        secret = max(secrets, key=lambda s: (still_weighs(us["feelings"], s), s["weight"], s["id"]))
        guilt = still_weighs(us["feelings"], secret)
        if guilt or (now - secret["minute"] > 60 * DAY and draw(seed, now, "never told you") < 0.05):     # some things only come out much later
            add("own_up", dict(secret), **({"guilty": 70 * guilt} if guilt else {"long_ago": 38}), honesty=50 * more_than_most(profile, "honesty"),
                trust=40 * (bond["trust"] - 0.6), cowardice=-30 * more_than_most(profile, "cowardice"), hurt=-25 * hurt)

    plan = db.execute("SELECT * FROM your_plan WHERE due <= ? AND asked_at IS NULL ORDER BY due, id", (now,)).fetchone()
    if plan:
        add("plan", dict(plan), caring=60, hurt=-20 * hurt)
    if since("remember") > 5 and draw(seed, now, "drifts off") < 0.2:
        old = something_shared(db, seed, now)
        if old:
            add("remember", old, nostalgia=34 * old["importance"], missing=20 * us["missing"], exactly_a_month_or_year=25 * old["anniversary"],
                hurt=-30 * hurt, worry=-40 * us["worried"])

    hour, work = hour_of(now), state["doing"] and state["doing"]["option"] == "work"
    unanswered = min(4, sum(math.exp(-(now - t["minute"]) / DAY / 5) for t in us["waiting"]))
    lately = db.execute("SELECT count(*) FROM text WHERE sender = 'me' AND minute > ?", (now - 2 * HOUR,)).fetchone()[0]
    add("not now", quiet=44 - 12 * us["talkative"], unanswered=7 * unanswered, working=6 if work else 0,
        late=20 if hour >= 22.5 or hour < 7 else 0, just_wrote=5 * min(3, lately))
    return options


def maybe_text(db, seed, world, profile, state, us, now):
    options = reasons_to_text(db, seed, world, state, us, now, profile)
    chosen = pick(seed, now, options, 5, "text")
    if chosen["option"] == "not now":
        return
    kind, news, hurt = chosen["option"], chosen["news"], upset_you_can_see(db, us["feelings"])
    situation = {"friend": {**us["bond"], "missing you": us["missing"], "upset": us["upset"], "mood": us["mood"], "talkative today": us["talkative"] / 2.5},
                 "silence": us["silence"]}
    slim = [{k: v for k, v in o.items() if k != "news"} for o in options]
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps(situation), pack(slim), kind)).lastrowid
    if kind == "confide":                                 # reaching for the phone is one thing, saying it another
        face = show_or_hide(db, seed, profile, us, state, now, "you", us["bond"]["closeness"], asked=0.7)
        return send_face(db, seed, world, now, face, "miss", decision) if face else None
    if kind == "own_up":
        return tell_you(db, seed, world, profile, us, now, news, decision, late=not still_weighs(us["feelings"], news))
    voice, gaps = kind, {}
    from_the_past = news and "event_id" in news and db.execute(
        "SELECT 1 FROM event WHERE id = ? AND kind = 'stirred'", (news["event_id"],)).fetchone()
    if kind == "share":
        voice = ("open_up" if from_the_past else "catch_up" if news["saved"] else "share_guarded" if hurt >= 0.3 else "share_bad" if not news["good"]
                 else "share_big" if news["weight"] >= 0.6 else "share_good")
    elif kind == "follow_up" and (from_the_past or not news["good"]):
        voice = "follow_up_sad"
    elif kind == "follow_up" and news["told_other"]:
        voice, gaps = "follow_up_told", {"other": news["told_other"]}
    elif kind == "follow_up" and news["weight"] < 0.6:
        voice = "follow_up_small"
    elif kind == "miss" and hurt >= 0.25:
        voice = "miss_guarded"
    elif kind == "worry" and us["ignored"] > 2:
        voice = "worry_silent"
    elif kind == "plan":
        db.execute("UPDATE your_plan SET asked_at = ? WHERE id = ?", (now, news["id"]))
        gaps, news = {"plan": news["words"]}, None
    elif kind == "remember":
        voice = "remember_missed" if news["missed"] else "remember_date" if news["anniversary"] else "remember"
        memory.renew(db, now, news["memory_id"])
        happened = db.execute("SELECT minute FROM news WHERE id = ?", (news["id"],)).fetchone()[0]
        gaps = {"ago": say_it(world, "ago", "year" if now - happened > 300 * DAY else "month")}
    elif kind == "apology":
        make_up(db, us, now, "you")
        add_event(db, now, "friend", "says sorry to you", {"because": "it still weighed", **acted_on(profile, "humility", 0.4, "you")}, decision)
    send(db, seed, world, now, kind, voice, decision, news, **gaps)


def send_face(db, seed, world, now, face, kind, decision=None, cause=None):
    """Put into words what you get to see. Returns False if this voice has no words for it."""
    told = face["way"] == "say_it"
    voice = f"tell_{face['says']}" if told else "hide_fond" if face["says"] == "fond" else face["way"]
    if voice not in world["voice"]["texts"]:
        return False                                      # an older life, until it is refreshed
    send(db, seed, world, now, "confide" if told else kind, voice, decision, cause=cause or face["event"])
    if told and face["says"] != "fond":                   # from here on it is news you were told, and how you take it counts
        words = db.execute("SELECT words FROM text ORDER BY id DESC LIMIT 1").fetchone()[0]
        db.execute("INSERT INTO news (person_id, event_id, minute, weight, good, words, told_at) VALUES (1, ?, ?, ?, 0, ?, ?)",
                   (face["event"], now, round(0.35 + 0.4 * face["feeling"]["now"], 2), words, now))
    return True


def tell_you(db, seed, world, profile, us, now, secret, decision=None, cause=None, late=False):
    event = own_up(db, profile, now, us["feelings"], "you", us["bond"]["closeness"], secret, decision, cause)
    news = db.execute("INSERT INTO news (person_id, event_id, minute, weight, good, words, told_at) VALUES (1, ?, ?, ?, 0, ?, ?)",
                      (event, now, round(0.4 + 0.4 * secret["weight"], 2), secret["words"], now)).lastrowid
    send(db, seed, world, now, "own_up", "own_up_late" if late else "own_up", decision, {"id": news, "words": secret["words"]}, cause=event)
