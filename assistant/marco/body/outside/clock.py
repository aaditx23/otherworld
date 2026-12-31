"""World time: whole minutes since midnight at the start of day 1."""

HOUR = 60
DAY = 24 * HOUR


def day_of(minute):
    return minute // DAY + 1


def weekday_of(minute):
    return minute // DAY % 7 + 1


def hour_of(minute):
    return minute % DAY / 60


def show(minute):
    return f"Day {day_of(minute)}, {minute % DAY // 60:02}:{minute % 60:02}"
