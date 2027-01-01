"""Everyday choices: list what could be done now, and how appealing each option is."""

from body.brain import mind as minds
from body.hands import work
from body.heart import nature
from body.heart.feelings import urge_parts
from body.looks import upkeep
from body.outside.chance import draw
from body.outside.clock import DAY, day_of, hour_of, weekday_of
from body.outside.town import in_hours, is_away, is_raining, is_there, walk_minutes
from body.vitals.illness import is_ill
from body.vitals.needs import relief


def list_options(world, mind, looks=False):
    """Every action, with 'chat' and the like split into one option per person."""
    for name, action in sorted(world["actions"].items()):
        if "looks" in action and not looks:
            continue                            # no body to look after
        if "goal" in action:
            action = work.equip(world, mind, action)
            if not action:
                continue                        # serves no current goal
        if action.get("with_person"):
            for person, where in sorted(world["people"].items()):
                if where.get("visitor") and not minds.knows_of(mind, person):
                    continue                    # cannot plan around a stranger
                place = action["place"] if action.get("by_phone") else where["place"]
                yield f"{name}:{person}", {**action, "place": place, "person": person}
        else:
            yield name, action


def score_all(seed, world, profile, state, recent, mind):
    """Score every option. `recent` maps an option to the minutes it was last done."""
    return [
        score_one(seed, world, profile, state, recent, mind, name, action)
        for name, action in list_options(world, mind, looks="looks" in mind)
    ]


