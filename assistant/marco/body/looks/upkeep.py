"""Looking after oneself: a haircut, something new to wear, a needle and thread. All of it is theirs to decide."""

import json

from body.brain.choose import pick
from body.diary.record import add_event, pack
from body.heart.makeup import lean
from body.heart.meaning import take
from body.looks import figure, wardrobe
from body.looks.dressing import NOTHING, today, weigh
from body.looks.mirror import sinks_in
from body.looks.own import NEVER_MIND, a_piece, things
from body.outside.chance import draw
from body.outside.clock import DAY

ENOUGH = {"top": 4, "bottom": 2, "layer": 2, "feet": 2}        # fewer good ones than this, and something is missing
OFFERS = 9


def consider(known, profile, action):
    """Why it is not possible or not needed now, or the score parts. `known` comes from facts() below."""
    f, cares, openness = known, profile["body"]["cares"], profile["traits"]["openness"]
    if action["looks"] == "haircut":
        if f["since_cut"] < 30:
            return "has just had it cut", None
        if f["overgrown"] < 0.2 and f["wants_change"] < 0.35:
            return "the hair is fine as it is", None
        return None, {"overgrown": 30 * f["overgrown"] * (0.35 + cares), "wants_a_change": 26 * f["wants_change"] * (0.2 + cares)}
    if action["looks"] == "clothes":
        if f["since_shopping"] < 14:
            return "had a look not long ago", None
        itch = min(1.5, f["since_bought"] / 70) * (0.2 + openness) * cares
        return None, {"missing_something": 24 * f["missing"], "something_new": 24 * itch - 9 * (1 - cares), "saving": -12 * f["saving"]}
    if not f["to_mend"]:
        return "nothing needs mending", None
    return None, {"worth_mending": 4 + 12 * max(0, f["to_mend"]["fond"]) + 8 * (profile["traits"]["conscientiousness"] - 0.5)}


def facts(db, seed, world, profile, state, now, feelings, mind):
    """What they know about their own hair and wardrobe when deciding what to do next."""
    def since(kind, text):
        last = db.execute("SELECT max(minute) FROM event WHERE kind = ? AND text LIKE ?", (kind, text)).fetchone()[0]
        return (now - last) / DAY if last is not None else 90
    owned = wardrobe.wardrobe(db, profile)
    good = [p["is"]["slot"] for p in owned if p["wear"] < 0.8]
    missing = {slot: max(0, enough - good.count(slot) - (good.count("whole") if slot in ("top", "bottom") else 0)) for slot, enough in ENOUGH.items()}
    felt = {}
    for f in feelings:
        felt[f["name"]] = max(felt.get(f["name"], 0), f["now"])
    turned = db.execute("SELECT 1 FROM event WHERE minute > ? AND (data LIKE '%\"mark\": \"finished\"%' OR data LIKE '%\"mark\": \"gave_up\"%')", (now - 10 * DAY,)).fetchone()
    change = (0.7 * max((felt.get(n, 0) for n in ("down", "excited", "bored", "angry", "proud")), default=0) + 0.3 * bool(turned)) * 1.6 * profile["traits"]["openness"]
    found = figure.signals(db, seed, world, profile, state, now, feelings)
    worn = [p for p in owned if p["wear"] > 0.7 and p["mended"] < 3 and p["is"]["slot"] != "feet"]
    return {"since_cut": since("body", "gets a%haircut: %"), "overgrown": found["long_hair"], "wants_change": change,
            "since_shopping": since("clothes", "%at the market%"), "since_bought": since("clothes", "buys %"), "missing": min(1.0, sum(missing.values()) / 3),
            "short_of": missing, "saving": "save" in mind["goals"], "to_mend": max(worn, key=lambda p: (p["fond"], p["wear"], p["id"]), default=None)}


