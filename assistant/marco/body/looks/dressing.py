"""Getting dressed. What they wear is their own choice, made piece by piece, in front of the wardrobe.

Nothing here says who wears what. Their taste, their body and how they feel about it, the weather, the day
ahead, their mood and what is clean all speak up, and something near the best wins.
"""

import json

from body.brain.choose import pick
from body.diary.record import add_event, pack
from body.heart.makeup import inner_state, lean
from body.heart.nature import pulls
from body.looks import figure, wardrobe
from body.looks.own import things
from body.outside.chance import draw
from body.outside.clock import DAY, day_of, hour_of, weekday_of
from body.outside.town import is_raining, temperature

NEAR = 7
NOTHING = "nothing"
OPTIONAL = {"layer": 11, "extra": 5}         # slots that can stay empty, and what that is worth on a warm day
NOBODY = {"bond": {"trust": 0.5, "closeness": 0.5}, "total": {}, "mood": 0, "feelings": []}


def today(db, seed, world, profile, us, state, now, occasion):
    """Everything about this moment that could matter for what to wear."""
    us = us or NOBODY
    found = figure.signals(db, seed, world, profile, state, now, us["feelings"])
    levels = inner_state(db, profile, us, state, now) | {name: found[name] for name in ("ill", "unwashed_hair")}
    levels |= {"tired": found["tired"], "work": float(occasion == "work"), "evening": float(hour_of(now) >= 17),
               "rain": float(rain_to_see(seed, world, now)), "cares": profile["body"]["cares"] - 0.5}
    degrees = temperature(seed, day_of(now), world)
    return {"levels": levels, "occasion": occasion, "degrees": degrees, "cold": max(0.0, min(1.0, (23 - degrees) / 21)), "mood": us["mood"],
            "weight": figure.levels_now(db, now)["weight"], "cares": profile["body"]["cares"], "now": now}


def rain_to_see(seed, world, now):
    """Early in the morning, a wet day can still look like a dry one."""
    day = day_of(now)
    return is_raining(seed, day, world) and (hour_of(now) >= 11 or draw(seed, day, "it starts later") > 0.15)


def get_dressed(db, seed, world, profile, us, state, now, occasion, cause=None):
    """Choose an outfit and put it on. Returns the event."""
    day, owned, options, chosen = today(db, seed, world, profile, us, state, now, occasion), wardrobe.wardrobe(db, profile), [], []
    for slots in (("top", "whole"), ("bottom",), ("layer",), ("feet",), ("extra",)):
        if slots == ("bottom",) and any(p["is"]["slot"] == "whole" for p in chosen):
            continue
        there = [p for p in owned if p["is"]["slot"] in slots]
        clean = [p for p in there if p["clean_at"] <= now] or there           # if it must be, something that is not
        weighed = [{"option": f"{p['what']}", "piece": p["id"], **weigh(profile, p, day, chosen)} for p in clean]
        if slots[0] in OPTIONAL:
            parts = {"not_needed": OPTIONAL[slots[0]], "weather": round(-16 * day["cold"], 2) if slots[0] == "layer" else 0}
            weighed.append({"option": NOTHING, "slot": slots[0], "parts": {k: v for k, v in parts.items() if v}, "score": round(sum(parts.values()), 2)})
        if not weighed:
            continue
        best = pick(seed, now, weighed, NEAR, f"wears {slots[0]}")
        best["picked"] = True
        options += weighed
        chosen += [p for p in clean if p["id"] == best.get("piece")]
    hair, ways = do_hair(seed, profile, db, day, chosen)
    options += ways
    decision = db.execute("INSERT INTO decision (person_id, minute, situation, options, chosen) VALUES (1, ?, ?, ?, ?)",
                          (now, json.dumps({"outfit": {"degrees": day["degrees"], "rain": bool(day["levels"]["rain"]), "occasion": occasion, "mood": round(day["mood"], 2)}}),
                           pack(options), chosen[0]["what"] if chosen else NOTHING)).lastrowid
    text = ("puts on " if occasion != "out" else "changes into ") + (wardrobe.named(chosen) or NOTHING) + (f", {hair}" if hair else "")
    event = add_event(db, now, "dress", text, {}, decision, cause)
    wardrobe.put_on(db, now, chosen, hair, occasion, event, figure.levels_now(db, now)["dirt"])
    return event


