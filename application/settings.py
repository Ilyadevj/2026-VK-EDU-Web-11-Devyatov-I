from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-layout-preview-only"
DEBUG = True
ROOT_URLCONF = "application.urls"
INSTALLED_APPS = ["django.contrib.staticfiles"]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "public"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
LANGUAGE_CODE = "ru"
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "public" / "static"]
