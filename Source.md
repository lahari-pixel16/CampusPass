## README.md

```md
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

```

## DEMO.md

```md
# CampusPass presentation

Run Start Demo.cmd and open http://127.0.0.1:5052/welcome. Initial sample credentials are in instance/demo-accounts.txt. Keep that file off the projector. Sign out before changing roles. Restarting preserves registrations, so use a fresh event for each rehearsal.

1. Admin signs in, reviews Users and publishes an event with Vivek Das as manager. Set the time window to include the presentation.
2. Student signs in, registers and downloads the QR PNG from My passes.
3. Scanner staff signs in, selects the event and chooses the saved PNG or scans with the camera. Repeat to show duplicate prevention.
4. Organiser signs in and opens the assigned event for attendance, charts, approval requests and exports.
5. Admin reviews the audit log. New privileged accounts require admin approval. Student accounts sign in after registration.

The initial passwords are for local sample accounts only. Changes made in Profile supersede those initial passwords.

Select Enter CampusPass and sign in. In New event or Edit, choose a poster from Photos, preview it, then save. On Campus events, select View full poster.

Enable Offer participation certificates before saving an event to allow certificate downloads after check-in.

```

## Start Demo.cmd

```cmd
@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" demo.py --open
) else (
  python demo.py --open
)
pause

```

## demo.py

```py
"""Local presentation with individual sign-ins."""
from pathlib import Path
import secrets
from app import create_app
from seed import populate
from flask import redirect


def presentation(password, database='sqlite://'):
    app = create_app(dict(
        SECRET_KEY=secrets.token_urlsafe(48),
        SQLALCHEMY_DATABASE_URI=database,
        SQLALCHEMY_ENGINE_OPTIONS={},
        SESSION_COOKIE_NAME='campuspass_private',
        PRESENTATION=True,
        WTF_CSRF_TIME_LIMIT=None,
        MAIL_SERVER=None,
        RATELIMIT_STORAGE_URI='memory://',
    ))
    with app.app_context():
        populate(password)

    @app.get('/demo')
    def dashboard_menu():
        return redirect('/welcome')

    return app


if __name__ == '__main__':
    folder = Path(__file__).resolve().parent / 'instance'
    folder.mkdir(exist_ok=True)
    key = folder / 'demo-accounts.txt'
    database = folder / 'private-demo.db'
    if not database.exists() and not key.exists():
        with key.open('x', encoding='utf8') as f:
            for name in ('admin','organiser','staff','student','maya','arun'):
                print(name+'@example.com',secrets.token_urlsafe(12),file=f)
    passwords = dict(line.split() for line in key.read_text(encoding='utf8').splitlines()) if key.exists() else {}
    app = presentation(passwords, 'sqlite:///private-demo.db')
    print('Initial demo logins are stored locally in',key)
    import sys
    if '--open' in sys.argv:
        import webbrowser
        from threading import Timer
        Timer(1, webbrowser.open, args=['http://127.0.0.1:5052/demo']).start()
    app.run(port=5052, debug=False, use_reloader=False, threaded=True)

```

## requirements.txt

```txt
Flask>=3.1
Flask-SQLAlchemy
Flask-Login
Flask-WTF
Flask-Mail
Flask-Limiter
PyMySQL[rsa]
qrcode[pil]
itsdangerous
openpyxl
reportlab
python-dotenv
pytest
email-validator

```

## .env.example

```example
FLASK_APP=run
SECRET_KEY=
DATABASE_URL=
# DATABASE_URL=mysql+pymysql://user:password@localhost/campuspass
MAIL_SERVER=
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_DEFAULT_SENDER=

```

## .gitignore

```
.venv/
.env
instance/
__pycache__/
.pytest_cache/
install.log
demo.txt
pytest-cache-files-*/

```

## run.py

```py
from app import create_app

app = create_app()

```

## seed.py

```py
import os
import secrets
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv, set_key
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import User, Event, Attendance, Registration
from app.services.qr_service import issue

def populate(password=None):
    db.create_all()
    if not User.query.first():
        users = []
        if password is None: password = secrets.token_urlsafe(10)
        for i, name in enumerate(['admin','organiser','staff','student','maya','arun']):
            u = User(name=['Nila Rao','Vivek Das','Isha Jain','Lahari','Maya Sen','Arun Roy'][i],
                     email=name+'@example.com', role=name if i<3 else 'student',
                     roll_no=f'CS10{i}', password_hash=generate_password_hash(password[name+"@example.com"] if isinstance(password,dict) else password))
            users.append(u)
            db.session.add(u)
        db.session.flush()
        now = datetime.now()
        for i,(title,category,venue,days,desc) in enumerate([
            ('Build Night','Technical','Innovation Lab',0,'Prototype a campus tool in teams and demo it over pizza.'),
            ('Open Mic','Cultural','Amphitheatre',3,'Take the stage for five minutes of music, poetry or comedy.'),
            ('Sunrise 5K','Sports','East Track',6,'Join the campus running club for a timed loop around the lake.'),
            ('Design Jam','Technical','Studio 2',-3,'Turn sketches into accessible interfaces.')]):
            start = now+timedelta(days=days,minutes=-15)
            e = Event(title=title,category=category,venue=venue,description=desc,start_time=start,
                      end_time=start+timedelta(hours=36 if isinstance(password,dict) and i==0 else 6),capacity=4+i*5,status='published',
                      requires_approval=i==1,organiser_id=users[1].id)
            db.session.add(e)
            db.session.flush()
            for u in users[3:] if i in (0,3) else users[4:]:
                r = Registration(user=u,event=e,status='pending' if i==1 else 'approved')
                db.session.add(r)
                db.session.flush()
                if r.status=='approved':
                    r.token=issue(r)
                if i==3 or (i==0 and u!=users[3]):
                    db.session.add(Attendance(registration_id=r.id,scanned_by=users[2].id,scanned_at=start+timedelta(minutes=u.id)))
        db.session.commit()
        return password



if __name__ == '__main__':
    load_dotenv()
    if not os.getenv('SECRET_KEY'):
        Path('.env').touch()
        set_key('.env','SECRET_KEY',secrets.token_urlsafe(48))
        load_dotenv(override=True)
    with create_app(dict(SECRET_KEY=os.environ['SECRET_KEY'])).app_context():
        password = populate()
        print('Demo password (save locally): ' + password if password else 'Existing users preserved.')

```

## app/__init__.py

```py
from functools import wraps
from importlib import import_module
from datetime import datetime
from flask import Flask, abort, render_template, request, redirect, url_for, session
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError
from .extensions import db, login, csrf, limiter, mail
from .models import User, Event, Audit
from .config import Config


@login.user_loader
def load_user(uid):
    user = db.session.get(User, int(uid))
    return user if user and session.get("login_role") == user.role else None


def role_required(*roles):
    def decorate(fn):
        @wraps(fn)
        @login_required
        def guarded(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return guarded
    return decorate


def manage(eid):
    event = db.get_or_404(Event, eid)
    if current_user.role != 'admin' and not (
        current_user.role == 'organiser' and event.organiser_id == current_user.id
    ):
        abort(403)
    return event


def audit(action, details):
    db.session.add(Audit(user_id=current_user.get_id(), action=action,
                         details=str(details)[:500], ip=request.remote_addr))


def create_app(options=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(options or {})
    @app.before_request
    def poster_limit():
        if request.endpoint == 'events.edit':
            request.max_content_length = 10 * 1024 * 1024

    @app.errorhandler(413)
    def large_poster(exc):
        return 'Please use an image below 10 MB and 24 megapixels. Go back to select a smaller poster.', 413
    if not app.secret_key:
        raise RuntimeError('Set SECRET_KEY or run python seed.py first')
    for extension in (db, login, csrf, limiter, mail):
        extension.init_app(app)
    from .models import CertificateSetting
    with app.app_context():
        if db.inspect(db.engine).has_table('events'):
            CertificateSetting.__table__.create(db.engine, checkfirst=True)
    login.login_view = 'auth.login'
    for name in 'auth events registrations scanner admin reports api'.split():
        app.register_blueprint(import_module('.blueprints.' + name, __name__).bp)

    @app.context_processor
    def context():
        return dict(now=datetime.now())

    @app.after_request
    def headers(response):
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'private, no-store'
        return response

    def error(exc):
        db.session.rollback()
        # SQLAlchemy diagnostic IDs are strings, not HTTP status codes.
        code = 409 if isinstance(exc, IntegrityError) else exc.code
        if request.path == '/api/scan':
            audit('scan denied', code)
            db.session.commit()
            return dict(status='invalid', message=f'Request denied ({code})',
                        student_name='', time=''), code
        return render_template('error.html', code=code), code

    for code in (400, 403, 404, 409, 429, 500, IntegrityError):
        app.register_error_handler(code, error)
    return app

```

## app/blueprints/admin/__init__.py

```py
from flask import Blueprint, request, render_template, redirect, abort
from flask_login import current_user
from ... import role_required, audit, db
from ...models import User, Audit
from ..auth import roles, save_user

bp = Blueprint('admin', __name__)


@bp.route('/users', methods=['GET','POST'])
@role_required('admin')
def users():
    if request.method == 'POST':
        role = request.form['role']
        if role not in roles:
            abort(400)
        if 'uid' in request.form:
            user = db.get_or_404(User, request.form.get('uid', type=int))
            if user == current_user or role not in roles:
                abort(400)
            user.role = role
            audit('role change', f'{user.id} to {role}')
            db.session.commit()
        else:
            audit('create user', role)
            save_user(User(), role)
        return redirect('/users')
    return render_template('admin/users.html', users=User.query.all(), roles=roles)


@bp.get('/audit')
@role_required('admin')
def logs():
    return render_template('admin/log.html', logs=Audit.query.order_by(Audit.id.desc()).all())


@bp.post('/deny/<int:uid>')
@role_required('admin')
def deny(uid):
    user = db.get_or_404(User, uid)
    if not user.role.startswith('pending_'):
        abort(409)
    audit('account declined', user.id)
    user.role = 'denied'
    db.session.commit()
    return redirect('/users')

```

## app/blueprints/api/__init__.py

