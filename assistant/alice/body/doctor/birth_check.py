"""Before a life begins: is this character complete, and do they fit this world?"""

from body.heart.makeup import PARTS, base, makeup
from body.heart.nature import DEEP, MARKS
from body.looks.check import looks_problems, wearable

TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")
TEXTING = ("share", "follow_up", "miss", "worry", "tease", "plan", "remember", "apology", "confide", "own_up")
ALWAYS = ("sleep", "eat_at_home", "sit")      # nobody can live without these
FRIENDSHIP = ("story", "closeness", "trust", "forgiving", "teasing")
WORDS = {
    "texts": """share_big share_good share_bad share_guarded catch_up share_also open_up follow_up follow_up_small follow_up_sad
        follow_up_told miss miss_guarded tease worry worry_silent remember remember_missed remember_date plan recall
        answer_warm answer_plan answer_gentle answer_thaw answer_flat answer_sorry_quick answer_sorry_slow
        answer_hard_time answer_good_news answer_glad answer_guarded snap apology tell_low tell_cross tell_hurt tell_fond tell_ugly hide_fond slip own_up own_up_late
        answer_asked answer_understood answer_judged bye""",
    "ago": "month year",
    "news": "decided finished gave_up on_hold teacher learned ill",
    "memories": "you_said ignored brushed_off sorry came_back understood judged",
    "lessons": """answers_fast answers_same_day answers_slowly there_for_me not_there sometimes_there few_words
        gets_my_jokes says_sorry managed_after_all wanting_not_enough harder_than_it_looks good_at_making confidant""",
}


def problems(world, character):
    """Everything that would trip a life up later, in plain words. An empty list means all is well."""
    found = [f"who.toml has no {name}" for name in ("name", "about", "coins", "traits", "likes") if name not in character]
    found += [f"who.toml has no trait called {name}" for name in TRAITS if name not in character.get("traits", {})]
    if "goals" in world:
        found += [f"who.toml does not say how much {name} matters, under [wants]" for name in world["wants"] if name not in character.get("wants", {})]
    if "friend" in character:
        found += [f"who.toml has no {name} under [friend]" for name in FRIENDSHIP if name not in character["friend"]]
    found += [f"who.toml knows {name}, who does not live in this world" for name in character.get("knows", {}) if name not in world["people"]]
    place = character.get("job", {}).get("place")
    if place and place not in world["places"]:
        found.append(f"the job is at the {place}, which is not in this world")
    found += [f"voice.toml has nothing for {name} under [{part}]" for part, names in WORDS.items() for name in names.split()
              if not world["voice"].get(part, {}).get(name)]
    return found + deep_problems(world, character) + past_problems(world, character) + heart_problems(world, character) + looks_problems(world, character)


def deep_problems(world, character):
    """Values and fears only work if what they name exists."""
    found, choices = [], {*makeup(character)["sides"], *makeup(character)["showing"], *world["actions"], *world.get("goals", {}), *TEXTING, *wearable(character)}
    for part in DEEP:
        for name, deep in character.get(part, {}).items():
            where = f"who.toml, {name} under [{part}]"
            found += [f"{where}: has no {key}" for key in ("text", "strength") if key not in deep]
            for key in ("towards", "away", "never"):
                found += [f"{where}: there is no choice called {c}" for c in deep.get(key, []) if c not in choices and c.split(":")[0] not in choices]
            found += [f"{where}: nobody can live without {c}" for c in deep.get("never", []) if c in ALWAYS]
            for key in ("touched_by", "eased_by"):
                found += [f"{where}: {m} is not one of {', '.join(MARKS)}" for m in deep.get(key, []) if m not in MARKS]
    return found


def past_problems(world, character):
    past = character.get("past", {})
    memories, people = past.get("memories", []), {"you", *past.get("people", {}), *world["people"]}
    if not memories:
        return []
    if "age" not in character:
        return ["who.toml has no age, which the memories in past.toml need"]
    found, deep = [], {name for part in DEEP for name in character.get(part, {})}
    for m in memories:
        where = f"past.toml, the memory \"{str(m.get('what', 'without a what'))[:50]}\""
        missing = [key for key in ("age", "what", "words", "importance", "good") if key not in m]
        found += [f"{where}: has no {key}" for key in missing]
        if "age" not in missing and m["age"] > character["age"]:
            found.append(f"{where}: happens after this life begins")
        found += [f"{where}: {who} is not in past.toml or this world" for who in m.get("with", []) if who not in people]
        found += [f"{where}: left {name}, which is no value or fear in who.toml" for name in m.get("left", []) if name not in deep]
    return found


