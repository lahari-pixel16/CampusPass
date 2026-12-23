from datetime import datetime
from pathlib import Path
from uuid import uuid4
from flask import current_app, send_from_directory
from PIL import Image, ImageOps
from flask import Blueprint, render_template, request, abort, redirect
from flask_login import current_user, login_required
from ... import manage, role_required, db
from ...models import Event, Registration, Feedback, User, CertificateSetting
from ...services.waitlist_service import lock_event, distribute

bp = Blueprint('events', __name__)


@bp.get('/welcome')
def welcome():
    return render_template('welcome.html')


@bp.get('/posters/<filename>')
def poster(filename):
    event = Event.query.filter_by(banner_url='/posters/'+filename).first_or_404()
    if event.status != 'published':
        if not current_user.is_authenticated:
            abort(404)
        manage(event.id)
    if current_app.config.get("CLOUD_POSTERS"):
        from vercel.blob.sync import get_blob
        from flask import Response
        return Response(get_blob("posters/"+filename, access="private").body, mimetype="image/jpeg")
    return send_from_directory(Path(current_app.instance_path)/'posters',filename)


def save_poster(upload):
    directory = Path(current_app.instance_path)/'posters'
    directory.mkdir(exist_ok=True)
    filename = uuid4().hex+'.jpg'
    try:
        with Image.open(upload.stream,formats=['PNG','JPEG','WEBP']) as image:
            if image.width*image.height > 24000000:
                abort(413)
            image.thumbnail((2400,2400))
            image = ImageOps.exif_transpose(image).convert('RGBA')
    except (OSError, ValueError, Image.DecompressionBombError):
        abort(400)
    background = Image.new('RGB',image.size,'white')
    background.paste(image,mask=image.getchannel('A'))
    if current_app.config.get("CLOUD_POSTERS"):
        from io import BytesIO
        from vercel.blob.sync import put_blob
        buffer = BytesIO()
        background.save(buffer,format="JPEG",quality=92)
        put_blob("posters/"+filename, buffer.getvalue(), access="private", content_type="image/jpeg")
    else:
        background.save(directory/filename,quality=92)
    return '/posters/'+filename


def published():
    return Event.query.filter_by(status='published').filter(
        Event.end_time >= datetime.now()).order_by(Event.start_time)


@bp.get('/events')
def catalogue():
    mine = {}
    if current_user.is_authenticated and current_user.role == 'student':
        mine = {r.event_id:r.status for r in Registration.query.filter_by(user_id=current_user.id)}
    return render_template('events/grid.html', events=published().all(), mine=mine)


def visible():
    query = Event.query
    if current_user.role == 'organiser':
        query = query.filter_by(organiser_id=current_user.id)
    elif current_user.role != 'admin':
        query = query.filter_by(status='published').filter(Event.end_time >= datetime.now())
    return query.order_by(Event.start_time).all()


@bp.get('/')
def home():
    if not current_user.is_authenticated:
        return welcome()
    events = visible()
    if current_user.role in ('admin','organiser'):
        others = published().filter(Event.organiser_id != current_user.id).all() if current_user.role=='organiser' else []
        return render_template('events/dashboard.html', events=events, others=others)
    if current_user.role == 'student':
        rows = student_rows()
        active = [r for r in rows if r.event in events and r.status=='approved' and not r.entry]
        featured = next((e for e in events if e.banner_url), events[0] if events else None)
        return render_template('events/home.html', events=events, featured=featured, rows=rows,
                               active=active, mine={r.event_id:r for r in rows})
    return render_template('events/grid.html', events=events, mine={})


def student_rows():
    return Registration.query.filter_by(user_id=current_user.id).join(Event).order_by(Event.start_time).all()


@bp.get('/registrations')
@bp.get('/schedule')
@role_required('student')
def student_list():
    rows = student_rows()
    schedule = request.path == '/schedule'
    if schedule:
        rows = [r for r in rows if r.status=='approved' and r.event.status=='published'
                and r.event.end_time>=datetime.now()]
    return render_template('events/list.html',rows=rows,schedule=schedule)


@bp.get('/event/<int:eid>')
@role_required('admin','organiser')
def detail(eid):
    event = manage(eid)
    return render_template('events/dashboard.html', event=event, feedback=Feedback.query.filter_by(event_id=eid).all())


@bp.route('/new', methods=['GET','POST'])
@bp.route('/edit/<int:eid>', methods=['GET','POST'])
@role_required('admin','organiser')
def edit(eid=None):
    if eid and request.method=='POST':
        lock_event(eid)
    e = manage(eid) if eid else Event(organiser_id=current_user.id)
    previous_poster = e.banner_url if (e.banner_url or '').startswith('/posters/') else ''
    owners = User.query.filter(User.role.in_(['organiser','admin'])).order_by(User.role.desc(),User.name).all() if current_user.role=='admin' else []
    if request.method=='POST':
        f = request.form
        if 'close' in f and eid:
            e.status = 'closed'
        else:
            if owners and 'owner' in f:
                if f.get('owner',type=int) not in {u.id for u in owners}:
                    abort(400)
                e.organiser_id = int(f['owner'])
            for key, limit in dict(title=120, description=1500, venue=120, category=50, banner_url=500).items():
                value = f[key].strip()
                if len(value)>limit or (not value and key!='banner_url'):
                    abort(400)
                setattr(e,key,value)
            if e.banner_url and not e.banner_url.startswith('https://'):
                abort(400)
            try:
                start,end = [datetime.strptime(f[k], '%Y-%m-%dT%H:%M') for k in ('start','end')]
                capacity = int(f['capacity'])
            except ValueError:
                abort(400)
            if start>=end or not max(1,e.taken)<=capacity<=100000 or f['status'] not in ('draft','published','closed'):
                abort(400)
            e.start_time,e.end_time,e.capacity,e.status = start,end,capacity,f['status']
            e.requires_approval = 'approval' in f
            if e.certificate_setting is None:
                e.certificate_setting = CertificateSetting()
            e.certificate_setting.enabled = 'certificates' in f
            upload = request.files.get('poster')
            if upload:
                e.banner_url = save_poster(upload)
            elif not e.banner_url and 'remove_poster' not in f:
                e.banner_url = previous_poster
        db.session.add(e)
        distribute(e)
        return redirect('/')
    return render_template('events/edit.html', e=e, owners=owners)
