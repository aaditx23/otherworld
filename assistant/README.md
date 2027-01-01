# People in folders

Simulated people living day by day, with no language model. Plain Python 3.12 or later, nothing to install.
Only making someone new by talking uses a model.
Their feelings are simulated: numbers with causes, not real feelings.

**One folder is one whole person.**

```
alice/
  body/        the framework. The same for everyone, and holds nobody's name or words
  character/   who.toml: who they are at birth.  past.toml: what made them.  heart.toml: how they feel
               things differently.  voice.toml: how they put things.  looks.toml: what they look like.
               clothes.toml: what they own and like to wear
  world/       town.toml: where they live, who else is there, what can be done
  life/        life.db: everything they have lived. Theirs alone
  start        the command that runs them (start.cmd is the same, for Windows)
```

| Folder | What |
|---|---|
| `alice/` | Your best friend |
| `marco/` | An example of someone very different, a grumpy old fisherman. His life has not begun |
| `maker/` | Makes someone new out of a description. Started with `./create` |
| `tests/` | `sh run_tests.sh` runs them all, in a minute or two. On Windows, use Git Bash |

## Spend time with someone

Go into their folder, or use the full path to their `start`. When you are not running them, their time stands still.
Use single quotes around messages: inside double quotes, the terminal replaces `!!` with your last command.
In PowerShell, avoid double quotes inside a message, and write a single word containing `<`, `>` or `&` as `'"<3"'`.
To send the output on through a `|` in PowerShell, or to use a full path, write `start.cmd`.

| Command | Does |
|---|---|
| `./start run --days 1` | Lives one more day, pausing at every text. `--no-pause` keeps going |
| `./start texts` | The texts between you, last seven days |
| `./start say 'haha no way' --tone warm` | Writes to them, and waits for an answer |
| `./start say 'are you really ok?' --tone ask` | Asks how they really are. They may still say they are fine |
| `./start say 'interview soon!' --plan 'the interview' --in 3` | Tells them about something coming up; they ask how it went |
| `./start memories` | What they remember and what life has taught them |
| `./start memories 'the boat'` | What comes to mind when you mention something |
| `./start us` | How they feel about you, and why |
| `./start heart` | What they feel now and why, and what went on inside lately. `--days 30` looks further back |
| `./start sides` | Their good and bad sides, what brought them out, and how they moved |
| `./start secrets` | What they did and are not proud of, and who knows |
| `./start nature` | Who they are by now, next to who they were at birth, and what changed them |
| `./start mirror` | What they see in front of a mirror right now, head to toe |
| `./start clothes` | What they have on, everything they own, their taste and how it moved |
| `./start past` | What happened before this life, what it left behind, and what they have told you |
| `./start goals` | Their wants, goals, and how they turned out |
| `./start status` | What they are doing now, and their mood |
| `./start log --day 3 --days 2` | Everything that happened on days 3 and 4 |
| `./start why 42` | Why event #42 happened |
| `./start report` | Time use and warning signs |

They cannot read free text yet, so `--tone` says how you mean it: `warm`, `flat`, `sorry`, `hard_time`, `good_news` or `ask`.
If you run many days without writing, you are ignoring them for that long.

## Make someone new

**By talking.** Run `./create` in this folder, and describe them in your own words. It asks about what is missing, one question at a time, writes
everything down, and shows you who it has become, with what was made up. Say what is wrong until it is them. They then get a folder of their own.

| | |
|---|---|
| `./create` | Begins, or goes on where you stopped. `--new` begins someone else |
| `./create --from mina.txt` | Takes the description from a file |
| `./create --llm claude` | Lets Claude help, through the `claude` program and your own account. **What you write is then sent to Anthropic** |
| Enter, `enough`, `stop` | While it asks: leave it to the model, no more questions, go on another day |

- It needs a language model. By default that is Qwen3.5-9B-RP-Uncensored in LM Studio on this computer. Start its server first, with
  `lms server start --port 1234`. For `llama-server` or Ollama, change the address in `maker/llm.toml`. Without one, it says so before you start typing.
