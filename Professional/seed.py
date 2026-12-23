import os
import secrets
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv, set_key
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import User, Event, Attendance, Registration
from app.services.qr_service import issue

def populate(password=None, *, hashes=None):
    db.create_all()
    if not User.query.first():
        users = []
        if password is None: password = secrets.token_urlsafe(10)
        for i, name in enumerate(['admin','organiser','staff','student','maya','arun']):
            u = User(name=['Nila Rao','Vivek Das','Isha Jain','Lahari','Maya Sen','Arun Roy'][i],
                     email=name+'@example.com', role=name if i<3 else 'student',
                     roll_no=f'CS10{i}', password_hash=hashes[name+"@example.com"] if hashes else generate_password_hash(password[name+"@example.com"] if isinstance(password,dict) else password))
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
