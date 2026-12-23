from flask import Blueprint, render_template, request, abort
from ... import db, role_required
from ...models import Event

bp = Blueprint('scanner', __name__)


@bp.get('/scanner/<int:eid>')
@role_required('staff')
def scan(eid):
    e = db.get_or_404(Event,eid)
    if e.status!='published':
        abort(403)
    q = request.args.get('q','').strip().casefold()
    matches = [r for r in e.registrations if q and r.status=='approved' and q in f'{r.user.name} {r.user.roll_no}'.casefold()]
    return render_template('scanner/page.html', e=e, matches=matches[:20], q=q)
