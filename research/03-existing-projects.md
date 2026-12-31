# Existing projects

Licences and dates were checked on GitHub on 1 January 2027. Except where stated, descriptions come
from each project's own documentation and were not tested.

## Conclusion

**Build our own small engine**, as already decided. No project found combines needs, changing goals,
one well-developed character, local running and rule-driven daily life. The closest ones supply good
ideas, listed below.

## Named in the brief

| Project | Licence | Last change | Finding |
|---|---|---|---|
| [Xeric](https://github.com/Gwonk1/xeric) | AGPL-3.0 | Nov 2026 | Closest in spirit. A small local model; fixed weekly schedules; events drawn from a catalogue |
| [Worldloom](https://github.com/IotA-asce/worldloom) | MIT | Dec 2026 | Best engineering reference. Its 30-day runs used rules only |
| [Generative Agents](https://github.com/joonspk-research/generative_agents) | Apache-2.0 | Aug 2024 | Unmaintained. Read the [paper](https://arxiv.org/abs/2304.03442) instead |
| [Emergence World](https://github.com/EmergenceAI/Emergence-World) | Own research-only notice | Oct 2026 | Do not reuse anything from it |
| [Project Sid](https://github.com/altera-al/project-sid) | None | Nov 2024 | Paper only |

## Also found

| Project | Licence | Relevance |
|---|---|---|
| [Agent City](https://github.com/Exile404/Agent-City) | MIT | Many agents on a small local model with rationed calls |
| [Concordia](https://github.com/google-deepmind/concordia) | Apache-2.0 | Active Python library where a "game master" model rules on what happens. Too dependent on the model for us |
| [AI Town](https://github.com/a16z-infra/ai-town) | MIT | Active, runs locally with Ollama. A town of many agents on a TypeScript stack |
| [Heartmorrow](https://github.com/HMDSimDev/heartmorrow) | Unlicense | Local dating simulator where a strict rules engine turns talk into consequences. Centred on the player, which the brief rejects |
| [Thing Sandbox](https://github.com/zebrr/Thing-Sandbox) | README says MIT, no licence file | Characters act without a player, with memory that fades. Needs OpenAI |
| [NPCAgent](https://github.com/PsychoSmiley/NPCAgent) | Apache-2.0 | One small Python file, three agents |
| [DreamEngine](https://github.com/onzag/dreamengine) | AGPL-3.0 | Treats the user as an ordinary character. Its authors call it unfinished |
| [TinyTroupe](https://github.com/microsoft/TinyTroupe) | MIT | Simulated people for research and market studies |

General memory libraries ([Letta](https://github.com/letta-ai/letta),
[Mem0](https://github.com/mem0ai/mem0), [Graphiti](https://github.com/getzep/graphiti)) are active and
Apache-2.0. They serve assistants with large histories and lean on a model to write memories. One
character with a few thousand events does not need them.

## Ideas to borrow

Take ideas, not code, from the AGPL projects (Xeric and DreamEngine), unless this project is to be
AGPL too.

**From Xeric** ([paper](https://xeric.dev/paper.html))

- **Decide what happened before asking the model to describe it.** The engine picks the kind of event
  and who was there.
- **Each hour is processed once.** Running the same hour twice changes nothing, so crashes are harmless.
- **Catch-up is limited per pass**, and someone waiting for a reply goes first.
- **"Why did nothing happen?" is also recorded**, not just why something did.
- **Two people remember one event differently**, and near-identical memories are rejected.
- **Nightly tidy-up**: old memories become a few lasting facts. Every fact links to its sources,
  promises and deaths are never merged, and originals are never deleted.
- **What we should avoid:** by default it learns what the player engages with and bends the world that way.

**From Worldloom** ([design records](https://github.com/IotA-asce/worldloom/tree/HEAD/docs/adr))

- **Knowledge belongs to a person.** Every lookup requires saying whose knowledge it is, so there is no
  easy way to read everyone's. A test checks this.
- **Every known thing has a source**: seen, told by someone, or worked out.
- **Needs follow world time, not the number of updates**, so a slow computer does not slow hunger.
- **Its food problem is our warning.** In its first 30-day run, 58% of finished food goals were
  abandoned. Eating carried food first, then trying remembered places, cut that to 29%
  ([comparison](https://github.com/IotA-asce/worldloom/blob/HEAD/docs/foraging-soak-comparison.md)).
  Simple fallbacks for basic needs matter more than clever planning.
