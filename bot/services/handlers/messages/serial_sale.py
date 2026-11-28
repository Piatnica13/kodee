import re
from datetime import datetime, timezone

from sqlalchemy import select, update

from db.models import PrintTagsItem, PrintTagsReceipt, Product
from web.app.log import log_action
from ..callbacks.product import add_sale


SERIAL_PATTERN = re.compile(r"[0-9]{3}-[0-9]{1,60}")


def sell_by_serial(ctx, msg, serial):
    session = ctx.db.session
    item = session.get(PrintTagsItem, serial)
    if item is None:
        return ctx.bot.send_message(msg.chat.id, f"Номер {serial} не найден.")
    if item.sold_at is not None:
        return ctx.bot.send_message(msg.chat.id, f"Браслет {serial} уже продан.")
    if session.get(PrintTagsReceipt, item.batch_id) is None:
        return ctx.bot.send_message(msg.chat.id, f"Браслет {serial} ещё не оприходован.")
    if item.product_id is None:
        return ctx.bot.send_message(msg.chat.id, f"Товар для браслета {serial} удалён из каталога.")

    product_id, material = item.product_id, item.material
    # Lock stock first, in the same order as other stock changes.
    product = session.execute(select(Product).where(Product.id == product_id)
                              .with_for_update()).scalar_one_or_none()
    if product is None:
        session.rollback()
        return ctx.bot.send_message(msg.chat.id, f"Товар для браслета {serial} удалён из каталога.")

    marked = session.execute(update(PrintTagsItem).where(
        PrintTagsItem.serial == serial, PrintTagsItem.sold_at.is_(None)
    ).values(sold_at=datetime.now(timezone.utc)).returning(PrintTagsItem.serial)).scalar_one_or_none()
    if marked is None:
        session.rollback()
        return ctx.bot.send_message(msg.chat.id, f"Браслет {serial} уже продан.")

    column = getattr(Product, material)
    balance = session.execute(update(Product).where(
        Product.id == product_id, column > 0
    ).values({material: column - 1}).returning(column)).scalar_one_or_none()
    if balance is None:
        session.rollback()
        return ctx.bot.send_message(msg.chat.id, f"Для браслета {serial} нет остатка. Продажа не проведена.")

    sale = add_sale(ctx, product, material, 1, product_id=product_id)
    item.sale_id = sale.id
    name = product.name
    session.commit()
    log_action('product.sold_by_serial', source='telegram', entity_id=product_id, material=material, amount=1)
    ctx.bot.send_message(msg.chat.id, f"Продан {name} · {serial}. Остаток этого материала: {balance}.")
