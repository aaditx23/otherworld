"""The parts of a person, one sheet at a time: what the model is asked, and what of its answer can be used.

The model only chooses words such as "very high". Numbers come from the lists below, so it never has to invent them.
"""

import re
import string
import tomllib
from pathlib import Path

from maker.shapes import number, one_of, parts, some, text, yes_or_no
from maker.town import (BAD_SIDES, CHOICES, CLOTHES, HAPPENINGS, HEART, LIKEABLE, MARKS, PARTS, PEOPLE, PLACES, SIDES, TONES, TOWN, TRAITS, WAYS, listed)

LEVELS = {"very low": 0.1, "low": 0.3, "ordinary": 0.5, "high": 0.7, "very high": 0.9}
LIKING = {"hates": -0.8, "dislikes": -0.4, "does not mind": 0, "likes": 0.4, "loves": 0.75}
STRENGTH = {"weak": 0.35, "clear": 0.55, "strong": 0.75, "the strongest thing in them": 0.9}
WEIGHT = {"some": 0.5, "a lot": 0.7, "it made them who they are": 0.92}
TOLD = {"you already know": 0, "a friend": 0.55, "only someone they really trust": 0.75, "almost nobody": 0.88}
SOURCE = one_of(["said", "follows", "made up"], "said: it was in the description. follows: it clearly follows from it. made up: you invented it", default="made up")
LINES = tomllib.loads((Path(__file__).parent / "lines.toml").read_text(encoding="utf-8"))
ANOTHER = "another place"
MADE_UP = some(text(most=160), 0, 8, "only what you invented and nobody told you, in a few words each. Empty if there is nothing")


def slug(words):
    return re.sub(r"[^a-z0-9]+", "_", words.lower()).strip("_")[:40]


# ---- who they are

def basics_shape(made):
    return parts(
        name=text("first name, or the name they go by", 30), age=number(18, 100), pronouns=one_of(["she", "he", "they"]),
        about=text("one plain sentence: who this is and what they do. Only what was said, nothing from an earlier life that nobody mentioned", 200),
        money=one_of(["broke", "gets by", "comfortable"]),
        job=parts(text=text("what they do at work, in the third person, beginning with a verb", 80), place=one_of([*PLACES, ANOTHER]),
                  new_place=text("if it is another place: one word for it. Otherwise empty", 20, default=""),
                  effort=one_of(["sits", "on their feet", "hard physical work"]), dirty=one_of(["clean", "a bit dirty", "dirty"]), hands=one_of(["soft", "ordinary", "rough"])),
        friend=parts(story=text("who you are to each other and how you met, in one or two sentences. Write \"you\" for the friend", 250),
                     closeness=one_of(LEVELS, "how much you matter to them"), trust=one_of(LEVELS, "whether they believe you will be there"),
                     forgiving=one_of(LEVELS), teasing=one_of(LEVELS, "how much they tease you")),
        made_up=MADE_UP)


def basics_tell(made):
    return f"""Write down the basics. "You" is the person who wrote the description: in the simulation, they are this person's friend, and they text each other.
They will live in a small town with these places:
{listed(PLACES)}
If they work somewhere else, choose "{ANOTHER}" and name it."""


def basics_tidy(a, made):
    wrong, job = [], a["job"]
    job["new_place"] = slug(job["new_place"])
    if job["place"] == ANOTHER and (not job["new_place"] or job["new_place"] in PLACES):
        wrong.append("job: new_place needs one word for the other place")
        job["place"] = job["new_place"] if job["new_place"] in PLACES else "market"
    if not slug(a["name"]) and not a["name"].strip():
        wrong.append("name is empty")
        a["name"] = "Nobody"
    return wrong


# ---- who they are underneath. Everything after this builds on it

