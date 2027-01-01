"""The town: weather, distances, and who is where. It carries on whatever the character does."""

import math

from body.outside.chance import draw
from body.outside.clock import DAY

MILD = {"coldest": 12, "warmest": 16, "coldest_day": 290}     # for worlds from before there were seasons


def is_raining(seed, day, world):
    return draw(seed, "weather", day) < world["rain_chance"]


def temperature(seed, day, world):
    """Degrees in the afternoon. A year has a cold and a warm half, and every day is a bit different."""
    climate = world.get("climate", MILD)
    middle, swing = (climate["warmest"] + climate["coldest"]) / 2, (climate["warmest"] - climate["coldest"]) / 2
    season = middle - swing * math.cos(2 * math.pi * (day - climate["coldest_day"]) / 365)
    return round(season + 8 * (draw(seed, "temperature", day) - 0.5) - (2 if is_raining(seed, day, world) else 0))


def walk_minutes(world, a, b):
    a, b = world["places"][a], world["places"][b]
    return abs(a["x"] - b["x"]) + abs(a["y"] - b["y"])


def in_hours(hour, periods):
    return any(start <= hour < end for start, end in periods)


def is_away(seed, name, someone, day):
    return draw(seed, "away", name, day // 28) < someone.get("away", 0)


def is_there(seed, name, someone, minute):
    day, hour = minute // DAY + 1, minute % DAY / 60
    if is_away(seed, name, someone, day):
        return False
    if "every" in someone and (day < someone["first"] or (day - someone["first"]) % someone["every"]):
        return False
    return (day - 1) % 7 + 1 in someone["days"] and someone["hours"][0] <= hour < someone["hours"][1]


def hours_a_week(someone):
    return (someone["hours"][1] - someone["hours"][0]) * len(someone["days"]) * 7 / max(7, someone.get("every", 7))
