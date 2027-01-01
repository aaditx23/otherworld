"""Memories: what is kept, how it fades, and what comes back when.

The event log is the full diary and is never touched. A memory is the character's own
view of one event and always points back to it. Memories fade, but recalling one makes
it last. Recall looks at a limited handful, so year five costs the same as day one.
"""

import re

from body.outside.clock import DAY

FADED = 0.05                      # below this a memory does not come up by itself
NEVER_BELOW = 0.2                 # a core memory keeps this much of its weight, in the background
COMMON = set("the a an and or but for with was were are you your i'm it's its this that have has had not just how "
             "what when who did does can all out get got going been from they them she her his him too really very "
             "there then than about into over some more much like know think will would could should yes okay haha "
             "hahaha one day today now time good nice great love".split())


def keep(db, event, words, about, importance, tone, core=0, guard=0):
    same = db.execute("SELECT * FROM memory WHERE words = ?", (words,)).fetchone()
    if same:                                            # it happened again: one stronger memory, not two
        db.execute("UPDATE memory SET recalled_at = ?, recalls = recalls + 1, importance = max(importance, ?) WHERE id = ?",
                   (event["minute"], importance, same["id"]))
        return
    row = db.execute("INSERT INTO memory (person_id, minute, words, about, importance, tone, event_id, recalled_at, recalls, core, guard)"
                     " VALUES (1, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
                     (event["minute"], words, " ".join(sorted(set(about))), importance, tone, event["id"], event["minute"], core, guard)).lastrowid
    db.execute("INSERT INTO memory_words (rowid, words, about) VALUES (?, ?, ?)", (row, words, " ".join(about)))


def tags(text):
    """The words worth finding something by."""
    return [w for w in re.findall(r"[a-z][a-z']{2,}", text.lower().replace("’", "'")) if w not in COMMON]


def strength(memory, now):
    """Big moments last for months, small ones for weeks, and recalling one renews it."""
    halves_in = 12 * (1 + 10 * memory["importance"] ** 2) * (1 + 0.5 * min(6, memory["recalls"]))
    now_left = memory["importance"] * 0.5 ** ((now - memory["recalled_at"]) / DAY / halves_in)
    core = "core" in memory.keys() and memory["core"]
    return max(now_left, NEVER_BELOW * memory["importance"]) if core else now_left


def recall(db, now, cue="", most=6, older_than=0, trust=1):
    """The few memories that fit best now, each with the reasons it came up. With less trust, private ones stay out."""
    pool, limit = {}, now - older_than * DAY
    for query in ("ORDER BY minute DESC, id DESC LIMIT 40", "ORDER BY importance DESC, id DESC LIMIT 40",
                  "ORDER BY recalled_at DESC, id DESC LIMIT 20"):
        for row in db.execute(f"SELECT * FROM memory WHERE minute <= ? {query}", (limit,)):
            pool[row["id"]] = (dict(row), 0.0)
    wanted = sorted(set(tags(cue)))
    if wanted:
        search = " OR ".join('"' + w.replace("'", " ").strip() + '"' for w in wanted)
        found = db.execute("SELECT m.*, bm25(memory_words) AS fit FROM memory_words JOIN memory m ON m.id = memory_words.rowid"
                           " WHERE memory_words MATCH ? AND m.minute <= ? ORDER BY fit, m.id LIMIT 40", (search, limit)).fetchall()
        for row in found:                               # bm25: more negative is a better fit
            pool[row["id"]] = (dict(row), row["fit"] / found[0]["fit"] if found[0]["fit"] else 1.0)
    options = []
    for memory, fit in pool.values():
        if memory["guard"] > trust:
            continue
        parts = {"strength": round(strength(memory, now), 3), "fits": round(0.8 * fit, 3)}
        if parts["strength"] >= FADED or fit > 0.5:     # a good reminder brings back even a faded one
            options.append({**memory, "parts": parts, "score": round(sum(parts.values()), 3)})
    options.sort(key=lambda m: (-m["score"], m["id"]))
    chosen = []
    for option in options:                              # five memories of one thing teach less than five things
        alike = sum(len(set(option["about"].split()) & set(c["about"].split())) >= 4 for c in chosen)
        if alike < 2:
            chosen.append(option)
        if len(chosen) == most:
            break
    return chosen


def renew(db, now, memory_id):
    db.execute("UPDATE memory SET recalled_at = ?, recalls = recalls + 1 WHERE id = ?", (now, memory_id))


def remembered(words, about, importance, tone):
    return {"memory": {"words": words, "about": ["you", *tags(about)], "importance": importance, "tone": tone}}