def inside_shape(made):
    return parts(
        wants=text("what they really want, and would not say out loud", 220), instead=text("what they say or do instead", 220),
        lie=text("something they tell themselves that is not true", 220), hurts=text("who gets hurt by how they are, and how", 220),
        close=text("what they do when someone comes too close", 220), alone=text("what they do on an evening alone, and what goes through their head", 220),
        wrong=text("something small and wrong they would really do, and how they would excuse it", 220),
        odd=some(parts(because=text("something from their life or work", 140), does=text("the odd small thing they do because of it, which nobody else would do", 160)), 2, 4))


def inside_tell(made):
    return """Think about who this is. Go further than what you were told: do not repeat it, but say what follows from it.
Be exact, and use things from this life, not from anybody's. Check that nothing you say goes against what you were told."""


# ---- what they are like

def nature_shape(made):
    level = parts(level=one_of(LEVELS), why=text("what in the description says so, in a few words", 160))
    return parts(
        openness=level, conscientiousness=level, extraversion=level, agreeableness=level, neuroticism=level,
        when_close=some(parts(trait=one_of(TRAITS), level=one_of(LEVELS)), 0, 3, "only where they are really different with the few people close to them"),
        wants=parts(**{want: one_of(LEVELS) for want in TOWN["wants"]}), likes=parts(**{name: one_of(LIKING, default="does not mind") for name in LIKEABLE}),
        knows=parts(**{person: one_of(["hardly", "a bit", "well"], default="a bit") for person in PEOPLE}),
        contradictions=some(text(most=160), 1, 4), opinions=some(text(most=160), 2, 5),
        made_up=MADE_UP)


def nature_tell(made):
    return f"""Write down what they are like. Most people are ordinary in most things: choose high or low only where there is a reason.
- openness: tries new things, bores easily. conscientiousness: sticks to duties and plans. extraversion: cheered by people, lonely sooner
- agreeableness: warm, gives in. neuroticism: setbacks and silence hurt more
How much each of these wants matters to them:
{listed({n: w['text'].format(their='their') for n, w in TOWN['wants'].items()})}
What they think of:
{listed(LIKEABLE)}
How well they know these people in town:
{listed(PEOPLE)}"""


# ---- what they hold on to

def heart_shape(made):
    deep = parts(                                               # the reason first: small models think in the order of the fields
        because=text("what in their life it comes from", 160), text=text("the value or fear, as a sentence about them", 200), name=text("one or two words for it", 30),
        strength=one_of(STRENGTH), source=SOURCE)
    return parts(values=some(deep, 1, 3), fears=some(deep, 1, 3), made_up=MADE_UP)


def heart_tell(made):
    return """Write down what they hold on to, and what they are afraid of: what decides how they live, not small habits.
Only as many as are really true of them. One or two good ones are better than three. It does not have to be noble, only theirs."""


def heart_tidy(a, made):
    taken = set()
    for d in a["values"] + a["fears"]:
        d["name"] = slug(d["name"]) or slug(d["text"])[:20].strip("_") or "something"
        if d["name"] in {*HEART["feelings"], *SIDES, *TRAITS}:     # only the name is taken, so there is no need to ask again
            d["name"] = f"{d['name']}_matters" if d in a["values"] else f"fear_of_{d['name']}"
        if d["name"] in taken:
            d["name"] = next(f"{d['name']}_{n}" for n in range(2, 99) if f"{d['name']}_{n}" not in taken)
        taken.add(d["name"])
    return []


# ---- what that makes them do. Asked afterwards: with the list in sight, small models copy it instead of thinking

def deep_names(made):
    return [d["name"] for d in made["heart"]["values"] + made["heart"]["fears"]]


def pulls_shape(made):
    pull = parts(
        does=text("what they really do because of it, on an ordinary day", 160),
        towards=some(one_of(CHOICES), 0, 5, "what it makes them do more"), away=some(one_of(CHOICES), 0, 4, "what it makes them avoid"),
        never=some(one_of([*BAD_SIDES, "confide", "own_up", "say_it", "miss"]), 0, 2, "lines they never cross. Mostly empty"),
        touched_by=some(one_of(MARKS), 1, 3, "what makes it hurt and grow"), eased_by=some(one_of(MARKS), 0, 3, "what makes it weaker"),
        reminded_by=some(text(most=20), 0, 5, "single words that bring it up"))
    return parts(**{name: pull for name in deep_names(made)})


