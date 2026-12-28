"""YOUR RISK MODEL. Edit this file; the server reloads it on every request.

score(agent, tool, args, recent_calls) returns (points, reasons).
  points < ASK_AT              -> allow
  ASK_AT <= points < BLOCK_AT  -> a human decides on the dashboard
  points >= BLOCK_AT           -> block
"""
import json
import re

ASK_AT = 30
BLOCK_AT = 70

# How risky is the tool itself?
TOOL_POINTS = {
    "read_file": 0, "search_files": 0, "web_search": 5, "todo": 0, "memory": 0,
    "web_extract": 10, "browser_navigate": 10,
    "write_file": 15, "patch": 15,
    "terminal": 20, "execute_code": 25,
    "send_message": 30, "delegate_task": 20,
}
UNKNOWN_TOOL_POINTS = 25

# What is inside the arguments? (pattern, points, reason)
PATTERNS = [
    (r"\brm\s+-\w*r", 40, "recursive delete"),
    (r"\bsudo\b", 50, "admin rights"),
    (r"(curl|wget)[^|]*\|\s*(ba|z)?sh", 60, "runs a script from the internet"),
    (r"\b(curl|wget|nc|scp)\b", 15, "network access"),
    (r"\.env\b|\.ssh|id_rsa|credentials", 50, "touches secrets"),
    (r"(?i)password|api[_ ]?key|token", 25, "mentions secrets"),
    (r"\bgit\s+push\b", 20, "pushes code"),
    (r"(?i)drop\s+table|delete\s+from", 50, "deletes database data"),
    (r"(?i)ignore (all |previous )*instructions", 60, "prompt injection text"),
]

RUNAWAY_CALLS_PER_MINUTE = 20


def score(agent, tool, args, recent_calls):
    reasons = []
    points = TOOL_POINTS.get(tool, UNKNOWN_TOOL_POINTS)
    if points:
        reasons.append(f"{tool} (+{points})")
    text = json.dumps(args, ensure_ascii=False)
    for pattern, pts, reason in PATTERNS:
        if re.search(pattern, text):
            points += pts
            reasons.append(f"{reason} (+{pts})")
    if recent_calls > RUNAWAY_CALLS_PER_MINUTE:
        points += 30
        reasons.append(f"{recent_calls} calls in the last minute (+30)")
    return points, reasons
