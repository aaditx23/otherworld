"""How changes in taste and self-image are put into words."""

from body.looks.own import SELF, a_piece, body_of


def how_it_changed(world, profile, part, name, more):
    if part == "taste":
        group, _, which = name.partition(":")
        called = which.replace("_", " ")
        what = {"colour": f"wearing {called}", "style": f"{called} clothes", "kind": f"wearing {a_piece(profile, which)}"}[group]
        return f"has come to like {what} {'more' if more else 'less'}"
    if name in SELF:
        their = world.get("pronouns", {}).get("their", "their")
        return {"at_ease": f"feels {'more' if more else 'less'} at home in {their} own skin", "cares": f"cares {'more' if more else 'less'} about how things look"}[name]
    return f"has come to like {world.get('pronouns', {}).get('their', 'their')} {body_of(profile).get(name, {}).get('called', name)} {'more' if more else 'less'}"
