# Handoff: persistent autonomous character

Written 31 December 2026, at the end of the research discussion. Read `BRIEF.md`
first: it is the owner's original brief and the source of truth for goals. This
file records what was found, what was decided, and what to do next.

**Project folder:** `/mnt/work/otherworld/`
**Status:** research done, no code written, nothing tested on the target PC yet.

> **Update, 1 January 2027:** the online research is finished and lives in
> [research/](research/README.md). It confirms the decisions below, adds Ditto-8B as the
> first model to test, and corrects several details, listed
> [here](research/README.md#corrections-to-the-handoff). Where the two disagree, trust
> `research/`. Testing models on this PC is still to do. "Milestone 1" below is the
> brief's milestone 2.
>
> The engine now lives in [assistant/](assistant/README.md), where one folder is one whole
> person: a shared body (the framework), and their own character, world and life. Working: clock,
> saving, needs, action choice, `why`, goals that lead to other goals, relationships in town,
> a friendship with the user, and memory that fades and turns into lessons. The character is now Alice; see the end of BRIEF.md.

## Decisions

| Topic | Decision |
|---|---|
| Direction | Build our own small engine. Do not adapt Xeric or Worldloom; borrow ideas. |
| Language | Python |
| Storage | One SQLite file |
| Inference | llama.cpp with the Vulkan backend, one shared `llama-server`. CPU is the fallback. |
| First milestone | A character who lives 30 simulated days with no language model running |

### Still open: ask the owner

1. **Pace.** Suggested: one world day = one real day, with fast-forward for testing.
2. **Setting.** Suggested: a small pre-industrial town with light magic. Daily life
   is easy to simulate and not knowing the modern world is plausible.
3. **The character.** Offered: propose three contrasting people to choose from.

Setting and character are content, so keep them in data files. Engine work can
start before they are settled, using a placeholder.

## The core idea

Language models are good at voice and poor at having a life: they forget, agree
with everyone, and act only when prompted. So the character exists as **state and
rules that run without the model**. The model interprets that state and speaks
for it.

"No model" in the first milestone means no LLM process at all. Ordinary code
scores the available actions and picks one, much as in The Sims. The LLM is added
later for conversation, unusual situations, significant choices and reflection.

## Architecture

One long-running Python process, one `llama-server`, one SQLite file, and a
terminal client.

| Part | Job | Why it exists |
|---|---|---|
| Simulation | Clock, needs, places, routine actions | Life continues with no model calls |
| Decisions | Lists realistic options, scores them by needs, goals, obligations and personality | Choices come from who the character is |
| Cognition | Calls the LLM only when a choice is close or significant | The GPU cannot run a model for every action |
| Dialogue | Decides stance (agree, refuse, deflect, lie) **before** writing words | Main defence against a people-pleasing character |
| Knowledge | Each known fact stores its source: observed, told by someone, inferred | Prevents magical knowledge |
| Memory | Episodic, semantic, social, reflections; retrieves only what is relevant | Continuity without filling the prompt |
| Event log | Every state change saved with its cause | Answers "why did they do that?" |
| Catch-up | Rule-based simulation of time away, up to a cap, then at most one reflection | Bounded and honest |

Rules to hold to:

- The engine owns facts and numbers. The model owns language and judgement calls.
- The model picks from options the engine offers. It never changes state directly.
- Every model request carries a rule-based fallback, so an outage never stops the world.
- Write a state change and its event in the same database transaction.
- Randomness is seeded and recorded, so runs can be repeated.
- Build prompts only from the character's own knowledge rows.
- Mark offline catch-up events as reconstructed.
- Make no claims of consciousness or real feelings.

## Milestone 1: thirty days without a model

Build:

- One character profile in a data file, with numeric personality traits that
  feed the action scoring
- About five places
- Needs such as hunger, energy, social contact
- A schedule that adapts to circumstances
- Two or three goals that can progress, complete, be delayed or be dropped
- Commands: `run`, `status`, `log`, `why <event>`

Done when:

- [ ] 30 days simulate in seconds and repeat exactly from the same seed
- [ ] The process can be killed mid-run and resume with no lost or duplicated events
- [ ] The same world and seed with two different personalities gives clearly
      different lives, measured by time use and goals
- [ ] No action fails or repeats in an endless loop over 30 days
- [ ] `why` shows the options considered, their scores, and what drove the choice

After this: cognition and memory, then autonomous life and notifications, then
other people, as laid out in the brief.

## Hardware findings

Target: Ryzen 5 5600, RX 5500 XT 8 GB (Navi 14, gfx1012), 16 GB RAM, CachyOS, KDE Wayland.

- **Vulkan is the choice.** Arch `extra` packages `llama-cpp` and `ggml-vulkan`.
  CachyOS's own mirror was not checked.
- **ROCm is experimental on this card.** <https://github.com/PetarKomsic/rocm-gfx1012>
  patches it to work, but it was tested on one card, and running eight processes
  at once hung the card and killed the desktop. AMD's official support list could
  not be confirmed for this GPU.
- **Speeds measured by that project** on an RX 5500 XT with Vulkan, Q4_K_M. These
  are one person's results, not ours:

| Model | Reading | Generating |
|---|---|---|
| Qwen3-4B | 655 to 752 tokens/s | 62 tokens/s |
| Qwen2.5-7B | 427 to 452 tokens/s | 38 tokens/s |

At 7B speeds, a decision with a 2,000-token prompt and a 200-token answer takes
roughly 10 seconds.

### Candidate models

All Apache-2.0 according to their Hugging Face metadata. **Quality is untested.**

| Model | File | Size | Fit in 8 GB |
|---|---|---|---|
| Qwen3.5-9B | `bartowski/Qwen_Qwen3.5-9B-GGUF:Q4_K_S` | 5.86 GB | Tight alongside KDE |
| Ministral 3 8B | `bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M` | 5.20 GB | Should fit |
| Gemma 4 E4B | `unsloth/gemma-4-E4B-it-GGUF:Q4_K_M` | 4.98 GB | Should fit |
| Qwen3.5-4B | `bartowski/Qwen_Qwen3.5-4B-GGUF:Q4_K_M` | 3.01 GB | Easy; CPU fallback |

The "fit" column is an estimate from file size, not a measurement. Gemma 4 12B
(6.98 GB) is probably too large once context and the desktop are counted.

### Commands to run on the PC

```bash
sudo pacman -S llama-cpp ggml-vulkan vulkan-radeon
```

```bash
llama-bench -hf bartowski/Qwen_Qwen3.5-9B-GGUF:Q4_K_S -ngl 99
```

```bash
llama-server -hf bartowski/Qwen_Qwen3.5-9B-GGUF:Q4_K_S -ngl 99 -c 8192 -np 1 -cram 1024 --reasoning off --no-mmproj
```

Flags come from the current upstream docs. If the packaged version rejects one,
check `llama-server --help`.

- `-cram 1024` matters: the prompt cache may use up to 8 GB of system RAM by
  default, on a 16 GB machine.
- `--reasoning off` matters: Qwen3.5 thinks before answering by default.
- `--no-mmproj` skips the image component, which would otherwise use VRAM.
- The server supports JSON-schema output, which decisions should use.

Benchmark each model for speed, VRAM with the desktop running, and behaviour:
does it stay in character, refuse when it should, respect what the character does
not know, and return sensible structured choices?

## Existing projects

| Project | Licence | Finding |
|---|---|---|
| [Xeric](https://github.com/Gwonk1/xeric) | AGPL-3.0 | PHP and SQLite, local-first, active until November 2026. Its 32 engine test suites passed. Fixed weekly schedules; events are dealt from a catalogue; no needs or evolving goals found in the engine. By default it adapts to what the player engages with. |
| [Worldloom](https://github.com/IotA-asce/worldloom) | MIT | TypeScript, started August 2026. Only model provider is Anthropic's API. The published 30-day run used rules only. Its test suite did not finish within two minutes; no failures up to then. |
| [Generative Agents](https://github.com/joonspk-research/generative_agents) | Apache-2.0 | Unmaintained since 2023, tied to retired OpenAI models. Useful as a paper. |
| [Emergence World](https://github.com/EmergenceAI/Emergence-World) | CC BY-NC 4.0 | Hosted models, nearly 50 billion tokens in season 2. Background reading. |
| [Project Sid](https://github.com/altera-al/project-sid) | None found | Repository holds only the paper. |
| [Agent City](https://github.com/Exile404/Agent-City) | MIT | Python, 50 agents on a local 3B model with rationed model calls. |

**Licensing:** Xeric is AGPL. Take ideas from it, not code, unless this project is
to be AGPL too.

Ideas worth borrowing:

- **Xeric:** stable text first in the prompt and changing text last, so the server
  can reuse its cache; each witness gets their own memory of an event; recorded
  reasons for why something did *or did not* happen; a cap on catch-up per pass.
- **Worldloom:** every belief stores its source; every model request requires a
  rule-based fallback; failures are recorded data that the planner can react to.
  See its `docs/adr/`.
- **Agent City:** the simulation owns the numbers, the model owns the language.

## Main risks

1. **Personality has no real effect.** Covered by the two-personality test.
2. **Loops and drift over weeks.** Worldloom's agents failed at finding food about
   22 times a day for a month. Run 30-day simulations early and often.
3. **Small models are bland or too agreeable.** Test before building on one; decide
   stance before dialogue.
4. **VRAM is tight** with the desktop running. Keep the 4B model as a fallback.

## How the owner wants to work

- Small, incremental steps with runnable code, commands, tests and explanations.
  No large code dumps.
- Plain explanations: describe a term in ordinary words when it first appears.
- Priorities: believable behaviour, then persistence and memory, independence from
  prompts, local efficiency, maintainability, and visual polish last.
