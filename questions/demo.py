from datetime import datetime, timedelta, timezone

TAGS = ("django", "python", "postgresql", "javascript", "css", "docker", "git", "nginx")
MEMBERS = ("maria.dev", "alex.codes", "nikita_sql")
TITLES = (
    "Как убрать N+1 запросов в Django?",
    "Стоит ли добавлять индекс к полю даты в PostgreSQL?",
    "Как выровнять карточки разной высоты на CSS Grid?",
)
TEXTS = (
    "Вывожу ленту вопросов с авторами и тегами. Число запросов растёт вместе с количеством карточек. Где лучше применить select_related, а где prefetch_related?",
    "Сортирую записи по дате публикации и разбиваю на страницы. Хочу понять, какой индекс поможет при сортировке и фильтрации одновременно.",
    "В сетке по три карточки в строке. Описания разной длины, из-за чего ссылки внизу оказываются на разных уровнях.",
)
START = datetime(2026, 9, 14, 12, 30, tzinfo=timezone.utc)
QUESTIONS = [
    dict(id=pk, title=TITLES[i], text=TEXTS[i], author_name=MEMBERS[i],
         tags=TAGS[i * 2:i * 2 + 2], rating=(12, 8, 3)[i],
         vote=(1, 0, -1)[i], answer_count=(6, 4, 2)[i],
         created_at=START - timedelta(hours=i), avatar_variant=i)
    for i, pk in enumerate((35, 34, 33))
]
ANSWERS = [
    dict(id=1, text="Для автора используйте select_related: связь включится в основной запрос. Для тегов подойдёт prefetch_related: Django загрузит теги отдельным запросом для всей страницы.",
         author_name=MEMBERS[1], created_at=START, rating=9, vote=1, is_correct=True, avatar_variant=1),
    dict(id=2, text="Проверьте страницу через Django Debug Toolbar. Сравните число запросов с одной и двадцатью карточками.", author_name=MEMBERS[2],
         created_at=START, rating=4, vote=0, is_correct=False, avatar_variant=2),
]

DEMO_IDS = (35, *range(88, 35, -1), *range(34, 0, -1))
DEMO_QUESTIONS = [
    {
        **QUESTIONS[index % len(QUESTIONS)],
        "id": pk,
        "title": (
            QUESTIONS[index % len(QUESTIONS)]["title"] if index < len(QUESTIONS)
            else f'{QUESTIONS[index % len(QUESTIONS)]["title"]} Опыт проекта {pk}'
        ),
        "rating": (12, 8, 3)[index % 3] + index % 5,
        "answer_count": 42,
        "created_at": START - timedelta(hours=index),
        "tags": (
            QUESTIONS[index % len(QUESTIONS)]["tags"] if index < 3
            else (TAGS[index % len(TAGS)], TAGS[(index + 2) % len(TAGS)])
        ),
    }
    for index, pk in enumerate(DEMO_IDS)
]


def answers_for(question):
    return [
        {
            **ANSWERS[index % len(ANSWERS)],
            "id": index + 1,
            "created_at": question["created_at"] + timedelta(minutes=index + 1),
            "is_correct": index == 0,
        }
        for index in range(question["answer_count"])
    ]
