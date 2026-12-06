from django.shortcuts import get_object_or_404, render

from .models import Answer, Question, Tag
from .pagination import paginate


def listing(request, items, template="questions/index.html", **context):
    page = paginate(items.for_cards(), request, per_page=20)
    return render(request, template, {"questions": page, "page": page, **context})


def index(request):
    return listing(request, Question.objects.newest())


def hot(request):
    return listing(request, Question.objects.best(), "questions/hot.html", sort="hot", heading="Лучшие вопросы")


def tag(request, tag):
    item = get_object_or_404(Tag, name=tag)
    return listing(request, Question.objects.by_tag(item), "questions/tag.html", heading=f"Тег · {item.name}")


def question(request, pk):
    item = get_object_or_404(Question.objects.for_cards(), pk=pk)
    page = paginate(Answer.objects.for_question(item), request, per_page=30)
    return render(request, "questions/question.html", {"question": item, "answers": page, "page": page})


def ask(request):
    return render(request, "questions/ask.html")