- You are needed for the first ten minutes: the questions, and then who it thinks they are. Correct that well, because everything else is built on it.
  The rest takes about half an hour on a laptop without a real graphics card, and runs alone.
- A better model makes a better person. Small ones invent more cliches, so read the draft twice.
- It gives them one workplace of their own in town and small moments that fit their life. Everybody is at least 18.
- Try them in a life that does not count first. The commands are shown at the end. Until their real life begins, every file can be changed by hand.
- Describing a real person? This repository is public, so their folder is too, once you commit and push it. Drafts stay on your computer.

**By hand.**

1. `alice/start clone sam` copies everything except the life.
2. Edit `sam/character/` and `sam/world/`.
3. `sam/start new` begins the life. It first checks that nothing is missing, and says what is.

**Changing someone later.** Their voice can change at any time: edit `voice.toml`, then `./start refresh`.
Their nature and past are set at birth. After that, only what they live through changes them.

**Shaping how someone feels.** Everyone shares the base in `body/heart/base/`. Do not change it for one person: write what is
different about them in `character/heart.toml`, in the same form. It is optional, and every part can be changed, added or switched off.

| Part | The base holds | Example in heart.toml |
|---|---|---|
| `feelings` | 26 feelings: how long each lasts, who feels it more, what it makes someone want | `[feelings.angry]` with `lasts = 0.3` flares up and is over |
| `meanings` | What the same thing can mean to someone, such as an unanswered text | `[meanings.let_down.drifting_away]` adds a way to take it |
| `sides` | 16 good and bad sides: who has more of them, what makes them grow | `[sides.temper]` with `level = 0.65` |
| `stirs` | How one feeling can lead to another, or two can mix | `[stirs.anger_to_guilt]` with `off = true` never feels bad about it |
| `showing` | What people do with a feeling when someone is there: say it, joke, seem fine and so on | `[showing.joke]` with `usual = 0.5` jokes about everything |

**What they look like and wear.** `character/looks.toml` describes every part of the body, from hair to feet: what anyone would see, how they
like it (-1 to 1), and what goes through their head about it. Marks and scars come with their story. `character/clothes.toml` holds
their taste in colours, styles and kinds of clothes, and what hangs in the wardrobe on day one. Leave something out, and their traits decide.
After birth it is all theirs. What everyone shares is in `body/looks/base/`, in the same form as above. Both files are optional.
An older life gets a body with `./start refresh --body`. That cannot be undone, so try it on a copy first.

**Recreating someone you know from a story.** Go by what they do, not by what people say about them. In `who.toml`, put in
their traits, what they would never do (`never`), what scares them, and how they are with the few people close to them
(`[traits_when_close]`). In `past.toml`, put the handful of moments that made them, and let each one leave a value or a fear
behind. Write the lines in `voice.toml` yourself, in their manner: the repository is public, so no copied dialogue.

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

**Feelings.** When something happens, she first takes it in some way: an unanswered text can mean you are busy, that it did not matter
to you, or that she said too much. Who she is, how much she trusts you, what she already feels, and being tired or hungry all tip it.
The meaning brings the feelings.

- Each feeling has a cause, may be about someone, and fades at its own pace. Anger is over in hours, hurt takes weeks.
- Sometimes one leads to another, or two mix into something new. Mostly nothing follows.
- They pull on her choices: loneliness towards people, curiosity towards something new, shame away from everyone.
- Strong anger can come out at someone who did nothing. Guilt then pulls her back to them until she says sorry.
- Alone with something bad, she may go over it again and again. That wears out after about two weeks.

**Good and bad sides.** She has kindness, honesty and courage in her, and also envy, vanity and cowardice, each with its own amount.
Now and then something happens that could go either way: she finds a mistake nobody else has noticed, or hears people make
fun of a friend. Her sides, values, feelings and the state she is in decide. On a bad day, the worse ones win more often.

