import os, sqlite3, uuid
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, session
from dotenv import load_dotenv

load_dotenv()
ROOT = os.path.dirname(__file__)
app = Flask(__name__, static_folder="website", static_url_path="")
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "change-this-before-deploying")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("COOKIE_SECURE", "0") == "1"
DB = os.getenv("DATABASE_PATH", os.path.join(ROOT, "aone.db"))
FUEL_PRICE = float(os.getenv("PETROL_PRICE", "106"))
BIKE_MILEAGE = float(os.getenv("BIKE_MILEAGE", "50"))
SHARE_1 = float(os.getenv("PARTNER_1_SHARE", "50"))
SHARE_2 = 100.0 - SHARE_1
PARTNER_1 = "Sukhchain Singh"
PARTNER_2 = "Hardev Singh"
PARTNERS = (PARTNER_1, PARTNER_2)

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
          technician TEXT, status TEXT DEFAULT 'Received', created_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS ledger(
          id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
          amount REAL NOT NULL, partner TEXT NOT NULL, category TEXT NOT NULL,
          note TEXT, created_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS trips(
          id INTEGER PRIMARY KEY AUTOINCREMENT, partner TEXT NOT NULL,
          start_lat REAL, start_lon REAL, end_lat REAL, end_lon REAL,
          distance_km REAL, fuel_cost REAL, status TEXT NOT NULL,
          started_at TEXT NOT NULL, ended_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS ai_leads(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT NOT NULL,
          service TEXT NOT NULL, address TEXT NOT NULL, details TEXT,
          status TEXT DEFAULT 'New', created_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS certificates(
          id INTEGER PRIMARY KEY AUTOINCREMENT, certificate_id TEXT UNIQUE NOT NULL,
          student_name TEXT NOT NULL, father_name TEXT, course TEXT NOT NULL,
          start_date TEXT NOT NULL, end_date TEXT NOT NULL, issue_date TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Valid', notes TEXT, created_by TEXT,
          created_at TEXT NOT NULL)""")

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin_ok"):
            return jsonify(error="ਪਹਿਲਾਂ Admin Login ਕਰੋ।"), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def home():
    return send_from_directory("website", "index.html")

@app.get("/admin")
def admin_page():
    return send_from_directory("website", "admin.html")

@app.get("/certificate/<certificate_id>")
def certificate_page(certificate_id):
    return send_from_directory("website", "certificate.html")

@app.post("/api/bookings")
def create_booking():
    d = request.get_json(silent=True) or request.form
    required = ["name", "phone", "address", "service"]
    if any(not str(d.get(k, "")).strip() for k in required):
        return jsonify(error="ਕਿਰਪਾ ਕਰਕੇ ਸਾਰੇ ਲਾਜ਼ਮੀ ਖਾਨੇ ਭਰੋ।"), 400
    if len(str(d["phone"]).strip()) < 8:
        return jsonify(error="ਫੋਨ ਨੰਬਰ ਠੀਕ ਭਰੋ।"), 400
    cid = "AONE-" + uuid.uuid4().hex[:8].upper()
    with db() as c:
        c.execute("""INSERT INTO bookings(complaint_id,name,phone,address,service,details,payment,created_at)
          VALUES(?,?,?,?,?,?,?,?)""",
          (cid, str(d["name"]).strip(), str(d["phone"]).strip(), str(d["address"]).strip(),
           str(d["service"]), str(d.get("details","")).strip(), str(d.get("payment","Cash")),
           datetime.now().isoformat(timespec="minutes")))
    return jsonify(ok=True, complaint_id=cid, message="ਬੁਕਿੰਗ ਦਰਜ ਹੋ ਗਈ ਹੈ।"), 201


@app.post("/api/ai/chat")
def ai_chat():
    d = request.get_json(silent=True) or {}
    messages = d.get("messages", [])
    if not isinstance(messages, list) or len(messages) > 20:
        return jsonify(error="ਗੱਲਬਾਤ ਮੁੜ ਸ਼ੁਰੂ ਕਰੋ।"), 400
    key = os.getenv("AI_API_KEY", "")
    if key:
        import requests
        try:
            r = requests.post(os.getenv("AI_BASE_URL", "https://api.openai.com/v1/chat/completions"),
                headers={"Authorization": "Bearer " + key},
                json={"model": os.getenv("AI_MODEL", "gpt-4o-mini"),
                "messages": [{"role":"system","content":"ਤੁਸੀਂ AONE Refrigeration ਦੇ ਪੰਜਾਬੀ/ਹਿੰਦੀ/ਅੰਗਰੇਜ਼ੀ ਸੇਵਾ ਸਹਾਇਕ ਹੋ। AC, ਫਰਿੱਜ, ਕਮਰਸ਼ੀਅਲ AC, RO ਅਤੇ ਵਾਸ਼ਿੰਗ ਮਸ਼ੀਨ ਬਾਰੇ ਦੱਸੋ। ਕੀਮਤ ਜਾਂ ਉਪਲਬਧਤਾ ਨਾ ਘੜੋ। ਗਾਹਕ ਨੂੰ ਲੀਡ ਫਾਰਮ ਭਰਨ ਲਈ ਕਹੋ।"}] + messages[-12:]}, timeout=25)
            r.raise_for_status()
            return jsonify(reply=r.json()["choices"][0]["message"]["content"])
        except Exception:
            app.logger.exception("AONE AI provider error")
    return jsonify(reply="ਸਤ ਸ੍ਰੀ ਅਕਾਲ ਜੀ! ਮੈਂ AONE Refrigeration ਸਹਾਇਕ ਹਾਂ। AC, ਫਰਿੱਜ, ਕਮਰਸ਼ੀਅਲ AC, RO ਜਾਂ ਵਾਸ਼ਿੰਗ ਮਸ਼ੀਨ ਦੀ ਸੇਵਾ ਬਾਰੇ ਦੱਸੋ। ਬੁਕਿੰਗ ਲਈ ਹੇਠਾਂ ਫਾਰਮ ਭਰੋ।")

@app.post("/api/ai/leads")
def create_ai_lead():
    d = request.get_json(silent=True) or {}
    fields = {k: str(d.get(k, "")).strip() for k in ("name", "phone", "service", "address")}
    if any(not fields[k] for k in fields):
        return jsonify(error="ਨਾਮ, ਮੋਬਾਈਲ, ਸੇਵਾ ਅਤੇ ਪਤਾ ਭਰੋ।"), 400
    if len(fields["phone"]) < 8 or len(fields["phone"]) > 20:
        return jsonify(error="ਮੋਬਾਈਲ ਨੰਬਰ ਠੀਕ ਭਰੋ।"), 400
    with db() as c:
        cur = c.execute("INSERT INTO ai_leads(name,phone,service,address,details,created_at) VALUES(?,?,?,?,?,?)",
            (fields["name"], fields["phone"], fields["service"], fields["address"], str(d.get("details",""))[:1000], datetime.now().isoformat(timespec="minutes")))
    return jsonify(ok=True, lead_id=cur.lastrowid, message="ਧੰਨਵਾਦ ਜੀ! ਤੁਹਾਡੀ ਬੇਨਤੀ AONE ਟੀਮ ਨੂੰ ਭੇਜ ਦਿੱਤੀ ਗਈ ਹੈ।"), 201

@app.get("/api/track/<complaint_id>")
def track(complaint_id):
    with db() as c:
        row = c.execute("SELECT complaint_id,service,status,technician,created_at FROM bookings WHERE complaint_id=?",
                        (complaint_id.upper(),)).fetchone()
    if not row:
        return jsonify(error="ਇਹ Complaint ID ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(dict(row))

@app.post("/api/admin/login")
def admin_login():
    d = request.get_json(silent=True) or {}
    partner = str(d.get("partner", ""))
    password = str(d.get("password", ""))
    env_key = {"Sukhchain Singh": "SUKHCHAIN_PASSWORD", "Hardev Singh": "HARDEV_PASSWORD"}.get(partner)
    expected = os.getenv(env_key, "") if env_key else ""
    if not expected:
        return jsonify(error="ਇਸ ਪਾਰਟਨਰ ਦਾ ਪਾਸਵਰਡ Render Environment ਵਿੱਚ ਸੈੱਟ ਨਹੀਂ ਹੈ।"), 503
    if password != expected:
        return jsonify(error="ਪਾਸਵਰਡ ਗਲਤ ਹੈ।"), 401
    session.clear()
    session["admin_ok"] = True
    session["partner"] = partner
    return jsonify(ok=True, partner=partner)

@app.post("/api/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    return jsonify(ok=True)

@app.get("/api/admin/summary")
@admin_required
def admin_summary():
    with db() as c:
        rows = c.execute("SELECT kind, partner, SUM(amount) total FROM ledger GROUP BY kind,partner").fetchall()
        trips = c.execute("SELECT partner, SUM(fuel_cost) fuel, SUM(distance_km) km FROM trips WHERE status='done' GROUP BY partner").fetchall()
        complaints = c.execute("SELECT complaint_id,name,phone,address,service,details,technician,status,created_at FROM bookings ORDER BY id DESC LIMIT 100").fetchall()
        ai_leads = c.execute("SELECT id,name,phone,service,address,details,status,created_at FROM ai_leads ORDER BY id DESC LIMIT 100").fetchall()
        active = c.execute("SELECT id,partner,started_at FROM trips WHERE status='active'").fetchall()
    receipts = {PARTNER_1:0.0,PARTNER_2:0.0}
    expenses = {PARTNER_1:0.0,PARTNER_2:0.0}
    for r in rows:
        target = receipts if r["kind"] == "income" else expenses
        target[r["partner"]] = float(r["total"] or 0)
    for r in trips:
        expenses[r["partner"]] += float(r["fuel"] or 0)
    total_income = sum(receipts.values())
    total_expense = sum(expenses.values())
    profit = total_income - total_expense
    target1 = profit * SHARE_1 / 100.0
    net1 = receipts[PARTNER_1] - expenses[PARTNER_1]
    net2 = receipts[PARTNER_2] - expenses[PARTNER_2]
    # Positive means Partner 1 should receive; negative means Partner 1 should pay Partner 2.
    settle1 = target1 - net1
    with db() as c:
        ledger = c.execute("SELECT * FROM ledger ORDER BY id DESC LIMIT 100").fetchall()
        trip_history = c.execute("SELECT * FROM trips ORDER BY id DESC LIMIT 50").fetchall()
    return jsonify(
      income=round(total_income,2), expenses=round(total_expense,2), profit=round(profit,2),
      partner1_share=round(target1,2), partner2_share=round(profit-target1,2),
      partner1_name=PARTNER_1, partner2_name=PARTNER_2,
      partner1_received=round(receipts[PARTNER_1],2), partner2_received=round(receipts[PARTNER_2],2),
      partner1_paid_expenses=round(expenses[PARTNER_1],2), partner2_paid_expenses=round(expenses[PARTNER_2],2),
      settlement_partner1=round(settle1,2),
      settlement_text=(PARTNER_2 + " → " + PARTNER_1 if settle1 > 0.005 else (PARTNER_1 + " → " + PARTNER_2 if settle1 < -0.005 else "ਹਿਸਾਬ ਬਰਾਬਰ ਹੈ")),
      fuel_price=FUEL_PRICE, mileage=BIKE_MILEAGE, per_km=round(FUEL_PRICE/BIKE_MILEAGE,2),
      complaints=[dict(x) for x in complaints], ai_leads=[dict(x) for x in ai_leads], ledger=[dict(x) for x in ledger],
      trips=[dict(x) for x in trip_history], active_trips=[dict(x) for x in active],
      shares={PARTNER_1:SHARE_1,PARTNER_2:SHARE_2})

@app.post("/api/admin/ledger")
@admin_required
def add_ledger():
    d = request.get_json(silent=True) or {}
    kind = str(d.get("kind",""))
    partner = str(d.get("partner",""))
    category = str(d.get("category","")).strip()
    try: amount = round(float(d.get("amount",0)),2)
    except (TypeError,ValueError): amount = 0
    if kind not in ("income","expense") or partner not in PARTNERS or amount <= 0 or not category:
        return jsonify(error="ਕਮਾਈ/ਖਰਚਾ, ਪਾਰਟਨਰ ਅਤੇ ਰਕਮ ਠੀਕ ਭਰੋ।"),400
    with db() as c:
        c.execute("INSERT INTO ledger(kind,amount,partner,category,note,created_at) VALUES(?,?,?,?,?,?)",
          (kind,amount,partner,category,str(d.get("note","")).strip(),datetime.now().isoformat(timespec="minutes")))
    return jsonify(ok=True)

@app.delete("/api/admin/ledger/<int:entry_id>")
@admin_required
def delete_ledger_entry(entry_id):
    with db() as c:
        cur = c.execute("DELETE FROM ledger WHERE id=?", (entry_id,))
        if cur.rowcount == 0:
            return jsonify(error="ਇਹ ਐਂਟਰੀ ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(ok=True, message="ਐਂਟਰੀ ਡਿਲੀਟ ਹੋ ਗਈ।")

@app.delete("/api/admin/trip/<int:trip_id>")
@admin_required
def delete_trip(trip_id):
    with db() as c:
        cur = c.execute("DELETE FROM trips WHERE id=? AND status='done'", (trip_id,))
        if cur.rowcount == 0:
            return jsonify(error="ਪੂਰਾ ਹੋਇਆ ਸਫ਼ਰ ਨਹੀਂ ਮਿਲਿਆ।"), 404
    return jsonify(ok=True, message="ਸਫ਼ਰ ਦੀ ਐਂਟਰੀ ਡਿਲੀਟ ਹੋ ਗਈ।")

@app.post("/api/admin/trip/start")
@admin_required
def trip_start():
    d = request.get_json(silent=True) or {}
    partner = str(d.get("partner",""))
    if partner not in PARTNERS: return jsonify(error="ਪਾਰਟਨਰ ਚੁਣੋ।"),400
    with db() as c:
        active = c.execute("SELECT id FROM trips WHERE partner=? AND status='active'",(partner,)).fetchone()
        if active: return jsonify(error="ਇਸ ਪਾਰਟਨਰ ਦੀ ਇੱਕ ਯਾਤਰਾ ਪਹਿਲਾਂ ਹੀ ਚੱਲ ਰਹੀ ਹੈ।"),409
        cur = c.execute("INSERT INTO trips(partner,start_lat,start_lon,status,started_at) VALUES(?,?,?,?,?)",
          (partner,d.get("lat"),d.get("lon"),"active",datetime.now().isoformat(timespec="minutes")))
        return jsonify(ok=True,trip_id=cur.lastrowid)

@app.post("/api/admin/trip/stop")
@admin_required
def trip_stop():
    d = request.get_json(silent=True) or {}
    partner = str(d.get("partner",""))
    try: distance = float(d.get("distance_km",0))
    except (TypeError,ValueError): distance = 0
    if partner not in ("Partner 1","Partner 2") or distance <= 0 or distance > 1000:
        return jsonify(error="ਸਫ਼ਰ ਦੇ ਕਿਲੋਮੀਟਰ ਠੀਕ ਨਹੀਂ ਹਨ।"),400
    cost = round(distance * FUEL_PRICE / BIKE_MILEAGE,2)
    with db() as c:
        row = c.execute("SELECT id FROM trips WHERE partner=? AND status='active' ORDER BY id DESC LIMIT 1",(partner,)).fetchone()
        if not row: return jsonify(error="ਕੋਈ ਚੱਲਦੀ ਯਾਤਰਾ ਨਹੀਂ ਮਿਲੀ।"),404
        c.execute("UPDATE trips SET end_lat=?,end_lon=?,distance_km=?,fuel_cost=?,status='done',ended_at=? WHERE id=?",
          (d.get("lat"),d.get("lon"),distance,cost,datetime.now().isoformat(timespec="minutes"),row["id"]))
    return jsonify(ok=True,distance_km=distance,fuel_cost=cost)

@app.post("/api/admin/ai-lead/update")
@admin_required
def update_ai_lead():
    d = request.get_json(silent=True) or {}
    status = str(d.get("status", "New"))
    if status not in ("New", "Contacted", "Converted", "Closed"):
        return jsonify(error="ਸਟੇਟਸ ਠੀਕ ਨਹੀਂ।"), 400
    with db() as c:
        cur = c.execute("UPDATE ai_leads SET status=? WHERE id=?", (status, int(d.get("id", 0))))
    if not cur.rowcount:
        return jsonify(error="ਲੀਡ ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(ok=True)

@app.post("/api/admin/complaint/update")
@admin_required
def update_complaint():
    d = request.get_json(silent=True) or {}
    cid = str(d.get("complaint_id","")).upper()
    status = str(d.get("status",""))
    technician = str(d.get("technician","")).strip()
    if status not in ("Received","Assigned","In Progress","Completed","Cancelled"):
        return jsonify(error="ਸਟੇਟਸ ਠੀਕ ਨਹੀਂ।"),400
    with db() as c:
        cur = c.execute("UPDATE bookings SET status=?,technician=? WHERE complaint_id=?",(status,technician,cid))
        if cur.rowcount == 0: return jsonify(error="ਕੰਪਲੇਂਟ ਨਹੀਂ ਮਿਲੀ।"),404
    return jsonify(ok=True)

def bot_api_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        expected = os.getenv("BOT_API_SECRET", "")
        supplied = request.headers.get("X-AONE-BOT-SECRET", "")
        if not expected or supplied != expected:
            return jsonify(error="Unauthorized"), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get("/api/bot/track/<complaint_id>")
@bot_api_required
def bot_track(complaint_id):
    with db() as c:
        row = c.execute("SELECT complaint_id,service,status,technician,created_at FROM bookings WHERE complaint_id=?", (complaint_id.upper(),)).fetchone()
    if not row:
        return jsonify(error="ਇਹ Complaint ID ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(dict(row))

@app.get("/api/bot/latest")
@bot_api_required
def bot_latest():
    with db() as c:
        rows = c.execute("SELECT complaint_id,name,phone,service,status FROM bookings ORDER BY id DESC LIMIT 10").fetchall()
    return jsonify(bookings=[dict(r) for r in rows])

@app.post("/api/bot/status")
@bot_api_required
def bot_update_status():
    d = request.get_json(silent=True) or {}
    cid = str(d.get("complaint_id", "")).upper()
    status = str(d.get("status", ""))
    if status not in ("Received", "Assigned", "In Progress", "Completed", "Cancelled"):
        return jsonify(error="ਸਟੇਟਸ ਠੀਕ ਨਹੀਂ।"), 400
    with db() as c:
        cur = c.execute("UPDATE bookings SET status=? WHERE complaint_id=?", (status, cid))
    if not cur.rowcount:
        return jsonify(error="Complaint ID ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(ok=True)

@app.post("/api/bot/assign")
@bot_api_required
def bot_assign():
    d = request.get_json(silent=True) or {}
    cid = str(d.get("complaint_id", "")).upper()
    tech = str(d.get("technician", "")).strip()
    if not tech:
        return jsonify(error="Technician ਦਾ ਨਾਮ ਦਿਓ।"), 400
    with db() as c:
        cur = c.execute("UPDATE bookings SET technician=?, status='Assigned' WHERE complaint_id=?", (tech, cid))
    if not cur.rowcount:
        return jsonify(error="Complaint ID ਨਹੀਂ ਮਿਲੀ।"), 404
    return jsonify(ok=True)


GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "sukhchainsingh7824-beep/Aone-Refrigeration")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

def github_headers():
    return {"Authorization": "Bearer " + GITHUB_TOKEN, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}

@app.get("/api/gallery")
def public_gallery():
    import requests
    url = f"https://api.github.com/repos/{GITHUB_REPOSITORY}/contents/website/gallery"
    r = requests.get(url, headers=github_headers() if GITHUB_TOKEN else {"Accept":"application/vnd.github+json"}, timeout=20)
    if r.status_code == 404:
        return jsonify(images=[])
    if not r.ok:
        return jsonify(error="Gallery ਲੋਡ ਨਹੀਂ ਹੋ ਸਕੀ।"), 502
    images = []
    for item in r.json():
        if item.get("type") == "file" and item.get("name","").lower().endswith((".jpg",".jpeg",".png",".webp")):
            images.append({"name":item["name"],"url":item.get("download_url")})
    return jsonify(images=images)

@app.post("/api/admin/gallery")
@admin_required
def upload_gallery_image():
    import base64, requests
    if not GITHUB_TOKEN:
        return jsonify(error="Render Environment ਵਿੱਚ GITHUB_TOKEN ਸੈੱਟ ਕਰਨਾ ਬਾਕੀ ਹੈ।"), 503
    f = request.files.get("photo")
    if not f or not f.filename:
        return jsonify(error="ਫੋਟੋ ਚੁਣੋ।"), 400
    if f.mimetype not in ("image/jpeg","image/png","image/webp"):
        return jsonify(error="ਸਿਰਫ਼ JPG, PNG ਜਾਂ WEBP ਫੋਟੋ ਅਪਲੋਡ ਕਰੋ।"), 400
    data = f.read()
    if len(data) > 5 * 1024 * 1024:
        return jsonify(error="ਫੋਟੋ 5 MB ਤੋਂ ਛੋਟੀ ਹੋਣੀ ਚਾਹੀਦੀ ਹੈ।"), 400
    ext = {"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}[f.mimetype]
    name = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6] + "." + ext
    url = f"https://api.github.com/repos/{GITHUB_REPOSITORY}/contents/website/gallery/{name}"
    payload = {"message":"Add AONE gallery photo", "content":base64.b64encode(data).decode("ascii")}
    r = requests.put(url, headers=github_headers(), json=payload, timeout=30)
    if not r.ok:
        return jsonify(error="GitHub ਵਿੱਚ ਫੋਟੋ ਸੇਵ ਨਹੀਂ ਹੋਈ। GITHUB_TOKEN ਦੀ Contents write permission ਚੈੱਕ ਕਰੋ।"), 502
    return jsonify(ok=True, name=name, url=r.json().get("content",{}).get("download_url"))

@app.delete("/api/admin/gallery/<path:filename>")
@admin_required
def delete_gallery_image(filename):
    import requests
    import os
    name = os.path.basename(filename)
    if name != filename or not name.lower().endswith((".jpg",".jpeg",".png",".webp")):
        return jsonify(error="ਫੋਟੋ ਦਾ ਨਾਮ ਠੀਕ ਨਹੀਂ।"), 400
    url = f"https://api.github.com/repos/{GITHUB_REPOSITORY}/contents/website/gallery/{name}"
    r = requests.get(url, headers=github_headers(), timeout=20)
    if r.status_code == 404:
        return jsonify(error="ਫੋਟੋ ਨਹੀਂ ਮਿਲੀ।"), 404
    if not r.ok:
        return jsonify(error="ਫੋਟੋ ਦੀ ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ।"), 502
    d = r.json()
    r = requests.delete(url, headers=github_headers(), json={"message":"Delete AONE gallery photo","sha":d["sha"]}, timeout=20)
    if not r.ok:
        return jsonify(error="ਫੋਟੋ Delete ਨਹੀਂ ਹੋਈ।"), 502
    return jsonify(ok=True)

def supabase_request(method, path, **kwargs):
    import requests
    base = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SECRET_KEY", "")
    if not base or not key:
        raise RuntimeError("SUPABASE_URL ਅਤੇ SUPABASE_SECRET_KEY Render Environment ਵਿੱਚ ਸੈੱਟ ਕਰੋ।")
    headers = {
        "apikey": key,
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
    }
    headers.update(kwargs.pop("headers", {}))
    response = requests.request(method, base + "/rest/v1/" + path,
                                headers=headers, timeout=20, **kwargs)
    if not response.ok:
        app.logger.error("Supabase request failed: %s %s", response.status_code, response.text[:500])
        raise RuntimeError("Supabase Database request ਫੇਲ੍ਹ ਹੋਈ। Render Logs ਚੈੱਕ ਕਰੋ।")
    return response

@app.post("/api/admin/certificates")
@admin_required
def create_certificate():
    d = request.get_json(silent=True) or {}
    student = str(d.get("student_name", "")).strip()
    father = str(d.get("father_name", "")).strip()
    course = str(d.get("course", "")).strip()
    start_date = str(d.get("start_date", "")).strip()
    end_date = str(d.get("end_date", "")).strip()
    issue_date = str(d.get("issue_date", "")).strip()
    notes = str(d.get("notes", "")).strip()[:1000]
    if not all((student, course, start_date, end_date, issue_date)):
        return jsonify(error="ਵਿਦਿਆਰਥੀ ਦਾ ਨਾਮ, ਕੋਰਸ ਅਤੇ ਸਾਰੀਆਂ ਤਾਰੀਖਾਂ ਭਰੋ।"), 400
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        issued = datetime.strptime(issue_date, "%Y-%m-%d").date()
        if end < start or issued < end:
            return jsonify(error="ਤਾਰੀਖਾਂ ਦਾ ਕ੍ਰਮ ਠੀਕ ਨਹੀਂ ਹੈ।"), 400
    except ValueError:
        return jsonify(error="ਤਾਰੀਖਾਂ ਠੀਕ ਫਾਰਮੈਟ ਵਿੱਚ ਨਹੀਂ ਹਨ।"), 400
    certificate_id = "AONE-CERT-" + issued.strftime("%Y") + "-" + uuid.uuid4().hex[:6].upper()
    payload = {
        "certificate_id": certificate_id, "student_name": student,
        "father_name": father or None, "course": course,
        "start_date": start_date, "end_date": end_date, "issue_date": issue_date,
        "notes": notes or None, "created_by": session.get("partner", "")
    }
    try:
        supabase_request("POST", "certificates", json=payload,
                         headers={"Prefer": "return=minimal"})
    except Exception as exc:
        return jsonify(error=str(exc)), 503
    return jsonify(ok=True, certificate_id=certificate_id,
                   verify_url=request.host_url.rstrip("/") + "/certificate/" + certificate_id), 201

@app.get("/api/admin/certificates")
@admin_required
def list_certificates():
    try:
        r = supabase_request("GET", "certificates",
            params={"select":"certificate_id,student_name,father_name,course,start_date,end_date,issue_date,status,created_at",
                    "order":"created_at.desc", "limit":"300"})
        return jsonify(certificates=r.json())
    except Exception as exc:
        return jsonify(error=str(exc)), 503

@app.post("/api/admin/certificates/<certificate_id>/revoke")
@admin_required
def revoke_certificate(certificate_id):
    try:
        r = supabase_request("PATCH", "certificates",
            params={"certificate_id":"eq." + certificate_id.upper(), "status":"eq.Valid"},
            json={"status":"Revoked"}, headers={"Prefer":"return=representation"})
        if not r.json():
            return jsonify(error="Valid ਸਰਟੀਫਿਕੇਟ ਨਹੀਂ ਮਿਲਿਆ।"), 404
        return jsonify(ok=True, status="Revoked")
    except Exception as exc:
        return jsonify(error=str(exc)), 503

@app.get("/api/certificates/verify/<certificate_id>")
def verify_certificate(certificate_id):
    try:
        r = supabase_request("GET", "certificates",
            params={"select":"certificate_id,student_name,father_name,course,start_date,end_date,issue_date,status",
                    "certificate_id":"eq." + certificate_id.upper(), "limit":"1"})
        rows = r.json()
        if not rows:
            return jsonify(valid=False, error="ਇਹ Certificate ID ਨਹੀਂ ਮਿਲੀ।"), 404
        row = rows[0]
        return jsonify(valid=(row["status"] == "Valid"), certificate=row)
    except Exception as exc:
        return jsonify(error=str(exc)), 503


@app.get("/api/health")
def health():
    return jsonify(ok=True, app="AONE Refrigeration")

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT",5000)), debug=False)
