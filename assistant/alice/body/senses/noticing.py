"""Noticing what happens nearby."""

from body.brain import mind as minds
from body.diary.record import add_event
from body.outside.chance import draw
from body.outside.clock import DAY, hour_of
from body.outside.town import is_there


def small_moment(db, seed, world, now, place, cause):
    """Now and then something small and funny, or sad, happens on the way."""
    if draw(seed, now, "moment") > 0.09:
        return
    lately = {row[0] for row in db.execute("SELECT text FROM event WHERE kind = 'moment' AND minute > ?", (now - 150 * DAY,))}
    fresh = [m for m in world.get("moments", []) if m["place"] == place and m["text"] not in lately
             and any(start <= hour_of(now) < end for start, end in m.get("hours", [[0, 24]]))]
    if fresh:
        moment = fresh[int(draw(seed, now, "which moment") * len(fresh))]
        words = world["voice"].get("moments", {}).get(moment["text"])
        news = {"weight": moment["weight"], "good": moment.get("good", True), "words": words}
        add_event(db, now, "moment", moment["text"], ({"news": news} if words else {"weight": moment["weight"]})
                  | ({"means": moment["kind"]} if "kind" in moment else {}), cause_id=cause)


def notice_visitors(db, seed, world, mind, place, now, cause):
    """Someone passing through is unknown until seen or mentioned."""
    for other, someone in sorted(world["people"].items()):
        if someone.get("visitor") and someone["place"] == place and not minds.knows_of(mind, other) and is_there(seed, other, someone, now):
            event = add_event(db, now, "notice", f"notices {other}, who sells a {someone['sells']}", {"means": "noticed", "weight": 0.5}, cause_id=cause)
            minds.learn_fact(db, now, other, "sells", someone["sells"], "saw it", event)
