from flask import current_app
from flask_mail import Message
from ..extensions import mail
from .qr_service import png


def notify(r):
    if not current_app.config['MAIL_SERVER']:
        print(f'Pass ready for registration {r.id}')
        return
    try:
        msg = Message('Your CampusPass', recipients=[r.user.email], body=r.event.title)
        msg.attach('pass.png', 'image/png', png(r.token).read())
        mail.send(msg)
    except Exception:
        current_app.logger.exception('Pass delivery failed')
