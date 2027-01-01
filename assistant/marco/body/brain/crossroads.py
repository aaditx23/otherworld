"""Moments that show who someone is: two or more sides of them want different things.

The world says what can happen and what could be done about it. Which way someone goes depends on their
sides and values, what they feel, how close the other person is, and how tired or hungry they are.
"""

import json

from body.brain import mind as minds
from body.brain.choose import pick
from body.diary.record import add_event, pack
from body.heart.closeness import grow_closer
from body.heart.makeup import inner_state, lean
from body.heart.nature import pulls
from body.heart.sides import acted_on
from body.outside.chance import draw
from body.outside.clock import DAY
from body.outside.town import is_there

HOW_OFTEN = 0.035                # of everything done. About twice a week
NOT_AGAIN_FOR = 60 * DAY
NEAR = 16                        # wider than for everyday choices: people surprise others, and themselves


def come_to_one(db, seed, world, profile, us, state, now, cause):
    """Now and then, something happens that could go either way."""
    if draw(seed, now, "crossroad") > HOW_OFTEN:
        return
    mind = minds.load(db, world, now)
    around = [p for p, who in sorted(world["people"].items()) if who["place"] == state["place"] and mind["closeness"].get(p, 0) > 0.05
              and is_there(seed, p, who, now)]
    lately = {json.loads(r[0]).get("crossroad") for r in db.execute("SELECT data FROM event WHERE kind = 'crossroad' AND minute > ?", (now - NOT_AGAIN_FOR,))}
    possible = [c for c in world.get("crossroads", []) if c["place"] == state["place"] and c["text"] not in lately
                and (around or not c.get("someone"))
                and state["coins"] >= max([0, *(-w.get("coins", 0) for w in c["ways"].values())])]
    if possible:
        one = possible[int(draw(seed, now, "which crossroad") * len(possible))]
        person = around[int(draw(seed, now, "who is it") * len(around))] if one.get("someone") else None
        choose_a_way(db, seed, world, profile, us, state, now, one, person, mind, cause)


def choose_a_way(db, seed, world, profile, us, state, now, one, person, mind, cause):
    levels, options = inner_state(db, profile, us, state, now, person), []
    for name, way in sorted(one["ways"].items()):
        if way["acts_on"] not in profile["makeup"]["sides"]:
            continue
        crossed, deep = pulls(profile, way["acts_on"])
        if crossed:
            options.append({"option": name, "blocked": crossed})
            continue
        parts = {way["acts_on"]: 20 * levels.get(way["acts_on"], 0), "usual": 10 * way.get("usual", 0)}
        for source, weight in way.get("leans", {}).items():
            parts[source] = parts.get(source, 0) + 10 * lean({source: weight}, levels)
        parts |= deep
        parts = {k: round(v, 2) for k, v in parts.items() if abs(v) >= 0.05}
        options.append({"option": name, "parts": parts, "score": round(sum(parts.values()), 2)})
    if not any("score" in o for o in options):
        return
    chosen = pick(seed, now, options, NEAR, "which way")["option"]
    way = one["ways"][chosen]
    named = {w["acts_on"]: profile["sides"][w["acts_on"]] for w in one["ways"].values() if w["acts_on"] in profile["sides"]}
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps({"inner": named}), pack(options), chosen)).lastrowid
    add_event(db, now, "crossroad", f"{one['text']}, {way['text']}".format(person=person),
              {"crossroad": one["text"], "way": way["text"], **({"heard": True} if way.get("heard") else {}), **acted_on(profile, way["acts_on"], one["weight"], person, mind["closeness"].get(person, 0))}, decision, cause)
    state["coins"] += way.get("coins", 0)
    if person and way.get("closer"):
        grow_closer(db, mind, now, person, max(way["closer"], -mind["closeness"].get(person, 0)))
