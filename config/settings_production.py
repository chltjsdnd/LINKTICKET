"""Manual on-premise deployment; never use development defaults in production."""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from .settings import *  # noqa: F403


def required(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured('Missing production environment variable: ' + name)
    return value


def absolute_path(name):
    value = Path(required(name))
    if not value.is_absolute():
        raise ImproperlyConfigured(name + ' must be an absolute path')
    return value


DEBUG = False
SECRET_KEY = required('DJANGO_SECRET_KEY')
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith('dev-'):
    raise ImproperlyConfigured('Use a randomly generated production DJANGO_SECRET_KEY')
ALLOWED_HOSTS = [x.strip() for x in required('DJANGO_ALLOWED_HOSTS').split(',') if x.strip()]
if not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured('Wildcard ALLOWED_HOSTS is not permitted')
CSRF_TRUSTED_ORIGINS = [x.strip() for x in required('CSRF_TRUSTED_ORIGINS').split(',') if x.strip()]
if not CSRF_TRUSTED_ORIGINS or any(not x.startswith('https://') or '*' in x for x in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured('Use explicit HTTPS CSRF origins')
db = DATABASES['default']
if (db['ENGINE'], db.get('HOST'), str(db.get('PORT')), db['NAME'], db.get('USER')) != (
    'django.db.backends.mysql', '10.10.2.5', '4006', 'ticketing_db', 'ticket_app'
):
    raise ImproperlyConfigured('Production database must use ticket_app / ticketing_db via MaxScale 10.10.2.5:4006')
required('DB_PASSWORD')
db['CONN_MAX_AGE'] = 60
db['CONN_HEALTH_CHECKS'] = True
STATIC_ROOT = absolute_path('STATIC_ROOT')
MEDIA_ROOT = absolute_path('MEDIA_ROOT')
NFT_MEDIA_ROOT = absolute_path('NFT_MEDIA_ROOT')
WEB_NFS_MOUNT = str(absolute_path('WEB_NFS_MOUNT'))
NFT_NFS_MOUNT = str(absolute_path('NFT_NFS_MOUNT'))
if MEDIA_ROOT == NFT_MEDIA_ROOT:
    raise ImproperlyConfigured('General media and NFT storage must be separated')
MEDIA_URL = '/media/'
NFT_MEDIA_URL = '/nft-media/'
STORAGES = {
    'default': {'BACKEND': 'common.storage.MountedStorage', 'OPTIONS': {
        'location': MEDIA_ROOT, 'base_url': MEDIA_URL, 'mount_path': WEB_NFS_MOUNT,
    }},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
REDIS_URL = required('REDIS_URL')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
# WEB overwrites this header; restrict direct WAS access to trusted WEB peers.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_CONTENT_TYPE_NOSNIFF = True
# Enable after validating TLS on the actual domain; do not preload by default.
SECURE_HSTS_SECONDS = int(os.environ.get('SECURE_HSTS_SECONDS', '0'))
