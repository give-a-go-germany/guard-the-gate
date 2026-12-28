"""Watchtower: one gateway and live dashboard for many agents. Standard library only.

    python3 server.py            # then open http://localhost:8800
"""
import importlib
import json
import socket
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import risk

HERE = Path(__file__).resolve().parent
PORT = 8800
DB = sqlite3.connect(HERE / "watchtower.db", check_same_thread=False)
LOCK = threading.Lock()
DB.executescript("""
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, agent TEXT, tool TEXT, args TEXT,
  score INTEGER, reasons TEXT, verdict TEXT, decided_by TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS paused (agent TEXT PRIMARY KEY);
""")


def q(sql, params=(), one=False):
    with LOCK:
        cur = DB.execute(sql, params)
        DB.commit()
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description] if cur.description else []
    rows = [dict(zip(cols, r)) for r in rows]
    return (rows[0] if rows else None) if one else rows


def check(body):
    """An agent wants to use a tool. Score it and decide."""
    importlib.reload(risk)
    agent, tool, args = body.get("agent", "?"), body.get("tool", "?"), body.get("args", {})
    recent = q("SELECT COUNT(*) n FROM events WHERE agent=? AND ts>?", (agent, time.time() - 60), one=True)["n"]
    points, reasons = risk.score(agent, tool, args, recent)
    if q("SELECT 1 FROM paused WHERE agent IN (?, '*')", (agent,)):
        verdict, by, reasons = "block", "kill switch", reasons + ["agent is paused"]
    elif points >= risk.BLOCK_AT:
        verdict, by = "block", "rules"
    elif points >= risk.ASK_AT:
        verdict, by = "pending", None
    else:
        verdict, by = "allow", "rules"
    q("INSERT INTO events (ts, agent, tool, args, score, reasons, verdict, decided_by) VALUES (?,?,?,?,?,?,?,?)",
      (time.time(), agent, tool, json.dumps(args)[:2000], points, json.dumps(reasons), verdict, by))
    event_id = q("SELECT MAX(id) id FROM events", one=True)["id"]
    return {"id": event_id, "verdict": verdict, "score": points, "reasons": reasons}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, data, status=200, ctype="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/":
            return self.send((HERE / "dashboard.html").read_bytes(), ctype="text/html; charset=utf-8")
        if path == "/api/events":
            # Nobody answered within 90 seconds: the agent has given up, so mark it blocked.
            q("UPDATE events SET verdict='block', decided_by='timeout' WHERE verdict='pending' AND ts<?", (time.time() - 90,))
            return self.send(q("SELECT * FROM events ORDER BY id DESC LIMIT 200"))
        if path.startswith("/api/decision/"):
            return self.send(q("SELECT id, verdict, decided_by FROM events WHERE id=?", (int(path.split("/")[-1]),), one=True) or {})
        if path == "/api/agents":
            rows = q("""SELECT agent, COUNT(*) calls, SUM(verdict='block') blocked, SUM(verdict='pending') pending,
                        MAX(ts) last_seen FROM events GROUP BY agent ORDER BY last_seen DESC""")
            paused = {r["agent"] for r in q("SELECT agent FROM paused")}
            for r in rows:
                r["paused"] = r["agent"] in paused or "*" in paused
            return self.send(rows)
        self.send({"error": "not found"}, 404)

    def do_POST(self):
        path = self.path
        if path == "/api/check":
            return self.send(check(self.body()))
        if path.startswith("/api/decide/"):
            b = self.body()
            verdict = "allow" if b.get("verdict") == "allow" else "block"
            q("UPDATE events SET verdict=?, decided_by=? WHERE id=? AND verdict='pending'",
              (verdict, b.get("by", "human"), int(path.split("/")[-1])))
            return self.send({"ok": True})
        if path.startswith("/api/result/"):
            q("UPDATE events SET result=? WHERE id=?", (json.dumps(self.body())[:500], int(path.split("/")[-1])))
            return self.send({"ok": True})
        if path == "/api/pause":
            b = self.body()
            if b.get("paused", True):
                q("INSERT OR IGNORE INTO paused VALUES (?)", (b.get("agent", "*"),))
            else:
                q("DELETE FROM paused WHERE agent=?", (b.get("agent", "*"),))
            return self.send({"ok": True})
        self.send({"error": "not found"}, 404)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    print(f"Watchtower running.\n  Dashboard:        http://localhost:{PORT}\n"
          f"  Agents connect to: http://{lan_ip()}:{PORT}\n", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