def pulls_tell(made):
    return f"""These are the things they hold on to and are afraid of:
{listed({d['name']: f"{kind}: {d['text']}" for kind, part in (('holds on to', 'values'), ('is afraid', 'fears')) for d in made['heart'][part]})}
Say for each what they do because of it, and then choose what it pulls them towards and away from. A fear pulls towards whatever keeps it away for now, also when that is not good for them.
Choices:
{listed(CHOICES)}
It is touched when one of these happens: {', '.join(MARKS)}."""


def pulls_tidy(a, made):
    for d in a.values():
        if isinstance(d, dict):
            d["away"] = [c for c in d["away"] if c not in d["towards"]]
            d["eased_by"] = [m for m in d["eased_by"] if m not in d["touched_by"]]
            d["reminded_by"] = [w.lower() for w in d["reminded_by"] if w.strip()]
    return []


# ---- their good and bad sides

def sides_shape(made):
    return parts(
        sides=some(parts(side=one_of(SIDES), level=one_of(LEVELS)), 2, 8, "only the ones that are not ordinary in them"),
        feelings=some(parts(feeling=one_of(HEART["feelings"]), comes=one_of(["rarely", "as usual", "easily"]), stays=one_of(["short", "as usual", "long"])), 1, 6, "only where they differ from most people"),
        showing=some(parts(way=one_of(WAYS), how_often=one_of(["hardly ever", "often"])), 1, 4, "what they do with a bad feeling when someone is there, where they differ from most"))


def sides_tell(made):
    return f"""Write down their good and bad sides, and how they feel. Nobody is only good: give them real faults that fit, and make them high.
{listed({**SIDES, **WAYS})}"""


def sides_tidy(a, made):
    low = {s["side"] for s in a["sides"] if s["level"] in ("low", "very low")}
    pulled = {c for d in made["heart"]["values"] for c in made["pulls"][d["name"]]["towards"]}
    return [f"something they hold on to pulls them towards {side}, but the level of {side} is low" for side in sorted(low & pulled)]


def whole_heart(made):
    """What they hold on to and fear, with what it does to them, and their sides."""
    return {part: [d | made["pulls"][d["name"]] for d in made["heart"][part]] for part in ("values", "fears")} | made["sides"]


# ---- what made them

def past_shape(made):
    return parts(
        people=some(parts(name=text("one word: a first name, or what they call them", 20), who=text("who that is or was, in one sentence", 200)), 0, 5),
        memories=some(parts(
            what=text("what happened, in the third person without their name", 140), age=number(3, made["basics"]["age"], "how old they were then"),     # the age after it: small models answer in order
            words=text("how they would tell you in a text, in their own way", 320), matters=one_of(WEIGHT), good=yes_or_no("whether it was a good thing"),
            people=some(text(most=20), 0, 3, "names from people above, or: you"), about=some(text(most=20), 1, 6, "single words that bring it back"),
            left=some(one_of(deep_names(made)), 0, 2, "which value or fear it left behind"), told_to=one_of(TOLD, "who gets to hear it"), source=SOURCE), 3, 6),
        made_up=MADE_UP)


def past_tell(made):
    age = made["basics"]["age"]
    return f"""Write down the few moments that made them who they are. Not a list of tragedies: at least one should be small, and at least one good.
Every strong value or fear should come from somewhere. Keep what was said, and invent only what fits it.
They are {age} now. {', '.join(f'{n} years ago they were {age - n}' for n in (1, 2, 5, 10, 20) if age - n >= 3)}. Someone who had already left cannot be there later."""


