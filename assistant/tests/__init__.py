"""Tests for one person's body. PERSON=marco chooses another folder than alice."""

import os
import sys
from pathlib import Path

PERSON = Path(__file__).resolve().parent.parent / os.environ.get("PERSON", "alice")
sys.path.insert(0, str(PERSON))
