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


PRINT_TAG_PLACEHOLDER_G = 100


def jeweler_payout(product, scrap):
    inputs = (product.weight, product.metal_loss_rate, product.jeweler_labor_cost)
    if any(value is None for value in inputs):
        raise ValueError('заполните вес, долю потерь и оплату ювелира')
    weight, loss, labor = (Decimal(str(value)) for value in inputs)
    if not all(v.is_finite() for v in (weight, loss, labor)) or not (weight > 0 and 0 <= loss < 1 and labor >= 0):
        raise ValueError('проверьте вес, долю потерь и оплату ювелира')
    return weight * (1 + loss) * scrap + labor


def calculate(product, scrap):
    jeweler = jeweler_payout(product, scrap)
    if product.founder_labor_cost is None or product.founder_labor_cost < 0:
        raise ValueError('проверьте оплату основателя')
    founder = Decimal(product.founder_labor_cost)
    raw = (jeweler + founder) / Decimal('0.80')
    # The original rounds to whole tenge first. Halfway points go down to the lower 500.
    price = (int(round(raw)) + 249) // 500 * 500
    if not 0 < price <= 2147483647:
        raise ValueError('расчётная цена вне допустимого диапазона')
    return raw, price, jeweler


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


def parse_scrap_price(text):
    value = text.strip().replace(',', '.')
    if re.fullmatch(r'[0-9]{1,10}(?:\.[0-9]{1,2})?', value) and Decimal(value) > 0:
        return Decimal(value)
    return None


def recalculate(ctx, msg):
    chat = msg.chat.id
    scrap = parse_scrap_price(msg.text)
    if scrap is None:
        return ctx.bot.send_message(chat, 'Введите положительную цену за грамм, например 37600 или 37600,50.')
    request_key = ctx.fsm.get(chat)['request_key']
    previous = PriceReport.query.filter_by(request_key=request_key).first()
    if previous:
        ctx.fsm.set(chat, {'state': 'pricingHistory'})
        return ctx.bot.send_message(chat, f'Этот перерасчёт уже сохранён под №{previous.id}.', reply_markup=ctx.markup.back())
    products = Product.query.order_by(Product.id).with_for_update().all()
    if not products:
        return ctx.bot.send_message(chat, 'Каталог пуст.')
    skipped = [product.name for product in products if product.G == PRINT_TAG_PLACEHOLDER_G]
    products = [product for product in products if product.G != PRINT_TAG_PLACEHOLDER_G]
    if not products:
        return ctx.bot.send_message(chat, 'В каталоге есть только заглушка G100 для печати бирок.')
    stamp = datetime.now(timezone.utc)
    details = [f'Перерасчёт {local_time(stamp)} · лом {scrap} ₸/г']
    short = ['Краткий список']
    changes = []
    unchanged = 0
    for product in products:
        try:
            raw, price, payout = calculate(product, scrap)
        except ValueError as error:
            db.session.rollback()
            return ctx.bot.send_message(chat, f'Перерасчёт отменён. {product.name}: {error}.')
        old = product.price
        percent_change = (Decimal(price) / old - 1) * 100 if old else None
        if price == old:
            unchanged += 1
        elif percent_change is not None:
            changes.append(percent_change)
        change = '0%' if percent_change == 0 else (f'{percent_change:+.1f}%' if percent_change is not None else '—')
        details.append(f'{product.name}\nВес {product.weight} г · потери {product.metal_loss_rate:.2%}\n'
                       f'Работа ювелира {product.jeweler_labor_cost} ₸ · основателя {product.founder_labor_cost} ₸\n'
                       f'Было {old} ₸ · расчёт {raw:.2f} ₸ · итог {price} ₸ · изменение цены {change}\n'
                       f'К выплате ювелиру {payout.normalize():f} ₸')
        short.append(f'{product.name} — {price} ₸')
        product.price, product.price_chet = price, payout
    short.append(f'Пересчитано товаров: {len(products)}. Лом: {scrap} ₸/г.')
    if skipped:
        short.append('Пропущено (заглушка для печати бирок): ' + ', '.join(f'G100 · {name}' for name in skipped))
    if unchanged:
        short.append(f"Товаров с прежней ценой: {unchanged}.")
    if changes:
        low, high = min(changes), max(changes)
        change_range = f'{low:+.1f}%' if low == high else f'от {low:+.1f}% до {high:+.1f}%'
        short.append(f'Изменение от прежней цены: {change_range}.')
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
