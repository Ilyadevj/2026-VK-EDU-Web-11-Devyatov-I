from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_safe

METRICS = (
    ("Nginx", "Статический файл"),
    ("Gunicorn", "Статический файл"),
    ("Gunicorn", "Динамический ответ"),
    ("Nginx и Gunicorn", "Динамический ответ"),
    ("Nginx и Gunicorn", "Динамический ответ из кэша"),
)


@require_safe
def sample(request):
    try:
        document = (settings.STATIC_ROOT / "sample.html").open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    return FileResponse(document, content_type="text/html; charset=utf-8")


@require_safe
def benchmark_document(request):
    html = render_to_string("benchmark.html", {
        "metrics": METRICS,
        "generated_at": timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    return HttpResponse(html)


uncached_document = never_cache(benchmark_document)
cached_document = cache_control(public=True, max_age=60)(benchmark_document)
