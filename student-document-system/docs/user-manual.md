# User Manual

**System:** Student Document Request, Processing, and Release Management System (Project 5)

---

## 1. Student Guide (Flutter Mobile Application)

1. **Open the App:** Launch Flutter in Chrome (`http://127.0.0.1:5173/`) or on an Android device/emulator configured with `API_BASE`.
2. **Sign In or Register:** Log in with a student account (e.g., `student_demo1` / `StudentPass123`) or tap **Register here!** (`RegisterScreen`) to create a new student account.
3. **Browse Available Documents:** Tap the center **`+`** button in the bottom bar to open **New request** (`DocumentPickerScreen`) listing active document types (`COE`, `COG`, `TOR`) with estimated working days.
4. **Review Guidelines & Submit Request:** Select a document type, read the **Guidelines** and **Required documents** card, choose copies (`1–5`), enter your purpose, attach required `PDF`/`JPG`/`PNG` files (`<= 5 MB`), and tap **Submit request**. Your request receives a unique `REQ-YYYY-NNNNN` identifier.
5. **Track Status & History:** On **Home**, filter requests by status chip (`All`, `Submitted`, `Under Verification`, `For Processing`, `Ready for Release`, `Released`, `Returned`, `Rejected`) and tap any request card to inspect its status explanation, progress stepper, release instructions (when ready/released), rejection reason (when rejected), or **View detailed history log**. *(Attachment preview links open in Chrome Web; non-web native attachment opening is currently unimplemented.)*
6. **Upload Corrections & Resubmit:** When a request shows **Returned for Corrections**, read the **Records Office remarks** alert, tap **Upload replacement file**, choose the updated file, and tap **Resubmit for verification** (appending the new file and transitioning back to `Under Verification`).
7. **Notifications & Profile:** Tap the **Bell** icon to open notifications (tapping an item marks it read and opens the request), and use the **Profile** tab to update editable details or tap **Log out**.

---

## 2. Administrator Guide (Valex Web Office & Flutter Admin Mode)

1. **Log In:** Open `http://127.0.0.1:8000/login/` and sign in as `admin` / `AdminPass123`. *(Student accounts are rejected from the Web Office.)*
2. **Monitor Dashboard & Reports:** Review system-wide KPIs, status chart, document-type distribution, and recent activities on **Dashboard** (`/`), and open **Reports** (`/reports/`) in the sidebar for turnaround metrics. Completed releases appear under **Document Management -> Released Record** (`?stage=released`), and the searchable **Release Records** log (`/releases/`) is reachable by direct URL.
3. **Assign Submitted Requests:** Go to **Document Management -> Assign** (`?stage=triage`), click **Assign** on a `Submitted` request, select an active Records Personnel user (`records_clerk1` or `records_clerk2`), enter optional routing notes, and click **Assign / route**. *(In Flutter Admin Mode, tap a `Submitted` or `Under Verification` request and choose **Assign records personnel**.)*
4. **Manage Catalog & Accounts:**
   - **Document Catalog (`/document-types/`):** Create/edit document types via in-page modal forms (`code`, `name`, `description`, `guidelines`, `is_active`) and add/edit/delete attachment requirements (`name`, `description`, `is_mandatory`). *(Advanced requirement fields like `allowed_extensions`, `max_file_size_mb`, `display_order`, and `processing_days` are editable via DRF API or Django `/admin/`.)*
   - **Students (`/students/`) & Staff (`/staff/`):** Search/filter accounts, view/edit records in modal dialogs, create new accounts (`/students/new/`, `/staff/new/`), or toggle active status. Administrator accounts cannot be deactivated.

---

## 3. Records Personnel Guide (Valex Web Office & Flutter Staff Mode)

1. **Log In:** Sign in to Valex (`http://127.0.0.1:8000/login/`) or Flutter using `records_clerk1` or `records_clerk2` (`StaffPass123`).
2. **View Assigned Queue:** Open **Document Management** (`For Verification`, `For Processing`, `Ready for Release`, `Released Record`) or Flutter Staff Home. Only requests assigned to you appear. *(In Valex, you can also browse read-only **Students** [`/students/`], **Reports** [`/reports/`], and direct-URL **Release Records** [`/releases/`].)*
3. **Verify Requirements:**
   - In **Valex**, open a request under **For Verification**, click **Start verification** (`Submitted -> Under Verification`), preview uploaded images/PDFs in the modal viewer, mark each requirement **Complete** or **Incomplete** (with remarks), and then:
     - Click **Verify and move to processing** (available once all mandatory requirements are marked Complete); or
     - Enter remarks and click **Return to student for corrections**; or
     - Enter a rejection reason and click **Reject with reason**.
   - In **Flutter Staff Mode**, open an assigned request in `Submitted` or `Under Verification` and tap **Update status / verify** (`Approve to processing`, `Return for corrections`, or `Reject with reason`).
4. **Process & Mark Ready for Release:** Open a request under **For Processing**, optionally save processing notes (`Save processing note` in Valex), enter claiming instructions (or pick a preset chip in Valex), and select **Mark Ready for Release**.
5. **Confirm Release:** Open a request under **Ready for Release**, select the claiming method (`Student Pickup (In-Person)` or `Authorized Representative`), confirm `Receiving person`, and submit **Confirm release** to create a non-deletable `ReleaseRecord`.

---

## 4. Demo Accounts (Safe Non-Sensitive Credentials)

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `AdminPass123` |
| Records Personnel 1 | `records_clerk1` | `StaffPass123` |
| Records Personnel 2 | `records_clerk2` | `StaffPass123` |
| Student 1 | `student_demo1` | `StudentPass123` |
| Student 2 | `student_demo2` | `StudentPass123` |
| Student 3 | `student_demo3` | `StudentPass123` |
