# Project Brief: A Persistent Autonomous AI Character
1. What I want to build
I want to build a persistent, locally hosted simulated world, beginning
with one autonomous AI character.
The goal is not to make a chatbot with a fictional personality, a
scripted NPC, or a character that waits for me to give it commands. I
want to create an entity that has an ongoing life inside a world:
It has its own identity, personality, history, preferences, values,
strengths, flaws, and limitations.
It has needs, interests, responsibilities, relationships, and goals
of its own.
It can decide what to do without being prompted by me.
It can explore, learn about its surroundings, discover interests,
change its mind, and develop new goals.
It can initiate contact with me or other people in its world.
It can disagree, misunderstand, surprise, ignore, or reject me when
that makes sense for its character and circumstances.
It remembers meaningful events and allows those experiences to
influence its future behaviour.
Its life continues when I am not interacting with it. The world
should not exist only when I open the application.
I want to be able to enter this world and interact with the character as
another person in that world---not as its owner, administrator, or the
centre of its existence.
Important distinction: I am looking for convincing autonomous
behaviour and persistent simulated life, not a claim that the character
is conscious or sentient. The system should be honest about what it is.
2. The experience I am aiming for
The experience should feel like entering a world that was already there
before I arrived and will continue after I leave.
The setting is not fixed yet. It could eventually be: - A fantasy world
with its own cultures, places, history, and social structures. - A world
inspired by the atmosphere of settings such as Teyvat or a magical
pre-industrial society. - A different kind of world, including a
futuristic or cybernetic setting.
Do not begin by building a huge world. Start with a small, coherent
environment that can support believable daily life and meaningful
interactions.
The first character should be sufficiently developed that interacting
with them feels like interacting with an individual rather than querying
a language model. Other people can exist in the background as simulated
entities or world records, but the initial implementation should focus
on making one character work well.
3. Core requirements
3.1 Persistent identity
The character needs a stable identity that survives application restarts
and long periods without interaction.
Store information such as: - Name, age or life stage, background,
occupation, and current circumstances. - Personality traits and
behavioural tendencies. - Beliefs, values, preferences, dislikes, fears,
and ambitions. - Skills, knowledge, and areas of uncertainty. -
Important relationships and the character's understanding of those
relationships. - Personal history and significant experiences.
Personality should guide behaviour, not merely appear in a profile
description. For example, a cautious character should make different
decisions from an impulsive one.
3.2 Autonomous daily life
The character should have a schedule and activities that continue
without user input.
Examples: - Waking up, eating, working, studying, resting, travelling,
or pursuing hobbies. - Choosing between activities when circumstances
change. - Responding to events in the environment. - Making plans and
revising them. - Spending time with other people when appropriate. -
Occasionally doing something unexpected but consistent with their
personality.
Avoid making every action a language-model-generated sentence. Routine
actions should be handled efficiently by simulation logic. Use the model
when judgement, interpretation, planning, or communication is actually
needed.
3.3 Goals and motivation
The character should have: - Short-term goals. - Longer-term
ambitions. - Needs and obligations. - Interests that can emerge through
experience. - Goals that can be completed, abandoned, delayed, or
replaced.
Goals must not be static task lists. The character should be able to
evaluate whether a goal is still relevant and decide what to pursue
next.
Do not give the character an endless stream of artificial thoughts just
to make it appear alive. Its internal activity should be purposeful and
appropriately limited.
3.4 Memory and personal development
The character should remember events selectively.
A useful memory system may distinguish: - Episodic memory: specific
events and experiences. - Semantic memory: facts and knowledge
learned over time. - Social memory: what the character knows about
people, their relationship, and previous interactions. -
Reflections: conclusions or beliefs formed from multiple
experiences.
Memory retrieval should be relevant to the current situation. The
character should not retrieve every memory for every decision.
Experiences should be able to change its opinions, preferences, trust,
relationships, plans, and understanding of the world---but changes
should be gradual and justified by events.
3.5 Independent relationships and communication
The character should not treat me as the only important person in its
life.
It should have a social environment, even if the first version only
simulates a small number of other people in the background. Other people
should have their own circumstances and relationships rather than
existing solely to provide dialogue for the main character.
The character should be able to: - Initiate a conversation when there is
a reason. - Contact me without waiting for me to open a chat. - Remember
previous conversations. - Have different levels of familiarity and trust
with different people. - Maintain relationships when I am absent. -
Communicate naturally without always agreeing or trying to please me.
The system must respect knowledge boundaries. A character should only
know things it has observed, been told, or reasonably inferred. It must
not magically know every event in the world.
3.6 A world that continues while I am away
The world needs a persistent clock and background simulation.
When the application is running, the character and environment should
continue to progress independently of user interaction.
When the application is closed, the system should preserve state. On
restart, it may simulate or reconcile elapsed time in a sensible way. It
must not falsely claim that the character literally experienced every
moment while the computer was off.
Offline catch-up should be plausible and bounded. It should not generate
an enormous amount of pointless activity or consume excessive resources.
3.7 Interaction
Initially, a terminal or simple text interface is enough.
I should be able to: - Talk to the character. - Observe what it is
doing. - Ask about its experiences or plans. - Receive messages it
initiates. - Inspect a limited activity/history log for debugging.
Do not build a graphical world, 3D environment, voice interface, or
elaborate UI before the underlying character simulation is convincing.
4. Technical environment and constraints
This is intended to run primarily on my own PC, with local models where
practical.
Hardware
CPU: AMD Ryzen 5 5600
GPU: AMD Radeon RX 5500 XT, 8 GB VRAM (Navi 14)
RAM: 16 GB
OS: CachyOS Linux
Desktop: KDE Plasma on Wayland
My development background
I have a CSE degree and software development experience. I am
comfortable with: - Kotlin and Android development. - Python and backend
development. - FastAPI. - Next.js and TypeScript. - SQL and common
databases. - Building and debugging applications.
Choose a stack based on reliability and maintainability, not simply
because it is fashionable. Python is familiar and may be convenient for
orchestration, but other languages are acceptable if there is a strong
reason.
Resource constraints
Do not assume that the RX 5500 XT is officially supported by every
local inference runtime.
Investigate current AMD/Vulkan support before choosing an inference
backend.
CPU inference must remain a viable fallback.
16 GB system RAM is a meaningful constraint.
Avoid requiring a large model or multiple concurrently running LLM
instances.
Prefer one shared inference engine and lightweight simulation logic.
Do not run an LLM continuously just to create the appearance of
activity.
A small quantized model may be necessary. Evaluate actual model quality
and resource use on this hardware rather than assuming that a model will
fit or run well.
5. Architecture direction
I want a system in which the world simulation is not dependent on the
LLM inventing everything.
A promising direction is:
World state: structured data describing places, time, events,
objects, and current conditions.
Character state: identity, needs, goals, schedule,
relationships, knowledge, and current situation.
Simulation engine: advances time and handles routine actions
deterministically.
Cognition layer: uses an LLM when the character needs to
interpret a situation, make a meaningful decision, plan, reflect, or
communicate.
Memory system: stores and retrieves relevant events, facts, and
social experiences.
Event log: records important world and character events so
behaviour can be traced and debugged.
Persistence layer: saves state reliably, probably using SQLite
initially.
Interaction layer: provides chat, observation, and
notifications.
Use a single shared LLM inference process where possible. Do not create
one model instance per character.
A possible decision cycle:
Observe the character's current state and relevant world events.
Determine whether a decision is actually needed.
Retrieve only relevant memories and knowledge.
Evaluate current needs, goals, obligations, and personality.
Choose an action or update a plan.
Execute routine actions through simulation logic.
Use the LLM to generate dialogue or reasoning only when appropriate.
Record significant outcomes and update memory/state.
The exact architecture should be researched and justified before
implementation. Avoid overengineering the first version.
6. Initial scope: one character
Do not start with ten agents, a village full of NPCs, a complex economy,
or a large open world.
The first milestone is one character who can:
Exist with a stable identity.
Follow and adapt a daily schedule.
Pursue goals without being prompted.
Make decisions consistent with their personality.
Remember meaningful events.
Develop interests and revise goals over time.
Maintain a persistent state across restarts.
Initiate communication when appropriate.
Continue simulated activity while I am not interacting with them.
Give me evidence of what happened through an inspectable event
history.
The character should be tested over days, not just through a short demo
conversation.
A successful prototype is not one that produces impressive dialogue for
five minutes. It is one whose behaviour remains coherent and develops
plausibly over repeated interactions and long periods.
7. Suggested development milestones
Milestone 1 --- Research and feasibility
Before coding: - Evaluate local inference options for CachyOS and this
AMD GPU. - Identify realistic small models and quantization levels. -
Test inference speed, memory use, and dialogue/decision quality. -
Review existing research and implementations for useful architecture
ideas. - Identify licensing restrictions and distinguish research
prototypes from maintained software.
Deliver a concise recommendation with trade-offs. Do not assume a cloud
API is acceptable as the default.
Milestone 2 --- Minimal persistent character
Build: - One character profile. - SQLite persistence. - World clock. -
Basic needs and schedule. - Simple action selection. - Event history. -
Terminal interface.
At this stage, the character can be simple, but its state must persist
correctly.
Milestone 3 --- Cognition and memory
Add: - LLM-assisted decisions. - Memory storage and retrieval. -
Reflection based on meaningful experiences. - Goal creation, revision,
and completion. - Personality-conditioned decision-making.
Keep routine simulation separate from LLM cognition.
Milestone 4 --- Autonomous life
Add: - Background simulation loop. - Activity selection. - Environmental
events. - Meaningful off-screen activity. - Bounded offline catch-up. -
Notifications or messages initiated by the character.
Milestone 5 --- Social world
Only after the first character is convincing: - Add a small number of
independently simulated people. - Give each their own state, goals,
schedules, and relationships. - Implement conversations and social
events. - Enforce knowledge boundaries. - Allow relationships to evolve
through experience.
Milestone 6 --- Richer world and interface
Only after the simulation works: - Add locations and richer
environmental descriptions. - Consider a visual interface or a
game-engine environment. - Add more complex social and world systems if
they improve the experience.
8. Existing work worth investigating
These are research directions and reference projects, not necessarily
software to install unchanged.
Stanford Generative Agents
Paper: https://arxiv.org/abs/2304.03442
A foundational research project demonstrating agents with memory,
reflection, planning, daily routines, and social interaction in a
simulated town. Its memory and planning architecture is particularly
relevant.
Xeric --- Persistent, Locally-Hosted Simulated Communities
Paper: https://xeric.dev/paper.html
This appears especially relevant to the local-first and persistent-world
direction. It describes a simulated community with a persistent runtime,
local model use, scheduled/background activity, independent contact
initiation, and explicit knowledge boundaries.
Investigate its source repository, license, implementation quality,
dependencies, model requirements, and whether it can realistically run
on my hardware. Treat its claims as project-author claims until
independently verified. Do not assume it is a polished or
production-ready application.
Emergence World
Website: https://world.emergence.ai
A large-scale experiment involving autonomous agents with personalities,
professions, memories, goals, relationships, and a persistent shared
world. Useful for understanding emergent social behaviour and
long-horizon simulation. Check its current license and hosted-model
dependencies; it may not be suitable for direct local use.
Worldloom
Repository: https://github.com/IotA-asce/worldloom
An experimental TypeScript framework for persistent AI agents in a
shared simulated environment. Worth examining for its world-state,
agent-loop, memory, and event-ledger ideas. Verify current maturity and
implementation before relying on it.
Project Sid
Paper: https://arxiv.org/abs/2411.00114
Research on large-scale societies of AI agents in Minecraft. Useful for
understanding social simulation, roles, governance, and emergent
behaviour, but not a direct starting point for this one-character
prototype.
9. Design principles and things to avoid
Do not make the character a people-pleasing assistant wearing a
fictional name.
Do not make every interaction revolve around me.
Do not make the character constantly narrate its thoughts.
Do not confuse random behaviour with autonomy.
Do not give it knowledge it could not reasonably possess.
Do not make personality a static prompt that has no effect on
decisions.
Do not rely on the LLM to manage every tiny action.
Do not use an expensive cloud model for every simulation tick.
Do not create multiple model instances unnecessarily.
Do not claim consciousness, feelings, or subjective experience as
fact.
Do not build a large visual world before the simulation itself
works.
Do not prioritise a flashy demo over long-term consistency,
persistence, and debuggability.
The system should be inspectable. I want to understand why the character
took an action, which memories or goals influenced it, and what state
changed. Keep a useful event trail without exposing every internal token
or generating fake introspection.
10. What I want from you (Claude)
Act as a technical research partner and software architect. Help me turn
this into a working project in careful stages.
Start by doing the following:
Restate the core technical problem in your own words, briefly.
Research the current state of the projects and tools listed above.
Verify links, licenses, repositories, installation instructions, and
local-model compatibility. Do not rely only on project descriptions.
Evaluate realistic local LLM runtimes and models for my CachyOS +
Ryzen 5 5600 + RX 5500 XT 8 GB + 16 GB RAM setup. Clearly
distinguish confirmed support from experimental workarounds.
Compare whether we should adapt an existing project (especially
Xeric or Worldloom) or build a smaller system ourselves.
Recommend a minimal architecture for the single-character
prototype, with a clear reason for each component.
Propose a first implementation milestone that can be built and
tested locally.
Do not immediately dump a huge codebase. First establish the technical
direction, identify risks, and make a small plan. Then guide
implementation incrementally, with runnable code, commands, tests, and
explanations.
The priority order is:
Believable and consistent autonomous character behaviour.
Persistence and memory.
Independence from user prompts.
Local operation and resource efficiency.
Maintainable architecture.
Visual polish.
The central question is not "How do I make an AI NPC talk?" It is:
How do I create one persistent simulated person whose life, goals,
memories, and decisions continue to develop independently of my
interaction, within the limits of my local hardware?

## Alice (agreed 1 January 2027)

The character is now **Alice**. "She" is the right pronoun. Tam was the stand-in.

- **Who she is:** jolly, understanding, teasing, cheeky, caring, friendly, close.
- **Us:** school friends. The user moved away later; she stayed. This backstory is provisional.
- **What she feels towards the user:** a best friend. She shares news, misses them, nudges, teases,
  follows up, and cares how they are.
- **How often she texts:** no fixed rate. Some days nothing, some days a hundred, for reasons in her life.
- **Silence:** she may stop texting, but she remembers what was not answered. When a reply comes, it
  changes something, depending on the delay, the warmth and the reason.
- **Forgiving:** usually needs some time to begin with, sometimes over at once. It depends on the situation.
- **Change:** all of this is a starting point. Her nature and feelings evolve with her life and the friendship.
- **For now:** everything stays inside the engine, on the engine's fast time. Real texting and real time come later.
- **The body is a framework.** It holds nobody. Character, world and life stay outside it, so another person can be plugged in.
  One folder is one person; a new one is made by cloning the folder without the life.
- **Voice can change at any time. Nature is set at birth** and is only changed by what they live through.