```py
from collections import Counter
from datetime import datetime, timedelta
from flask import Blueprint, request
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from ... import db, role_required, audit, manage, limiter
from ...models import Event, Attendance, Registration
from ...services.qr_service import verify
from ...services.waitlist_service import lock_event
from ..events import visible

bp = Blueprint('api', __name__)


@bp.post('/api/scan')
@limiter.limit('120/minute')
@role_required('staff')
def scan():
    body = request.get_json(silent=True)
    body = body if isinstance(body,dict) else {}
    token,eid = body.get('token'),body.get('event_id')
    r = None

    def result(status,message,entry=None):
        audit('scan '+status, f'Event {str(eid)[:12]} / registration {r.id if r else "-"} / {message} / {request.user_agent}')
        db.session.commit()
        return dict(status=status,message=message,student_name=r.user.name if r else '',
                    time=entry.scanned_at.isoformat(' ',timespec='seconds') if entry else '')

    data = verify(token) if isinstance(token,str) and token.isascii() and len(token)<=512 else None
    if not data or type(eid)!=int or data['event_id']!=eid:
        return result('invalid','Invalid pass or wrong event')
    e = lock_event(eid)
    r = Registration.query.filter_by(id=data['registration_id'],event_id=eid,status='approved').first()
    if not r or r.token!=token:
        r = None
        return result('invalid','Inactive pass')
    if e.status!='published' or not e.start_time-timedelta(hours=1)<=datetime.now()<=e.end_time:
        return result('invalid','Outside entry window')
    if r.entry:
        return result('duplicate','Already used',r.entry)
    entry = Attendance(registration_id=r.id, scanned_by=current_user.id)
    try:
        db.session.add(entry)
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        if not r.entry:
            raise
        return result('duplicate','Already used',r.entry)
    return result('success','Entry confirmed',entry)


@bp.get('/api/count/<int:eid>')
@role_required('staff')
def count(eid):
    e = db.get_or_404(Event,eid)
    return dict(total=e.taken,inside=sum(bool(r.entry) for r in e.registrations))


@bp.get('/api/stats')
@bp.get('/api/stats/<int:eid>')
@role_required('admin','organiser')
def stats(eid=None):
    events = [manage(eid)] if eid else visible()
    rows = [r for e in events for r in e.registrations]
    times = Counter(r.entry.scanned_at.strftime('%Y-%m-%d %H:%M') for r in rows if r.entry)
    total = sum(e.taken for e in events)
    capacity = sum(e.capacity for e in events)
    return dict(values=[total,sum(times.values()),sum(r.status=='pending' for r in rows),
                        f'{round(total*100/capacity) if capacity else 0}%'],
                times=times,categories=Counter(e.category for e in events))

```

## app/blueprints/auth/__init__.py

```py
from flask import Blueprint, request, render_template, redirect, abort, flash, session
from flask_login import current_user, login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from email_validator import validate_email, EmailNotValidError
from sqlalchemy.exc import IntegrityError
from ...extensions import db, limiter
from ...models import User

bp = Blueprint('auth', __name__)
roles = ('student', 'staff', 'organiser', 'admin')
portals = {
    'student': ('Student', 'mortarboard', 'Discover events, register and open your QR passes.'),
    'admin': ('Admin', 'shield-check', 'Manage accounts, oversee events and review the audit log.'),
    'organiser': ('Organiser', 'calendar-event', 'Publish events, review registrations and track attendance.'),
    'staff': ('Scanner staff', 'qr-code-scan', 'Choose a gate, scan passes and check in attendees.'),
}


def save_user(user, role):
    f = request.form
    try:
        email = validate_email(f['email'], check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        abort(400)
    name, roll, password = f['name'].strip(), f.get('roll','').strip(), f['password']
    if not name or len(name)>100 or len(roll)>40 or role.removeprefix('pending_') not in roles or (role=='student' and not roll):
        abort(400)
    if password or not user.id:
        if not 8 <= len(password) <= 128:
            abort(400)
        user.password_hash = generate_password_hash(password)
    user.name, user.email, user.roll_no, user.role = name, email, roll or None, role
    db.session.add(user)
    db.session.commit()


@bp.get('/login')
def login():
    if current_user.is_authenticated:
        return redirect('/')
    from ..events import published
    return render_template('auth/portals.html', portals=portals, upcoming=published().limit(3).all())


@bp.route('/login/<portal>', methods=['GET','POST'])
@limiter.limit('10/minute', methods=['POST'])
def portal_login(portal):
    if portal not in portals:
        abort(404)
    if current_user.is_authenticated:
        if portal != current_user.role:
            abort(403)
        return redirect('/')
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email'].strip().lower()).first()
        if user and check_password_hash(user.password_hash, request.form['password']) and user.role == portal:
            session.clear()
            session["login_role"] = portal
            login_user(user)
            return redirect('/')
        if user and user.role == 'pending_'+portal and check_password_hash(user.password_hash, request.form['password']):
            return render_template('auth/pending.html', info=portals[portal], portal=portal)
        flash('Sign-in failed. Check your portal, email and password.')
    return render_template('auth/form.html', title='Sign in', portal=portal, info=portals[portal])


@bp.route('/signup', methods=['GET','POST'])
@bp.route('/signup/<portal>', methods=['GET','POST'])
@limiter.limit('20/minute', methods=['POST'])
def signup(portal='student'):
    if portal not in portals:
        abort(404)
    if current_user.is_authenticated:
        if portal != current_user.role:
            abort(403)
        return redirect('/')
    if request.method == 'POST':
        user = User()
        pending = portal != 'student'
        try:
            save_user(user, 'pending_'+portal if pending else portal)
        except IntegrityError:
            db.session.rollback()
            if User.query.filter_by(email=user.email).first():
                message = 'This email is already registered. Sign in through the original portal or use a different email for this account.'
            elif user.roll_no and User.query.filter_by(roll_no=user.roll_no).first():
                message = 'This roll number is already registered. Check the number or sign in to your student account.'
            else:
                raise
            return render_template('auth/form.html', title='Create account', joining=True,
                                   portal=portal, info=portals[portal], portals=portals,
                                   signup_error=message), 409
        if pending:
            return render_template('auth/pending.html', info=portals[portal], portal=portal)
        flash('Account created. Sign in with your new email and password.')
        return redirect('/login/'+portal)
    return render_template('auth/form.html', title='Create account', joining=True,
                           portal=portal, info=portals[portal], portals=portals)


@bp.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    if request.method == 'POST':
        save_user(current_user._get_current_object(), current_user.role)
        flash('Profile saved')
        return redirect('/')
    return render_template('auth/form.html', title='Profile', person=current_user)


@bp.post('/logout')
def logout():
    logout_user()
    session.clear()
    response = redirect('/login')
    response.headers['Clear-Site-Data'] = '"cache"'
    return response

```

## app/blueprints/events/__init__.py

```py
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from flask import current_app, send_from_directory
from PIL import Image, ImageOps
from flask import Blueprint, render_template, request, abort, redirect
from flask_login import current_user, login_required
from ... import manage, role_required, db
from ...models import Event, Registration, Feedback, User, CertificateSetting
from ...services.waitlist_service import lock_event, distribute

bp = Blueprint('events', __name__)


@bp.get('/welcome')
def welcome():
    return render_template('welcome.html')


@bp.get('/posters/<filename>')
def poster(filename):
    event = Event.query.filter_by(banner_url='/posters/'+filename).first_or_404()
    if event.status != 'published':
        if not current_user.is_authenticated:
            abort(404)
        manage(event.id)
    return send_from_directory(Path(current_app.instance_path)/'posters',filename)


def save_poster(upload):
    directory = Path(current_app.instance_path)/'posters'
    directory.mkdir(exist_ok=True)
    filename = uuid4().hex+'.jpg'
    try:
        with Image.open(upload.stream,formats=['PNG','JPEG','WEBP']) as image:
            if image.width*image.height > 24000000:
                abort(413)
            image.thumbnail((2400,2400))
            image = ImageOps.exif_transpose(image).convert('RGBA')
    except (OSError, ValueError, Image.DecompressionBombError):
        abort(400)
    background = Image.new('RGB',image.size,'white')
    background.paste(image,mask=image.getchannel('A'))
    background.save(directory/filename,quality=92)
    return '/posters/'+filename


def published():
    return Event.query.filter_by(status='published').filter(
        Event.end_time >= datetime.now()).order_by(Event.start_time)


@bp.get('/events')
def catalogue():
    mine = {}
    if current_user.is_authenticated and current_user.role == 'student':
        mine = {r.event_id:r.status for r in Registration.query.filter_by(user_id=current_user.id)}
    return render_template('events/grid.html', events=published().all(), mine=mine)


def visible():
    query = Event.query
    if current_user.role == 'organiser':
        query = query.filter_by(organiser_id=current_user.id)
    elif current_user.role != 'admin':
        query = query.filter_by(status='published').filter(Event.end_time >= datetime.now())
    return query.order_by(Event.start_time).all()


@bp.get('/')
def home():
    if not current_user.is_authenticated:
        return welcome()
    events = visible()
    if current_user.role in ('admin','organiser'):
        others = published().filter(Event.organiser_id != current_user.id).all() if current_user.role=='organiser' else []
        return render_template('events/dashboard.html', events=events, others=others)
    mine = {r.event_id:r.status for r in Registration.query.filter_by(user_id=current_user.id)}
    return render_template('events/grid.html', events=events, mine=mine)


@bp.get('/event/<int:eid>')
@role_required('admin','organiser')
def detail(eid):
    event = manage(eid)
    return render_template('events/dashboard.html', event=event, feedback=Feedback.query.filter_by(event_id=eid).all())


@bp.route('/new', methods=['GET','POST'])
@bp.route('/edit/<int:eid>', methods=['GET','POST'])
@role_required('admin','organiser')
def edit(eid=None):
    if eid and request.method=='POST':
        lock_event(eid)
    e = manage(eid) if eid else Event(organiser_id=current_user.id)
    previous_poster = e.banner_url if (e.banner_url or '').startswith('/posters/') else ''
    owners = User.query.filter(User.role.in_(['organiser','admin'])).order_by(User.role.desc(),User.name).all() if current_user.role=='admin' else []
    if request.method=='POST':
        f = request.form
        if 'close' in f and eid:
            e.status = 'closed'
        else:
            if owners and 'owner' in f:
                if f.get('owner',type=int) not in {u.id for u in owners}:
                    abort(400)
                e.organiser_id = int(f['owner'])
            for key, limit in dict(title=120, description=1500, venue=120, category=50, banner_url=500).items():
                value = f[key].strip()
                if len(value)>limit or (not value and key!='banner_url'):
                    abort(400)
                setattr(e,key,value)
            if e.banner_url and not e.banner_url.startswith('https://'):
                abort(400)
            try:
                start,end = [datetime.strptime(f[k], '%Y-%m-%dT%H:%M') for k in ('start','end')]
                capacity = int(f['capacity'])
            except ValueError:
                abort(400)
            if start>=end or not max(1,e.taken)<=capacity<=100000 or f['status'] not in ('draft','published','closed'):
                abort(400)
            e.start_time,e.end_time,e.capacity,e.status = start,end,capacity,f['status']
            e.requires_approval = 'approval' in f
            if e.certificate_setting is None:
                e.certificate_setting = CertificateSetting()
            e.certificate_setting.enabled = 'certificates' in f
            upload = request.files.get('poster')
            if upload:
                e.banner_url = save_poster(upload)
            elif not e.banner_url and 'remove_poster' not in f:
                e.banner_url = previous_poster
        db.session.add(e)
        distribute(e)
        return redirect('/')
    return render_template('events/edit.html', e=e, owners=owners)

```

## app/blueprints/registrations/__init__.py

