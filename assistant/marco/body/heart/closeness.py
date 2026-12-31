"""How close the character is to the people around them."""

from body.outside.clock import DAY

CLOSENESS_FADES = 0.002          # per day without contact


def load_closeness(db, now):
    """How close everyone is now. It wears off a little without contact."""
    return {row["other"]: max(0.0, row["closeness"] - CLOSENESS_FADES * (now - row["minute"]) / DAY)
            for row in db.execute("SELECT * FROM relationship WHERE person_id = 1 ORDER BY other")}


def grow_closer(db, mind, now, person, amount):
    before = mind["closeness"].get(person, 0.0)
    db.execute("INSERT INTO relationship (person_id, other, closeness, minute) VALUES (1, ?, ?, ?)"
               " ON CONFLICT (person_id, other) DO UPDATE SET closeness = excluded.closeness, minute = excluded.minute",
               (person, before + amount * (1 - before), now))
