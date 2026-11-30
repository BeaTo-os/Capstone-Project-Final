"""Live end-to-end API test against a running server (PostgreSQL-backed).

Usage:  venv\\Scripts\\python.exe e2e_live_test.py [base_url]

Requires seeded demo data (`manage.py seed_demo_data`) and a running
`manage.py runserver`. Exercises the same flow the Flutter app uses:
login -> catalog -> availability -> reserve -> double-booking rejection ->
approve -> issue -> return -> notifications -> RBAC checks -> logout.
"""
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
results = []


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    if token:
        req.add_header("Authorization", f"Token {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            return exc.code, json.loads(raw)
        except ValueError:
            return exc.code, {"raw": raw[:200]}


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if not cond and extra else ""))


def login(u, p):
    s, d = call("POST", "/api/auth/login/", body={"username": u, "password": p})
    return s, d


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


s, d = login("borrower1", "wrong")
check("invalid login rejected (400/401)", s in (400, 401), f"{s} {d}")
s, d = login("borrower1", "Borrower@123")
check("borrower login", s == 200 and d.get("token"), f"{s} {d}")
btok = d.get("token")
s, d = login("custodian_eng", "Custodian@123")
check("custodian login", s == 200 and d.get("token"), f"{s} {d}")
ctok = d.get("token")
s, d = login("admin", "Admin@12345")
check("admin login", s == 200 and d.get("token"), f"{s} {d}")
atok = d.get("token")

s, _ = call("GET", "/api/equipment/")
check("unauthenticated request rejected", s in (401, 403), s)

s, d = call("GET", "/api/equipment/?status=AVAILABLE&page_size=50", btok)
check("borrower sees equipment catalog", s == 200 and d.get("count", 0) > 0, f"{s}")
items = d["results"]
# Pick an available equipment with quantity >= 1 in a location of custodian_eng
s, prof = call("GET", "/api/auth/profile/", ctok)
check("profile endpoint", s == 200, s)
locs = {l["id"] if isinstance(l, dict) else l for l in prof.get("assigned_locations", [])}

def _loc_id(e):
    loc = e.get("location")
    return loc.get("id") if isinstance(loc, dict) else loc


cand = [e for e in items if _loc_id(e) in locs]
equip = (cand or items)[0]
eid = equip["id"]
print("   using equipment:", equip.get("name"), "id", eid)

start = datetime.now(timezone.utc) + timedelta(days=200, hours=1)
end = start + timedelta(hours=4)
s, d = call("GET", f"/api/equipment/{eid}/availability/?start={iso(start)}&end={iso(end)}&quantity=1", btok)
check("availability check", s == 200, f"{s} {d}")

s, d = call("POST", "/api/reservations/", btok, {
    "equipment": eid, "requested_start": iso(start), "requested_end": iso(end),
    "purpose": "E2E live test reservation", "quantity": 1})
check("borrower creates reservation", s == 201, f"{s} {d}")
rid = d.get("id")
check("reservation starts PENDING", d.get("status") == "PENDING", d.get("status"))

# Double-booking: ask for more than total quantity in overlapping window
total = equip.get("total_quantity") or equip.get("quantity_total") or 1
s, d2 = call("POST", "/api/reservations/", btok, {
    "equipment": eid, "requested_start": iso(start + timedelta(hours=1)),
    "requested_end": iso(end - timedelta(hours=1)),
    "purpose": "E2E overbook", "quantity": 9999})
check("over-quantity reservation rejected", s == 400, f"{s} {d2}")

s, d = call("POST", "/api/reservations/", btok, {
    "equipment": eid, "requested_start": iso(end), "requested_end": iso(start),
    "purpose": "bad dates", "quantity": 1})
check("end-before-start rejected", s == 400, f"{s} {d}")