def score_one(seed, world, profile, state, recent, mind, name, action):
    traits, levels = profile["traits"], state["needs"]
    now, place = state["minute"], action["place"]
    walk = walk_minutes(world, state["place"], place)
    arrive = now + walk
    hour, weekday = hour_of(arrive), weekday_of(arrive)
    option = {"option": name, "place": place, "walk": walk}

    def blocked(why):
        return {**option, "blocked": why}

    # 1. How long would it last?
    if name == "sleep":
        tired = (1 - levels["rest"]) * 9 * 60       # an empty tank takes nine hours
        until_morning = (action["wake_hour"] - hour) % 24 * 60
        planned = max(tired, until_morning) + 60 * draw(seed, now, "sleep length") - 30
    else:
        planned = action["minutes"] * (0.85 + 0.3 * draw(seed, now, name, "length"))
    planned = minutes = round(planned)

    # 2. Is it possible at all?
    crossed, deep = nature.pulls(profile, name)
    if crossed:
        return blocked(crossed)
    if place != "home" and is_ill(seed, world, day_of(now)):
        return blocked("too ill to go out")
    if "goal" in action:
        problem, goal_parts = work.consider(world, profile, mind, now, name, action, recent)
        if problem:
            return blocked(problem)
    if "looks" in action:
        problem, looks_parts = upkeep.consider(mind["looks"], profile, action)
        if problem:
            return blocked(problem)
    if "needs_item" in action and action["needs_item"] not in mind["owns"]:
        return blocked(f"has no {action['needs_item']}")
    for skill, level in action.get("needs_skill", {}).items():
        if mind["skills"].get(skill, 0) < level:
            return blocked(f"cannot do it without {skill}")
    if weekday not in action.get("days", [weekday]):
        return blocked("wrong day of the week")
    for need, limit in action.get("pointless_above", {}).items():
        if levels[need] > limit:
            return blocked(f"no need, {need} is at {levels[need]:.0%}")
    if "only" in action and not in_hours(hour, action["only"]):
        return blocked("wrong time of day")
    closes = world["places"][place]["hours"][1]
    if "shifts" in action:
        if weekday not in world["work_days"]:
            return blocked("day off")
        ends = [end for start, end in action["shifts"] if start <= hour < end]
        if not ends:
            return blocked("outside working hours")
        closes = min(closes, ends[0])
    if action.get("by_phone"):
        if mind["closeness"].get(action["person"], 0) < 0.15:
            return blocked(f"does not know {action['person']} well enough to call")
        if not 9 <= hour < 21.5:
            return blocked("not a time to call")
    elif "person" in action:
        who = world["people"][action["person"]]
        if is_away(seed, action["person"], who, day_of(arrive)):
            return blocked(f"{action['person']} is away for a while")
        if not is_there(seed, action["person"], who, arrive):
            return blocked(f"{action['person']} is not there")
        closes = min(closes, who["hours"][1])
    if not world["places"][place]["hours"][0] <= hour < closes:
        return blocked("closed" if not world["places"][place].get("outdoors") else "too dark")
    if world["places"][place]["hours"] != [0, 24]:
        minutes = min(minutes, closes * 60 - arrive % DAY)
        if minutes < planned / 3:
            return blocked("not enough time left")
    if action.get("cost", 0) > max(0, state["coins"]):
        return blocked("cannot afford it")

    # 3. How appealing is it?
    gives = {need: gain * minutes / planned for need, gain in sorted(action["gives"].items())}
    if name == "sleep":
        gives = {"rest": minutes / (9 * 60)}
    parts = {"needs": relief(levels, gives, world)}
    if "goal" in action:
        parts |= goal_parts
    if "looks" in action:
        parts |= looks_parts
    if "shifts" in action:
        parts["duty"] = 80 * traits["conscientiousness"]
    if "closer" in action and mind["closeness"].get(action["person"]):
        parts["fondness"] = 8 * mind["closeness"][action["person"]]
    if gives.get("company"):                        # company cheers some and tires others
        outgoing = nature.toward(profile, "extraversion", mind["closeness"].get(action.get("person"), 0))
        parts["sociable"] = 100 * (outgoing - 0.5) * gives["company"]
    if "usual" in action:
        parts["habit"] = 15 if in_hours(hour, action["usual"]) else -10
    if hour >= 22 or hour < 5:                      # the body clock, separate from tiredness
        parts["night"] = 25 if name == "sleep" else -15 - 25 * (1 - levels["rest"])
    if name in profile["likes"] or name.split(":")[0] in profile["likes"]:
        parts["liking"] = 12 * profile["likes"].get(name, profile["likes"].get(name.split(":")[0], 0))
    parts |= deep                                   # what they believe in, and what they are afraid of
    if not action.get("routine"):
        times = recent.get(name, [])
        idle_days = (now - times[-1]) / DAY if times else 7
        parts["novelty"] = 12 * traits["openness"] * min(1, idle_days / 7)
        parts["boredom"] = -18 * traits["openness"] * sum(max(0, 1 - (now - t) / (2 * DAY)) for t in times)  # wears off
    parts |= urge_parts(mind.get("urges", ({}, {})), what_it_offers(world, name, action, recent, now), action.get("person"))
    parts["effort"] = -0.5 * walk
    if action.get("goal") in ("buy", "materials", "pay"):               # a rare, big purchase: compare with savings
        parts["price"] = -30 * action["cost"] / state["coins"]
    else:
        parts["effort"] -= 2 * action.get("cost", 0)
    if world["places"][place].get("outdoors") and is_raining(seed, day_of(arrive), world):
        parts["rain"] = -20
    parts = {part: round(value, 2) for part, value in parts.items()}
    return {**option, "minutes": minutes, "gives": gives, "parts": parts,
            "score": round(sum(parts.values()), 2)}


def what_it_offers(world, name, action, recent, now):
    """What an option holds for someone who feels like effort, people, fresh air, comfort or something new."""
    if name in ("sleep", "nap"):
        return {}
    place = world["places"][action["place"]]
    offers = {"effort": 1 if "goal" in action else 0.5 if "shifts" in action else 0, "people": 1 if "person" in action else 0,
              "outside": 1 if place.get("outdoors") else 0}
    if "food" in action["gives"]:
        return offers
    times = recent.get(name, [])
    offers["comfort"] = 1 if action["place"] == "home" and not offers["effort"] and "person" not in action else 0
    offers["new"] = 0 if action.get("routine") else min(1, (now - times[-1]) / DAY / 7) if times else 1
    return offers
