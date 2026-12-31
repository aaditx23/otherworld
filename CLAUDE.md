# Working rules

This project is worked on from two computers. Everything a new session needs is in this repository, so keep it that way:
anything worth remembering goes into these files, not only into local memory.

**Start of a session:** run `git pull`, then read [PROGRESS.md](PROGRESS.md) and [HANDOFF.md](HANDOFF.md).
[BRIEF.md](BRIEF.md) holds the goals, and [assistant/README.md](assistant/README.md) the commands and code map.

**Every commit**
- Update PROGRESS.md in the same commit: tick what is done, add what is new, change the date and the "Now" line.
- Update HANDOFF.md, BRIEF.md or assistant/README.md too if the change makes any of them wrong.
- Run `sh assistant/run_tests.sh` first if code changed.
- Commit and push only when the owner asks. Offer it when work is finished, since the other computer needs it.

**Alice's life is real to the owner**
- Never recreate, reset or delete `assistant/alice/life/`. Do not run her forward or write to her unless asked.
- Try things on copies or trial lives (`--save`, `--pretend-you`).
- She may only live on one computer at a time. Pull before, push after.

**Code**
- Plain Python, standard library only. The body holds no names, pronouns or speech.
- Keep the rules listed in HANDOFF.md under "Rules the code keeps".
- `alice/body` and `marco/body` stay the same.

**How the owner likes to work**
- Talk big ideas through before building.
- Give short updates during long work.
- Casual, simple, direct answers in plain language. Small steps that can be run.
- In commands for the owner, use full paths, and single quotes around messages.
- Ask before downloading anything, with names and sizes.
- Be honest about what was not tested, and never claim real feelings.
