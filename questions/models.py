from django.conf import settings
from django.db import models
from django.db.models import Count, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone


class Tag(models.Model):
    name = models.CharField("название", max_length=40, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "тег"
        verbose_name_plural = "теги"

    def __str__(self):
        return self.name


class AuthoredEntry(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="автор")
    text = models.TextField("текст", max_length=10000)
    created_at = models.DateTimeField("дата создания", default=timezone.now, editable=False)
    rating = models.IntegerField("рейтинг", default=0)

    class Meta:
        abstract = True

    @property
    def author_name(self):
        profile = getattr(self.author, "profile", None)
        return profile.nick if profile and profile.nick else self.author.get_username()


class EntryQuerySet(models.QuerySet):
    def with_vote(self, user):
        if not user or not user.is_authenticated:
            return self
        vote_relation = self.model._meta.get_field("votes")
        votes = vote_relation.related_model.objects.filter(
            author=user, **{vote_relation.field.attname: OuterRef("pk")},
        )
        return self.annotate(vote=Subquery(votes.values("value")))


class QuestionQuerySet(EntryQuerySet):
    def newest(self):
        return self.order_by("-created_at", "-pk")

    def best(self):
        return self.order_by("-rating", "-created_at", "-pk")

    def by_tag(self, tag):
        return self.filter(tags=tag).best()

    def for_cards(self):
        answers = Answer.objects.filter(question_id=OuterRef("pk")).order_by()
        counts = answers.values("question_id").annotate(total=Count("pk")).values("total")
        return (
            self.select_related("author__profile")
            .prefetch_related("tags")
            .annotate(answer_count=Coalesce(Subquery(counts), Value(0)))
        )


class Question(AuthoredEntry):
    title = models.CharField("заголовок", max_length=160)
    tags = models.ManyToManyField(Tag, related_name="questions", verbose_name="теги", blank=True)

    objects = QuestionQuerySet.as_manager()

    class Meta:
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"
        indexes = [
            models.Index(fields=["-created_at", "-id"], name="question_new_idx"),
            models.Index(fields=["-rating", "-created_at", "-id"], name="question_hot_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("question", args=[self.pk])


class AnswerQuerySet(EntryQuerySet):
    def for_question(self, question):
        return self.filter(question=question).select_related("author__profile").order_by(
            "-rating", "-created_at", "-pk",
        )


    def page_for(self, answer, per_page):
        precedes = (
            Q(rating__gt=answer.rating)
            | Q(rating=answer.rating, created_at__gt=answer.created_at)
            | Q(rating=answer.rating, created_at=answer.created_at, pk__gt=answer.pk)
        )
        return self.filter(question=answer.question).filter(precedes).count() // per_page + 1


class Answer(AuthoredEntry):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers", verbose_name="вопрос")
    is_correct = models.BooleanField("правильный ответ", default=False)

    objects = AnswerQuerySet.as_manager()

    class Meta:
        verbose_name = "ответ"
        verbose_name_plural = "ответы"
        indexes = [
            models.Index(fields=["question", "-rating", "-created_at", "-id"], name="answer_question_rank_idx"),
            models.Index(fields=["-created_at"], name="answer_created_idx"),
        ]
        constraints = [
            models.UniqueConstraint(fields=["question"], condition=models.Q(is_correct=True), name="one_correct_answer"),
        ]

    def __str__(self):
        return self.text[:80]


class VoteValue(models.IntegerChoices):
    DOWN = -1, "дизлайк"
    UP = 1, "лайк"


class Vote(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="пользователь")
    value = models.SmallIntegerField("оценка", choices=VoteValue.choices)

    class Meta:
        abstract = True

    def __str__(self):
        return self.get_value_display()


class QuestionLike(Vote):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="votes", verbose_name="вопрос")

    class Meta:
        verbose_name = "голос за вопрос"
        verbose_name_plural = "голоса за вопросы"
        constraints = [
            models.UniqueConstraint(fields=["question", "author"], name="unique_question_vote"),
            models.CheckConstraint(condition=models.Q(value__in=VoteValue.values), name="valid_question_vote"),
        ]


class AnswerLike(Vote):
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name="votes", verbose_name="ответ")

    class Meta:
        verbose_name = "голос за ответ"
        verbose_name_plural = "голоса за ответы"
        constraints = [
            models.UniqueConstraint(fields=["answer", "author"], name="unique_answer_vote"),
            models.CheckConstraint(condition=models.Q(value__in=VoteValue.values), name="valid_answer_vote"),
        ]
