"""How this character puts things. The words come from their voice file, never from here."""


def say_it(world, part, name, **gaps):
    return world["voice"][part][name].format(**gaps)


def pronouns(world):
    """they, them, their and have, as this character uses them."""
    own = world.get("pronouns", {})
    return {"they": "they", "them": "them", "their": "their", "have": "has" if own.get("they", "they") != "they" else "have", **own}
