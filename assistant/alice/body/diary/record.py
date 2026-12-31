"""Writing history. Events are only ever added, never changed."""

import json
import zlib


def pack(data):
    """Decision records are bulky and repetitive. Packed, they lose nothing and take a quarter of the space."""
    return zlib.compress(json.dumps(data).encode(), 6)


def unpack(stored):
    return json.loads(zlib.decompress(stored) if isinstance(stored, bytes) else stored)


def add_event(db, minute, kind, text, data, decision_id=None, cause_id=None):
    return db.execute(
        "INSERT INTO event (person_id, minute, kind, text, data, decision_id, cause_id) VALUES (1, ?, ?, ?, ?, ?, ?)",
        (minute, kind, text, json.dumps(data), decision_id, cause_id),
    ).lastrowid
