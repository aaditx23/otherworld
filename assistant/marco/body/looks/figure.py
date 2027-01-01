"""The body itself: what living does to it, and what it looks like right now."""

import json

from body.diary.record import add_event
from body.heart.makeup import short_of
from body.looks.own import body_of, things
from body.outside.chance import draw
from body.outside.clock import DAY, HOUR, day_of
from body.outside.town import is_raining, temperature
from body.vitals.illness import is_ill

GROWS = {"hair": 0.042, "beard": 0.04, "unwashed": 1 / 6}     # a day: centimetres, and how much hair needs a wash
HALF_GONE = {"sun": 18, "rough": 25}                          # days
LATELY, USUALLY = 20, 300                                     # half-lives in days. Bodies follow what changed, not what is normal for them
SAD = ("down", "hurt", "ashamed", "lonely", "afraid")
STARTS = {"hair": 0, "hair_liked": 0, "beard": 0, "beard_liked": 0, "weight": 0, "sun": 0.1, "rough": 0.1, "dirt": 0, "unwashed": 0}


def begin(db, character, now):
    """The body someone begins with, and the marks it already has."""
    parts = body_of(character)
    levels = {**STARTS, "rough": parts.get("hands", {}).get("rough", 0.1), "hair": parts.get("hair", {}).get("length", 0),
              "beard": parts.get("beard", {}).get("length", 0)}
    levels["hair_liked"] = parts.get("hair", {}).get("likes_length", levels["hair"])
    levels["beard_liked"] = parts.get("beard", {}).get("likes_length", levels["beard"])
    for name, level in levels.items():
        set_level(db, now, name, level)
    for m in character["looks"].get("marks", []):
        db.execute("INSERT INTO mark (person_id, part, kind, words, story, minute) VALUES (1, ?, 'scar', ?, ?, ?)",
                   (m["part"], m["what"], m.get("story"), now))


def set_level(db, now, name, level):
    db.execute("INSERT INTO figure (person_id, name, level, minute) VALUES (1, ?, ?, ?)"
               " ON CONFLICT (person_id, name) DO UPDATE SET level = excluded.level, minute = excluded.minute", (name, level, now))


def levels_now(db, now):
    levels = {}
    for row in db.execute("SELECT * FROM figure WHERE person_id = 1 ORDER BY name"):
        days = max(0, now - row["minute"]) / DAY
        level = row["level"] * 0.5 ** (days / HALF_GONE[row["name"]]) if row["name"] in HALF_GONE else row["level"] + days * GROWS.get(row["name"], 0)
        levels[row["name"]] = level
    return levels


def add(db, now, levels, name, amount):
    levels[name] = min(1.0, max(0.0, levels[name] + amount))
    set_level(db, now, name, levels[name])


def after_doing(db, seed, world, profile, now, minutes, action, place, cause):
    """What an hour of this does to a body. The world file says so, under body."""
    does, hours, levels = action.get("body", {}), minutes / HOUR, levels_now(db, now)
    for name in ("dirt", "rough"):
        if does.get(name):
            add(db, now, levels, name, does[name] * hours)
    if world["places"][place].get("outdoors") and not is_raining(seed, day_of(now), world):
        add(db, now, levels, "sun", 0.004 * max(0, temperature(seed, day_of(now), world)) * hours)
    for risk in does.get("risks", []):
        if draw(seed, now, risk["mark"], "risk") < risk["chance"] * hours:
            return get_mark(db, world, profile, now, risk["mark"], risk["part"], risk["how"], cause)


def get_mark(db, world, profile, now, kind, part, how, cause):
    """Something leaves a mark. It hurts, heals, and sometimes stays."""
    mark = things(profile, "injuries").get(kind)
    if not mark or part not in body_of(profile):
        return None
    words = world["voice"].get("looks", {}).get(kind)
    data = {"because": how, "means": "hurt_body", "weight": mark["hurts"]}
    if words:
        data["news"] = {"weight": 0.3, "good": False, "words": words.format(how=how)}
    event = add_event(db, now, "body", f"gets {mark['text']} on the {body_of(profile)[part]['called']}: {how}", data, cause_id=cause)
    db.execute("INSERT INTO mark (person_id, part, kind, words, story, minute, heals_at, event_id) VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
               (part, kind, mark["text"], how, now, now + int(mark["days"] * DAY), event))
    return event