def past_tidy(a, made):
    wrong = []
    for p in a["people"]:
        p["name"] = re.sub(r"[^\w-]", "", p["name"]) or "Someone"
    known = {p["name"].lower(): p["name"] for p in a["people"]} | {"you": "you"} | {n.lower(): n for n in PEOPLE}
    for m in a["memories"]:
        strangers = [n for n in m["people"] if n.lower() not in known]
        wrong += [f"{n} is in a memory but not under people" for n in strangers]
        m["people"] = [known[n.lower()] for n in m["people"] if n.lower() in known]
        m["about"] = [w.lower() for w in m["about"]]
    if not any(m["good"] for m in a["memories"]):
        wrong.append("at least one memory should be a good one")
    return wrong


# ---- what they look like

def looks_shape(made):
    part = parts(looks=text("what anyone would see, without their name", 160), likes=one_of(LIKING, "what they think of it", default="does not mind"),
                 thinks=text("what goes through their head about it, in their own words. Mostly empty", 120, default=""))
    return parts(
        **{name: part for name in PARTS}, hair_cm=number(0, 120, "how long the hair is, in centimetres. 2 is very short, 30 reaches the shoulders"),
        beard=text("what the beard looks like, or empty if there is none", 100, default=""), beard_cm=number(0, 40), shaves=yes_or_no("whether they have to shave"),
        at_ease=one_of(LEVELS, "how much at home they are in their own skin"), cares=one_of(LEVELS, "how much they care how they look"),
        tones=some(one_of(TONES), 1, 4, "the ones closest to their hair, eyes and skin"),
        marks=some(parts(part=one_of(PARTS), what=text("what it looks like, and where exactly", 100), story=text("where it is from, in a few words", 140), source=SOURCE), 0, 4),
        made_up=MADE_UP)


def looks_tell(made):
    return """Write down what they look like, from head to feet, so that they know exactly what is in the mirror.
Plain and precise, like a passport and a good friend together: shapes, colours, sizes, small oddities. Nobody is perfect, and hardly anybody is ugly.
Nothing intimate and nothing sexual. Scars and the like only belong under marks, and most people have none or one. They like some parts of themselves, dislike one or two, and do not think about most."""


# ---- what they wear

def clothes_shape(made):
    def taste(names, least):
        return some(parts(name=one_of(names), likes=one_of(LIKING)), least, 8, "only where they have an opinion")
    return parts(
        colours=taste(CLOTHES["colours"], 2), styles=taste(CLOTHES["styles"], 2), kinds=taste(CLOTHES["kinds"], 2),
        owns=some(parts(what=text("what it is, without a or the", 50), kind=one_of(CLOTHES["kinds"]), colour=one_of(CLOTHES["colours"]),
                        styles=some(one_of(CLOTHES["styles"]), 1, 3), story=text("where it is from, if it has a story. Mostly empty", 140, default=""),
                        likes=one_of(LIKING, default="does not mind"), worn=one_of(["new", "used", "old", "nearly worn through"], default="used")), 12, 24),
        made_up=MADE_UP)


def clothes_tell(made):
    return """Write down what they like to wear, and everything that hangs in their wardrobe on day one.
They need enough for warm and for cold days, for work and for free days, and something for the night: at least four tops, two things for the legs, a warm layer,
something against rain and two pairs of shoes. What someone owns says who they are: one or two things should have a story."""


def clothes_tidy(a, made):
    slots, wrong, seen = [CLOTHES["kinds"][p["kind"]]["slot"] for p in a["owns"]], [], set()
    for p in a["owns"]:
        p["what"] = re.sub(r"^(a|an|the|his|her|their)\s+", "", p["what"], flags=re.I)
        if p["what"].lower() in seen:
            wrong.append(f"{p['what']} is there twice: every piece needs its own name")
            p["what"] = f"other {p['what']}"
        seen.add(p["what"].lower())
    for slot, least, kind, colour in (("top", 2, "t_shirt", "grey"), ("bottom", 1, "trousers", "black"), ("feet", 1, "shoes", "black"), ("layer", 1, "coat", "black"), ("night", 1, "pyjamas", "grey")):
        if slots.count(slot) < least:
            wrong.append(f"the wardrobe needs {'more' if slots.count(slot) else 'something'} for the {slot}")
            a["owns"] += [{"what": f"{'plain ' * (n + 1)}{colour} {CLOTHES['kinds'][kind]['called']}", "kind": kind, "colour": colour, "styles": ["plain"], "story": "", "likes": "does not mind", "worn": "used"}
                          for n in range(least - slots.count(slot))]
    return wrong


