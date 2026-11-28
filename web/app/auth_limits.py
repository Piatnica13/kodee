import hmac
import time

from flask import current_app, request
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from werkzeug.exceptions import TooManyRequests

from db.models import AuthAttempt, db


WINDOW_SECONDS = 300


def limit_auth_attempts(action, account=None):
    """Share fixed-window counters across workers and application instances."""
    window, elapsed = divmod(int(time.time()), WINDOW_SECONDS)
    insert = postgres_insert if db.engine.dialect.name == 'postgresql' else sqlite_insert
    # With no trusted forwarded client IP, this can be the shared ingress address.
    limits = [(f'{action}:source:{request.remote_addr}', 120 if action == 'login' else 30)]
    if account is not None:
        limits.append((f'{action}:account:{account}', 10))

    for identity, maximum in limits:
        secret = current_app.secret_key
        if isinstance(secret, str):
            secret = secret.encode()
        key = hmac.digest(secret, identity.encode(), 'sha256').hex()
        statement = insert(AuthAttempt).values(key=key, window=window, count=1)
        statement = statement.on_conflict_do_update(
            index_elements=[AuthAttempt.key, AuthAttempt.window],
            set_={'count': AuthAttempt.count + 1},
            where=AuthAttempt.count < maximum,
        ).returning(AuthAttempt.count)
        if db.session.execute(statement).scalar_one_or_none() is None:
            db.session.commit()
            raise TooManyRequests(
                description='Слишком много попыток. Повторите позже.',
                retry_after=WINDOW_SECONDS - elapsed,
            )

    db.session.execute(delete(AuthAttempt).where(AuthAttempt.window < window - 1))
    db.session.commit()
