# Research: summary and index

Gathered 1 January 2027, before any code was written. "Brief" and "handoff" in these files mean
the first versions; the current ones are [BRIEF.md](../BRIEF.md) and [HANDOFF.md](../HANDOFF.md).

| File | Covers |
|---|---|
| [01-inference.md](01-inference.md) | Running a language model on this PC: software, speed, known problems |
| [02-models.md](02-models.md) | Which models to test, whether they fit, and how to test them |
| [03-existing-projects.md](03-existing-projects.md) | Similar projects, licences, what to borrow |
| [04-character-design.md](04-character-design.md) | Decisions, personality, goals, memory, conversation, how to measure success |
| [05-engineering.md](05-engineering.md) | Storage, time, repeatable runs, background running, notifications |

**How to read the evidence.** *Checked here* means read from this PC. *Measured by others*
means someone published a test, usually on different hardware. *Paper* means a research result,
often a preprint tested on much larger models. *Our proposal* means a design choice nobody has
proven. No model has been downloaded or run on this PC yet.

## What the research says

1. **The main plan holds: rules live the life, the model gives it a voice.** This is now the
   best-supported decision in the project. When eight models were each left to write a
   character's daily life for 40 days, about 96% of actions were repeats of earlier kinds of
   action. Raising the randomness setting did not help
   ([AutoPersonas](https://arxiv.org/abs/2607.08252)).
2. **Repetition is the biggest danger, and more memory can make it worse.** The character needs
   outside events, consequences that arrive later, and goals that must end somehow. It needs
   measuring from the first 30-day run.
3. **llama.cpp with Vulkan is confirmed as the way to run a model.** AMD's current support list
   (ROCm 10.2.0) does not include this card.
4. **There is a new first model to try: Ditto-8B.** It is trained for role-play and for tracking
   who knows what, is Apache-2.0, and should just fit. Test it beside Qwen3.5-9B, Gemma 4 E4B
   and Ministral 3 8B.
5. **Do not trust a small model to choose in character.** In models up to 14B, rewording the
   prompt often changed answers more than changing the persona did. The engine scores the
   options; the model may only break near-ties.
6. **Start memory with plain text search.** SQLite's built-in search is enough for the first
   version. No vector database is needed.
7. **Replies from a notification will work.** This PC's Plasma 6.8.4 reports support for typing
   a reply directly into a notification.

## Corrections to the first handoff

| Handoff said | Now known |
|---|---|
| CachyOS's own mirror was not checked | It packages `llama-cpp` 1.2.0, `ggml-vulkan` 1.3.0 and `python-sqlite-vec` 0.1.9 |
| AMD support for this GPU could not be confirmed | The card is not on AMD's ROCm 10.2.0 list |
| Qwen3.5-9B is tight and Ministral 3 8B should fit | Both are equally tight: Ministral's file is smaller, but its context needs about four times the memory |
| Worldloom's agents failed at finding food about 22 times a day | True of its first run (568 abandoned food goals in 30 days, 58%). Later fixes cut the share to 29% |

## Still unknown until tested on this PC

- Real speed and memory use of every candidate model with the desktop running
- Whether any of them stays in character, refuses, and admits not knowing things
- Whether a known slowdown on related AMD cards affects this one
- Whether our scoring rules make two personalities live clearly different lives

The first three need a model. The last one has been answered since: they do. See [PROGRESS.md](../PROGRESS.md).