```py
from datetime import datetime
from flask import Blueprint, abort, redirect, request, render_template, send_file, Response, flash, current_app
from flask_login import current_user
from ... import db, role_required, manage
from ...models import Registration, Feedback
from ...services.waitlist_service import lock_event, distribute
from ...services.qr_service import png

bp = Blueprint('registrations', __name__)


@bp.post('/register/<int:eid>')
@role_required('student')
def register(eid):
    e = lock_event(eid)
    r = Registration.query.filter_by(user_id=current_user.id,event_id=eid).first()
    if e.status!='published' or e.end_time<datetime.now() or (r and r.status!='cancelled'):
        abort(409)
    r = r or Registration(user_id=current_user.id,event_id=eid)
    r.created_at = datetime.now()
    r.status = 'pending' if e.requires_approval else 'waitlisted'
    db.session.add(r)
    distribute(e)
    flash({'approved':'Registration confirmed. Your QR pass is ready.',
           'pending':'Your QR will appear after approval and seat confirmation.',
           'waitlisted':'Your QR will appear when a seat opens.'}[r.status])
    return redirect('/passes')


@bp.post('/decision/<int:eid>/<int:rid>')
@role_required('admin','organiser','student')
def decide(eid,rid):
    e = lock_event(eid)
    r = Registration.query.filter_by(id=rid,event_id=eid).first_or_404()
    action = request.form['action']
    if r.entry or datetime.now()>e.end_time:
        abort(409)
    if current_user.role=='student':
        if r.user_id!=current_user.id or action!='cancelled' or r.status not in ('approved','pending','waitlisted'):
            abort(403)
    else:
        manage(eid)
        if r.status!='pending' or action not in ('rejected','approved'):
            abort(409)
    r.status = 'waitlisted' if action=='approved' else action
    r.token = None
    distribute(e)
    return redirect('/passes' if action=='cancelled' else f'/event/{eid}')


@bp.get('/passes')
@role_required('student')
def passes():
    return render_template('registrations/passes.html', rows=Registration.query.filter_by(user_id=current_user.id).order_by(Registration.created_at.desc()).all())


def owned(rid):
    return Registration.query.filter_by(id=rid,user_id=current_user.id,status='approved').first_or_404()


@bp.get('/qr/<int:rid>.png')
@role_required('student')
def qr(rid):
    return send_file(png(owned(rid).token),mimetype='image/png',download_name='CampusPass.png',as_attachment='save' in request.args)


@bp.get('/calendar/<int:rid>')
@role_required('student')
def calendar(rid):
    e = owned(rid).event
    def escape(s):
        return ''.join(('\\'+c if c in ',;\\' else c) for c in ' '.join(s.splitlines()))
    lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//CampusPass//EN','BEGIN:VEVENT',
             f'UID:event-{e.id}@campuspass',f'DTSTART:{e.start_time:%Y%m%dT%H%M%S}',
             f'DTEND:{e.end_time:%Y%m%dT%H%M%S}','SUMMARY:'+escape(e.title),
             'LOCATION:'+escape(e.venue),'END:VEVENT','END:VCALENDAR','']
    return Response('\r\n'.join(lines), mimetype='text/calendar',headers={'Content-Disposition':'attachment; filename=event.ics'})


@bp.post('/feedback/<int:rid>')
@role_required('student')
def feedback(rid):
    r = owned(rid)
    rating = request.form.get('rating',0,type=int)
    comment = request.form['comment'].strip()
    if not r.entry or r.event.end_time>=datetime.now() or not 1<=rating<=5 or len(comment)>1000:
        abort(400)
    row = Feedback.query.filter_by(user_id=r.user_id,event_id=r.event_id).first() or Feedback(user_id=r.user_id,event_id=r.event_id)
    row.rating,row.comment = rating,comment
    db.session.add(row)
    db.session.commit()
    flash('Feedback saved')
    return redirect('/passes')


@bp.get('/sw.js')
def worker():
    return current_app.send_static_file('js/sw.js')

```

## app/blueprints/reports/__init__.py

```py
from flask import Blueprint, send_file, abort
from ... import manage, role_required
from ...services.report_service import report, certificates
from ..registrations import owned

bp = Blueprint('reports',__name__)


@bp.get('/certificate/<int:rid>')
@role_required('student')
def certificate(rid):
    r = owned(rid)
    if not r.entry or not r.event.offers_certificates:
        abort(403)
    return send_file(certificates([r]),download_name='certificate.pdf',as_attachment=True)


@bp.get('/export/<int:eid>/<fmt>')
@role_required('admin','organiser')
def export(eid,fmt):
    e = manage(eid)
    if fmt=='certificates':
        if not e.offers_certificates:
            abort(403)
        rows = [r for r in e.registrations if r.entry]
        if not rows:
            abort(404)
        return send_file(certificates(rows),download_name='certificates.pdf',as_attachment=True)
    if fmt not in ('csv','xlsx','pdf'):
        abort(404)
    return send_file(report(e,fmt),download_name=f'attendance-{eid}.{fmt}',as_attachment=True)

```

## app/blueprints/scanner/__init__.py

```py
from flask import Blueprint, render_template, request, abort
from ... import db, role_required
from ...models import Event

bp = Blueprint('scanner', __name__)


@bp.get('/scanner/<int:eid>')
@role_required('staff')
def scan(eid):
    e = db.get_or_404(Event,eid)
    if e.status!='published':
        abort(403)
    q = request.args.get('q','').strip().casefold()
    matches = [r for r in e.registrations if q and r.status=='approved' and q in f'{r.user.name} {r.user.roll_no}'.casefold()]
    return render_template('scanner/page.html', e=e, matches=matches[:20], q=q)

```

## app/config.py

```py
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or "sqlite:///campus.db"
    # Read the latest committed seats after waiting on the event lock.
    SQLALCHEMY_ENGINE_OPTIONS = ({"isolation_level": "READ COMMITTED"}
                                 if SQLALCHEMY_DATABASE_URI.startswith("mysql") else {})
    MAIL_SERVER = os.getenv("MAIL_SERVER")
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER")
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    SESSION_COOKIE_SAMESITE = "Lax"
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    MAX_CONTENT_LENGTH = 65536

```

## app/extensions.py

```py
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

db = SQLAlchemy()
login = LoginManager()
csrf = CSRFProtect()
mail = Mail()
limiter = Limiter(key_func=get_remote_address)

```

## app/models.py

```py
from datetime import datetime
from flask_login import UserMixin
from .extensions import db

C = db.Column
S = db.String
I = db.Integer
D = db.DateTime


def fk(target):
    return C(I, db.ForeignKey(target + '.id'), nullable=False)


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = C(I, primary_key=True)
    name = C(S(100), nullable=False)
    email = C(S(254), unique=True, nullable=False)
    roll_no = C(S(40), unique=True)
    password_hash = C(S(255))
    role = C(S(20), nullable=False)
    created_at = C(D, default=datetime.now)


class Event(db.Model):
    __tablename__ = 'events'
    id = C(I, primary_key=True)
    title = C(S(120))
    description = C(S(1500))
    venue = C(S(120))
    category = C(S(50))
    start_time = C(D)
    end_time = C(D)
    capacity = C(I)
    banner_url = C(S(500))
    status = C(S(20))
    requires_approval = C(db.Boolean, default=False)
    organiser_id = fk('users')
    registrations = db.relationship('Registration', backref='event')

    @property
    def taken(self):
        return sum(r.status == 'approved' for r in self.registrations)


    certificate_setting = db.relationship('CertificateSetting', uselist=False, lazy='joined', cascade='all, delete-orphan')

    @property
    def offers_certificates(self):
        # Entries created before this setting retain their original behaviour.
        return self.certificate_setting is None or self.certificate_setting.enabled


class CertificateSetting(db.Model):
    __tablename__ = 'certificate_settings'
    event_id = C(I, db.ForeignKey('events.id'), primary_key=True)
    enabled = C(db.Boolean, nullable=False)


class Registration(db.Model):
    __tablename__ = 'registrations'
    __table_args__ = (db.UniqueConstraint('user_id', 'event_id'),)
    id = C(I, primary_key=True)
    user_id = fk('users')
    user = db.relationship(User)
    event_id = fk('events')
    status = C(S(20))
    token = C(S(512))
    created_at = C(D, default=datetime.now)
    entry = db.relationship('Attendance', uselist=False, backref='registration')


class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = C(I, primary_key=True)
    registration_id = C(I, db.ForeignKey('registrations.id'), unique=True, nullable=False)
    scanned_by = fk('users')
    scanned_at = C(D, default=datetime.now)


class Audit(db.Model):
    __tablename__ = 'audit_logs'
    id = C(I, primary_key=True)
    user_id = C(I, db.ForeignKey('users.id'))
    action = C(S(60))
    details = C(S(500))
    ip = C(S(64))
    created_at = C(D, default=datetime.now)


class Feedback(db.Model):
    __tablename__ = 'feedback'
    __table_args__ = (db.UniqueConstraint('user_id','event_id'), db.CheckConstraint('rating BETWEEN 1 AND 5'))
    id = C(I, primary_key=True)
    event_id = fk('events')
    user_id = fk('users')
    rating = C(I)
    comment = C(S(1000))
    created_at = C(D, default=datetime.now)

```

## app/services/email_service.py

```py
from flask import current_app
from flask_mail import Message
from ..extensions import mail
from .qr_service import png


def notify(r):
    if not current_app.config['MAIL_SERVER']:
        print(f'Pass ready for registration {r.id}')
        return
    try:
        msg = Message('Your CampusPass', recipients=[r.user.email], body=r.event.title)
        msg.attach('pass.png', 'image/png', png(r.token).read())
        mail.send(msg)
    except Exception:
        current_app.logger.exception('Pass delivery failed')

```

## app/services/qr_service.py

```py
import secrets
from io import BytesIO
import qrcode
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData


def serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt='entry-v1')


def issue(r):
    # A nonce distinguishes same-second reissues after cancellation.
    return serializer().dumps(dict(registration_id=r.id, event_id=r.event_id,
                                   nonce=secrets.token_hex(8)))


def verify(token):
    try:
        return serializer().loads(token)
    except BadData:
        return None


def png(token):
    data = BytesIO()
    qrcode.make(token).save(data, format='PNG')
    data.seek(0)
    return data

```

## app/services/report_service.py

