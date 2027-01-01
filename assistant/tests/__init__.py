"""Tests for one person's body. PERSON=marco chooses another folder than alice."""

import os
import sys
from pathlib import Path

PERSON = Path(__file__).resolve().parent.parent / os.environ.get("PERSON", "alice")
sys.path.insert(0, str(PERSON))

from body.diary import store  # noqa: E402

connect = store.connect


def connect_without_waiting(path):
    """Waiting for the disk only matters in a power cut, and no test cuts the power."""
    db = connect(path)
    db.autocommit = True
    db.execute("PRAGMA synchronous = OFF")
    db.autocommit = False
    return db


store.connect = connect_without_waiting
