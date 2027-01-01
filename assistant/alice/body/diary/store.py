"""One SQLite file per life. Each step is saved completely or not at all."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from body.brain import goals, past
from body.diary.tables import FACE_SCHEMA, FRIEND_SCHEMA, GOAL_SCHEMA, HEART_SCHEMA, LOOKS_SCHEMA, MEMORY_SCHEMA, NATURE_SCHEMA, SCHEMA, WANT_SCHEMA
from body.doctor.birth_check import problems
from body.folder import read_world
from body.heart import friendship, nature
from body.heart.feelings import fades_out
from body.looks import daily

if os.name == "nt":
    import msvcrt
else:
    import fcntl


def run_all(db, script):
    # Not executescript: that would commit half-way through a step.
    for statement in filter(str.strip, script.split(";\n")):
        db.execute(statement)


def move_words_out(db):
    """Older lives kept the character's words in several places, some inside the code. Now they have one voice."""
    content = json.loads(db.execute("SELECT content FROM world").fetchone()[0])
    if "voice" in content:
        return
    newest = read_world(content.get("pretend_you"))
    voice = newest["voice"]
    voice["texts"] |= content.pop("words", {})
    voice["moments"] |= {m["text"]: m.pop("words") for m in content.get("moments", []) if "words" in m}
    content |= {"voice": voice, **{k: newest[k] for k in ("pretend_lines",) if k in newest}}
    db.execute("UPDATE world SET content = ?", (json.dumps(content),))
    db.execute("UPDATE text SET sender = 'me' WHERE sender = 'her'")


def upgrade(db):
    """Bring a file from an earlier version up to date. Only ever adds things."""
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master")}
    with db:
        if "goal" not in tables:
            run_all(db, GOAL_SCHEMA)
        if "inner_level" not in tables:
            run_all(db, WANT_SCHEMA)
        if "phone" not in tables:
            run_all(db, FRIEND_SCHEMA)
        if "memory" not in tables:
            run_all(db, MEMORY_SCHEMA)
        if "nature" not in tables:
            run_all(db, NATURE_SCHEMA)
            nature.begin(db, json.loads(db.execute("SELECT profile FROM person").fetchone()[0]),
                         db.execute("SELECT minute FROM world").fetchone()[0])
        if "gone_at" not in {row["name"] for row in db.execute("PRAGMA table_info(feeling)")}:
            run_all(db, HEART_SCHEMA)
            deepen_feelings(db)
        if "shown" not in tables:
            run_all(db, FACE_SCHEMA)
        if "outfit" not in tables:
            run_all(db, LOOKS_SCHEMA)
        move_words_out(db)


def deepen_feelings(db):
    """Feelings from before they knew whom they were about."""
    for f in db.execute("SELECT * FROM feeling").fetchall():
        yours = f["name"] in ("hurt", "worried", "relieved")
        db.execute("UPDATE feeling SET about = ?, pleasant = ?, against = ?, gone_at = ? WHERE id = ?",
                   ("you" if yours else None, 1 if f["name"] in ("happy", "relieved") else -1, 1 if f["name"] == "hurt" else 0,
                    fades_out(f["minute"], f["strength"], f["half_life"]), f["id"]))


def connect(path):
    db = sqlite3.connect(path, autocommit=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode = WAL")   # others can read while we write
    db.execute("PRAGMA synchronous = FULL")   # a saved step survives a power cut
    db.execute("PRAGMA foreign_keys = ON")
    db.autocommit = False
    return db


def create(path, seed, world, character):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already holds a life")
    found = problems(world, character)
    if found:
        raise ValueError("This life cannot begin yet:\n  " + "\n  ".join(found))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    start = world["start_hour"] * 60
    world = {**world, "pronouns": character.get("pronouns", {"they": "they", "them": "them", "their": "their"})}
    if "job" in character:
        world["actions"] = {**world["actions"], "work": {**world["actions"]["work"], **character["job"]}}
    elif "text" not in world["actions"]["work"]:         # no job, no work
        world["actions"] = {k: v for k, v in world["actions"].items() if k != "work"}
    needs = {name: 0.7 for name in world["needs"]}
    with db:
        run_all(db, SCHEMA + GOAL_SCHEMA + WANT_SCHEMA + FRIEND_SCHEMA + MEMORY_SCHEMA + NATURE_SCHEMA + HEART_SCHEMA + FACE_SCHEMA + LOOKS_SCHEMA)
        db.execute("INSERT INTO world VALUES (1, ?, ?, ?)", (str(seed), start, json.dumps(world)))
        db.execute("INSERT INTO person VALUES (1, ?, ?)", (character["name"], json.dumps(character)))
        db.execute(
            "INSERT INTO person_state VALUES (1, ?, 'home', ?, ?, NULL)",
            (start, character["coins"], json.dumps(needs)),
        )
        past.begin(db, character)
        goals.begin(db, world, character, start)
        nature.begin(db, character, start)
        daily.begin(db, character, start)
        friendship.begin(db, world, character, start)
    return db


def open_world(path):
    if not Path(path).exists():
        raise FileNotFoundError(f"no life at {path} yet; begin one with: ./start new")
    db = connect(path)
    upgrade(db)
    db.rollback()
    return db


@contextmanager
def only_runner(path):
    """Stop two programs from living the same life. Released even if killed."""
    with open(f"{path}.lock", "a") as lock:
        try:
            if os.name == "nt":
                lock.seek(0)        # Windows locks bytes, not files: always the first one
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError):
            raise RuntimeError("this life is already running somewhere else") from None
        yield