```py
import csv
from io import BytesIO, StringIO
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4, landscape


def certificates(rows):
    stream = BytesIO()
    pdf = Canvas(stream,pagesize=landscape(A4))
    for r in rows:
        pdf.setStrokeColorRGB(.31,.27,.9)
        pdf.rect(24,24,794,547)
        pdf.setFillColorRGB(.22,.18,.66)
        for y,size,value in [(485,16,'CAMPUSPASS    /    ATTENDANCE'),(400,36,'Certificate of participation'),
                             (300,32,r.user.name),(244,15,'attended'),(192,26,r.event.title),
                             (110,14,r.event.start_time.strftime('%d %B %Y'))]:
            pdf.setFont('Helvetica-Bold',min(size,700*size/max(1,pdf.stringWidth(value,'Helvetica-Bold',size))))
            pdf.drawCentredString(421,y,value)
        pdf.showPage()
    pdf.save()
    stream.seek(0)
    return stream


def report(e,fmt):
    def safe(value):
        s = str(value or '')
        return "'"+s if s.lstrip().startswith(('=', '+', '-', '@')) else s

    rows = [['Roll','Name','Status','Checked in']]
    for r in e.registrations:
        rows.append([safe(r.user.roll_no),safe(r.user.name),r.status,
                     r.entry.scanned_at.strftime('%Y-%m-%d %H:%M') if r.entry else '-'])
    stream = BytesIO()
    if fmt=='csv':
        buf = StringIO()
        csv.writer(buf).writerows(rows)
        stream.write(buf.getvalue().encode('utf-8-sig'))
    elif fmt=='xlsx':
        book = Workbook()
        for row in rows:
            book.active.append(row)
        for column,width in zip('ABCD',[26,42,18,24]):
            book.active.column_dimensions[column].width = width
        book.save(stream)
    else:
        pdf = Canvas(stream,pagesize=A4)
        for index in range(1,max(2,len(rows)),36):
            pdf.drawString(36,795,e.title[:70])
            for i,row in enumerate([rows[0]]+rows[index:index+36]):
                for x,width,value in zip([36,145,345,440],[100,190,85,120],row):
                    pdf.setFont('Helvetica',min(10,10*width/max(1,pdf.stringWidth(value,'Helvetica',10))))
                    pdf.drawString(x,756-i*19,value)
            pdf.showPage()
        pdf.save()
    stream.seek(0)
    return stream

```

## app/services/waitlist_service.py

```py
from ..extensions import db
from ..models import Registration, Event
from .qr_service import issue
from .email_service import notify


def lock_event(eid):
    # Acquire a write lock before counting seats, including on SQLite.
    Event.query.filter_by(id=eid).update({Event.capacity: Event.capacity})
    return db.get_or_404(Event, eid)


def distribute(event):
    db.session.flush()
    available = event.capacity - event.taken
    issued = []
    if available > 0 and event.status == 'published':
        queue = Registration.query.filter_by(event_id=event.id, status='waitlisted')
        for r in queue.order_by(Registration.created_at, Registration.id).limit(available):
            r.status = 'approved'
            r.token = issue(r)
            issued.append(r)
    db.session.commit()
    for r in issued:
        notify(r)

```

## app/static/app.webmanifest

```webmanifest
{"name":"CampusPass – QR Event Entry","short_name":"CampusPass","start_url":"/welcome","display":"standalone","theme_color":"#4F46E5","background_color":"#F8FAFC","icons":[{"src":"/static/img/icon.svg","sizes":"any","type":"image/svg+xml"}]}

```

## app/static/css/style.css

```css
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{--primary:#4F46E5;--accent:#06B6D4;--bg:#F8FAFC;--success:#16A34A;--warning:#F59E0B;--danger:#DC2626;--surface:white;--ink:#172041;--line:#dce1ef;--link:#4338ca}
:root.dark{color-scheme:dark;--surface:#182137;--bg:#0d1426;--ink:#eef2ff;--line:#36425d;--link:#bcbaff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif}
main{max-width:1220px;padding:clamp(16px,4vw,52px);margin:auto}
nav,.bar{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav{padding:12px 5%;background:var(--surface);border-bottom:1px solid var(--line);gap:4px 22px}
a,summary,.plain,.sort{display:inline-flex;align-items:center;min-height:48px;gap:6px;font-weight:600;text-decoration:none;color:var(--link);cursor:pointer}
a:hover{text-decoration:underline}
.brand{margin-right:auto;font-size:21px;font-weight:800;letter-spacing:-1px}
.brand i,#theme{background:var(--primary);color:white;border-radius:12px;padding:6px 11px}
button,.action{background:var(--primary);color:white;min-height:48px;border:none;border-radius:10px;padding:10px 18px;font:inherit;font-weight:600;cursor:pointer}
button:hover,.action:hover{filter:brightness(.92)}
.plain,.sort{padding:0;background:none;color:var(--link)}
#theme{width:48px;font-size:22px}
header,.banner{background:radial-gradient(circle at 84% 140%,transparent 20%,#ffffff24 20% 28%,transparent 28% 36%,#ffffff19 36% 45%,transparent 45%),linear-gradient(115deg,#282178,#4f46e5 65%,#06b6d4);color:white}
header{padding:clamp(25px,5vw,60px);border-radius:20px}
h1,h2,strong{font-weight:800;letter-spacing:-.04em;line-height:1.15;margin:10px 0 18px}
h1{font-size:clamp(29px,4vw,46px)}
h2{font-size:23px}
small{letter-spacing:.12em;font-size:12px;font-weight:700;color:var(--link)}
header small{color:#acfbff}
.grid,.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:20px;margin:20px 0}
.stats{grid-template-columns:repeat(2,1fr);gap:10px}
strong{display:block;font-size:30px}
section,article{background:var(--surface);border:1px solid var(--line);border-radius:14px;box-shadow:0 5px 18px #17204108;min-width:0;overflow:hidden;overflow-wrap:anywhere}
section,.pad{padding:clamp(15px,2vw,26px)}
section+section:not(.grid section,.stats section){margin-top:16px}
.banner{position:relative;height:135px;background-size:cover}
.b1{background:repeating-radial-gradient(ellipse at 85% 180%,#ffb578 0 18px,#fe7487 19px 38px,#9d3f8b 39px 60px)}
.b2{background:repeating-linear-gradient(125deg,#115e59 0 45px,#14b8a6 45px 65px,#a7f3d0 65px 76px)}
.banner img{width:100%;height:100%;object-fit:cover}
.banner b,.tag{border-radius:9px;background:#eef2ff;color:#3730a3;padding:6px 10px;font-size:14px;display:inline-block}
.banner b{position:absolute;top:16px;left:16px;background:white}
progress{width:100%;accent-color:var(--primary);height:10px}
input,select,textarea{font:inherit;background:var(--surface);color:var(--ink);min-height:48px;padding:10px 12px;border:1px solid var(--line);border-radius:9px;width:100%;margin:6px 0 14px;min-width:0}
input[type=checkbox]{width:20px;vertical-align:middle}
label{display:block;font-weight:500}
.bar{margin:18px 0}
.bar input,.bar select{flex:1 1 150px;margin:0}
.bar select{max-width:230px}
.narrow,#gate{max-width:520px;margin:4vh auto}
.narrow button,#gate>button{width:100%}
.ticket{text-align:center;border-top:6px solid var(--primary)}
.ticket p{margin:18px 0;padding-bottom:18px;border-bottom:2px dashed var(--line)}
.qr{width:min(100%,285px);display:block;margin:auto}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;white-space:nowrap}
td,th{padding:10px;border-bottom:1px solid var(--line);text-align:left}
.chart{height:210px;margin-top:15px}
.chart[data-empty]::before{content:attr(data-empty)}
.portals{max-width:880px;margin:auto;text-align:center}
.launch-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:20px}
.launch-grid .launch-card{margin:0;text-align:left;padding:18px 20px 6px;display:flex;flex-direction:column}
.launch-card button{display:flex;width:100%;align-items:center;gap:12px;text-align:left;font-weight:700;font-size:19px;line-height:1.25;background:transparent;color:var(--ink);padding:0}
.launch-card button span:last-child{margin-left:auto;font-size:24px;color:var(--link)}
.launch-card .portal-icon{flex:none}
.launch-card .open-demo .open-label{background:var(--primary);color:white;padding:10px 12px;font-size:14px;border-radius:10px;white-space:nowrap}
.launch-card summary{font-size:14px}
@media(max-width:430px){.launch-card .open-demo .portal-icon{display:none}}
.launch-card p{margin:12px 0 0;flex:1}
.launch-card:hover,.launch-card:focus-within{border-color:var(--primary)}
@media(max-width:720px){.launch-grid{grid-template-columns:1fr}.launch-card button{font-size:17px}}
.event-preview{text-align:left;margin-top:18px}
.preview-heading{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap}
.preview-heading h2{margin:0}
.preview-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:12px}
.preview-list a{display:grid;gap:4px;padding:14px 18px;background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--primary);border-radius:12px;color:var(--ink);overflow-wrap:anywhere}
.preview-list a:nth-child(2){border-left-color:var(--warning)}
.preview-list a:nth-child(3){border-left-color:var(--accent)}
.preview-list span{font-size:14px;font-weight:400}
article:target{outline:3px solid var(--primary);scroll-margin-top:24px}
.demo-strip{display:flex;align-items:center;gap:4px 20px;flex-wrap:wrap;padding:10px 18px;background:var(--surface);border:1px solid var(--line);border-radius:14px;margin-bottom:24px}
.demo-strip button.plain{padding:0}
.switch-role{padding:10px 16px;border-radius:12px;background:var(--bg);margin-bottom:18px}
.switch-role a{min-height:48px}
.portal-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:28px;text-align:left}
.portal-grid .portal-card{display:flex;flex-direction:column;margin:0;position:relative}
.portal-card .bar{margin:auto 0 0}
.portal-hero{text-align:left;padding:26px 32px}
.portal-hero p{margin:0}
.portal-card .join{border:1px solid var(--line);border-radius:10px;justify-content:center;padding:8px 10px}
.portal-card .bar a{flex:auto;justify-content:center}
.portal-card h2{margin:14px 0 6px}
.portal-card .bar{gap:10px}
.portal-card .action:focus-visible,.portal-card .join:focus-visible{outline:3px solid var(--accent)}
.portal-card .action:hover{filter:none}
.portal-card a:not(.action){position:relative}
.portal-card:hover{border-color:var(--link)}
.portal-icon{display:grid;place-items:center;width:50px;height:50px;border-radius:14px;background:#ede9fe;color:#5039ba;font-size:25px}
.admin .portal-icon{background:#dbeafe;color:#1e40af}
.organiser .portal-icon{background:#ffedd5;color:#9a3412}
.staff .portal-icon{background:#ccfbf1;color:#115e59}
@media(max-width:640px){.portal-grid{grid-template-columns:1fr}}
.chart[data-empty] canvas{display:none}
#gate:has(video){max-width:none}
#reader video{max-height:70vh;object-fit:cover}
button:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.notice{position:fixed;bottom:20px;right:20px;background:#312e81;color:white;padding:16px;border-radius:12px;z-index:9}
#result:not([hidden]){position:fixed;inset:0;z-index:99;display:grid;place-content:center;text-align:center;color:white;background:var(--danger);padding:16px}
#result.success{background:var(--success);color:#06180c}
#result.duplicate{background:var(--warning);color:#231400}
#result button{background:#111827}
#reader{margin-bottom:16px}
@media(min-width:960px){.manager{padding-left:225px}.manager nav{position:fixed;left:0;top:0;bottom:0;width:225px;flex-flow:column;align-items:start;padding:24px;overflow:auto}.stats{grid-template-columns:repeat(4,1fr)}}
.student{--tone:#6240c7}
.admin{--tone:#1d51ba}
.organiser{--tone:#b13e12}
.staff{--tone:#087269}
.portal-card,.auth-panel{border-top:4px solid var(--tone,var(--primary));background:linear-gradient(135deg,color-mix(in srgb,var(--tone,var(--primary)) 8%,var(--surface)),var(--surface) 66%)}
.portal-card .action,.auth-panel form button{background:var(--tone,var(--primary));color:white}
.portal-card .action:hover,.auth-panel form button:hover{filter:brightness(.88)}
.portal-card .join{background:var(--surface)}
.portal-card:hover{border-color:var(--tone);box-shadow:0 10px 28px #17204114}
.auth-panel{padding:clamp(20px,4vw,36px);box-shadow:0 14px 46px #27216714}
.auth-panel .portal-icon{margin:10px 0 18px;width:58px;height:58px;font-size:28px}
.auth-panel h1{font-size:clamp(26px,4vw,34px)}
.auth-panel input:focus{outline:2px solid var(--tone,var(--primary));outline-offset:2px}
.auth-panel form button{margin:6px 0 10px}
body:has(.auth-panel),body:has(.portals){min-height:100vh;background:radial-gradient(ellipse at 10% 5%,#7c3aed18,transparent 60%),radial-gradient(ellipse at 100% 80%,#06b6d41c,transparent 60%),var(--bg)}

```

