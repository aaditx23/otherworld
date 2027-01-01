"""Living: jump to the next moment something happens, save it, repeat.

The nerves connect the other parts and decide nothing themselves.
"""

import json

from body.brain import goals
from body.brain import mind as minds
from body.diary.record import add_event
from body.hands.act import finish_action, start_action
from body.heart.nature import as_now
from body.outside.clock import DAY
from body.senses import phone as phones
from body.vitals import needs


def load(db):
    world = db.execute("SELECT * FROM world").fetchone()
    person = db.execute("SELECT * FROM person WHERE id = 1").fetchone()
    profile = as_now(db, json.loads(person["profile"]))
    db.rollback()                               # end the read, so others are not held up
    return world["seed"], json.loads(world["content"]), profile


def get_state(db):
    row = dict(db.execute("SELECT * FROM person_state WHERE person_id = 1").fetchone())
    row["needs"] = json.loads(row["needs"])
    row["doing"] = json.loads(row["doing"]) if row["doing"] else None
    return row


def save_state(db, state):
    db.execute(
        "UPDATE person_state SET minute = ?, place = ?, coins = ?, needs = ?, doing = ? WHERE person_id = 1",
        (state["minute"], state["place"], state["coins"], json.dumps(state["needs"]),
         json.dumps(state["doing"]) if state["doing"] else None),
    )
    db.execute("UPDATE world SET minute = max(minute, ?) WHERE id = 1", (state["minute"],))


def rents_paid(db):
    return db.execute("SELECT count(*) FROM event WHERE kind = 'rent'").fetchone()[0]


def run_until(db, target, pause_on_text=False):
    """Live until the target minute, or until they text you. Stopping anywhere gives the same life."""
    seed, world, profile = load(db)
    steps = 0
    while True:
        with db:                                # one step, saved completely or not at all
            state = get_state(db)
            upcoming = state["doing"]["until"] if state["doing"] else state["minute"]
            phone = phones.next_moment(db)
            if phone is not None and phone <= min(upcoming, target):
                phones.phone_moment(db, seed, world, profile, state, phone)
                save_state(db, state)
                db.execute("UPDATE world SET minute = max(minute, ?) WHERE id = 1", (phone,))
                steps += 1
                if pause_on_text and db.execute("SELECT 1 FROM text WHERE sender = 'me' AND minute = ?", (phone,)).fetchone():
                    return steps
                continue
            if upcoming > target or (upcoming == target and not state["doing"]):
                db.execute("UPDATE world SET minute = max(minute, ?) WHERE id = 1", (target,))
                return steps
            mind, now = minds.load(db, world, state["minute"]), state["minute"]
            due = [g for g in mind["goals"].values() if now >= g["review_at"]]
            if state["doing"]:
                finish_action(db, seed, world, profile, state)
            elif "rent" in world and now // (7 * DAY) > rents_paid(db):
                state["coins"] -= world["rent"]             # may leave them in debt
                add_event(db, now, "rent", f"pays {world['rent']} coins in rent", {"because": "the rent is due every seventh day"})
            elif due:
                goals.review(db, world, profile, mind, due[0], now)
            elif "goals" in world and goals.time_to_think(db, mind, now):
                goals.think(db, seed, world, profile, mind, now)
            else:
                start_action(db, seed, world, profile, state)
            save_state(db, state)
        steps += 1


def right_now(db):
    """The character's state at the current world time, part-way through an action."""
    _, world, profile = load(db)
    state = get_state(db)
    now = db.execute("SELECT minute FROM world").fetchone()["minute"]
    doing = state["doing"]
    state["needs"] = needs.fade(state["needs"], now - state["minute"], world, profile["traits"],
                                restoring=doing["gives"] if doing else (),
                                asleep=bool(doing) and doing["option"] == "sleep")
    if doing:                                   # show the benefit building up, not all at the end
        done = max(0, 1 - (doing["until"] - now) / doing["minutes"])
        state["needs"] = needs.add(state["needs"], {n: g * done for n, g in doing["gives"].items()})
    state["minute"] = now
    return profile, state
