"""Feelings: what things mean, how one leads to another, and what they make someone do."""

import copy
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.diary import store
from body.diary.record import add_event, unpack
from body.doctor.birth_check import problems
from body.doctor.look import show_heart
from body.folder import read_character, read_world
from body.heart import friendship, temper
from body.heart.feelings import feel, felt_now, urge_parts, urges
from body.heart.makeup import base, makeup
from body.heart.meaning import take
from body.heart.stirring import mull
from body.nerves import live
from body.outside.clock import DAY

WORLD = read_world("attentive")
ORDINARY = {**read_character(), "traits": dict.fromkeys(read_character()["traits"], 0.5), "values": {}, "fears": {}, "past": {}, "heart": {}}
WARM = {**ORDINARY, "traits": {**ORDINARY["traits"], "agreeableness": 0.95}}
COLD = {**ORDINARY, "traits": {**ORDINARY["traits"], "agreeableness": 0.05}}
NOON = 12 * 60


class HeartTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def born(self, name, character, you="attentive"):
        db = store.create(self.folder / name, "1", {**WORLD, "pretend_you": you}, copy.deepcopy(character))
        self.addCleanup(db.close)
        return db, live.load(db)[2], live.get_state(db)

    def taken(self, name, character, what, times=60, state=None, already=()):
        """How often each meaning wins, for the same thing happening to the same person."""
        db, profile, usual = self.born(name, character)
        with db:
            for feeling, strength in already:
                feel(db, profile, NOON, feeling, strength, "before", add_event(db, NOON, "test", "before", {}), "you")
            us = friendship.load(db, "1", NOON)
            return Counter(take(db, "1", profile, us, {**usual, **(state or {})}, NOON, what, 0.01, "test", n, "you")["text"] for n in range(times))

    def stirred(self, name, character, feeling, about=None, times=80):
        """What comes of the same strong feeling, many separate times."""
        db, profile, state = self.born(name, character)
        with db:
            for n in range(times):
                now = NOON + 60 * DAY * n
                feel(db, profile, now, feeling, 1.0, "test", add_event(db, now, "test", "test", {}), about)
                mull(db, "1", profile, friendship.load(db, "1", now), state, now, alone=True)
        return db, Counter(r[0] for r in db.execute("SELECT name FROM feeling WHERE stir IS NOT NULL"))

    def test_a_character_only_says_what_is_different(self):
        before = copy.deepcopy(base())
        mine = makeup({"heart": {"feelings": {"angry": {"lasts": 9.0}, "envious": {"off": True}, "giddy": {"pleasant": 1, "lasts": 0.1}},
                                 "stirs": {"anger_to_guilt": {"chance": 0.9}}}})
        self.assertEqual(mine["feelings"]["angry"], {**before["feelings"]["angry"], "lasts": 9.0})
        self.assertNotIn("envious", mine["feelings"])
        self.assertIn("giddy", mine["feelings"])
        self.assertEqual(mine["stirs"]["anger_to_guilt"]["to"], "guilty")
        self.assertEqual(base(), before)

    def test_the_same_thing_means_different_things(self):
        rude = base()["meanings"]["brushed_off"]["rude"]["text"]
        tired = base()["meanings"]["brushed_off"]["long_day"]["text"]
        warm, cold = self.taken("w", WARM, "brushed_off"), self.taken("c", COLD, "brushed_off")
        self.assertGreater(warm[tired], cold[tired])
        self.assertGreater(cold[rude], warm[rude])
        again = self.taken("again", WARM, "brushed_off", already=[("hurt", 0.9)])
        self.assertLess(again[tired], warm[tired], "the benefit of the doubt wears thin")

    def test_a_bad_day_changes_how_things_are_taken(self):
        annoying = base()["meanings"]["set_back"]["annoying"]["text"]
        good, bad = {"needs": dict.fromkeys(WORLD["needs"], 1.0)}, {"needs": dict.fromkeys(WORLD["needs"], 0.05)}
        self.assertGreater(self.taken("bad", ORDINARY, "set_back", state=bad)[annoying], self.taken("good", ORDINARY, "set_back", state=good)[annoying])

    def test_a_feeling_sometimes_stirs_another_and_often_does_not(self):
        db, warm = self.stirred("w", WARM, "angry", "you")
        _, cold = self.stirred("c", COLD, "angry", "you")
        self.assertTrue(0 < warm["guilty"] < 60, warm)
        self.assertLess(cold["guilty"], warm["guilty"])
        for row in db.execute("SELECT f.*, p.name AS was, e.kind AS happened FROM feeling f JOIN feeling p ON p.id = f.parent"
                              " JOIN event e ON e.id = f.event_id WHERE f.stir IS NOT NULL"):
            self.assertIn(row["was"], base()["stirs"][row["stir"]]["from"])
            self.assertEqual(row["happened"], "inner")
        _, nobody = self.stirred("n", WARM, "angry")
        self.assertEqual(nobody["guilty"], 0, "nobody feels guilty towards a broken chair")

    def test_feelings_mix(self):
        db, profile, state = self.born("m", COLD)
        with db:
            for n in range(60):
                now = NOON + 90 * DAY * n
                for name in ("hurt", "angry"):
                    feel(db, profile, now, name, 1.0, "test", add_event(db, now, "test", "test", {}), "you")
                mull(db, "1", profile, friendship.load(db, "1", now), state, now, alone=True)
        self.assertGreater(db.execute("SELECT count(*) FROM feeling WHERE name = 'bitter'").fetchone()[0], 3)

    def test_brooding_wears_out(self):
        anxious = {**ORDINARY, "traits": {**ORDINARY["traits"], "neuroticism": 1.0}, "heart": {"stirs": {name: {"off": True} for name in base()["stirs"]}}}
        db, profile, state = self.born("b", anxious)
        with db:
            feel(db, profile, NOON, "hurt", 0.9, "test", add_event(db, NOON, "test", "test", {}), "you")
            for day in range(1, 90):
                mull(db, "1", profile, friendship.load(db, "1", day * DAY), state, day * DAY, alone=True)
            self.assertTrue(1 <= db.execute("SELECT count(*) FROM event WHERE text LIKE 'keeps going over%'").fetchone()[0] <= 3)
            self.assertLess(friendship.load(db, "1", 90 * DAY)["total"]["hurt"], 0.3)

    def test_snapping_at_someone_weighs_on_them_until_they_say_sorry(self):
        db, profile, state = self.born("s", {**WARM, "knows": {**WARM["knows"], "Ana": 0.7}})
        with db:
            for day in range(1, 60):
                now = day * DAY + NOON
                feel(db, profile, now, "angry", 1.0, "test", add_event(db, now, "test", "test", {}), "Ana")
                temper.with_someone(db, "1", WORLD, profile, now, "Ana", None)
                if db.execute("SELECT 1 FROM event WHERE text = 'snaps at Ana'").fetchone():
                    break
            snapped = db.execute("SELECT * FROM event WHERE text = 'snaps at Ana'").fetchone()
            self.assertIsNotNone(snapped)
            feel(db, profile, now, "guilty", 0.8, "snapped at Ana", snapped["id"], "Ana")
            before = temper.sorry_for(felt_now(db, now), "Ana")
            self.assertGreater(urge_parts(urges(profile, felt_now(db, now)), {}, "Ana").get("guilty", 0), 0, "drawn to put it right")
            for hour in range(1, 12):
                temper.with_someone(db, "1", WORLD, profile, now + hour * 60, "Ana", None)
            self.assertIsNotNone(db.execute("SELECT 1 FROM event WHERE text = 'says sorry to Ana'").fetchone())
            self.assertLess(temper.sorry_for(felt_now(db, now + 720), "Ana"), 0.5 * before)

    def test_feelings_come_from_real_events_and_reach_choices(self):
        db, _, _ = self.born("life", read_character(), "busy")
        live.run_until(db, 60 * DAY)
        rows = db.execute("SELECT f.*, e.minute AS happened FROM feeling f LEFT JOIN event e ON e.id = f.event_id").fetchall()
        self.assertGreater(len({r["name"] for r in rows}), 12)
        for row in rows:
            self.assertIsNotNone(row["happened"], row["why"])
            self.assertTrue(0 <= row["strength"] <= 1)
        stirred = sum(r["stir"] is not None for r in rows)
        self.assertTrue(0 < stirred < 0.35 * len(rows), f"{stirred} of {len(rows)}")
        parts = {name for row in db.execute("SELECT options FROM decision") for o in unpack(row["options"]) for name in o.get("parts", {})}
        self.assertGreater(len(parts & set(base()["feelings"])), 6)
        self.assertIn("Feelings now", show_heart(db))

    def test_lives_with_the_old_feelings_go_on(self):
        db, profile, _ = self.born("old.db", ORDINARY)
        with db:
            event = add_event(db, NOON, "test", "test", {})
            feel(db, profile, NOON, "hurt", 0.8, "test", event)
            for index in ("feeling_by_end", "feeling_by_parent"):
                db.execute(f"DROP INDEX {index}")
            for column in ("about", "pleasant", "against", "meaning", "parent", "stir", "depth", "gone_at"):
                db.execute(f"ALTER TABLE feeling DROP COLUMN {column}")
        db.close()
        db = store.open_world(self.folder / "old.db")
        self.addCleanup(db.close)
        us = friendship.load(db, "1", NOON)
        self.assertGreater(us["upset"], 0.5)
        self.assertLess(us["mood"], 0)
        live.run_until(db, 10 * DAY)

    def test_mistakes_in_a_heart_are_found_before_birth(self):
        self.assertEqual(problems(WORLD, read_character()), [])
        heart = {"feelings": {"giddy": {"lasts": 1}, "angry": {"moves": {"dancing": 1}}}, "soul": {},
                 "meanings": {"let_down": {"odd": {"text": "odd", "feels": {"blue": 1}, "leans": {"weather": 1}}}},
                 "stirs": {"nowhere": {"from": ["angry"], "to": "purple", "chance": 1, "share": 1, "text": "x"}}}
        found = "\n".join(problems(WORLD, {**ORDINARY, "heart": heart}))
        for part in ("giddy: has no pleasant", "dancing", "soul", "blue", "weather", "purple"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
