"""Noticing oneself: a need that has run low for a while becomes something to feel."""

from body.diary.record import add_event
from body.outside.clock import DAY

LOW = 0.2
SIGNS = {"company": ("has hardly seen anyone lately", "alone"), "fun": ("has done nothing but what had to be done", "restless")}


def notice_self(db, state, now):
    for need, (text, means) in SIGNS.items():
        if state["needs"][need] < LOW and not db.execute(
                "SELECT 1 FROM event WHERE kind = 'inside' AND text = ? AND minute > ?", (text, now - DAY)).fetchone():
            add_event(db, now, "inside", text, {"because": f"{need} is at {state['needs'][need]:.0%}", "means": means, "weight": 0.45})
