from db.models import User, db
from .access import allowed
from flask import current_app
from web.app.log import log_action


class UserService:
    def reg(self, msg):
        if not allowed(msg):
            raise ValueError("Доступ к боту закрыт")
        telegram_id = msg.from_user.id

        user = User.query.filter_by(telegram_id=telegram_id).first()

        created = user is None
        if not user:
            try:
                user = User(
                    name=(msg.from_user.first_name or msg.from_user.username or '')[:25],
                    last_name=(msg.from_user.last_name or '')[:40],
                    user_name=msg.from_user.username or '',
                    first_name=msg.from_user.first_name or '',
                    telegram_id=telegram_id,
                    role='seller'
                ) # type: ignore
                db.session.add(user)
            except Exception as e:
                current_app.logger.exception("Не удалось зарегистрировать пользователя бота")
                db.session.rollback()
                raise
        elif msg.from_user.is_bot == False:
            user.user_name = msg.from_user.username
            user.first_name = msg.from_user.first_name

        db.session.commit()
        if created:
            log_action('registration', source='telegram', entity_id=user.id)
        return user
