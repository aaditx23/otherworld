"""Deciding to text you.

Something real always lies behind a text: news, missing you, worry, or a playful mood.
"""

import json
import math

from body.brain import memory
from body.brain.choose import pick
from body.brain.news import freshness, something_shared
from body.diary.record import pack
from body.outside.chance import draw
from body.outside.clock import DAY, HOUR, hour_of
from body.voice.speak import send
from body.voice.wording import say_it


def reasons_to_text(db, seed, state, us, now, profile):
    bond, hurt, options = us["bond"], us["total"]["hurt"], []

    def add(kind, about=None, **parts):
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
    if since("worry") > 0.8 * (1 + 2 * len(us["waiting"])) and us["total"]["worried"] > 0.1:
        add("worry", worry=90 * us["total"]["worried"])
    add("tease", playful=40 * bond["teasing"] * draw(seed, now, "playful") * (1 + 0.5 * us["mood"]), hurt=-30 * hurt,
        worry=-60 * us["total"]["worried"])

    plan = db.execute("SELECT * FROM your_plan WHERE due <= ? AND asked_at IS NULL ORDER BY due, id", (now,)).fetchone()
    if plan:
        add("plan", dict(plan), caring=60, hurt=-20 * hurt)
    if since("remember") > 5 and draw(seed, now, "drifts off") < 0.2:
        old = something_shared(db, seed, now)
        if old:
            add("remember", old, nostalgia=34 * old["importance"], missing=20 * us["missing"], exactly_a_month_or_year=25 * old["anniversary"],
                hurt=-30 * hurt, worry=-40 * us["total"]["worried"])

    hour, work = hour_of(now), state["doing"] and state["doing"]["option"] == "work"
    unanswered = min(4, sum(math.exp(-(now - t["minute"]) / DAY / 5) for t in us["waiting"]))
    lately = db.execute("SELECT count(*) FROM text WHERE sender = 'me' AND minute > ?", (now - 2 * HOUR,)).fetchone()[0]
    add("not now", quiet=44 - 12 * us["talkative"], unanswered=7 * unanswered, working=6 if work else 0,
        late=20 if hour >= 22.5 or hour < 7 else 0, just_wrote=5 * min(3, lately))
    return options


def maybe_text(db, seed, world, profile, state, us, now):
    options = reasons_to_text(db, seed, state, us, now, profile)
    chosen = pick(seed, now, options, 5, "text")
    if chosen["option"] == "not now":
        return
    kind, news, hurt = chosen["option"], chosen["news"], us["total"]["hurt"]
    situation = {"friend": {**us["bond"], "missing you": us["missing"], "hurt": hurt, "mood": us["mood"], "talkative today": us["talkative"] / 2.5},
                 "silence": us["silence"]}
    slim = [{k: v for k, v in o.items() if k != "news"} for o in options]
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps(situation), pack(slim), kind)).lastrowid
    voice, gaps = kind, {}
    if kind == "share":
        voice = ("catch_up" if news["saved"] else "share_guarded" if hurt >= 0.3 else "share_bad" if not news["good"]
                 else "share_big" if news["weight"] >= 0.6 else "share_good")
    elif kind == "follow_up" and not news["good"]:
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
    send(db, seed, world, now, kind, voice, decision, news, **gaps)
