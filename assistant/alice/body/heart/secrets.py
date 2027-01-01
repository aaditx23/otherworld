"""What someone did and is not proud of: kept to themselves, until they own up to it or never do."""

from body.diary.record import add_event
from body.heart.feelings import reshape
from body.heart.showing import mark_shown
from body.heart.sides import acted_on

BAD_ABOUT_IT = ("guilty", "ashamed", "afraid")


def keep_quiet_about(db, world, event, data):
    """Called once something has sunk in. Only what weighs on them becomes a secret."""
    if data.get("mark") != "did_wrong" or "way" not in data:
        return
    marks = ", ".join("?" * len(BAD_ABOUT_IT))
    weighs = db.execute(f"SELECT max(strength) FROM feeling WHERE event_id = ? AND name IN ({marks})", (event["id"], *BAD_ABOUT_IT)).fetchone()[0]
    if weighs:
        words = world["voice"].get("confess", {}).get(data["way"])
        secret = db.execute("INSERT INTO secret (person_id, event_id, minute, weight, words) VALUES (1, ?, ?, ?, ?)",
                            (event["id"], event["minute"], weighs, words.format(person=data.get("with")) if words else None)).lastrowid
        if data.get("heard"):                             # the one it was about was standing right there
            db.execute("INSERT INTO told (secret_id, person, minute, event_id) VALUES (?, ?, ?, ?)", (secret, data["with"], event["minute"], event["id"]))


def kept_from(db, person):
    """Everything this person does not know about, the heaviest first."""
    return db.execute("SELECT s.*, e.text FROM secret s JOIN event e ON e.id = s.event_id"
                      " WHERE s.id NOT IN (SELECT secret_id FROM told WHERE person = ?) ORDER BY s.weight DESC, s.id", (person,)).fetchall()


def behind(db, feeling, person):
    """The secret a feeling comes from, if this person does not know it yet."""
    return next((s for s in kept_from(db, person) if s["event_id"] == feeling["event_id"] and (person != "you" or s["words"])), None)


def still_weighs(feelings, secret):
    return sum(f["now"] for f in feelings if f["event_id"] == secret["event_id"] and f["name"] in BAD_ABOUT_IT)


def own_up(db, profile, now, feelings, person, closeness, secret, decision=None, cause=None):
    """Telling someone what was done. Half of the weight is gone once it is out."""
    why = {} if decision else {"because": f"it still weighed {still_weighs(feelings, secret):.0%}, and {person} was the one to tell"}
    event = add_event(db, now, "face", f"owns up to {person}: {secret['text']}", why | acted_on(profile, "honesty", 0.4, person, closeness), decision, cause)
    db.execute("INSERT INTO told (secret_id, person, minute, event_id) VALUES (?, ?, ?, ?)", (secret["id"], person, now, event))
    for f in feelings:
        if f["event_id"] == secret["event_id"] and f["name"] in BAD_ABOUT_IT:
            mark_shown(db, f, now, person, "say_it", 1, event)
            reshape(db, f, now, keep=0.5)
    return event
