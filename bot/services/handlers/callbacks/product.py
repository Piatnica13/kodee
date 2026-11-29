from web.app.log import log_action
from db.models import Sale, Product, PriceReport
from bot.services.repricing import PRINT_TAG_PLACEHOLDER_G, jeweler_payout
from bot.services.product_prompts import FIELD_PROMPTS

def change_call(ctx, call, field):
    if field not in FIELD_PROMPTS:
        raise ValueError('Недопустимое поле товара')
    ctx.fsm.set(call.message.chat.id, {
        "state": "waitChange",
        "field": field,
        "product_id": ctx.fsm.get(call.message.chat.id)['product_id'],
        "product_name": ctx.fsm.get(call.message.chat.id)['product_name']
    })

    ctx.bot.edit_message_text(
        text=FIELD_PROMPTS[field],
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=ctx.markup.back()
    )


def change_call_images(ctx, call):
    ctx.fsm.set(call.message.chat.id, {
        "state": "waitChange:images",
        "field": "images",
        "product_id": ctx.fsm.get(call.message.chat.id)['product_id'],
        "product_name": ctx.fsm.get(call.message.chat.id)['product_name']
    })

    ctx.bot.edit_message_text(
        text=f"Пришлите 4 фотографии для товара {ctx.fsm.get(call.message.chat.id)['product_name']}",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=ctx.markup.back()
    )


def add_product(ctx, call):
    ctx.fsm.set(call.message.chat.id, {
        "state": "addProduct",
        "field": "name",
        "product": {}
    })


    ctx.bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=FIELD_PROMPTS["name"],
        reply_markup=ctx.markup.back(),
    )


def delete_product(ctx, call):
    product_id = ctx.fsm.get(call.message.chat.id)['product_id']
    product = ctx.db.session.get(Product, product_id)

    if product is None:
        raise ValueError('Товар не найден')
    # Keep financial history when removing a catalog product.
    Sale.query.filter_by(product_id=product.id).update({'product_id': None})
    ctx.db.session.delete(product)
    ctx.db.session.commit()
    log_action('product.deleted', source='telegram', entity_id=product_id)

    ctx.bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"Товар успешно удален!",
        reply_markup=ctx.markup.menu(),
    )



def add_sale(ctx, product, material, amount, product_id=None, exclusive_id=None):
    payout = product.price_chet
    if product_id is not None and product.G != PRINT_TAG_PLACEHOLDER_G:
        rate = ctx.db.session.query(PriceReport.scrap_price).order_by(PriceReport.id.desc()).limit(1).scalar()
        if rate is not None:
            payout = jeweler_payout(product, rate)
    sale = Sale(product_id=product_id, exclusive_id=exclusive_id,
                name=product.name, price=product.price, price_chet=payout,
                quantity=abs(amount), material=material)
    ctx.db.session.add(sale)
    ctx.db.session.flush()
    return sale
