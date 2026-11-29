from bot.services.product_display import product_code


def show_catalog(ctx, chat_id, message_id, state):
    products = ctx.products.get_all()

    pages = ["G · Товар: золото/серебро"]
    for product in products:
        code = product_code(product)
        line = f"{code}. {product.short_name or product.name}: {product.gold or 0}/{product.silver or 0}"
        if len(pages[-1]) + len(line) >= 4000:
            pages.append(line)
        else:
            pages[-1] += "\n" + line
    ctx.bot.edit_message_text(text=pages[0], chat_id=chat_id, message_id=message_id)
    for page in pages[1:]:
        ctx.bot.send_message(chat_id, page)
    ctx.bot.send_message(
        chat_id=chat_id,
        text="Введите G или название товара, например 22 или Лев.",
        reply_markup=ctx.markup.back()
    )
    ctx.fsm.set(chat_id, {
        "state": state
    })


def catalog(ctx, msg):
    show_catalog(ctx, msg.chat.id, msg.message_id, "waitProduct")


def callback_catalog(ctx, call):
    show_catalog(ctx, call.message.chat.id, call.message.message_id, "waitProduct")

