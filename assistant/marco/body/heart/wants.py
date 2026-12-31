"""Lasting wants and confidence: what goals are for."""

from body.outside.clock import DAY


def load_inner(db, world, now):
    """Wants fade slowly, like needs over months. Confidence drifts back to ordinary."""
    inner = {}
    for row in db.execute("SELECT * FROM inner_level WHERE person_id = 1 ORDER BY name"):
        days = (now - row["minute"]) / DAY
        if row["name"] == "confidence":
            inner["confidence"] = 0.5 + (row["level"] - 0.5) * 0.5 ** (days / 60)
        else:
            inner[row["name"]] = max(0.0, row["level"] - days / world["wants"][row["name"]]["fade_days"])
    return inner


def change_inner(db, world, now, name, change):
    level = min(1.0, max(0.0, load_inner(db, world, now)[name] + change))
    db.execute("UPDATE inner_level SET level = ?, minute = ? WHERE person_id = 1 AND name = ?", (level, now, name))
