"""Repeatable chance.

Every draw is named after what it is for, so adding a new draw somewhere never
changes the others. Only random() is used: Python keeps it stable across versions.
"""

import random


def draw(seed, *purpose):
    return random.Random(":".join(map(str, (seed, *purpose)))).random()
