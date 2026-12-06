from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .forms import AnswerForm, CorrectAnswerForm, QuestionForm, VoteForm
from .models import Answer, Question, Tag
from .pagination import paginate
from .services import toggle_correct_answer, update_vote

ANSWERS_PER_PAGE = 30


def listing(request, items, template="questions/index.html", **context):
    page = paginate(items.for_cards().with_vote(request.user), request, per_page=20)
    return render(request, template, {"questions": page, "page": page, **context})


def index(request):
    return listing(request, Question.objects.newest())


def hot(request):
    return listing(request, Question.objects.best(), "questions/hot.html", sort="hot", heading="Лучшие вопросы")


def tag(request, tag):
    item = get_object_or_404(Tag, name=tag)
    return listing(request, Question.objects.by_tag(item), "questions/tag.html", heading=f"Тег · {item.name}")


@require_http_methods(["GET", "POST"])
def question(request, pk):
    item = get_object_or_404(Question.objects.for_cards().with_vote(request.user), pk=pk)
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    form = AnswerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        answer = form.save(author=request.user, question=item)
        page_number = Answer.objects.page_for(answer, ANSWERS_PER_PAGE)
        return redirect(f"{item.get_absolute_url()}?page={page_number}#answer-{answer.pk}")
    answers = Answer.objects.for_question(item).with_vote(request.user)
    page = paginate(answers, request, per_page=ANSWERS_PER_PAGE)
    return render(request, "questions/question.html", {
        "question": item, "answers": page, "page": page, "form": form,
    })


@login_required
@require_http_methods(["GET", "POST"])
def ask(request):
    form = QuestionForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        item = form.save(author=request.user)
        messages.success(request, "Вопрос добавлен.")
        return redirect(item)
    return render(request, "questions/ask.html", {"form": form})


def ajax_action(request, form_class, action, **kwargs):
    if request.method != "POST":
        return JsonResponse({"error": "Используйте POST."}, status=405, headers={"Allow": "POST"})
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Войдите, чтобы продолжить.", "login_url": reverse("login")}, status=401)
    form = form_class(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": "Проверьте параметры запроса.", "fields": form.errors.get_json_data()}, status=400)
    try:
        return JsonResponse(action(user=request.user, **form.cleaned_data, **kwargs))
    except ObjectDoesNotExist:
        return JsonResponse({"error": "Запись не найдена."}, status=404)
    except PermissionDenied:
        return JsonResponse({"error": "Только автор вопроса может выбрать правильный ответ."}, status=403)


def vote(request, model):
    return ajax_action(
        request, VoteForm,
        lambda user, id, value: update_vote(model=model, item_id=id, user=user, value=value),
    )


def correct_answer(request):
    return ajax_action(request, CorrectAnswerForm, toggle_correct_answer)
