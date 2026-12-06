from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import benchmark_views

urlpatterns = [
    path("sample.html", benchmark_views.sample, name="benchmark_sample"),
    path("bench/dynamic/", benchmark_views.uncached_document, name="benchmark_dynamic"),
    path("bench/cache/", benchmark_views.cached_document, name="benchmark_cache"),
    path("admin/", admin.site.urls),
    path("", include("questions.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG:
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