## app/static/img/icon.svg

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><rect width="512" height="512" rx="104" fill="#4f46e5"/><path fill="none" stroke="white" stroke-width="38" d="M96 96h110v110H96zM306 96h110v110H306zM96 306h110v110H96zM306 286v70h100v80"/></svg>

```

## app/static/js/app.js

```js
const one = s=>document.querySelector(s), all = s=>[...document.querySelectorAll(s)]
const root=document.documentElement
if(one('#poster')){
  const input=one('#poster'), preview=one('#poster-preview'), initial=preview.getAttribute('src')
  input.onchange=()=>{
    if(preview.src.startsWith('blob:')) URL.revokeObjectURL(preview.src)
    const file=input.files[0]
    input.setCustomValidity(file && file.size>=10485760?'Choose a file below 10 MB.':'')
    preview.hidden=!file&&!initial
    if(!preview.hidden)preview.src=file?URL.createObjectURL(file):initial
  }
}
root.classList.toggle('dark',localStorage.theme==='dark')
one('#theme').onclick=()=>localStorage.theme=root.classList.toggle('dark')?'dark':'light'
setTimeout(()=>all('.notice').forEach(n=>n.remove()),4500)
function filterRows(){
  const q=one('.search').value.toLowerCase(), category=one('#filter')?.value
  const rows=all('tbody tr,article[data-category]')
  for(const row of rows) row.hidden=!row.textContent.toLowerCase().includes(q) || Boolean(category && row.dataset.category!==category)
  if(one('#empty')) one('#empty').hidden=rows.some(r=>!r.hidden)
}
all('.search,#filter').forEach(el=>el.oninput=filterRows)
all('.sort').forEach((b,i)=>{
  let dir=1
  b.onclick=()=>{
    const value=r=>r.cells[i]?.textContent.trim()||''
    all('tbody tr').sort((a,b)=>dir*value(a).localeCompare(value(b),undefined,{numeric:true})).forEach(r=>one('tbody').append(r))
    dir*=-1
  }
})
const charts={}
async function refresh(){
  const data=await (await fetch(one('.stats').dataset.url)).json()
  all('.stats strong').forEach((el,i)=>el.textContent=data.values[i])
  data.attendance=data.values[0]?{'Checked in':data.values[1],'Not yet arrived':data.values[0]-data.values[1]}:{}
  for(const id of ['times','attendance','categories']){
    const entries=Object.entries(data[id]).sort()
    const canvas=one('#'+id)
    if(!canvas)continue
    const summary=entries.map(([key,n])=>key+' ('+n+')').join(' · ')
    canvas.setAttribute('aria-label',summary)
    if(!window.Chart || !entries.length){
      canvas.parentElement.dataset.empty=summary||'No activity yet'
      continue
    }
    delete canvas.parentElement.dataset.empty
    charts[id]?.destroy()
    charts[id]=new Chart(canvas,{type:id==='times'?'bar':id==='attendance'?'pie':'doughnut',
      data:{labels:entries.map(x=>x[0]),datasets:[{label:'Count',data:entries.map(x=>x[1]),backgroundColor:['#4f46e5','#06b6d4','#f59e0b','#16a34a']}]},
      options:{maintainAspectRatio:false,animation:false,plugins:{legend:{display:id!=='times',position:'bottom'}}}})
  }
}
if(one('.stats')) window.addEventListener('load',()=>{refresh();setInterval(refresh,10000)})
if('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js')
window.addEventListener('pageshow',event=>{if(event.persisted) location.reload()})

```

## app/static/js/scanner.js

```js
const gate=one('#gate'),eid=Number(gate.dataset.id),panel=one('#result')
let busy=false,audioContext
async function updateCount(){
  try{
    const d=await (await fetch('/api/count/'+eid)).json()
    one('#counter').textContent=d.inside+' / '+d.total+' checked in'
  }catch{one('#counter').textContent='Count unavailable'}
}
updateCount()
setInterval(updateCount,10000)
function soundReady(){
  if(window.AudioContext){
    audioContext??=new AudioContext()
    audioContext.resume()
  }
}
async function check(token){
  if(busy)return
  busy=true
  let d
  try{
    const response=await fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':one('meta[name=csrf]').content},body:JSON.stringify({event_id:eid,token})})
    d=await response.json()
  }catch{d={status:'invalid',message:'Unable to confirm. Check connection and sign-in.'}}
  panel.className=d.status
  one('#result h1').textContent=d.message
  one('#result p').textContent=[d.student_name,d.time].filter(Boolean).join(' · ')
  panel.hidden=false
  one('#result button').focus()
  updateCount()
  if(audioContext){
    const tone=audioContext.createOscillator()
    tone.frequency.value=d.status==='success'?880:240
    tone.connect(audioContext.destination)
    tone.start()
    tone.stop(audioContext.currentTime+.13)
  }
}
one('#result button').onclick=()=>{panel.hidden=true;setTimeout(()=>busy=false,750)}
all('[data-token]').forEach(b=>b.onclick=()=>{soundReady();check(b.dataset.token)})
let reader
async function stopVideo(){
  if(reader?.isScanning) await reader.stop()
  one('#camera').textContent='Start camera'
}
one('#camera').onclick=async()=>{
  soundReady()
  try{
    if(reader?.isScanning){await stopVideo();return}
    reader??=new Html5Qrcode('reader')
    await reader.start({facingMode:'environment'},{fps:8},check)
    one('#camera').textContent='Stop camera'
    one('#hint').textContent='Hold the QR in view'
  }catch{one('#hint').textContent='Camera unavailable. Try a saved image or manual entry.'}
}
async function scanPicture(file){
  if(!file || busy)return
  try{
    await stopVideo()
    reader??=new Html5Qrcode('reader')
    const token=await reader.scanFile(file,true)
    one('#hint').textContent=''
    await check(token)
  }catch{one('#hint').textContent='Could not read this QR. Try the original PNG or manual entry.'}
}
one('#qr-file').onchange=async e=>{
  soundReady()
  await scanPicture(e.target.files[0])
  e.target.value=''
}

```

## app/static/js/sw.js

```js
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()))
self.addEventListener('activate',event=>event.waitUntil(Promise.all([caches.delete('passes-v1'),self.clients.claim()])))

```

## app/templates/admin/log.html

```html
{% extends 'base.html' %}
{% block content %}<h1>Audit log</h1><section>{{tablehead(['Time','User ID','Action','Details','IP'])}}{% for l in logs %}<tr>{% for v in [l.created_at,l.user_id,l.action,l.details,l.ip] %}<td>{{v}}</td>{% endfor %}</tr>{% else %}<tr><td>No activity recorded.</td></tr>{% endfor %}</tbody></table></div></section>{% endblock %}

```

## app/templates/admin/users.html

```html
{% extends 'base.html' %}
{% macro selectrole(selected) %}<select aria-label="Role" name="role">{% for s in roles %}<option {{'selected' if s==selected}}>{{s}}</option>{% endfor %}</select>{% endmacro %}
{% block content %}<h1>Users</h1>
{% set pending = users|selectattr('role','in',['pending_admin','pending_organiser','pending_staff'])|list %}
{% if pending %}<section><h2>Account requests ({{pending|length}})</h2>
<p>Verify the applicant's campus identity before granting access.</p>
{% for u in pending %}<form method="post" class="bar">{{csrf()}}<input type="hidden" name="uid" value="{{u.id}}">
<strong>{{u.name}}</strong> {{u.email}} <button name="role" value="{{u.role[8:]}}">Approve {{u.role[8:]}}</button>
<button name="role" class="plain" value="denied" formaction="/deny/{{u.id}}">Decline</button></form>{% endfor %}</section>{% endif %}<section><details><summary>Add account</summary><form method="post">{{csrf()}}{% include 'auth/fields.html' %}{{selectrole('student')}}<button>Create</button></form></details></section>
<section>{{tablehead(['Name','Email','Role'])}}{% for u in users if u.role in roles %}<tr><td>{{u.name}}</td><td>{{u.email}}</td><td>{% if u.id!=current_user.id %}<form method="post" class="bar">{{csrf()}}<input type="hidden" name="uid" value="{{u.id}}">{{selectrole(u.role)}}<button>Save</button></form>{% else %}{{u.role}}{% endif %}</td></tr>{% endfor %}</tbody></table></div></section>{% endblock %}

```

## app/templates/auth/fields.html

```html
{% if title!='Sign in' %}
<label>Full name<input name="name" required maxlength="100" value="{{ person.name if person else '' }}"></label>
{% if not joining or portal=='student' %}<label>Roll number {{ '(required for students)' if roles else '' }}<input name="roll" maxlength="40" value="{{ (person.roll_no or '') if person else '' }}" {{ 'required' if not roles and (not person or person.role=='student') }}></label>{% endif %}{% endif %}
<label>Email<input type="email" autocomplete="{{'username' if title=='Sign in' else 'email'}}" name="email" required maxlength="254" value="{{ person.email if person else '' }}"></label>
<label>Password {{ '(leave empty to keep)' if person else '' }}<input type="password" autocomplete="{{'current-password' if title=='Sign in' else 'new-password'}}" name="password" minlength="8" maxlength="128" {{ 'required' if not person }}></label>

```

## app/templates/auth/form.html

```html
{% extends 'base.html' %}
{% block content %}
<section class="narrow auth-panel {{portal}}">
{% if signup_error %}<p role="alert" class="alert alert-warning">{{signup_error}}</p>
<a href="/login">Choose a sign-in portal</a>{% endif %}
{% if person %}<small>{{role|upper}}</small><h1>Profile</h1>
{% else %}
<a href="/login">&larr; All portals</a>
<i class="bi bi-{{info[1]}} portal-icon"></i>
<h1>{{'Register as a student' if joining and portal=='student' else 'Create ' ~ info[0] ~ ' account' if joining else info[0] ~ ' sign in'}}</h1>
{% if joining and portal!='student' %}
<p>Your account will need approval from a campus administrator.</p>
{% elif joining and portal=='student' %}<p>Choose an event after signup to receive your personal QR pass.</p>
{% else %}<p>{{info[2]}}</p>{% endif %}
{% endif %}
<form method="post">{{csrf()}}{% include 'auth/fields.html' %}
<button>{{'Save changes' if person else 'Create account' if joining else 'Sign in as ' ~ info[0]}}</button></form>
{% if joining %}<a href="/login/{{portal}}">Already registered? Sign in</a>
<details><summary>Other sign-in options</summary>{% for key,item in portals.items() if key!=portal %}<a href="/login/{{key}}">{{item[0]}}</a> {% endfor %}</details>
{% elif not person %}<a href="/signup/{{portal}}">Create {{info[0]}} account</a>{% endif %}
</section>{% endblock %}

