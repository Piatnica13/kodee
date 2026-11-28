"""Check local fixture routes, crawlability and assets via Flask, without sockets."""
from collections import deque
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from scripts.seo_preview import preview_app


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.resources, self.canonical, self.descriptions = [], [], [], []
        self.h1 = self.titles = self.cards = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.h1 += tag == 'h1'
        self.titles += tag == 'title'
        self.cards += tag == 'article' and 'product-card' in attrs.get('class', '').split()
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
        if tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs['href'])
        if tag == 'meta' and attrs.get('name') == 'description':
            self.descriptions.append(attrs['content'])
        if tag in ['img', 'script'] and attrs.get('src'):
            self.resources.append(attrs['src'].replace('\\', '/'))
        if tag == 'link' and attrs.get('rel') in ['stylesheet', 'icon']:
            self.resources.append(attrs['href'])


def audit():
    client = preview_app().test_client()
    api = client.get('/api/products').json
    expected = {'/product/' + product['slug'] for product in api}
    sitemap = ET.fromstring(client.get('/sitemap.xml').data)
    paths = {urlsplit(node.text).path for node in sitemap.findall('{*}url/{*}loc')}
    results = {'products': len(expected), 'pages': {}, 'errors': [], 'resources': {}}
    if {path for path in paths if path.startswith('/product/')} != expected:
        results['errors'].append('Sitemap differs from product API')
    seen, reachable, resources = set(), set(), set()
    todo = deque(['/shop'])
    while todo:
        path = todo.popleft()
        if path in seen:
            continue
        seen.add(path)
        page = Page()
        response = client.get(path)
        if response.status_code != 200:
            results['errors'].append([path, response.status_code])
            continue
        page.feed(response.text)
        for href in page.links:
            if href.startswith('/product/'):
                reachable.add(href)
            elif href.startswith('/category/') or href == '/braslety-na-niti':
                todo.append(href)
    results['reachable_products'] = len(reachable)
    if reachable != expected:
        results['errors'].append({'missing_links': sorted(expected - reachable), 'extra_links': sorted(reachable - expected)})
    for path in sorted(paths):
        response = client.get(path)
        page = Page()
        page.feed(response.text)
        results['pages'][path] = {'status': response.status_code, 'h1': page.h1,
            'titles': page.titles, 'canonical': page.canonical, 'descriptions': page.descriptions,
            'cards': page.cards}
        if response.status_code != 200:
            results['errors'].append([path,response.status_code])
        if path.startswith(('/product/', '/category/')) or path in ['/', '/shop', '/braslety-na-niti']:
            if (page.h1, page.titles, len(page.canonical), len(page.descriptions)) != (1, 1, 1, 1):
                results['errors'].append([path, 'heading/metadata count'])
        resources.update(urlsplit(src).path for src in page.resources if src.startswith('/static/'))
        for href in page.links:
            if href.startswith(('/product/', '/category/')) and client.get(href).status_code != 200:
                results['errors'].append([path, 'broken product/category link', href])
    for path in list(resources):
        if path.endswith('.css'):
            css = client.get(path).text
            for target in re.findall(r'url\([\'\"]?([^\)\'\"]+)', css):
                resources.add(urlsplit(urljoin(path, target)).path)
    for path in sorted(resources):
        response = client.get(path)
        results['resources'][path] = {'status': response.status_code, 'bytes':len(response.data), 'mime':response.mimetype}
        if response.status_code != 200 or not response.data:
            results['errors'].append([path, response.status_code, len(response.data)])
    out = Path('artifacts/seo-mobile')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'local-audit.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(json.dumps({key:value for key,value in results.items() if key not in ['resources','pages']}, ensure_ascii=False))
    print(f"Pages: {len(results['pages'])}; local resources: {len(resources)}")
    if results['errors']:
        raise SystemExit(1)


if __name__ == '__main__':
    audit()
