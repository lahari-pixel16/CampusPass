from flask import Blueprint, send_file, abort
from ... import manage, role_required
from ...services.report_service import report, certificates
from ..registrations import owned

bp = Blueprint('reports',__name__)


@bp.get('/certificate/<int:rid>')
@role_required('student')
def certificate(rid):
    r = owned(rid)
    if not r.entry or not r.event.offers_certificates:
        abort(403)
    return send_file(certificates([r]),download_name='certificate.pdf',as_attachment=True)


@bp.get('/export/<int:eid>/<fmt>')
@role_required('admin','organiser')
def export(eid,fmt):
    e = manage(eid)
    if fmt=='certificates':
        if not e.offers_certificates:
            abort(403)
        rows = [r for r in e.registrations if r.entry]
        if not rows:
            abort(404)
        return send_file(certificates(rows),download_name='certificates.pdf',as_attachment=True)
    if fmt not in ('csv','xlsx','pdf'):
        abort(404)
    return send_file(report(e,fmt),download_name=f'attendance-{eid}.{fmt}',as_attachment=True)
