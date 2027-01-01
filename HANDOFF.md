# Handoff

Everything needed to pick this project up on another computer, or in a new Claude session.

Last updated: 1 January 2027

| File | Answers |
|---|---|
| [PROGRESS.md](PROGRESS.md) | What is done, what is left, what is next |
| [BRIEF.md](BRIEF.md) | What we are building and why. The source of truth for goals |
| **HANDOFF.md** | How things stand, how to continue, what to watch out for |
| [assistant/README.md](assistant/README.md) | Every command, and how the code is organised |
| [research/](research/README.md) | Findings about models, similar projects and design, with sources |
| [CLAUDE.md](CLAUDE.md) | Working rules that Claude reads at the start of every session |

## Where things stand

The person works without a language model. Alice has needs, work, goals, feelings, a friendship with
the owner over text, and memories. All of it is ordinary Python code with rules and repeatable chance.
She picks her lines from a list and cannot understand free text yet.

**Next step: a real voice.** See [below](#next-step-a-real-voice).

## Working on two computers

Set up a computer once:

```bash
git clone https://github.com/aaditx23/otherworld.git
```

- It needs **Python 3.12 or later** and nothing else. It has been run on Linux and on Windows 11,
  both with Python 3.14. macOS should work.
- On Windows, type the same commands in PowerShell: `./start` finds `start.cmd` there. Run the tests from Git Bash.
- Git needs a name and email on each computer, and a GitHub login (`gh auth login`).

Every time:

1. **Before starting:** `git pull`
2. **After finishing:** update PROGRESS.md, commit, `git push`

**Live Alice's life on one computer at a time.** Her life is one database file, and git cannot merge two
versions of it. If she lives on both computers between pushes, one of those stretches has to be thrown away.
Pull before running her, push after. Code and docs merge normally.

If git does report a conflict in `life.db`, choose one version whole. After a `git pull` with a conflict:

```bash
git checkout --theirs assistant/alice/life/life.db
```

`--theirs` keeps the version from GitHub, `--ours` the one on this computer. Then `git add` it and commit.

For experiments, never use her real life. Start a trial with `--save` and `--pretend-you`, as described in
[assistant/README.md](assistant/README.md#make-someone-new), or use Marco.

## Decisions made

| Topic | Decision |
|---|---|
| Engine | Our own, small. Xeric and Worldloom were studied for ideas only. Xeric is AGPL, so never copy its code |
| Language and storage | Plain Python, no packages. One SQLite file per life |
| Structure | The body is a framework that holds nobody. Character, world and life are plugged in from outside |
| One folder is one person | A new person is a clone of the folder without the life |
| Voice and nature | Voice can change at any time. Nature is set at birth and only changed by what they live through |
| Time | The engine's own fast time for now. Real time comes much later |
| Texting | Stays inside the engine for now. Real texting comes much later |
| Language model | llama.cpp with Vulkan, one shared `llama-server`, on the home desktop. Not started |
| Lives in git | Included, by the owner's choice. The repository is public |

## Rules the code keeps

These were expensive to get right. Tests guard most of them.

- **The engine owns facts and numbers. The model will own language.** It may speak and suggest, but only the
  engine can make something true.
- **Everything has a reason.** Every choice and feeling stores its cause, and `./start why NUMBER` shows it.
- **One step is one database transaction.** Being killed at any moment loses and repeats nothing.
- **The same seed gives exactly the same life.** Chance comes only from `draw(seed, purpose...)`, and time only from
  the world clock, never from the computer's.
- **History is only added to.** Memories point back to real events. News she tells must really have happened.
- **Nobody knows what they were never told.** Each known fact stores its source.
- **The body holds no name, no "she" and no line of speech.** A test fails if one leaks in.
- **Older lives must open in newer code.** `upgrade()` in `body/diary/store.py` brings them up to date.
- **No claims of consciousness or real feelings.**

## How to change things safely

- `sh assistant/run_tests.sh` runs all 32 tests: about 30 seconds on the desktop, two and a half minutes on the laptop.
- **When the behaviour should stay the same**, live several lives with the old and the new code, using different
  seeds and pretend friends, and compare every table row by row. The move to the body structure was checked this way.
- **When the behaviour should change**, live a few trial years and read what happens. Numbers alone miss oddities.
- `alice/body` and `marco/body` are separate copies and should stay the same. After changing one, replace the other.

## Next step: a real voice

1. **Test the models** on the home desktop, with the [test plan](research/02-models.md#test-plan). Ditto-8B goes first, then
   Qwen3.5-9B, Gemma 4 E4B, Ministral 3 8B, and Qwen3.5-4B as the small one. Setup and settings are in
   [research/01-inference.md](research/01-inference.md#setup). **Nothing has been downloaded yet; ask the owner first**, with names and sizes.
2. **Understanding** goes into `body/senses/`: turn what the owner writes into tone, plans and facts. This replaces
   `--tone` and `--plan`.
3. **Speaking** goes into `body/voice/`. The brain still decides whether to write, why and in what mood.
   `./start brief` already prints what a model would be given: about 400 tokens, and it stays short for life.
4. **Check every line** against her real life before it is shown, and fall back to a line from `voice.toml`.
   She must keep living normally when no model is running, which also keeps the laptop usable.

Expected trouble with small models: misreading, inventing events, agreeing too much, sounding like an assistant.

A model makes the "same seed, same life" rule harder. Save what the model said and how it read a message as part of
the life, so nothing has to be generated twice.

## The two computers

**Home desktop:** Ryzen 5 5600, RX 5500 XT with 8 GB, 16 GB of memory, CachyOS, KDE on Wayland. About 6.5 GiB of video memory is free with the
desktop running.

**Office laptop:** Ryzen 5 7535U with built-in Radeon graphics, 31 GB of memory, Windows 11, no WSL.

## Known limits

- She has only been tested with a pretend friend, so nobody knows yet whether she *feels* real.
- Long chats repeat, and after a year or two so do her goals and small moments.
- She never forgets a plan, replies late or has to apologise.
- Lessons come from fixed patterns. She keeps what you tell her but does not understand it.
- Nobody has checked that the same seed gives the same life on Linux and on Windows. Rounding could differ slightly.
  Going on with a life on the other computer is fine either way, because what was lived is saved.
- `run_tests.sh marco` fails two tests, on both old and new code, because they expect Alice's goals and small moments.
- Changing the wording of a lesson in `voice.toml` makes her "learn" it again in the new words.
