# Engineering

Python with one SQLite file. Milestone 2 needs nothing beyond Python 3.14, which is installed.

## Storage

| Choice | Reason |
|---|---|
| One SQLite file, version 3.55 (checked here) | Reliable, easy to inspect and back up; text search (FTS5) is built in |
| Write-ahead log mode (`journal_mode=WAL`) | You can read status while the world is running |
| `synchronous=FULL` for normal running | Each saved step survives a power cut |
| `synchronous=NORMAL` for fast test runs | Faster. A power cut may lose the last steps but [does not corrupt the file](https://sqlite.org/pragma.html#pragma_synchronous) |
| `autocommit=False`, set explicitly | Python's [default is due to change](https://docs.python.org/3/library/sqlite3.html) |

**One step, one transaction.** The clock, the character's new state, the event and the decision record
are saved together or not at all. A killed process then resumes from the last complete step, with nothing
lost or doubled. A quick check here confirmed that a failed step leaves no trace.

Starting tables: `world`, `person`, `person_state`, `place`, `event`, `decision`, `goal`, `knowledge`,
`relationship`. Add `memory` and its search index in brief milestone 3.

- `event` rows are only ever added. Each has a cause: the decision or event that led to it.
- `event` also records how it came about: lived while running, or reconstructed after time away.
- You are a row in `person`, like anyone else.
- Store world time as whole minutes since the start. Never use the PC's clock inside the simulation.

## Repeatable runs

Do not keep one long random sequence, because any extra draw changes everything after it. Make a fresh one
for each choice, named after what it is for:

```python
random.Random(f"{seed}:{minute}:{person}:{purpose}").random()
```

This gave identical results in three separate processes here. Python guarantees that `random()` stays the
same across versions but [not its other functions](https://docs.python.org/3/library/random.html#notes-on-reproducibility),
so build choices from `random()` alone. Also sort options before scoring, because database order is not
guaranteed.

Model answers will not repeat exactly, so save each answer and replay the saved one.

## Time

- **Steps follow events, not a fixed tick.** Jump to the next moment something can change. Thirty days
  then takes little work.
- **Needs depend on world time that has passed**, not on how many steps ran.
- **World time never runs backwards.**

**When the PC was off:**

1. Compare the PC's clock with the last saved time.
2. Simulate the gap with rules only, in small saved pieces, marked *reconstructed*.
3. Above a cap, summarise. Suggested: full detail for the last 3 days, day summaries up to 14, one
   summary beyond that.
4. Allow at most one reflection at the end.
5. If you are waiting to talk, answer first and finish catching up afterwards.

The character may say "it has been a quiet week". The log shows honestly how that week was produced.

## Running in the background

A **systemd user service** starts the world at login and restarts it after a crash. Lingering is off on this
PC (checked here), so it stops when you log out, which is fine because catch-up covers the gap. Keeping it
running after logout would need `loginctl enable-linger`; that is your choice.

The model server should be a separate service. If it is missing or stuck, the world carries on and the
character is simply "busy". Use a timeout on every request.

## Notifications

Checked here: Plasma 6.8.4 supports buttons and **typing a reply inside the notification**. This works
through an extra KDE feature called `inline-reply`, not part of the
[common standard](https://specifications.freedesktop.org/notification-spec/latest/), so ask the desktop what
it supports and fall back to a plain message. `notify-send` is enough at first. `python-dbus-fast` is already
installed for replies later.

## First build

This is the brief's milestone 2. Suggested order, each part runnable:

1. Clock, database, event log, `run`, `status`, `log`. Tests: same seed gives the same log; killing it at
   random moments and resuming gives the same log as an unbroken run.
2. Needs, five places, action scoring, `why`. Test: 30 days with no critical need left unmet.
3. Schedule, obligations, two or three goals with review and give-up rules.
4. A second personality and the report from [04-character-design.md](04-character-design.md#9-how-we-will-know-it-works).
   Test: the two lives differ clearly.

"Killing it at random moments" should be a real test that stops the process, not a simulated one.
