"""Import the manufacturing costs from the same sheet used by .count_product.py."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

import click
from sqlalchemy import bindparam, inspect, or_, select

from db.catalog_prices import PRICE_FILE, _match_key
from db.models import Product, db


COST_FIELDS = ('metal_loss_rate', 'jeweler_labor_cost', 'founder_labor_cost')


def ensure_product_cost_columns(connection):
    existing = {column['name'] for column in inspect(connection).get_columns('product')}
    for field in COST_FIELDS:
        if field in existing:
            continue
        column_type = Product.__table__.c[field].type.compile(dialect=connection.dialect)
        conditional = 'IF NOT EXISTS ' if connection.dialect.name == 'postgresql' else ''
        connection.exec_driver_sql(f'ALTER TABLE product ADD COLUMN {conditional}{field} {column_type}')


def read_costs(path):
    costs = {}
    for line, raw in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        if not raw.strip():
            continue
        try:
            name, _price, _weight, loss, jeweler, founder = (part.strip() for part in raw.rsplit(':', 5))
            key = _match_key(name)
            rate = Decimal(loss)
            jeweler_cost, founder_cost = int(jeweler), int(founder)
            if (not key or not rate.is_finite() or not 0 <= rate < 1
                    or rate != rate.quantize(Decimal('0.0001'))
                    or not all(0 <= cost <= 2_147_483_647 for cost in (jeweler_cost, founder_cost))):
                raise ValueError
        except (ValueError, InvalidOperation):
            raise click.ClickException(f'Строка {line}: проверьте название, долю потерь и суммы за работу.') from None
        if key in costs:
            raise click.ClickException(f'Строка {line}: повтор товара «{name}».')
        costs[key] = (name, dict(zip(COST_FIELDS, (rate, jeweler_cost, founder_cost))))
    if not costs:
        raise click.ClickException(f'В файле {path} нет товаров.')
    return costs


def register_product_cost_command(app):
    @app.cli.command('import-product-costs')
    @click.option('--file', 'source', default=PRICE_FILE, show_default=True,
                  type=click.Path(exists=True, dir_okay=False, readable=True, path_type=Path))
    @click.option('--apply', is_flag=True, help='Добавить поля и сохранить параметры себестоимости.')
    def import_product_costs(source, apply):
        """Preview or import manufacturing costs for existing products."""
        costs = read_costs(source)
        product = Product.__table__
        updates, missing, ambiguous = [], [], []
        changed = 0

        with db.engine.begin() as connection:
            if apply:
                if connection.dialect.name == 'sqlite':
                    connection.exec_driver_sql('BEGIN IMMEDIATE')
                elif connection.dialect.name == 'postgresql':
                    connection.exec_driver_sql('LOCK TABLE product IN SHARE ROW EXCLUSIVE MODE')

            by_name = defaultdict(list)
            for product_id, name in connection.execute(select(product.c.id, product.c.name)):
                if name:
                    by_name[_match_key(name)].append(product_id)

            for key, (name, fields) in costs.items():
                ids = by_name.get(key, [])
                if len(ids) == 1:
                    updates.append({'target_id': ids[0], **fields})
                elif ids:
                    ambiguous.append(f'{name} (ID: {", ".join(map(str, ids))})')
                else:
                    missing.append(name)

            if ambiguous:
                raise click.ClickException('Несколько товаров подходят по названию:\n' + '\n'.join(ambiguous))
            if apply and updates:
                ensure_product_cost_columns(connection)
                values = {field: bindparam(field, type_=product.c[field].type) for field in COST_FIELDS}
                update = product.update().where(
                    product.c.id == bindparam('target_id'),
                    or_(*(product.c[field].is_distinct_from(value) for field, value in values.items())),
                ).values(values)
                changed = sum(connection.execute(update, row).rowcount for row in updates)

        click.echo(f'Совпало товаров: {len(updates)} из {len(costs)}.')
        for name in missing:
            click.echo(f'Нет совпадения в каталоге: {name}')
        if apply:
            click.echo(f'Записаны параметры для {changed} товаров. Уже совпадали: {len(updates) - changed}.')
        else:
            click.echo('Пробный запуск. Для записи добавьте --apply.')
