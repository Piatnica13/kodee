MATERIAL_NAMES = {
    'gold': 'золото',
    'silver': 'серебро',
    'form_gold': 'золотые заготовки',
    'form_silver': 'серебряные заготовки',
}


def product_code(product):
    return f'G{product.G:03d}' if product.G is not None else 'Без G'


def product_card(product, material):
    def value(data, unit=''):
        return f'{data}{unit}' if data is not None and data != '' else '—'

    return '\n'.join((
        f'{product_code(product)}. {product.name}',
        f'Краткое название: {value(product.short_name)}',
        f'Цена: {value(product.price, " ₸")}',
        f'Депозит: {value(product.price_chet, " ₸")}',
        f'Вес: {value(product.weight, " г")}',
        f'Доля потерь металла: {value(product.metal_loss_rate)}',
        f'Оплата ювелира: {value(product.jeweler_labor_cost, " ₸")}',
        f'Оплата основателя: {value(product.founder_labor_cost, " ₸")}',
        f'Золото: {product.gold or 0} шт. · заготовки: {product.form_gold or 0} шт.',
        f'Серебро: {product.silver or 0} шт. · заготовки: {product.form_silver or 0} шт.',
        f'Выбранный материал: {MATERIAL_NAMES.get(material, "—")}',
        f'Категория: {value(product.category)}',
        f'Концепция: {value(product.concept)}',
        f'В каталоге: {"показан" if product.active else "скрыт"}',
        f'Адрес товара (slug): {value(product.slug)}',
        f'Фотографии: {len(product.images)}',
        '',
        f'Описание: {value(product.descriptions)}',
    ))
