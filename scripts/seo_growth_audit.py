"""Audit every active product and write the reviewed catalogue table, using local SQLite."""
import csv
import json
import re
import shutil
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from db.models import Product
from scripts.seo_preview import preview_app
from web.app.seo import product_description, product_display_name

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'artifacts' / 'seo-growth'
CATEGORY_URLS = {
    'Кулон': '/braslety-na-niti',
    'Монеточка': '/category/Монеточка',
    'Бегунок': '/category/Бегунок',
}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = []
        self.h1 = []
        self.meta = []
        self.canonical = []
        self.story = []
        self.links = []
        self.cards = []
        self.capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {'title', 'h1'}:
            self.capture = tag
        elif tag == 'p' and 'product-story' in attrs.get('class', '').split():
            self.capture = 'story'
        elif tag == 'meta' and attrs.get('name') == 'description':
            self.meta.append(attrs.get('content', ''))
        elif tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs.get('href', ''))
        elif tag == 'a' and attrs.get('href'):
            href = unquote(attrs['href']) if attrs['href'].startswith('/') else attrs['href']
            self.links.append(href)
            if href.startswith('/product/'):
                self.cards.append(href)

    def handle_endtag(self, tag):
        if self.capture == tag or (tag == 'p' and self.capture == 'story'):
            self.capture = None

    def handle_data(self, data):
        if self.capture:
            getattr(self, self.capture).append(data)

    def one(self, field):
        values = getattr(self, field)
        return ' '.join(' '.join(values).split()) if field in {'title', 'h1', 'story'} else values


def parse(response):
    page = Page()
    page.feed(response.get_data(as_text=True))
    return page


def main_topic(product):
    name = product_display_name(product)
    if product.category == 'Кулон':
        return f'{name.lower()} на нити'
    if product.category == 'Монеточка':
        return name.lower()
    return f'{name.lower()} на нити'


