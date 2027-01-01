"""From filled-in sheets to a folder someone can live in. Here words become numbers, and nothing is invented."""

import json
import re
import shutil
import tomllib

from maker.sheets import ANOTHER, CHUNKS, CONFESS, LEVELS, LIKING, LINES, STRENGTH, TOLD, WEIGHT, slug, whole_heart
from maker.town import CLOTHES, HAPPENINGS, HEART, HOME, MODEL, PARTS, SAD, TOWN, WORKPLACE, problems

MARK = {"said": "you said this", "follows": "follows from what you said", "made up": "made up"}
EFFORT = {"sits": 0.1, "on their feet": 0.4, "hard physical work": 0.8}
DIRT = {"clean": 0, "a bit dirty": 0.03, "dirty": 0.08}
ROUGH = {"soft": 0.1, "ordinary": 0.3, "rough": 0.75}
WORN = {"new": 0.05, "used": 0.3, "old": 0.55, "nearly worn through": 0.85}
assert set(HAPPENINGS) >= set(SAD)


def value(v):
    """One value, as it is written in a toml file."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False).replace("\x7f", "")
    if isinstance(v, list):
        return "[" + ", ".join(map(value, v)) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{key(k)} = {value(x)}" for k, x in v.items()) + " }" if v else "{}"
    return repr(round(v, 5) if isinstance(v, float) else v)


def key(name):
    return name if re.fullmatch(r"[A-Za-z0-9_-]+", name) else value(name)


def table(heading, things, notes=None, many=False):
    """A [heading] with its lines. notes: a remark behind some of them."""
    lines = [f"[[{heading}]]" if many else f"[{heading}]"] if heading else []
    for name, v in things.items():
        note = " ".join(((notes or {}).get(name) or "").split())
        lines.append(f"{key(name)} = {value(v)}" + (f"{' ' * max(1, 34 - len(key(name)) - len(value(v)))}# {note}" if note else ""))
    return "\n".join(lines) + "\n"


def who_file(made):
    b, n, h = made["basics"], made["nature"], whole_heart(made)
    they = b["pronouns"]
    pronouns = {"she": ("her", "her", "has"), "he": ("him", "his", "has"), "they": ("them", "their", "have")}[they]
    job, rough = b["job"], ROUGH[b["job"]["hands"]]
    body = {"effort": EFFORT[job["effort"]], "dirt": DIRT[job["dirty"]], "rough": 0.02 if rough > 0.5 else 0.005}
    if job["effort"] != "sits":
        body["risks"] = [{"mark": "cut" if job["hands"] == "rough" else "bruise", "part": "hands", "chance": 0.0008, "how": "it happened at work"}]
    traits = {t: LEVELS[n[t]["level"]] for t in ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")}
    f = b["friend"]
    out = ["# Who they are when their life begins. Read once, at birth: from then on, life itself moves everything here.\n"
           "# Made from a description. What each line means is explained in alice/character/who.toml\n",
           table(None, {"name": b["name"], "age": b["age"], "about": b["about"], "pronouns": dict(zip(("they", "them", "their", "have"), (they, *pronouns))),
                        "coins": {"broke": 15, "gets by": 60, "comfortable": 160}[b["money"]]}),
           table("job", {"text": job["text"], "place": where(made), "pay_per_hour": 1, "skill_pay": {"math": 0.05}, "body": body}),
           table("traits", traits, {t: n[t]["why"] for t in traits})]
    if n["when_close"]:
        out.append("# With the few people who are close\n" + table("traits_when_close", {c["trait"]: LEVELS[c["level"]] for c in n["when_close"]}))
    for part in ("values", "fears"):
        for d in h[part]:
            deep = {"text": d["text"], "strength": STRENGTH[d["strength"]], **{k: d[k] for k in ("towards", "away", "never", "touched_by", "eased_by", "reminded_by") if d[k]}}
            out.append(table(f"{part}.{d['name']}", deep, {"text": MARK[d["source"]]}))
    out += [table("in_words", {"contradictions": n["contradictions"], "habits": [o["does"] for o in made["inside"]["odd"]], "opinions": n["opinions"]}), table("likes", {k: LIKING[v] for k, v in n["likes"].items() if LIKING[v]}),
            table("wants", {k: LEVELS[v] for k, v in n["wants"].items()}), table("knows", {k: {"hardly": 0.12, "a bit": 0.3, "well": 0.55}[v] for k, v in n["knows"].items()}),
            table("friend", {"story": f["story"], **{k: LEVELS[f[k]] for k in ("closeness", "trust", "forgiving", "teasing")}})]
    return "\n".join(out)


def where(made):
    job = made["basics"]["job"]
    return job["new_place"] if job["place"] == ANOTHER else job["place"]


def past_file(made):
    out = ["# What made them who they are, before their life begins. Read once, at birth.\n"]
    out += [table(f"people.{key(p['name'])}", {"who": p["who"]}) for p in made["past"]["people"]]
    deep = {d["name"] for d in made["heart"]["values"] + made["heart"]["fears"]}
    for m in sorted(made["past"]["memories"], key=lambda m: m["age"]):
        told = {"known": True} if not TOLD[m["told_to"]] else {"trust_needed": TOLD[m["told_to"]]}
        out.append(table("memories", {"age": min(m["age"], made["basics"]["age"]), "what": m["what"], "words": m["words"], "importance": WEIGHT[m["matters"]], "good": m["good"], "with": m["people"],
                                      "about": m["about"], "left": [name for name in m["left"] if name in deep], **told}, {"what": MARK[m["source"]]}, many=True))
    return "\n".join(out)


def heart_file(made):
    h, out = whole_heart(made), ["# What is different about how they feel. Everyone shares the base in body/heart/base.\n"]
    for f in h["feelings"]:
        kind, own = HEART["feelings"][f["feeling"]], {}
        if f["comes"] != "as usual":
            own["readiness"] = round(kind.get("readiness", 1) * (1.4 if f["comes"] == "easily" else 0.5), 2)
        if f["stays"] != "as usual":
            own["lasts"] = round(kind["lasts"] * (1.7 if f["stays"] == "long" else 0.5), 2)
        if own:
            out.append((f"feelings.{f['feeling']}", own))
    out += [(f"sides.{s['side']}", {"level": LEVELS[s["level"]]}) for s in h["sides"]]
    out += [(f"showing.{w['way']}", {"usual": round(HEART["showing"][w["way"]].get("usual", 0) + (0.6 if w["how_often"] == "often" else -1.2), 2)}) for w in h["showing"]]
    tables = dict(out[1:])                                   # said twice: the last one counts
    return "\n".join([out[0], *(table(name, own) for name, own in tables.items())])


def looks_file(made):
    a = made["looks"]
    out = ["# What they look like, from head to toe. Read once, at birth: after that, living changes it.\n",
           table(None, {"at_ease": LEVELS[a["at_ease"]], "cares": LEVELS[a["cares"]], "tones": list(dict.fromkeys(a["tones"]))})]
    for name in PARTS:
        part = {"looks": a[name]["looks"] or "ordinary"}
        if LIKING[a[name]["likes"]]:
            part["likes"] = LIKING[a[name]["likes"]]
        if a[name]["thinks"]:
            part["thinks"] = a[name]["thinks"]
        part |= {"hair": {"length": a["hair_cm"], "likes_length": a["hair_cm"]}, "hands": {"rough": ROUGH[made["basics"]["job"]["hands"]]},
                 "chin": {"shaves": True} if a["shaves"] and not a["beard"] else {}}.get(name, {})
        out.append(table(f"parts.{name}", part))
    if a["beard"]:
        long = max(1, a["beard_cm"])
        out.append(table("parts.beard", {"called": "beard", "seen": 0.6, "looks": a["beard"], "length": long, "likes_length": long}))
    out += [table("marks", {"part": m["part"], "what": m["what"], "story": m["story"]}, {"what": MARK[m["source"]]}, many=True) for m in a["marks"]]
    return "\n".join(out)


def clothes_file(made):
    a, out = made["clothes"], ["# What they like to wear, and what hangs in the wardrobe when their life begins. Read once, at birth.\n"]
    out += [table(group, {t["name"]: LIKING[t["likes"]] for t in a[group]}) for group in ("colours", "styles", "kinds") if a[group]]
    for p in a["owns"]:
        piece = {"what": p["what"], "kind": p["kind"], "colour": p["colour"], "styles": list(dict.fromkeys(p["styles"])) or CLOTHES["kinds"][p["kind"]].get("styles", [])}
        piece |= ({"fond": LIKING[p["likes"]]} if LIKING[p["likes"]] else {}) | {"worn": WORN[p["worn"]]} | ({"story": p["story"]} if p["story"] else {})
        out.append(table("owns", piece, many=True))
    return "\n".join(out)


def voice_file(made):
    texts = {n: made[chunk][n] for chunk, (part, names) in CHUNKS.items() if part for n in names}
    single = {part: {n: (made["voice_life"] | made["voice_learned"])[f"{part}_{n}"] for n in LINES[part]} for part in ("news", "looks", "memories", "lessons")}
    days, confess = made["days"], made["confess"]
    moments = {m["text"]: days["told"][f"m{n}"] for n, m in enumerate(TOWN["moments"], 1)} | {m["text"]: m["words"] for m in days["own"]}
    return "\n".join([
        "# How they put things. Change it at any time, then run \"./start refresh\". {gaps} are filled with things that really happened.\n"
        "# What each name means is in maker/lines.toml\n#\n# How they write: " + " ".join(made["manner"]["manner"].split()) + "\n",
        table("texts", texts), table("ago", {"month": "a month", "year": "a year"}), table("news", single["news"]),
        table("moments", {k: v for k, v in moments.items() if v}), table("looks", single["looks"]),
        table("confess", {what: confess[f"c{n}"] for n, (what, _) in enumerate(CONFESS, 1) if confess[f"c{n}"]}),
        table("memories", single["memories"]), table("lessons", single["lessons"])])


def town_file(made):
    """The same town, with their workplace and the small things that happen only to them."""
    town, place = (MODEL / "world/town.toml").read_text(encoding="utf-8"), where(made)
    if made["basics"]["job"]["place"] == ANOTHER:
        town = town.replace("\nhome ", f"\n{place} = {{ x = 4, y = 6, hours = [7, 18] }}\nhome ", 1)
    if place != "workshop":
        for text in WORKPLACE:                                     # these belong to a job, wherever it is
            town = re.sub(r'place = "workshop"\ntext = ' + re.escape(value(text)), lambda _: f'place = "{place}"\ntext = {value(text)}', town)
    own = [table("moments", {"place": m["place"], "text": m["text"], "kind": m["kind"], "weight": 0.5 if m["size"] == "big" else 0.3, "good": m["kind"] not in SAD}, many=True) for m in made["days"]["own"]]
    return town.replace("[[moments]]", "\n".join(own) + "\n[[moments]]", 1) if own else town


FILES = {"character/who.toml": who_file, "character/past.toml": past_file, "character/heart.toml": heart_file, "character/looks.toml": looks_file,
         "character/clothes.toml": clothes_file, "character/voice.toml": voice_file, "world/town.toml": town_file}


def write_up(made):
    """Every file as text, and what the check before birth says about them."""
    files = {name: write(made) for name, write in FILES.items()}
    read = {name: tomllib.loads(text) for name, text in files.items()}
    character = read["character/who.toml"] | {part: read[f"character/{part}.toml"] for part in ("past", "heart", "looks", "clothes")}
    return files, problems({**read["world/town.toml"], "voice": read["character/voice.toml"]}, character)


def free_folder(name, home=HOME):
    short = re.sub(r"[^a-z0-9]+", "-", slug(name) or "someone")
    return next(home / n for n in (short, *(f"{short}-{i}" for i in range(2, 999))) if not (home / n).exists())


def make_folder(made, folder):
    """A new person next to the others. All at once: when something goes wrong, nothing is left behind."""
    files, wrong = write_up(made)
    if wrong:
        raise ValueError("; ".join(wrong))
    half = folder.with_name(f".{folder.name}.half")
    shutil.rmtree(half, ignore_errors=True)
    shutil.copytree(MODEL, half, ignore=lambda inside, names: {n for n in names if n in ("__pycache__", ".git", "character") or inside == str(MODEL / "life")})
    for name, text in files.items():
        (half / name).parent.mkdir(exist_ok=True)
        (half / name).write_text(text, encoding="utf-8", newline="\n")
    half.rename(folder)
    return folder
