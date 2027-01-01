"""Every command. Try: ./start --help"""

import argparse
import json
import shutil
import sys
from pathlib import Path

from body.diary import store
from body.diary.record import unpack
from body.doctor.health import show_report
from body.doctor.look import how_it_was_taken, show_friend, show_goals, show_heart, show_memories, show_nature, show_past, show_secrets, show_sides, show_texts, who
from body.folder import LIFE, ROOT, read_character, read_world
from body.heart import friendship
from body.heart.nature import add_part
from body.looks import daily
from body.looks.look import show_clothes, show_mirror
from body.looks.own import has_looks, starts
from body.nerves import live
from body.outside.clock import DAY, day_of, show
from body.outside.pretend_friend import STYLES
from body.outside.town import is_raining
from body.senses import phone
from body.vitals.illness import is_ill
from body.voice.brief import show_brief


def new(args):
    character = read_character()
    seed = args.seed or character["name"].lower()       # two people should not share their luck
    store.create(args.save, seed, read_world(args.pretend_you), character).close()
    print(f"{character['name']}'s life has begun, with seed {seed}. Next: ./start run --days 1")


def clone(args):
    """Copy the whole person except their life."""
    target = Path(args.name).expanduser() if Path(args.name).name != args.name else ROOT.parent / args.name
    if target.exists():
        raise FileExistsError(f"{target} already exists")
    shutil.copytree(ROOT, target, ignore=lambda folder, names: {
        n for n in names if n in ("__pycache__", ".git") or Path(folder) == LIFE.parent})
    print(f"Made {target}: the same body, character and world, but nothing lived yet.\n"
          f"1. Change who they are:    {target}/character/\n"
          f"2. Change where they live: {target}/world/\n"
          f"3. Begin their life:       {target}/start new")


def run(args):
    with store.only_runner(args.save):
        db = store.open_world(args.save)
        target = db.execute("SELECT minute FROM world").fetchone()[0] + round(args.days * DAY)
        db.rollback()
        pause = not args.no_pause and "pretend_you" not in live.load(db)[1]
        steps = live.run_until(db, target, pause)
        now = db.execute("SELECT minute FROM world").fetchone()[0]
        print(f"Lived until {show(now)} ({steps} steps saved).")
        if now < target:
            name, them = who(db)
            for text in db.execute("SELECT words FROM text WHERE sender = 'me' AND minute = ?", (now,)):
                print(f"\n  {name}: {text['words']}\n\nAnswer {them['them']} with 'say', or 'run' again to let time go on.")


def mood_word(mood):
    return next(word for limit, word in ((-0.6, "very low"), (-0.2, "low"), (0.2, "ordinary"), (0.6, "good"), (1, "over the moon")) if mood <= limit)


def refresh(args):
    with store.only_runner(args.save):
        db = store.open_world(args.save)
        world, newest = live.load(db)[1], read_world()
        with db:
            db.execute("UPDATE world SET content = ?", (json.dumps({**world, "voice": newest["voice"], "moments": newest["moments"], "crossroads": newest.get("crossroads", [])}),))
            if args.body:
                give_body(db, newest)
    print(f"{who(db)[0]} now has the newest voice and small moments. The past is unchanged.")
    db.close()


def give_body(db, newest):
    """For a life from before people had looks. It was always there: nobody had described it yet."""
    character, now = read_character(), db.execute("SELECT minute FROM world").fetchone()[0]
    profile = json.loads(db.execute("SELECT profile FROM person").fetchone()[0])
    if has_looks(profile):
        raise ValueError("there is a body already, and from here on only life changes it")
    if not has_looks(character):
        raise FileNotFoundError("there is no character/looks.toml to read")
    profile |= {part: character[part] for part in ("looks", "clothes") if part in character}
    world = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
    for name, action in newest["actions"].items():
        if "looks" in action:
            world["actions"][name] = action
        elif name in world["actions"] and "body" in action:
            world["actions"][name]["body"] = action["body"]
    if "work" in world["actions"] and "body" in character.get("job", {}):
        world["actions"]["work"]["body"] = character["job"]["body"]
    world |= {"climate": newest["climate"]} if "climate" in newest else {}
    db.execute("UPDATE world SET content = ?", (json.dumps(world),))
    db.execute("UPDATE person SET profile = ?", (json.dumps(profile),))
    seen = db.execute("SELECT coalesce(max(id), 0) FROM event").fetchone()[0]
    began = db.execute("SELECT max(minute) FROM nature").fetchone()[0]
    for (part, name), level in starts(profile).items():
        add_part(db, part, name, level, began, seen)
    daily.begin(db, profile, now)


