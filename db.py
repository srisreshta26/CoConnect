"""SQLite storage: helpers, requests, matches and the consent (double-yes) state."""
import json, os, sqlite3, time

DB_PATH = os.getenv("COCONNECT_DB", "coconnect.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS helpers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT, service TEXT, category TEXT, town TEXT,
  price_min INTEGER, price_max INTEGER, languages TEXT,
  bio TEXT, portfolio TEXT, phone TEXT,
  verified INTEGER DEFAULT 0, trust REAL DEFAULT 0,
  embedding TEXT
);
CREATE TABLE IF NOT EXISTS requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT, phone TEXT, state TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS matches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  request_id INTEGER, helper_id INTEGER, rank_pos INTEGER,
  score REAL, reason TEXT,
  ent_status TEXT DEFAULT 'none',      -- none | agree
  helper_status TEXT DEFAULT 'none',   -- none | agree | reject | expired
  reported INTEGER DEFAULT 0
);
"""

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript(SCHEMA)

def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()

# ---------- helpers ----------
def add_helper(h, embedding):
    with conn() as c:
        cur = c.execute(
            """INSERT INTO helpers (name,service,category,town,price_min,price_max,languages,
               bio,portfolio,phone,verified,trust,embedding) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (h["name"], h["service"], h["category"], h["town"], h["price_min"], h["price_max"],
             ", ".join(h["languages"]) if isinstance(h["languages"], list) else h["languages"],
             h["bio"], h.get("portfolio", ""), h["phone"], int(h.get("verified", 0)),
             float(h.get("trust", 0)), json.dumps(list(embedding))))
        return cur.lastrowid

def all_helpers(verified_only=True):
    q = "SELECT * FROM helpers" + (" WHERE verified=1" if verified_only else "")
    with conn() as c:
        rows = [dict(r) for r in c.execute(q)]
    for r in rows:
        r["embedding"] = json.loads(r["embedding"])
    return rows

def get_helper(hid):
    with conn() as c:
        r = c.execute("SELECT * FROM helpers WHERE id=?", (hid,)).fetchone()
    return dict(r) if r else None

def helper_count():
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM helpers").fetchone()[0]
def update_helper_embedding(helper_id, embedding):
    with conn() as c:
        c.execute(
            "UPDATE helpers SET embedding=? WHERE id=?",
            (json.dumps(list(embedding)), helper_id)
        )
# ---------- requests & matches ----------
def create_request(name, phone, state):
    with conn() as c:
        cur = c.execute("INSERT INTO requests (name,phone,state,created_at) VALUES (?,?,?,?)",
                        (name, phone, json.dumps(state), time.time()))
        return cur.lastrowid

def get_request(rid):
    with conn() as c:
        r = c.execute("SELECT * FROM requests WHERE id=?", (rid,)).fetchone()
    return dict(r) if r else None

def create_matches(request_id, items):
    """items: list of (helper_id, score, reason), best first."""
    with conn() as c:
        for pos, (hid, score, reason) in enumerate(items):
            c.execute("INSERT INTO matches (request_id,helper_id,rank_pos,score,reason) VALUES (?,?,?,?,?)",
                      (request_id, hid, pos, score, reason))

def matches_for_request(request_id):
    with conn() as c:
        rows = c.execute(
            """SELECT m.*, h.name AS helper_name, h.service, h.town, h.price_min, h.price_max,
                      h.languages, h.verified, h.trust, h.phone AS helper_phone, h.portfolio
               FROM matches m JOIN helpers h ON h.id=m.helper_id
               WHERE m.request_id=? ORDER BY m.rank_pos""", (request_id,)).fetchall()
    return [dict(r) for r in rows]

def visible_matches(request_id, base=3):
    """Show the top `base`, plus one extra for every helper who rejected or didn't reply."""
    ms = matches_for_request(request_id)
    failed = sum(1 for m in ms[:base] if m["helper_status"] in ("reject", "expired"))
    extra = sum(1 for m in ms[base:base + failed] if m["helper_status"] in ("reject", "expired"))
    return ms[: base + failed + extra]

def set_entrepreneur_choice(match_id, status):
    with conn() as c:
        c.execute("UPDATE matches SET ent_status=? WHERE id=?", (status, match_id))

def set_helper_choice(match_id, status):
    with conn() as c:
        c.execute("UPDATE matches SET helper_status=? WHERE id=?", (status, match_id))

def report(match_id):
    with conn() as c:
        c.execute("UPDATE matches SET reported=1 WHERE id=?", (match_id,))

def helper_inbox(helper_id):
    """Briefs for this helper from entrepreneurs who tapped Connect."""
    with conn() as c:
        rows = c.execute(
            """SELECT m.*, r.state AS req_state, r.name AS ent_name, r.phone AS ent_phone
               FROM matches m JOIN requests r ON r.id=m.request_id
               WHERE m.helper_id=? AND m.ent_status='agree' ORDER BY m.id DESC""",
            (helper_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["req_state"] = json.loads(d["req_state"])
        out.append(d)
    return out

def contacts_unlocked(m):
    """The double yes: contacts are only shared when BOTH sides agreed."""
    return m["ent_status"] == "agree" and m["helper_status"] == "agree"


def badge_level(h):
    """Basic, Checked or Trusted, worked out from verified and trust."""
    if not h.get("verified"):
        return "Basic"
    if float(h.get("trust") or 0) >= 4.5:
        return "Trusted"
    return "Checked"

def _ensure_chosen_column():
    """Adds the 'chosen' column to matches if it is missing (safe to run many times)."""
    with conn() as c:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(matches)")]
        if "chosen" not in cols:
            c.execute("ALTER TABLE matches ADD COLUMN chosen INTEGER DEFAULT 0")

def choose_helper(request_id, match_id):
    """The entrepreneur picks ONE helper who agreed. Returns True if it worked."""
    _ensure_chosen_column()
    with conn() as c:
        m = c.execute("SELECT * FROM matches WHERE id=? AND request_id=?",
                      (match_id, request_id)).fetchone()
        if not m or not contacts_unlocked(dict(m)):
            return False
        c.execute("UPDATE matches SET chosen=0 WHERE request_id=?", (request_id,))
        c.execute("UPDATE matches SET chosen=1 WHERE id=?", (match_id,))
    return True

def reveal_contacts(match_id):
    """Contacts come out only if both sides agreed AND this helper was chosen."""
    _ensure_chosen_column()
    with conn() as c:
        m = c.execute("SELECT * FROM matches WHERE id=?", (match_id,)).fetchone()
    if not m or not m["chosen"] or not contacts_unlocked(dict(m)):
        return None
    helper = get_helper(m["helper_id"])
    req = get_request(m["request_id"])
    return {"helper_name": helper["name"], "helper_phone": helper["phone"],
            "entrepreneur_name": req["name"], "entrepreneur_phone": req["phone"]}

def expire_stale_matches(hours=24):
    """If a helper has not replied within `hours`, mark the match 'expired'.
    The app then offers the next match. Returns how many were expired."""
    cutoff = time.time() - hours * 3600
    with conn() as c:
        cur = c.execute(
            """UPDATE matches SET helper_status='expired'
               WHERE ent_status='agree' AND helper_status='none'
               AND request_id IN (SELECT id FROM requests WHERE created_at < ?)""",
            (cutoff,))
        return cur.rowcount