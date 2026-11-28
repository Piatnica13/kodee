"""Compare public product API, sitemap and HTML links without JavaScript."""
import argparse
from collections import deque
from html.parser import HTMLParser
import json
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.hrefs.append(dict(attrs).get('href', ''))


def fetch(url):
    request = Request(url, headers={'User-Agent': 'KoDeeCatalogCheck/1.0'})
    with urlopen(request, timeout=30) as response:
        return response.status, response.geturl(), response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='https://kodee.kz')
    args = parser.parse_args()
    base = args.base.rstrip('/')
    origin = urlsplit(base).netloc
    _, _, body = fetch(base + '/api/products')
    products = json.loads(body)
    api = {urlsplit(urljoin(base + '/', '/product/' + item['slug'])).path for item in products}
    _, _, body = fetch(base + '/sitemap.xml')
    xml = ElementTree.fromstring(body)
    sitemap = {urlsplit(node.text).path for node in xml.findall('{*}url/{*}loc')
               if urlsplit(node.text).path.startswith('/product/')}
    todo, seen, reachable = deque([base + '/shop']), set(), set()
    while todo:
        url = todo.popleft()
        if url in seen:
            continue
        seen.add(url)
        status, final, data = fetch(url)
        if status != 200 or urlsplit(final).netloc != origin:
            raise RuntimeError(f'Unexpected page response: {url} -> {status} {final}')
        links = Links()
        links.feed(data.decode('utf-8'))
        for href in links.hrefs:
            absolute = urljoin(final, href)
            parsed = urlsplit(absolute)
            if parsed.netloc != origin:
                continue
            if parsed.path.startswith('/product/'):
                reachable.add(parsed.path)
            elif parsed.path.startswith('/category/') or (parsed.path == '/shop' and parsed.query):
                todo.append(absolute.split('#')[0])
    for name, values in [('API active', api), ('Sitemap', sitemap), ('HTML reachable', reachable)]:
        print(f'{name}: {len(values)}')
        for value in sorted(values):
            print(' ', value)
    for name, values in [('Sitemap', sitemap), ('HTML reachable', reachable)]:
        print(f'{name} missing:', sorted(api - values))
        print(f'{name} extra:', sorted(values - api))
    bad = []
    for path in sorted(api):
        try:
            status, final, _ = fetch(base + path)
            if status != 200 or urlsplit(final).path != path:
                bad.append((path, status, final))
        except Exception as error:
            bad.append((path, str(error)))
    print('Product errors or redirects:', bad)
    if api != sitemap or api != reachable or bad:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
