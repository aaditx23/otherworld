"""Living in a body, one day after the other. The only way in for the rest: everything here does nothing without looks."""

from body.diary.record import add_event
from body.looks import figure, mirror, wardrobe
from body.looks.dressing import before_going_out, get_dressed, occasion_of
from body.looks.others import happens_to_them, moment_of, remark, something_on_someone
from body.looks.own import has_looks
from body.outside.chance import draw
from body.outside.clock import DAY, day_of
from body.outside.town import is_raining


def begin(db, character, now):
    if has_looks(character):
        figure.begin(db, character, now)
        wardrobe.begin(db, character, now)


def morning(db, seed, world, profile, us, state, now, cause=None):
    """Washed, or not, then dressed, then perhaps a look in the mirror."""
    if not has_looks(profile):
        return
    low = max((f["now"] for f in us["feelings"] if f["name"] in ("down", "ashamed", "overwhelmed")), default=0) if us else 0
    bothers = 0.6 + 0.35 * profile["traits"]["conscientiousness"] + 0.3 * profile["body"]["cares"] - 0.6 * low
    levels = figure.levels_now(db, now)
    if draw(seed, now, "washes") < bothers:
        figure.wash(db, now, hair=levels["unwashed"] > 0.35)
    chin = profile["looks"].get("parts", {}).get("chin", {})
    if chin.get("shaves") and draw(seed, now, "shaves") < bothers - 0.1:
        figure.set_level(db, now, "beard", 0)
    elif levels["beard_liked"] and levels["beard"] > 1.35 * levels["beard_liked"]:
        figure.set_level(db, now, "beard", levels["beard_liked"])
        add_event(db, now, "body", "trims the beard", {"because": f"it had grown to {levels['beard']:.0f} cm"}, cause_id=cause)
    event = get_dressed(db, seed, world, profile, us, state, now, occasion_of(world, now), cause)
    if us:
        mirror.look(db, seed, world, profile, us, state, now, event)


def first_thing(db, seed, world, profile, us, state, now):
    """Nobody begins their life without clothes on."""
    if has_looks(profile) and not db.execute("SELECT 1 FROM outfit").fetchone():
        morning(db, seed, world, profile, us, state, now)


def leaving_home(db, seed, world, profile, us, state, now, name):
    if has_looks(profile):
        before_going_out(db, seed, world, profile, us, state, now, name)


def at_night(db, seed, world, profile, now):
    if has_looks(profile):
        figure.overnight(db, seed, world, profile, now)
        wardrobe.how_the_day_sticks(db, profile, now)
        wardrobe.do_the_laundry(db, world, profile, now)


def after_doing(db, seed, world, profile, us, state, now, name, person, minutes, cause, close=0):
    """What it did to the body, to the clothes, and what others made of them."""
    if not has_looks(profile):
        return
    action, place = world["actions"][name], state["place"]
    figure.after_doing(db, seed, world, profile, now, minutes, action, place, cause)
    moment = db.execute("SELECT * FROM event WHERE kind = 'moment' AND cause_id = ? AND minute = ?", (cause, now)).fetchone()
    happens_to_them(db, world, profile, now, moment_of(world, moment), moment["id"] if moment else None)
    get_soaked(db, seed, world, profile, now, place, cause)
    if us and not action.get("by_phone"):
        remark(db, seed, world, profile, state, now, person, close, us["feelings"], cause)
    something_on_someone(db, seed, world, profile, now, place, cause)


def get_soaked(db, seed, world, profile, now, place, cause):
    outfit = wardrobe.wearing(db, profile)
    if not world["places"][place].get("outdoors") or not is_raining(seed, day_of(now), world) or not outfit or outfit["spoiled"]:
        return
    if not any(p["is"].get("rain") and p["is"]["slot"] == "layer" for p in outfit["pieces"]):
        wardrobe.spoil(db, "wet")
        if not db.execute("SELECT 1 FROM event WHERE kind = 'inside' AND text LIKE 'is soaked%' AND minute > ?", (now - 7 * DAY,)).fetchone():
            add_event(db, now, "inside", "is soaked to the skin", {"because": f"it rained, and nothing worn that day keeps the rain out: {wardrobe.named(outfit['pieces'])}",
                                                                   "means": "soaked", "weight": 0.25}, cause_id=cause)
