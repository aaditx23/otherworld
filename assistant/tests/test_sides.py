"""Good and bad sides: everyone has all of them, in amounts that life and their own doing move."""

import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.brain import crossroads, growth
from body.brain import mind as minds
from body.diary import store
from body.diary.record import add_event, unpack
from body.doctor.birth_check import problems
from body.doctor.look import show_sides
from body.folder import read_character, read_world
from body.heart import friendship
from body.heart.feelings import feel
from body.heart.makeup import base
from body.heart.sides import acted_on, conscience
from body.nerves import live
from body.outside.clock import DAY

WORLD, YEAR = read_world("attentive"), 365 * DAY
PLAIN = {**read_character(), "traits": dict.fromkeys(read_character()["traits"], 0.5), "values": {}, "fears": {}, "past": {}, "heart": {}}
MEAN = {**PLAIN, "traits": {**PLAIN["traits"], "agreeableness": 0.05, "conscientiousness": 0.1}}
GOOD = {name for name, side in base()["sides"].items() if side["good"]}


class SidesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def born(self, name, **changes):
        db = store.create(self.folder / name, "1", WORLD, copy.deepcopy({**PLAIN, **changes}))
        self.addCleanup(db.close)
        return db, live.load(db)[2]

    def share_of_good(self, name, needs=1.0, times=12, **changes):
        """How often someone does the good thing, over every crossroad in town."""
        db, profile = self.born(name, **changes)
        went = Counter()
        with db:
            us = friendship.load(db, "1", 400)
            for one in WORLD["crossroads"]:
                for n in range(times):
                    now = 720 + n * DAY
                    state = {**live.get_state(db), "minute": now, "coins": 50, "needs": dict.fromkeys(WORLD["needs"], needs)}
                    crossroads.choose_a_way(db, "1", WORLD, profile, us, state, now, one, "Ana" if one.get("someone") else None, minds.load(db, WORLD, now), None)
                    went[json.loads(db.execute("SELECT data FROM event ORDER BY id DESC LIMIT 1").fetchone()[0])["acts_on"] in GOOD] += 1
        return went[True] / sum(went.values())

    def grown(self, name, years, happens=(), acts=(), regret=False, **changes):
        """Skip the living: only what happens, and what they do, every two weeks."""
        db, profile = self.born(name, **changes)
        with db:
            for now in range(14 * DAY, round(years * YEAR), 14 * DAY):
                for mark, person in happens:
                    add_event(db, now, "test", mark, {"mark": mark, "with": person})
                for side in acts:
                    event = add_event(db, now, "test", side, acted_on(profile, side, 0.8))
                    if regret:
                        feel(db, profile, now, "guilty", 0.9, "test", event)
                growth.grow(db, WORLD, profile, now)
        return profile["sides"]

    def test_everyone_has_all_of_them(self):
        for name, who in (("plain", {}), ("mean", {"traits": MEAN["traits"]}), ("own", {"heart": read_character().get("heart", {}), "values": read_character()["values"],
                                                                                     "fears": read_character()["fears"]})):
            sides = self.born(name, **who)[1]["sides"]
            self.assertGreaterEqual(set(sides), set(base()["sides"]))
            for side, level in sides.items():
                self.assertTrue(0 < level < 1, side)
        sides = self.born("set", heart={"sides": {"temper": {"level": 0.9}}})[1]["sides"]
        self.assertEqual(sides["temper"], 0.9)

    def test_who_they_are_decides_which_way_they_go_but_nobody_is_only_one_thing(self):
        plain, mean = self.share_of_good("plain"), self.share_of_good("mean", traits=MEAN["traits"])
        self.assertTrue(0.3 < plain < 0.8, plain)
        self.assertTrue(0.03 < mean < plain - 0.15, mean)
        kind = self.share_of_good("kind", heart={"sides": {name: {"level": 0.9 if name in GOOD else 0.1} for name in base()["sides"]}})
        self.assertTrue(plain + 0.1 < kind < 1, kind)

    def test_a_bad_day_brings_out_the_worse_in_people(self):
        self.assertLess(self.share_of_good("bad", needs=0.05), self.share_of_good("good", needs=1.0) - 0.05)

    def test_what_they_believe_in_makes_it_weigh(self):
        honest = {"truth": {"text": "says it as it is", "strength": 0.9, "towards": ["honesty"], "away": ["greed"]}}
        plain, believer = self.born("plain")[1], self.born("believer", values=honest)[1]
        self.assertGreater(conscience(believer, "deceit"), conscience(plain, "deceit") + 0.3)
        self.assertGreater(conscience(believer, "greed"), conscience(plain, "greed") + 0.3)
        self.assertEqual(conscience(believer, "laziness"), conscience(plain, "laziness"))
        self.assertGreater(conscience(plain, "temper", closeness=0.9), conscience(plain, "temper"), "it weighs more towards someone who matters")

    def test_a_line_about_a_side_holds(self):
        never = {"truth": {"text": "says it as it is", "strength": 0.9, "never": ["deceit", "greed"]}}
        db, profile = self.born("never", values=never)
        one = next(c for c in WORLD["crossroads"] if "greed" in {w["acts_on"] for w in c["ways"].values()})
        with db:
            for n in range(30):
                now = 720 + n * DAY
                state = {**live.get_state(db), "minute": now}
                crossroads.choose_a_way(db, "1", WORLD, profile, friendship.load(db, "1", 400), state, now, one, None, minds.load(db, WORLD, now), None)
        self.assertEqual({r[0] for r in db.execute("SELECT DISTINCT json_extract(data, '$.acts_on') FROM event WHERE kind = 'crossroad'")}, {"honesty"})
        options = unpack(db.execute("SELECT options FROM decision ORDER BY id DESC").fetchone()[0])
        self.assertTrue(any("would never" in o.get("blocked", "") for o in options))

    def test_acting_unlike_yourself_moves_you_and_morals_move_you_back(self):
        start = self.born("start")[1]["sides"]
        shameless, sorry = self.grown("shameless", 1, acts=["greed"] * 2), self.grown("sorry", 1, acts=["greed"] * 2, regret=True)
        self.assertGreater(shameless["greed"], start["greed"] + 0.03)
        self.assertLess(shameless["generosity"], start["generosity"])
        self.assertLess(sorry["greed"], shameless["greed"] - 0.03, "feeling bad about it holds it in check")
        values = {"fair": {"text": "fair is fair", "strength": 0.9, "away": ["greed"]}}
        believer = self.grown("believer", 1, acts=["greed"] * 2, regret=True, values=values)
        self.assertLess(believer["greed"], start["greed"], "and believing it is wrong makes it shrink")
        set_in_it = {"heart": {"sides": {"greed": {"level": 0.9}}}}
        self.assertLess(self.grown("same", 1, acts=["greed"] * 2, **set_in_it)["greed"] - 0.9, shameless["greed"] - start["greed"])

    def test_how_people_treat_them_moves_it_too_but_slowly(self):
        everyone = ("you", *PLAIN["knows"])
        loved, failed = (self.grown(mark, 2, happens=[(mark, p) for p in everyone] * 3) for mark in ("kindness", "let_down"))
        start = self.born("start")[1]["sides"]
        self.assertGreater(loved["kindness"], start["kindness"] + 0.02)
        self.assertLess(failed["kindness"], start["kindness"] - 0.02)
        self.assertGreater(failed["cruelty"], start["cruelty"])
        month = self.grown("month", 0.08, happens=[("let_down", p) for p in everyone] * 3)
        self.assertLess(abs(month["kindness"] - start["kindness"]), 0.03)

    def test_a_life_shows_both_and_every_one_has_a_reason(self):
        db = store.create(self.folder / "life", "1", read_world("busy"), read_character())
        self.addCleanup(db.close)
        live.run_until(db, 120 * DAY)
        acts = [(e, json.loads(e["data"])) for e in db.execute("SELECT * FROM event WHERE data LIKE '%\"acts_on\"%'")]
        self.assertEqual({d["acts_on"] in GOOD for _, d in acts}, {True, False})
        self.assertLess(len(acts), 60)
        for event, data in acts:
            self.assertTrue(event["decision_id"] or "because" in data, event["text"])
        self.assertIn("Bad sides", show_sides(db))

    def test_lives_from_before_this_have_sides_too(self):
        db, _ = self.born("old.db")
        with db:
            db.execute("DELETE FROM nature WHERE part = 'sides'")
        db.close()
        db = store.open_world(self.folder / "old.db")
        self.addCleanup(db.close)
        profile = live.load(db)[2]
        self.assertEqual(set(profile["sides"]), set(base()["sides"]))
        with db:
            add_event(db, 13 * DAY, "test", "greedy", acted_on(profile, "greed", 0.5))
            growth.grow(db, WORLD, profile, 20 * DAY)
        row = db.execute("SELECT * FROM nature WHERE part = 'sides' AND name = 'greed'").fetchone()
        self.assertAlmostEqual(row["start"], base()["sides"]["greed"]["level"])
        live.run_until(db, 30 * DAY)

    def test_a_side_can_be_added_or_taken_away(self):
        own = {"sides": {"envy": {"off": True}, "stubbornness": {"good": False, "text": "never giving way", "level": 0.8, "moves": {"effort": 0.5}}}}
        db, profile = self.born("own", heart=own)
        self.assertNotIn("envy", profile["sides"])
        self.assertEqual(profile["sides"]["stubbornness"], 0.8)
        live.run_until(db, 40 * DAY)

    def test_mistakes_are_found_before_birth(self):
        world = {**WORLD, "crossroads": [{"place": "moon", "text": "floats", "weight": 1, "ways": {"up": {"acts_on": "gravity", "text": "goes up", "leans": {"cheese": 1}}}}]}
        heart = {"sides": {"odd": {"good": True}, "greed": {"level": 3, "grows": {"rain": 1}}}}
        found = "\n".join(problems(world, {**PLAIN, "heart": heart}))
        for part in ("moon", "gravity", "cheese", "odd under [sides]: has no text", "between 0 and 1", "grows with rain"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
