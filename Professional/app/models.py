from datetime import datetime
from flask_login import UserMixin
from .extensions import db

C = db.Column
S = db.String
I = db.Integer
D = db.DateTime


def fk(target):
    return C(I, db.ForeignKey(target + '.id'), nullable=False)


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = C(I, primary_key=True)
    name = C(S(100), nullable=False)
    email = C(S(254), unique=True, nullable=False)
    roll_no = C(S(40), unique=True)
    password_hash = C(S(255))
    role = C(S(20), nullable=False)
    created_at = C(D, default=datetime.now)


class Event(db.Model):
    __tablename__ = 'events'
    id = C(I, primary_key=True)
    title = C(S(120))
    description = C(S(1500))
    venue = C(S(120))
    category = C(S(50))
    start_time = C(D)
    end_time = C(D)
    capacity = C(I)
    banner_url = C(S(500))
    status = C(S(20))
    requires_approval = C(db.Boolean, default=False)
    organiser_id = fk('users')
    registrations = db.relationship('Registration', backref='event')

    @property
    def taken(self):
        return sum(r.status == 'approved' for r in self.registrations)


    certificate_setting = db.relationship('CertificateSetting', uselist=False, lazy='joined', cascade='all, delete-orphan')

    @property
    def offers_certificates(self):
        # Entries created before this setting retain their original behaviour.
        return self.certificate_setting is None or self.certificate_setting.enabled


class CertificateSetting(db.Model):
    __tablename__ = 'certificate_settings'
    event_id = C(I, db.ForeignKey('events.id'), primary_key=True)
    enabled = C(db.Boolean, nullable=False)


class Registration(db.Model):
    __tablename__ = 'registrations'
    __table_args__ = (db.UniqueConstraint('user_id', 'event_id'),)
    id = C(I, primary_key=True)
    user_id = fk('users')
    user = db.relationship(User)
    event_id = fk('events')
    status = C(S(20))
    token = C(S(512))
    created_at = C(D, default=datetime.now)
    entry = db.relationship('Attendance', uselist=False, backref='registration')


class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = C(I, primary_key=True)
    registration_id = C(I, db.ForeignKey('registrations.id'), unique=True, nullable=False)
    scanned_by = fk('users')
    scanned_at = C(D, default=datetime.now)


class Audit(db.Model):
    __tablename__ = 'audit_logs'
    id = C(I, primary_key=True)
    user_id = C(I, db.ForeignKey('users.id'))
    action = C(S(60))
    details = C(S(500))
    ip = C(S(64))
    created_at = C(D, default=datetime.now)


class Feedback(db.Model):
    __tablename__ = 'feedback'
    __table_args__ = (db.UniqueConstraint('user_id','event_id'), db.CheckConstraint('rating BETWEEN 1 AND 5'))
    id = C(I, primary_key=True)
    event_id = fk('events')
    user_id = fk('users')
    rating = C(I)
    comment = C(S(1000))
    created_at = C(D, default=datetime.now)
