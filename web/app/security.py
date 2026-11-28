from flask import session, current_app
from db.models import User, db
import hmac


def current_user():
    user_id = session.get('user_id')
    if not isinstance(user_id, int) or isinstance(user_id, bool):
        session.pop('user_id', None)
        session.pop('admin', None)
        return None
    user = db.session.get(User, user_id)
    if user is None:
        session.pop('user_id', None)
        session.pop('admin', None)
    return user


def is_admin():
    user = current_user()
    admin_email = current_app.config.get('ADMIN_EMAIL', '').strip().lower()
    if not (user and admin_email and session.get('admin') is True and user.email and user.email.lower() == admin_email):
        return False
    marker = admin_session_marker()
    return bool(marker and hmac.compare_digest(session.get('admin_session', ''), marker))


def admin_session_marker():
    """Invalidate elevated sessions when the configured admin password is rotated."""
    password = current_app.config.get('ADMIN_PASSWORD')
    if not password:
        return None
    secret = current_app.secret_key
    if isinstance(secret, str):
        secret = secret.encode()
    return hmac.digest(secret, b'admin-session:' + password.encode(), 'sha256').hex()


def establish_session(user, admin=False):
    session.clear()
    session['user_id'] = user.id
    session['admin'] = bool(admin)
    if admin:
        session['admin_session'] = admin_session_marker()