def generic_copy(text, name):
    text = text.lower().replace(name.lower(), '')
    text = re.sub(r'\b\d+(?:[,.]\d+)?\b', '#', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip(' .,:;')


def audit():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    previous_path = OUTPUT / 'products_before.csv'
    previous = {}
    if previous_path.is_file():
        with previous_path.open(encoding='utf-8-sig', newline='') as handle:
            previous = {row['url']: row for row in csv.DictReader(handle)}
    editorial_path = OUTPUT / 'editorial_review.csv'
    editorial = {}
    if editorial_path.is_file():
        with editorial_path.open(encoding='utf-8-sig', newline='') as handle:
            editorial = {row['slug']: row for row in csv.DictReader(handle)}

    app = preview_app()
    errors = []
    rows = []
    with app.app_context(), app.test_client() as client:
        products = Product.query.filter_by(active=True).order_by(Product.id).all()
        sitemap = ET.fromstring(client.get('/sitemap.xml').data)
        sitemap_paths = {unquote(urlsplit(node.text).path) for node in sitemap.findall('{*}url/{*}loc')}
        pages = {path: parse(client.get(path)) for path in ['/', '/shop', '/individual',
            '/braslety-na-niti', '/category/Монеточка', '/category/Бегунок']}
        expected_headings = {
            '/': 'Кулоны желаний на нити и украшения с гравировкой KoDee Desire',
            '/shop': 'Кулоны на нити, монетки и бегунки',
            '/braslety-na-niti': 'Кулоны желаний на нити',
            '/category/Монеточка': 'Монетки для гравировки',
            '/category/Бегунок': 'Бегунки на нити',
            '/individual': 'Индивидуальная гравировка и украшения на заказ',
        }
        for path, heading in expected_headings.items():
            page = pages[path]
            if page.one('h1') != heading or not page.one('title') or len(page.meta) != 1:
                errors.append(f'commercial heading/metadata mismatch: {path}')
            if [unquote(value) for value in page.canonical] != ['https://kodee.kz' + path]:
                errors.append(f'commercial canonical mismatch: {path}')
        for category, path in CATEGORY_URLS.items():
            if any(p.category == category for p in products) and path not in sitemap_paths:
                errors.append(f'category missing from sitemap: {path}')
        old = client.get('/category/Кулон', follow_redirects=False)
        if old.status_code != 301 or old.headers.get('Location') != '/braslety-na-niti':
            errors.append('old pendant category does not redirect permanently')
        if '/category/Кулон' in sitemap_paths:
            errors.append('redirecting pendant category remains in sitemap')
        for category, path in CATEGORY_URLS.items():
            expected = {'/product/' + p.slug for p in products if p.category == category}
            if not expected.issubset(set(pages[path].cards)):
                errors.append(f'missing product links in {path}: {sorted(expected - set(pages[path].cards))}')
            if path not in pages['/shop'].links or path not in pages['/'].links:
                errors.append(f'collection link missing from shop/home: {path}')
        product_categories = {'/product/' + p.slug: p.category for p in products}
        shop_sequence = [product_categories[path] for path in pages['/shop'].cards if path in product_categories]
        if shop_sequence != sorted(shop_sequence, key=lambda category: ['Кулон', 'Монеточка', 'Бегунок'].index(category)):
            errors.append('shop product order differs from pendant, coin, runner')
        if '/category/Монеточка' not in pages['/individual'].links:
            errors.append('individual order lacks coin link')

        for product in products:
            path = '/product/' + product.slug
            response = client.get(path)
            html = response.get_data(as_text=True)
            page = parse(response)
            category_path = CATEGORY_URLS.get(product.category)
            expected_canonical = 'https://kodee.kz' + path
            if response.status_code != 200:
                errors.append(f'product HTTP {response.status_code}: {path}')
            if path not in sitemap_paths:
                errors.append(f'product missing from sitemap: {path}')
            if page.canonical != [expected_canonical]:
                errors.append(f'wrong canonical: {path} {page.canonical}')
            if not category_path or path not in pages[category_path].cards:
                errors.append(f'product not linked from collection: {path}')
            if category_path and category_path not in page.links:
                errors.append(f'product does not link back to collection: {path}')
            if not page.one('title') or not page.one('h1') or len(page.meta) != 1 or not page.one('story'):
                errors.append(f'missing title/H1/meta/story: {path}')
            if page.one('h1') != product_display_name(product) or product_display_name(product) not in page.one('title'):
                errors.append(f'product name/title mismatch: {path}')
            if page.one('story') != ' '.join(product_description(product).split()):
                errors.append(f'rendered description differs from editorial source: {path}')
            scripts = re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
            if len(scripts) != 1:
                errors.append(f'Product JSON-LD count differs from one: {path}')
            else:
                schema = json.loads(scripts[0])
                if schema.get('name') != product_display_name(product) or schema.get('description') != product_description(product):
                    errors.append(f'Product JSON-LD copy mismatch: {path}')
                offer = schema.get('offers', {})
                visible_price = re.search(r'<h2>\s*([\d ]+) ₸\s*</h2>', html)
                if product.price and (offer.get('price') != product.price or not visible_price or
                                      int(visible_price.group(1).replace(' ', '')) != product.price):
                    errors.append(f'visible/schema/database price mismatch: {path}')
                if not product.price and offer:
                    errors.append(f'Offer exists without catalogue price: {path}')
            before = previous.get(path, {})
            review = editorial.get(product.slug, {})
            source = 'Гипотеза по ассортименту'
            observed = 'кулон самолет золото' if product.slug == 'samolet' else ''
            first_sentence = re.split(r'(?<=[.!?])\s+', page.one('story'), maxsplit=1)[0]
            rows.append({
                'url': path, 'name': product.name, 'public_name': product_display_name(product),
                'type': product.category, 'main_distinction': first_sentence,
                'search_topic': main_topic(product), 'topic_source': source,
                'observed_query': observed, 'title_before': before.get('title_before', ''),
                'h1_before': before.get('h1_before', ''), 'meta_before': before.get('meta_before', ''),
                'description_before': before.get('author_description', ''),
                'title_now': page.one('title'), 'h1_now': page.one('h1'),
                'meta_now': page.meta[0] if page.meta else '', 'description_now': page.one('story'),
                'editorial_action': review.get('quality', ''), 'category_url': category_path or '',
                'price_kzt': product.price or '', 'weight_g': product.weight or '',
            })

    exact = defaultdict(list)
    templated = defaultdict(list)
    for row in rows:
        exact[row['description_now']].append(row['url'])
        templated[generic_copy(row['meta_now'], row['public_name'])].append(row['url'])
    exact_duplicates = [group for group in exact.values() if len(group) > 1]
    template_duplicates = [group for group in templated.values() if len(group) > 1]
    near_duplicates = []
    for index, left in enumerate(rows):
        for right in rows[index + 1:]:
            ratio = SequenceMatcher(None, left['description_now'], right['description_now']).ratio()
            if ratio >= .86:
                near_duplicates.append([left['url'], right['url'], round(ratio, 3)])
    if exact_duplicates or template_duplicates:
        errors.append('duplicate or templated product copy')
    with (OUTPUT / 'all_products.csv').open('w', newline='', encoding='utf-8-sig') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    shutil.copyfile(OUTPUT / 'all_products.csv', ROOT / 'SEO_PRODUCT_TABLE.csv')
    result = {
        'active_products': len(rows), 'checked_products': len(rows),
        'categories': dict(Counter(row['type'] for row in rows)),
        'editorial_actions': dict(Counter(row['editorial_action'] for row in rows)),
        'exact_description_duplicates': exact_duplicates,
        'template_meta_duplicates': template_duplicates,
        'near_description_pairs': near_duplicates,
        'errors': errors,
    }
    (OUTPUT / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    audit()
