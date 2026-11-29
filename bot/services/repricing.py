from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo
from uuid import uuid4

from flask import current_app
from telebot import types

from db.models import PriceReport, Product, db


def calculate(product, scrap):
    inputs = (product.weight, product.metal_loss_rate, product.jeweler_labor_cost,
              product.founder_labor_cost)
    if any(value is None for value in inputs):
        raise ValueError('заполните вес, долю потерь и оплату работ')
    weight, loss, labor, founder = map(lambda v: Decimal(str(v)), inputs)
    if not all(v.is_finite() for v in (weight, loss, labor, founder)) or not (
            weight > 0 and 0 <= loss < 1 and labor >= 0 and founder >= 0):
        raise ValueError('проверьте вес, долю потерь и оплату работ')
    jeweler = weight * (1 + loss) * scrap + labor
    raw = (jeweler + founder) / Decimal('0.80')
    # The original rounds to whole tenge first. Halfway points go down to the lower 500.
    price = (int(round(raw)) + 249) // 500 * 500
    payout = int(price * Decimal('0.80') - founder)
    if not (0 < price <= 2147483647 and payout >= 0):
        raise ValueError('расчётная цена или выплата вне допустимого диапазона')
    return raw, price, payout


def report_filename(report):
    return f'prices-{report.id}-{report.created_at:%Y%m%d}.txt'


def archive_file(report):
    images = current_app.config.get('PRODUCT_IMAGES_DIR')
    root = Path(images).parent if images else Path(current_app.instance_path)
    folder = root / 'price-reports'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / report_filename(report)
    if not path.exists():
        with NamedTemporaryFile(dir=folder, delete=False) as temporary:
            temporary.write(report.content.encode('utf-8'))
        Path(temporary.name).replace(path)


def pricing(ctx, call):
    chat = call.message.chat.id
    parts = call.data.split(':')
    markup = ctx.markup.back()
    if parts == ['pricing']:
        ctx.fsm.set(chat, {'state': 'waitScrapPrice', 'request_key': uuid4().hex})
        markup.add(types.InlineKeyboardButton('История перерасчётов', callback_data='pricing:list:0'))
        return ctx.bot.send_message(chat, 'Введите цену лома в тенге за грамм, например 37600.', reply_markup=markup)
    if len(parts) != 3 or not re.fullmatch(r'[0-9]{1,9}', parts[2]):
        return
    index = int(parts[2])
    ctx.fsm.set(chat, {'state': 'pricingHistory'})
    if parts[1] == 'list':
        reports = db.session.query(PriceReport.id, PriceReport.created_at, PriceReport.scrap_price).order_by(
            PriceReport.id.desc()).offset(index * 10).limit(11).all()
        for report in reports[:10]:
            markup.add(types.InlineKeyboardButton(
                f'№{report.id} · {local_time(report.created_at)} · {report.scrap_price} ₸/г',
                callback_data=f'pricing:file:{report.id}'))
        if index:
            markup.add(types.InlineKeyboardButton('Новее', callback_data=f'pricing:list:{index - 1}'))
        if len(reports) > 10:
            markup.add(types.InlineKeyboardButton('Старее', callback_data=f'pricing:list:{index + 1}'))
        return ctx.bot.send_message(chat, 'Выберите отчёт.' if reports else 'Архив пока пуст.', reply_markup=markup)
    if parts[1] == 'file':
        report = db.session.get(PriceReport, index)
        if report:
            save_copy(report)
            document = BytesIO(report.content.encode('utf-8'))
            document.name = report_filename(report)
            ctx.bot.send_document(chat, document, reply_markup=markup)


def local_time(stamp):
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)).astimezone(
        ZoneInfo('Asia/Almaty')).strftime('%d.%m.%Y %H:%M')


def save_copy(report):
    try:
        archive_file(report)
    except OSError:
        current_app.logger.exception('Ошибка записи копии отчёта %s на диск', report.id)


def recalculate(ctx, msg):
    chat = msg.chat.id
    value = msg.text.strip().replace(',', '.')
    if not re.fullmatch(r'[0-9]{1,10}(?:\.[0-9]{1,2})?', value) or Decimal(value) <= 0:
        return ctx.bot.send_message(chat, 'Введите положительную цену за грамм, например 37600 или 37600,50.')
    request_key = ctx.fsm.get(chat)['request_key']
    previous = PriceReport.query.filter_by(request_key=request_key).first()
    if previous:
        ctx.fsm.set(chat, {'state': 'pricingHistory'})
        return ctx.bot.send_message(chat, f'Этот перерасчёт уже сохранён под №{previous.id}.', reply_markup=ctx.markup.back())
    scrap = Decimal(value)
    products = Product.query.order_by(Product.id).with_for_update().all()
    if not products:
        return ctx.bot.send_message(chat, 'Каталог пуст.')
    stamp = datetime.now(timezone.utc)
    details = [f'Перерасчёт {local_time(stamp)} · лом {scrap} ₸/г']
    short = ['Краткий список']
    discounts = []
    for product in products:
        try:
            raw, price, payout = calculate(product, scrap)
        except ValueError as error:
            db.session.rollback()
            return ctx.bot.send_message(chat, f'Перерасчёт отменён. {product.name}: {error}.')
        old = product.price
        discount = (1 - Decimal(price) / old) * 100 if old else None
        if discount is not None:
            discounts.append(discount)
        change = f'{discount:.1f}%' if discount is not None else '—'
        details.append(f'{product.name}\nВес {product.weight} г · потери {product.metal_loss_rate:.2%}\n'
                       f'Работа ювелира {product.jeweler_labor_cost} ₸ · основателя {product.founder_labor_cost} ₸\n'
                       f'Было {old} ₸ · расчёт {raw:.2f} ₸ · итог {price} ₸ · скидка {change}\n'
                       f'К выплате ювелиру {payout} ₸')
        short.append(f'{product.name} — {price} ₸')
        product.price, product.price_chet = price, payout
    short.append(f'Всего товаров: {len(products)}. Лом: {scrap} ₸/г.')
    if discounts:
        short.append(f'Скидка от прежней цены: от {min(discounts):.1f}% до {max(discounts):.1f}%.')
    report = PriceReport(request_key=request_key, created_at=stamp, scrap_price=scrap, content='\n\n'.join(details) + '\n\n' + '\n'.join(short))
    db.session.add(report)
    db.session.flush()
    ctx.fsm.set(chat, {'state': 'pricingHistory'})
    db.session.commit()
    save_copy(report)
    markup = ctx.markup.back()
    markup.add(types.InlineKeyboardButton('Скачать отчёт', callback_data=f'pricing:file:{report.id}'))
    for blocks, separator in ((details, '\n\n'), (short, '\n')):
        chunk = ''
        for block in blocks:
            if len(chunk) + len(block) > 3500:
                ctx.bot.send_message(chat, chunk)
                chunk = ''
            chunk = chunk + separator + block if chunk else block
        ctx.bot.send_message(chat, chunk, reply_markup=markup if blocks is short else None)
