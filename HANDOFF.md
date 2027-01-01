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
the owner over text, and memories. New lives also begin with values, fears and a past, and everyone's nature slowly changes. They have 26 feelings, which depend on what
something means to them, sometimes lead to each other, and change what they do. Everyone also has the same 16 good and bad sides in different amounts, and what they show others is not always what they feel. All of it is ordinary Python code with rules and repeatable chance.
New lives also have a body they can see in the mirror, and clothes they choose, wear out and replace.
She picks her lines from a list and cannot understand free text yet.
New people are made by talking, with `assistant/create`. That is the first part that uses a language model; see [the maker](#the-maker).

**Next steps, in this order:**

1. **Make [the maker](#the-maker) faster**, by not asking for what is not worth saying, and then make one whole person with the real model.
2. [The engine as an agent](#the-engine-as-an-agent): start it, and talk to it.
3. [Two people in one town](#two-people-in-one-town). The owner asked for it, and then put the body first. The mind and the body are built.
4. [A real voice](#after-that-a-real-voice).

## Working on two computers

Set up a computer once:

```bash
git clone https://github.com/aaditx23/otherworld.git
```

- It needs **Python 3.12 or later** and nothing else. It has been run on Linux and on Windows 11,
  both with Python 3.14. macOS should work.
- On Windows, type the same commands in PowerShell: `./start` finds `start.cmd` there. Run the tests from Git Bash.
- Git needs a name and email on each computer, and a GitHub login (`gh auth login`).
  The repository belongs to `aaditx23`. If another GitHub account is signed in, pushing fails with error 403. Then run
  `git config credential.https://github.com.username aaditx23` in this folder and push again, to sign in with the right one.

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
| How far people change | They stay who they are, and become warm to a few. Changing at the core is rare but possible, and takes years |
| Person before world | Work on the person first. Recreated characters live an ordinary life in the town for now |
| A person, not an agent | They exist for nobody's task. To them, everything that happens is real: no undo, no reset, no knowing it is simulated |
| Feelings depend | There are no fixed chains. Whether one feeling leads to another depends on the person, the moment and how strong it is. Mostly nothing follows |
| Good and bad sides | Everyone has all of them, in different amounts. They are separate, not one dial from good to bad. Life and their own morals move them |
| Showing and hiding | Decided per feeling and per person. Hiding it does not remove it. They may keep secrets from the owner, who can still look inside for now |
| Mind before body | Finish mind and emotion first, then a body they are aware of. Both are done |
| Body and clothes | Every part is described. What they wear is their choice alone, and taste may change with life but does not have to |
| Nothing explicit | Claude's limit: the mirror leaves out intimate parts, and desire, once it comes, is felt and hinted at, never described |
| Modular | Everyone shares a base, and a character file holds only what is different |
| Time | The engine's own fast time for now. Real time comes much later |
| Texting | Stays inside the engine for now. Real texting comes much later |
| Language model | On the owner's own computers. LM Studio on the laptop now, and llama.cpp with Vulkan planned for the home desktop. Only the maker uses it so far |
| The engine is an agent, the people are not | The engine gets a job and tools. The people never know it exists |
| Making people | The model asks and writes, the engine turns words into numbers and checks. Nothing goes to an outside model unless the owner picks it |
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
- **Nature changes slowly.** One bad day must not show, and one friend must not change how someone treats everybody. The numbers
  are at the top of `body/brain/growth.py`. Every change lists the events behind it.
- **Feelings stay in proportion.** Most stir nothing, brooding stops after two weeks, and old hurts weigh on the mood less than fresh
  ones. Without this, one unanswered text grew for four months. The numbers are in `body/heart/stirring.py` and `body/heart/base/`.
- **Nobody is only good or only bad.** An ordinary person does the good thing about half the time, a mean one still sometimes. Doing what
  they always do must not change them: only acting unlike themselves does. Otherwise everyone slowly turns into a saint.
- **What is shown never changes what is felt.** Trust, hurt and choices go by the real feeling. Only the wording of a text goes by what is
  shown (`upset_you_can_see` in `body/heart/showing.py`). Secrets only reach the owner through `own_up`.
- **Nobody is dressed by a rule.** Taste, body, weather, mood and the day ahead only add points, and something near the best wins. Nothing
  says "women wear dresses". Taste wobbles a little all the time, so a change is only noted once it is large (`NOTED_LATER` in
  `body/brain/growth.py`).
- **Looks are optional.** Without `looks.toml`, everything in `body/looks/` stays silent, so older lives go on as before.
- **No claims of consciousness or real feelings.**

## How to change things safely

- `sh assistant/run_tests.sh` runs all 104 tests, in about five minutes on the laptop.
- **When the behaviour should stay the same**, live several lives with the old and the new code, using different
  seeds and pretend friends, and compare every table row by row. The move to the body structure was checked this way.
- **When the behaviour should change**, live a few trial years and read what happens. Numbers alone miss oddities.
- `alice/body` and `marco/body` are separate copies and should stay the same. After changing one, replace the other.

## The maker

`assistant/create` turns a description into a person. The code is in `assistant/maker/`, beside the people, because it is a tool and no part of anyone.

| File | Does |
|---|---|
| `talk.py` | The conversation: listen, ask, write down, show, put right. Saved in `drafts/` after every answer |
| `sheets.py` | The 18 parts of a person. For each: what is asked, the form of the answer, and what cannot be right |
| `lines.toml` | Every line someone needs, when it is said, its gaps, and a plain line in case the model fails |
| `write.py` | Words become numbers, sheets become files, and the check before birth runs over them |
| `llm.py`, `llm.toml` | Which model, and asking again when an answer does not fit |
| `shapes.py` | The form of an answer, as a schema, in words, and as a check |

- **The model only picks words**, such as "very high". The numbers are at the top of `sheets.py`.
- **Every request is small**, about 2,000 tokens at most plus what the owner wrote, so that a small model with 8k of context can do it.
- **A model that answers nonsense still gives someone who can live.** The tests do exactly that. Whether the person is *good* depends on the model.
- New things in `town.toml` or new lines in the body have to be added to `town.py` or `lines.toml` in the maker. A test notices missing lines.
- **No whole person made with a real model yet.** Claude once wrote the answers by hand for one nurse, and she lived noticeably differently from
  Alice. The steps up to the values and fears were tried with the model below, on a made-up clock repairer.

**The model:** `master-is-six/Qwen3.5-9B-RP-Uncensored-GGUF` from Hugging Face, file `Q4_K_M`, 5.8 GB. The owner chose it. It is on the laptop, in LM Studio,
and not on the home desktop. Start its server with `lms server start --port 1234`. It writes 4 to 6 tokens a second on the laptop, so a whole person
takes about 40 minutes. Loaded with 8k of context it used about 10 GB of memory there, so check first whether it fits on the 8 GB card at home.

**What small models taught us.** Each of these was seen or tested, and the maker is built around it:

- **They copy what is in sight.** An example in the form ("who used to be a dancer") became someone's past, and a list of choices became their values.
  So there are no examples to copy, and lists come after the thinking: `heart` first, then `pulls`.
- **They think in the order of the fields.** The reason goes before the conclusion, and what happened before the age.
- **Pointed questions bring out a person.** That is the sheet `inside`, and everything after builds on it. A free portrait first made things worse.
- **Thinking mode is off.** It took 11 minutes and never got to an answer. LM Studio only listens to `reasoning_effort`.
- **They believe too soon that they know enough**, so at least five questions are asked.
- **The same answer twice will not get better**, so then it is taken as it is.
- Still weak: a muddled sentence or an odd idea now and then. That is why the owner sees `inside` early.

## The engine as an agent

Asked for by the owner and talked through on 1 January 2027, not started. Starting the engine opens a chat with an agent that has tools: "what is Alice up
to?", "take me to her", "make someone new". The engine is the agent, with a job. The people are not: they live, and do not know it exists.

1. **Few tools**, around the commands that exist: who is there, look at someone, live some days, go to someone, make someone, change someone.
2. **The model chooses, the code does.** It tells what a tool returned and never makes up what someone did.
3. **With someone, the agent steps out.** It only reads the tone of what the owner writes (`--tone`). They answer in their own words. `/back` returns.
4. **It asks before anything that touches a life**, and cannot delete one.
5. **Shortcuts such as `/alice` work without a model.**

Agreed for now: someone who already lives can only get a new voice, and everything can be changed before birth. Secrets are kept "as a friend", and
shown "behind the curtain" only when asked for. **Still open:** whether time stands still while the owner is away. Begin with looking, going to someone and
coming back.

## Two people in one town

Asked for by the owner, talked through, not started. The goal is to see whether two people who meet can come to feel closeness, love,
desire and pleasure, without anyone writing that it should happen.

1. **One town, two minds.** Each has their own life and sees only what the other says, does, wears and shows. Today everybody else in town
   is a name with a schedule. A moment together has to be saved for both or for neither.
2. **Closeness that can become more.** Attraction differs per person and grows, or not, from what they live through together.
3. **Desire and pleasure**, tasteful, not explicit, and only when both want it. Either can say no, and that is felt too.
4. **No button for falling in love.** It must be able to fail or stay one-sided. Run many trial lives, and compare them with lives apart.

The real Alice stays out of it. `body/looks/others.py` is where people notice each other's looks, and a good place to start.

**Ask first:** keep Alice (27) and Marco (63) as they are, or also make a third person who could be a match? And who is drawn to whom?

## After that: a real voice

1. **Test the models** on the home desktop, with the [test plan](research/02-models.md#test-plan). Ditto-8B goes first, then
   Qwen3.5-9B, Gemma 4 E4B, Ministral 3 8B, and Qwen3.5-4B as the small one. Setup and settings are in
   [research/01-inference.md](research/01-inference.md#setup). Only the maker's model has been downloaded, on the laptop. **Ask the owner first**, with names and sizes.
2. **Understanding** goes into `body/senses/`: turn what the owner writes into tone, plans and facts. This replaces
   `--tone` and `--plan`.
3. **Speaking** goes into `body/voice/`. The brain still decides whether to write, why and in what mood.
   `./start brief` already prints what a model would be given: about 400 tokens, and it stays short for life.
4. **Check every line** against her real life before it is shown, and fall back to a line from `voice.toml`.
   She must keep living normally when no model is running, which also keeps the laptop usable.

Expected trouble with small models: misreading, inventing events, agreeing too much, sounding like an assistant.

A model makes the "same seed, same life" rule harder. Save what the model said and how it read a message as part of
the life, so nothing has to be generated twice.

## Then: wants of her own

Agreed with the owner, not started. It comes right after the voice, because it needs the same model setup.

**The problem:** she can only take up the 10 goals in `world/town.toml`, and only do the actions listed there. She never has a
sudden urge to learn guitar, because nobody wrote it in.

**The idea:** to the engine, a goal is only a card: its kind (learn, make, save, befriend), the wants it serves, how hard it is, how long
it takes, and for learning, a skill with steps. So the model writes new cards, and the engine lives them as it does now.

1. **Something sparks it.** Now and then, not every day, the model is given who she is, what just happened, what she feels and a few
   memories, and is asked whether she suddenly wants something. Most answers should be no.
2. **It fills in a card**, in the same form as `[goals]` and `[skills]` in `town.toml`, plus what sparked it.
3. **The engine checks the card:** only known kinds, wants, places and people, sensible prices and hours, and nothing her values forbid.
   A card that fails is dropped.
4. **The card is saved in her life**, with the event that sparked it, so `why` can explain it and nothing is generated twice.
5. **It competes like any other goal** in `think()` in `body/brain/goals.py`. She can be too busy, too broke or too unsure, and she can give up.

The model only supplies the idea. It never decides that she succeeds, or already can do something.

| New thing | How hard |
|---|---|
| Goals of the four kinds there are | Easy: the engine already runs them |
| Actions, such as swimming or baking | Medium: a card with place, time, cost and what it gives |
| Small moments and crossroads | Medium, and it stops them from repeating |
| New kinds of goals, such as moving away or falling in love | Hard: each needs code for what it does to a life |

Watch out for clichés: small models suggest the same hobbies to everyone, so start from her own memories and feelings. Without a
running model, she goes on with the cards she has.

## The two computers

**Home desktop:** Ryzen 5 5600, RX 5500 XT with 8 GB, 16 GB of memory, CachyOS, KDE on Wayland. About 6.5 GiB of video memory is free with the
desktop running.

**Office laptop:** Ryzen 5 7535U with built-in Radeon graphics, 31 GB of memory, Windows 11, no WSL.

## Known limits

- She has only been tested with a pretend friend, so nobody knows yet whether she *feels* real.
- Long chats repeat, and after a year or two so do her goals and small moments.
- She cannot want or do anything outside the lists in `town.toml`. The fix is planned under [wants of her own](#then-wants-of-her-own).
- The Alice who is already living began before values, fears and the past existed. Her traits can grow, but she has none of those.
- Growth was only tried with pretend friends. Whether its pace feels right over months of real texting is unknown.
- Under `[in_words]` in `who.toml`, contradictions, habits and opinions steer nothing until there is a language model.
- She never forgets a plan or replies late. She can snap and apologise, but what sets her off is still a short list of events.
- People in town do not react to being snapped at, except by being a little less close.
- There are 16 moments that could go either way, so they repeat after some months. They may own up to a glued jug, but nobody ever
  finds out by themselves.
- Only what goes wrong at such a moment can become a secret. Snapping at someone or giving up does not.
- When they say how they feel, the words are general ("not my best day"). Saying what it is about needs the language model.
- People in town listen or shrug by chance. They do not pass a secret on.
- Clothes are made of 15 colours, 8 styles and 28 kinds. More can be added in the files, but they cannot invent any.
- People in town are noticed only as a stranger in some piece of clothing, and have no looks of their own yet.
- The body does not age, and being tired or sore only shows. It does not slow them down.
- Only new lives have a body. An older one can be given it with `refresh --body`.
- Jealousy and envy are rare, because little happens yet that would cause them.
- Without a friend to text, a life has no feelings at all: they are only worked through when there is a phone.
- Lessons come from fixed patterns. She keeps what you tell her but does not understand it.
- Nobody has checked that the same seed gives the same life on Linux and on Windows. Rounding could differ slightly.
  Going on with a life on the other computer is fine either way, because what was lived is saved.
- `run_tests.sh marco` fails two tests, because they expect someone like Alice. One wants her small moments. In the other, a healthy month,
  he goes hungry a little too long, and when he is ill he is lonely, because he never phones anyone.
- Changing the wording of a lesson in `voice.toml` makes her "learn" it again in the new words.
