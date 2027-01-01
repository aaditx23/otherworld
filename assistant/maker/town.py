"""What a new person can name: the town they will live in, and the body they get. Both come from the folder they are copied from."""

import sys
import tomllib
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
MODEL = HOME / "alice"                   # whose body and town are copied. Nothing of who she is comes along
sys.path.insert(0, str(MODEL))

from body.doctor.birth_check import TRAITS, problems  # noqa: E402, F401
from body.heart.makeup import base as heart_base  # noqa: E402
from body.heart.nature import MARKS  # noqa: E402, F401
from body.looks.own import base as looks_base  # noqa: E402

TOWN = tomllib.loads((MODEL / "world/town.toml").read_text(encoding="utf-8"))
HEART, BODY, CLOTHES = heart_base(), looks_base()["body"], looks_base()["clothes"]
PARTS = [name for name in BODY["parts"] if name != "beard"]
PLACES = {"home": "where they live", "workshop": "where furniture and other things are made", "market": "stalls with food, tools and clothes",
          "pub": "food, drink, a quiz, music", "river": "water, boats, ducks, a path to walk"}
PEOPLE = {"Ana": "has a stall at the market, quick with sums", "Bram": "runs the pub and plays the fiddle", "Odile": "sits by the river at weekends, came here for peace and quiet"}
TEXTING = {"share": "texts news", "follow_up": "writes again when there is no answer", "miss": "says: I miss you", "worry": "checks on you when you have a hard time",
           "tease": "teases you", "plan": "asks how your plans went", "remember": "brings up old times", "apology": "says sorry after snapping", "confide": "tells someone a feeling",
           "own_up": "admits to something bad"}
GOALS = {name: goal["text"].format(person="someone", their="their") for name, goal in TOWN["goals"].items()}
SIDES = {name: side["text"] for name, side in HEART["sides"].items()}
BAD_SIDES = [name for name, side in HEART["sides"].items() if not side["good"]]
WAYS = {name: way["text"].format(person="someone") for name, way in HEART["showing"].items()}
LIKEABLE = {"carve": "carving wood", "walk": "walking along the river", "browse": "looking around the market", "read": "reading", "tidy": "tidying up",
            "help": "giving people a hand", "eat_at_pub": "a proper meal at the pub", "call": "phoning friends", "puzzle": "practising alone"}
CHOICES = {**{k: LIKEABLE[k] for k in ("walk", "read", "help", "tidy", "carve")}, "chat": "talks to people", "earn": "takes odd jobs for money", "make": "makes things by hand",
           **GOALS, **TEXTING, **SIDES, **WAYS}
TONES = sorted({tone for colour in CLOTHES["colours"].values() for tone in colour.get("suits", ())})
HAPPENINGS = {"funny": "funny", "lucky": "a stroke of luck", "beautiful": "something beautiful", "embarrassing": "embarrassing", "praised": "is praised",
              "insulted": "is insulted", "mistake": "gets something wrong", "wronged": "is treated unfairly", "old_times": "brings back old times", "alone": "feels alone"}
SAD = ("insulted", "mistake", "wronged", "alone")
WORKPLACE = ("ruins an order and has to stay calm about it", "is snapped at by a customer", "finds a mistake in a finished order that nobody else has noticed",
             "is praised for something a colleague did", "is asked the same question by the new apprentice for the fifth time")      # these can happen at any job


def listed(things):
    return "\n".join(f"- {name}: {what}" for name, what in things.items())
