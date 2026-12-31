# Character design

What research supports, and what we propose where it is silent.

## 1. Who decides what

| Situation | Decided by |
|---|---|
| Eating, sleeping, walking, routine work | Rules only |
| Choosing between ordinary activities | Rules: score the options, pick a good one |
| Close call on something that matters | Rules offer two to four options; the model may pick |
| Whether to agree, refuse, dodge or lie | Rules, before any words are written |
| The words themselves | Model |
| Looking back on events | Model proposes; rules check it against real events |

**Why so little trust in the model?**

- Left to write daily life, eight models averaged about 96% repeated kinds of action over 40 days, and
  all passed 90% by day 11 ([AutoPersonas](https://arxiv.org/abs/2607.08252)).
- In a 60-day comparison, a design with explicit changing state had 22% near-duplicate actions, against
  61 to 74% for prompting alone ([E2SIM](https://arxiv.org/abs/2611.31641); one run per method).
- In 13 small models (0.6B to 14B), rewording the instructions or changing the option labels often moved
  answers more than changing the persona ([study](https://arxiv.org/abs/2606.03357)).
- Choosing in character is hard even for large models: 65% correct from memories alone, 78% when also
  given the personality profile ([HEART-Bench](https://arxiv.org/abs/2605.30058); one large model for the
  second figure). **So a decision prompt should include both profile and relevant memories.**

## 2. Choosing an action

This is the approach used in The Sims, known as *utility AI*: needs fall over time, each available
action promises to help with some of them, and the character picks from the best-scoring options
([video explainer with transcript](https://amara.org/videos/cVoJS4OdmVql/en/4330642)).

Our proposed score for each option:

```
score = needs it helps      (small needs count little, urgent ones a lot)
      + goals it advances
      + obligations it meets (work, promises)
      + habit                (what they usually do at this hour)
      + interest and novelty
      - effort, travel and risk
      - how recently and how often they did it
```

Personality changes the weights. Then:

- Remove impossible options first, and record why each was impossible.
- Choose randomly among the options close to the best, using the recorded seed. Always taking the top one
  looks robotic.
- Finish or deliberately interrupt an action, so the character does not flicker between two.
- Save every option with its score parts. That record *is* the answer to `why`.
- For basic needs, always keep a dull fallback that cannot fail, such as bread at home.

## 3. Personality

Use the **Big Five**, the standard model in psychology, as numbers from 0 to 1. Earlier work on
storytelling agents also linked these traits to how characters pick plans
([Shirvani and Ware](https://cs.uky.edu/~sgware/reading/papers/shirvani2019plan.pdf)). The specific
effects below are **our proposal**, to be tuned by testing:

| Trait | High | Low |
|---|---|---|
| Openness | Novelty worth more; new interests form faster | Habit worth more |
| Conscientiousness | Obligations and long goals weigh more; plans hold | Puts things off; drops goals sooner |
| Extraversion | Company needed sooner; starts conversations | Recovers alone; company tires them |
| Agreeableness | Dislikes refusing; forgives quickly | Refuses easily; remembers slights |
| Neuroticism | Risk weighs more; bad events linger | Recovers quickly |

Add two or three specific values or fears per character, such as "never borrows money". These make a
person recognisable in a way five numbers cannot.

**The proof:** the same world and seed with two personalities must give visibly different months.

## 4. Mood

Keep a small mood state that fades, plus a slower background mood. One study used a two-hour half-life for
emotion and found better continuity. However, the smallest model tested became *less* believable, by 7 to
26%, when told its emotions directly, apparently by over-acting
([Sentipolis](https://arxiv.org/abs/2601.18027)).

So give a small model **behaviour, not feelings**: "keeps answers short today", not "sadness 0.7".

## 5. Goals and avoiding a stuck life

AutoPersonas names the failure *self-locking*: believable events keep coming, but life circles the same
places, people and unmade decisions. It found that memory alone does not fix this and that random events are
not enough. The authors keep their own fix secret, so these measures are **our proposal**:

- **Every goal has an end.** It has a reason, a way to progress, a review date and a give-up condition.
  At review it continues, changes, pauses or ends.
- **Unmade decisions expire.** After a set number of delays, the world decides instead.
- **Consequences arrive later.** Actions can schedule follow-ups days ahead.
- **The world moves on its own.** Weather, seasons, prices and other people's plans create openings that
  fit the character's situation.
- **Interests grow from experience.** Enjoying something raises interest; neglect lets it fade; strong
  interest can become a goal.
- **Doing the same thing too often loses value.**

## 6. Memory

**Keep the event log complete and permanent.** Memories are the character's own view of some events, and
point back to them.

| Kind | Example | Changes how |
|---|---|---|
| Event | "Rain ruined the market on Tuesday" | Added; fades from use, never deleted |
| Fact | "The miller closes early in winter" | Has a source and confidence; can be wrong |
| Person | "Trusts Ana; owes her a favour" | Shifts gradually after events |
| Reflection | "I say yes too quickly" | Must cite the events behind it |

**Finding memories.** The original recipe still works as a start: score each memory by how recent, how
important and how relevant it is, weighted equally. Recency falls by 0.5% per hour since last use
([Generative Agents](https://arxiv.org/abs/2304.03442)). Two changes for us:

- **Importance comes from rules**, such as effect on goals or relationships, not from asking the model.
- **Relevance starts as plain word search** plus matching people and places. Two 2026 papers report strong
  results from original text and mostly simple search
  ([True Memory](https://arxiv.org/abs/2605.04897), on one SQLite file;
  [SmartSearch](https://arxiv.org/abs/2603.15599)). Both also use extra ranking steps, and authors tested
  their own systems.

Meaning-based search can be added later if word search misses things. Suitable small models are
[EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2) and
[Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B), both Apache-2.0.

**Reflection** happens after enough important events, at most once a day. The original system did it two or
three times a day, which is more than we need. Reject any reflection that names a person, number or event
not found in its sources.

## 7. Conversation without people-pleasing

- Agreeable personas are more sycophantic in small models: the link was significant in 9 of 13 models from
  0.6B to 20B ([ACL 2026](https://aclanthology.org/2026.acl-long.1421.pdf)). Trait wording therefore matters.
- Models flatter more in reply to confident statements than to questions
  ([Ask don't tell](https://arxiv.org/abs/2602.23971)).
- Personas fade over long conversations of 100 turns or more
  ([study](https://arxiv.org/abs/2512.12775)).

Proposed steps for each reply:

1. Work out what the visitor wants: a request, claim, question, or small talk.
2. **Rules choose the stance** from trust, mood, values and current activity.
3. Fetch only what this character knows.
4. The model writes the reply, told the stance as a fact: "She will not lend the cart. She says so briefly."
5. Check that the reply kept the stance and invented no facts. Retry once, then use a plain fallback line.

Rebuild the prompt every turn: who they are first, a few relevant memories, then only recent messages.
Characters can also end a conversation, be busy, or answer later.

## 8. Contacting you first

Only with a reason: news, a promise falling due, a question, a worry, a wish for company. Score the reason
like any action, then apply a daily limit and quiet hours. **You are one person among several** and should
not win every time. If you do not reply, they react in character and carry on.

## 9. How we will know it works

Measured automatically after every 30-day run:

| Measure | Warning sign |
|---|---|
| Failed or abandoned actions per day | Rising, or the same one repeating |
| Hours in a critical need | Any long stretch |
| Share of time per activity, compared between two personalities | Nearly the same |
| Goals finished, changed, dropped and new | No changes for ten days |
| Same decision delayed again | More than about three times |
| New people, places or interests per week | None after the first week |
| Switches between activities per day | Very high: a day in fragments |
| Difference between one day and the next | None: every day identical |

The last two come from a [study of real office activity](https://arxiv.org/abs/2609.01257), where
simulations built on statistics broke days into fragments and made them too alike.

Routine is not failure. People eat breakfast every day. What must not repeat is the *story*: the same
hesitation, the same unfinished plan. Tune limits after seeing the first real runs.
