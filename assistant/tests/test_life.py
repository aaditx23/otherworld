"""How a life goes. Run everything with: sh run_tests.sh"""

import copy
import hashlib
import itertools
import json
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests import PERSON                      # first: this decides whose body is tested
from body.brain import goals, memory
from body.brain import mind as minds
from body.diary import store
from body.diary.record import pack, unpack
from body.doctor.health import gather
from body.folder import read_character, read_world
from body.heart import friendship, wants
from body.nerves import live
from body.outside.clock import DAY
from body.senses import phone
from body.voice.brief import show_brief

WORLD = read_world("attentive")
CHARACTER = {**read_character(), "goal": {"name": "learn_math", "reason": "wants to", "motivation": 0.7}}
MONTH = WORLD["start_hour"] * 60 + 30 * DAY
LONG = WORLD["start_hour"] * 60 + 180 * DAY      # long enough to be interrupted often


def fingerprint(db):
    """Changes if any event, decision or state differs in any way."""
    rows = [tuple(r) for table in ("world", "person", "person_state", "decision", "event",
                                                    "goal", "knowledge", "belonging", "practice", "inner_level", "relationship",
                                                    "bond", "phone", "feeling", "news", "text", "coming", "memory", "lesson", "memory_state", "your_plan", "nature", "growth")
            for r in db.execute(f"SELECT * FROM {table} ORDER BY 1")]
    return hashlib.sha256(repr(rows).encode()).hexdigest()


class LifeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def world(self, name, seed="1", you="attentive"):
        db = store.create(self.folder / name, seed, {**WORLD, "pretend_you": you}, CHARACTER)
        self.addCleanup(db.close)
        return db

    def lived(self, name, seed="1", until=MONTH, you="attentive"):
        db = self.world(name, seed, you)
        live.run_until(db, until)
        return db

    def test_same_seed_gives_the_same_life(self):
        self.assertEqual(fingerprint(self.lived("a")), fingerprint(self.lived("b")))

    def test_other_seed_gives_another_life(self):
        self.assertNotEqual(fingerprint(self.lived("a")), fingerprint(self.lived("b", seed="2")))

    def test_stopping_often_changes_nothing(self):
        db = self.world("a")
        for minute in sorted(random.Random(5).sample(range(400, MONTH), 60)) + [MONTH]:
            live.run_until(db, minute)
        self.assertEqual(fingerprint(db), fingerprint(self.lived("b")))

    def test_failed_step_leaves_no_trace(self):
        db = self.lived("a", until=2 * DAY)
        before = fingerprint(db)
        with mock.patch.object(live, "save_state", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                live.run_until(db, 3 * DAY)
        self.assertEqual(fingerprint(db), before)

    def test_killed_again_and_again_loses_and_repeats_nothing(self):
        path = self.folder / "killed.db"
        self.world("killed.db").close()
        script = f"from body.diary import store; from body.nerves import live; live.run_until(store.open_world({str(path)!r}), {LONG})"
        chance, kills_mid_life = random.Random(9), 0
        for _ in range(200):
            process = subprocess.Popen([sys.executable, "-c", script], cwd=PERSON)
            time.sleep(chance.uniform(0.08, 0.3))
            process.kill()
            if process.wait() == 0:
                break
            db = store.open_world(path)
            minute = db.execute("SELECT minute FROM world").fetchone()[0]
            kills_mid_life += WORLD["start_hour"] * 60 < minute < LONG
            db.close()
        self.assertGreaterEqual(kills_mid_life, 5, "the test must really interrupt a life")
        db = store.open_world(path)
        self.addCleanup(db.close)
        live.run_until(db, LONG)
        self.assertEqual(fingerprint(db), fingerprint(self.lived("whole", until=LONG)))

    def test_only_one_program_may_run_a_world(self):
        self.world("a")
        with store.only_runner(self.folder / "a"):
            with self.assertRaises(RuntimeError):
                with store.only_runner(self.folder / "a"):
                    pass

    def test_a_month_is_healthy(self):
        for seed in "12345":
            with self.subTest(seed=seed):
                r = gather(self.lived(f"month{seed}", seed))
                self.assertLess(sum(r["critical"].values()) / 60, 5, "hours with a need close to empty")
                self.assertLessEqual(r["longest_streak"], 4, r["streak_of"])
                self.assertTrue(1.5 < r["count"]["eat_at_home"] / 30 + r["count"]["eat_at_pub"] / 30 < 4.5)
                self.assertTrue(6 < r["time"]["sleep"] / 60 / r["days"] < 10)

    def test_personality_changes_how_a_month_is_spent(self):
        def month(name, seed, **traits):
            character = {**CHARACTER, "traits": {**CHARACTER["traits"], **traits}}
            db = store.create(self.folder / name, seed, WORLD, character)
            self.addCleanup(db.close)
            live.run_until(db, MONTH)
            r = gather(db)
            return {k: v / 60 / r["days"] for k, v in r["time"].items()}

        def hours_apart(a, b):
            return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in a.keys() | b.keys()) / 2

        loner = dict(conscientiousness=0.95, extraversion=0.1, openness=0.2)
        socialiser = dict(conscientiousness=0.1, extraversion=0.95, openness=0.95)
        loners = [month(f"a{seed}", seed, **loner) for seed in "123"]
        socialisers = [month(f"b{seed}", seed, **socialiser) for seed in "123"]
        chance = [hours_apart(a, b) for group in (loners, socialisers) for a, b in itertools.combinations(group, 2)]
        person = [hours_apart(a, b) for a in loners for b in socialisers]
        chance = sum(chance) / len(chance)          # the average: one unlucky pair says little
        self.assertGreater(min(person), 2, "different people should live differently")
        self.assertGreater(min(person), 1.25 * chance, "even the most alike of them differ by more than chance usually explains")
        self.assertGreater(sum(person) / len(person), 1.8 * chance)

    def test_status_shows_rest_returning_during_sleep(self):
        rest = []
        for hour in (0, 3, 5):
            _, state = live.right_now(self.lived(f"h{hour}", until=10 * DAY + hour * 60))
            self.assertEqual(state["doing"]["option"], "sleep")
            rest.append(state["needs"]["rest"])
        self.assertEqual(rest, sorted(set(rest)))

    def test_every_choice_can_be_explained(self):
        db = self.lived("a", until=10 * DAY)
        for row in db.execute("SELECT options, chosen FROM decision"):
            options = {o["option"]: o for o in unpack(row["options"])}
            self.assertNotIn("blocked", options[row["chosen"]])
            for option in options.values():
                if "score" in option:
                    self.assertAlmostEqual(option["score"], sum(option["parts"].values()), places=1)
        unexplained = "SELECT count(*) FROM event WHERE decision_id IS NULL AND cause_id IS NULL AND data NOT LIKE '%because%'"
        self.assertEqual(db.execute(unexplained).fetchone()[0], 0)

    def test_nobody_acts_on_what_they_were_never_told(self):
        db = self.lived("a", until=120 * DAY)
        lessons = db.execute("SELECT minute, data FROM event WHERE kind = 'start' AND data LIKE '%lesson:%'").fetchall()
        self.assertTrue(lessons)
        for row in lessons:
            teacher = json.loads(row["data"])["option"].split(":")[1]
            agreed = db.execute("SELECT value FROM knowledge WHERE about = ? AND topic LIKE 'agreed%' AND minute <= ?"
                                " ORDER BY id DESC", (teacher, row["minute"])).fetchone()
            self.assertEqual(agreed["value"], "true")
        for row in db.execute("SELECT minute, data FROM event WHERE kind = 'start' AND data LIKE '%:Pell%'"):
            heard = db.execute("SELECT min(minute) FROM knowledge WHERE about = 'Pell'").fetchone()[0]
            self.assertLessEqual(heard, row["minute"])
        untraced = "SELECT count(*) FROM knowledge WHERE event_id IS NULL AND source != 'common knowledge'"
        self.assertEqual(db.execute(untraced).fetchone()[0], 0)

    def test_a_hopeless_goal_is_dropped_and_life_goes_on(self):
        world = copy.deepcopy(WORLD)
        for person in world["people"].values():
            person.pop("teaches", None)
            person.pop("mentions", None)
        del world["people"]["Pell"]
        db = store.create(self.folder / "alone.db", "1", world, CHARACTER)
        self.addCleanup(db.close)
        live.run_until(db, 200 * DAY)
        goal = db.execute("SELECT * FROM goal WHERE name = 'learn_math'").fetchone()
        self.assertEqual(goal["status"], "dropped")
        self.assertEqual({r[0] for r in db.execute("SELECT DISTINCT way FROM practice WHERE goal_id = ?", (goal["id"],))}, {"puzzle"})
        later = db.execute("SELECT count(*) FROM event WHERE minute > ?", (goal["ended"] + DAY,)).fetchone()[0]
        self.assertGreater(later, 100)

    def test_worlds_from_before_goals_still_open(self):
        path = self.folder / "old.db"
        character = {k: v for k, v in CHARACTER.items() if k not in ("goal", "friend", "wants", "values", "fears", "past", "heart")}
        world = {k: v for k, v in WORLD.items() if k not in ("goals", "wants")}
        db = store.create(path, "1", world, character)
        with db:
            for table in ("growth", "nature", "your_plan", "memory_state", "lesson", "memory_words", "memory", "text", "news", "feeling", "coming", "phone", "bond", "relationship", "inner_level", "practice", "belonging", "knowledge", "goal"):
                db.execute(f"DROP TABLE {table}")
            db.execute("DROP INDEX event_by_cause")
            db.execute("DROP INDEX event_by_kind")
        db.close()
        db = store.open_world(path)
        self.addCleanup(db.close)
        live.run_until(db, 5 * DAY)
        self.assertGreater(db.execute("SELECT count(*) FROM event").fetchone()[0], 50)

    # --- goals over a life ---

    def test_lives_from_before_the_body_go_on_unchanged(self):
        """Older lives kept the character's words elsewhere, and called the character 'her'."""
        db, until = self.lived("old.db", until=20 * DAY), 40 * DAY
        with db:
            content = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
            voice = content.pop("voice")
            content["words"], lines = voice["texts"], content.pop("pretend_lines")
            for moment in content["moments"]:
                moment["words"] = voice["moments"][moment["text"]]
            db.execute("UPDATE world SET content = ?", (json.dumps(content),))
            db.execute("UPDATE text SET sender = 'her' WHERE sender = 'me'")
        db.close()
        db = store.open_world(self.folder / "old.db")
        self.addCleanup(db.close)
        live.run_until(db, until)
        now = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
        self.assertEqual((now["voice"], now["pretend_lines"]), (voice, lines))
        with db:                                    # the same content, in another order
            whole = self.lived("whole", until=until)
            self.assertEqual(now, json.loads(whole.execute("SELECT content FROM world").fetchone()[0]))
            db.execute("UPDATE world SET content = ?", (whole.execute("SELECT content FROM world").fetchone()[0],))
        self.assertEqual(fingerprint(db), fingerprint(whole))

    def test_goals_lead_to_other_goals(self):
        db = self.lived("a", until=LONG)
        rows = db.execute("SELECT * FROM goal ORDER BY id").fetchall()
        self.assertGreaterEqual(len(rows), 4)
        self.assertLessEqual(sum(r["status"] == "active" for r in rows), goals.MOST_AT_ONCE)
        for row in rows[1:]:                        # each later goal was weighed against others
            decision = db.execute("SELECT d.* FROM event e JOIN decision d ON d.id = e.decision_id WHERE e.id = ?", (row["event_id"],)).fetchone()
            self.assertGreater(len(unpack(decision["options"])), 3)

    def test_success_and_failure_leave_different_marks(self):
        after = {}
        for ending in ("finish", "leave"):
            db = self.world(ending)
            with db:
                row = dict(db.execute("SELECT * FROM goal").fetchone())
                goal = goals.template(WORLD, row["name"])
                if ending == "finish":
                    goals.finish(db, WORLD, row, 1000, row["event_id"])
                else:
                    goals.leave(db, WORLD, CHARACTER, row, goal, 0.1, 1000, "test")
                after[ending] = wants.load_inner(db, WORLD, 1000)
        self.assertGreater(after["finish"]["confidence"], 0.5)
        self.assertLess(after["leave"]["confidence"], 0.5)
        self.assertGreater(after["finish"]["curiosity"], after["leave"]["curiosity"] + 0.2)

    # --- the friendship ---

    def test_every_piece_of_news_really_happened(self):
        db = self.lived("a", until=60 * DAY)
        told = db.execute("SELECT t.minute, n.minute AS happened, n.words, t.words AS said, e.data FROM text t"
                          " JOIN news n ON n.id = t.news_id JOIN event e ON e.id = n.event_id WHERE t.kind = 'share'").fetchall()
        self.assertGreater(len(told), 5)
        for row in told:
            self.assertLessEqual(row["happened"], row["minute"])
            self.assertIn(row["words"], row["said"])
            self.assertEqual(json.loads(row["data"])["news"]["words"], row["words"])

    def test_time_pauses_when_she_texts(self):
        paused, whole, pauses = self.world("p", you="silent"), self.lived("w", until=20 * DAY, you="silent"), 0
        while paused.execute("SELECT minute FROM world").fetchone()[0] < 20 * DAY:
            paused.rollback()
            live.run_until(paused, 20 * DAY, pause_on_text=True)
            pauses += 1
        texts = whole.execute("SELECT count(*) FROM text").fetchone()[0]
        self.assertEqual(pauses, texts + 1)
        self.assertEqual(fingerprint(paused), fingerprint(whole))

    def test_sad_news_never_gets_a_cheeky_nudge(self):
        cheeky = ("follow_up", "follow_up_small", "follow_up_told")
        nudges = []
        for seed in "123456":
            db = self.lived(f"s{seed}", seed, until=60 * DAY, you="silent")
            nudges += db.execute("SELECT t.voice, n.good AND e.kind != 'stirred' AS good FROM text t JOIN news n ON n.id = t.news_id"
                                 " JOIN event e ON e.id = n.event_id WHERE t.kind = 'follow_up'").fetchall()
        self.assertTrue(any(not n["good"] for n in nudges))
        for nudge in nudges:
            self.assertEqual(nudge["voice"] in cheeky, bool(nudge["good"]))

    def test_she_never_texts_in_her_sleep(self):
        db = self.lived("a", until=60 * DAY)
        asleep = [(json.loads(r["data"])["from"], r["minute"]) for r in
                  db.execute("SELECT minute, data FROM event WHERE kind = 'finish' AND data LIKE '%\"option\": \"sleep\"%'")]
        for (minute,) in db.execute("SELECT minute FROM text WHERE sender = 'me'"):
            self.assertFalse(any(start + 40 < minute < end for start, end in asleep), minute)

    def test_silence_is_remembered_without_nagging(self):
        quiet, close = self.lived("q", until=90 * DAY, you="silent"), self.lived("c", until=90 * DAY)
        a, b = friendship.load(quiet, "1", 90 * DAY), friendship.load(close, "1", 90 * DAY)
        self.assertLess(a["bond"]["trust"], b["bond"]["trust"])
        self.assertGreater(a["missing"], b["missing"])
        self.assertGreater(quiet.execute("SELECT count(*) FROM feeling WHERE name = 'hurt'").fetchone()[0], 0)
        self.assertLess(quiet.execute("SELECT count(*) FROM text WHERE minute > ?", (10 * DAY,)).fetchone()[0], 45)

    def test_how_you_come_back_matters(self):
        hurt = {}
        for tone in ("flat", "sorry", "hard_time"):
            total = 0
            for seed in "1234":
                db = self.lived(f"{tone}{seed}", seed, until=40 * DAY, you="silent")
                now = 40 * DAY + 13 * 60
                live.run_until(db, now)
                with db:
                    phone.you_say(db, seed, WORLD, live.get_state(db), now, "hi", tone)
                live.run_until(db, now + 180)
                answer = db.execute("SELECT * FROM text WHERE sender = 'me' AND minute > ?", (now,)).fetchone()
                self.assertIsNotNone(answer)
                total += friendship.load(db, seed, now + 180)["total"]["hurt"]
            hurt[tone] = total
        self.assertLess(hurt["hard_time"], hurt["sorry"])
        self.assertLess(hurt["sorry"], hurt["flat"])

    # --- memory ---

    def test_memories_and_lessons_point_to_real_events(self):
        db = self.lived("a", until=120 * DAY)
        memories = db.execute("SELECT m.*, e.id AS real, e.minute AS happened FROM memory m LEFT JOIN event e ON e.id = m.event_id").fetchall()
        self.assertGreater(len(memories), 15)
        for m in memories:
            self.assertEqual(m["minute"], m["happened"])
        for lesson in db.execute("SELECT * FROM lesson"):
            sources = json.loads(lesson["sources"])
            self.assertTrue(sources)
            for source in sources:
                self.assertLessEqual(db.execute("SELECT minute FROM event WHERE id = ?", (source,)).fetchone()[0], lesson["minute"])

    def test_what_you_say_brings_the_right_thing_back(self):
        db, now = self.lived("a", until=10 * DAY), 400 * DAY
        with db:
            event = db.execute("SELECT * FROM event ORDER BY id LIMIT 1").fetchone()
            memory.keep(db, event, "the kite got stuck on the church roof", memory.tags("kite church roof"), 0.3, 1)
            for i in range(300):
                memory.keep(db, event, f"finished table number {i} at work", memory.tags("table work"), 0.6, 1)
        self.assertIn("kite", memory.recall(db, now, "do you remember that kite?")[0]["words"])     # faded, but reminded
        self.assertFalse(any("kite" in m["words"] for m in memory.recall(db, now)))                 # not by itself
        self.assertEqual(memory.recall(db, now, "zzqx"), memory.recall(db, now))

    def test_recalling_makes_a_memory_last(self):
        m = {"importance": 0.4, "recalled_at": 0, "recalls": 0}
        self.assertLess(memory.strength(m, 60 * DAY), memory.strength({**m, "recalls": 3}, 60 * DAY))
        self.assertGreater(memory.strength({**m, "importance": 0.9}, 60 * DAY) / 0.9, memory.strength(m, 60 * DAY) / 0.4)

    def test_what_a_model_would_read_stays_short(self):
        db, sizes = self.world("a"), []
        for day in (30, 180):
            live.run_until(db, day * DAY)
            sizes.append(len(show_brief(db, "how is everything going with the boat and the fiddle")))
        self.assertLess(max(sizes), 4500)

    def test_she_asks_about_your_plans_afterwards(self):
        db = self.lived("a", until=5 * DAY + 600, you="silent")
        with db:
            phone.you_say(db, "1", WORLD, live.get_state(db), 5 * DAY + 600, "job interview on thursday, bit scared", "warm", "the interview", 3)
        live.run_until(db, 12 * DAY)
        first = db.execute("SELECT words FROM text WHERE sender = 'me' AND minute > ? ORDER BY id", (5 * DAY + 600,)).fetchone()
        self.assertIn("the interview", first["words"])          # she answers you before sharing her own news
        asked = db.execute("SELECT minute, words FROM text WHERE kind = 'plan'").fetchall()
        self.assertEqual(len(asked), 1)
        self.assertGreaterEqual(asked[0]["minute"], 8 * DAY)
        self.assertIn("the interview", asked[0]["words"])
        self.assertTrue(db.execute("SELECT 1 FROM memory WHERE words LIKE '%job interview%'").fetchone())

    def test_packed_records_lose_nothing(self):
        data = [{"option": "walk", "parts": {"needs": 1.25}, "score": 1.25}]
        self.assertEqual(unpack(pack(data)), data)
        self.assertEqual(unpack(json.dumps(data)), data)        # records from before packing


if __name__ == "__main__":
    unittest.main()
