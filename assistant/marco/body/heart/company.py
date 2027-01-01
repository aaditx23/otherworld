"""Being with someone in town while something is going on inside: saying it, hiding it, or being seen through."""

from body.brain import mind as minds
from body.heart import friendship
from body.heart.closeness import grow_closer
from body.heart.meaning import take
from body.heart.secrets import behind, own_up
from body.heart.showing import let_slip, show_or_hide
from body.outside.chance import draw

NOT_A_STRANGER = 0.15             # strangers do not get to see anything, and do not notice


def with_this_inside(db, seed, world, profile, state, now, person, cause):
    us, mind = friendship.load(db, seed, now), minds.load(db, world, now)
    close = mind["closeness"].get(person, 0)
    if close < NOT_A_STRANGER:
        return
    slip = let_slip(db, seed, profile, now, us["feelings"], person, cause, notices=close)
    if slip:
        take(db, seed, profile, us, state, now, "seen_through", 0.4, f"{person} could tell that something was wrong", slip, person)
        return grow_closer(db, mind, now, person, 0.01)
    face = show_or_hide(db, seed, profile, us, state, now, person, close, cause)
    if not face or face["way"] != "say_it":
        return
    secret, event = behind(db, face["feeling"], person), face["event"]
    if secret:
        event = own_up(db, profile, now, us["feelings"], person, close, secret, cause=face["event"])
    listens = draw(seed, now, person, "listens") < 0.6 + 0.4 * close
    take(db, seed, profile, us, state, now, "understood" if listens else "judged", 0.3 + 0.4 * face["feeling"]["now"],
         f"told {person}, who {'listened' if listens else 'shrugged it off'}", event, person)
    grow_closer(db, mind, now, person, 0.02 if listens else -min(0.01, close))
