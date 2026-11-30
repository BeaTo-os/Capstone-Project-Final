# User Manual

## Web (Administrator and Custodian)
Open `http://<server>:8000/` and sign in. Borrowers who sign in on the web land on `/my-portal/` (read-only summary); reservations are made in the mobile app.

| Task | Where |
|---|---|
| Dashboard KPIs, overdue/pending counts | Dashboard (`/`) |
| Register equipment (photo, category, location, quantity, condition) and generate QR | Inventory > Add Equipment |
| Print / download QR label, regenerate QR | Equipment detail |
| Find equipment by scanning/entering a QR code | Inventory > QR Lookup |
| Deactivate equipment (history is kept) | Equipment detail / edit |
| Manage categories and locations (admin) | Categories, Locations |
| Review requests; approve (optionally mark ready) or reject (reason required) | Reservations > Approval Queue |
| Issue equipment: confirm condition, accessories, expected return | Borrowing > Issuance Queue |
| Process a return: condition, missing items, damage notes/photo | Borrowing > Active > Return |
| Monitor late items and send reminders | Borrowing > Overdue |
| Manage borrowers and custodians (admin): create, edit, activate/deactivate, assign locations | Users |
| Reports and CSV export | Reports |
| Audit trail (admin) and system settings (admin) | Audit Logs, Settings |

Custodians only see and act on equipment in their assigned locations.

## Mobile app (Borrower)
1. **Login** with the university account.
2. **Catalog**: search and filter equipment; open an item for details and availability.
3. **Reserve**: choose start/end, quantity and purpose; use *Check availability*, then *Submit*. Overlapping requests that exceed stock are rejected with a message.
4. **My reservations**: track Pending / Approved / Ready for Issuance; cancel pending or approved requests.
5. **Borrowings**: see active and overdue items and return dates.
6. **Notifications**: approval, rejection, ready, reminder and overdue notices; mark as read.
7. **Scan QR** (camera, or type the code) to open an item.
8. **Profile**: view details, change password, log out.

## Mobile app (Custodian / Administrator)
Same navigation plus: dashboard KPIs, approve or reject pending reservations, issue equipment for ready reservations, process returns, and view overdue items.

## Troubleshooting
- "Network error" on the phone: check the server runs on `0.0.0.0:8000`, the IP is in `DJANGO_ALLOWED_HOSTS`, the firewall allows port 8000, and the app was built with the right `API_BASE`.
- "Session expired": sign in again (token revoked or account deactivated).
