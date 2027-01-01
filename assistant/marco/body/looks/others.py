"""What other people see and say, and what they themselves see on other people."""

from body.diary.record import add_event
from body.looks import figure, wardrobe
from body.looks.own import a_piece, body_of, things
from body.outside.chance import draw
from body.outside.clock import DAY


def something_to_say(db, seed, world, profile, state, now, person, close, feelings):
    """What someone who knows them would notice today, the most striking first: (key, what, parts, tastes, chance)."""
    outfit, found = wardrobe.wearing(db, profile), figure.signals(db, seed, world, profile, state, now, feelings)
    cut = db.execute("SELECT id, minute FROM event WHERE kind = 'body' AND text LIKE 'gets a whole new haircut%' ORDER BY id DESC LIMIT 1").fetchone()
    if cut and now - cut["minute"] < 21 * DAY:
        yield f"hair {cut['id']}", "the new haircut", {"hair": 1}, {}, 0.8
    for p in outfit["pieces"] if outfit else ():
        if p["event_id"] and p["times"] <= 4:
            yield f"garment {p['id']}", wardrobe.named([p]), {}, {f"colour:{p['colour']}": 1, f"kind:{p['kind']}": 0.5}, 0.35
    for m in figure.marks_now(db):
        if m["kind"] in ("cut", "burn", "bruise") and m["part"] in ("hands", "face", "cheeks", "forehead", "arms"):
            yield f"mark {m['id']}", f"{m['words']} on the {body_of(profile).get(m['part'], {}).get('called', m['part'])}", {}, {}, 0.3
    if found["tired"] > 0.6 or found["cried"] > 0.55:
        yield f"tired {now // (10 * DAY)}", "looking tired", {"eyes": 0.4}, {}, 0.3
    if outfit and outfit["pieces"]:
        brightest = max(outfit["pieces"], key=lambda p: (things(profile, "colours").get(p["colour"], {}).get("bright", 0), p["id"]))
        if things(profile, "colours").get(brightest["colour"], {}).get("bright", 0) >= 0.5:
            yield f"garment {brightest['id']}", wardrobe.named([brightest]), {}, {f"colour:{brightest['colour']}": 1}, 0.03


def remark(db, seed, world, profile, state, now, person, close, feelings, cause):
    """People who know them notice things, and now and then say so. Not everyone is nice about it."""
    if not person or close < 0.15:
        return
    for key, what, parts, tastes, chance in something_to_say(db, seed, world, profile, state, now, person, close, feelings):
        if draw(seed, now, person, key, "says something") >= chance * (0.5 + close):
            continue
        if db.execute("SELECT 1 FROM event WHERE kind = 'remark' AND data LIKE ? AND data LIKE ?", (f'%"about": "{key}"%', f'%"with": "{person}"%')).fetchone():
            continue
        if key.startswith(("mark", "tired")):
            event, data = f"{person} asks about {what}", {"means": "asked_after", "weight": 0.25}
        elif draw(seed, now, person, key, "is nice about it") < 0.65 + 0.3 * close:
            event = f"{person} likes {what}"
            data = {"means": "complimented", "weight": 0.35, "leaves": {"body": {**parts, "at_ease": 0.4}, "taste": tastes}}
            if key.startswith("garment"):
                db.execute("UPDATE garment SET fond = min(1, fond + 0.1) WHERE id = ?", (int(key.split()[1]),))
        else:
            event = f"{person} makes a joke about {what}"
            data = {"means": "teased_about_looks", "weight": 0.3, "leaves": {"body": {**{p: -share for p, share in parts.items()}, "at_ease": -0.3},
                                                                          "taste": {t: -share for t, share in tastes.items()}}}
        return add_event(db, now, "remark", event, {"about": key, "with": person, **data}, cause_id=cause)


def something_on_someone(db, seed, world, profile, now, place, cause):
    """Tastes do not only come from inside: a stranger walks past in something, and it stays."""
    if place not in ("market", "pub") or draw(seed, now, "notices clothes") > 0.016 * (0.3 + profile["traits"]["openness"]) * (0.5 + profile["body"]["cares"]):
        return
    colours, kinds = sorted(things(profile, "colours")), [k for k, kind in sorted(things(profile, "kinds").items()) if kind["slot"] not in ("night", "feet")]
    colour, kind = colours[int(draw(seed, now, "their colour") * len(colours))], kinds[int(draw(seed, now, "their clothes") * len(kinds))]
    likes = draw(seed, now, "likes it on them") < 0.5 + 0.35 * profile["traits"]["openness"]
    add_event(db, now, "notice", f"sees someone in {a_piece(profile, kind, colour)}, and {'keeps looking' if likes else 'would not want to look like that'}",
              {"because": "some things only look good once they are on someone" if likes else "some things look worse once they are on someone",
               "leaves": {"taste": {f"colour:{colour}": 1.2 if likes else -0.8, f"kind:{kind}": 0.6 if likes else -0.4}}}, cause_id=cause)


def happens_to_them(db, world, profile, now, moment, cause):
    """A small moment can also do something to a body or to what it wears. The world file says so, under body."""
    does = moment.get("body", {})
    if "mark" in does:
        figure.get_mark(db, world, profile, now, does["mark"], does["part"], moment["text"], cause)
    if does.get("dirt"):
        figure.add(db, now, figure.levels_now(db, now), "dirt", does["dirt"])
        wardrobe.spoil(db, "dirty")
    if does.get("clothes"):
        outfit = wardrobe.wearing(db, profile)
        tops = [p for p in outfit["pieces"] if p["is"]["slot"] in ("top", "whole")] if outfit else []
        if tops:
            db.execute("UPDATE garment SET wear = wear + ? WHERE id = ?", (does["clothes"], tops[0]["id"]))
            wardrobe.spoil(db, "dirty")


def moment_of(world, event):
    return next((m for m in world.get("moments", []) if m["text"] == event["text"]), {}) if event else {}
