from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .forms import AnswerForm, CorrectAnswerForm, MAX_ID, QuestionForm, VoteForm
from .models import Answer, Question, Tag
from .pagination import paginate, paginate_at
from .realtime import answer_channel, connection_token
from .services import toggle_correct_answer, update_vote
from .tasks import email_question_author, publish_answer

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


def answers_page(request, item, *, first_page=False):
    items = Answer.objects.for_question(item).with_vote(request.user)
    if first_page:
        return paginate_at(items, 1, ANSWERS_PER_PAGE)
    linked_id = positive_id(request.GET.get("answer", ""))
    linked = items.filter(pk=linked_id).first() if linked_id else None
    if linked is not None:
        number = Answer.objects.page_for(linked, ANSWERS_PER_PAGE)
        return paginate_at(items, number, ANSWERS_PER_PAGE)
    return paginate(items, request, per_page=ANSWERS_PER_PAGE)


def positive_id(value):
    if value.isascii() and value.isdecimal() and len(value) <= 19:
        number = int(value)
        if 1 <= number <= MAX_ID:
            return number
    return None


@require_http_methods(["GET", "POST"])
def question(request, pk):
    item = get_object_or_404(Question.objects.for_cards().with_vote(request.user), pk=pk)
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    form = AnswerForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        answer = form.save(author=request.user, question=item)
        transaction.on_commit(lambda: publish_answer.delay(answer.pk), robust=True)
        transaction.on_commit(lambda: email_question_author.delay(answer.pk), robust=True)
        page_number = Answer.objects.page_for(answer, ANSWERS_PER_PAGE)
        return redirect(f"{item.get_absolute_url()}?page={page_number}&answer={answer.pk}#answer-{answer.pk}")
    page = answers_page(request, item)
    return render(request, "questions/question.html", {
        "question": item, "answers": page, "page": page, "form": form,
        "ws_url": settings.CENTRIFUGO_WS_URL if settings.CENTRIFUGO_TOKEN_KEY else "",
        "answer_channel": answer_channel(item.pk),
    })


@require_safe
@never_cache
def answers_fragment(request, pk):
    item = get_object_or_404(Question, pk=pk)
    page = answers_page(request, item, first_page=True)
    visible = {answer.pk for answer in page}
    new_id = positive_id(request.GET.get("new_answer", ""))
    new_answer = None
    if new_id and new_id not in visible:
        new_answer = Answer.objects.for_question(item).with_vote(request.user).filter(pk=new_id).first()
    return render(request, "questions/answers_list.html", {
        "question": item, "answers": page, "page": page, "new_answer": new_answer,
    })


@require_safe
@never_cache
def centrifugo_token(request):
    if not settings.CENTRIFUGO_TOKEN_KEY:
        return JsonResponse({"error": "Обновление ответов временно недоступно."}, status=503)
    return JsonResponse({"token": connection_token(request.user)})


@require_safe
def search(request):
    text = request.GET.get("q", "").strip()[:120]
    return listing(request, Question.objects.search(text), "questions/search.html", query=text, heading="Поиск вопросов")


@require_safe
def suggestions(request):
    text = request.GET.get("q", "").strip()[:120]
    items = Question.objects.none() if len(text) < 2 else Question.objects.search(text)
    return JsonResponse({
        "results": [{"title": item.title, "url": item.get_absolute_url()} for item in items.only("title")[:8]],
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
