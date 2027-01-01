"""What happened before this life began.

Each core memory points to an event from before day one. It never fades completely, mostly stays
in the background, and comes up when something stirs it. Some are only told once there is enough trust.
"""

import json

from body.brain import memory
from body.outside.clock import DAY

YEAR = 365 * DAY
STIRRED_AGAIN_AFTER = 60 * DAY


def begin(db, character):
    for m in character.get("past", {}).get("memories", []):
        minute = min(-DAY, (m["age"] - character["age"]) * YEAR)
        event = db.execute("INSERT INTO event (person_id, minute, kind, text, data, origin) VALUES (1, ?, 'past', ?, ?, 'before')",
                           (minute, m["what"], json.dumps({"because": "it happened before this life began"}))).lastrowid
        about = memory.tags(" ".join([m["what"], m["words"], *m.get("with", []), *m.get("about", [])]))
        memory.keep(db, {"id": event, "minute": minute}, m["words"], about, m["importance"], 1 if m["good"] else -1,
                    core=1, guard=0 if m.get("known") else m.get("trust_needed", 0))


def stir(db, profile, us, now, name, cause):
    """Something touched a value or fear, so the memory that left it there comes back."""
    for m in profile.get("past", {}).get("memories", []):
        if name not in m.get("left", ()):
            continue
        text = f"is reminded of the past: {m['what']}"
        if db.execute("SELECT 1 FROM event WHERE kind = 'stirred' AND text = ? AND minute > ?",
                      (text, now - STIRRED_AGAIN_AFTER)).fetchone():
            continue
        data = {"because": f"it touched this: {name}", "feels": m.get("feels", {"nostalgic": 0.7, "happy": 0.4} if m["good"] else {"down": 0.8}),
                "weight": m["importance"] / 2}
        untold = not m.get("known") and not db.execute("SELECT 1 FROM news WHERE words = ? UNION ALL SELECT 1 FROM text"
                                                       " WHERE sender = 'me' AND instr(words, ?)", (m["words"], m["words"])).fetchone()
        if untold and us["bond"]["trust"] >= m.get("trust_needed", 0):      # then it is something to tell you
            data["news"] = {"weight": round(0.35 + 0.35 * m["importance"], 2), "good": m["good"], "words": m["words"]}
        db.execute("INSERT INTO event (person_id, minute, kind, text, data, cause_id) VALUES (1, ?, 'stirred', ?, ?, ?)",
                   (now, text, json.dumps(data), cause))
        kept = db.execute("SELECT id FROM memory WHERE words = ?", (m["words"],)).fetchone()
        memory.renew(db, now, kept["id"])
        return                                          # one at a time


def age_at(profile, minute):
    return profile["age"] + minute // YEAR
