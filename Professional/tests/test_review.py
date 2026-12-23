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