STATES = ("trust", "closeness", "confidence", "tired", "hungry", "needs_company", "needs_fun", "hiding")
SAYS = ("low", "cross", "hurt", "fond", "ugly")
MOVES = ("effort", "people", "them", "outside", "comfort", "new", "reach_out", "play")


def heart_problems(world, character):
    """heart.toml may change or add anything, as long as everything it names exists."""
    own = character.get("heart", {})
    found = [f"heart.toml: there is no part called {part}, only {', '.join(PARTS)}" for part in own if part not in PARTS]
    whole = makeup(character)
    feelings = set(whole["feelings"])
    felt = {*base()["feelings"], *own.get("feelings", {})}         # a feeling taken away may still be named
    sides = set(whole["sides"])
    known = {*felt, *sides, *(f"by_{side}" for side in {*sides, *base()["sides"]}), *TRAITS, *STATES, *(name for part in DEEP for name in character.get(part, {}))}
    for name in own.get("feelings", {}):
        if name in feelings:
            kind, where = whole["feelings"][name], f"heart.toml, the feeling {name}"
            found += [f"{where}: has no {key}" for key in ("pleasant", "lasts") if key not in kind]
            found += [f"{where}: lasts must be more than 0" for _ in [0] if kind.get("lasts", 1) <= 0]
            found += [f"{where}: {t} is not a trait" for t in kind.get("leans", {}) if t not in TRAITS]
            found += [f"{where}: moves {m}, which is not one of {', '.join(MOVES)}" for m in kind.get("moves", {}) if m not in MOVES]
            found += [f"{where}: says must be one of {', '.join(SAYS)}" for _ in [0] if kind.get("says", "low") not in SAYS]
    for what, ways in own.get("meanings", {}).items():
        for name in ways:
            meaning, where = whole["meanings"][what][name], f"heart.toml, the meaning {what}.{name}"
            found += [f"{where}: has no text"] if "text" not in meaning and not meaning.get("off") else []
            found += [f"{where}: there is no feeling called {f}" for f in meaning.get("feels", {}) if f not in felt]
            found += [f"{where}: leans on {n}, which does not exist" for n in meaning.get("leans", {}) if n not in known]
    for name in own.get("stirs", {}):
        link, where = whole["stirs"].get(name), f"heart.toml, {name} under [stirs]"
        if link:
            found += [f"{where}: has no {key}" for key in ("from", "to", "chance", "share", "text") if key not in link]
            found += [f"{where}: there is no feeling called {f}" for f in [*link.get("from", []), link.get("to")] if f and f not in felt]
            found += [f"{where}: leans on {n}, which does not exist" for n in link.get("leans", {}) if n not in known]
    for name in own.get("sides", {}):
        side, where = whole["sides"].get(name), f"heart.toml, {name} under [sides]"
        if side:
            found += [f"{where}: has no {key}" for key in ("good", "text") if key not in side]
            found += [f"{where}: level must be between 0 and 1" for _ in [0] if not 0 <= side.get("level", 0.5) <= 1]
            found += [f"{where}: {t} is not a trait" for t in side.get("from", {}) if t not in TRAITS]
            found += [f"{where}: moves {m}, which is not one of {', '.join(MOVES)}" for m in side.get("moves", {}) if m not in MOVES]
            found += [f"{where}: grows with {m}, which is not one of {', '.join(MARKS)}" for m in side.get("grows", {}) if m not in MARKS]
    for name, way in whole["showing"].items():
        where = f"heart.toml, {name} under [showing]"
        found += [f"{where}: has no {key}" for key in ("text", "shows") if key not in way]
        found += [f"{where}: leans on {n}, which does not exist" for n in way.get("leans", {}) if n not in {*known, *base()["sides"], "private", "about_them", "asked", *(f"of_{f}" for f in felt)}]
        found += [f"voice.toml has nothing for {name} under [texts]" for _ in [0] if name != "say_it" and not world["voice"].get("texts", {}).get(name)]
    for one in world.get("crossroads", []):
        where = f"town.toml, the crossroad \"{one['text'][:50]}\""
        found += [f"{where}: {one['place']} is not in this world"] if one["place"] not in world["places"] else []
        for name, way in one["ways"].items():
            found += [f"{where}: {name} acts on {way['acts_on']}, which is no side"] if way["acts_on"] not in {*base()["sides"], *sides} else []
            found += [f"{where}: {name} leans on {n}, which does not exist" for n in way.get("leans", {}) if n not in {*known, *base()["sides"]}]
    kinds = {m["kind"] for m in world.get("moments", []) if "kind" in m}
    return found + [f"town.toml has a moment of the kind {kind}, which means nothing" for kind in sorted(kinds - set(whole["meanings"]))]