def look_after(db, seed, world, profile, us, state, now, action, cause):
    """Called when it is done. Returns a note for the finish event."""
    if action["looks"] == "haircut":
        return cut_hair(db, seed, world, profile, us, state, now, cause)
    if action["looks"] == "clothes":
        return go_through_the_stall(db, seed, world, profile, us, state, now, cause)
    worn = [p for p in wardrobe.wardrobe(db, profile) if p["wear"] > 0.7 and p["mended"] < 3 and p["is"]["slot"] != "feet"]
    if not worn:
        return None
    p = max(worn, key=lambda p: (p["fond"], p["wear"], p["id"]))
    db.execute("UPDATE garment SET wear = wear - 0.3, mended = mended + 1, fond = min(1, fond + 0.05) WHERE id = ?", (p["id"],))
    add_event(db, now, "clothes", f"mends {wardrobe.named([p])}", {"because": f"it was {p['wear']:.0%} worn through"}, cause_id=cause)
    return f"{wardrobe.named([p])} will last a while longer"


def cut_hair(db, seed, world, profile, us, state, now, cause):
    levels, hair = today(db, seed, world, profile, us, state, now, "free")["levels"], figure.levels_now(db, now)
    options = []
    last = db.execute("SELECT max(minute) FROM event WHERE kind = 'body' AND (text LIKE 'gets a whole new haircut%' OR text LIKE '%may grow again%')").fetchone()[0]
    since = (now - last) / DAY if last is not None else 300
    for name, way in sorted(things(profile, "cuts").items()):
        if way.get("to", 0) < hair["hair"] - 1 and not (way.get("to") and abs(way["to"] - hair["hair_liked"]) < 3) and not (way.get("grows") and hair["hair_liked"] > 36):
            parts = {"usual": 10 * way.get("usual", 0), **{k: round(10 * lean({k: w}, levels), 2) for k, w in way.get("leans", {}).items()}}
            parts["hair_as_it_is"] = -12 * profile["body"].get("hair", 0) if way.get("to") else 0
            parts["only_just_changed"] = -14 * max(0, 1 - since / 300) if way.get("to") or way.get("grows") else 0
            parts["hardly_longer"] = -12 if not way.get("to") and not way.get("grows") and hair["hair"] < 1.1 * hair["hair_liked"] else 0
            options.append({"option": name, "parts": {k: v for k, v in parts.items() if abs(v) >= 0.05}, "score": round(sum(parts.values()), 2)})
    if not options:
        return None
    chosen = pick(seed, now, options, 10, "haircut")["option"]
    way = things(profile, "cuts")[chosen]
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps({"inner": {"at ease": profile["body"]["at_ease"], "cares": profile["body"]["cares"]}}), pack(options), chosen)).lastrowid
    length, big = way.get("to", max(1, hair["hair"] - 1) if way.get("grows") else min(hair["hair_liked"], max(1, hair["hair"] - 1))), "to" in way
    event = add_event(db, now, "body", f"gets {'a haircut' if not big else 'a whole new haircut'}: {way['text']} ({hair['hair']:.0f} to {length:.0f} cm)", {}, decision, cause)
    before = hair["hair_liked"]
    figure.set_level(db, now, "hair", length)
    figure.set_level(db, now, "unwashed", 0)
    if way.get("grows"):
        figure.set_level(db, now, "hair_liked", before + way["grows"])
    if big and us:
        meaning = take(db, seed, profile, us, state, now, "new_hair", 0.5, "has a whole new haircut", event)
        figure.set_level(db, now, "hair_liked", before if meaning.get("regrets") else length)
        regrets = bool(meaning.get("regrets"))
        words = world["voice"].get("looks", {}).get("bad_hair" if regrets else "new_hair")
        news = {"news": {"weight": 0.5, "good": not regrets, "words": words.format(cut=way["text"])}, "already_felt": True} if words else {}
        sinks_in(db, now, meaning, {"hair": 1}, "the new haircut", event, **news)
    return "looks different now" if big else "it may grow now" if way.get("grows") else "tidier now"


