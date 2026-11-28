import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def load_environment():
    explicit = os.getenv('KODEE_ENV_FILE')
    if explicit:
        if not Path(explicit).is_file():
            raise RuntimeError('Файл KODEE_ENV_FILE не найден')
        load_dotenv(explicit, override=True)
    else:
        load_dotenv('.password.env')
        load_dotenv('.env')


class Config:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True, 'hide_parameters': True}
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    MAX_CONTENT_LENGTH = 34 * 1024 * 1024
    MAX_FORM_MEMORY_SIZE = 512 * 1024
    OAUTH_FLOW_TTL = 600
    DEBUG = False


def validate_production_config(config):
    errors = []
    if urlsplit(config['APP_BASE_URL']).scheme != 'https' or not config['SESSION_COOKIE_SECURE']:
        errors.append('APP_BASE_URL должен использовать HTTPS, SESSION_COOKIE_SECURE должен быть true')
    secret = config['SECRET_KEY']
    if len(secret) < 32 or secret.startswith('replace-with-'):
        errors.append('SECRET_KEY должен быть случайным значением от 32 символов')
    try:
        database = make_url(config['SQLALCHEMY_DATABASE_URI'])
    except ArgumentError:
        database = None
    if not database or database.get_backend_name() != 'postgresql' or not database.host:
        errors.append('DATABASE_URL должен указывать сетевую базу PostgreSQL')
    admin_email, admin_password = config['ADMIN_EMAIL'], config['ADMIN_PASSWORD']
    if (admin_email or admin_password) and (not admin_email or not 16 <= len(admin_password) <= 128
                                          or admin_password == 'replace-this-password'):
        errors.append('Для администратора задайте ADMIN_EMAIL и уникальный ADMIN_PASSWORD от 16 до 128 символов')
    webhook_secret = config['BOT_WEBHOOK_SECRET']
    if config['BOT_TOKEN'] and (not config['BOT_ALLOWED_USER_IDS']
                               or not re.fullmatch(r'[A-Za-z0-9_-]{32,256}', webhook_secret)
                               or webhook_secret == secret):
        errors.append('Для бота задайте разрешённые Telegram ID и отдельный секрет webhook от 32 символов')
    if bool(config['GOOGLE_CLIENT_ID']) != bool(config['GOOGLE_CLIENT_SECRET']):
        errors.append('Для Google OAuth задайте GOOGLE_CLIENT_ID и GOOGLE_CLIENT_SECRET вместе')
    if errors:
        raise ValueError('\n'.join(errors))
