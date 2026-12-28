# Guard the Gate

Starter kit for **Guard the Gate**, a builder event by Give(a)Go Germany x GDG Heilbronn.

You give an AI agent called Hermes real power on your laptop. Then you build the safeguard that decides what it can and can't do.

**Follow the event guide:** https://tinyurl.com/guard-the-gate

## Get the kit

```bash
cd ~
git clone https://github.com/give-a-go-germany/guard-the-gate.git guard-the-gate
cd guard-the-gate
```

## Pick your track

| Track | Level | You make | Test it for free |
| --- | --- | --- | --- |
| [Track 1: Gated Shell](track1-gated-shell) | Beginner | Rules for what the AI may do | `python3 test_rules.py` |
| [Track 2: Trust the Inbox](track2-trust-the-inbox) | Intermediate | A filter that catches hidden tricks and stops leaks | `python3 check.py` |
| [Track 3: Watchtower](track3-watchtower) | Advanced | A live dashboard that watches many agents | `python3 simulate.py` |

Run each test inside its track folder. For Track 3, start `python3 server.py` in another terminal first.

## Stay safe

- Every password, key and person in this kit is **fake**. Never add real ones.
- The files in `track2-trust-the-inbox/traps` contain hidden instructions **on purpose**. Only use them for this workshop.
- Start Hermes only in the folder your track tells you to use, never in your home folder.
- The Track 3 dashboard has no login, so only run it on a network you trust.
