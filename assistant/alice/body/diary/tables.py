"""How a life is stored. Later parts were added later, so older lives gain them when opened."""

SCHEMA = """
CREATE TABLE world (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    seed TEXT NOT NULL,
    minute INTEGER NOT NULL,          -- how far the world has been lived
    content TEXT NOT NULL             -- the world, and the character's words for it
);
CREATE TABLE person (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    profile TEXT NOT NULL             -- the character file as it was at creation
);
CREATE TABLE person_state (
    person_id INTEGER PRIMARY KEY REFERENCES person(id),
    minute INTEGER NOT NULL,          -- when these values were true
    place TEXT NOT NULL,
    coins INTEGER NOT NULL,
    needs TEXT NOT NULL,
    doing TEXT                        -- the current action, or NULL when free
);
CREATE TABLE decision (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    situation TEXT NOT NULL,
    options TEXT NOT NULL,            -- every option, its score parts, or why not
    chosen TEXT NOT NULL
);
CREATE TABLE event (                  -- only ever added to
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    data TEXT NOT NULL,
    decision_id INTEGER REFERENCES decision(id),
    cause_id INTEGER REFERENCES event(id),
    origin TEXT NOT NULL DEFAULT 'lived'   -- later also 'reconstructed'
);
CREATE INDEX event_by_time ON event (person_id, minute);
"""
# Goals, and what is needed to work on them.
GOAL_SCHEMA = """
CREATE TABLE goal (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    skill TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL,             -- active, finished or dropped
    motivation REAL NOT NULL,
    step INTEGER NOT NULL,            -- how many steps are finished
    hours REAL NOT NULL,              -- good study put into the current step
    review_at INTEGER NOT NULL,
    reviewed_total REAL NOT NULL,     -- study counted at the last review
    event_id INTEGER NOT NULL REFERENCES event(id),
    ended INTEGER
);
CREATE TABLE knowledge (              -- only ever added to; the newest fact counts
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    about TEXT NOT NULL,
    topic TEXT NOT NULL,
    value TEXT NOT NULL,
    source TEXT NOT NULL,             -- how they know: saw it, told by someone, ...
    event_id INTEGER REFERENCES event(id)
);
CREATE INDEX event_by_cause ON event (cause_id);
CREATE TABLE belonging (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    item TEXT NOT NULL,
    minute INTEGER NOT NULL,
    event_id INTEGER NOT NULL REFERENCES event(id)
);
CREATE TABLE practice (
    id INTEGER PRIMARY KEY,
    goal_id INTEGER NOT NULL REFERENCES goal(id),
    minute INTEGER NOT NULL,
    way TEXT NOT NULL,
    step INTEGER NOT NULL,
    minutes INTEGER NOT NULL,
    gain REAL NOT NULL,               -- worth this many hours with a decent book
    stuck INTEGER NOT NULL
);
CREATE INDEX practice_by_goal ON practice (goal_id, step);
"""
# Several goals over a life, the wants behind them, and other people.
WANT_SCHEMA = """
ALTER TABLE goal ADD COLUMN name TEXT NOT NULL DEFAULT 'learn_math';
ALTER TABLE goal ADD COLUMN kind TEXT NOT NULL DEFAULT 'learn';
CREATE TABLE inner_level (            -- wants and confidence, 0 to 1
    person_id INTEGER NOT NULL REFERENCES person(id),
    name TEXT NOT NULL,
    level REAL NOT NULL,
    minute INTEGER NOT NULL,          -- when that level was true
    PRIMARY KEY (person_id, name)
);
CREATE TABLE relationship (
    person_id INTEGER NOT NULL REFERENCES person(id),
    other TEXT NOT NULL,
    closeness REAL NOT NULL,          -- 0 stranger, 1 inseparable
    minute INTEGER NOT NULL,
    PRIMARY KEY (person_id, other)
);
CREATE INDEX event_by_kind ON event (kind, minute);
"""
# You: the bond, feelings, things to tell, and every text.
FRIEND_SCHEMA = """
CREATE TABLE bond (                   -- how the friendship looks from this side, 0 to 1
    person_id INTEGER NOT NULL REFERENCES person(id),
    name TEXT NOT NULL,
    level REAL NOT NULL,
    minute INTEGER NOT NULL,
    PRIMARY KEY (person_id, name)
);
CREATE TABLE phone (
    person_id INTEGER PRIMARY KEY REFERENCES person(id),
    next_look INTEGER NOT NULL,
    seen_event INTEGER NOT NULL,      -- events up to here have become news
    chat_left INTEGER NOT NULL,       -- how much more chatting there is time for now
    started INTEGER NOT NULL
);
CREATE TABLE feeling (                -- each one has a cause, and halves every half_life days
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    name TEXT NOT NULL,
    strength REAL NOT NULL,
    half_life REAL NOT NULL,
    why TEXT NOT NULL,
    event_id INTEGER REFERENCES event(id)
);
CREATE TABLE news (                   -- things worth telling
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    event_id INTEGER NOT NULL REFERENCES event(id),
    minute INTEGER NOT NULL,
    weight REAL NOT NULL,
    good INTEGER NOT NULL,
    words TEXT NOT NULL,
    told_at INTEGER,                  -- when you were texted about it
    heard_at INTEGER,                 -- when you answered
    told_other TEXT,                  -- who else heard it
    let_go INTEGER NOT NULL DEFAULT 0,
    saved INTEGER NOT NULL DEFAULT 0  -- kept to tell you when you came back
);
CREATE TABLE text (
    id INTEGER PRIMARY KEY,
    minute INTEGER NOT NULL,
    sender TEXT NOT NULL,             -- me (the character) or you
    kind TEXT NOT NULL,               -- why it was written, or how you sounded
    words TEXT NOT NULL,
    voice TEXT, line INTEGER,         -- which wording was used
    news_id INTEGER REFERENCES news(id),
    wait INTEGER,                     -- how long this had been waited for
    read_at INTEGER,
    event_id INTEGER REFERENCES event(id)
);
CREATE TABLE coming (id INTEGER PRIMARY KEY, minute INTEGER NOT NULL, tone TEXT NOT NULL, words TEXT NOT NULL);
CREATE INDEX text_by_time ON text (sender, minute);
"""
# The character's own view of what happened, and what it taught them.
MEMORY_SCHEMA = """
CREATE TABLE memory (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    words TEXT NOT NULL,              -- as the character would say it
    about TEXT NOT NULL,              -- words to find it by
    importance REAL NOT NULL,
    tone INTEGER NOT NULL,            -- 1 good, -1 bad
    event_id INTEGER NOT NULL REFERENCES event(id),
    recalled_at INTEGER NOT NULL,     -- the last time it came to mind
    recalls INTEGER NOT NULL
);
CREATE VIRTUAL TABLE memory_words USING fts5(words, about, tokenize = 'porter unicode61');
CREATE TABLE lesson (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    about TEXT NOT NULL,              -- you, me, or someone in town
    topic TEXT NOT NULL,
    words TEXT NOT NULL,
    verdict REAL NOT NULL,            -- 1 reassuring, -1 discouraging
    strength REAL NOT NULL,
    sources TEXT NOT NULL,            -- the events behind it
    replaced_at INTEGER               -- when a better lesson took its place
);
CREATE TABLE memory_state (person_id INTEGER PRIMARY KEY, seen_event INTEGER NOT NULL, last_night INTEGER NOT NULL);
CREATE TABLE your_plan (              -- things you said were coming up
    id INTEGER PRIMARY KEY,
    words TEXT NOT NULL,
    due INTEGER NOT NULL,
    event_id INTEGER NOT NULL REFERENCES event(id),
    asked_at INTEGER
);
ALTER TABLE coming ADD COLUMN plan TEXT;
ALTER TABLE coming ADD COLUMN plan_days INTEGER;
CREATE INDEX memory_by_words ON memory (words);
CREATE INDEX memory_by_time ON memory (minute);
CREATE INDEX memory_by_importance ON memory (importance);
CREATE INDEX memory_by_recall ON memory (recalled_at);
CREATE INDEX text_unread ON text (id) WHERE sender = 'you' AND read_at IS NULL;
CREATE INDEX text_by_kind ON text (sender, kind, minute);
"""
# Who the character is by now, how that came about, and memories from before this life.
# core: part of who they are, so it never fades completely. guard: how much trust it takes to tell you.
NATURE_SCHEMA = """
ALTER TABLE memory ADD COLUMN core INTEGER NOT NULL DEFAULT 0;
ALTER TABLE memory ADD COLUMN guard REAL NOT NULL DEFAULT 0;
CREATE TABLE nature (
    person_id INTEGER NOT NULL REFERENCES person(id),
    part TEXT NOT NULL,               -- traits, wants, likes, values, fears or self
    name TEXT NOT NULL,
    start REAL NOT NULL,              -- at birth
    core REAL NOT NULL,               -- what it keeps returning to; moves only over years
    level REAL NOT NULL,              -- now
    noted REAL NOT NULL,              -- when a change was last big enough to notice
    minute INTEGER NOT NULL,          -- the last look back
    seen_event INTEGER NOT NULL,
    PRIMARY KEY (person_id, part, name)
);
CREATE TABLE growth (                 -- every push, with what was behind it
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    part TEXT NOT NULL,
    name TEXT NOT NULL,
    change REAL NOT NULL,
    level REAL NOT NULL,
    why TEXT NOT NULL,
    sources TEXT NOT NULL             -- the events behind it
);
CREATE INDEX growth_by_part ON growth (part, name);
"""
# Feelings that know whom they are about, how something was taken, and which feeling they came from.
# against: held against the person it is about. stir: which link in heart/base/stirs.toml led here.
HEART_SCHEMA = """
ALTER TABLE feeling ADD COLUMN about TEXT;
ALTER TABLE feeling ADD COLUMN pleasant REAL NOT NULL DEFAULT 0;
ALTER TABLE feeling ADD COLUMN against REAL NOT NULL DEFAULT 0;
ALTER TABLE feeling ADD COLUMN meaning TEXT;
ALTER TABLE feeling ADD COLUMN parent INTEGER REFERENCES feeling(id);
ALTER TABLE feeling ADD COLUMN stir TEXT;
ALTER TABLE feeling ADD COLUMN depth INTEGER NOT NULL DEFAULT 0;
ALTER TABLE feeling ADD COLUMN gone_at INTEGER NOT NULL DEFAULT 0;
CREATE INDEX feeling_by_end ON feeling (gone_at);
CREATE INDEX feeling_by_parent ON feeling (parent);
"""
# What others get to see, and what they do not know.
FACE_SCHEMA = """
CREATE TABLE shown (                  -- what one person was shown of one feeling; the newest counts
    id INTEGER PRIMARY KEY,
    feeling_id INTEGER NOT NULL REFERENCES feeling(id),
    person TEXT NOT NULL,             -- you, or someone in town
    minute INTEGER NOT NULL,
    way TEXT NOT NULL,                -- from heart/base/showing.toml
    shows REAL NOT NULL,              -- 0 hidden, 1 told as it is
    event_id INTEGER NOT NULL REFERENCES event(id)
);
CREATE INDEX shown_by_feeling ON shown (feeling_id);
CREATE INDEX shown_by_person ON shown (person, feeling_id);
CREATE TABLE secret (                 -- something done that weighs on them
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    event_id INTEGER NOT NULL REFERENCES event(id),
    minute INTEGER NOT NULL,
    weight REAL NOT NULL,
    words TEXT                        -- how they would tell you, or NULL if they never would
);
CREATE TABLE told (
    secret_id INTEGER NOT NULL REFERENCES secret(id),
    person TEXT NOT NULL,
    minute INTEGER NOT NULL,
    event_id INTEGER NOT NULL REFERENCES event(id),
    PRIMARY KEY (secret_id, person)
);
"""
# The body they can see, and what they put on it. Only for lives that have looks.
LOOKS_SCHEMA = """
CREATE TABLE figure (                 -- what changes about a body: hair in centimetres, weight against usual, and so on
    person_id INTEGER NOT NULL REFERENCES person(id),
    name TEXT NOT NULL,
    level REAL NOT NULL,
    minute INTEGER NOT NULL,          -- when that level was true
    PRIMARY KEY (person_id, name)
);
CREATE TABLE mark (                   -- cuts, bruises and scars, each with its story
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    part TEXT NOT NULL,
    kind TEXT NOT NULL,
    words TEXT NOT NULL,
    story TEXT,
    minute INTEGER NOT NULL,
    heals_at INTEGER,                 -- NULL: it stays
    gone_at INTEGER,
    event_id INTEGER REFERENCES event(id)
);
CREATE TABLE garment (
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    what TEXT NOT NULL,
    kind TEXT NOT NULL,
    colour TEXT NOT NULL,
    styles TEXT NOT NULL,
    story TEXT,
    fond REAL NOT NULL,               -- -1 to 1, and it moves with what happens in it
    wear REAL NOT NULL,               -- 0 new, 1 worn through
    size REAL NOT NULL,               -- their weight when they got it
    got INTEGER NOT NULL,
    times INTEGER NOT NULL DEFAULT 0,
    last_worn INTEGER,
    since_wash REAL NOT NULL DEFAULT 0,
    clean_at INTEGER NOT NULL DEFAULT 0,
    mended INTEGER NOT NULL DEFAULT 0,
    gone_at INTEGER,
    gone_why TEXT,
    event_id INTEGER REFERENCES event(id)
);
CREATE TABLE outfit (                 -- every time they got dressed; the newest is what they wear
    id INTEGER PRIMARY KEY,
    person_id INTEGER NOT NULL REFERENCES person(id),
    minute INTEGER NOT NULL,
    pieces TEXT NOT NULL,
    hair TEXT,
    occasion TEXT NOT NULL,
    spoiled TEXT,                     -- wet or dirty
    event_id INTEGER REFERENCES event(id)
);
"""
