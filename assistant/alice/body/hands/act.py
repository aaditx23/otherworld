"""Doing things: starting an action, and what it changes when it ends."""

import json

from body.brain import mind as minds
from body.brain.choose import pick
from body.brain.crossroads import come_to_one
from body.brain.day_to_day import score_all
from body.brain.growth import grow
from body.brain.news import collect_news
from body.brain.sleep import tidy_the_day
from body.diary.record import add_event, pack
from body.hands import work
from body.heart import friendship
from body.heart.company import with_this_inside
from body.heart.feelings import urges
from body.heart.sides import daily_urges
from body.heart.stirring import mull
from body.heart.temper import with_someone
from body.looks import daily, upkeep
from body.looks.own import has_looks
from body.outside.clock import DAY, day_of
from body.outside.town import is_raining
from body.senses import noticing, phone
from body.senses.inside import notice_self
from body.vitals import needs
from body.vitals.illness import fall_ill, is_ill
from body.voice.speak import tell_someone_else


def recent_actions(db, now):
    """When each option was started over the last week, oldest first."""
    recent = {}
    for row in db.execute(
        "SELECT minute, data FROM event WHERE person_id = 1 AND kind = 'start' AND minute > ? ORDER BY id",
        (now - 7 * DAY,),
    ):
        recent.setdefault(json.loads(row["data"])["option"], []).append(row["minute"])
    return recent


def hourly_pay(action, mind):
    """Skills and tools make some work worth more."""
    extra = sum(more * mind["skills"].get(skill, 0) for skill, more in action.get("skill_pay", {}).items())
    extra += sum(more for item, more in action.get("item_pay", {}).items() if item in mind["owns"])
    return action.get("pay_per_hour", 0) + extra


def start_action(db, seed, world, profile, state):
    now = state["minute"]
    mind = minds.load(db, world, now)
    us = friendship.load(db, seed, now)
    wishes, towards = urges(profile, us["feelings"]) if us else ({}, {})
    for want, sides in daily_urges(profile).items():
        wishes.setdefault(want, {}).update(sides)
    mind["urges"] = wishes, towards
    fall_ill(db, seed, world, now)
    daily.first_thing(db, seed, world, profile, us, state, now)
    if has_looks(profile):
        mind["looks"] = upkeep.facts(db, seed, world, profile, state, now, us["feelings"] if us else (), mind)
    options = score_all(seed, world, profile, state, recent_actions(db, now), mind)
    chosen = pick(seed, now, options)
    name, _, person = chosen["option"].partition(":")
    action = world["actions"][name]
    if "goal" in action:
        action = work.equip(world, mind, action)
    situation = {"needs": state["needs"], "place": state["place"], "coins": state["coins"],
                 "rain": is_raining(seed, day_of(now), world), "ill": is_ill(seed, world, day_of(now))}
    decision_id = db.execute(
        "INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
        (now, json.dumps(situation), pack(options), chosen["option"]),
    ).lastrowid

    text = action["text"].format(person=person, what=action.get("what"))
    if person and "{person}" not in action["text"]:
        text += f" {person}"                    # worlds made before texts had gaps to fill
    if chosen["walk"]:
        text = f"goes to the {chosen['place']} and {text}" if chosen["place"] != "home" else f"goes home and {text}"
    event_id = add_event(db, now, "start", text, {"option": chosen["option"], "place": chosen["place"]}, decision_id)
    if state["place"] == "home" and chosen["place"] != "home":
        daily.leaving_home(db, seed, world, profile, us, state, now, name)
    state["doing"] = {
        "option": chosen["option"], "text": text, "gives": chosen["gives"],
        "minutes": chosen["minutes"], "until": now + chosen["walk"] + chosen["minutes"],
        "cost": action.get("cost", 0), "event_id": event_id,
        "pay": round(hourly_pay(action, mind) * chosen["minutes"] / 60),
    }
    state["place"] = chosen["place"]


def finish_action(db, seed, world, profile, state):
    doing, before = state["doing"], state["needs"]
    now = doing["until"]
    low = needs.fade(before, now - state["minute"], world, profile["traits"],
                     restoring=doing["gives"], asleep=doing["option"] == "sleep")
    state["needs"] = needs.add(low, doing["gives"])
    state["coins"] += doing["pay"] - doing["cost"]
    if phone.next_moment(db) is not None:
        noticing.small_moment(db, seed, world, now, state["place"], doing["event_id"])
    data = {"option": doing["option"], "from": state["minute"], "before": before, "low": low,
            "after": state["needs"], "coins": state["coins"]}
    name, _, person = doing["option"].partition(":")
    result = work.after_action(db, seed, world, profile, state, world["actions"][name], name, person)
    if "looks" in world["actions"][name]:
        result = upkeep.look_after(db, seed, world, profile, friendship.load(db, seed, now), state, now, world["actions"][name], doing["event_id"])
        data["coins"] = state["coins"]
    if result:
        data["result"] = result
    if result in work.WENT_WRONG:
        data |= {"means": "set_back", "weight": 0.35}
    add_event(db, now, "finish", doing["text"], data, cause_id=doing["event_id"])
    if person and phone.next_moment(db) is not None:
        tell_someone_else(db, now, person, doing["event_id"])
    if name == "sleep" and phone.next_moment(db) is not None:
        tidy_the_day(db, world, now)
    if name == "sleep":
        grow(db, world, profile, now)
        daily.at_night(db, seed, world, profile, now)
        daily.morning(db, seed, world, profile, friendship.load(db, seed, now), state, now, doing["event_id"])
    elif name != "nap":
        close = minds.load(db, world, now)["closeness"].get(person, 0) if person else 0
        daily.after_doing(db, seed, world, profile, friendship.load(db, seed, now), state, now, name, person, doing["minutes"], doing["event_id"], close)
    state["minute"], state["doing"] = now, None
    if name not in ("sleep", "nap") and phone.next_moment(db) is not None:
        let_it_sink_in(db, seed, world, profile, state, now, person, doing["event_id"])


def let_it_sink_in(db, seed, world, profile, state, now, person, cause):
    """How what just happened lands, and what that does to the people nearby and to what was felt already."""
    notice_self(db, state, now)
    us = friendship.load(db, seed, now)
    come_to_one(db, seed, world, profile, us, state, now, cause)
    collect_news(db, seed, world, profile, us, state)
    if person:
        if not with_someone(db, seed, world, profile, now, person, cause):
            with_this_inside(db, seed, world, profile, state, now, person, cause)
    mull(db, seed, profile, friendship.load(db, seed, now), state, now, alone=not person)
