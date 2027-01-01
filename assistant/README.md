# People in folders

Simulated people living day by day, with no language model. Plain Python 3.12 or later, nothing to install.
Their feelings are simulated: numbers with causes, not real feelings.

**One folder is one whole person.**

```
alice/
  body/        the framework. The same for everyone, and holds nobody's name or words
  character/   who.toml: who they are at birth.  voice.toml: how they put things
  world/       town.toml: where they live, who else is there, what can be done
  life/        life.db: everything they have lived. Theirs alone
  start        the command that runs them (start.cmd is the same, for Windows)
```

| Folder | What |
|---|---|
| `alice/` | Your best friend |
| `marco/` | An example of someone very different, a grumpy old fisherman. His life has not begun |
| `tests/` | `sh run_tests.sh` runs them all, in 30 seconds to a few minutes. On Windows, use Git Bash |

## Spend time with someone

Go into their folder, or use the full path to their `start`. When you are not running them, their time stands still.
Use single quotes around messages: inside double quotes, the terminal replaces `!!` with your last command.
In PowerShell, avoid double quotes inside a message, and write a single word containing `<`, `>` or `&` as `'"<3"'`.

| Command | Does |
|---|---|
| `./start run --days 1` | Lives one more day, pausing at every text. `--no-pause` keeps going |
| `./start texts` | The texts between you, last seven days |
| `./start say 'haha no way' --tone warm` | Writes to them, and waits for an answer |
| `./start say 'interview soon!' --plan 'the interview' --in 3` | Tells them about something coming up; they ask how it went |
| `./start memories` | What they remember and what life has taught them |
| `./start memories 'the boat'` | What comes to mind when you mention something |
| `./start us` | How they feel about you, and why |
| `./start goals` | Their wants, goals, and how they turned out |
| `./start status` | What they are doing now, and their mood |
| `./start log --day 3 --days 2` | Everything that happened on days 3 and 4 |
| `./start why 42` | Why event #42 happened |
| `./start report` | Time use and warning signs |

They cannot read free text yet, so `--tone` says how you mean it: `warm`, `flat`, `sorry`, `hard_time` or `good_news`.
If you run many days without writing, you are ignoring them for that long.

## Make someone new

1. `alice/start clone sam` copies everything except the life.
2. Edit `sam/character/` and `sam/world/`.
3. `sam/start new` begins the life. It first checks that nothing is missing, and says what is.

**Changing someone later.** Their voice can change at any time: edit `voice.toml`, then `./start refresh`.
Their nature is set at birth. After that, only what they live through changes them.

**Improving the body.** Replace the whole `body/` folder with the newer one. Older lives open in a newer body.

**Trying things out.** `./start --save /tmp/trial.db new --pretend-you attentive` begins a separate trial life, in which
a pretend friend answers for you, so months take seconds. Others: `busy`, `cold`, `silent`, `gone_sorry`,
`gone_reason`, `gone_casual`. Use the same `--save` with the other commands. `--seed 2` gives another life.

## How a person works

Written here about Alice; it is the same for everyone.

**Each moment.** She lists what she could do, removes the impossible, scores the rest and picks among the best.

**Goals.** She has four lasting wants: independence, craft, curiosity and belonging. A goal is one way of
meeting them. About once a week she weighs what to take up, including nothing.

- Success fills the want and builds confidence, so bigger goals become thinkable.
- Failure leaves the want empty and dents confidence, so something easier, or another way, looks better.
- Enthusiasm only recovers when there is progress. She can give up, set aside, and try again later.
- Finished goals change life: a chess set can be played with, own tools earn more, a boat can be rowed.

**You.** Several times a day she looks at her phone and weighs reasons to text: news, missing you, worry,
a playful mood. How talkative she is varies by day, so some days have no texts and some have dozens.

- Every piece of news is something that really happened to her.
- Silence becomes a feeling with a cause. It fades slowly by itself, and faster when you make up for it.
- She learns how long you usually take to answer.
- What your reply changes depends on the delay, the tone, the reason, and what you missed.
- Closeness, trust, teasing and how easily she forgives all shift with experience.

**Memory.** Everything that happens stays in a full diary. While she sleeps, the day is tidied:

- What mattered becomes a memory, linked to the real event. Small ones fade in weeks, big ones over months.
- Recalling a memory makes it last. Mentioning something can bring back one that had faded.
- Patterns become lessons, such as "when something matters, you're there". She can change her mind.
- Recall only looks at a limited handful, so it costs the same however long she has lived.

`./start brief` shows everything a language model would be given to speak as her: under 4,500 characters.
A year takes about 14 MB.

## The body

| Part | Job |
|---|---|
| `vitals/` | Hunger, rest, company and fun; falling ill |
| `senses/` | Looking at the phone, reading what you wrote, noticing things nearby |
| `heart/` | Feelings, the friendship, closeness to others, lasting wants, what silence does |
| `brain/` | Memories, lessons, goals, everyday choices, deciding to text; tidying the day during sleep |
| `hands/` | Doing things: starting and finishing actions, working on goals |
| `voice/` | Turning what is meant into words. A language model will plug in here and in `senses/` |
| `nerves/` | Connects the parts, one moment at a time |
| `outside/` | What is not the person: clock, chance, weather, who is where, the pretend friend |
| `diary/` | Saving. One SQLite file, one complete step at a time |
| `doctor/` | Looking inside, the commands, and the check before birth |

## Not here yet

- Understanding what you write, and her own wording: both need the language model
- Drawing lessons from what you tell her: she keeps your words, but does not understand them
- Her own late replies, and apologising to you
- Goals that nobody wrote into the world file
- Real texting and real time
