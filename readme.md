# TeamFinder

Учебное Django-приложение для поиска команды и публикации проектов. Реализован вариант 1: избранное и фильтрация пользователей. Данные хранятся в PostgreSQL; база запускается через Docker Compose и сохраняется в Docker volume.

## Запуск локально

Нужны Python 3.10 или новее, Docker и Docker Compose. Выполните команды в корне проекта:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env_example .env
```

В `.env` задайте собственный `DJANGO_SECRET_KEY` и пароль PostgreSQL. В `ALLOWED_HOSTS` перечислите разрешённые адреса через запятую. Значение `TASK_VERSION=1` выбирает шаблоны варианта 1; порт базы по умолчанию — 5436. Если порт занят, измените его в `.env` и в левой части проброса портов в `docker-compose.yml`.

```bash
docker compose up -d
python manage.py migrate
python manage.py loaddata demo
python manage.py runserver
```

Команду `loaddata demo` выполняйте только для первоначальной загрузки в новую пустую базу. При первом запуске PostgreSQL может подготовиться не сразу; если миграции сообщили об отсутствии соединения, повторите их через несколько секунд. Сайт доступен по адресу http://127.0.0.1:8000/.

## Проверка

В демонстрационных данных два пользователя, у каждого есть проекты:

- `anna@example.test`, пароль `TestTeamfinder2026!`;
- `boris@example.test`, пароль `TestTeamfinder2026!`.

Эти аккаунты и значения из `.env_example` предназначены только для локальной проверки. Чтобы создать администратора, выполните `python manage.py createsuperuser` и откройте `/admin/`.

Автоматические проверки запускаются командой `python manage.py test core --keepdb`. Параметр `--keepdb` сохраняет отдельную тестовую базу после проверки. Для работы приложения используются `core`, настройки `team_finder`, шаблоны `templates_var1` и статика в `static`. Дополнительные шаблоны стартового набора оставлены для других вариантов задания.