- What she does can weigh on her. How much depends on what she believes is right and on who was hurt.
- Doing what she always does changes nothing. Acting unlike herself makes that side grow, and real regret makes it shrink.
- How people treat her moves them too, over months and years.
- The moments themselves are in `world/town.toml`, under `[[crossroads]]`. Add as many as you like.

**Showing and hiding.** What she feels and what you see are two things. For each feeling and each person she says it, plays it down,
jokes about it, says little, gets short, or pretends nothing is wrong. Trust, closeness, her sides, and how hard the feeling is to show decide.
Being ashamed is harder to show than being tired of something, and saying "that hurt" is hardest to the one who did it.

- Saying it takes some of the weight off. Hiding it makes it last longer, and it can slip out: "I typed a whole thing and deleted it".
- You can ask how she really is. It helps, but she may still say she is fine. Lying about it can weigh on her.
- What she is not proud of stays a secret. She may own up to you or someone in town, soon or months later, or never.
- When she opens up, your answer matters: a warm one makes it lighter and builds trust, a flat one costs both.
- The words for it are in `voice.toml`, and the ones for owning up under `[confess]`. What is not there, she never tells you.

**Body and clothes.** She has a body she can look at, and it changes as she lives. Hair grows, work makes hands rough, wounds heal and some
leave a scar. A bad night or a cry can be seen on her the next morning.

- Every morning she washes, or does not, and gets dressed piece by piece. She weighs her taste, what she likes or hides about
  her body, the weather, work or a day off, her mood, what suits her, what goes together and what is clean.
- Some mornings something in the mirror stays with her. The same nose is fine on a good day and too much on a bad one.
- She decides about haircuts, new clothes and mending. A bold haircut is likelier when life is stirred up, and she can regret it.
- People notice: a compliment, a joke, "what happened to your hand". A piece worn on a wonderful day becomes dearer.
- All of this can slowly change her taste and how she likes herself. In some lives much moves, in others hardly anything.
- How much any of it matters is up to them. Marco wears the same jumper until it falls apart.

**Values and fears.** Each adds points for or against certain choices, and `why` shows them. A strong one can rule
something out completely. When an event touches one, it hurts more, and brings back the memory that left it there.

**The past.** A few core memories from before day one. They never fade completely, and mostly stay in the background. When one
comes back, she may tell you about it, if she trusts you enough by then.

**Growing.** Every two weeks, what happened pushes her traits, tastes, wants, values and fears a little, and her core pulls
them back. One bad day changes next to nothing. Months of the same do, and over years the core itself follows.
No single person can push further than they matter to her, so one good friend makes her warm to *them*, not to everyone.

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
| `senses/` | Looking at the phone, reading what you wrote, noticing things nearby and in themselves |
| `heart/` | Feelings, good and bad sides, what things mean, how feelings stir each other, what is shown or hidden, secrets, temper, the friendship, closeness to others, lasting wants, what silence does; their nature, values and fears |
| `looks/` | The body seen from outside: what it looks like, marks and healing, the mirror, clothes, getting dressed, haircuts, what others say about it |
| `brain/` | Memories, the past, moments that could go either way, growing, lessons, goals, everyday choices, deciding to text; tidying the day during sleep |
| `hands/` | Doing things: starting and finishing actions, working on goals |
| `voice/` | Turning what is meant into words. A language model will plug in here and in `senses/` |
| `nerves/` | Connects the parts, one moment at a time |
| `outside/` | What is not the person: clock, chance, weather, who is where, the pretend friend |
| `diary/` | Saving. One SQLite file, one complete step at a time |
| `doctor/` | Looking inside, the commands, and the check before birth |

## Not here yet

- Understanding what you write, and her own wording: both need the language model
- Drawing lessons from what you tell her: she keeps your words, but does not understand them
- Her own late replies
- Opinions, habits and contradictions that show: they wait in `who.toml` for the language model
- Goals that nobody wrote into the world file
- Real texting and real time