# ---- how they talk

def manner_shape(made):
    return parts(manner=text("how they write texts: length, capitals, punctuation, emoji, jokes, favourite words, what they never say", 500),
                 samples=some(text(most=200), 4, 6, "texts they might send, on very different occasions"), made_up=MADE_UP)


def manner_tell(made):
    return """Work out how they write to a friend. People who are funny, shy, old or angry all write differently, so make it theirs: someone should recognise them without a name.
If there are examples of how they write, follow those closely. Never quote lines from films, books or songs."""


def gaps_in(line):
    try:
        return {name for _, name, _, _ in string.Formatter().parse(line) if name is not None}
    except ValueError:
        return {"?"}


def usable(line, gaps):
    return bool(line.strip()) and gaps_in(line) == set(gaps)


CHUNKS = {"voice_news": ("texts", ["share_big", "share_good", "share_bad", "share_guarded", "catch_up", "share_also", "open_up", "remember", "remember_missed", "remember_date", "recall", "own_up", "own_up_late"]),
          "voice_you": ("texts", ["follow_up", "follow_up_small", "follow_up_sad", "follow_up_told", "miss", "miss_guarded", "tease", "worry", "worry_silent", "plan", "bye", "snap", "apology"]),
          "voice_answers": ("texts", [n for n in LINES["texts"] if n.startswith("answer_")]),
          "voice_inside": ("texts", ["tell_low", "tell_cross", "tell_hurt", "tell_fond", "tell_ugly", "play_it_down", "joke", "seem_fine", "say_little", "get_short", "hide_fond", "slip"]),
          "voice_life": (None, ["news", "looks"]), "voice_learned": (None, ["memories", "lessons"])}


def lines_sheet(chunk):
    """Asking for a handful of lines at once: small models lose track of more."""
    part, names = CHUNKS[chunk]
    wanted = {n: LINES[part][n] for n in names} if part else {f"{p}_{n}": line for p in names for n, line in LINES[p].items()}

    def shape(made):
        if part:
            return parts(**{n: some(text(most=200), 1, 4) for n in wanted})
        return parts(**{n: text(most=200, default="") for n in wanted})

    def tell(made):
        return ("Write " + ("two to four different lines (one is enough where more would sound forced)" if part else "one line") + " for each of these, exactly as they would text it to you. \"You\" is the friend.\n"
                "Words in {curly brackets} are gaps, filled in later with what really happened: keep them exactly as they are, and use them only where they are asked for. "
                "A filled gap is a whole sentence for {news}, and a few words for the others. Do not invent events: the lines must fit any day.\n"
                + "\n".join(f"- {n}: {line['when']}" + (f". Must contain {' and '.join('{' + g + '}' for g in line['gaps'])}" if line.get("gaps") else "") for n, line in wanted.items()))

    def tidy(a, made):
        wrong = []
        for n, line in wanted.items():
            gaps = line.get("gaps", [])
            said = a[n] if part else [a[n]]
            good = [s for s in said if usable(s, gaps)]
            if len(good) < len(said) or not good:
                wrong.append(f"{n}: every line must contain {', '.join('{' + g + '}' for g in gaps) or 'no gaps'}{' and no other gaps' if gaps else ''}, and must not be empty")
            good = good or [line["plain"]]
            a[n] = good if part else good[0]
        return wrong
    return shape, tell, tidy


# ---- what can happen to them

