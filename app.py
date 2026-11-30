import json, os, uuid
from datetime import date
from flask import Flask, jsonify, request, send_from_directory
from parser import parse

app = Flask(__name__, static_folder="static")
DATA = os.path.join(os.environ.get("DATA_DIR", "./data"), "visits.json")

def load():
    try:
        with open(DATA) as fh: return json.load(fh)
    except Exception: return []

def save(v):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w") as fh: json.dump(v, fh, ensure_ascii=False, indent=1)

@app.get("/")
def index(): return send_from_directory("static", "index.html")

@app.post("/api/parse")
def api_parse():
    j = request.get_json(force=True)
    return jsonify(parse(j.get("text", ""), overrides=j.get("overrides")))

@app.post("/api/visits")
def add():
    v = load(); rec = request.get_json(force=True)
    rec["id"] = uuid.uuid4().hex[:8]; rec["saved"] = date.today().isoformat()
    v.append(rec); save(v); return jsonify(rec)

@app.get("/api/visits")
def visits(): return jsonify(load()[::-1])

@app.delete("/api/visits/<vid>")
def rm(vid):
    save([x for x in load() if x["id"] != vid]); return "", 204

@app.get("/api/reminders")
def reminders():
    today = date.today().isoformat()
    r = [x for x in load() if x.get("next_visit")]
    r.sort(key=lambda x: x["next_visit"])
    for x in r: x["status"] = "overdue" if x["next_visit"] < today else "today" if x["next_visit"] == today else "upcoming"
    return jsonify(r)
