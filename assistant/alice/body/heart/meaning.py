"""What something means to this person, right now. The same thing can be taken in several ways."""

from body.brain.choose import pick
from body.heart.feelings import feel
from body.heart.makeup import inner_state, lean

NEAR = 8                          # meanings this close to the best fit can still win


def take(db, seed, profile, us, state, now, what, weight, why, event_id, person=None, side=None):
    """Decide how it is taken, and feel what comes with that. Returns the meaning."""
    meanings = profile["makeup"]["meanings"].get(what, {})
    levels = inner_state(db, profile, us, state, now, person) | {f"by_{side}": 1}      # by_temper: when it came from their temper
    options = [{"option": name, "score": round(10 * (m.get("usual", 0) + lean(m.get("leans", {}), levels)), 2)}
               for name, m in sorted(meanings.items()) if not m.get("off")]
    if not options:
        return {}
    meaning = meanings[pick(seed, now, options, NEAR, f"means {what} {event_id}")["option"]]
    for name, share in sorted(meaning.get("feels", {}).items()):
        feel(db, profile, now, name, weight * share, why, event_id, person, meaning["text"])
    return meaning


def what_it_was(event, data):
    """Which kind of thing an event was, for heart/base/meanings.toml."""
    if "means" in data:
        return data["means"]
    if data.get("mark") in ("finished", "gave_up", "learned", "kindness"):
        return data["mark"]
    return "good_thing" if data.get("news", {}).get("good", True) else "bad_thing"