def days_shape(made):
    return parts(
        own=some(parts(place=one_of(places(made)), text=text("what happens, in the third person without their name, beginning with a verb", 120), kind=one_of(HAPPENINGS),
                       size=one_of(["small", "big"]), words=text("how they would text it to you", 220)), 5, 8),
        told=parts(**{f"m{n}": text(most=220, default="") for n in range(1, len(TOWN["moments"]) + 1)}), made_up=MADE_UP)


def places(made):
    job = made["basics"]["job"]
    return [*PLACES, *([job["new_place"]] if job["place"] == ANOTHER else [])]


def days_tell(made):
    return f"""Small things happen to people. First invent five to eight small moments that could only happen in this life, most of them at work ({made['basics']['job']['text']}) or with what they love.
Nothing that changes a life: funny, annoying or lovely, over in a minute. Kinds of moments:
{listed(HAPPENINGS)}
Then, under told, write how they would text you about each of these, which can happen to anyone in this town. Leave it empty if they would never tell you.
{listed({f'm{n}': m['text'] for n, m in enumerate(TOWN['moments'], 1)})}"""


def days_tidy(a, made):
    wrong, seen = [], {m["text"] for m in TOWN["moments"]}
    for group in (a["own"], ):
        for m in list(group):
            m["text"] = m["text"].rstrip(".")
            if not m["text"] or m["text"] in seen:
                wrong.append("every moment needs a text of its own")
                group.remove(m)
            seen.add(m["text"])
    return wrong


CONFESS = [(way["text"], one["text"]) for one in TOWN["crossroads"] for way in one["ways"].values() if way["acts_on"] in BAD_SIDES]


def confess_shape(made):
    return parts(**{f"c{n}": text(most=260, default="") for n in range(1, len(CONFESS) + 1)})


def confess_tell(made):
    return """Nobody always does the right thing. Write how they would admit each of these to you, if they ever do. Leave it empty if they would take it to the grave.
{person} is a gap for someone's name: use it only where it says so.
""" + "\n".join(f"- c{n}: when this person {before.format(person='someone')}, they: {what}{'. May contain {person}' if '{person}' in before + what else ''}" for n, (what, before) in enumerate(CONFESS, 1))


def confess_tidy(a, made):
    wrong = []
    for n, (what, before) in enumerate(CONFESS, 1):
        if gaps_in(a[f"c{n}"]) - ({"person"} if "{person}" in before + what else set()):
            wrong.append(f"c{n} has a gap that is not allowed there")
            a[f"c{n}"] = ""
    return wrong


def nothing(a, made):
    return []


# name: (what it is, shape, tell, tidy)
SHEETS = {
    "basics": ("the basics", basics_shape, basics_tell, basics_tidy),
    "inside": ("who they are underneath", inside_shape, inside_tell, nothing),
    "nature": ("what they are like", nature_shape, nature_tell, nothing),
    "heart": ("what they hold on to and fear", heart_shape, heart_tell, heart_tidy),
    "pulls": ("what that makes them do", pulls_shape, pulls_tell, pulls_tidy),
    "sides": ("their good and bad sides", sides_shape, sides_tell, sides_tidy),
    "past": ("what made them", past_shape, past_tell, past_tidy),
    "looks": ("what they look like", looks_shape, looks_tell, nothing),
    "clothes": ("what they wear", clothes_shape, clothes_tell, clothes_tidy),
    "manner": ("how they write", manner_shape, manner_tell, nothing),
    **{name: (what, *lines_sheet(name)) for name, what in (("voice_news", "how they tell news"), ("voice_you", "what they write to you"), ("voice_answers", "how they answer"),
                                                          ("voice_inside", "what they say when something is wrong"), ("voice_life", "how they tell about themselves"),
                                                          ("voice_learned", "how they remember you"))},
    "days": ("what can happen to them", days_shape, days_tell, days_tidy),
    "confess": ("what they would admit to", confess_shape, confess_tell, confess_tidy),
}
# When one of these is written anew, the ones that build on it are too
LEADS_TO = {"basics": ("days",), "inside": ("heart",), "heart": ("pulls", "past"), "manner": (*CHUNKS, "days", "confess")}
