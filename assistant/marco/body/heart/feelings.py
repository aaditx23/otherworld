"""Feelings: each one has a cause, is felt as strongly as this person feels things, and fades by itself."""

import math
from collections import Counter

from body.outside.clock import DAY

FELT = 0.03                       # weaker than this is not felt any more
STRENGTH = 18                     # points a feeling at full strength adds to what it makes someone want


def felt_now(db, now):
    """Every feeling still felt, with how strong it is now."""
    feelings = []
    for row in db.execute("SELECT * FROM feeling WHERE person_id = 1 AND gone_at > ? ORDER BY id", (now,)):
        feelings.append({**dict(row), "now": row["strength"] * 0.5 ** (max(0, now - row["minute"]) / DAY / row["half_life"])})
    return [f for f in feelings if f["now"] > FELT]


def fades_out(now, strength, half_life):
    return now + int(half_life * DAY * math.log2(max(strength, FELT) / FELT)) + 1


def feel(db, profile, now, name, strength, why, event_id, about=None, meaning=None, parent=None, stir=None, depth=0):
    """Feel something. `about` is whom it concerns: you, someone in town, or nobody."""
    kind = profile["makeup"]["feelings"].get(name)
    if not kind:
        return None                                       # taken away for this person
    strength *= kind.get("readiness", 1) * max(0, 1 + sum(w * (profile["traits"].get(t, 0.5) - 0.5) for t, w in sorted(kind.get("leans", {}).items())))
    strength = min(1.0, strength)
    if strength <= FELT:
        return None
    against = min(1.0, 2 * max(0, -kind.get("moves", {}).get("them", 0)))
    return db.execute("INSERT INTO feeling (person_id, minute, name, strength, half_life, why, event_id, about, pleasant, against, meaning,"
                      " parent, stir, depth, gone_at) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (now, name, strength, kind["lasts"], why, event_id, about, kind["pleasant"], against, meaning, parent, stir, depth,
                       fades_out(now, strength, kind["lasts"]))).lastrowid


def reset(db, feeling, now, strength, half_life):
    db.execute("UPDATE feeling SET strength = ?, minute = ?, half_life = ?, gone_at = ? WHERE id = ?",
               (strength, now, half_life, fades_out(now, strength, half_life), feeling["id"]))


def reshape(db, feeling, now, keep=1, slower=1):
    """Lighter, or slower to fade, without becoming fresh again."""
    half_life, age = feeling["half_life"] * slower, max(0, now - feeling["minute"]) / DAY
    strength = feeling["now"] * keep / 0.5 ** (age / half_life)
    db.execute("UPDATE feeling SET strength = ?, half_life = ?, gone_at = ? WHERE id = ?",
               (strength, half_life, fades_out(feeling["minute"], strength, half_life), feeling["id"]))


def ease(db, us, now, keep, half_life):
    """What is held against you is never deleted: it is made smaller, and fades faster from here."""
    for f in us["feelings"]:
        if f["about"] == "you" and f["against"]:
            reset(db, f, now, f["now"] * keep, min(f["half_life"], half_life))


def make_up(db, us, now, person, keep=0.2):
    """Guilt towards someone, after saying sorry."""
    for f in us["feelings"]:
        if f["about"] == person and f["name"] in ("guilty", "ashamed"):
            reset(db, f, now, f["now"] * keep, f["half_life"])


def mood_of(feelings, now):
    """From -1 to 1. What is fresh makes the day. What is old is about someone or something, and weighs on it less."""
    return math.tanh(sum(f["pleasant"] * f["now"] * (0.4 + 0.6 * 0.5 ** (max(0, now - f["minute"]) / DAY / 4)) for f in feelings))


def summed(feelings):
    """How much of each feeling there is. Asking for one that is not there gives 0."""
    total = Counter()
    for f in feelings:
        total[f["name"]] += f["now"]
    return total


def anger_at(feelings, person):
    """How close someone is to snapping at this person. Anger about other things leaks out too."""
    return sum(f["now"] * (1 if f["about"] == person else 0.5) * {"angry": 1, "bitter": 0.4, "frustrated": 0.3}.get(f["name"], 0) for f in feelings)


def urges(profile, feelings):
    """What all of it makes someone want: {want: {feeling: points}}, and the same per person it is about."""
    general, towards = {}, {}
    for f in feelings:
        for want, way in profile["makeup"]["feelings"].get(f["name"], {}).get("moves", {}).items():
            points = STRENGTH * way * f["now"]
            group = towards.setdefault(f["about"], {}) if want == "them" else general.setdefault(want, {})
            group[f["name"]] = max(-STRENGTH * 1.2, min(STRENGTH * 1.2, group.get(f["name"], 0) + points))
    return general, towards


def urge_parts(urges_now, wants, person=None):
    """The score parts feelings add to one option. wants: how much the option offers of each thing."""
    general, towards = urges_now
    parts = {}
    for want, amount in wants.items():
        for name, points in general.get(want, {}).items():
            parts[name] = parts.get(name, 0) + points * amount
    for name, points in towards.get(person, {}).items() if person else ():
        parts[name] = parts.get(name, 0) + points
    return {name: points for name, points in parts.items() if abs(points) >= 0.5}
