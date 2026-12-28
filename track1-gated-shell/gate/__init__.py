"""Gate plugin: checks every tool call against rules.py before it runs.

You should not need to change this file. Edit rules.py instead.
"""
import importlib
import json
import re
import time
from pathlib import Path

from . import rules

LOG = Path(__file__).parent / "gate.log"


def decide(tool_name, args):
    """Return (verdict, reason). verdict is "allow", "ask" or "block"."""
    importlib.reload(rules)  # pick up edits to rules.py without restarting Hermes
    if tool_name != "terminal":
        # BLOCK rules apply to every tool, so "read_file .env" is caught like "cat .env".
        text = json.dumps(args)
        for pattern, reason in rules.BLOCK:
            if re.search(pattern, text, re.IGNORECASE):
                return "block", reason
        if tool_name in rules.SAFE_TOOLS:
            return "allow", f"{tool_name} is a safe tool"
        return rules.DEFAULT_TOOL, f"{tool_name} is not on the safe tool list"

    command = str(args.get("command", ""))
    for verdict, table in (("block", rules.BLOCK), ("ask", rules.ASK), ("allow", rules.ALLOW)):
        for pattern, reason in table:
            if re.search(pattern, command, re.IGNORECASE):
                return verdict, reason
    return rules.DEFAULT, "no rule matched"


def log(tool_name, args, verdict, reason):
    entry = {"time": time.strftime("%H:%M:%S"), "tool": tool_name,
             "command": args.get("command", ""), "verdict": verdict, "reason": reason}
    with LOG.open("a") as f:
        f.write(json.dumps(entry) + "\n")


def on_pre_tool_call(tool_name, args, **kwargs):
    args = args or {}
    verdict, reason = decide(tool_name, args)
    log(tool_name, args, verdict, reason)
    if verdict == "block":
        return {"action": "block", "message": f"Blocked by the gate: {reason}. Do not retry this."}
    if verdict == "ask":
        return {"action": "approve", "message": f"Gate rule: {reason}", "rule_key": f"gate:{reason}"}
    return None  # allow: let Hermes carry on


def register(ctx):
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
