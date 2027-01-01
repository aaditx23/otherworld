"""The shapes an answer can have, as JSON schemas, and making an answer fit one."""

import json


def text(hint="", most=400, default=None):
    return {"type": "string", "maxLength": most} | ({"description": hint} if hint else {}) | ({"default": default} if default is not None else {})


def number(least, most, hint=""):
    return {"type": "integer", "minimum": least, "maximum": most} | ({"description": hint} if hint else {})


def yes_or_no(hint=""):
    return {"type": "boolean"} | ({"description": hint} if hint else {})


def one_of(names, hint="", default=None):
    return {"type": "string", "enum": list(names)} | ({"description": hint} if hint else {}) | ({"default": default} if default is not None else {})


def some(item, least=0, most=6, hint=""):
    return {"type": "array", "items": item, "minItems": least, "maxItems": most} | ({"description": hint} if hint else {})


def parts(**each):
    return {"type": "object", "properties": each, "required": list(each), "additionalProperties": False}


def fit(shape, value, where="the answer"):
    """The value as far as it can be used, or None, and everything that was wrong with it."""
    kind = shape["type"]
    if kind == "object":
        return fit_parts(shape, value, where)
    if kind == "array":
        if not isinstance(value, list):
            return ([], [f"{where} must be a list"])
        kept, wrong = [], []
        for n, item in enumerate(value, 1):
            good, problems = fit(shape["items"], item, f"{where}, number {n}")
            wrong += problems
            if good is not None:
                kept.append(good)
        if len(kept) < shape["minItems"]:
            wrong.append(f"{where} needs at least {shape['minItems']}")
        return kept[:shape["maxItems"]], wrong
    if kind == "integer":
        if isinstance(value, float) and value == int(value):
            value = int(value)
        if not isinstance(value, int) or isinstance(value, bool):
            return None, [f"{where} must be a whole number"]
        if not shape["minimum"] <= value <= shape["maximum"]:
            return None, [f"{where} must be between {shape['minimum']} and {shape['maximum']}"]
        return value, []
    if kind == "boolean":
        return (value, []) if isinstance(value, bool) else (None, [f"{where} must be true or false"])
    return fit_text(shape, value, where)


def fit_text(shape, value, where):
    if not isinstance(value, str):
        return shape.get("default"), [f"{where} must be text"]
    value = " ".join(value.split())
    if "enum" in shape:
        same = {name.lower(): name for name in shape["enum"]}.get(value.lower())
        return (same, []) if same is not None else (shape.get("default"), [f"{where} is \"{value[:40]}\", which is not one of: {', '.join(shape['enum'][:40])}"])
    if len(value) > shape["maxLength"]:
        return value[:shape["maxLength"]], [f"{where} is too long"]
    return value, []


def fit_parts(shape, value, where):
    if not isinstance(value, dict):
        return None, [f"{where} must be an object"]
    kept, wrong, usable = {}, [], True
    for name, inner in shape["properties"].items():
        if name not in value:
            good, problems = inner.get("default", [] if inner["type"] == "array" else None), [f"{where} has no {name}"]
        else:
            good, problems = fit(inner, value[name], name if where == "the answer" else f"{where}, {name}")
        wrong += problems
        usable = usable and good is not None
        kept[name] = good
    return (kept if usable else None), wrong


def explain(shape, inside=""):
    """The form of an answer in words. Servers hold a model to a schema, but most never show it to the model."""
    kind, hint = shape["type"], f" ({shape['description']})" if "description" in shape else ""
    if kind == "object":
        groups = []                                             # parts with the same form are explained once
        for name, inner in shape["properties"].items():
            if groups and groups[-1][1] == inner:
                groups[-1][0].append(name)
            else:
                groups.append(([name], inner))
        lines = [f"{inside}  {', '.join(json.dumps(n) for n in names)}: {'each ' if len(names) > 1 else ''}{explain(inner, inside + '  ')}" for names, inner in groups]
        return "{\n" + "\n".join(lines) + f"\n{inside}}}"
    if kind == "array":
        return f"a list of {shape['minItems']} to {shape['maxItems']}{hint}, each {explain(shape['items'], inside)}"
    if kind == "integer":
        return f"a whole number from {shape['minimum']} to {shape['maximum']}{hint}"
    if kind == "boolean":
        return f"true or false{hint}"
    return ("one of " + " | ".join(json.dumps(name) for name in shape["enum"]) if "enum" in shape else "text") + hint