```

## app/templates/auth/pending.html

```html
{% extends 'base.html' %}
{% block content %}<section class="narrow"><small>{{info[0]|upper}} ACCOUNT</small>
<h1>Awaiting approval</h1><p>Your details are saved. A campus administrator must approve your role before you can sign in.</p>
<a href="/login/{{portal}}">Return to sign in</a></section>{% endblock %}
```

## app/templates/auth/portals.html

```html
{% extends 'base.html' %}
{% block content %}
<div class="portals">
  <header class="portal-hero"><small>CHAITANYA (DEEMED TO BE UNIVERSITY)</small>
  <h1>CampusPass</h1>
  <p>Choose your role and sign in with your own account.</p></header>
  <div class="portal-grid">
    {% for key, info in portals.items() %}
    <section class="portal-card {{key}}" aria-labelledby="title-{{key}}">
      <i class="bi bi-{{info[1]}} portal-icon" aria-hidden="true"></i>
      <h2 id="title-{{key}}">{{info[0]}}</h2>
      <p>{{info[2]}}</p>
      <div class="bar">
        <a class="action" aria-label="Sign in as {{info[0]}}" href="/login/{{key}}">Sign in as {{info[0]}}</a>
        <a class="join" aria-label="Create account for {{info[0]}}" href="/signup/{{key}}">{{'Create account' if key=='student' else 'Request access'}}</a>
      </div>
    </section>
    {% endfor %}
  </div>
  {% if upcoming %}
  <div class="event-preview">
    <div class="preview-heading"><h2>Campus events</h2><a href="/events">View all events &rarr;</a></div>
    <div class="preview-list">
    {% for e in upcoming %}
      <a href="/events#event-{{e.id}}"><small>{{'LIVE NOW' if e.start_time<=now else e.start_time.strftime('%d %b')|upper}}</small>
      <b>{{e.title}}</b><span>{{e.venue}} &middot; {{e.start_time.strftime('%H:%M')}}</span></a>
    {% endfor %}
    </div>
  </div>
  {% endif %}
</div>
{% endblock %}

```

## app/templates/base.html

```html
{% macro csrf() %}<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">{% endmacro %}
{% macro badge(label) %}<span class="tag"><i class="bi bi-{{ 'check-circle' if label in ['approved','published','Checked in'] else 'info-circle' }}"></i> {{ label|capitalize }}</span>{% endmacro %}
{% macro tablehead(headers) %}<input class="search" type="search" placeholder="Search table" aria-label="Search table"><div class="scroll"><table><thead><tr>{% for h in headers %}<th><button class="sort">{{ h }} ↕</button></th>{% endfor %}</tr></thead><tbody>{% endmacro %}
{% set role=current_user.role if current_user.is_authenticated else '' %}
{% set manager=role in ['admin','organiser'] %}
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CampusPass · QR Event Entry</title>
<meta name="csrf" content="{{ csrf_token() }}">
<link rel="manifest" href="/static/app.webmanifest">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css">
<link rel="stylesheet" href="/static/css/style.css">
<script defer src="/static/js/app.js"></script></head>
<body class="{{ 'manager' if manager else '' }}">
<nav><a class="brand" href="/"><i class="bi bi-qr-code"></i> CampusPass</a>
{% if manager or not role %}<a href="/events">Campus events</a>{% endif %}
{% if not role and request.endpoint=='events.catalogue' %}<a href="/login">All portals</a>{% endif %}
{% if role %}<a href="/"><i class="bi bi-grid"></i> {{ 'Dashboard' if manager else 'Events' }}</a>
{% if role=='student' %}<a href="/passes">My passes</a>{% endif %}
{% if manager %}<a href="/new">+ New event</a>{% endif %}
{% if role=='admin' %}<a href="/users">Users</a><a href="/audit">Audit log</a>{% endif %}
<a href="/profile">{{ current_user.name }} ({{role|capitalize}})</a><form action="/logout" method="post">{{ csrf() }}<button class="plain">Sign out</button></form>{% endif %}
{% if config.PRESENTATION and not role %}<small>DEMO &middot; SAMPLE DATA ONLY</small>{% endif %}
<button id="theme" aria-label="Toggle dark mode">◐</button></nav>
<main>
{% for msg in get_flashed_messages() %}<div class="notice" role="status">{{ msg }}</div>{% endfor %}
{% block content %}{% endblock %}</main></body></html>

```

## app/templates/error.html

```html
{% extends 'base.html' %}
{% block content %}<section><h1>{{code}}</h1><p>{{ {400:'Check the form values or refresh and try again.',403:'Your account cannot access this page.',404:'There is nothing here yet.',409:'Record unavailable or already in use. Check email, roll number or registration status.',429:'Too many attempts. Try again shortly.',500:'Something went wrong. Please try again.'}.get(code) }}</p><a href="/">Back home</a></section>{% endblock %}

```

## app/templates/events/dashboard.html

```html
{% extends 'base.html' %}
{% block content %}
<small>{{role|upper}} / LIVE OVERVIEW</small><h1>{{event.title if event else 'Admin dashboard' if role=='admin' else 'Organiser dashboard'}}</h1>
{% if event and event.banner_url %}<a target="_blank" rel="noopener noreferrer" href="{{event.banner_url}}">View full poster</a> &middot; {% endif %}{% if event %}<a href="/edit/{{event.id}}">Edit event</a> · {{badge(event.status)}}{% endif %}
<div class="stats" data-url="/api/stats{{'/'+event.id|string if event else ''}}">{% for label in ['Registered','Checked in','Pending','Capacity used'] %}<section>{{label}}<strong><span class="spinner-border spinner-border-sm"></span></strong></section>{% endfor %}</div>
<div class="grid"><section>Check-ins per minute<div class="chart"><canvas id="times"></canvas></div></section><section>Attendance<div class="chart"><canvas id="attendance"></canvas></div></section>{% if not event %}<section>Events by category<div class="chart"><canvas id="categories"></canvas></div></section>{% endif %}</div>
<section>{% if event %}<h2>Participants</h2><div class="bar">{% for fmt in ['csv','xlsx','pdf','certificates'] if fmt!='certificates' or event.offers_certificates %}<a href="/export/{{event.id}}/{{fmt}}">{{fmt|upper}}</a>{% endfor %}</div>
{{tablehead(['Name','Roll','Status','Entry','Review'])}}
{% for r in event.registrations %}<tr><td>{{r.user.name}}</td><td>{{r.user.roll_no}}</td><td>{{badge(r.status)}}</td><td>{{r.entry.scanned_at.strftime('%H:%M') if r.entry else '—'}}</td><td>{% if r.status=='pending' %}<form method="post" action="/decision/{{event.id}}/{{r.id}}">{{csrf()}}<button name="action" value="approved">Approve</button> <button class="plain" name="action" value="rejected">Reject</button></form>{% endif %}</td></tr>{% else %}<tr><td>No participants yet.</td></tr>{% endfor %}
{% else %}<h2>{{'My events' if role=='organiser' else 'All events'}}</h2>{{tablehead(['Event','Start','Seats','Status','Manage'])}}
{% for e in events %}<tr><td><a href="/event/{{e.id}}">{{e.title}}</a></td><td>{{e.start_time.strftime('%Y-%m-%d %H:%M')}}</td><td>{{e.taken}} / {{e.capacity}}</td><td>{{badge(e.status)}}</td><td><a href="/edit/{{e.id}}">Edit</a></td></tr>{% else %}<tr><td>Create your first event.</td></tr>{% endfor %}{% endif %}
</tbody></table></div></section>
{% if others %}<section><h2>Elsewhere on campus</h2>
<p>These events belong to other organisers. Your dashboard counts only your events.</p>
{% for e in others %}<div><a href="/events#event-{{e.id}}">{{e.title}}</a> &middot; {{e.start_time.strftime('%d %b, %H:%M')}} &middot; {{e.venue}}</div>{% endfor %}
</section>{% endif %}
{% if event %}<section><h2>Feedback</h2>{% if feedback %}Average {{(feedback|sum(attribute='rating')/feedback|length)|round(1)}} / 5{% endif %}{% for f in feedback %}<p>{{f.rating}} ★ · {{f.comment}}</p>{% else %}No feedback yet.{% endfor %}</section>{% endif %}
<script defer src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7"></script>{% endblock %}

```

## app/templates/events/edit.html

```html
{% extends 'base.html' %}
{% block content %}<section class="narrow"><h1>{{'Edit' if e.id else 'New'}} event</h1><form method="post" enctype="multipart/form-data">{{csrf()}}
<label>Choose poster from Photos<input type="file" id="poster" name="poster" accept="image/png,image/jpeg,image/webp"></label>
<p>PNG, JPG or WebP under 10 MB. An upload takes priority over a banner link.</p>
<img id="poster-preview" alt="Poster preview" style="width:100%;max-height:360px;object-fit:contain" {% if e.banner_url %}src="{{e.banner_url}}"{% else %}hidden{% endif %}>
{% if (e.banner_url or '').startswith('/posters/') %}<label><input name="remove_poster" type="checkbox"> Remove uploaded poster</label>{% endif %}
{% for k in ['title','description','venue','category','banner_url'] %}<label>{{k|replace('_',' ')|capitalize}} {{'(optional HTTPS)' if k=='banner_url'}}<input name="{{k}}" value="{{'' if k=='banner_url' and (e[k] or '').startswith('/posters/') else (e[k] or '')}}" {{'required' if k!='banner_url'}} maxlength="{{ {'description':1500,'category':50,'banner_url':500}.get(k,120) }}"></label>{% endfor %}
{% for k in ['start','end'] %}<label>{{k|capitalize}} (campus time)<input name="{{k}}" type="datetime-local" required value="{{ e[k+'_time'].strftime('%Y-%m-%dT%H:%M') if e.id else '' }}"></label>{% endfor %}
<label>Capacity<input type="number" name="capacity" min="{{[1,e.taken]|max}}" max="100000" required value="{{e.capacity or 50}}"></label>
{% if owners %}<label>Event manager<select name="owner">{% for u in owners %}<option value="{{u.id}}" {{'selected' if e.id and e.organiser_id==u.id}}>{{u.name}} ({{u.role}})</option>{% endfor %}</select></label>{% endif %}
<label>Status<select name="status">{% for s in ['draft','published','closed'] %}<option {{'selected' if e.status==s or (not e.id and config.PRESENTATION and s=='published')}}>{{s}}</option>{% endfor %}</select></label>
<p>Published events appear on the Student and Scanner staff dashboards until the event ends.</p>
<label><input type="checkbox" name="approval" {{'checked' if e.requires_approval}}> Require approval</label><label><input type="checkbox" name="certificates" {{'checked' if e.id and e.offers_certificates}}> Offer participation certificates</label>
<p>Only checked-in students can download a certificate. Turning this off also disables bulk certificate downloads.</p>
<button>Save event</button></form>
{% if e.id %}<form method="post">{{csrf()}}<button name="close" class="plain">Close event</button></form>{% endif %}</section>{% endblock %}

