"""Who someone is, what made them, and how they change."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.brain import growth, memory, past
from body.diary import store
from body.diary.record import add_event, unpack
from body.doctor.birth_check import problems
from body.folder import read_character, read_world
from body.heart import friendship, nature
from body.nerves import live
from body.outside.clock import DAY

WORLD, YEAR = read_world("attentive"), 365 * DAY
SECRET = {"age": 20, "what": "broke a promise", "words": "I once broke a promise about a lighthouse", "importance": 0.9, "good": False,
          "left": ["letting_down"], "trust_needed": 0.8}
CHARACTER = {**read_character(), "age": 40, "traits": dict.fromkeys(read_character()["traits"], 0.2),
             "values": {"stillness": {"text": "stays put", "strength": 0.9, "never": ["walk"], "towards": ["read"]}},
             "fears": {"letting_down": {"text": "failing someone", "strength": 0.6, "touched_by": ["gave_up"], "eased_by": ["finished"]}},
             "past": {"memories": [SECRET]}, "heart": {}}


class NatureTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def born(self, name="a", **changes):
        db = store.create(self.folder / name, "1", WORLD, copy.deepcopy({**CHARACTER, **changes}))
        self.addCleanup(db.close)
        return db

    def years(self, db, years, *happens):
        """Skip the living: only put in what happens every two weeks, and let them grow."""
        profile = live.load(db)[2]
        start = db.execute("SELECT max(minute) FROM nature").fetchone()[0]
        with db:
            for now in range(start + 14 * DAY, start + round(years * YEAR), 14 * DAY):
                for mark, person in happens:
                    add_event(db, now, "test", f"{mark} {person}", {"mark": mark, **({"with": person} if person else {})})
                growth.grow(db, WORLD, profile, now)
        return profile

    def test_one_bad_day_changes_next_to_nothing(self):
        db = self.born()
        profile = self.years(db, 0.05, ("let_down", "you"), ("gave_up", None))
        for trait, level in profile["traits"].items():
            self.assertLess(abs(level - 0.2), 0.02, trait)

    def test_one_kind_friend_does_not_make_a_cold_person_warm_to_everyone(self):
        one = self.years(self.born("one"), 5, *[("kindness", "you")] * 6)["traits"]["agreeableness"]
        everyone = self.years(self.born("all"), 5, *[("kindness", p) for p in ("you", *CHARACTER["knows"])] * 6)["traits"]["agreeableness"]
        self.assertTrue(0.21 < one < 0.33, one)
        self.assertGreater(everyone, one + 0.05, "rare, but possible")

    def test_what_is_not_kept_up_settles_back(self):
        db = self.born()
        high = self.years(db, 1, ("finished", None))["traits"]["conscientiousness"]
        later = self.years(db, 2)["traits"]["conscientiousness"]
        self.assertGreater(high, 0.25)
        self.assertLess(later, 0.2 + 0.4 * (high - 0.2))
        self.assertGreater(later, 0.2, "but years of it leave a trace")

    def test_every_change_has_events_behind_it(self):
        db = self.born()
        self.years(db, 2, ("gave_up", None))
        rows = db.execute("SELECT * FROM growth").fetchall()
        self.assertTrue(rows)
        for row in rows:
            self.assertTrue(json.loads(row["sources"]))
            for event in json.loads(row["sources"]):
                self.assertLessEqual(db.execute("SELECT minute FROM event WHERE id = ?", (event,)).fetchone()[0], row["minute"])
        noticed = db.execute("SELECT data FROM event WHERE kind = 'growth' AND text LIKE 'this fear%'").fetchone()
        self.assertIn("gave_up", json.loads(noticed["data"])["because"])

    def test_a_line_is_never_crossed_while_it_is_strong(self):
        for strength, walks in ((0.9, False), (0.3, True)):
            values = {"stillness": {**CHARACTER["values"]["stillness"], "strength": strength}}
            db = self.born(f"v{strength}", values=values, likes={"walk": 1})
            live.run_until(db, 20 * DAY)
            walked = db.execute("SELECT 1 FROM event WHERE kind = 'start' AND data LIKE '%\"walk\"%'").fetchone()
            self.assertEqual(bool(walked), walks)
            options = [o for row in db.execute("SELECT options FROM decision") for o in unpack(row["options"])]
            self.assertTrue(any("stillness" in o.get("parts", {}) for o in options if o["option"] == "read"))
            self.assertEqual(any("would never" in o.get("blocked", "") for o in options), not walks)

    def test_the_past_stays_and_is_only_told_with_trust(self):
        db = self.born()
        kept = db.execute("SELECT m.*, e.kind, e.origin FROM memory m JOIN event e ON e.id = m.event_id").fetchone()
        self.assertEqual((kept["kind"], kept["origin"], kept["minute"]), ("past", "before", -20 * YEAR))
        self.assertGreaterEqual(memory.strength(kept, 20 * YEAR), memory.FADED)
        cue = "have you ever seen a lighthouse"
        self.assertEqual(memory.recall(db, 500, cue, trust=0.5), [])
        self.assertEqual(memory.recall(db, 500, cue, trust=0.9)[0]["words"], SECRET["words"])
        profile, told = live.load(db)[2], []
        with db:
            for day, trust in ((10, 0.5), (80, 0.9), (81, 0.9), (200, 0.9)):
                us = friendship.load(db, "1", day * DAY)
                us["bond"]["trust"] = trust
                cause = add_event(db, day * DAY, "test", "fails", {})
                self.assertGreater(nature.touch(db, profile, us, day * DAY, cause, "gave_up"), 1)
                stirred = db.execute("SELECT * FROM event WHERE kind = 'stirred' AND cause_id = ?", (cause,)).fetchone()
                told.append(stirred and "news" in json.loads(stirred["data"]))
                if told[-1]:
                    db.execute("INSERT INTO news (person_id, event_id, minute, weight, good, words) VALUES (1, ?, ?, 0.6, 0, ?)",
                               (stirred["id"], day * DAY, SECRET["words"]))
        self.assertEqual(told, [False, True, None, False])      # too soon; told; just came up; told already

    def test_lives_from_before_this_can_grow_too(self):
        db = self.born("old.db", **dict.fromkeys(("values", "fears", "past"), {}))
        with db:
            for change in ("DROP TABLE growth", "DROP TABLE nature", "ALTER TABLE memory DROP COLUMN core", "ALTER TABLE memory DROP COLUMN guard"):
                db.execute(change)
        db.close()
        db = store.open_world(self.folder / "old.db")
        self.addCleanup(db.close)
        self.assertEqual(live.load(db)[2]["traits"], CHARACTER["traits"])
        self.assertGreater(self.years(db, 1, ("finished", None))["traits"]["conscientiousness"], 0.25)

    def test_some_are_different_with_the_few_who_are_close(self):
        profile = {**CHARACTER, "traits_when_close": {"agreeableness": 0.8}}
        self.assertEqual(nature.toward(profile, "agreeableness", 0), 0.2)
        self.assertAlmostEqual(nature.toward(profile, "agreeableness", 1), 0.8)
        self.assertEqual(nature.toward(profile, "extraversion", 1), 0.2)

    def test_mistakes_in_a_character_are_found_before_birth(self):
        character = copy.deepcopy(CHARACTER)
        self.assertEqual(problems(WORLD, character), [])
        character["values"]["stillness"] |= {"towards": ["flying"], "never": ["sleep"], "touched_by": ["rain"]}
        character["past"]["memories"] = [{**SECRET, "age": 90, "left": ["nothing_real"], "with": ["Nobody"]}]
        found = "\n".join(problems(WORLD, character))
        for part in ("flying", "nobody can live without sleep", "rain is not one of", "after this life begins", "nothing_real", "Nobody"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
