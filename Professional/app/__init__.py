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