```

## app/templates/events/grid.html

```html
{% extends 'base.html' %}
{% block content %}
<header><small>{{ 'GATE STAFF' if role=='staff' else 'CAMPUS EVENTS' }}</small><h1>{{ 'Choose your gate' if role=='staff' else 'Find your next event' }}</h1>
<p>{{ 'Select an event to start scanning.' if role=='staff' else 'Explore what’s on campus and keep your entry passes in one place.' }}</p></header>
<div class="bar"><input type="search" class="search" placeholder="Search events or venues" aria-label="Search events"><select id="filter" aria-label="Category"><option value="">All categories</option>{% for c in events|map(attribute='category')|unique %}<option>{{ c }}</option>{% endfor %}</select></div>
<div class="grid">
{% for e in events %}<article id="event-{{e.id}}" data-category="{{e.category}}">
<div class="banner b{{loop.index0%3}}">{% if e.banner_url %}<img src="{{e.banner_url}}" alt="">{% endif %}<b>{{e.start_time.strftime('%d %b')}}</b></div>
<div class="pad">{% if e.banner_url %}<a href="{{e.banner_url}}" target="_blank" rel="noopener noreferrer">View full poster &#8599;</a><br>{% endif %}<small>{{e.category|upper}}</small><h2>{{e.title}}</h2><p>{{e.description}}</p>{% if e.offers_certificates %}<p class="tag">Participation certificate available</p>{% endif %}
<p><i class="bi bi-clock"></i> {{e.start_time.strftime('%a, %H:%M')}} · {{e.venue}}</p>
<progress max="{{e.capacity}}" value="{{e.taken}}" aria-label="Registration"></progress><p>{{e.taken}} / {{e.capacity}} seats filled</p>
{% if role=='staff' %}<a class="action" href="/scanner/{{e.id}}">Open scanner</a>
{% elif not role %}<a class="action" href="/login/student">Sign in to register</a> <a href="/signup/student">Create account</a>
{% elif manager %}{% if role=='admin' or e.organiser_id==current_user.id %}<a href="/event/{{e.id}}">Manage event</a>{% else %}{{badge('Published')}}{% endif %}
{% elif mine.get(e.id) and mine[e.id]!='cancelled' %}<a href="/passes">{{badge(mine[e.id])}} View pass</a>
{% else %}<form method="post" action="/register/{{e.id}}">{{csrf()}}<button>{{ 'Request approval' if e.requires_approval else 'Join waitlist' if e.taken>=e.capacity else 'Register' }}</button></form>{% endif %}</div></article>{% endfor %}
</div><p id="empty" {{'hidden' if events}}>No matching events.</p>{% endblock %}

```

## app/templates/registrations/passes.html

```html
{% extends 'base.html' %}
{% block content %}<h1>My passes</h1><p id="offline">Save a PNG for offline entry on your own device.</p><div class="grid">
{% for r in rows %}{% set e=r.event %}<article class="ticket pad"><small>{{ e.category|upper }}</small><h2>{{e.title}}</h2>
{{badge('Checked in' if r.entry else 'Expired' if e.end_time<now else r.status)}} {% if e.status!='published' %}{{badge(e.status)}}{% endif %}
<p>{{e.start_time.strftime('%d %b %Y · %H:%M')}}<br>{{e.venue}} · {{current_user.name}} &middot; {{current_user.roll_no}}</p>
{% if r.status=='pending' %}<p>Waiting for organiser approval. Your QR will appear here once your seat is confirmed.</p>
{% elif r.status=='waitlisted' %}<p>Waiting for a seat. Your QR will appear automatically when a place opens.</p>{% endif %}
{% if r.status=='approved' %}
<img class="qr" alt="Entry QR for {{e.title}}" src="/qr/{{r.id}}.png">
<div class="online"><a href="/qr/{{r.id}}.png?save">Download PNG</a> · <a href="/calendar/{{r.id}}">Calendar</a>
{% if r.entry %}{% if e.offers_certificates %}<a class="action" href="/certificate/{{r.id}}">Certificate PDF</a>{% endif %}
{% if e.end_time<now %}<form method="post" action="/feedback/{{r.id}}">{{csrf()}}<label>Rating<select name="rating">{% for n in range(5,0,-1) %}<option value="{{n}}">{{n}} / 5</option>{% endfor %}</select></label><label>Comments<textarea maxlength="1000" name="comment"></textarea></label><button>Save feedback</button></form>{% endif %}{% endif %}</div>
{% endif %}
{% if not r.entry and r.status in ['approved','pending','waitlisted'] and e.end_time>=now %}<form class="online" method="post" action="/decision/{{e.id}}/{{r.id}}">{{csrf()}}<button class="plain" name="action" value="cancelled">Cancel registration</button></form>{% endif %}</article>
{% else %}<p>No passes yet. <a href="/">Explore events</a></p>{% endfor %}</div>{% endblock %}

```

## app/templates/scanner/page.html

```html
{% extends 'base.html' %}
{% block content %}<section id="gate" data-id="{{e.id}}"><small>GATE / <span id="counter">Loading…</span></small><h1>{{e.title}}</h1>
<div id="reader"></div><button id="camera">Start camera</button><p id="hint" role="status"></p>
<label>Scan a saved QR image<input id="qr-file" type="file" accept="image/png,image/jpeg,image/webp"></label>
<details {{'open' if q}}><summary>Manual entry</summary><form class="bar"><input name="q" placeholder="Roll number or name" aria-label="Roll number or name" value="{{q}}" required><button>Find</button></form>
{% for r in matches %}<p>{{r.user.name}} · {{r.user.roll_no}} <button data-token="{{r.token}}">Check in</button></p>{% else %}{% if q %}No approved participants found.{% endif %}{% endfor %}</details>
<div id="result" hidden role="alert"><h1></h1><p></p><button>Next scan</button></div></section>
<script defer src="https://unpkg.com/html5-qrcode@2.3.8/html5-qrcode.min.js"></script>
<script defer src="/static/js/scanner.js"></script>{% endblock %}

```

## tests/__init__.py

```py
"""CampusPass tests."""

```

## tests/test_app.py

```py
from datetime import datetime,timedelta
import pytest
from app import create_app,db
from app.models import Event,User,Registration,Attendance,Audit
from app.services.qr_service import verify


@pytest.fixture()
def client():
    app=create_app(dict(TESTING=True,SECRET_KEY='test',SQLALCHEMY_DATABASE_URI='sqlite://',
                        WTF_CSRF_ENABLED=False,RATELIMIT_ENABLED=False,MAIL_SERVER=None))
    with app.app_context():
        db.create_all()
        for i,role in enumerate(['admin','staff','student','student','organiser'],1):
            db.session.add(User(id=i,name=f'User{i}',email=f'u{i}@example.com',role=role,roll_no=str(i)))
        db.session.flush()
        db.session.add(Event(title='Demo',description='Demo',venue='Hall',category='Tech',capacity=1,
                             start_time=datetime.now(),end_time=datetime.now()+timedelta(hours=1),
                             status='published',organiser_id=5))
        db.session.commit()
    return app.test_client()


def as_user(c,uid):
    with c.session_transaction() as s:
        s['_user_id']=str(uid)
        with c.application.app_context():
            s['login_role']=db.session.get(User,uid).role


def test_scan(client):
    c=client
    as_user(c,3)
    assert c.post('/register/1').status_code==302
    with c.application.app_context():
        token=Registration.query.one().token
        assert verify(token)['event_id']==1 and verify(token+'x') is None
    assert c.get('/certificate/1').status_code==403
    as_user(c,2)
    def scan(t,e=1):
        return c.post('/api/scan',json={'token':t,'event_id':e}).get_json()
    assert scan(token+'x')['status']=='invalid'
    assert scan(token,2)['status']=='invalid'
    first=scan(token)
    assert first['status']=='success'
    second=scan(token)
    assert second['status']=='duplicate' and first['time']==second['time']
    with c.application.app_context():
        assert Attendance.query.count()==1 and Audit.query.count()==4
    assert c.get('/export/1/pdf').status_code==403
    as_user(c,3)
    for path in ['/passes','/certificate/1','/calendar/1','/qr/1.png']:
        assert c.get(path).status_code==200
    as_user(c,5)
    for fmt in ['pdf','csv','xlsx','certificates']:
        assert c.get('/export/1/'+fmt).status_code==200


def test_waitlist(client):
    for uid in [3,4]:
        as_user(client,uid)
        client.post('/register/1')
    with client.application.app_context():
        assert Registration.query.filter_by(user_id=4).one().status=='waitlisted'
    as_user(client,3)
    client.post('/decision/1/1',data={'action':'cancelled'})
    with client.application.app_context():
        assert Registration.query.filter_by(user_id=4).one().token
        assert Event.query.one().taken==1


def test_pages(client):
    for uid,paths in [(1,['/users','/audit','/event/1','/new','/edit/1','/api/stats/1']),
                      (2,['/scanner/1?q=A','/api/count/1']),(3,['/passes']),(5,['/api/stats'])]:
        as_user(client,uid)
        for path in paths+['/','/profile']:
            assert client.get(path).status_code==200


def test_signup(client):
    assert client.get('/login').status_code==200
    client.post('/signup',data=dict(name='Sam',email='sam@example.com',roll='SAM',password='demopass',role='admin'))
    with client.application.app_context():
        assert User.query.filter_by(name='Sam').one().role=='student'


def test_duplicate_signup(client):
    for portal,email,message in [('admin','u3@example.com','email'),('student','new@example.com','roll number')]:
        response=client.post('/signup/'+portal,data=dict(name='Sam',email=email,roll='3' if portal=='student' else '',password='demopass'))
        assert response.status_code==409
        assert message+' is already registered' in response.text
        assert 'gkpj' not in response.text

def test_portals(client):
    assert client.post('/present/admin').status_code == 404
    from werkzeug.security import generate_password_hash
    with client.application.app_context():
        password = generate_password_hash('portal-test')
        for u in User.query.all():
            u.password_hash = password
        db.session.commit()
    landing = client.get('/login').text
    signup = client.get('/signup').text
    assert 'Register as a student' in signup
    for uid, role in [(1,'admin'), (2,'staff'), (3,'student'), (5,'organiser')]:
        path = '/login/' + role
        assert path in signup
        assert path in landing
        assert '/signup/'+role in client.get(path).text and '/signup/'+role in landing
        credentials = dict(email=f'u{uid}@example.com',password='portal-test')
        wrong = 'admin' if role == 'student' else 'student'
        assert 'Sign-in failed' in client.post('/login/'+wrong,data=credentials).text
        assert client.get('/profile').status_code == 302
        assert client.post(path,data=credentials).location == '/'
        assert client.get('/profile').status_code == 200
        client.post('/logout')
    assert client.get('/login/unknown').status_code == 404


