# cipher-service

HTTP-сервис вскрытия классических шифров: обёртка FastAPI над библиотекой
[cipher-cracker](https://github.com/DReiK45/cipher-cracker). Тот же
криптоанализ (Цезарь, Виженер, подстановка), но теперь как REST API
с историей вскрытий в SQLite и статистикой.

## Эндпоинты

| Метод | Путь        | Что делает |
|-------|-------------|------------|
| GET   | /health     | проверка живости |
| POST  | /encrypt    | зашифровать текст (Цезарь / Виженер / подстановка) |
| POST  | /break      | вскрыть шифр без ключа (cipher=auto или явно) |
| GET   | /history    | последние вскрытия из базы |
| GET   | /stats      | агрегаты: количество, средняя уверенность, время |

Интерактивная документация - /docs (Swagger UI), сгенерирована автоматически.

## Запуск

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

или в Docker:

```bash
docker compose up --build
```

База по умолчанию - `./cipher.db` (в Docker - `/data/cipher.db`,
том сохраняется между перезапусками).

## Пример

```bash
curl -s -X POST localhost:8000/encrypt \
  -H "Content-Type: application/json" \
  -d '{"text": "El cafe de la manana...", "cipher": "caesar", "key": "7", "lang": "es"}'

curl -s -X POST localhost:8000/break \
  -H "Content-Type: application/json" \
  -d '{"text": "ls jhml kl sh thuhuh aplul..."}'
```

Ответ /break - отчёт вскрытия: шифр, язык, ключ, уверенность (в процентах),
расшифрованный текст и время обработки в миллисекундах.

## Защита и лимиты

- Если задать переменную окружения `CRYPTO_API_KEY`, то /break принимает
  только запросы с заголовком `X-API-Key` (см. `.env.example`).
- Текст длиннее 20000 символов отклоняется на валидации - это спасает
  от DoS дорогими вскрытиями.

## Архитектура

- `app/main.py` - эндпоинты FastAPI, зависимость check_api_key
- `app/schemas.py` - Pydantic-модели запросов/ответов
- `app/db.py` - SQLite (stdlib sqlite3, без ORM): история и агрегаты
- `tests/` - 10 тестов на TestClient: roundtrip шифр→вскрытие, история,
  статистика, валидация, лимиты, ключ API

Зависимость crypto-lab ставится прямо с GitHub (`git+https://...`),
никаких приватных реестров и ключей.