def go_through_the_stall(db, seed, world, profile, us, state, now, cause):
    """What is for sale is chance. What they pick, if anything, is them."""
    day = today(db, seed, world, profile, us, state, now, "free")
    kinds, colours, styles = (things(profile, t) for t in ("kinds", "colours", "styles"))
    for_sale = [k for k, kind in sorted(kinds.items()) if kind.get("sold", True) and profile["taste"].get(f"kind:{k}", 0) > NEVER_MIND]
    owned, mine = wardrobe.wardrobe(db, profile), figure.levels_now(db, now)["weight"]
    f = facts(db, seed, world, profile, state, now, us["feelings"] if us else (), {"goals": {}})
    options, offers = [{"option": NOTHING, "parts": {"does_without": 9}, "score": 9}], {}
    for n in range(OFFERS):
        kind, colour = for_sale[int(draw(seed, now, n, "kind on offer") * len(for_sale))], sorted(colours)[int(draw(seed, now, n, "colour on offer") * len(colours))]
        own = list(kinds[kind].get("styles", ()))
        if draw(seed, now, n, "something about it") < 0.35:
            own.append(sorted(s for s in styles if s != "work")[int(draw(seed, now, n, "style on offer") * (len(styles) - ("work" in styles)))])
        price, what = round(kinds[kind]["price"] * (0.7 + 0.6 * draw(seed, now, n, "price"))), f"{colour} {kinds[kind]['called']}"
        piece = {"what": what, "kind": kind, "colour": colour, "styles": sorted(set(own)), "is": kinds[kind], "size": mine}
        if price > max(0, state["coins"]):
            options.append({"option": what, "blocked": f"costs {price} coins"})
            continue
        now_and_later = {**day, "cold": 0.5 * day["cold"] + 0.5 * kinds[kind].get("warm", 0.5)}        # it will not always be this warm
        weighed = weigh_to_buy(profile, piece, now_and_later)
        weighed["needed"] = 9 * min(1, f["short_of"].get(kinds[kind]["slot"], 0))
        weighed["has_one"] = -(7.0 if kinds[kind]["slot"] == "layer" else 4.0) * sum(p["kind"] == kind for p in owned) - 5 * any(p["kind"] == kind and p["colour"] == colour for p in owned)
        weighed["price"] = -35 * price / max(1, state["coins"])
        weighed = {k: round(v, 2) for k, v in weighed.items() if abs(v) >= 0.05}
        if what not in offers:
            offers[what] = piece, price
            options.append({"option": what, "parts": weighed, "score": round(sum(weighed.values()), 2)})
    chosen = pick(seed, now, options, 5, "what to buy")["option"]
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps({"inner": {"at ease": profile["body"]["at_ease"], "cares": profile["body"]["cares"]}}), pack(options), chosen)).lastrowid
    if chosen == NOTHING:
        add_event(db, now, "clothes", "goes through the clothes at the market and leaves them there", {}, decision, cause)
        return "nothing worth buying"
    piece, price = offers[chosen]
    words = world["voice"].get("looks", {}).get("bought_many" if piece["is"].get("many") else "bought")
    data = {"means": "new_clothes", "weight": 0.3, "leaves": {"taste": {f"colour:{piece['colour']}": 0.2, f"kind:{piece['kind']}": 0.2}}}
    if words:
        data["news"] = {"weight": 0.3, "good": True, "words": words.format(what=piece["what"])}
    event = add_event(db, now, "clothes", f"buys {a_piece(profile, piece['kind'], piece['colour'])} at the market, for {price} coins", data, decision, cause)
    state["coins"] -= price
    wardrobe.add_piece(db, now, piece["what"], piece["kind"], piece["colour"], piece["styles"], None, 0.15, 0.0, mine, event)
    return f"now owns the {piece['what']}"


def weigh_to_buy(profile, piece, day):
    parts = weigh(profile, piece, day)["parts"]
    return {name: points for name, points in parts.items() if name not in ("free", "tight", "again")}
