"""./create   makes a new person by talking about them."""

import argparse
import sys
import tempfile
from pathlib import Path

from maker import llm
from maker.talk import Stop, Talk, new_draft, unfinished


def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="./create", description="Describe someone, answer a few questions, and they can begin to live.")
    parser.add_argument("--from", dest="file", help="a text file with the description, instead of typing it")
    parser.add_argument("--llm", choices=("server", "claude"), help="which model helps: one on this computer, or Claude. Otherwise as in maker/llm.toml")
    parser.add_argument("--new", action="store_true", help="begin someone new, even if another talk is unfinished")
    args = parser.parse_args()
    path, told = new_draft(), Path(args.file).read_text(encoding="utf-8") if args.file else None
    try:
        waiting = [] if args.new or told else unfinished()
        if waiting:
            known = waiting[0][1]
            who = known["made"].get("basics", {}).get("name") or f"\"{known['told'][:60]}...\""
            if not input(f"Go on with {who}? Press Enter, or type n for someone new. ").strip().lower().startswith("n"):
                path = waiting[0][0]
        talk = Talk(path, llm.choose(args.llm))
        if args.llm == "claude":
            print("What you write here is sent to Anthropic, under your own account.\n")
        folder = talk.go(told)
    except (Stop, KeyboardInterrupt, EOFError):
        sys.exit("\nStopped. Everything so far is saved: run ./create again to go on." if path.exists() else "\nStopped.")
    except (llm.NoAnswer, OSError, ValueError) as problem:
        sys.exit(f"\n{problem}" + ("\nEverything so far is saved: run ./create again to go on." if path.exists() else ""))
    trial = Path(tempfile.gettempdir()) / f"{folder.name}-trial.db"
    start = folder / ("start.cmd" if sys.platform == "win32" else "start")
    print(f"\n{talk.state['made']['basics']['name']} is ready, in {folder}\nTheir files can still be changed by hand until their life begins.\n\n"
          f"Try them out first, in a life that does not count:\n  {start} --save {trial} new --pretend-you attentive\n  {start} --save {trial} run --days 30 --no-pause\n"
          f"Begin their real life:\n  {start} new")


if __name__ == "__main__":
    main()
