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