def status(args):
    db = store.open_world(args.save)
    profile, state = live.right_now(db)
    doing = state["doing"]
    print(f"{show(state['minute'])}. {profile['name']} "
          + (f"{doing['text']} (until {show(doing['until'])})." if doing else "is deciding what to do."))
    mood = friendship.load(db, live.load(db)[0], state["minute"])
    if mood:
        print("Mood: " + mood_word(mood["mood"]))
    print(f"Money: {state['coins']}")
    for need, level in state["needs"].items():
        print(f"  {need:<8} {'#' * round(level * 20):<20} {level:.0%}")


def log(args):
    db = store.open_world(args.save)
    seed, world, _ = live.load(db)
    last = db.execute("SELECT minute FROM world").fetchone()[0]
    first_day = args.day or day_of(last)
    seen = None
    for e in db.execute(
        "SELECT e.id, e.minute, e.kind, e.text, f.data FROM event e"
        " LEFT JOIN event f ON f.cause_id = e.id AND f.kind = 'finish'"
        " WHERE e.kind != 'finish' AND e.minute >= ? AND e.minute < ? ORDER BY e.id",
        ((first_day - 1) * DAY, (first_day - 1 + args.days) * DAY),
    ):
        if day_of(e["minute"]) != seen:
            seen = day_of(e["minute"])
            ill = ", ill" if is_ill(seed, world, seen) else ""
            print(f"\nDay {seen}, {'rain' if is_raining(seed, seen, world) else 'dry'}{ill}")
        text = e["text"] if e["kind"] == "start" else f"* {e['text']}"
        result = json.loads(e["data"] or "{}").get("result", "")
        if result in ("gets stuck", "spoils a piece", "goes well", "gets a little further", "makes progress"):
            text += f", {result}"
        print(f"  {show(e['minute'])[-5:]}  {text:<55} #{e['id']}")


def why(args):
    db = store.open_world(args.save)
    said = db.execute("SELECT * FROM event WHERE id = ?", (args.event,)).fetchone()
    if said and "because" in json.loads(said["data"]):
        return print(f"{show(said['minute'])}: {said['text']}\nBecause {json.loads(said['data'])['because']}.{how_it_was_taken(db, args.event)}")
    row = db.execute(
        "SELECT e.text, d.* FROM event e LEFT JOIN event c ON c.id = e.cause_id"
        " JOIN decision d ON d.id = coalesce(e.decision_id, c.decision_id) WHERE e.id = ?", (args.event,),
    ).fetchone()
    if not row and said:
        return print(f"{show(said['minute'])}: {said['text']}{how_it_was_taken(db, args.event)}")
    if not row:
        sys.exit(f"There is no event #{args.event}.")
    situation, options = json.loads(row["situation"]), unpack(row["options"])
    print(f"{show(row['minute'])}: {row['text']}")
    if "outfit" in situation:
        day = situation["outfit"]
        print(f"At the time: {day['degrees']} degrees, {'rain' if day['rain'] else 'dry'}, dressing for {'a day off' if day['occasion'] == 'free' else 'going out' if day['occasion'] == 'out' else 'work'}, mood {day['mood']:+.0%}\n")
    elif "friend" in situation:
        print("At the time: " + ", ".join(f"{n} {v:.0%}" for n, v in situation["friend"].items())
              + f", {situation['silence']:.1f} days since you wrote\n")
    elif "inner" in situation:
        print("At the time: " + ", ".join(f"{n} {v:.0%}" for n, v in situation["inner"].items()) + "\n")
    else:
        print("At the time: " + ", ".join(f"{n} {v:.0%}" for n, v in situation["needs"].items())
              + f", {situation['coins']} coins, at {situation['place']}, {'rain' if situation['rain'] else 'dry'}\n")
    for o in sorted((o for o in options if "score" in o), key=lambda o: -o["score"]):
        mark = "->" if o.get("picked", o["option"] == row["chosen"] and "slot" not in o) else "  "
        parts = ", ".join(f"{k} {v:+.0f}" for k, v in o["parts"].items() if round(v))
        print(f"{mark} {o['option']:<16}{o['score']:>7.1f}   {parts}")
    for o in options:
        if "blocked" in o:
            print(f"   {o['option']:<16}      -   not possible: {o['blocked']}")
    print(how_it_was_taken(db, args.event), end="")


def goals(args):
    print(show_goals(store.open_world(args.save)))


def texts(args):
    print(show_texts(store.open_world(args.save), args.day, args.days))


def us(args):
    print(show_friend(store.open_world(args.save)))


