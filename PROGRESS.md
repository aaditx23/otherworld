# Progress

What has been done and what is left. **Updated with every commit.** To pick up the work, read [HANDOFF.md](HANDOFF.md).

Last updated: 1 January 2027

**Now:** new people can be made by talking: describe someone, answer a few questions, and a language model writes them down (`./create`). It was
tried in parts with a real 9B model on the laptop, which changed how it asks, but no whole person has been made with it yet. The mind is built. People have many feelings, take the same thing in different ways, and one feeling sometimes leads to
another. Everyone has good and bad sides in different amounts. What they show
is not always what they feel. They now have a body from head to toe that they see in the mirror, and clothes they choose themselves.
Next: make the maker faster and finish one whole person with it, then the engine as something you can talk to, then Alice and Marco in one town.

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
- [x] Values and fears that change choices, can forbid things, and make some events hurt more
- [x] A past: core memories from before day one that come back when touched, some told only with enough trust
- [x] A nature that slowly changes with what they live through, always with a reason. Cold people stay cold, and warm to a few
- [x] 26 feelings, from pride to envy, each with a cause and, where it has one, a person it is about
- [x] Meaning: the same thing is taken differently depending on who they are and the state they are in
- [x] One feeling sometimes stirs another, or two mix. Mostly nothing follows, and brooding wears out
- [x] Feelings change what they do and text. They can snap at someone, feel guilty and say sorry
- [x] A shared base of feelings, and a small `heart.toml` per character with only what is different about them
- [x] 16 good and bad sides, all of them in everyone, in different amounts
- [x] Moments that could go either way, such as too much change at a stall. Nobody always does the right thing
- [x] A conscience that comes from what they believe. It decides how much a wrong weighs, and whether that side grows or shrinks
- [x] Showing and hiding: what each person gets to see of a feeling is its own choice. Hidden feelings last longer and can slip out
- [x] What they think of feeling something, such as being ashamed of being afraid
- [x] Secrets: what they are not proud of stays untold until they own up. How you take it decides whether they will again
- [x] You can ask how they really are (`--tone ask`)

**The body**
- [x] A body from head to toe in `looks.toml`: what each part looks like, and how they feel about it
- [x] `mirror` shows exactly what they would see now: hair length, tired eyes, scars and where they came from, what they have on
- [x] The body lives: hair grows, work leaves cuts and rough hands, wounds heal and may scar, weight follows how they live
- [x] Clothes of their own in `clothes.toml`. They get dressed every morning, and `why` explains every piece
- [x] They dress with their body, the weather, the day ahead, their mood and matching colours in mind
- [x] Haircuts, new clothes, mending, and losing a favourite when it wears out
- [x] Taste and how they like themselves can move with life, or not. People who comment, good days and strangers all leave a trace

**Making people**
- [x] `./create`: describe someone in your own words, and a language model asks about what is missing, one question at a time
- [x] It writes everything down: nature, values, fears, past, looks, clothes, voice, small moments of their own. What it made up is marked
- [x] First it works out who they are underneath: what they really want, what they tell themselves, who they hurt. You see that early and can correct it
- [x] It asks at least five questions, and never the same one twice. It thinks before it sees a list to choose from, so it does not copy the list
- [x] You read the draft and say what is wrong, until it is them. Then they get a folder of their own
- [x] Stop at any moment and go on another day. What the model gets wrong is asked again, or replaced by something plain
- [x] Works with a model on this PC (any `llama-server`, Ollama or LM Studio), or with Claude

**The framework**
- [x] Code structured like a body: vitals, senses, heart, brain, hands, voice, nerves
- [x] Character, world and life live outside the body, so anyone can be plugged in
- [x] One folder is one person, and `clone` makes a new one
- [x] Marco, a very different person in the same body, as proof
- [x] 104 tests
- [x] On GitHub, lives included
- [x] Runs on Windows as well as Linux
- [x] Docs good enough to continue on any computer: brief, handoff, working rules, this file

## Left

**0. The maker** (next)
- [ ] Make one whole person with the real model. The steps were tried one by one, and the run was stopped because it takes about 40 minutes on the laptop
- [ ] Make it faster: about 70% of what it writes about looks is form, such as "does not mind" for 25 body parts. Only ask for what is worth saying
- [ ] Try the model on the home desktop: whether it fits on the graphics card, and how fast it is
- [ ] Let a trial life show whether they really are like the description, and correct them from that

**The engine as an agent** (agreed, not started, [plan](HANDOFF.md#the-engine-as-an-agent))
- [ ] Start the engine and talk to it: see what people are doing, go to someone and come back
- [ ] Then make people from there, and change those who have not been born yet

**1. A real voice**
- [ ] Test language models on this PC: speed, memory use, and how well they play Alice
- [ ] Let her understand what you write, so `--tone` and `--plan` are no longer needed
- [ ] Let her write her own words instead of picking lines from a list
- [ ] Check what she writes against her real life before you see it, with a simple line to fall back on
- [ ] Then wants of her own: the model invents goals that nobody wrote, such as learning guitar, and the engine makes her earn them
      ([plan](HANDOFF.md#then-wants-of-her-own))

**2. More of a person**
- [x] Talk through how feelings work: many of them, mixing and stirring, and it depends
- [x] A body they are aware of, and how they look
- [ ] Opinions that do something. They are written down in `who.toml`, but only the language model will use them
- [ ] New core memories made by what happens in this life
- [ ] Being at fault in more ways: replying late, forgetting. Snapping and apologising are done

**3. A bigger world**
- [ ] Alice and Marco in one shared town, where they can meet, to see whether closeness, love and desire can grow
      ([plan](HANDOFF.md#two-people-in-one-town))
- [ ] More goals and small moments, so later years do not repeat
- [ ] People in town with lives of their own

**4. Letting her loose**
- [ ] Real time, including catching up after the PC was off
- [ ] Real texting

**Yours to decide**
- [x] Which model helps with making people: Qwen3.5-9B-RP-Uncensored, on your own computer
- [ ] Time while you are away: it stands still now. Keep that, or let people catch up on the days you missed? You want to think about it
- [ ] Whether you can always look inside them with `heart`, `sides` and `secrets`, or at some point only know what they tell you. Open for now
- [ ] Whether the Alice who is already living gets values, fears, a past and her own `heart.toml`. Only new lives have them for now
- [ ] What Alice and Marco look like and own. `looks.toml` and `clothes.toml` are drafts Claude wrote
- [ ] Whether the Alice who is already living gets a body, with `refresh --body`. Tried on a copy, and it works. It cannot be undone
- [ ] For the shared town: keep Alice and Marco as they are, or also make a third person who could be a match? And who is drawn to whom?
- [ ] Alice's final backstory. "School friends, you moved away later" is a placeholder, and `past.toml` is a draft Claude wrote

## Good to know

- She has only been tested with a pretend friend. The tests show that she works, not that she feels real.
- Long chats repeat themselves until she has a language model.
- Each person has their own copy of the body, so an improvement has to be copied to the others.
- Let Alice live on one computer at a time: pull before running her, push after.
- The repository is public, so chats saved in `life/` are too, and so is everyone you make and commit. Unfinished drafts in `maker/drafts/`
  stay on this computer.
