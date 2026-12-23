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
