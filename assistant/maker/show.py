"""The draft, for someone to read: who this is, and what was invented."""

from textwrap import fill

from maker.sheets import SHEETS, whole_heart

MARK = {"said": "", "follows": " (follows from what you said)", "made up": " (made up)"}


def underneath(made):
    i = made["inside"]
    return [f"  Really wants: {i['wants']}", f"  But: {i['instead']}", f"  Tells themselves: {i['lie']}", f"  Who it hurts: {i['hurts']}", f"  When someone comes too close: {i['close']}",
            f"  An evening alone: {i['alone']}", f"  Something wrong they would do: {i['wrong']}"] + [f"  {o['does']} ({o['because']})" for o in i["odd"]]


def first_look(made):
    """Short enough to read at once, and early enough to change everything."""
    b = made["basics"]
    return tidy_lines([f"{b['name'].upper()}, {b['age']}", b["about"], f"You: {b['friend']['story']}", "", "Underneath. I worked this out myself", *underneath(made)])


def draft(made):
    b, n, h, past, a, c = (made[name] for name in ("basics", "nature", "heart", "past", "looks", "clothes"))
    h = whole_heart(made)
    out = [f"{b['name'].upper()}, {b['age']}", b["about"], f"Work: {b['job']['text']}. Money: {b['money']}", f"You: {b['friend']['story']}", "", "What they are like"]
    out += [f"  {t}: {n[t]['level']}. {n[t]['why']}" for t in ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")]
    out += [f"  {line}" for line in n["contradictions"]]
    out += ["", "Underneath (made up)", *underneath(made)]
    out += ["", "Good and bad sides", "  " + ", ".join(f"{s['side']} {s['level']}" for s in h["sides"])]
    for part, title in (("values", "Holds on to"), ("fears", "Is afraid")):
        out += ["", title] + [f"  {d['text']}. {d['strength']}{MARK[d['source']]}" + (f". Never: {', '.join(d['never']).replace('_', ' ')}" if d["never"] else "") for d in h[part]]
    out += ["", "What made them"] + [f"  {m['age']}: {m['what']}{MARK[m['source']]}\n     \"{m['words']}\"" for m in sorted(past["memories"], key=lambda m: m["age"])]
    feels = {word: word if b["pronouns"] != "they" else word[:-1] for word in ("hates", "dislikes", "likes", "loves")}
    seen = [name for name in ("height", "build", "skin", "face", "hair", "eyes", "nose", "mouth", "hands") if a[name]["looks"]]
    out += ["", "In the mirror"] + [f"  {name}: {a[name]['looks']}" + (f". {b['pronouns'].capitalize()} {feels[a[name]['likes']]} {'them' if name in ('eyes', 'hands') else 'it'}" if a[name]["likes"] in feels else "") for name in seen]
    out += [f"  beard: {a['beard']}"] if a["beard"] else []
    out += [f"  {m['part']}: {m['what']}, {m['story']}{MARK[m['source']]}" for m in a["marks"]]
    out += ["", "In the wardrobe", "  " + ", ".join(p["what"] for p in c["owns"])] + [f"  {p['what']}: {p['story']}" for p in c["owns"] if p["story"]]
    out += ["", "How they write", f"  {made['manner']['manner']}"] + [f"  \"{s}\"" for s in made["manner"]["samples"]]
    invented = [f"{what}" for name in SHEETS for what in made[name].get("made_up", [])]
    out += ["", "I made this up, so look at it twice"] + ([f"  - {what}" for what in invented] or ["  nothing that matters"])
    return tidy_lines(out)


def tidy_lines(out):
    return "\n".join(fill(line, 110, subsequent_indent="     ", break_long_words=False) if line else "" for block in out for line in block.split("\n"))
