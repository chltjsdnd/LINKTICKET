"""
팀 확정 DB(MariaDB)를 기본으로 쓰는 설정.

기본값(아무 것도 설정하지 않으면)은 MariaDB(mysql 엔진)로 접속을 시도한다 — 팀이
처음부터 확정한 DB가 MariaDB이므로 SQLite를 기본값으로 두지 않는다. 프로젝트 루트에
`.env` 파일을 만들어서 DB_HOST/DB_NAME/DB_USER/DB_PASSWORD를 채우면 그 MariaDB(다른
조원 PC, 또는 최종적으로 db-master 10.10.1.2)에 바로 연결된다(`.env.example` 참고).
`.env`는 `.gitignore`에 이미 포함되어 있어 절대 커밋되지 않는다.

DB 서버 없이 화면 UI만 잠깐 보고 싶은 예외적인 경우에 한해서만, `.env`에
`DB_ENGINE=sqlite`를 명시적으로 넣으면 로컬 파일(db.sqlite3) 기반으로 돌아간다 — 이건
기본 동작이 아니라 opt-in이고, 팀 공유 DB와는 완전히 별개의 데이터다.

주의: 이 파일의 DEBUG=True, ALLOWED_HOSTS=* 기본값은 여전히 "로컬/팀 내부 테스트용"이다.
실제 운영(WEB/WAS/DB/SOC Zone 배포)에는 절대 이 파일을 그대로 쓰지 않는다 — SECRET_KEY/
DB 비밀번호는 반드시 Ansible Vault로 옮기고, DEBUG=False, ALLOWED_HOSTS를 실제 도메인/IP로
좁혀야 하며, 운영 DB는 WAS Zone의 was-maxscale(10.10.2.5) 경유로 고정한다. README.md
"settings.py에 반드시 들어가야 하는 항목" 절 참고.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# .env 파일이 있으면 환경변수로 로드한다. python-dotenv가 설치되어 있지 않아도
# (=아무도 .env를 안 쓰는 개인 로컬 SQLite 확인 상황) 서버가 죽지 않도록 방어한다.
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

# 개발용 임시 키. 운영에서는 반드시 Ansible Vault로 관리하는 값으로 교체한다.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-secret-key-change-me")

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")  # 개발용 기본값

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "accounts",
    "catalog",
    "reservations",
    "payments",
    "tickets",
    "coupons",
    "events",
    "notices",
    "dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "libraries": {"ui": "common.templatetags.ui"},
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "payments.venue_context.common_map",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# 팀 확정 DB는 MariaDB(WAS Zone was-maxscale 10.10.2.5 경유 / DB Zone db-master
# 10.10.1.2)이므로 기본값(DB_ENGINE 미설정 시)도 mysql이다 — SQLite가 기본이 아니다.
# .env에 DB_HOST/DB_NAME/DB_USER/DB_PASSWORD만 채우면 곧바로 그 MariaDB로 붙는다.
DB_ENGINE = os.environ.get("DB_ENGINE", "mysql")

if DB_ENGINE == "sqlite":
    # 예외적으로 DB 서버 없이 화면 UI만 잠깐 보고 싶을 때만 .env에
    # DB_ENGINE=sqlite를 명시적으로 넣어서 쓰는 opt-in 경로. 팀 공유/운영 DB와는
    # 무관한 완전히 별도의 로컬 파일이며, 기본 동작이 아니다.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    # 필수 항목이 .env에 없으면 여기서 바로 KeyError로 죽는다 — MariaDB 접속 정보를
    # 안 채운 채로 조용히 다른 DB에 쓰는 상황을 막기 위해 일부러 fail-fast로 둔다.
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ["DB_NAME"],
            "USER": os.environ["DB_USER"],
            "PASSWORD": os.environ["DB_PASSWORD"],
            "HOST": os.environ["DB_HOST"],
            "PORT": os.environ.get("DB_PORT", "3306"),
            "OPTIONS": {"charset": "utf8mb4"},
        }
    }

AUTH_USER_MODEL = "accounts.Member"

LANGUAGE_CODE = "ko-kr"
TIME_ZONE = "Asia/Seoul"
USE_I18N = True
USE_TZ = True

# 정적 파일 — frontend/를 그대로 서빙해서 별도 서버 없이 화면을 확인할 수 있게 한다.
# DEBUG=True + runserver 조합에서는 collectstatic 없이 STATICFILES_DIRS가 바로 서빙된다.
# 화면은 /staff/, /dashboard/의 Django 템플릿으로 렌더링한다.
# collectstatic 결과는 향후 WEB 서버에서 STATIC_URL 경로로 제공할 수 있다.
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
KAKAO_MAP_JS_KEY = os.environ.get("KAKAO_MAP_JS_KEY", "")
LOGIN_URL = "/login/"

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "common.exception_handler.linkticket_exception_handler",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
}

# 로컬에 Redis가 없어도 서버는 뜬다(redis-py는 실제 명령 실행 시점에만 연결을 시도한다).
# 좌석 임시선점(hold_seat) 계열 API만 Redis가 없으면 에러가 난다.
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
