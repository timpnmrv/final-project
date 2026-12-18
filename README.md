# Бронирование переговорок

Администратор добавляет переговорки и отмечает оборудование. Сотрудник выбирает комнату и свободное время, создаёт бронь и подтверждает её в течение 15 минут. Без подтверждения бронь отменяется.

## Запуск

Нужен Docker Compose. При первом запуске скопируйте `.env.example` в `.env` и задайте в нём свой `POSTGRES_PASSWORD`. Для тестов оставьте `CALENDAR_BASE_URL=http://calendar:9000`.

```bash
docker compose up -d --build --wait
docker compose ps
```

Миграции выполняются до запуска API. Сервис доступен по адресу [http://localhost:8000/docs](http://localhost:8000/docs). Для остановки выполните `docker compose down`.

## Пример

1. В `POST /api/v1/auth/token` войдите как `admin`. Учебные логины и пароли есть в [USERS](tests/acceptance/conftest.py). Вставьте значение `access_token` в Authorize.
2. Создайте комнату через `POST /api/v1/resources` с телом `{"name":"Алтай","capacity":6}`. Запомните её `id`.
3. В `POST /api/v1/resources/{resource_id}/equipment` укажите этот номер и `{"kind":"board"}`. Комната появится в `GET /api/v1/equipment/board/resources`. Также можно искать проектор (`projector`) и видеосвязь (`video`).
4. Войдите как `alice` и замените токен в Authorize. Для `POST /api/v1/bookings` укажите номер комнаты, начало и конец будущей встречи в рабочий день с часовым поясом. В `Idempotency-Key` передайте UUID. При повторной отправке того же запроса оставьте ключ прежним.
5. Подтвердите бронь через `POST /api/v1/bookings/{booking_id}/confirm`.

## Тесты

При запущенных контейнерах в отдельном терминале из корня проекта выполните команды для Python 3.11 или 3.12.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-starter.txt
python -m pytest tests/acceptance -q
python -m pytest tests/test_service.py -q
```

[Контракт API](openapi.yaml) · [Принятые решения](DECISIONS.md)
