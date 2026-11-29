import re
from db.models import Product
from sqlalchemy import case, func



class ProductService:
    def get_all(self):
        concept_order = case(
            (Product.concept=="Знаки зодиака", 1), # type: ignore
            else_=0
        )

        return Product.query.order_by(concept_order, func.lower(Product.short_name)).all() # type: ignore

    
    def find_products(self, value):
        value = value.strip()
        code = re.fullmatch(r'[Gg]?([0-9]+)', value)
        if code:
            digits = code[1].lstrip('0') or '0'
            if len(digits) > 10 or int(digits) > 2147483647:
                return []
            return Product.query.filter_by(G=int(digits)).order_by(Product.name).all()
        query = words(value)
        if not query:
            return []
        ranked = []
        for product in self.get_all():
            scores = []
            for title in (product.name, product.short_name):
                tokens = words(title or '')
                for start in range(len(tokens) - len(query) + 1):
                    segment = tokens[start:start + len(query)]
                    if all(word.startswith(prefix) for word, prefix in zip(segment, query)):
                        scores.append((segment != query, len(tokens) - len(query),
                                       sum(len(word) for word in segment)))
            if scores:
                ranked.append((min(scores), product))
        best = min((score for score, _ in ranked), default=None)
        return [product for score, product in ranked if score == best]


def words(value):
    tokens = re.findall(r'[^\W_]+', value.casefold().replace('ё', 'е'))
    if tokens[:1] == ['кулон']:
        tokens = tokens[1:]
    if tokens[:2] == ['знак', 'зодиака']:
        tokens = tokens[2:]
    return tokens


def select_product(ctx, msg):
    matches = ctx.products.find_products(msg.text)
    if len(matches) == 1:
        return matches[0]
    if matches:
        options = '\n'.join(f'G{p.G} · {p.name}' for p in matches[:15])
        reply = f'Уточните G или название товара.\n{options}'
    else:
        reply = 'Товар не найден. Введите G или название.'
    ctx.bot.send_message(msg.chat.id, reply, reply_markup=ctx.markup.back())
    return None
