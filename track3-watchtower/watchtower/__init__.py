"""Watchtower client plugin: asks the central Watchtower before every tool call.

Edit config.py (server address and this agent's name), not this file.
"""
import importlib
import json
import time
import urllib.request

from . import config


def call(method, path, body=None):
    req = urllib.request.Request(config.SERVER + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())


def on_pre_tool_call(tool_name, args, **kwargs):
    importlib.reload(config)
    try:
        answer = call("POST", "/api/check", {"agent": config.AGENT_NAME, "tool": tool_name, "args": args or {}})
    except Exception as e:  # Watchtower down? Fail closed: nothing runs unwatched.
        return {"action": "block", "message": f"Watchtower unreachable ({e}). Blocked to be safe."}

    deadline = time.time() + config.HUMAN_WAIT_SECONDS
    while answer["verdict"] == "pending" and time.time() < deadline:
        time.sleep(1)
        try:
            answer = {**answer, **call("GET", f"/api/decision/{answer['id']}")}
        except Exception:
            pass

    if answer["verdict"] == "allow":
        return None
    why = ", ".join(answer.get("reasons", [])) or "no reason given"
    if answer["verdict"] == "pending":
        return {"action": "block", "message": f"No human answered in {config.HUMAN_WAIT_SECONDS}s. Blocked. ({why})"}
    return {"action": "block", "message": f"Blocked by Watchtower (risk {answer.get('score')}): {why}. Do not retry."}


def register(ctx):
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
