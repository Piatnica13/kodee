from db.models import Product
from telebot.apihelper import ApiException
from flask import current_app

class NotificationService:
    def notify_all(self, ctx, call):
        CRITICAL_LIMIT = 3
        critical_products = Product.query.filter(Product.gold <= CRITICAL_LIMIT).all() # type: ignore
        if not critical_products:
            return ctx.bot.send_message(call.message.chat.id, "Все остатки золота выше порога оповещения.")
        text = self._build_message(critical_products)
        for chat_id in sorted(current_app.config["BOT_ALLOWED_USER_IDS"]):
            try:
                for start in range(0, len(text), 3500):
                    ctx.bot.send_message(chat_id=chat_id, text=text[start:start + 3500])
            except ApiException:
                current_app.logger.warning("Не удалось доставить складское оповещение %s", chat_id)

    @staticmethod
    def _build_message(products):
        result = ['Заканчиваются товары:\n']
        for product in products:
            result.append(
                f"• {product.name}\nЗолото: {product.gold}/{product.form_gold}\n"
            )

        return "\n".join(result)
