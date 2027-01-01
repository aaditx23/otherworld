"""The talk that ends with a person: listen, ask what is missing, write everything down, show it, and put right what is wrong.

Saved after every answer, so it can stop at any moment and go on another day.
"""

import json
import re
from pathlib import Path

from maker.llm import ask
from maker.sheets import CHUNKS, LEADS_TO, SHEETS
from maker.shapes import one_of, parts, some, text
from maker.show import draft, first_look
from maker.write import free_folder, make_folder, write_up

DRAFTS = Path(__file__).parent / "drafts"
MOST_QUESTIONS, FEWEST_QUESTIONS = 12, 5         # small models believe too soon that they know enough
TOPICS = {"you and them": "who they are to the person describing them, and how they met", "name and age": "", "work": "what they do all day", "with people": "how they are with strangers, and with people they love",
          "what shaped them": "moments that made them who they are", "wants": "what they want from life", "fears and lines": "what scares them, and what they would never do", "faults": "what is wrong with them",
          "looks": "what they look like", "clothes": "what they wear, and whether they care", "voice": "how they talk and text, best with an example", "contradiction": "two things that do not seem to fit"}
LEFT_TO_YOU = "(left to you: invent something that fits)"
AGREED = re.compile(r"(yes|y|ok|okay|yep|yeah|good|perfect)[.!]*")
HELP = 'Enter: you leave it to the model. "enough": no more questions. "stop": save, and go on another day.'

SYSTEM = """You help to make a person for a small simulated world. They will live an ordinary life in a small town, day by day, with feelings, memories, a body and a voice of their own.
- They are a person, not an assistant and not a list of features. They do not know that they are simulated.
- What you were told is true. Never change it or soften it, also when it is unflattering.
- Invent what is missing, so that it fits what you were told. Be specific: one odd detail is worth more than three nice words.
- Avoid cliches. A job, an age or a country says little about who someone is.
- Contradictions make a person. Keep them, and do not explain them away.
- If they come from a story, go by what they do there. Never copy lines from it.
- Nothing sexual.
- Write plain, short, everyday words, in the language of the field names. Answer only with the data that is asked for."""


class Stop(Exception):
    """The one who describes them wants to go on later."""