def weigh(profile, piece, day, chosen=()):
    """How much one piece appeals right now, and why."""
    taste, body, levels, kind, now = profile["taste"], profile["body"], day["levels"], piece["is"], day["now"]
    colour, styles = things(profile, "colours").get(piece["colour"], {}), things(profile, "styles")
    own, slot = [s for s in piece["styles"] if s in styles], kind["slot"]
    parts = {"colour": 9 * taste.get(f"colour:{piece['colour']}", 0) + 6 * lean(colour.get("leans", {}), levels) + 4 * colour.get("bright", 0) * day["mood"],
             "kind": 9 * taste.get(f"kind:{piece['kind']}", 0), "fond": 7 * piece.get("fond", 0)}
    if own:
        parts["style"] = sum(8 * taste.get(f"style:{s}", 0) + 6 * lean(styles[s].get("leans", {}), levels) for s in own) / len(own)
        likes = things(profile, "occasions").get(day["occasion"], {}).get("likes", {})
        parts[day["occasion"]] = sum(10 * likes.get(s, 0) for s in own) / len(own) * (1 if day["occasion"] == "work" else 0.4 + day["cares"])
    parts |= weather(kind, slot, day, chosen)
    parts["body"] = 8 * (0.3 + day["cares"]) * (sum(body.get(p, 0) for p in (*kind.get("bares", ()), *kind.get("hugs", ())))
                                                - sum(min(0, body.get(p, 0)) + 0.5 * max(0, body.get(p, 0)) for p in kind.get("hides", ())))
    if slot in ("top", "whole", "extra"):
        parts["suits"] = 4 * (0.2 + day["cares"]) * len(set(colour.get("suits", ())) & set(profile["looks"].get("tones", ())))
    parts["matches"] = sum(match(profile, piece, other) for other in chosen) * (0.4 + day["cares"])
    openness, days = profile["traits"]["openness"], (now - piece["last_worn"]) / DAY if piece.get("last_worn") else 30
    if slot in ("top", "whole", "extra", "bottom"):
        parts["again"] = -(3 + 12 * openness) * max(0, 1 - days / 6) * (0.4 if slot == "bottom" else 1)
    parts["used_to_it"] = 8 * max(0, 0.6 - openness) * min(1, piece.get("times", 0) / 20)
    parts["worn_out"] = -14 * max(0, piece.get("wear", 0) - 0.65) * (0.5 + day["cares"]) * (0.3 if "work" in own and day["occasion"] == "work" else 1)
    parts["tight"] = -25 * max(0, day["weight"] - piece.get("size", 0) - 0.15) if slot in ("bottom", "whole", "top") else 0
    for choice in (f"colour:{piece['colour']}", f"kind:{piece['kind']}", *own):
        crossed, deep = pulls(profile, choice)
        parts |= {name: parts.get(name, 0) + points * 0.6 for name, points in deep.items()}
        if crossed:
            parts["never"] = -50
    parts = {name: round(points, 2) for name, points in parts.items() if abs(points) >= 0.05}
    return {"slot": slot, "parts": parts, "score": round(sum(parts.values()), 2)}


def weather(kind, slot, day, chosen):
    warm, cold, rain = kind.get("warm", 0), day["cold"], day["levels"]["rain"]
    if slot == "layer":
        under = max((p["is"].get("warm", 0) for p in chosen if p["is"]["slot"] in ("top", "whole")), default=0)
        still = max(0, cold - 0.75 * under)
        return {"weather": 26 * min(still, 0.7 * warm) - 22 * max(0, 0.6 * warm - still) - 2, "rain": (11 if rain else -9 if warm < 0.9 else 0) if kind.get("rain") else 0}        # a raincoat in the sun looks odd
    if slot == "extra":
        return {"weather": 9 * warm * (cold - 0.6) if "warm" in kind else 0}
    return {"weather": -(16 if slot != "feet" else 9) * abs(warm - cold), "rain": 5 * rain if kind.get("rain") else 0}


def match(profile, piece, other):
    """Whether two pieces look right together, for someone who minds."""
    colours = things(profile, "colours")
    goes = [colours.get(p["colour"], {}).get("goes") for p in (piece, other)]
    points = 0 if any(goes) else -2 if piece["colour"] == other["colour"] else -8
    return points + 2 * bool(set(piece["styles"]) & set(other["styles"]))


def do_hair(seed, profile, db, day, chosen):
    length, options = figure.levels_now(db, day["now"])["hair"], []
    for name, way in sorted(things(profile, "worn").items()):
        if length >= way["needs"]:
            parts = {"usual": 10 * way.get("usual", 0), "mood_and_day": 10 * lean(way.get("leans", {}), day["levels"])}
            options.append({"option": way["text"], "slot": "hair", "parts": {k: round(v, 2) for k, v in parts.items()}, "score": round(sum(parts.values()), 2)})
    if not options:
        return None, []
    best = pick(seed, day["now"], options, NEAR, "wears hair")
    best["picked"] = True
    return best["option"], options


def occasion_of(world, now):
    works = "work" in world["actions"] and weekday_of(now) in world["work_days"]
    return "work" if works and hour_of(now) < world["actions"]["work"]["shifts"][-1][1] - 1 else "free"


def before_going_out(db, seed, world, profile, us, state, now, name, cause=None):
    """Leaving the house: change first if what is on them will not do. How much it takes depends on how much they care."""
    outfit, cares = wardrobe.wearing(db, profile), profile["body"]["cares"]
    if not outfit:
        return
    evening = name in ("chat", "eat_at_pub", "play", "chess") and hour_of(now) >= 17
    in_work_clothes = any("work" in p["styles"] for p in outfit["pieces"] if p["is"]["slot"] != "feet")
    bother = (30 * bool(outfit["spoiled"]) * (0.3 + cares) + (14 if in_work_clothes else 4) * cares * evening * (outfit["occasion"] != "out"))
    if bother >= 7:
        if figure.levels_now(db, now)["dirt"] > 0.3:
            figure.wash(db, now, hair=False)
        get_dressed(db, seed, world, profile, us, state, now, "out" if evening else occasion_of(world, now), cause)
