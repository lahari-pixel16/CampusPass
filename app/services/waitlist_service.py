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
