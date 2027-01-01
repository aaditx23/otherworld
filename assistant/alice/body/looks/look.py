"""Showing a body from the outside: the mirror, the wardrobe, and a few lines for the language model."""

from body.heart import friendship
from body.looks import figure, mirror, wardrobe
from body.looks.own import has_looks
from body.outside.clock import DAY, day_of, show
from body.outside.town import temperature

NO_BODY = ("Nobody has described this body yet, so there is nothing to see. New lives get one from character/looks.toml;"
           " a life that is already going on gets it with: ./start refresh --body")


def here_and_now(db):
    """Everything needed to look at someone at this moment."""
    from body.nerves import live
    seed, world, profile = live.load(db)
    if not has_looks(profile):
        return None
    _, state = live.right_now(db)
    return seed, world, profile, state, db.execute("SELECT minute FROM world").fetchone()[0]


def show_mirror(db):
    found = here_and_now(db)
    if not found:
        return NO_BODY
    seed, world, profile, state, now = found
    us, name = friendship.load(db, seed, now), profile["name"]
    seen = mirror.seen_today(db, seed, world, profile, state, now, us["feelings"] if us else (), us["mood"] if us else 0)
    levels, outfit, them = figure.levels_now(db, now), wardrobe.wearing(db, profile), world["pronouns"]
    age = profile.get("age")
    lines = [f"{name}{f', {age + day_of(now) // 365}' if age else ''}, in front of the mirror. {show(now)}", ""]
    for key, part in seen.items():
        text = part["looks"]
        if key == "hair":
            text += f". {levels['hair']:.0f} cm now" + (f", {outfit['hair'].replace('hair ', '')}" if outfit and outfit["hair"] else "")
        if key == "beard":
            text += f". {levels['beard']:.0f} cm now"
        text += "".join(f". Now {t}" for t in part["today"])
        lines.append(f"{part['called'][0].upper() + part['called'][1:]:<17}{text}")
        lines += [f"{'':<17}{m['words']}" + (f", from day {day_of(m['minute'])}" if m["event_id"] else "") + (f": {m['story']}" if m["story"] else "") for m in part["marks"]]
        feels = mirror.in_words(part["likes_it"])
        if feels:
            thinks = part.get("thinks") if part["likes_it"] * part.get("likes", 0) > 0 else None
            lines.append(f"{'':<17}{them['they']} {feels}" + (f": \"{thinks}\"" if thinks else ""))
    lines += ["", "Wearing"]
    asleep = state["doing"] and state["doing"]["option"] == "sleep"
    night = [p for p in wardrobe.wardrobe(db, profile) if p["is"]["slot"] == "night"]
    if asleep:
        lines.append(f"  asleep, in {wardrobe.named(sorted(night, key=lambda p: -p['fond'])[:1]) or 'nothing much'}")
    elif outfit:
        lines += [f"  {p['what']}" + (f", {state_of(p)}" if state_of(p) else "") for p in outfit["pieces"]]
        lines += [f"  all of it {outfit['spoiled']}"] if outfit["spoiled"] else []
        lines += [f"  (./start why {outfit['event_id']} explains the choice)"]
    lines += ["", f"At home in {them['their']} own skin: {profile['body']['at_ease']:.0%}. Cares how things look: {profile['body']['cares']:.0%}"]
    return "\n".join(lines)


def state_of(p):
    words = [next((word for limit, word in ((0.15, "nearly new"), (0.65, ""), (0.85, "worn"), (9, "nearly worn through")) if p["wear"] <= limit), ""),
             "mended" if p["mended"] else ""]
    return ", ".join(w for w in words if w)


def show_clothes(db):
    found = here_and_now(db)
    if not found:
        return NO_BODY
    seed, world, profile, state, now = found
    outfit, name = wardrobe.wearing(db, profile), profile["name"]
    lines = [f"Today: {temperature(seed, day_of(now), world)} degrees", f"Wearing: {wardrobe.named(outfit['pieces']) if outfit else 'nothing yet'}"
             + (f", {outfit['hair']}" if outfit and outfit["hair"] else ""), "", "Everything there is to wear"]
    for p in sorted(wardrobe.wardrobe(db, profile), key=lambda p: (p["is"]["slot"], -p["times"], p["id"])):
        notes = [f"worn {p['times']} times" if p["is"]["slot"] != "night" else "for the night", state_of(p), "in the wash" if p["clean_at"] > now else "", "loves it" if p["fond"] >= 0.5 else "gone off it" if p["fond"] <= -0.2 else "",
                 f"bought on day {day_of(p['got'])}" if p["event_id"] else "", p["story"] or ""]
        lines.append(f"  {p['what']:<40}{'; '.join(n for n in notes if n)}")
    gone = db.execute("SELECT * FROM garment WHERE gone_at IS NOT NULL ORDER BY gone_at DESC LIMIT 6").fetchall()
    lines += ["", "No longer worn"] + [f"  {g['what']:<40}{g['gone_why']}, day {day_of(g['gone_at'])}" for g in gone] if gone else []
    lines += ["", "Taste now (was: when this life began)"]
    for group in ("colour", "style", "kind"):
        rows = db.execute("SELECT * FROM nature WHERE part = 'taste' AND name LIKE ? ORDER BY level DESC, name", (f"{group}:%",)).fetchall()
        rows = [r for r in rows if abs(r["level"]) >= 0.25 or abs(r["level"] - r["start"]) >= 0.1]
        lines.append(f"  {group + 's':<9}" + ", ".join(f"{r['name'].split(':')[1].replace('_', ' ')} {r['level']:+.0%}" + (f" (was {r['start']:+.0%})" if abs(r["level"] - r["start"]) >= 0.1 else "") for r in rows))
    lately = db.execute("SELECT * FROM event WHERE minute > ? AND (kind IN ('clothes', 'remark', 'body', 'mirror') OR data LIKE '%\"taste\"%'"
                        " OR (kind = 'growth' AND text LIKE 'has come to like%')) ORDER BY id DESC LIMIT 20", (now - 60 * DAY,)).fetchall()
    lines += ["", "What happened around it lately (./start why NUMBER explains it)"]
    return "\n".join(lines + ([f"  {show(e['minute']):<16}{e['text']}  #{e['id']}" for e in reversed(lately)] or ["  nothing worth a mention"]))


def in_short(db, profile, now):
    """For a language model: what they look like, what they make of it, and what they have on. Always short."""
    if not has_looks(profile):
        return []
    parts, body, outfit = profile["looks"]["parts"], profile["body"], wardrobe.wearing(db, profile)
    main = "; ".join(f"{name}: {parts[name]['looks']}" for name in ("height", "build", "hair", "eyes", "skin") if name in parts)
    strong = sorted(mirror.whole_body(profile), key=lambda n: (-abs(body[n]), n))[:3]
    likes = ", ".join(f"{mirror.in_words(body[n]).replace(' it', '')} {parts.get(n, {}).get('called', n)}" for n in strong if mirror.in_words(body[n]))
    return [f"Your body: {main}"[:330] + (f". You: {likes}" if likes else ""),
            f"You have on: {wardrobe.named(outfit['pieces'])}{', ' + outfit['hair'] if outfit['hair'] else ''}" if outfit else ""]
