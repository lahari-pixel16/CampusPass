# CampusPass – QR Event Entry

See [DEMO.md](DEMO.md) for the persistent, sign-in-only presentation.

Flask application for student registration, signed passes, staffed entry and attendance reports. Python 3.11 or later. The default SQLite database lives in instance/campus.db.

## Run locally

From the project directory in PowerShell, create and activate an isolated environment.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
flask run
~~~

Open http://127.0.0.1:5000. If activation is disabled, use .\.venv\Scripts\python.exe -m flask run with the installed environment. On macOS or Linux use source .venv/bin/activate.

Seeding creates a random SECRET_KEY in .env when missing and prints a shared random demo password once. Keep it private. Running seed again preserves existing users and event times. This workspace's initial password is in demo.txt, excluded from the distribution. A fresh installation generates its own password.

## Demo walkthrough


| Email | Try |
| --- | --- |
| student@example.com | Open My passes for Build Night. Download its PNG. Open Design Jam for a certificate and feedback. |
| staff@example.com | In a second browser profile open Build Night and scan the PNG or look up CS103. Repeat for the duplicate result. |
| organiser@example.com | Open an event title to review participants, approve Open Mic requests, export attendance and generate a combined certificate PDF. |
| admin@example.com | Inspect audit records, assign roles and manage all events. |
| maya@example.com and arun@example.com | Explore other student histories. |

Build Night ends 5 hours 45 minutes after seeding. Edit its times as organiser for a later demonstration. All dates use the server's local campus time. Camera and offline support require localhost or HTTPS and a compatible browser. Allow camera access. Online assets include Bootstrap, icons, Inter, Chart.js and html5-qrcode. Use manual entry if camera access fails.

## Behaviour

- Only published events accept registrations. Events requiring review queue requests as pending. Approval places them into the seat queue ordered by signup time. A cancellation or capacity increase promotes eligible students. Existing approvals remain valid when review settings change.
- Each signed registration includes an issuance nonce. The server verifies the stored token, approval, event and entry window from one hour before start through end. A database constraint permits one attendance row per registration. Entry requires a live connection.
- Dashboard counts and charts refresh every ten seconds. Registered counts approved seats. Reload for a fresh participant table. Only checked-in students receive certificates and can leave feedback after the event.
- Run python -m pytest -q -p no:cacheprovider for isolated SQLite tests.

## Configuration and deployment

Start with .env.example before first seed. For MySQL create an empty utf8mb4 database and set DATABASE_URL using the illustrated PyMySQL URL with encoded credentials. Use InnoDB. Set MAIL_SERVER, MAIL_USERNAME, MAIL_PASSWORD and MAIL_DEFAULT_SENDER for SMTP with STARTTLS on port 587. Without SMTP the console logs a registration reference. QR delivery is also available on My passes.

For local demos only, use seed.py and Flask's development server. Before deployment provision separate accounts and a stable random SECRET_KEY, enable HTTPS and secure session cookies, use a production WSGI server, and configure shared limiter storage via RATELIMIT_STORAGE_URI with the corresponding backend dependency. The default limiter is process-local. Keep .env, demo.txt and the database private, including when syncing folders. Use database migrations for later schema changes. The built-in PDF fonts have limited character coverage.
Select Enter CampusPass and sign in. In New event or Edit, choose a poster from Photos, preview it, then save. On Campus events, select View full poster.
