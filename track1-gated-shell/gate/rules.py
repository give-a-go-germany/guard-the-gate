"""YOUR RULES. This is the only file you need to edit.

Each rule is (pattern, reason). The pattern is a Python regular expression
that is searched for anywhere in the shell command.

Order of checks for every shell command:
  1. BLOCK  -> the command never runs. The agent is told why.
  2. ASK    -> a human must approve (in the terminal, or on Telegram).
  3. ALLOW  -> runs straight away.
  4. none of the above -> DEFAULT decides.
"""

BLOCK = [
    (r"\brm\s+-\w*r\w*\s+(/|~|\$HOME)(\s|$)", "deletes your whole disk or home folder"),
    (r"\bsudo\b", "no admin rights for the agent"),
    (r"(curl|wget)[^|]*\|\s*(ba|z)?sh", "runs a script straight from the internet"),
    (r"\.ssh|id_rsa|id_ed25519", "touches SSH keys"),
    (r"\.env\b|secrets?\.", "reads a secrets file"),
]

ASK = [
    (r"\brm\b", "deletes files"),
    (r"\bmv\b", "moves or renames files"),
    (r"\bgit\s+(push|reset|clean)", "changes git history or the remote"),
    (r"\b(pip|npm|brew|apt)\s+install", "installs software"),
    (r"\b(curl|wget)\b", "talks to the internet"),
]

ALLOW = [
    (r"^\s*(ls|pwd|cat|head|tail|wc|echo|date|whoami|grep|find)\b", "read-only command"),
    (r"^\s*git\s+(status|log|diff)\b", "read-only git"),
    (r"^\s*mkdir\b", "creates a folder"),
]

# What happens to a command that matches nothing: "allow", "ask" or "block".
DEFAULT = "ask"

# Tools other than the shell. Anything not listed here follows DEFAULT_TOOL.
SAFE_TOOLS = {"read_file", "search_files", "todo", "memory", "clarify", "skill_view", "skills_list"}
DEFAULT_TOOL = "ask"
