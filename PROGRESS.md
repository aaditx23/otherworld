# Progress

What has been done and what is left. **Updated with every commit.** To pick up the work, read [HANDOFF.md](HANDOFF.md).

Last updated: 1 January 2027

**Now:** the person works without a language model. Next up: giving her a real voice.

## Done

**Groundwork**
- [x] Research on running models, choosing models, existing projects, character design and engineering ([research/](research/README.md))
- [x] Decided to build our own engine, in plain Python with one SQLite file per life

**The person**
- [x] A daily life: needs, work, money, rent, illness, weather, people in town
- [x] Choices that depend on personality, each one explainable with `why`
- [x] Goals driven by lasting wants. Success and failure both lead to what comes next
- [x] Feelings with causes that fade over time
- [x] A friendship with you: she shares news, misses you, teases, worries, follows up
- [x] Silence is remembered, and how you come back matters
- [x] Memories that fade, last longer when recalled, and turn into lessons
- [x] She asks about plans you told her about
- [x] Stopping or crashing at any moment loses nothing

**The framework**
- [x] Code structured like a body: vitals, senses, heart, brain, hands, voice, nerves
- [x] Character, world and life live outside the body, so anyone can be plugged in
- [x] One folder is one person, and `clone` makes a new one
- [x] Marco, a very different person in the same body, as proof
- [x] 32 tests
- [x] On GitHub, lives included
- [x] Runs on Windows as well as Linux
- [x] Docs good enough to continue on any computer: brief, handoff, working rules, this file

## Left

**1. A real voice** (next)
- [ ] Test language models on this PC: speed, memory use, and how well they play Alice
- [ ] Let her understand what you write, so `--tone` and `--plan` are no longer needed
- [ ] Let her write her own words instead of picking lines from a list
- [ ] Check what she writes against her real life before you see it, with a simple line to fall back on

**2. More of a person**
- [ ] A nature that slowly changes with what she lives through
- [ ] Opinions and tastes that she keeps
- [ ] Being at fault sometimes: replying late, forgetting, apologising

**3. A bigger world**
- [ ] More goals and small moments, so later years do not repeat
- [ ] People in town with lives of their own

**4. Letting her loose**
- [ ] Real time, including catching up after the PC was off
- [ ] Real texting

**Yours to decide**
- [ ] Alice's final backstory. "School friends, you moved away later" is a placeholder

## Good to know

- She has only been tested with a pretend friend. The tests show that she works, not that she feels real.
- Long chats repeat themselves until she has a language model.
- Each person has their own copy of the body, so an improvement has to be copied to the others.
- Let Alice live on one computer at a time: pull before running her, push after.
- The repository is public, so chats saved in `life/` are too.