def say(args):
    """Write to them, then let time pass until there is an answer, or for three hours at most."""
    with store.only_runner(args.save):
        db = store.open_world(args.save)
        seed, world, _ = live.load(db)
        name = who(db)[0]
        with db:
            now = db.execute("SELECT minute FROM world").fetchone()[0]
            phone.you_say(db, seed, world, live.get_state(db), now, args.words, args.tone, args.plan, args.days)
        mine = db.execute("SELECT max(id) FROM text").fetchone()[0]
        db.rollback()
        for minute in range(now + 1, now + 181):
            live.run_until(db, minute)
            answers = db.execute("SELECT minute, words FROM text WHERE sender = 'me' AND id > ?", (mine,)).fetchall()
            db.rollback()
            if answers:
                return print("\n".join(f"{show(a['minute'])}  {name}: {a['words']}" for a in answers))
        _, state = live.right_now(db)
        asleep = state["doing"] and state["doing"]["option"] in ("sleep", "nap")
        print(f"{show(minute)}  No answer yet. " + (f"{name} is asleep." if asleep else f"{name} has not written back."))


def memories(args):
    print(show_memories(store.open_world(args.save), args.about))


def heart(args):
    print(show_heart(store.open_world(args.save), args.days))


def sides(args):
    print(show_sides(store.open_world(args.save)))


def secrets(args):
    print(show_secrets(store.open_world(args.save)))


def mirror(args):
    print(show_mirror(store.open_world(args.save)))


def clothes(args):
    print(show_clothes(store.open_world(args.save)))


def nature(args):
    print(show_nature(store.open_world(args.save)))


def past(args):
    print(show_past(store.open_world(args.save)))


def brief(args):
    print(show_brief(store.open_world(args.save), args.about))


def report(args):
    print(show_report(store.open_world(args.save)))


def main():
    for out in (sys.stdout, sys.stderr):
        out.reconfigure(encoding="utf-8")       # Windows may pick one without emoji
    parser = argparse.ArgumentParser(prog="./start", description=f"{read_character()['name']}: a person in a folder.")
    parser.add_argument("--save", default=str(LIFE), help="use another life file, for trials")
    commands = parser.add_subparsers(required=True)

    def command(function, text):
        sub = commands.add_parser(function.__name__, help=text)
        sub.set_defaults(function=function)
        return sub

    sub = command(new, "begin a life")
    sub.add_argument("--seed", help="another seed is another life (default: their name)")
    sub.add_argument("--pretend-you", choices=sorted(STYLES), help="let a pretend friend answer, for trials")
    command(clone, "copy this person into a new folder, without their life").add_argument("name", help="the new folder, next to this one")
    sub = command(run, "live for some days, pausing at every text")
    sub.add_argument("--days", type=float, default=1)
    sub.add_argument("--no-pause", action="store_true", help="do not stop at texts")
    command(refresh, "bring edits of voice.toml and the small moments into this life").add_argument(
        "--body", action="store_true", help="for an older life: also the body and clothes in looks.toml and clothes.toml")
    command(status, "what is happening now")
    sub = command(log, "what happened, by day")
    sub.add_argument("--day", type=int, help="first day to show (default: today)")
    sub.add_argument("--days", type=int, default=1, help="how many days to show")
    command(why, "why something was chosen").add_argument("event", type=int, help="the number after # in the log")
    command(goals, "wants, goals and how they turned out")
    sub = command(texts, "the texts between you")
    sub.add_argument("--day", type=int, help="first day to show (default: the last week)")
    sub.add_argument("--days", type=int, default=7, help="how many days to show")
    command(us, "how they feel about you, and why")
    sub = command(say, "write to them")
    sub.add_argument("words")
    sub.add_argument("--tone", default="warm", choices=["warm", "flat", "sorry", "hard_time", "good_news", "ask"],
                     help="how you mean it (ask: how are they really?); free text cannot be understood yet")
    sub.add_argument("--plan", help="something coming up for you, such as 'the interview'; they will ask about it")
    sub.add_argument("--in", dest="days", type=int, default=1, help="in how many days it happens")
    command(memories, "what they remember and have learned").add_argument("about", nargs="?", default="", help="see what this brings back")
    sub = command(heart, "what they feel now, and what went on inside lately")
    sub.add_argument("--days", type=int, default=7, help="how many days to show")
    command(sides, "their good and bad sides, what brought them out, and how they moved")
    command(secrets, "what they are keeping to themselves, and who knows")
    command(mirror, "what they see when they stand in front of a mirror now")
    command(clothes, "what they wear, what they own, and what they like")
    command(nature, "who they are by now, how that changed, and why")
    command(past, "what happened before this life began, and what it left behind")
    command(brief, "what a language model would be given to speak as them").add_argument("about", nargs="?", default="")
    command(report, "how healthy this life looks")
    args = parser.parse_args()
    try:
        args.function(args)
    except (FileExistsError, FileNotFoundError, RuntimeError, ValueError) as problem:
        sys.exit(str(problem))
