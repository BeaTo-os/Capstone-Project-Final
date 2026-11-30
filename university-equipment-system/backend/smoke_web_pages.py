"""Smoke-test every Valex web page against the real PostgreSQL DB (seeded data).

Usage: venv\\Scripts\\python.exe smoke_web_pages.py
"""
import os
import sys

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from accounts.models import User  # noqa: E402
from borrowing.models import BorrowingTransaction  # noqa: E402
from inventory.models import Equipment  # noqa: E402
from reservations.models import Reservation  # noqa: E402

settings.ALLOWED_HOSTS = ["*"]

PAGES_NO_ARGS = [
    "dashboard", "profile", "equipment_list", "equipment_create", "equipment_qr_lookup",
    "categories", "locations", "reservations_list", "approval_queue", "issuance_queue",
    "active_borrowings", "overdue_list", "return_history", "borrowers_list",
    "custodians_list", "user_create", "notifications_list", "reports", "audit_logs",
    "settings",
]

failures = []


def hit(client, name, *args, expect=200):
    url = reverse(f"web:{name}", args=args)
    resp = client.get(url)
    ok = resp.status_code == expect
    print(("PASS" if ok else "FAIL"), resp.status_code, url)
    if not ok:
        failures.append(url)
    return resp


def run_as(username, pages, extra=()):
    c = Client()
    user = User.objects.get(username=username)
    c.force_login(user)
    print(f"--- {username} ({user.role})")
    for p in pages:
        hit(c, p)
    for name, args in extra:
        hit(c, name, *args)


eq = Equipment.objects.first()
res = Reservation.objects.first()
bor = BorrowingTransaction.objects.first()
usr = User.objects.filter(role="BORROWER").first()

extra = []
if eq:
    extra += [("equipment_detail", (eq.pk,)), ("equipment_edit", (eq.pk,))]
if res:
    extra += [("reservation_detail", (res.pk,))]
if bor:
    extra += [("borrowing_detail", (bor.pk,))]
if usr:
    extra += [("user_detail", (usr.pk,)), ("user_edit", (usr.pk,))]

run_as("admin", PAGES_NO_ARGS, extra)
run_as("custodian_eng", [p for p in PAGES_NO_ARGS if p not in {"audit_logs", "settings", "user_create", "custodians_list"}])
run_as("borrower1", ["borrower_portal", "profile", "notifications_list"])
# Borrowers use the mobile app for reservations; staff pages must be blocked (RBAC).
_b = Client()
_b.force_login(User.objects.get(username="borrower1"))
print("--- borrower1 RBAC (expected blocked)")
hit(_b, "dashboard", expect=302)
hit(_b, "reservations_list", expect=403)
hit(_b, "equipment_list", expect=403)
hit(_b, "audit_logs", expect=403)

anon = Client()
r = anon.get(reverse("web:dashboard"))
ok = r.status_code in (301, 302) and "login" in r["Location"]
print(("PASS" if ok else "FAIL"), "anonymous redirected to login")
if not ok:
    failures.append("anon redirect")

print(f"\n{len(failures)} failures")
sys.exit(1 if failures else 0)
