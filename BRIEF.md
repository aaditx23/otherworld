# Brief: persistent simulated people

What I want to build and why. Updated 1 January 2027 to match the current plan. The original brief, written before any
code, is in the history: `git show 740acb9:BRIEF.md`.

## What I want

A simulated person whose life goes on by itself, running on my own PC. Not a chatbot with a made-up personality, not a
scripted game character, and not something that waits for my commands.

The central question is not "how do I make an AI character talk?" It is:

> How do I create one persistent simulated person whose life, goals, memories and decisions keep developing
> independently of me, within the limits of my own hardware?

That person:

- has their own identity, personality, history, preferences, strengths and flaws
- has needs, interests, responsibilities, relationships and goals of their own
- decides what to do without being prompted, changes their mind, and finds new goals after success or failure
- contacts me when they have a reason to
- can disagree, misunderstand, surprise, ignore or reject me when that fits them
- remembers what mattered, and is changed by it
- keeps living when I am not there

I want convincing behaviour and a persistent simulated life. It is not a claim that anyone here is conscious, and the
system should be honest about that.

## How it is built

**The body is a framework: a vessel that belongs to nobody.** Everything personal stays outside it, so it can be plugged in and out.

| Piece | What it is | Can it change? |
|---|---|---|
| Body | How anyone works: senses, heart, brain, hands, voice | Improved over time, the same for everyone |
| Character | Who they are at birth, what made them, and how they put things | Voice at any time. Nature only through what they live |
| World | Where they live and who else is there | Another place can be plugged in |
| Life | Everything that has happened to them | Only by living |

**One folder is one whole person.** To make someone new, I describe them,
answer questions until the picture is clear, and a language model fills in their folder. Or I clone a folder and write the files myself. To
talk to someone, I go to their folder and run them.

**The person comes first, the language model second.** The life runs on rules, without a model. The model will later
give it understanding and words. It may speak and suggest, but only the engine can make something true.

## Alice

The first person, and my best friend in that world. "She" is the right pronoun.

- **Who she is:** jolly, understanding, teasing, cheeky, caring, friendly, close.
- **Us:** school friends. I moved away later and she stayed. This is a placeholder; I will change it.
- **What she does:** has her own life, and also cares for me, misses me, texts, nudges, teases, shares news, follows up.
- **How often she texts:** it depends on the day. Maybe nothing for days, maybe a hundred in one day.
- **Silence:** she gets on with her life, but never forgets me or what I did not answer. When I do reply, it has an effect.
- **Forgiving:** usually needs some time at the beginning. Sometimes it is over as soon as I explain. It depends on the situation.
- **Change:** all of this is a starting point. Her feelings and her nature evolve.

She knows me, but I am not the centre of her existence. She has work, goals and other people.

## The plan

What is done and what is left is tracked in [PROGRESS.md](PROGRESS.md). In order:

1. **The person, without a model.** Done.
2. **A real voice.** A local language model lets her understand what I write and answer in her own words.
3. **More of a person.** Values, fears, a past, a nature that slowly changes, feelings that mix and depend,
   good and bad sides in everyone, and showing or hiding what is felt are done, and so is
   a body she is aware of, with clothes she chooses. Next is an engine I can talk to: an agent that shows me what people are doing,
   takes me to them, and helps me make them. The people themselves are never agents. Then two people in one town who can meet.
   Both come before the voice.
4. **A bigger world.** More that can happen, and people around her with lives of their own.
5. **Letting her loose.** Real time instead of fast engine time, then real texting.

Until step 5, everything stays inside the engine and on its fast time.

## What matters, in this order

1. Believable and consistent behaviour
2. Persistence and memory
3. Independence from my prompts
4. Running locally, with little
5. Code that stays maintainable
6. Looks

## Things to hold on to

- She is not a people-pleasing assistant wearing a name.
- Personality has to change decisions, not just decorate a profile.
- Random behaviour is not autonomy.
- No constant narrating of thoughts.
- She only knows what she saw, was told, or could work out.
- Change is gradual and has reasons.
- I must be able to see why she did something, what influenced it, and what changed.
- Routine life never needs a language model. No model runs constantly just to look alive.
- When time has passed with the PC off, catching up is limited and honest about not having been lived.
- Test over months of her life, not in a five-minute demo.
- No graphical world before the simulation is convincing.

## What it runs on

- **Home desktop:** Ryzen 5 5600, RX 5500 XT with 8 GB, 16 GB of memory, CachyOS Linux, KDE on Wayland.
  Language models run here, one at a time, and must leave room for the desktop.
- **Office laptop:** for working on the project. Everything except the language model has to work without one.
- **Local first.** No cloud model by default. Making a person may use Claude, if I choose it each time.

## How we work

I have a CSE degree and develop software: Kotlin and Android, Python and FastAPI, Next.js and TypeScript, SQL. Claude is my
research partner and architect.

- Talk big ideas through first, then build in small steps that I can run.
- Keep me posted during long work.
- Plain language.
- I work from both computers, so the docs have to be up to date with every commit.
