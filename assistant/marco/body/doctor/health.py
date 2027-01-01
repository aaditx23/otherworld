"""Numbers that show whether a stretch of life looks healthy."""

import json
from collections import Counter

from body.outside.clock import DAY, day_of

CRITICAL = 0.15


def minutes_below(start, end, minutes, limit=CRITICAL):
    """Needs fade in a straight line, so the time spent below a limit is exact."""
    if start <= limit:
        return minutes
    if end >= limit:
        return 0
    return minutes * (limit - end) / (start - end)


def gather(db):
    rows = db.execute("SELECT minute, data FROM event WHERE kind = 'finish' ORDER BY id").fetchall()
    time, count, critical, lowest = Counter(), Counter(), Counter(), {}
    days, order = {}, []
    for row in rows:
        data = json.loads(row["data"])
        name, minutes = data["option"], row["minute"] - data["from"]
        time[name] += minutes
        count[name] += 1
        order.append(name)
        days.setdefault(day_of(data["from"]), []).append(name)
        for need, low in data["low"].items():
            if need == "rest" and name in ("sleep", "nap"):
                continue                                # going to bed tired is the cure, not the problem
            critical[need] += minutes_below(data["before"][need], low, minutes)
            lowest[need] = min(lowest.get(need, 1), low)
    streak = best = 0
    streak_of = None
    for previous, name in zip([None, *order], order):
        streak = streak + 1 if name == previous else 1
        if streak > best:
            best, streak_of = streak, name
    whole = [tuple(days[d]) for d in sorted(days)][1:-1]     # skip the partial ends
    return {
        "days": sum(time.values()) / DAY, "time": time, "count": count, "critical": critical,
        "lowest": lowest, "longest_streak": best, "streak_of": streak_of, "whole_days": len(whole),
        "different_days": len(set(whole)),
        "actions_per_day": len(order) / max(1, sum(time.values()) / DAY),
    }


def show_report(db):
    r = gather(db)
    if not r["time"]:
        return "Nothing has happened yet."
    lines = [f"{r['days']:.1f} days lived, {r['actions_per_day']:.1f} activities a day", "",
             f"{'activity':<14}{'hours/day':>10}{'times':>7}"]
    for name, minutes in r["time"].most_common():
        lines.append(f"{name:<14}{minutes / 60 / r['days']:>10.2f}{r['count'][name]:>7}")
    lines += ["", f"{'need':<14}{'lowest':>10}{'critical hours':>16}"]
    for need in sorted(r["lowest"]):
        lines.append(f"{need:<14}{r['lowest'][need]:>10.0%}{r['critical'][need] / 60:>16.1f}")
    lines += ["", f"longest run of the same activity: {r['longest_streak']} ({r['streak_of']})",
              f"days with a different order of activities: {r['different_days']} of {r['whole_days']}"]
    return "\n".join(lines)
