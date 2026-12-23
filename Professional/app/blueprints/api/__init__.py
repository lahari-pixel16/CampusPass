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
