import secrets
from io import BytesIO
import qrcode
from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadData


def serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt='entry-v1')


def issue(r):
    # A nonce distinguishes same-second reissues after cancellation.
    return serializer().dumps(dict(registration_id=r.id, event_id=r.event_id,
                                   nonce=secrets.token_hex(8)))


def verify(token):
    try:
        return serializer().loads(token)
    except BadData:
        return None


def png(token):
    data = BytesIO()
    qrcode.make(token).save(data, format='PNG')
    data.seek(0)
    return data
