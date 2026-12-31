"""Feelings: each one has a cause, and fades by itself."""

from body.outside.clock import DAY

GOOD, BAD = ("happy", "relieved"), ("down", "hurt", "worried")
LASTS = {"happy": 1.0, "relieved": 1.0, "down": 3.0, "hurt": 30.0, "worried": 3.0}    # days to halve


def felt_now(db, now):
    """Every feeling still felt, with how strong it is now."""
    feelings = [{**dict(f), "now": f["strength"] * 0.5 ** ((now - f["minute"]) / DAY / f["half_life"])}
                for f in db.execute("SELECT * FROM feeling WHERE person_id = 1 AND minute > ? ORDER BY id", (now - 120 * DAY,))]
    return [f for f in feelings if f["now"] > 0.03]


def feel(db, now, name, strength, why, event_id):
    db.execute("INSERT INTO feeling (person_id, minute, name, strength, half_life, why, event_id)"
               " VALUES (1, ?, ?, ?, ?, ?, ?)", (now, name, min(1.0, strength), LASTS[name], why, event_id))


def ease(db, us, now, keep, half_life):
    """Hurt is never deleted: it is made smaller, and fades faster from here."""
    for f in us["feelings"]:
        if f["name"] == "hurt":
            db.execute("UPDATE feeling SET strength = ?, minute = ?, half_life = min(half_life, ?) WHERE id = ?",
                       (f["now"] * keep, now, half_life, f["id"]))
