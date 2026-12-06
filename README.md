# Разбор

Учебный сервис вопросов и ответов о веб-разработке.

## Локальный запуск

Требуется Python 3.12 или новее.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py runserver
```

| Страница | Адрес |
| --- | --- |
| Новые вопросы | [`/`](http://localhost:8000/) |
| Лучшие вопросы | [`/hot/`](http://localhost:8000/hot/) |
| Вопросы по тегу | [`/tag/django/`](http://localhost:8000/tag/django/) |
| Вопрос и ответы | [`/question/35/`](http://localhost:8000/question/35/) |
| Задать вопрос | [`/ask/`](http://localhost:8000/ask/) |
| Вход | [`/login/`](http://localhost:8000/login/) |
| Регистрация | [`/signup/`](http://localhost:8000/signup/) |
| Профиль | [`/profile/`](http://localhost:8000/profile/) |

Для просмотра ошибок добавьте `?example=error` к адресам входа, регистрации или профиля.
Макеты используют демонстрационные данные и локальные файлы Bootstrap 5.3.8.

## Запуск в Docker

```bash
docker compose up --build
```

Откройте http://localhost:8000/. Загружаемые файлы хранятся в отдельном volume `media`.
