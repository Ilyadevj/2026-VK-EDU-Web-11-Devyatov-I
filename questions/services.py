from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import Answer, Question


@transaction.atomic
def update_vote(*, model, item_id, user, value):
    item = model.objects.select_for_update().get(pk=item_id)
    previous = item.votes.filter(author=user).first()
    old_value = previous.value if previous else 0
    if old_value == value:
        previous.delete()
        value = 0
    elif previous:
        previous.value = value
        previous.save(update_fields=["value"])
    else:
        item.votes.create(author=user, value=value)
    item.rating += value - old_value
    item.save(update_fields=["rating"])
    return {"rating": item.rating, "value": value}


@transaction.atomic
def toggle_correct_answer(*, question_id, answer_id, user):
    question = Question.objects.select_for_update().get(pk=question_id)
    if question.author_id != user.pk:
        raise PermissionDenied
    answers = question.answers
    answer = answers.get(pk=answer_id)
    if not answer.is_correct:
        answers.filter(is_correct=True).update(is_correct=False)
    answer.is_correct = not answer.is_correct
    answers.filter(pk=answer.pk).update(is_correct=answer.is_correct)
    return {"answer_id": answer.pk if answer.is_correct else None}
