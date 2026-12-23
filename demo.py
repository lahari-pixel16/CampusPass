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
