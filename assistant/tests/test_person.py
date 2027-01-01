"""The body is only a vessel: anyone can be plugged in, and nobody leaks into it."""

import copy
import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from tests import PERSON
from body.diary import store
from body.folder import read_character, read_world
from body.nerves import live
from body.outside.clock import DAY


class PersonTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def copy_of_person(self):
        """A person folder to play with, without the real life in it."""
        copied = self.folder / "original"
        shutil.copytree(PERSON, copied, ignore=lambda folder, names: names if Path(folder).name == "life" else ["__pycache__"])
        return copied

    def start(self, person, *args):
        return subprocess.run([person / ("start.cmd" if os.name == "nt" else "start"), *args], capture_output=True, encoding="utf-8")

    def test_the_body_holds_nobody(self):
        """No name from any character or world, and no he or she."""
        names = set()
        for person in PERSON.parent.glob("*/character/who.toml"):
            names |= {tomllib.loads(person.read_text(encoding="utf-8"))["name"], *tomllib.loads((person.parent.parent / "world/town.toml").read_text(encoding="utf-8"))["people"]}
        personal = re.compile(r"\b(she|her|hers|he|him|his|" + "|".join(map(re.escape, sorted(names))) + r")\b", re.I)
        allowed = ("COMMON", "what when who did", "WHERE sender = 'her'")     # everyday words to skip, and reading older lives
        for file in sorted((PERSON / "body").rglob("*.py")):
            for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                if not any(a in line for a in allowed):
                    self.assertIsNone(personal.search(line), f"{file}:{number}: {line}")

    def test_a_clone_starts_fresh_and_leaves_the_original_alone(self):
        original, twin = self.copy_of_person(), self.folder / "twin"
        self.assertEqual(self.start(original, "new").returncode, 0)
        self.start(original, "run", "--days", "3", "--no-pause")
        before = (original / "life/life.db").read_bytes()
        self.assertEqual(self.start(original, "clone", "twin").returncode, 0)
        self.assertEqual(list((twin / "life").iterdir()), [])
        for part in ("body", "character", "world"):
            for file in (original / part).rglob("*.*"):
                if "__pycache__" not in str(file):
                    self.assertEqual(file.read_bytes(), (twin / file.relative_to(original)).read_bytes())
        self.assertIn("no life", self.start(twin, "status").stderr)
        who = (twin / "character/who.toml").read_text(encoding="utf-8")
        (twin / "character/who.toml").write_text(re.sub(r'(?m)^name = .*$', 'name = "Robin"', who), encoding="utf-8")
        self.assertIn("Robin", self.start(twin, "new").stdout)
        self.assertIn("Day 3", self.start(twin, "run", "--days", "2", "--no-pause").stdout)
        self.assertIn("Robin", self.start(twin, "status").stdout)
        self.assertEqual((original / "life/life.db").read_bytes(), before)
        self.assertNotEqual(self.start(original, "clone", "twin").returncode, 0, "must never overwrite someone")

    def test_an_unfinished_character_cannot_be_born(self):
        world, character = read_world(), read_character()
        del world["voice"]["texts"]["miss"], character["traits"]["openness"]
        character["job"] = {"text": "mines", "place": "the moon"}
        with self.assertRaises(ValueError) as problem:
            store.create(self.folder / "x.db", "1", world, character)
        for part in ("miss under [texts]", "openness", "the moon"):
            self.assertIn(part, str(problem.exception))
        self.assertFalse((self.folder / "x.db").exists())

    def test_someone_with_other_words_and_no_job_can_live(self):
        """Every sentence they say comes from their own files."""
        world, character = read_world("busy"), read_character()
        character = {k: v for k, v in character.items() if k not in ("job", "pronouns")}
        character |= {"name": "Robin", "traits": {**character["traits"], "extraversion": 0.2}}
        for part, lines in world["voice"].items():
            world["voice"][part] = {k: "ZZ " + v if isinstance(v, str) else ["ZZ " + line for line in v] for k, v in lines.items() if part != "ago"} or lines
        for memory in character["past"]["memories"]:
            memory["words"] = "ZZ " + memory["words"]
        world["voice"]["moments"] = {}                       # nothing small is worth telling them about
        db = store.create(self.folder / "robin.db", "1", copy.deepcopy(world), character)
        self.addCleanup(db.close)
        live.run_until(db, 90 * DAY)
        said = [r[0] for r in db.execute("SELECT words FROM text WHERE sender = 'me' UNION ALL SELECT words FROM news"
                                         " UNION ALL SELECT words FROM memory UNION ALL SELECT words FROM lesson")]
        self.assertGreater(len(said), 30)
        for words in said:
            self.assertTrue(words.startswith("ZZ "), words)
        self.assertFalse(db.execute("SELECT 1 FROM event WHERE text LIKE '%works at%' OR text LIKE 'she:%'").fetchone())
        self.assertTrue(db.execute("SELECT 1 FROM event WHERE text LIKE 'they:%'").fetchone())
        self.assertTrue(db.execute("SELECT 1 FROM event WHERE kind = 'moment' AND instr(data, 'news') = 0").fetchone())


if __name__ == "__main__":
    unittest.main()
