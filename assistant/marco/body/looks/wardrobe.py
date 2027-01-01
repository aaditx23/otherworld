"""Clothes as things with a life of their own: bought, worn, washed, mended, loved, and one day worn through."""

import json

from body.diary.record import add_event
from body.looks.own import things
from body.outside.clock import DAY, HOUR

DRIES_IN = 32 * HOUR
WORTH_KEEPING = 0.5               # loved this much, it is not thrown away


def begin(db, character, now):
    kinds = things(character, "kinds")
    for c in character.get("clothes", {}).get("owns", []):
        add_piece(db, now, c["what"], c["kind"], c["colour"], c.get("styles", kinds[c["kind"]].get("styles", [])), c.get("story"),
                  c.get("fond", 0), c.get("worn", 0.3))


def add_piece(db, now, what, kind, colour, styles, story, fond=0.0, worn=0.0, size=0.0, event=None):
    return db.execute("INSERT INTO garment (person_id, what, kind, colour, styles, story, fond, wear, size, got, event_id) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (what, kind, colour, json.dumps(styles), story, fond, worn, size, now, event)).lastrowid


def wardrobe(db, profile):
    """Everything they own to wear, with what its kind says about it under "is"."""
    kinds = things(profile, "kinds")
    return [{**dict(g), "styles": json.loads(g["styles"]), "is": kinds[g["kind"]]}
            for g in db.execute("SELECT * FROM garment WHERE person_id = 1 AND gone_at IS NULL ORDER BY id") if g["kind"] in kinds]


def wearing(db, profile):
    """The outfit on them now, or None before they first got dressed."""
    outfit = db.execute("SELECT * FROM outfit ORDER BY id DESC LIMIT 1").fetchone()
    if not outfit:
        return None
    kinds, pieces = things(profile, "kinds"), []
    for number in json.loads(outfit["pieces"]):
        g = db.execute("SELECT * FROM garment WHERE id = ?", (number,)).fetchone()
        pieces.append({**dict(g), "styles": json.loads(g["styles"]), "is": kinds.get(g["kind"], {"slot": "top"})})
    return {**dict(outfit), "pieces": pieces}


def named(pieces):
    names = [p["what"] if p["what"].split()[0].endswith("'s") else f"the {p['what']}" for p in pieces]      # someone's shirt needs no "the"
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def put_on(db, now, pieces, hair, occasion, event, dirt=0):
    """Change into this. What comes off goes to the wash sooner if the day was a dirty one."""
    before = db.execute("SELECT pieces FROM outfit ORDER BY id DESC LIMIT 1").fetchone()
    for number in json.loads(before["pieces"]) if before else ():
        db.execute("UPDATE garment SET since_wash = since_wash + ? WHERE id = ?", (4 * dirt, number))
    for p in pieces:
        db.execute("UPDATE garment SET times = times + 1, last_worn = ?, since_wash = since_wash + 1, wear = wear + ? WHERE id = ?",
                   (now, 1 / p["is"]["lasts"], p["id"]))
    db.execute("INSERT INTO outfit (person_id, minute, pieces, hair, occasion, event_id) VALUES (1, ?, ?, ?, ?, ?)",
               (now, json.dumps([p["id"] for p in pieces]), hair, occasion, event))


def spoil(db, how):
    """What is on them got wet or dirty. They will want to change."""
    db.execute("UPDATE outfit SET spoiled = ? WHERE id = (SELECT max(id) FROM outfit)", (how,))


def do_the_laundry(db, world, profile, now):
    """At night. Also where it turns out that something has been worn through."""
    for p in wardrobe(db, profile):
        if p["wear"] >= 1:
            kept = p["fond"] >= WORTH_KEEPING
            text = f"{named([p])} {'have' if p['is'].get('many') else 'has'} come apart at the seams" + (", and can only be kept in a drawer now" if kept else ", and {} no good any more".format("are" if p["is"].get("many") else "is"))
            data = {"because": f"it was worn {p['times']} times" + (f". {p['story']}" if p["story"] else "")}
            if p["fond"] >= 0.3:
                words = world["voice"].get("looks", {}).get("worn_out")
                data |= {"means": "lost_favourite", "weight": 0.2 + 0.4 * p["fond"]} | (
                    {"news": {"weight": 0.3, "good": False, "words": words.format(what=p["what"])}} if words else {})
            add_event(db, now, "clothes", text, data)
            db.execute("UPDATE garment SET gone_at = ?, gone_why = ? WHERE id = ?", (now, "kept in a drawer" if kept else "worn out", p["id"]))
        elif p["since_wash"] >= p["is"]["wears"]:
            db.execute("UPDATE garment SET since_wash = 0, clean_at = ? WHERE id = ?", (now + DRIES_IN, p["id"]))


def how_the_day_sticks(db, profile, now):
    """Clothes remember. What was worn on a very good or very bad day is liked more or less for it."""
    outfit = wearing(db, profile)
    today = db.execute("SELECT why, pleasant * strength AS weight FROM feeling WHERE minute > ? ORDER BY abs(pleasant * strength) DESC, id", (now - DAY,)).fetchall()
    total = sum(f["weight"] for f in today)
    pieces = [p for p in outfit["pieces"] if p["is"]["slot"] in ("top", "whole", "extra")] if outfit else []
    if not pieces or abs(total) < 0.9:
        return
    change = max(-0.15, min(0.15, 0.06 * total))
    for p in pieces:
        db.execute("UPDATE garment SET fond = min(1, max(-1, fond + ?)) WHERE id = ?", (change, p["id"]))
    if abs(total) >= 1.6:
        add_event(db, now, "clothes", f"will remember wearing {named(pieces[:1])} on {'such a good' if total > 0 else 'such a bad'} day",
                  {"because": today[0]["why"], "leaves": {"taste": {f"colour:{pieces[0]['colour']}": 2 * change}}})
