from flask import Blueprint, request, render_template, redirect, abort
from flask_login import current_user
from ... import role_required, audit, db
from ...models import User, Audit
from ..auth import roles, save_user

bp = Blueprint('admin', __name__)


@bp.route('/users', methods=['GET','POST'])
@role_required('admin')
def users():
    if request.method == 'POST':
        role = request.form['role']
        if role not in roles:
            abort(400)
        if 'uid' in request.form:
            user = db.get_or_404(User, request.form.get('uid', type=int))
            if user == current_user or role not in roles:
                abort(400)
            user.role = role
            audit('role change', f'{user.id} to {role}')
            db.session.commit()
        else:
            audit('create user', role)
            save_user(User(), role)
        return redirect('/users')
    return render_template('admin/users.html', users=User.query.all(), roles=roles)


@bp.get('/audit')
@role_required('admin')
def logs():
    return render_template('admin/log.html', logs=Audit.query.order_by(Audit.id.desc()).all())


@bp.post('/deny/<int:uid>')
@role_required('admin')
def deny(uid):
    user = db.get_or_404(User, uid)
    if not user.role.startswith('pending_'):
        abort(409)
    audit('account declined', user.id)
    user.role = 'denied'
    db.session.commit()
    return redirect('/users')
