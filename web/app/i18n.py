"""Storefront language selection and Russian-to-Kazakh message catalogue."""
import json
from pathlib import Path
from urllib.parse import quote, urlencode

from flask import g, has_app_context, request


MESSAGES = json.loads(Path(__file__).with_name('messages_kk.json').read_text(encoding='utf-8'))
BROWSER_MESSAGES = json.loads(Path(__file__).with_name('browser_messages_kk.json').read_text(encoding='utf-8'))
LANGUAGES = {'ru', 'kk'}


def is_kazakh():
    return has_app_context() and g.get('site_language') == 'kk'


def translate(message):
    if isinstance(message, str) and is_kazakh():
        return MESSAGES.get(message, message)
    return message


def language_url(language):
    args = [(key, value) for key, value in request.args.items(multi=True) if key != 'lang']
    args.append(('lang', language))
    path = quote(request.script_root + '/' + request.path.lstrip('/'))
    return f'{path}?{urlencode(args)}'


def init_languages(app):
    @app.before_request
    def select_language():
        preference = request.args.get('lang') if request.method in {'GET', 'HEAD'} else None
        saved = request.cookies.get('kodee_language')
        g.site_language = preference if preference in LANGUAGES else saved if saved in LANGUAGES else 'ru'
        g.save_site_language = preference in LANGUAGES and saved != preference

    @app.after_request
    def save_language(response):
        if response.mimetype == 'text/html' or request.endpoint == 'web.search':
            response.headers['Content-Language'] = g.get('site_language', 'ru')
            response.vary.add('Cookie')
        if g.get('save_site_language') and response.mimetype == 'text/html':
            response.set_cookie('kodee_language', g.site_language, max_age=365 * 24 * 60 * 60,
                                secure=app.config['SESSION_COOKIE_SECURE'], httponly=True, samesite='Lax')
        return response

    @app.context_processor
    def language_context():
        return {'site_language': g.site_language, 'language_url': language_url, 't': translate,
                'browser_messages': BROWSER_MESSAGES if g.site_language == 'kk' else {}}
