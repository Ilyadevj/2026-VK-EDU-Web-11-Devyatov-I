from django.http import Http404
from django.shortcuts import render

from .demo import DEMO_QUESTIONS, TAGS, answers_for
from .pagination import paginate


def listing(request, items, template="questions/index.html", **context):
    page = paginate(items, request, per_page=20)
    return render(request, template, {"questions": page, "page": page, **context})


def index(request):
    return listing(request, DEMO_QUESTIONS)


def hot(request):
    items = sorted(DEMO_QUESTIONS, key=lambda item: (-item["rating"], -item["id"]))
    return listing(request, items, "questions/hot.html", sort="hot", heading="Лучшие вопросы")


def tag(request, tag):
    if tag not in TAGS:
        raise Http404
    items = [item for item in DEMO_QUESTIONS if tag in item["tags"]]
    return listing(request, items, "questions/tag.html", tag=tag, heading=f"Тег · {tag}")


def question(request, pk):
    item = next((item for item in DEMO_QUESTIONS if item["id"] == pk), None)
    if item is None:
        raise Http404
    page = paginate(answers_for(item), request, per_page=30)
    return render(request, "questions/question.html", {"question": item, "answers": page, "page": page})


def ask(request):
    return render(request, "questions/ask.html")
