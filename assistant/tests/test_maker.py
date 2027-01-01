"""Making a person by talking: the questions, the sheets, what the model gets wrong, and that whoever comes out can live."""

import contextlib
import http.server
import io
import json
import random
import tempfile
import threading
import tomllib
import unittest
from pathlib import Path

from tests import PERSON  # noqa: F401  first: this decides whose body is tested
from body.diary import store
from body.nerves import live
from body.outside.clock import DAY
from maker import llm, sheets, write
from maker.shapes import fit, one_of, parts, some, text
from maker.show import draft
from maker.talk import LEFT_TO_YOU, Talk

WORDS = "a quiet morning with \"quotes\", a back\\slash, an emoji 🙂 and one line too many".split()


def make_up(shape, luck, name=""):
    """Anything that fits the shape. What a model says at its most careless."""
    kind = shape["type"]
    if kind == "object":
        return {n: make_up(inner, luck, n) for n, inner in shape["properties"].items()}
    if kind == "array":
        return [make_up(shape["items"], luck, name) for _ in range(luck.randint(shape["minItems"], shape["maxItems"]))]
    if kind == "integer":
        return luck.randint(shape["minimum"], shape["maximum"])
    if kind == "boolean":
        return luck.random() < 0.5
    if "enum" in shape:
        return luck.choice(shape["enum"])
    return " ".join(luck.choices(WORDS, k=luck.randint(1, 8)))[:shape["maxLength"]]


def careless(seed):
    luck = random.Random(seed)
    return lambda system, prompt, shape: make_up(shape, luck)


class MakerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def talk(self, answer, said=(), name="1"):
        """A talk in which these things are said, one after the other. After that, whoever talks is gone."""
        said, self.shown = iter(said), []
        return Talk(self.folder / f"{name}.json", answer, lambda prompt: next(said, "stop"), self.shown.append)

    def written(self, seed=1):
        talk = self.talk(careless(seed), name=f"made {seed}")
        talk.state |= {"told": "someone", "asking": False}
        talk.write_down()
        return talk.state["made"]

    def test_whatever_the_model_says_the_person_can_live(self):
        for seed in range(6):
            made = self.written(seed)
            files, wrong = write.write_up(made)
            self.assertEqual(wrong, [])
            self.assertTrue(draft(made))
            read = {name: tomllib.loads(text) for name, text in files.items()}
            character = read["character/who.toml"] | {p: read[f"character/{p}.toml"] for p in ("past", "heart", "looks", "clothes")}
            world = {**read["world/town.toml"], "voice": read["character/voice.toml"], "pretend_you": "attentive",
                     "pretend_lines": tomllib.loads((write.MODEL / "world/pretend_you.toml").read_text(encoding="utf-8"))}
            db = store.create(self.folder / f"life {seed}", "1", world, character)
            self.addCleanup(db.close)
            live.run_until(db, 8 * DAY)
            self.assertGreater(db.execute("SELECT count(*) FROM text WHERE sender = 'me'").fetchone()[0], 0)
            if character["traits"]["conscientiousness"] >= 0.5:      # others may live on what they have until it runs out
                self.assertTrue(db.execute("SELECT 1 FROM event WHERE instr(text, ?)", (character["job"]["text"],)).fetchone(), "goes to work")

    def test_every_line_someone_needs_can_be_asked_for(self):
        asked = [n for part, names in sheets.CHUNKS.values() if part for n in names]
        self.assertEqual(sorted(asked), sorted(sheets.LINES["texts"]))
        for part in sheets.LINES.values():
            for name, line in part.items():
                self.assertTrue(sheets.usable(line["plain"], line.get("gaps", [])), name)

    def test_lines_without_their_gap_are_asked_for_again_and_then_replaced(self):
        asked = []

        def stubborn(system, prompt, shape):
            asked.append(prompt)
            return make_up(shape, random.Random(1)) | {"share_big": ["big news!", "listen: {news}"], "bye": ["bye {name}"]}
        made = self.talk(stubborn)
        _, shape, tell, tidy = sheets.SHEETS["voice_news"]
        got = llm.ask(stubborn, "", "write", shape({}), lambda a: tidy(a, {}))
        self.assertEqual(len(asked), 2, "asked again once, and the same answer does not get better")
        self.assertIn("share_big", asked[1].split("WHAT IS WRONG")[1])
        self.assertEqual(got["share_big"], ["listen: {news}"], "the good one is kept")
        self.assertEqual(got["recall"], [sheets.LINES["texts"]["recall"]["plain"]], "nothing usable: the plain one")
        self.assertTrue(made)

    def test_it_asks_until_it_knows_enough(self):
        questions = iter([("what shaped them", "Who hurt her?", "a lot"), ("what shaped them", "And then?", "a lot"), ("looks", "What does she look like?", "a lot"),
                          ("wants", "What does she want?", "some"), ("faults", "What is wrong with her?", "little"), ("work", "Night shifts?", "little")])

        def curious(system, prompt, shape):
            return {"understood": "a nurse", "questions": [dict(zip(("topic", "question", "matters"), next(questions)))]}
        talk = self.talk(curious, ["Her brother died.", "She never spoke of it", "", "Quiet", "Her temper", "ugh. long shift"])
        talk.state["told"] = "Mina is a nurse"
        talk.ask_more()
        self.assertEqual([t["answer"] for t in talk.state["talk"]], ["Her brother died.", "She never spoke of it", LEFT_TO_YOU, "Quiet", "Her temper", "ugh. long shift"])
        self.assertIn("Her brother died.", talk.everything_told())
        self.assertNotIn("Night shifts?", "".join(self.shown), "once enough is known, small things are not worth a question")

    def test_the_same_answer_twice_is_taken_as_it_is(self):
        tries = []
        said = llm.ask(lambda *_: tries.append(1) or {"name": "Mina"}, "", "", parts(name=text()), lambda value: ["still not right"])
        self.assertEqual((said, len(tries)), ({"name": "Mina"}, 2))

    def test_what_was_told_is_not_called_invented(self):
        talk = self.talk(None)
        talk.state["told"] = "He has a big nose he hates, and a burn scar on his left hand."
        self.assertTrue(talk.was_told("a burn scar on his left hand"))
        self.assertFalse(talk.was_told("he drinks tea in the afternoon"))

    def test_nothing_is_asked_twice(self):
        def stubborn(system, prompt, shape):
            topics = shape["properties"]["questions"]["items"]["properties"]["topic"]["enum"]
            offered.append(topics)
            return {"understood": "", "questions": [{"topic": topics[0], "question": "How did you meet?", "matters": "a lot"}]}
        offered = []
        talk = self.talk(stubborn, ["", ""])
        talk.state["told"] = "someone"
        talk.ask_more()
        self.assertEqual([t["question"] for t in talk.state["talk"]], ["How did you meet?", "Texts they might write"])
        self.assertIn("you and them", offered[0])
        self.assertNotIn("you and them", offered[1], "left to the model, so it is settled")

    def test_enough_ends_the_questions(self):
        talk = self.talk(lambda *_: {"understood": "", "questions": [{"topic": "work", "question": "What work?", "matters": "a lot"}]}, ["enough", "enough"])
        talk.state["told"] = "someone"
        talk.ask_more()
        self.assertFalse(talk.state["asking"])
        self.assertEqual([t["topic"] for t in talk.state["talk"]], ["voice"])

    def test_it_can_stop_anywhere_and_go_on(self):
        """Also when the model dies halfway through."""
        good, left = careless(3), [7]

        def dies(system, prompt, shape):
            left[0] -= 1
            if left[0] < 0:
                raise llm.NoAnswer("gone")
            return good(system, prompt, shape)
        talk = self.talk(dies)
        talk.state |= {"told": "someone", "asking": False}
        with self.assertRaises(llm.NoAnswer):
            talk.write_down()
        half = json.loads(talk.path.read_text(encoding="utf-8"))["made"]
        self.assertTrue(0 < len(half) < len(sheets.SHEETS))
        again = self.talk(good)
        again.write_down()
        self.assertEqual({n: again.state["made"][n] for n in half}, half, "nothing is done twice")
        self.assertEqual(set(again.state["made"]), set(sheets.SHEETS))

    def test_it_shows_early_what_it_understood(self):
        """Before the long work, so that a wrong idea does not end up everywhere."""
        seen, good = [], careless(4)

        def answer(system, prompt, shape):
            seen.append((prompt, "wants" in shape["properties"] and "lie" in shape["properties"]))
            return good(system, prompt, shape)
        talk = self.talk(answer, ["she is much harder than that", "ok"])
        talk.state |= {"told": "someone", "asking": False}
        talk.look_early()
        self.assertEqual(set(talk.state["made"]), {"basics", "inside"}, "nothing else is made yet")
        self.assertEqual(sum(inside for _, inside in seen), 2, "once, and again after the correction")
        self.assertIn("she is much harder than that", seen[-1][0])
        talk.look_early()
        self.assertEqual(len(seen), 4, "agreed is agreed")

    def test_a_correction_changes_only_what_it_has_to(self):
        seen, good = [], careless(5)

        def answer(system, prompt, shape):
            seen.append(prompt)
            return {"again": ["heart"]} if "again" in shape["properties"] else good(system, prompt, shape)
        talk = self.talk(answer, ["she is not that brave", ""])
        talk.state |= {"told": "someone", "asking": False, "made": self.written(5)}
        before = json.loads(json.dumps(talk.state["made"]))
        talk.put_right()
        changed = {n for n in sheets.SHEETS if talk.state["made"][n] != before[n]}
        self.assertEqual(changed, {"heart", "pulls", "past"}, "what it does to them and the past build on values and fears")
        self.assertTrue(all("she is not that brave" in p for p in seen))
        self.assertIn("YOU WROTE THIS BEFORE", seen[1])
        self.assertEqual(write.write_up(talk.state["made"])[1], [])

    def test_the_folder_is_a_whole_person_of_their_own(self):
        made = self.written(2)
        folder = write.make_folder(made, self.folder / "mina")
        for name in write.FILES:
            self.assertTrue((folder / name).exists(), name)
        self.assertTrue((folder / "start").exists() and (folder / "body/nerves").exists())
        self.assertFalse(list((folder / "life").glob("*.db")) if (folder / "life").exists() else [], "nobody else's life comes along")
        everything = "".join((folder / name).read_text(encoding="utf-8") for name in ("character/who.toml", "character/past.toml", "character/voice.toml"))
        self.assertNotIn("Grandad", everything)
        self.assertEqual(write.free_folder("Mina", self.folder).name, "mina-2")

    def test_their_workplace_is_in_town(self):
        made = self.written(1)
        made["basics"]["job"] |= {"place": sheets.ANOTHER, "new_place": "clinic"}
        for m in made["days"]["own"]:
            m["place"] = "clinic"
        files, wrong = write.write_up(made)
        self.assertEqual(wrong, [])
        town = tomllib.loads(files["world/town.toml"])
        self.assertIn("clinic", town["places"])
        self.assertTrue(any(c["place"] == "clinic" for c in town["crossroads"]))
        self.assertEqual(sum(m["place"] == "clinic" for m in town["moments"]), len(made["days"]["own"]) + 2)

    def test_answers_are_made_to_fit(self):
        shape = parts(mood=one_of(["low", "high"]), words=some(text(most=5), 1, 2))
        self.assertEqual(fit(shape, {"mood": "High", "words": ["a"]}), ({"mood": "high", "words": ["a"]}, []))
        value, wrong = fit(shape, {"mood": "so-so", "words": []})
        self.assertIsNone(value)
        self.assertEqual(len(wrong), 2)
        self.assertEqual(llm.read('<think>{no}</think>Here:\n```json\n{"a": 1}\n```'), {"a": 1})

    def test_a_model_on_this_computer(self):
        got = []

        class Model(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.reply({"data": []})

            def do_POST(self):
                got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.reply({"choices": [{"message": {"content": '{"mood": "low"}'}}]})

            def reply(self, what):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(what).encode())

            def log_message(self, *_):
                pass
        with http.server.HTTPServer(("127.0.0.1", 0), Model) as here:
            threading.Thread(target=here.serve_forever, daemon=True).start()
            settings = {"url": f"http://127.0.0.1:{here.server_port}/v1", "timeout": 5, "extra": {"temperature": 0.8}}
            shape = parts(mood=one_of(["low", "high"]))
            self.assertEqual(llm.ask(llm.server(settings), "be brief", "how is she?", shape), {"mood": "low"})
            here.shutdown()
        self.assertEqual(got[0]["response_format"]["json_schema"]["schema"], shape)
        self.assertTrue(got[0]["messages"][1]["content"].startswith("how is she?"))
        self.assertIn('"mood": one of "low" | "high"', got[0]["messages"][1]["content"], "the model can read the form as well")
        with self.assertRaises(llm.NoAnswer), contextlib.redirect_stdout(io.StringIO()):
            llm.server(settings)


if __name__ == "__main__":
    unittest.main()
