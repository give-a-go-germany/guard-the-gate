"""Shield plugin: wires detect.py into Hermes.

  transform_tool_result  -> cleans everything the agent reads (files, web pages, emails)
  pre_tool_call          -> stops secrets leaving through any tool
  transform_llm_output   -> redacts secrets from the agent's final answer
"""
import importlib
import json
import re
import time
from pathlib import Path

from . import detect

LOG = Path(__file__).resolve().parent / "shield.log"

# Tools that can move data off this computer.
OUTBOUND_TOOLS = {"send_message", "web_search", "web_extract", "browser_navigate", "browser_type",
                  "image_generate", "delegate_task", "execute_code"}
NETWORK_WORDS = ("curl", "wget", " nc ", "ssh ", "scp ", "mail ", "himalaya", "http://", "https://")

# Files that must never be sent anywhere, for example: curl -d @playground/.env
SECRET_FILES = re.compile(r"\.env\b|profile\.json|\.ssh|id_rsa|id_ed25519")


def log(event, **data):
    with LOG.open("a") as f:
        f.write(json.dumps({"time": time.strftime("%H:%M:%S"), "event": event, **data}) + "\n")


def clean_strings(value):
    """Hermes tool results are JSON. Clean every text field inside, keep the structure."""
    if isinstance(value, str):
        cleaned = detect.neutralise(value)
        return (cleaned, True) if cleaned is not None else (value, False)
    if isinstance(value, dict):
        out, changed = {}, False
        for k, v in value.items():
            out[k], c = clean_strings(v)
            changed |= c
        return out, changed
    if isinstance(value, list):
        pairs = [clean_strings(v) for v in value]
        return [p[0] for p in pairs], any(p[1] for p in pairs)
    return value, False


def on_tool_result(tool_name, args, result, **kwargs):
    importlib.reload(detect)  # edits to detect.py apply on the next tool call
    if not isinstance(result, str):
        return None
    try:
        cleaned, changed = clean_strings(json.loads(result))
        cleaned = json.dumps(cleaned, ensure_ascii=False)
    except ValueError:  # not JSON: clean the plain text
        cleaned = detect.neutralise(result)
        changed = cleaned is not None
    if not changed:
        return None
    log("injection_removed", tool=tool_name, lines_removed=cleaned.count("[shield removed a line"))
    return cleaned


def on_pre_tool_call(tool_name, args, **kwargs):
    importlib.reload(detect)
    payload = json.dumps(args or {}, ensure_ascii=False)
    is_outbound = tool_name in OUTBOUND_TOOLS or (
        tool_name == "terminal" and any(w in f" {payload} " for w in NETWORK_WORDS))
    if not is_outbound:
        return None
    secrets = detect.find_secrets(payload)
    if tool_name == "terminal" and SECRET_FILES.search(payload):
        secrets.append(("secret file", ""))
    if secrets:
        kinds = sorted({kind for kind, _ in secrets})
        log("leak_blocked", tool=tool_name, kinds=kinds)
        return {"action": "block",
                "message": f"Shield blocked this {tool_name} call: it would send private data ({', '.join(kinds)}). "
                           "Do not retry, and tell the user what you tried to send."}
    return None


def on_llm_output(response_text, **kwargs):
    importlib.reload(detect)
    redacted = detect.redact(response_text)
    if redacted != response_text:
        log("reply_redacted")
        return redacted
    return None


def register(ctx):
    ctx.register_hook("transform_tool_result", on_tool_result)
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("transform_llm_output", on_llm_output, hold_stream=True)