@pytest.mark.parametrize('role',['admin','staff','organiser'])
def test_account_review(client,role):
    credentials=dict(email='new@example.com',password='example123')
    assert 'Awaiting approval' in client.post('/signup/'+role,data=dict(name='New',**credentials)).text
    assert 'Awaiting approval' in client.post('/login/'+role,data=credentials).text
    assert client.get('/profile').status_code==302
    as_user(client,1)
    assert 'Approve '+role in client.get('/users').text
    with client.application.app_context():
        uid=User.query.filter_by(email=credentials['email']).one().id
    client.post('/users',data=dict(uid=uid,role=role))
    client.post('/logout')
    assert client.post('/login/'+role,data=credentials).location=='/'


def test_public_and_organiser_catalogue(client):
    with client.application.app_context():
        db.session.add(Event(title='Hidden draft', status='draft', organiser_id=1))
        db.session.add(Event(title='Campus fair',status='published',organiser_id=1,
                             start_time=datetime.now(),end_time=datetime.now()+timedelta(hours=2),
                             category='Cultural',venue='Hall',capacity=20))
        db.session.commit()
    for path in ['/login','/events']:
        page=client.get(path).text
        assert 'Campus fair' in page and 'Hidden draft' not in page
    as_user(client,5)
    assert 'Campus fair' in client.get('/').text
    assert 'href="/edit/3"' not in client.get('/events').text
    assert client.get('/event/3').status_code==403


def test_welcome_and_upload(client):
    from io import BytesIO
    from PIL import Image
    from pathlib import Path
    assert 'Enter CampusPass' in client.get('/').text
    assert 'href="/login"' in client.get('/welcome').text
    as_user(client,1)
    data=dict(title='Demo',description='Demo',venue='Hall',category='Tech',capacity=5,
              start='2099-01-01T10:00',end='2099-01-01T12:00',status='published',banner_url='')
    photo=BytesIO()
    Image.new('RGB',(400,800),'red').save(photo,'PNG')
    photo.seek(0)
    assert client.post('/edit/1',data=dict(data,poster=(photo,'test.png'))).status_code==302
    with client.application.app_context():
        url=Event.query.one().banner_url
    assert url.startswith('/posters/')
    client.post('/edit/1',data=data)
    as_user(client,3)
    assert 'View full poster' in client.get('/').text
    assert Image.open(BytesIO(client.get(url).data)).size==(400,800)
    as_user(client,1)
    client.post('/edit/1',data=dict(data,status='draft'))
    as_user(client,3)
    assert client.get(url).status_code==403
    (Path(client.application.instance_path) / url.lstrip(chr(47))).unlink()


def test_certificate_setting(client):
    data=dict(title='Demo',description='Demo',venue='Hall',category='Tech',capacity=5,
              start='2099-01-01T10:00',end='2099-01-01T12:00',status='published',banner_url='')
    as_user(client,3)
    client.post('/register/1')
    with client.application.app_context():
        db.session.add(Attendance(registration_id=1,scanned_by=2))
        db.session.commit()
    as_user(client,1)
    assert 'name="certificates" checked' not in client.get('/new').text
    client.post('/new',data=data)
    with client.application.app_context():
        assert not db.session.get(Event,2).offers_certificates
    for enabled in [False,True]:
        as_user(client,5)
        payload=dict(data,certificates='on') if enabled else data
        assert client.post('/edit/1',data=payload).status_code==302
        expected=200 if enabled else 403
        assert ('/export/1/certificates' in client.get('/event/1').text)==enabled
        assert client.get('/export/1/certificates').status_code==expected
        assert client.get('/export/1/pdf').status_code==200
        as_user(client,3)
        assert ('Certificate PDF' in client.get('/passes').text)==enabled
        assert client.get('/certificate/1').status_code==expected

```

## tests/test_presentation.py

```py
import re
from demo import presentation


def test_full_presentation():
    app = presentation('rehearsal-only')

    def post(c, path, **fields):
        token = re.search('name="csrf" content="([^"]+)"', c.get('/login', follow_redirects=True).text)[1]
        response = c.post(path, data=dict(csrf_token=token, **fields), follow_redirects=True)
        assert response.status_code == 200, path
        return response.text

    def login(role):
        c = app.test_client()
        post(c, '/login/'+role, email=role+'@example.com', password='rehearsal-only')
        assert c.get('/profile').status_code == 200
        return c

    admin, org, student, staff = map(login, ['admin','organiser','student','staff'])
    assert 'student@example.com' in admin.get('/users').text
    post(org, '/new', title='Robotics Day', category='Technical', venue='Lab 4',
         description='Build a robot', banner_url='', capacity='30', status='published',
         start='2099-01-01T10:00', end='2099-01-01T12:00')
    assert 'Robotics Day' in student.get('/').text
    post(student, '/register/2')
    page = org.get('/event/2').text
    path = re.findall('/decision/2/[0-9]+',page)[-1]
    post(org, path, action='approved')
    assert student.get('/qr/'+path.split('/')[-1]+'.png').data.startswith(b'\x89PNG')
    page = staff.get('/scanner/1?q=CS103').text
    token = re.search('data-token="([^"]+)"', page)[1]
    csrf = re.search('name="csrf" content="([^"]+)"', page)[1]
    for event,status in [(2,'invalid'),(1,'success'),(1,'duplicate')]:
        result = staff.post('/api/scan', json=dict(token=token,event_id=event),
                            headers={'X-CSRFToken':csrf})
        assert result.json['status'] == status
    assert org.get('/api/stats/1').json['values'][:2] == [3,3]
    assert 'scan duplicate' in admin.get('/audit').text
    assert student.get('/certificate/1').data.startswith(b'%PDF')
    assert org.get('/export/1/xlsx').data.startswith(b'PK')
    assert 'Feedback saved' in post(student,re.search('/feedback/[0-9]+',student.get('/passes').text)[0],rating=5,comment='Great')
    assert 'Great' in org.get('/event/4').text
    assert '/present/' not in admin.get('/').text
    for c in (org,student,staff):
        assert c.get('/users').status_code==403
        assert c.get('/audit').status_code==403
    for c in (admin,student,org):
        assert c.get('/scanner/1').status_code==403
    assert student.get('/qr/2.png').status_code==404
    assert not any(rule.rule.startswith('/present/') for rule in app.url_map.iter_rules())
    for role in ('student','admin','organiser','staff'):
        c=app.test_client()
        creds=dict(email='fresh'+role+'@example.com',password='example123')
        page=post(c,'/signup/'+role,name='New '+role,roll='NEW1' if role=='student' else '',**creds)
        assert c.get('/profile').status_code==302
        if role!='student':
            assert 'Awaiting approval' in page
            post(c,'/login/'+role,**creds)
            assert c.get('/profile').status_code==302
            continue
        post(c,'/login/'+role,**creds)
        assert c.get('/profile').status_code==200
        if role=='student':
            page=post(c,'/register/1')
            image=re.search('src="(/qr/[0-9]+.png)"',page)[1]
            assert c.get(image).data.startswith(b'\x89PNG')
            assert 'NEW1' in staff.get('/scanner/1?q=NEW1').text

```

## tests/test_review.py

```py
from datetime import datetime,timedelta
from app import db
from app.models import Registration,Event
from .test_app import client,as_user


def test_review_and_expiry(client):
    with client.application.app_context():
        Event.query.one().requires_approval=True
        db.session.commit()
    as_user(client,3)
    client.post('/register/1')
    with client.application.app_context():
        assert Registration.query.one().status=='pending'
    as_user(client,5)
    assert client.post('/decision/1/1',data={'action':'approved'}).status_code==302
    with client.application.app_context():
        token=Registration.query.one().token
        assert token
        Event.query.one().end_time=datetime.now()-timedelta(minutes=1)
        db.session.commit()
    as_user(client,2)
    assert client.post('/api/scan',json=dict(event_id=1,token=token)).json['status']=='invalid'

```

## app/templates/welcome.html

```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Welcome to CampusPass</title>
<style>
*{box-sizing:border-box}body{margin:0;color:white;background:#18164c;font:16px/1.5 system-ui,sans-serif}
main{min-height:100svh;position:relative;isolation:isolate;display:grid;place-items:center;text-align:center;overflow:hidden;background:radial-gradient(ellipse at 74% 100%,#ffad89,transparent 43%),linear-gradient(160deg,#11123f 5%,#3937a8 49%,#9272da 78%,#ffc29b)}
section{padding:6vh 18px 30vh}small{font-size:clamp(11px,1.5vw,16px);font-weight:650;letter-spacing:.18em;text-transform:uppercase}
h1{font-size:clamp(44px,11vw,148px);line-height:1.05;letter-spacing:-.075em;margin:24px 0 12px}span{color:#8cf5ea}
p{font-size:clamp(16px,2vw,22px);margin:0 0 30px}
a{display:inline-flex;align-items:center;gap:24px;padding:16px 28px;background:white;color:#252276;border-radius:40px;font-weight:700;text-decoration:none;box-shadow:0 12px 36px #13113f45}a:hover,a:focus-visible{background:#8cf5ea}
svg{position:absolute;bottom:0;width:100%;height:32vh;z-index:-1}
</style></head>
<body><main><section><small>Chaitanya (Deemed to be University)</small>
<h1>Campus<span>Pass</span></h1><p>Find campus events. Get your QR pass.</p>
<a href="{{'/' if current_user.is_authenticated else '/login'}}">Enter CampusPass <b>&rarr;</b></a></section>
<svg viewBox="0 0 1440 320" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
<defs>
<pattern id="windows" width="48" height="56" patternUnits="userSpaceOnUse"><rect x="14" y="12" width="19" height="30" rx="3" fill="#ffde9c"/></pattern>
<g id="tree"><rect x="-4" width="8" height="85"/><ellipse rx="28" ry="58"/></g>
</defs>
<circle cx="1070" cy="175" r="104" fill="#ffe6af"/>
<path fill="#544884" d="M0 180Q200 120 480 215T1000 190T1440 163V320H0Z"/>
<g fill="#27245f"><rect x="382" y="164" width="676" height="150"/><rect x="399" y="180" width="642" height="114" fill="url(#windows)"/>
<path d="M600 300V145H555L720 51 885 145H840V300Z"/><path d="M720 54V5H782L765 20 782 34H724V54" fill="#80f1ef"/>
<circle cx="720" cy="108" r="21" fill="#fff0c1"/><path d="M720 93V108L730 115" stroke="#27245f" stroke-width="4" fill="none"/>
<path d="M620 155H820M620 278H820M639 160V275M680 160V275M760 160V275M801 160V275" stroke="#a9a5ee" stroke-width="13"/>
<path d="M701 285V222A19 19 0 0 1 739 222V285" fill="#ffd08c"/>
{% for x in [135,220,301,355,1083,1140,1240,1330] %}<use href="#tree" x="{{x}}" y="{{180+loop.index%3*21}}"/>{% endfor %}</g>
<path d="M0 225Q350 320 720 288T1440 225V320H0Z" fill="#12143e"/>
</svg></main></body></html>

```

