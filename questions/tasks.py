from smtplib import SMTPException

import requests
from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail

from .models import Answer
from .realtime import answer_channel
from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, best_members, popular_tags


@shared_task
def refresh_popular_tags():
    cache.set(POPULAR_TAGS_KEY, popular_tags())


@shared_task
def refresh_best_members():
    cache.set(BEST_MEMBERS_KEY, best_members())


@shared_task(autoretry_for=(requests.RequestException,), retry_backoff=True, max_retries=5)
def publish_answer(answer_id):
    question_id = Answer.objects.filter(pk=answer_id).values_list("question_id", flat=True).first()
    if question_id is None or not settings.CENTRIFUGO_API_KEY:
        return
    response = requests.post(
        f"{settings.CENTRIFUGO_API_URL.rstrip('/')}/publish",
        headers={"X-API-Key": settings.CENTRIFUGO_API_KEY},
        json={"channel": answer_channel(question_id), "data": {"answer_id": answer_id}},
        timeout=5,
    )
    response.raise_for_status()
    if error := response.json().get("error"):
        raise requests.RequestException(f"Centrifugo publish failed: {error.get('code')}")


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=True, max_retries=5)
def email_question_author(answer_id):
    answer = Answer.objects.select_related("question__author").filter(pk=answer_id).first()
    if answer is None or not answer.question.author.email:
        return
    question = answer.question
    url = f"{settings.SITE_URL}{question.get_absolute_url()}?answer={answer.pk}#answer-{answer.pk}"
    title = " ".join(question.title.splitlines())
    send_mail(
        f"Новый ответ на вопрос «{title}»",
        f"К вашему вопросу добавили ответ. Открыть обсуждение:\n{url}",
        settings.DEFAULT_FROM_EMAIL,
        [question.author.email],
    )
