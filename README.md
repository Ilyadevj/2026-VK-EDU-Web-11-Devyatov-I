# Разбор

Учебный сервис вопросов и ответов о веб-разработке.

## Запуск в Docker

```bash
cp .env.example .env.docker
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
```

Откройте http://localhost/. Админка доступна по адресу http://localhost/admin/.
В `.env.docker` задайте собственные `SECRET_KEY`, `POSTGRES_PASSWORD`, `CENTRIFUGO_HTTP_API_KEY` и `CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY` перед первым запуском.
Nginx проксирует запросы к двум WSGI-воркерам Gunicorn. Статика доступна по `/static/`, пользовательские файлы — по `/uploads/`. PostgreSQL, собранная статика и загрузки хранятся в отдельных volumes.

## Локальный запуск

Требуется Python 3.12 или новее. Используйте сервисы из Compose или укажите свои адреса в `.env.local`.

```bash
cp .env.docker .env.local
# В .env.local укажите DEBUG=1 и SITE_URL=http://localhost:8000
docker compose up -d db redis centrifugo maildev
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Запустите `celery -A application worker --loglevel=INFO --concurrency=2` и
`celery -A application beat --loglevel=INFO` в двух отдельных терминалах с
активированным окружением. Используйте в обоих файлах параметры действующей базы
и одинаковые ключи Centrifugo. Django Debug Toolbar доступен при `DEBUG=1`.

## Уведомления и поиск

- Откройте один вопрос в двух окнах. После публикации ответа первая страница
  ответов обновится через WebSocket. На следующих страницах появится уведомление.
- Письма от приложения можно прочитать в [MailDev](http://localhost:1080/).
- Поиск ищет слова и их префиксы в заголовках и тексте. Подсказки появляются
  после короткой паузы при вводе.
- Celery Beat каждые пять минут обновляет два блока боковой колонки. Redis
  использует отдельные базы для кэша, очереди, расписания и результатов.

## WSGI и нагрузочная проверка

[Тестовый документ Nginx](http://localhost/sample.html), [тот же файл напрямую через Gunicorn](http://localhost:8000/sample.html).

У независимого WSGI-приложения на порту 8081 можно проверить GET и POST,
включая повторяющиеся поля:

```bash
curl -fsS 'http://localhost:8081/?name=one&name=two'
curl -fsS --data 'answer=42&empty=' 'http://localhost:8081/?source=demo'
```

Команда `./benchmarks/run-ab.sh` выполняет пять измерений. Для запуска нужны
`ab` и `curl`. [Результаты и расчёты](benchmarks/README.md).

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
| Поиск | `/search/?q=django` |
| Вопросы по тегу | `/tag/<тег>/` |
| Вопрос и ответы | `/question/<id>/` |
| Задать вопрос | `/ask/` |
| Вход | `/login/` |
| Выход | `/logout/` (POST) |
| Регистрация | `/signup/` |
| Профиль | `/profile/` |
| Администрирование | `/admin/` |

Формы публикации и профиля доступны после входа. За одну карточку можно проголосовать один раз: повторное нажатие снимает голос, противоположная кнопка меняет его. Автор вопроса может выбрать один правильный ответ.
