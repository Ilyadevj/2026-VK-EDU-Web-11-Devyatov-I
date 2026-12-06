from django.urls import path, register_converter

from . import views
from .forms import MAX_ID
from .models import Answer, Question


class EntryID:
    regex = "[0-9]{1,19}"

    def to_python(self, value):
        number = int(value)
        if not 1 <= number <= MAX_ID:
            raise ValueError
        return number

    def to_url(self, value):
        return str(value)


register_converter(EntryID, "entry_id")

urlpatterns = [
    path("", views.index, name="index"),
    path("hot/", views.hot, name="hot"),
    path("tag/<str:tag>/", views.tag, name="tag"),
    path("question/<entry_id:pk>/", views.question, name="question"),
    path("ask/", views.ask, name="ask"),
    path("api/questions/vote/", views.vote, {"model": Question}, name="question_vote"),
    path("api/answers/vote/", views.vote, {"model": Answer}, name="answer_vote"),
    path("api/answers/correct/", views.correct_answer, name="correct_answer"),
]
