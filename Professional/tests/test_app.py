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


def test_personal_workspace(client):
    as_user(client,3)
    client.post('/register/1')
    for path in ['/','/schedule','/registrations']:
        page=client.get(path)
        assert page.status_code==200 and 'Demo' in page.text
    as_user(client,4)
    assert 'No registrations yet' in client.get('/registrations').text
    assert 'No upcoming confirmed events' in client.get('/schedule').text
    as_user(client,2)
    assert client.get('/schedule').status_code==403
    assert client.get('/registrations').status_code==403

def test_landing_page(client):
    page=client.get('/welcome').text
    assert 'Enter CampusPass' in page and 'href="/login"' in page
    assert 'href="/events' not in page and '#events' not in page and 'Demo' not in page
    assert 'id="events"' not in client.get('/').text
    assert 'Demo' in client.get('/events').text
    assert 'id="guide"' in page
    as_user(client,3)
    assert 'href="/"' in client.get('/welcome').text


def test_theme_and_event_visibility(client):
    def confirm(path):
        response = client.get(path)
        assert response.status_code == 200
        assert response.text.count('id="theme"') == 1
        assert '/static/js/theme.js' in response.text
        return response.text
    for path in ['/', '/welcome', '/login', '/signup', '/events']:
        confirm(path)
    for role in ['student','admin','staff','organiser']:
        confirm('/login/'+role)
        confirm('/signup/'+role)
    for uid in [1,2,3,5]:
        as_user(client,uid)
        assert 'Demo' in confirm('/events')
        assert 'id="events"' not in confirm('/welcome')
        assert '/events#event-' not in confirm('/welcome')
        confirm('/')
        confirm('/profile')
    as_user(client,2)
    confirm('/scanner/1')
    as_user(client,3)
    confirm('/passes')
    assert client.get('/scanner/1').status_code == 403
