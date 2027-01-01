"""The body and the clothes: what the mirror shows, what gets chosen, and how taste can move."""

import copy
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
from collections import Counter
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.brain.growth import grow
from body.brain.news import collect_news
from body.diary import store
from body.diary.record import add_event, unpack
from body.doctor.birth_check import problems
from body.doctor.commands import main
from body.folder import read_character, read_world
from body.heart import friendship
from body.heart.feelings import feel
from body.looks import figure, mirror, upkeep, wardrobe
from body.looks.dressing import get_dressed, today, weigh
from body.looks.look import show_clothes, show_mirror
from body.looks.own import base, body_of, starts, things
from body.nerves import live
from body.outside.clock import DAY
from body.outside.town import temperature

WORLD, CHARACTER = read_world(), read_character()
PLAIN = {**CHARACTER, "traits": dict.fromkeys(CHARACTER["traits"], 0.5), "values": {}, "fears": {}, "past": {}, "heart": {},
         "looks": {"at_ease": 0.5, "cares": 0.6, "parts": {**CHARACTER["looks"]["parts"]}},
         "clothes": {"owns": [{"what": f"{c} {k}", "kind": k, "colour": c} for c in ("green", "navy", "red", "grey") for k in ("t_shirt", "jumper")]
                     + [{"what": "blue jeans", "kind": "jeans", "colour": "blue"}, {"what": "black coat", "kind": "coat", "colour": "black"},
                        {"what": "brown shoes", "kind": "shoes", "colour": "brown"}]}}
EVERY_PART = ("hair", "eyes", "nose", "lips", "mouth", "arms", "legs", "belly", "chest", "back", "hands", "feet", "face", "neck", "shoulders", "skin")


class LooksTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def born(self, name="life", seed="1", character=None, **clothes):
        who = copy.deepcopy(character or {**PLAIN, "clothes": {**PLAIN["clothes"], **clothes}})
        db = store.create(self.folder / name, seed, WORLD, who)
        self.addCleanup(db.close)
        return db, live.load(db)[2]

    def worn(self, db, profile, days=40, seed="1", us=None):
        """What goes on, morning after morning, with nothing else going on."""
        count = Counter()
        with db:
            for day in range(days):
                now = (day + 2) * DAY + 420
                get_dressed(db, seed, WORLD, profile, us, {**live.get_state(db), "minute": now}, now, "free")
                count.update(p["colour"] for p in wardrobe.wearing(db, profile)["pieces"] if p["is"]["slot"] == "top")
                count.update("kind " + p["kind"] for p in wardrobe.wearing(db, profile)["pieces"])
        return count

    def test_every_part_of_the_body_is_in_the_mirror(self):
        db, profile = self.born(character=CHARACTER)
        parts, text = body_of(profile), show_mirror(db)
        for part in EVERY_PART:
            self.assertIn(parts[part]["looks"], text)
        self.assertEqual(problems(WORLD, CHARACTER), [])
        missing = copy.deepcopy(CHARACTER)
        missing["looks"]["parts"].pop("nose")
        self.assertTrue(any("nose" in p for p in problems(WORLD, missing)))

    def test_what_happens_to_the_body_shows_heals_and_can_leave_a_scar(self):
        db, profile = self.born()
        with db:
            figure.get_mark(db, WORLD, profile, DAY, "cut", "hands", "the knife slipped", None)
        self.assertIn("the knife slipped", show_mirror(db))
        with db:
            db.execute("UPDATE mark SET heals_at = ?", (3 * DAY,))
            for day in range(2, 5):
                figure.overnight(db, "1", WORLD, profile, day * DAY)
        self.assertFalse([m for m in figure.marks_now(db) if m["kind"] == "cut"])
        before = figure.levels_now(db, DAY)["hair"]
        self.assertGreater(figure.levels_now(db, 60 * DAY)["hair"], before + 1.5, "hair grows")

    def test_taste_decides_and_nothing_is_certain(self):
        likes, other = self.worn(*self.born("green", colours={"green": 0.9, "navy": -0.6})), self.worn(*self.born("navy", colours={"green": -0.6, "navy": 0.9}))
        self.assertGreater(likes["green"], 2 * likes["navy"])
        self.assertGreater(other["navy"], 2 * other["green"])
        self.assertGreater(sum(likes[c] > 0 for c in ("green", "navy", "red", "grey")), 2, "not the same thing every day")

    def test_some_things_are_never_put_on(self):
        db, profile = self.born(kinds={"jumper": -1}, colours={"green": 1})
        self.assertEqual({k for k in things(profile, "kinds")} & {"jumper"}, {"jumper"})
        cold = {**today(db, "1", WORLD, profile, None, live.get_state(db), 300 * DAY, "free")}
        scores = {p["what"]: weigh(profile, p, cold)["parts"] for p in wardrobe.wardrobe(db, profile)}
        self.assertLess(scores["green jumper"]["kind"], scores["green t_shirt"].get("kind", 0) - 5)

    def test_the_weather_matters(self):
        db, profile = self.born()
        owned, state = wardrobe.wardrobe(db, profile), live.get_state(db)
        days = sorted(range(1, 365), key=lambda d: temperature("1", d, WORLD))
        points = {}
        for name, day in (("cold", days[0]), ("hot", days[-1])):
            points[name] = {p["what"]: weigh(profile, p, today(db, "1", WORLD, profile, None, state, day * DAY, "free"))["score"] for p in owned}
        self.assertGreater(points["cold"]["green jumper"], points["cold"]["green t_shirt"])
        self.assertLess(points["hot"]["green jumper"], points["hot"]["green t_shirt"])

    def test_they_dress_with_their_body_in_mind(self):
        """Not liking a part speaks for what hides it. Liking it speaks for what shows it."""
        db, profile = self.born()
        day = today(db, "1", WORLD, profile, None, live.get_state(db), 30 * DAY, "free")
        hiding = next(k for k, kind in things(profile, "kinds").items() if "belly" in kind.get("hides", ()))
        piece = {"what": "it", "kind": hiding, "colour": "green", "styles": [], "is": things(profile, "kinds")[hiding]}
        profile["body"].update(dict.fromkeys(piece["is"]["hides"], -0.8))
        minds = weigh(profile, piece, day)["parts"]["body"]
        profile["body"].update(dict.fromkeys(piece["is"]["hides"], 0.8))
        likes = weigh(profile, piece, day)["parts"].get("body", 0)
        self.assertGreater(minds, likes)
        self.assertGreater(minds, 0)

    def test_colours_can_suit_someone(self):
        db, profile = self.born()
        day = today(db, "1", WORLD, profile, None, live.get_state(db), 30 * DAY, "free")
        colour, tone = next((c, col["suits"][0]) for c, col in things(profile, "colours").items() if col.get("suits"))
        piece = {"what": "it", "kind": "t_shirt", "colour": colour, "styles": [], "is": things(profile, "kinds")["t_shirt"]}
        plain = weigh(profile, piece, day)["parts"].get("suits", 0)
        profile["looks"]["tones"] = [tone]
        self.assertGreater(weigh(profile, piece, day)["parts"]["suits"], plain)

    def test_every_outfit_explains_itself(self):
        db, profile = self.born()
        with db:
            event = get_dressed(db, "1", WORLD, profile, None, live.get_state(db), DAY + 420, "free")
        decision = db.execute("SELECT * FROM decision WHERE id = (SELECT decision_id FROM event WHERE id = ?)", (event,)).fetchone()
        options = unpack(decision["options"])
        picked = [o for o in options if o.get("picked") and o.get("piece")]
        self.assertEqual(sorted(o["piece"] for o in picked), sorted(p["id"] for p in wardrobe.wearing(db, profile)["pieces"]))
        for o in options:
            self.assertAlmostEqual(o["score"], sum(o["parts"].values()), delta=0.1)

    def test_taste_can_move_and_drifts_back(self):
        db, profile = self.born()
        start = profile["taste"]["colour:purple"]
        with db:
            for day in range(1, 40):
                add_event(db, day * DAY, "notice", "sees someone in purple", {"leaves": {"taste": {"colour:purple": 1.2}}})
                grow(db, WORLD, profile, day * DAY)
        high = profile["taste"]["colour:purple"]
        self.assertGreater(high, start + 0.1)
        self.assertTrue(db.execute("SELECT 1 FROM event WHERE kind = 'growth' AND text = 'has come to like wearing purple more'").fetchone())
        with db:
            for day in range(40, 140):
                grow(db, WORLD, profile, day * DAY)
        self.assertTrue(start < profile["taste"]["colour:purple"] < high)

    def test_the_same_face_looks_different_on_a_bad_day(self):
        db, profile = self.born()
        state = live.get_state(db)
        good, bad = (mirror.seen_today(db, "1", WORLD, profile, state, DAY, (), mood) for mood in (0.8, -0.8))
        self.assertTrue(all(good[p]["sees"] > bad[p]["sees"] for p in good))
        self.assertEqual([good[p]["looks"] for p in good], [bad[p]["looks"] for p in bad])

    def test_a_haircut_is_a_choice_that_stays(self):
        """In a wild hour it can all come off. Someone who likes things as they are has it trimmed."""
        lengths = {}
        for name, openness, mood in (("wild", 0.95, 1.0), ("same", 0.05, 0.0)):
            who = copy.deepcopy({**PLAIN, "traits": {**PLAIN["traits"], "openness": openness}})
            who["looks"]["parts"]["hair"] = {"looks": "long and brown", "length": 50, "likes_length": 40}
            db, profile = self.born(name, character=who)
            lengths[name] = set()
            for n in range(12):
                now = (60 + n) * DAY
                with db:
                    figure.set_level(db, now, "hair", 50)
                    figure.set_level(db, now, "hair_liked", 40)
                    db.execute("UPDATE feeling SET gone_at = 0")
                    if mood:
                        feel(db, profile, now, "excited", mood, "something happened", add_event(db, now, "test", "something happens", {}))
                    us = friendship.load(db, "1", now)
                    upkeep.cut_hair(db, "1", WORLD, profile, us, {**live.get_state(db), "minute": now}, now, None)
                lengths[name].add(round(figure.levels_now(db, now)["hair"]))
        self.assertEqual(lengths["same"], {40})
        self.assertGreater(len(lengths["wild"]), 1)

    def test_regretting_a_haircut_is_not_good_news(self):
        """Felt once, in one way, and told that way too."""
        who = copy.deepcopy({**PLAIN, "heart": {"meanings": {"new_hair": {"this_is_me": {"off": True}, "takes_time": {"off": True}}}}})
        who["looks"]["parts"]["hair"] = {"looks": "long and brown", "length": 50, "likes_length": 40}
        who["looks"]["cuts"] = {"trim": {"off": True}, "grow_out": {"off": True}}
        db, profile = self.born(character=who)
        now = db.execute("SELECT minute FROM world").fetchone()[0]
        with db:
            us, state = friendship.load(db, "1", now), live.get_state(db)
            upkeep.cut_hair(db, "1", WORLD, profile, us, state, now, None)
            collect_news(db, "1", WORLD, profile, us, state)
        self.assertEqual([r["good"] for r in db.execute("SELECT good FROM news")], [0])
        self.assertTrue(all(r["pleasant"] < 0 for r in db.execute("SELECT pleasant FROM feeling WHERE why LIKE '%haircut%'")))
        self.assertEqual(figure.levels_now(db, now)["hair_liked"], 40, "lets it grow back")

    def test_nobody_buys_what_they_cannot_pay(self):
        db, profile = self.born()
        with db:
            upkeep.go_through_the_stall(db, "1", WORLD, profile, None, state := {**live.get_state(db), "coins": 0}, 40 * DAY, None)
            self.assertEqual(state["coins"], 0)
            bought = 0
            for n in range(30):
                state = {**live.get_state(db), "coins": 300}
                upkeep.go_through_the_stall(db, "1", WORLD, profile, None, state, (41 + n) * DAY, None)
                self.assertGreaterEqual(state["coins"], 0)
                bought += state["coins"] < 300
        self.assertTrue(0 < bought < 30, bought)

    def test_a_life_without_looks_has_no_mirror_and_goes_on(self):
        bare = {k: v for k, v in CHARACTER.items() if k not in ("looks", "clothes")}
        self.assertEqual(starts(bare), {})
        db, _ = self.born("bare", character=bare)
        live.run_until(db, 4 * DAY)
        self.assertFalse(db.execute("SELECT 1 FROM event WHERE kind IN ('dress', 'mirror', 'clothes', 'body', 'remark')").fetchone())
        self.assertIn("refresh --body", show_mirror(db))

    def test_an_older_life_can_be_given_a_body(self):
        bare = {k: v for k, v in CHARACTER.items() if k not in ("looks", "clothes")}
        old = copy.deepcopy(WORLD)
        for name in [n for n, a in old["actions"].items() if "looks" in a]:
            old["actions"].pop(name)
        db = store.create(self.folder / "older", "1", old, copy.deepcopy(bare))
        live.run_until(db, 3 * DAY)
        for table in ("outfit", "garment", "mark", "figure"):
            db.execute(f"DROP TABLE {table}")
        db.close()
        with unittest.mock.patch.object(sys, "argv", ["start", "--save", str(self.folder / "older"), "refresh", "--body"]), unittest.mock.patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO())):
            main()
        db = store.open_world(self.folder / "older")
        self.addCleanup(db.close)
        self.assertIn(CHARACTER["looks"]["parts"]["nose"]["looks"], show_mirror(db))
        live.run_until(db, 6 * DAY)
        self.assertGreaterEqual(db.execute("SELECT count(*) FROM outfit").fetchone()[0], 3)
        self.assertIn("Wearing:", show_clothes(db))

    def test_two_months_in_a_body(self):
        db, _ = self.born("months", character=CHARACTER)
        live.run_until(db, 60 * DAY)
        profile = live.load(db)[2]
        rows = [json.loads(r[0]) for r in db.execute("SELECT pieces FROM outfit")]
        self.assertGreaterEqual(len(rows), 58, "dressed every day")
        slots = {p["id"]: p["is"]["slot"] for p in wardrobe.wardrobe(db, profile)} | {r["id"]: things(profile, "kinds")[r["kind"]]["slot"] for r in db.execute("SELECT * FROM garment")}
        for worn in rows:
            on = {slots[i] for i in worn}
            self.assertTrue(("whole" in on or {"top", "bottom"} <= on) and "feet" in on, on)
        self.assertGreater(len({tuple(w) for w in rows}), 8)
        self.assertTrue(all(-1 <= level <= 1 for part in ("taste", "body") for level in profile[part].values()))

    def test_the_files_are_checked_before_birth(self):
        wrong = copy.deepcopy(CHARACTER)
        wrong["clothes"]["colours"]["greeen"] = 0.5
        wrong["clothes"]["owns"][0]["kind"] = "toga"
        wrong["looks"]["cares"] = 3
        found = "\n".join(problems(WORLD, wrong))
        for word in ("greeen", "toga", "cares"):
            self.assertIn(word, found)
        self.assertTrue(set(things({}, "kinds")) == set(base()["clothes"]["kinds"]))


if __name__ == "__main__":
    unittest.main()
