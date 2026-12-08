# РоадТрип — backend

FastAPI + SQLite. При первом запуске создаёт базу и заполняет её демо-местами (21 точка, 10 городов/регионов).

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Swagger (можно тыкать прямо в браузере): http://localhost:8000/docs
- Проверка: http://localhost:8000/api/health

## Эндпоинты

| Метод | URL | Авторизация | Что делает | Бэклог |
|---|---|---|---|---|
| POST | `/api/auth/register` | нет | регистрация, возвращает токен | B-08 |
| POST | `/api/auth/login` | нет | вход, возвращает токен | B-08 |
| GET | `/api/auth/me` | да | текущий пользователь | B-08 |
| GET | `/api/regions` | нет | города/регионы для формы | B-02 |
| GET | `/api/places` | нет | места (фильтры `region`, `category`) | B-04 |
| POST | `/api/routes/build` | нет | построить маршрут по параметрам | B-03, B-05 |
| POST | `/api/routes` | да | сохранить маршрут | B-09, B-10 |
| GET | `/api/routes` | да | мои маршруты | B-10 |
| GET | `/api/routes/{id}` | да | один маршрут | B-10 |
| PUT | `/api/routes/{id}/points` | да | заменить точки (ручное редактирование) | B-14 |
| DELETE | `/api/routes/{id}` | да | удалить маршрут | |

Токен передаётся заголовком `Authorization: Bearer <token>`.

## Пример

```bash
curl -X POST localhost:8000/api/routes/build -H "Content-Type: application/json" \
  -d '{"regions":["Москва","Владимир","Суздаль"],"rest_type":"history","max_points":6}'
```

Виды отдыха (`rest_type`): `history`, `culture`, `nature`, `active`, `relax`.

## Что сейчас заглушка

- Места берутся из локальной базы, а не из OpenTripMap (B-04, ждём ответ по условиям хранения данных, RAID-01).
- Расстояние считается по прямой с поправкой 1.25, а не через OpenRouteService (B-03).
- Алгоритм подбора точек простой: релевантность + ближайший сосед (B-05).
- Экспорт в PDF не реализован (B-12, B-13).

Ключи внешних API в `.env.example`.
