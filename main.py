import json
import os
import sqlite3
import urllib.request
from contextlib import closing

from fastapi import FastAPI
from fastapi.responses import FileResponse

from prepare import build

if not os.path.exists("analytics.db"):
    build()

app = FastAPI(title="Ticket Analytics")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
BREACH = "ROUND(100.0*SUM(state='Breached')/NULLIF(SUM(state!='Open'),0),1)"


def query(sql, args=()):
    with closing(sqlite3.connect("analytics.db")) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, args)]


def stats(team=""):
    where, args = ("WHERE team=?", (team,)) if team else ("", ())

    def group(column):
        return query(f"SELECT {column} AS name, COUNT(*) AS total, {BREACH} AS breach, "
                     f"ROUND(AVG(hours),1) AS avg_hours FROM tickets {where} "
                     f"GROUP BY {column} ORDER BY {column}", args)

    kpi = query(f"SELECT COUNT(*) AS total, SUM(state='Open') AS open, {BREACH} AS breach, "
                f"ROUND(AVG(hours),1) AS avg_hours FROM tickets {where}", args)[0]
    return {"kpi": kpi, "category": group("category"), "month": group("month"),
            "priority": group("priority"), "team": group("team")}


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/api/stats")
def get_stats(team: str = ""):
    return stats(team)


@app.get("/api/export")
def export():
    return FileResponse("clean_tickets.csv", filename="clean_tickets.csv")


def rule_summary(data):
    worst = max(data["category"], key=lambda r: r["breach"] or 0)
    busiest = max(data["category"], key=lambda r: r["total"])
    return (f"{data['kpi']['breach']}% of resolved tickets breached SLA. "
            f"{worst['name']} has the highest breach rate ({worst['breach']}%). "
            f"{busiest['name']} gets the most tickets ({busiest['total']}).")


@app.post("/api/summary")
def summary(team: str = ""):
    data = stats(team)
    if not data["kpi"]["total"]:
        return {"source": "rules", "text": "No tickets for this team."}
    key = os.getenv("GEMINI_API_KEY", "")
    if not key and os.path.exists("key.txt"):
        with open("key.txt", encoding="utf-8-sig") as f:
            key = f.read().strip()
    if key:
        prompt = ("Write 3 short plain-text findings and 1 action for an IT support manager. "
                  "Use only these numbers: " + json.dumps(data))
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
        request = urllib.request.Request(
            url, body, {"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                reply = json.load(response)
            return {"source": MODEL, "text": reply["candidates"][0]["content"]["parts"][0]["text"]}
        except (OSError, ValueError, KeyError, IndexError):
            pass
    return {"source": "rules", "text": rule_summary(data)}
