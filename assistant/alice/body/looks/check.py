"""Before a life begins: is this body complete, and do the clothes make sense?"""

from body.heart.makeup import makeup
from body.heart.nature import DEEP
from body.looks.own import TASTES, body_of, has_looks, things

TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")
STATES = ("trust", "closeness", "confidence", "tired", "hungry", "needs_company", "needs_fun", "ill", "work", "evening", "rain", "cares", "unwashed_hair")
SLOTS = ("top", "bottom", "whole", "layer", "feet", "extra", "night")
SIGNS = ("tired", "ill", "cried", "dirty", "sun", "thinner", "softer", "stronger", "rough_hands", "long_hair", "unwashed_hair", "stubble")


def wearable(character):
    """What values and fears can pull towards: colours, styles and kinds of clothes."""
    if not has_looks(character):
        return set()
    return {*things(character, "styles"), *(f"colour:{c}" for c in things(character, "colours")), *(f"kind:{k}" for k in things(character, "kinds"))}


def looks_problems(world, character):
    if not has_looks(character):
        return ["clothes.toml needs a looks.toml next to it"] if character.get("clothes") else []
    parts, found = body_of(character), []
    for name, part in parts.items():
        where = f"looks.toml, {name} under [parts]"
        found += [f"{where}: does not say how it looks"] if not part.get("looks") else []
        found += [f"{where}: has no called"] if "called" not in part else []
        found += [f"{where}: likes must be between -1 and 1"] if not -1 <= part.get("likes", 0) <= 1 else []
    found += [f"looks.toml, parts.hair: has no length, in centimetres"] if "hair" in parts and "length" not in parts["hair"] else []
    found += [f"looks.toml: {key} must be between 0 and 1" for key in ("at_ease", "cares") if not 0 <= character["looks"].get(key, 0.5) <= 1]
    found += [f"looks.toml, the mark \"{m.get('what', 'without a what')}\": there is no part called {m.get('part')}" for m in character["looks"].get("marks", []) if m.get("part") not in parts or "what" not in m]
    found += [f"looks.toml, {name} under [changes]: {key} {change.get(key)} does not exist" for name, change in things(character, "changes").items()
              for key, known in (("part", parts), ("when", SIGNS)) if change.get(key) not in known and name in character["looks"].get("changes", {})]
    return found + clothes_problems(world, character) + world_problems(world, character, parts)


def clothes_problems(world, character):
    found, clothes = [], character.get("clothes", {})
    kinds, colours, styles = (things(character, t) for t in ("kinds", "colours", "styles"))
    whole = makeup(character)
    known = {*whole["feelings"], *whole["sides"], *TRAITS, *STATES, *(name for part in DEEP for name in character.get(part, {}))}
    for group in TASTES:
        for name, own in clothes.get(group, {}).items():
            where = f"clothes.toml, {name} under [{group}]"
            if not isinstance(own, dict):
                found += [f"{where}: there is no such thing. Give it a section of its own to add it"] if name not in things({}, group) else []
                found += [f"{where}: must be between -1 and 1"] if not -1 <= own <= 1 else []
            elif not own.get("off"):
                thing = things(character, group)[name]
                found += [f"{where}: leans on {n}, which does not exist" for n in thing.get("leans", {}) if n not in known]
                if group == "kinds":
                    found += [f"{where}: has no {key}" for key in ("called", "slot", "price", "lasts", "wears") if key not in thing]
                    found += [f"{where}: {thing.get('slot')} is not one of {', '.join(SLOTS)}"] if thing.get("slot") not in SLOTS else []
    slots = []
    for c in clothes.get("owns", []):
        where = f"clothes.toml, \"{c.get('what', 'something without a what')}\" under [[owns]]"
        found += [f"{where}: has no {key}" for key in ("what", "kind", "colour") if key not in c]
        found += [f"{where}: there is no {word} called {c[word]}" for word, there in (("kind", kinds), ("colour", colours)) if word in c and c[word] not in there]
        found += [f"{where}: there is no style called {s}" for s in c.get("styles", []) if s not in styles]
        slots.append(kinds.get(c.get("kind"), {}).get("slot"))
    if not ("whole" in slots or ("top" in slots and "bottom" in slots)) or "feet" not in slots:
        found.append("clothes.toml: nobody can leave the house without a top and a bottom, and something on their feet")
    return found


def world_problems(world, character, parts):
    """What the town does to a body has to be something that can happen to one."""
    marks, found = things(character, "injuries"), []
    happenings = [(f"the action {name}", risk) for name, a in world["actions"].items() for risk in a.get("body", {}).get("risks", [])]
    happenings += [("the job", risk) for risk in character.get("job", {}).get("body", {}).get("risks", [])]
    happenings += [(f"the moment \"{m['text'][:40]}\"", m["body"]) for m in world.get("moments", []) if "mark" in m.get("body", {})]
    for where, h in happenings:
        found += [f"town.toml, {where}: there is no mark called {h['mark']}"] if h["mark"] not in marks else []
        found += [f"town.toml, {where}: there is no part of the body called {h['part']}"] if h["part"] not in parts else []
    return found
