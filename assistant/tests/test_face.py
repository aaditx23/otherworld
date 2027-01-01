"""What is felt and what is shown: hiding, saying it, letting it slip, secrets and owning up."""

import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.brain.texting import tell_you
from body.diary import store
from body.diary.record import add_event, unpack
from body.doctor.birth_check import problems
from body.doctor.look import show_heart, show_secrets
from body.folder import read_character, read_world
from body.heart import friendship
from body.heart.feelings import feel
from body.heart.secrets import keep_quiet_about, kept_from, own_up
from body.heart.showing import kept_inside, let_slip, show_or_hide, upset_you_can_see
from body.nerves import live
from body.outside.clock import DAY
from body.senses import phone

WORLD = read_world()
PLAIN = {**read_character(), "traits": dict.fromkeys(read_character()["traits"], 0.5), "values": {}, "fears": {}, "past": {}, "heart": {}}


class FaceTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def born(self, name="life", trust=0.6, closeness=0.6, **changes):
        friend = {**PLAIN["friend"], "trust": trust, "closeness": closeness}
        db = store.create(self.folder / name, "1", WORLD, copy.deepcopy({**PLAIN, "friend": friend, **changes}))
        self.addCleanup(db.close)
        return db, live.load(db)[2]

    def feeling(self, db, profile, now, name="hurt", about=None, strength=0.5):
        event = add_event(db, now, "test", "something happens", {})
        return feel(db, profile, now, name, strength, "something happened", event, about)

    def ways(self, label, name="hurt", person="you", closeness=0.6, asked=0, times=40, **who):
        """What is shown of the same feeling, many times over, each time with nothing else going on."""
        db, profile = self.born(label, closeness=closeness, **who)
        went = Counter()
        with db:
            for n in range(times):
                now = (n + 1) * 30 * DAY
                db.execute("UPDATE world SET minute = ?", (now,))
                db.execute("UPDATE feeling SET gone_at = 0")
                self.feeling(db, profile, now, name, person if name == "tender" else None)
                face = show_or_hide(db, "1", profile, friendship.load(db, "1", now), {**live.get_state(db), "minute": now}, now, person, closeness, asked=asked)
                went[face["way"]] += 1
        return went

    def test_the_same_feeling_is_shown_to_some_and_hidden_from_others(self):
        near, far = self.ways("near", trust=0.9, closeness=0.9), self.ways("far", trust=0.2, closeness=0.3)
        self.assertGreater(near["say_it"], far["say_it"] + 5)
        self.assertGreater(far["seem_fine"], near["seem_fine"] + 10)
        self.assertGreater(len(near), 1, "nobody is always open")

    def test_some_feelings_are_harder_to_show_and_asking_helps(self):
        low, ashamed, asked = self.ways("low", "down"), self.ways("ashamed", "ashamed"), self.ways("asked", "ashamed", asked=1)
        self.assertGreater(low["say_it"], ashamed["say_it"])
        self.assertGreater(asked["say_it"] + asked["play_it_down"], ashamed["say_it"] + ashamed["play_it_down"])

    def test_who_they_are_decides_how_they_hide(self):
        loud = self.ways("loud", traits={**PLAIN["traits"], "extraversion": 0.95})
        quiet = self.ways("quiet", traits={**PLAIN["traits"], "extraversion": 0.05})
        self.assertGreater(loud["joke"], quiet["joke"])
        self.assertGreater(quiet["say_little"], loud["say_little"])
        never = {"pride": {"text": "nobody needs to know", "strength": 0.9, "never": ["say_it"]}}
        self.assertEqual(self.ways("never", trust=0.95, closeness=0.95, values=never)["say_it"], 0)

    def test_saying_it_helps_and_hiding_it_lasts(self):
        left = {}
        for way in ("say_it", "seem_fine"):
            only = {"showing": {name: {"off": True} for name in ("say_it", "play_it_down", "joke", "seem_fine", "say_little", "get_short") if name != way}}
            db, profile = self.born(way, heart=only)
            with db:
                now = 10 * DAY
                db.execute("UPDATE world SET minute = ?", (now,))
                self.feeling(db, profile, now, "down")
                show_or_hide(db, "1", profile, friendship.load(db, "1", now), {**live.get_state(db), "minute": now}, now, "you", 0.6)
                later = friendship.load(db, "1", now + 3 * DAY)["feelings"]
                left[way] = sum(f["now"] for f in later)
                self.assertEqual(kept_inside(db, later) > 0, way == "seem_fine")
        self.assertLess(left["say_it"], 0.85 * left["seem_fine"])

    def test_hidden_hurt_is_not_in_the_words_but_still_there(self):
        db, profile = self.born(heart={"showing": {name: {"off": True} for name in ("say_it", "play_it_down", "joke", "say_little", "get_short")}})
        with db:
            now = 10 * DAY
            db.execute("UPDATE world SET minute = ?", (now,))
            self.feeling(db, profile, now, "hurt", "you", 0.6)
            us = friendship.load(db, "1", now)
            self.assertGreater(upset_you_can_see(db, us["feelings"]), 0.4)
            show_or_hide(db, "1", profile, us, {**live.get_state(db), "minute": now}, now, "you", 0.6)
            us = friendship.load(db, "1", now)
            self.assertEqual(upset_you_can_see(db, us["feelings"]), 0)
            self.assertGreater(us["upset"], 0.4)
            slips = [d for d in range(200) if let_slip(db, "1", profile, now + d, us["feelings"], "you")]
            self.assertLessEqual(len(slips), 1, "at most one chance a day")
        self.assertIn("seem fine", show_heart(db))

    def secret(self, db, profile, now=5 * DAY):
        way = next(w["text"] for c in WORLD["crossroads"] for w in c["ways"].values() if w["text"] in WORLD["voice"]["confess"] and "{person}" not in w["text"])
        data = {"way": way, "mark": "did_wrong", "weight": 0.5}
        event = db.execute("SELECT * FROM event WHERE id = ?", (add_event(db, now, "crossroad", f"something, {way}", data),)).fetchone()
        keep_quiet_about(db, WORLD, event, data)
        self.assertEqual(len(kept_from(db, "you")), 0, "what does not weigh on them is no secret")
        feel(db, profile, now, "guilty", 0.6, "that", event["id"])
        keep_quiet_about(db, WORLD, event, data)
        db.execute("UPDATE world SET minute = ?", (now,))
        return kept_from(db, "you")[0]

    def test_a_secret_is_kept_per_person_and_telling_it_lightens(self):
        db, profile = self.born()
        with db:
            secret, now = self.secret(db, profile), 5 * DAY
            before = friendship.load(db, "1", now)
            own_up(db, profile, now, before["feelings"], "Ana", 0.6, secret)
            self.assertEqual((len(kept_from(db, "Ana")), len(kept_from(db, "you"))), (0, 1))
            self.assertLess(friendship.load(db, "1", now)["total"]["guilty"], 0.6 * before["total"]["guilty"])
            text = show_secrets(db)
        self.assertIn("knows: Ana", text)

    def told_and_answered(self, tone):
        db, profile = self.born(tone, trust=0.7)
        with db:
            secret, now = self.secret(db, profile), 5 * DAY + 720
            db.execute("UPDATE phone SET next_look = ?", (now + 5,))
            db.execute("UPDATE world SET minute = ?", (now,))
            tell_you(db, "1", WORLD, profile, friendship.load(db, "1", now), now, secret)
            said = db.execute("SELECT words FROM text ORDER BY id DESC LIMIT 1").fetchone()[0]
            self.assertIn(secret["words"], said)
            phone.you_say(db, "1", WORLD, live.get_state(db), now + 1, "oh", tone)
            us = friendship.load(db, "1", now + 2)
            unread = db.execute("SELECT * FROM text WHERE sender = 'you' AND read_at IS NULL").fetchall()
            phone.read_and_answer(db, "1", WORLD, profile, {**live.get_state(db), "minute": now + 2}, us, now + 2, unread)
        return friendship.load(db, "1", now + 2)["bond"]["trust"], db.execute("SELECT voice FROM text WHERE sender = 'me' ORDER BY id DESC LIMIT 1").fetchone()[0]

    def test_how_you_take_it_matters(self):
        (kind_trust, kind_voice), (cold_trust, cold_voice) = self.told_and_answered("warm"), self.told_and_answered("flat")
        self.assertGreater(kind_trust, 0.7)
        self.assertLess(cold_trust, 0.7)
        self.assertEqual((kind_voice, cold_voice), ("answer_understood", "answer_judged"))

    def test_a_life_has_all_of_it_and_every_face_has_a_reason(self):
        db = store.create(self.folder / "long", "1", read_world("busy"), read_character())
        self.addCleanup(db.close)
        live.run_until(db, 90 * DAY)
        ways = {r[0] for r in db.execute("SELECT DISTINCT way FROM shown")}
        self.assertGreaterEqual(len(ways), 3, ways)
        for event in db.execute("SELECT * FROM event WHERE kind = 'face'"):
            self.assertTrue(event["decision_id"] or event["cause_id"] or "because" in json.loads(event["data"]), event["text"])
        faces = db.execute("SELECT count(*) FROM event WHERE kind = 'face'").fetchone()[0]
        self.assertLess(faces, 90 * 1.5, "not everything is a scene")
        for row in db.execute("SELECT d.options FROM decision d JOIN event e ON e.decision_id = d.id WHERE e.kind = 'face' LIMIT 20"):
            self.assertTrue(unpack(row[0]))

    def test_lives_from_before_this_go_on(self):
        db, _ = self.born("old.db")
        with db:
            content = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
            new = ("tell_", "own_", "slip", "hide_", "play_", "joke", "seem_", "say_l", "get_s", "answer_asked", "answer_u", "answer_j")
            content["voice"]["texts"] = {k: v for k, v in content["voice"]["texts"].items() if not k.startswith(new)}
            del content["voice"]["confess"]
            content["pretend_you"], content["pretend_lines"] = "attentive", {**read_world("attentive")["pretend_lines"]}
            content["pretend_lines"]["answers"] = {k: v for k, v in content["pretend_lines"]["answers"].items() if k not in ("ask", "listening")}
            db.execute("UPDATE world SET content = ?", (json.dumps(content),))
            for table in ("told", "secret", "shown"):
                db.execute(f"DROP TABLE {table}")
        db.close()
        db = store.open_world(self.folder / "old.db")
        self.addCleanup(db.close)
        live.run_until(db, 45 * DAY)
        self.assertEqual(db.execute("SELECT count(*) FROM text WHERE kind IN ('confide', 'own_up', 'slip')").fetchone()[0], 0)

    def test_mistakes_are_found_before_birth(self):
        heart = {"showing": {"sulk": {"shows": 0.2, "leans": {"cheese": 1}}}, "feelings": {"down": {"says": "moo"}}}
        found = "\n".join(problems(WORLD, {**PLAIN, "heart": heart}))
        for part in ("sulk under [showing]: has no text", "cheese", "nothing for sulk", "says must be one of"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