class Talk:
    def __init__(self, path, answer, hear=input, say=print):
        self.path, self.answer, self.hear, self.say = path, answer, hear, say
        self.state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"told": "", "talk": [], "asking": True, "made": {}, "changes": [], "folder": None}

    def save(self):
        self.path.parent.mkdir(exist_ok=True)
        half = self.path.with_suffix(".half")
        half.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), encoding="utf-8")
        half.replace(self.path)

    def listen(self, prompt="> "):
        try:
            said = self.hear(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            raise Stop from None
        if said.lower() == "stop":
            raise Stop
        return said

    # ---- listening

    def describe(self, told=None):
        if not told:
            self.say("Who is it? Tell me everything you know: what they are like, what happened to them, what they look like.\nHowever long or short you want. An empty line when you are done.\n")
            lines = []
            try:
                while line := self.listen():
                    lines.append(line)
            except Stop:                                        # what was typed so far is kept
                self.state["told"] = "\n".join(lines)
                self.save()
                raise
            told = "\n".join(lines)
        if not told.strip():
            raise Stop
        self.state["told"] = told.strip()
        self.save()

    def everything_told(self):
        s = self.state
        said = "\n".join(f"Question: {t['question']}\nAnswer: {t['answer']}" for t in s["talk"])
        changes = "\n".join(f"- {c}" for c in s["changes"])
        return (f"THE DESCRIPTION\n{s['told']}" + (f"\n\nASKED AND ANSWERED\n{said}" if said else "")
                + (f"\n\nPUT RIGHT LATER. This counts more than anything above\n{changes}" if changes else ""))

    # ---- asking

    def ask_more(self):
        """One question at a time, each chosen after the last answer, until nothing important is missing."""
        self.say(f"\nI will ask about what is missing. {HELP}\n")
        while self.state["asking"] and len(self.state["talk"]) < MOST_QUESTIONS:
            question = self.next_question()
            if not question:
                break
            self.say(f"\n{question['question']}")
            said = self.listen()
            if said.lower() == "enough":
                break
            self.state["talk"].append({"topic": question["topic"], "question": question["question"], "answer": said or LEFT_TO_YOU})
            self.save()
        if self.state["asking"] and not any(t["topic"] == "voice" for t in self.state["talk"]):       # nobody can guess how someone writes
            self.say("\nLast one. Write two or three texts the way they would write them to you. Or press Enter.")
            said = self.listen()
            self.state["talk"].append({"topic": "voice", "question": "Texts they might write", "answer": said if said and said.lower() != "enough" else LEFT_TO_YOU})
        self.state["asking"] = False
        self.save()

    def next_question(self):
        asked = [t["topic"] for t in self.state["talk"]]
        left = {t["topic"] for t in self.state["talk"] if t["answer"] == LEFT_TO_YOU}
        open_topics = [t for t in TOPICS if asked.count(t) < 2 and t not in left]
        if not open_topics:
            return None
        early = len(self.state["talk"]) < FEWEST_QUESTIONS
        said_before = {plain(t["question"]) for t in self.state["talk"]}
        shape = parts(understood=text("who this is, in one short sentence", 200),        # one question and no more: someone is waiting, and small models are slow
                      questions=some(parts(topic=one_of(open_topics), question=text("one short question, in plain words, to someone who knows them well", 250), matters=one_of(["a lot", "some", "little"])), int(early), 1,
                                     "only the most important one" + ("" if early else ". Empty if you know enough")))

        def tidy(found):
            again = [q["question"] for q in found["questions"] if plain(q["question"]) in said_before]
            found["questions"] = [q for q in found["questions"] if q["question"] not in again]
            return [f"\"{q}\" was asked before. Ask something else, or nothing" for q in again]
        found = ask(self.answer, SYSTEM, self.everything_told() + "\n\nNOW\nDecide what to ask about them next. Only ask what would change who they are, and what you cannot guess well. The one who answers knows them, and you do not. "
                    "If an answer was surprising, ask on. If two things do not seem to fit, ask whether both are true. Never ask again what was answered or left to you.\nTopics:\n"
                    + "\n".join(f"- {t}: {TOPICS[t]}" for t in open_topics), shape, tidy)
        return next((q for q in found["questions"] if (early or q["matters"] == "a lot") and q["topic"] in open_topics and q["question"]), None)

    # ---- writing it down

    def write_down(self, again=(), only=tuple(SHEETS)):
        """Fill in the sheets that are missing, or the ones to do again."""
        made = self.state["made"]
        before = {name: made.pop(name) for name in again if name in made}
        if before:
            self.state["before"] = self.state.get("before", {}) | before
            self.save()
        before = self.state.get("before", {})
        left = [name for name in SHEETS if name not in made and name in only]
        for n, name in enumerate(left, 1):
            what, shape, tell, tidy = SHEETS[name]
            self.say(f"  {n} of {len(left)}: {what} ...")
            prompt = self.everything_told() + self.so_far(name) + f"\n\nNOW\n{tell(made)}"
            if name in before:
                prompt += f"\n\nYOU WROTE THIS BEFORE. Change only what has to change, and keep the rest\n{json.dumps(before[name], ensure_ascii=False)}"
            made[name] = ask(self.answer, SYSTEM, prompt, shape(made), lambda a, tidy=tidy: tidy(a, made))
            if "made_up" in made[name]:
                made[name]["made_up"] = [what for what in made[name]["made_up"] if not self.was_told(what)]
            self.save()
        self.state.pop("before", None)
        self.save()

    def was_told(self, what):
        """Whether something a model claims to have invented is only a repetition of what it was told."""
        words = {w for w in plain(what).split() if len(w) > 3}
        return bool(words) and words <= set(plain(self.everything_told()).split())

    def so_far(self, name):
        """What was already decided, as short as possible: small models have a short attention."""
        made, lines = self.state["made"], []
        if "basics" in made:
            b = made["basics"]
            lines.append(f"{b['name']}, {b['age']}, {b['pronouns']}. {b['about']} With you: {b['friend']['story']}")
        if "inside" in made and name not in (*CHUNKS, "looks", "pulls"):
            i = made["inside"]
            lines.append(f"Really wants: {i['wants']} But: {i['instead']} Tells themselves: {i['lie']} Who it hurts: {i['hurts']} When someone comes too close: {i['close']}\n"
                         f"Alone: {i['alone']} Something wrong they would do: {i['wrong']} Odd habits: " + " ".join(o["does"] for o in i["odd"]))
        if "nature" in made and not name.startswith("looks"):
            n = made["nature"]
            lines.append(", ".join(f"{t}: {n[t]['level']}" for t in ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")) + ". " + ". ".join(n["contradictions"]))
        if "heart" in made and name not in ("looks", "clothes", "pulls"):
            lines += [f"{kind} {d['name']}: {d['text']}" for kind in ("values", "fears") for d in made["heart"][kind]]
        if "looks" in made and name == "clothes":
            lines.append("; ".join(f"{p}: {made['looks'][p]['looks']}" for p in ("height", "build", "hair", "eyes", "skin")) + f". Cares about looks: {made['looks']['cares']}")
        if "manner" in made and name != "manner":
            lines.append("How they write: " + made["manner"]["manner"] + "\nExamples:\n" + "\n".join(f"- {s}" for s in made["manner"]["samples"]))
        return "\n\nALREADY DECIDED\n" + "\n".join(lines) if lines else ""

    # ---- putting it right

    def look_early(self):
        """Everything else is built on these two, so they are shown before the long work begins."""
        first = ("basics", "inside")
        self.say("\nThank you. First I work out who this is. Then you can tell me whether I understood.\n")
        self.write_down(only=first)
        while not self.state.get("understood"):
            self.say("\n" + first_look(self.state["made"]))
            self.say("\nDid I understand them? Press Enter if I did. Otherwise tell me what is wrong, in your own words.")
            said = self.listen()
            if not said or AGREED.fullmatch(said.lower()):
                self.state["understood"] = True
                self.save()
                return
            self.state["changes"].append(said)
            self.save()
            self.write_down(first, first)

    def put_right(self):
        """Show the draft until nothing is wrong with it any more."""
        while True:
            self.say("\n" + draft(self.state["made"]))
            name = self.state["made"]["basics"]["name"]
            self.say(f"\nIs this {name}? Press Enter if it is. Otherwise tell me what is wrong, in your own words.")
            said = self.listen()
            if not said or AGREED.fullmatch(said.lower()):
                return
            self.state["changes"].append(said)
            self.save()
            self.write_down(self.what_changes(said))

    def what_changes(self, said):
        titles = {name: what for name, (what, *_) in SHEETS.items()}
        found = ask(self.answer, SYSTEM, self.everything_told() + self.so_far("") + f"\n\nNOW\nThis was just said about the draft: \"{said}\"\nWhich parts have to be written again because of it? As few as possible.\n"
                    + "\n".join(f"- {n}: {w}" for n, w in titles.items()), parts(again=some(one_of(SHEETS), 1, 6)))["again"]
        wanted = set(found or ["basics", "nature"])
        for name in SHEETS:                                     # in their order, so that one can lead to the next
            if name in wanted:
                wanted |= set(LEADS_TO.get(name, ()))
        return [name for name in SHEETS if name in wanted]

    # ---- all of it

    def go(self, told=None):
        if not self.state["told"]:
            self.describe(told)
        if self.state["asking"]:
            self.ask_more()
        if any(name not in self.state["made"] for name in SHEETS):
            self.look_early()
            self.say("\nNow I write it all down. This takes a while with a small model.\n")
            self.write_down()
        self.put_right()
        _, wrong = write_up(self.state["made"])
        if wrong:
            self.say("\nThis draft could not live yet:\n" + "\n".join(f"  {w}" for w in wrong))
            raise Stop
        folder = make_folder(self.state["made"], free_folder(self.state["made"]["basics"]["name"]))
        self.state["folder"] = folder.name
        self.save()
        return folder


def plain(question):
    return re.sub(r"\W+", " ", question.lower()).strip()


def unfinished():
    """Talks that were stopped halfway, the last one first."""
    found = []
    for path in DRAFTS.glob("*.json"):
        state = json.loads(path.read_text(encoding="utf-8"))
        if not state["folder"] and state["told"]:
            found.append((path.stat().st_mtime, path, state))
    return [(path, state) for _, path, state in sorted(found, key=lambda f: -f[0])]


def new_draft():
    taken = [int(p.stem) for p in DRAFTS.glob("*.json") if p.stem.isdigit()]
    return DRAFTS / f"{max(taken, default=0) + 1}.json"