# Real double-booking: exhaust full stock in a window, then a 2nd borrower overlaps.
s, tok2 = login("borrower2", "Borrower@123")
b2tok = tok2.get("token")
db_start = datetime.now(timezone.utc) + timedelta(days=300, hours=1)
db_end = db_start + timedelta(hours=3)
full = equip.get("quantity_total") or equip.get("total_quantity") or equip.get("quantity") or 1
s, full_res = call("POST", "/api/reservations/", btok, {
    "equipment": eid, "requested_start": iso(db_start), "requested_end": iso(db_end),
    "purpose": "E2E exhaust stock", "quantity": full})
check("full-stock reservation accepted", s == 201, f"{s} {full_res}")
s, d = call("POST", f"/api/reservations/{full_res.get('id')}/approve/", atok, {"remarks": "ok"})
check("full-stock reservation approved", s == 200, f"{s} {d}")
s, d = call("POST", "/api/reservations/", b2tok, {
    "equipment": eid, "requested_start": iso(db_start + timedelta(hours=1)),
    "requested_end": iso(db_end + timedelta(hours=1)),
    "purpose": "E2E overlapping request", "quantity": 1})
check("overlapping reservation rejected (double-booking)", s == 400, f"{s} {d}")
s, d = call("POST", f"/api/reservations/{full_res.get('id')}/cancel/", btok, {"reason": "cleanup"})
check("borrower cancels own reservation", s == 200, f"{s} {d}")

s, _ = call("POST", f"/api/reservations/{rid}/approve/", btok, {})
check("borrower cannot approve (RBAC)", s in (403, 404), s)

s, d = call("POST", f"/api/reservations/{rid}/approve/", atok, {"remarks": "ok", "mark_ready": True})
check("admin approves reservation", s == 200, f"{s} {d}")
check("status APPROVED or READY", d.get("status") in ("APPROVED", "READY_FOR_ISSUANCE"), d.get("status"))

now_ret = datetime.now(timezone.utc) + timedelta(days=1)
s, d = call("POST", "/api/borrowings/issue/", ctok, {
    "reservation_id": rid, "expected_return_at": iso(now_ret),
    "condition_before_release": "GOOD", "accessories_included": "Case"})
issue_ok = s == 201
if not issue_ok:
    # custodian may not own the location; fall back to admin
    s, d = call("POST", "/api/borrowings/issue/", atok, {
        "reservation_id": rid, "expected_return_at": iso(now_ret),
        "condition_before_release": "GOOD", "accessories_included": "Case"})
    issue_ok = s == 201
check("equipment issued", issue_ok, f"{s} {d}")
bid = d.get("id")
check("borrowing ACTIVE", d.get("status") == "ACTIVE", d.get("status"))

s, d = call("GET", f"/api/equipment/{eid}/", btok)
check("equipment detail readable", s == 200, s)

s, d = call("POST", f"/api/borrowings/{bid}/return/", atok, {
    "condition_on_return": "GOOD", "return_remarks": "E2E return", "damage_reported": False})
check("equipment returned", s == 200 and d.get("status") == "RETURNED", f"{s} {d.get('status') if isinstance(d, dict) else d}")

s, d = call("POST", f"/api/borrowings/{bid}/return/", atok, {"condition_on_return": "GOOD"})
check("double return rejected", s in (400, 409), s)

s, d = call("GET", "/api/notifications/", btok)
check("borrower has notifications", s == 200 and "unread_count" in d, f"{s}")
s, d = call("POST", "/api/notifications/mark-all-read/", btok, {})
check("mark all read", s in (200, 204), s)

s, d = call("GET", "/api/reports/dashboard/", ctok)
check("dashboard KPIs", s == 200, s)
s, _ = call("GET", "/api/audit-logs/", btok)
check("borrower blocked from audit logs", s in (403, 404), s)
s, d = call("GET", "/api/audit-logs/", atok)
check("admin reads audit logs", s == 200 and d.get("count", 0) > 0, s)

s, d = call("GET", "/api/schema/")
check("OpenAPI schema served", s == 200, s)

s, _ = call("POST", "/api/auth/logout/", btok, {})
check("logout", s in (200, 204), s)
s, _ = call("GET", "/api/equipment/", btok)
check("token invalid after logout", s in (401, 403), s)

failed = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
