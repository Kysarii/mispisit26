# Разработка

Стек: Python 3.13, Django 5.2.18, psycopg 3.2.12, PostgreSQL 17.11, Django Templates и Bootstrap 5.3.8. Команды ниже выполняются в PowerShell из корня репозитория.

## Локальный запуск

Нужны Python 3.13 и Docker. Установите зависимости:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

По умолчанию порт базы не опубликован. На время локальной разработки добавьте файл `compose.dev.yaml`:

```yaml
services:
  db:
    ports:
      - "127.0.0.1:5432:5432"
```

Затем запустите базу и приложение:

```powershell
docker compose -f docker-compose.yml -f compose.dev.yaml up -d db
$env:DATABASE_URL = 'postgresql://app:app@127.0.0.1:5432/app'
$env:DJANGO_DEBUG = 'true'
$env:DJANGO_SECRET_KEY = 'local-development-only-change-before-sharing'
.\.venv\Scripts\python.exe manage.py migrate --fake-initial
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Откройте http://localhost:8000. Если контейнер `app` уже использует порт `8000`, сначала выполните `docker compose stop app`. При занятом порте `5432` замените его в локальном файле и `DATABASE_URL`. Локальные настройки не добавляйте в коммит.

## Сборка Docker-образа

```powershell
docker build --platform linux/amd64 -t kysarii/mispisit26:0.0.7 .
docker compose up -d
docker compose exec app python manage.py check
```

Образ содержит приложение и локальные файлы Bootstrap, подключение к CDN не нужно. `docker-entrypoint.py` запускает миграции перед сервером. Для ручной публикации владельцем проекта:

```powershell
docker buildx build --platform linux/amd64 -t kysarii/mispisit26:0.0.7 --push .
```

Опубликованные теги `0.0.1`–`0.0.6` не перезаписывают. Сохраняйте имя Compose-проекта, сервисы `backup`/`restore` и том `dbdata`.

## Структура проекта

| Путь | Назначение |
|---|---|
| `config/` | Настройки Django и корневые маршруты |
| `news/models.py`, `news/migrations/` | Схема и миграции базы |
| `news/forms.py`, `news/storage.py`, `news/views.py`, `news/urls.py` | Проверка ввода, доступ к данным, обработчики и маршруты |
| `templates/`, `news/templates/`, `news/static/` | Общий шаблон, страницы, стили и Bootstrap |
| `docker-compose.yml`, `Dockerfile`, `docker-entrypoint.py` | Запуск, сборка и автоматическое применение миграций |
| `docs/`, `docs/images/` | Документация и скриншоты приложения |
| `backup/` | Локальные резервные копии; исключены из Git и Docker-образа |

## Правила изменений

Создавайте отдельную ветку от актуальной `main`: `feature/category-filter`, `fix/category-filter` или `docs/user-guide`. Версия лабораторной работы готовится в `lab7`; после слияния эту ветку сохраняют. Коммит кратко описывает результат, например `Добавлен фильтр публикаций по категории`.

Ошибки и предложения оформляются в [GitHub Issues](https://github.com/Kysarii/mispisit26/issues): версия, шаги, ожидаемый и фактический результат; для функции — пользователь, цель, критерии готовности и оценка объёма. Pull Request направляйте в `main`, связывайте с задачей, указывайте изменения и выполненные проверки. Для интерфейса прикладывайте скриншот и обновляйте руководство.

Схему базы меняйте только новой миграцией (`python manage.py makemigrations news`); существующие миграции не редактируйте. После изменения выполните `python manage.py check` и [ручной сценарий](testing.md) на отдельной чистой базе. В этом задании новые автотесты и CI не добавляются. При смене версии согласованно обновляйте главную страницу, подвал, Compose, README и CHANGELOG. Не добавляйте пароли, `.env`, виртуальное окружение и копии базы в Git.

MIT разрешает использовать и изменять код при сохранении уведомления об авторстве; текст находится в [LICENSE](../LICENSE). Bootstrap поставляется со своей [лицензией MIT](../news/static/news/vendor/bootstrap/LICENSE), её сохраняют вместе с библиотекой.
