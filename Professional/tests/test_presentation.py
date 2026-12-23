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
