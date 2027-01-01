"""Falling ill, by chance, for a few days."""

from body.diary.record import add_event
from body.outside.chance import draw
from body.outside.clock import DAY, day_of
from body.voice.wording import say_it


def is_ill(seed, world, day):
    """In some four-week stretches the character falls ill for a few days."""
    illness = world.get("illness", {"chance": 0, "days": 0})
    stretch, start = day // 28, 28 * draw(seed, "illness starts", day // 28)
    return draw(seed, "illness", stretch) < illness["chance"] and 0 <= day % 28 - int(start) < illness["days"]


def fall_ill(db, seed, world, now):
    if is_ill(seed, world, day_of(now)) and not db.execute(
            "SELECT 1 FROM event WHERE kind = 'ill' AND minute > ?", (now - 10 * DAY,)).fetchone():
        news = {"weight": 0.5, "good": False, "words": say_it(world, "news", "ill")}
        add_event(db, now, "ill", "comes down with something", {"news": news, "means": "ill", "because": "illness comes by chance"})
