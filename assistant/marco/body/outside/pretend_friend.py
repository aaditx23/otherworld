"""A pretend version of you, for trying a life out over months in a few seconds.

Chosen when a life begins and saved with it. Without one, only you can answer.
"""

from body.outside.chance import draw
from body.outside.clock import DAY, hour_of

# What this friend says is in world/pretend_you.toml.
# first: how often, each time the character looks at the phone, you write before they do.
# chance: how often you answer. wait: minutes, shortest and longest. tones: how you sound.
STYLES = {
    "attentive": {"chance": 0.92, "wait": (3, 90), "first": 0.03, "tones": ["warm"] * 9 + ["flat"]},
    "busy": {"chance": 0.5, "wait": (180, 1500), "first": 0.006, "tones": ["warm"] * 5 + ["sorry"] * 3 + ["flat"] * 2},
    "cold": {"chance": 0.6, "wait": (60, 900), "tones": ["flat"]},
    "silent": {"chance": 0, "wait": (0, 0), "tones": []},
    # Attentive, then gone from day 30, then back on day 60 with an apology or a real reason.
    "gone_sorry": {"like": "attentive", "gone": (30, 60), "back": "sorry"},
    "gone_reason": {"like": "attentive", "gone": (30, 60), "back": "hard_time"},
    "gone_casual": {"like": "attentive", "gone": (30, 60), "back": "warm"},
}


def begin(db, world, minute):
    style = STYLES.get(world.get("pretend_you"))
    if style and "back" in style:
        db.execute("INSERT INTO coming (minute, tone, words) VALUES (?, ?, ?)",
                   (style["gone"][1] * DAY + 13 * 60, style["back"], world["pretend_lines"]["answers"][style["back"]][0]))


def maybe_write_first(db, seed, world, now):
    """Friends do not only answer. An attentive one also starts a chat now and then."""
    style = STYLES.get(world.get("pretend_you"))
    if not style:
        return
    start, end = style.get("gone", (0, 0))
    first = STYLES[style["like"]] if "like" in style else style
    if start * DAY <= now < end * DAY or draw(seed, now, "you write first") >= first.get("first", 0):
        return
    if not db.execute("SELECT 1 FROM coming").fetchone() and 9 <= hour_of(now) < 21:
        if draw(seed, now, "you have a plan") < 0.12:
            plans = world["pretend_lines"]["plans"]
            yours = plans[int(draw(seed, now, "which plan") * len(plans))]
            db.execute("INSERT INTO coming (minute, tone, words, plan, plan_days) VALUES (?, 'warm', ?, ?, 3)", (now + 5, yours["words"], yours["plan"]))
            return
        first = world["pretend_lines"]["first"]
        db.execute("INSERT INTO coming (minute, tone, words) VALUES (?, 'warm', ?)",
                   (now + 5, first[int(draw(seed, now, "first words") * len(first))]))


def maybe_answer(db, seed, world, now, kind, text):
    style = STYLES.get(world.get("pretend_you"))
    if not style or kind == "bye":
        return
    start, end = style.get("gone", (0, 0))
    style = STYLES[style["like"]] if "like" in style else style
    if start * DAY <= now < end * DAY or draw(seed, text, "you answer") >= style["chance"]:
        return
    if db.execute("SELECT 1 FROM coming WHERE minute < ?", (now + 2 * DAY,)).fetchone():
        return                                            # already going to write
    shortest, longest = (1, 6) if kind in ("answer", "confide", "slip", "own_up") and style["wait"][0] < 60 else style["wait"]
    minute = now + shortest + int((longest - shortest) * draw(seed, text, "you wait") ** 2)
    if hour_of(minute) < 7.5:                             # you sleep too
        minute += int((7.5 - hour_of(minute)) * 60) + int(60 * draw(seed, text, "you wake"))
    if start * DAY <= minute < end * DAY:
        return
    tone = style["tones"][int(draw(seed, text, "your tone") * len(style["tones"]))]
    answers = world["pretend_lines"]["answers"]
    if tone == "warm" and "ask" in answers and draw(seed, text, "you ask") < (0.7 if kind == "slip" else 0.015):
        tone = "ask"                                      # a good friend notices, or just asks
    lines = answers["listening"] if tone == "warm" and kind in ("confide", "own_up") and "listening" in answers else answers[tone]
    words = lines[int(draw(seed, text, "your words") * len(lines))]
    db.execute("INSERT INTO coming (minute, tone, words) VALUES (?, ?, ?)", (minute, tone, words))
