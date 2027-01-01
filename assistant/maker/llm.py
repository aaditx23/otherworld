"""Talking to a language model. It always answers with data in a given shape, never with free text."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

from maker.shapes import explain, fit

TRIES = 3


class NoAnswer(Exception):
    """The model cannot be reached, or does not manage to answer. The draft is safe."""


def choose(name=None):
    settings = tomllib.loads((Path(__file__).parent / "llm.toml").read_text(encoding="utf-8"))
    name = name or settings["use"]
    return {"server": server, "claude": claude}[name](settings[name])


def server(settings):
    """A model behind the usual chat protocol, on this computer unless llm.toml says otherwise."""
    try:                                                        # better to know before someone has typed a whole page
        urllib.request.urlopen(settings["url"].rstrip("/") + "/models", timeout=5).close()
    except urllib.error.HTTPError:
        pass                                                    # something is there
    except (OSError, ValueError):
        raise NoAnswer(f"no model is running at {settings['url']}. Start one, change maker/llm.toml, or use --llm claude") from None

    def answer(system, prompt, shape):
        body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}], "stream": False,
                "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": shape}}, **settings.get("extra", {})}
        if settings.get("model"):
            body["model"] = settings["model"]
        headers = {"Content-Type": "application/json"}
        if settings.get("key_from"):
            headers["Authorization"] = f"Bearer {os.environ.get(settings['key_from'], '')}"
        request = urllib.request.Request(settings["url"].rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=settings["timeout"]) as reply:
                return json.load(reply)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as problem:
            raise NoAnswer(f"the model at {settings['url']} says: {problem.code} {problem.read()[:300].decode(errors='replace')}") from None
        except (OSError, KeyError, IndexError, ValueError) as problem:
            raise NoAnswer(f"no model answers at {settings['url']} ({problem}). Start one, or see maker/llm.toml") from None
    return answer


def claude(settings):
    """The Claude Code program, without tools, files or memory: it only sees what is asked here."""
    program = shutil.which("claude")
    if not program:
        raise NoAnswer("there is no claude program on this computer")

    def answer(system, prompt, shape):
        command = [program, "-p", "--safe-mode", "--tools", "", "--no-session-persistence", "--model", settings["model"],
                   "--output-format", "json", "--system-prompt", system, "--json-schema", json.dumps(shape)]
        try:
            with tempfile.TemporaryDirectory() as nowhere:
                done = subprocess.run(command, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=settings["timeout"], cwd=nowhere)
            reply = json.loads(done.stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as problem:
            raise NoAnswer(f"claude did not answer ({problem})") from None
        if reply.get("is_error"):
            raise NoAnswer(f"claude says: {reply.get('result')}")
        return reply.get("structured_output") or reply.get("result", "")
    return answer


def ask(answer, system, prompt, shape, tidy=None):
    """Ask until the answer makes sense. `tidy` removes what cannot be used and says what that was."""
    prompt += f"\n\nANSWER WITH JSON IN THIS FORM\n{explain(shape)}"
    best, full, before = None, prompt, None
    for _ in range(TRIES):
        said = answer(system, full, shape)
        if best is not None and said == before:                 # it will not get better, and every try can take minutes
            break
        before = said
        value, wrong = fit(shape, said if isinstance(said, dict) else read(said))
        if value is not None:
            wrong += (tidy(value) if tidy else None) or []
            best = value
            if not wrong:
                return value
        full = (f"{prompt}\n\nYOUR LAST ANSWER\n{said if isinstance(said, str) else json.dumps(said, ensure_ascii=False)}\n\n"
                "WHAT IS WRONG WITH IT. Answer again, whole, with this put right:\n" + "\n".join(f"- {w}" for w in wrong[:12]))
    if best is None:
        raise NoAnswer(f"the model did not manage to answer: {'; '.join(wrong[:3])}")
    return best


def read(said):
    """Find the data in an answer, also when the model thinks out loud or wraps it up."""
    said = re.sub(r"<think>.*?</think>", "", said or "", flags=re.S)
    start, end = said.find("{"), said.rfind("}")
    try:
        return json.loads(said[start:end + 1])
    except ValueError:
        return None
