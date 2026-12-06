# Разбор

Учебный сервис вопросов и ответов о веб-разработке.

## Запуск в Docker

```bash
cp .env.example .env.docker
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
```

Откройте http://localhost:8000/. Админка доступна по адресу http://localhost:8000/admin/.
В `.env.docker` задайте собственные `SECRET_KEY` и `POSTGRES_PASSWORD` перед первым запуском.
Данные PostgreSQL и пользовательские файлы хранятся в отдельных volumes.

## Локальный запуск

Требуется Python 3.12 или новее. Используйте PostgreSQL из Compose или укажите адрес своей базы в `.env.local`.

```bash
cp .env.example .env.local
cp .env.local .env.docker
docker compose up -d db
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Порт базы на хосте — 55432. Если PostgreSQL уже создан, используйте в обоих файлах параметры действующей базы.
Django Debug Toolbar доступен при `DEBUG=1`.

## Демонстрационные данные

```bash
python manage.py fill_db 10001
# Или через Docker
docker compose exec web python manage.py fill_db 10001
```

Каждый запуск добавляет `ratio` пользователей и тегов, `ratio × 10` вопросов,
`ratio × 100` ответов и `ratio × 200` голосов. Для быстрой проверки используйте
`fill_db 2`. Это минимальное значение из-за ограничения уникальности голосов.

## Страницы

| Страница | Адрес |
| --- | --- |
| Новые вопросы | `/` |
| Лучшие вопросы | `/hot/` |
| Вопросы по тегу | `/tag/<тег>/` |
| Вопрос и ответы | `/question/<id>/` |
| Задать вопрос | `/ask/` |
| Вход | `/login/` |
| Выход | `/logout/` (POST) |
| Регистрация | `/signup/` |
| Профиль | `/profile/` |
| Администрирование | `/admin/` |

Формы публикации и профиля доступны после входа. За одну карточку можно проголосовать один раз: повторное нажатие снимает голос, противоположная кнопка меняет его. Автор вопроса может выбрать один правильный ответ.
