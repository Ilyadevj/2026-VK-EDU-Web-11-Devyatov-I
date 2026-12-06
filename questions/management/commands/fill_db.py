from datetime import timedelta
from itertools import islice
from random import Random
from uuid import uuid4

from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from faker import Faker

from core.models import Profile
from questions.models import Answer, AnswerLike, Question, QuestionLike, Tag

BATCH_SIZE = 2000
TOPICS = ("Django", "PostgreSQL", "JavaScript", "CSS Grid", "Docker", "Gunicorn", "Nginx", "Git")
SUBJECTS = (
    "Как проверить настройки {topic} в учебном проекте?",
    "Как ускорить запросы в проекте с {topic}?",
    "Почему возникает ошибка после обновления {topic}?",
    "Как отладить обработку запросов при работе с {topic}?",
    "Как настроить окружение для работы с {topic}?",
)
QUESTION_TEXT = (
    "Локально всё запускается, но в контейнере получаю ошибку. Где проверить конфигурацию?",
    "Собрал минимальный пример и пробую понять, как устроена эта часть приложения.",
    "Проблема проявляется при нескольких одновременных запросах. Как её диагностировать?",
    "На небольшой выборке всё работает. Как проверить производительность на большом объёме данных?",
)
ANSWER_TEXT = (
    "Начните с журнала приложения. Сравните конфигурацию в рабочем и тестовом окружениях.",
    "Повторите шаги на минимальном примере и включите вывод диагностических сообщений.",
    "Проверьте параметры подключения и сравните результат до и после изменения настройки.",
    "Сначала измерьте время запроса. Для PostgreSQL можно дополнительно посмотреть план выполнения.",
)


def bulk_insert(model, objects):
    iterator = iter(objects)
    while batch := list(islice(iterator, BATCH_SIZE)):
        model.objects.bulk_create(batch, batch_size=BATCH_SIZE)
        yield from batch


def vote_value(index, slot):
    return -1 if (index + slot) % 4 == 0 else 1


class Command(BaseCommand):
    help = "Добавить ratio пользователей и тегов, ratio×10 вопросов, ratio×100 ответов и ratio×200 голосов."

    def add_arguments(self, parser):
        parser.add_argument("ratio", type=int)

    @transaction.atomic
    def handle(self, *args, **options):
        ratio = options["ratio"]
        if ratio < 2:
            raise CommandError("Укажите ratio не меньше 2: одному пользователю доступно только 110 уникальных голосов.")

        rng = Random()
        fake = Faker("ru_RU")
        key = uuid4().hex[:12]
        base_time = timezone.now() - timedelta(minutes=10)
        users = list(bulk_insert(User, (
            User(username=f"demo-{key}-{i}", email=f"demo-{key}-{i}@example.test",
                 password=make_password(None), date_joined=base_time - timedelta(days=120))
            for i in range(ratio)
        )))
        for _ in bulk_insert(Profile, (Profile(user=user, nick=fake.name()[:80]) for user in users)):
            pass
        tags = list(bulk_insert(Tag, (
            Tag(name=f"{TOPICS[i % len(TOPICS)].lower().replace(' ', '-')}-{key}-{i}")
            for i in range(ratio)
        )))
        self.stdout.write(f"Пользователи и теги: по {ratio}")

        question_slots = min(10, ratio)
        question_total = ratio * 10
        answer_total = ratio * 100
        extra_answer_votes = ratio * 200 - question_total * question_slots - answer_total
        questions = list(bulk_insert(Question, (
            Question(
                author_id=users[i % ratio].pk,
                title=SUBJECTS[i % len(SUBJECTS)].format(topic=TOPICS[(i // len(SUBJECTS)) % len(TOPICS)]),
                text=rng.choice(QUESTION_TEXT) + "\n\nПример окружения: " + rng.choice(("Ubuntu, Python 3.12", "macOS, Docker", "Debian, PostgreSQL 16")),
                created_at=base_time - timedelta(minutes=rng.randrange(90 * 24 * 60)),
                rating=sum(vote_value(i, slot) for slot in range(question_slots)),
            )
            for i in range(question_total)
        )))
        through = Question.tags.through
        for _ in bulk_insert(through, (
            through(question_id=question.pk, tag_id=tags[(i + slot) % ratio].pk)
            for i, question in enumerate(questions)
            for slot in range(min(3, ratio))
        )):
            pass
        for _ in bulk_insert(QuestionLike, (
            QuestionLike(question_id=question.pk, author_id=users[(i + slot) % ratio].pk, value=vote_value(i, slot))
            for i, question in enumerate(questions)
            for slot in range(question_slots)
        )):
            pass
        self.stdout.write(f"Вопросы: {question_total}")

        def answer_rows():
            for i in range(answer_total):
                parent = questions[i % question_total]
                slots = 1 + (i < extra_answer_votes)
                yield Answer(
                    question_id=parent.pk,
                    author_id=users[(i + 1) % ratio].pk,
                    text=rng.choice(ANSWER_TEXT),
                    created_at=parent.created_at + timedelta(minutes=rng.randrange(1, 10)),
                    is_correct=i < question_total and i % 4 == 0,
                    rating=sum(vote_value(i, slot) for slot in range(slots)),
                )

        for _ in bulk_insert(AnswerLike, (
            AnswerLike(answer_id=answer.pk, author_id=users[(i + slot) % ratio].pk, value=vote_value(i, slot))
            for i, answer in enumerate(bulk_insert(Answer, answer_rows()))
            for slot in range(1 + (i < extra_answer_votes))
        )):
            pass
        self.stdout.write(self.style.SUCCESS(f"Ответы: {answer_total}, голоса: {ratio * 200}"))
