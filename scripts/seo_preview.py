"""Isolated SQLite preview. Never loads .env or contacts production services."""
import argparse
import json
from pathlib import Path
import subprocess
from dotenv import dotenv_values

from __init__ import create_app
from db.models import db, Product
from db.add_products import allProducts
from db.maintenance import upgrade_schema

ROOT = Path(__file__).resolve().parents[1]


def preview_app(variant='current'):
    local = ROOT / '.local' / 'seo-preview'
    local.mkdir(parents=True, exist_ok=True)
    local_oauth = dotenv_values(ROOT / '.env.local')
    app = create_app({
        'TESTING': True, 'DEBUG': False, 'SECRET_KEY': 'local-preview-only',
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + str(local / 'catalog.sqlite'),
        'BOT_TOKEN': None, 'WEBHOOK_URL': '', 'GOOGLE_CLIENT_ID': local_oauth.get('GOOGLE_CLIENT_ID') or '',
        'GOOGLE_CLIENT_SECRET': local_oauth.get('GOOGLE_CLIENT_SECRET') or '', 'PUBLIC_HTTPS': False,
        'APP_BASE_URL': 'http://127.0.0.1:5000',
        'TRUSTED_HOSTS': ['127.0.0.1', 'localhost'],
        'TRUSTED_PROXY_CIDRS': [], 'SESSION_COOKIE_SECURE': False,
        'PROXY_X_FOR': 0, 'PROXY_X_PROTO': 0, 'PROXY_X_HOST': 0, 'PROXY_X_PORT': 0,
        'LOG_DIR': str(local / 'logs'), 'PRODUCT_IMAGES_DIR': None,
        'ANALYTICS_ENABLED': False,
    })
    with app.app_context():
        upgrade_schema()
        if not Product.query.first():
            allProducts(db, app)
    if variant != 'current':
        from jinja2 import DictLoader
        from web.app.headers import NonceLoader
        if variant == 'before':
            sources = json.loads((ROOT / 'artifacts/seo-mobile/before-sources.json').read_text())
        else:
            names = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', '25ce4e4',
                'web/templates', 'web/static/css', 'web/static/js'], cwd=ROOT, text=True).splitlines()
            sources = {name: subprocess.check_output(['git', 'show', '25ce4e4:' + name],
                cwd=ROOT, text=True) for name in names}
        app.jinja_env.loader = NonceLoader(DictLoader({name.removeprefix('web/templates/'): text
            for name, text in sources.items() if name.startswith('web/templates/')}))

        @app.before_request
        def reference_assets():
            from flask import request, Response
            name = 'web' + request.path
            if name in sources and name.startswith(('web/static/css/', 'web/static/js/')):
                return Response(sources[name], mimetype='text/css' if name.endswith('.css') else 'text/javascript')

        @app.context_processor
        def reference_context():
            return {'products_json': []}
        @app.after_request
        def disable_reference_analytics(response):
            if response.mimetype == 'text/html':
                import re
                response.set_data(re.sub(r'<!-- Google tag \(gtag.js\) -->.*?<!-- /Yandex.Metrika counter -->',
                    '', response.get_data(as_text=True), flags=re.S))
            return response
    return app


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=5000)
    parser.add_argument('--variant', choices=['current', 'before', 'reference'], default='current')
    parser.add_argument('--export-sitemap', action='store_true',
                        help='Write the Flask sitemap from preview SQLite to web/static/sitemap.xml')
    args = parser.parse_args()
    if args.export_sitemap and args.variant != 'current':
        parser.error('--export-sitemap requires the current variant')
    app = preview_app(args.variant)
    if args.export_sitemap:
        response = app.test_client().get('/sitemap.xml', base_url='http://127.0.0.1:5000')
        if response.status_code != 200 or response.mimetype != 'application/xml':
            parser.exit(1, f'Sitemap export failed: HTTP {response.status_code}, {response.mimetype}\n')
        target = Path(app.static_folder) / 'sitemap.xml'
        target.write_bytes(response.data)
        print(target)
    else:
        app.run(host='127.0.0.1', port=args.port, use_reloader=False)
