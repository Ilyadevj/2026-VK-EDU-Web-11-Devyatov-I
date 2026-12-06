from django.http import Http404
from django.shortcuts import render
from django.urls import path

from .demo import ANSWERS, MEMBERS, QUESTIONS, TAGS


def preview(request, template, **context):
    return render(request, template, {
        "popular_tags": TAGS, "best_members": MEMBERS, "preview": True, **context,
    })


def question(request, pk):
    item = next((item for item in QUESTIONS if item["id"] == pk), None)
    if item is None:
        raise Http404
    return preview(request, "question.html", question=item, answers=ANSWERS, mock_pages=True)


urlpatterns = [
    path("", preview, {"template": "index.html", "questions": QUESTIONS, "mock_pages": True}, name="index"),
    path("layout/", preview, {"template": "base.html"}, name="layout"),
    path("hot/", preview, {"template": "index.html", "questions": QUESTIONS, "heading": "Лучшие вопросы", "sort": "hot", "mock_pages": True}, name="hot"),
    path("tag/<str:tag>/", preview, {"template": "index.html", "questions": QUESTIONS}, name="tag"),
    path("question/<int:pk>/", question, name="question"),
    path("ask/", preview, {"template": "ask.html"}, name="ask"),
    path("login/", preview, {"template": "login.html"}, name="login"),
    path("signup/", preview, {"template": "signup.html"}, name="signup"),
    path("profile/", preview, {"template": "profile.html", "preview_user": MEMBERS[0]}, name="profile"),
]