def overnight(db, seed, world, profile, now):
    """Healing, and the slow changes that follow from how someone has been living."""
    for mark in db.execute("SELECT * FROM mark WHERE heals_at <= ? AND gone_at IS NULL", (now,)).fetchall():
        db.execute("UPDATE mark SET gone_at = ? WHERE id = ?", (now, mark["id"]))
        if draw(seed, "scar", mark["id"]) < things(profile, "injuries").get(mark["kind"], {}).get("scar", 0):
            part = body_of(profile).get(mark["part"], {"called": mark["part"]})
            event = add_event(db, now, "body", f"{mark['words']} on the {part['called']} has healed, and left a small scar",
                              {"because": f"it came from this: {mark['story']}"}, cause_id=mark["event_id"])
            db.execute("INSERT INTO mark (person_id, part, kind, words, story, minute, event_id) VALUES (1, ?, 'scar', 'a small scar', ?, ?, ?)",
                       (mark["part"], mark["story"], now, event))
    moved = rich = 0
    for row in db.execute("SELECT minute, data FROM event WHERE kind = 'finish' AND minute > ?", (now - DAY,)):
        data = json.loads(row["data"])
        does = world["actions"].get(data["option"].split(":")[0], {}).get("body", {})
        moved += does.get("effort", 0) * (row["minute"] - data["from"]) / HOUR
        rich += does.get("rich", 0)
    levels = levels_now(db, now)
    nights = levels.get("nights", 0) + 1
    set_level(db, now, "nights", nights)
    for name, today in (("moving", moved), ("eating", rich - 0.3 * moved - (1 if is_ill(seed, world, day_of(now)) else 0))):
        for span, days in (("lately", LATELY), ("usually", USUALLY)):
            key, keeps = f"{name}_{span}", min(0.5 ** (1 / days), 1 - 1 / nights)       # at first, a plain average
            levels[key] = levels.get(key, 0) * keeps + today * (1 - keeps)
            set_level(db, now, key, levels[key])
    settle = max(-1.0, min(1.0, 0.9 * (levels["eating_lately"] - levels["eating_usually"])))
    set_level(db, now, "weight", levels["weight"] + 0.04 * (settle - levels["weight"]))


def signals(db, seed, world, profile, state, now, feelings=()):
    """Everything that can show on someone today, each from 0 to 1. See [changes] in looks/base/body.toml."""
    levels = levels_now(db, now)
    slept = db.execute("SELECT minute, data FROM event WHERE kind = 'finish' AND minute > ? AND data LIKE '%\"option\": \"sleep\"%' ORDER BY id DESC LIMIT 1",
                       (now - 1.5 * DAY,)).fetchone()
    short_night = max(0, 1 - (slept["minute"] - json.loads(slept["data"])["from"]) / (7.5 * HOUR)) * 2.5 if slept else 0
    liked, hands = max(1, levels["hair_liked"]), levels.get("moving_usually", 0)
    shaves = body_of(profile).get("chin", {}).get("shaves")
    found = {"tired": max(short_of(state["needs"]["rest"]), short_night), "ill": float(is_ill(seed, world, day_of(now))),
             "cried": max((f["now"] * (1.3 if f["name"] == "down" else 1) for f in feelings if f["name"] in SAD and now - f["minute"] < 14 * HOUR), default=0),
             "dirty": levels["dirt"], "sun": levels["sun"], "thinner": -levels["weight"] * 2, "softer": levels["weight"] * 2,
             "stronger": (levels["moving_lately"] - hands) / max(1, hands) if "moving_lately" in levels else 0, "rough_hands": levels["rough"],
             "long_hair": (levels["hair"] - liked) / max(4, 0.35 * liked), "unwashed_hair": levels["unwashed"],
             "stubble": levels["beard"] / 0.25 if shaves else 0}
    return {name: max(0.0, min(1.0, level)) for name, level in found.items()}


def showing_today(profile, found):
    """The changes that can be seen today: {part: [change]}."""
    parts = {}
    for name, change in sorted(things(profile, "changes").items()):
        if found.get(change["when"], 0) >= change["from"] and change["part"] in body_of(profile):
            parts.setdefault(change["part"], []).append({"name": name, **change})
    return parts


def marks_now(db):
    return [dict(m) for m in db.execute("SELECT * FROM mark WHERE person_id = 1 AND gone_at IS NULL ORDER BY id")]


def wash(db, now, hair=True):
    set_level(db, now, "dirt", 0)
    if hair:
        set_level(db, now, "unwashed", 0)
