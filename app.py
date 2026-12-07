import os, sqlite3, uuid
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__, static_folder="website", static_url_path="")
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")
DB = os.path.join(os.path.dirname(__file__), "aone.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS bookings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, complaint_id TEXT UNIQUE,
          name TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL,
          service TEXT NOT NULL, details TEXT, payment TEXT,
          technician TEXT, status TEXT DEFAULT 'Received',
          created_at TEXT NOT NULL)""")

@app.get("/")
def home():
    return send_from_directory("website", "index.html")

@app.post("/api/bookings")
def create_booking():
    d = request.get_json(silent=True) or request.form
    required = ["name", "phone", "address", "service"]
    if any(not str(d.get(k, "")).strip() for k in required):
        return jsonify(error="ਕਿਰਪਾ ਕਰਕੇ ਸਾਰੇ ਲਾਜ਼ਮੀ ਖਾਨੇ ਭਰੋ।"), 400
    if len(str(d["phone"])) < 8:
        return jsonify(error="ਫੋਨ ਨੰਬਰ ਠੀਕ ਭਰੋ।"), 400
    cid = "AONE-" + uuid.uuid4().hex[:8].upper()
    with db() as c:
        c.execute("""INSERT INTO bookings(complaint_id,name,phone,address,service,details,payment,created_at)
          VALUES(?,?,?,?,?,?,?,?)""",
          (cid, str(d["name"]).strip(), str(d["phone"]).strip(), str(d["address"]).strip(),
           str(d["service"]), str(d.get("details","")).strip(), str(d.get("payment","Cash")),
           datetime.now().isoformat(timespec="minutes")))
    return jsonify(ok=True, complaint_id=cid, message="ਬੁਕਿੰਗ ਦਰਜ ਹੋ ਗਈ ਹੈ।"), 201

@app.get("/api/track/<complaint_id>")
def track(complaint_id):
    with db() as c:
        row = c.execute("SELECT complaint_id,service,status,technician,created_at FROM bookings WHERE complaint_id=?",
                        (complaint_id.upper(),)).fetchone()
    if not row:
        return jsonify(error="ਇਹ Complaint ID ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(dict(row))

@app.get("/api/health")
def health():
    return jsonify(ok=True, app="AONE Refrigeration")

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=False)
