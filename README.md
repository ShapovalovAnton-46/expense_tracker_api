# Expense Tracker API

RESTful API для обліку витрат на Python + FastAPI. Дані зберігаються лише в оперативній пам'яті процесу, без бази даних. Після перезапуску сервера всі дані очищуються.

## 1. Встановлення та запуск (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Якщо PowerShell блокує `Activate.ps1`, активація середовища не потрібна: використовуйте команди через `.venv\Scripts\python.exe`, як у прикладі вище.

Сервер: http://127.0.0.1:8000  
Swagger UI: http://127.0.0.1:8000/docs

## 2. Модель даних

- **User:** `id`, `name`
- **Category:** `id`, `name`
- **Record:** `id`, `user_id`, `category_id`, `created_at` (ISO-8601, UTC), `amount` (decimal)

Ідентифікатори генеруються автоматично. Сума має бути додатною. Створення Record перевіряє існування User та Category. Видалення користувача або категорії також видаляє пов'язані записи, щоб не залишати некоректних посилань.

## 3. REST API

| Метод | Маршрут | Успішна відповідь |
|---|---|---|
| GET | `/users` | 200, список користувачів |
| GET | `/user/{user_id}` | 200, користувач |
| POST | `/user` | 201, створений користувач |
| DELETE | `/user/{user_id}` | 204 |
| GET | `/category` | 200, список категорій |
| POST | `/category` | 201, створена категорія |
| DELETE | `/category/{category_id}` | 204 |
| POST | `/record` | 201, створений запис |
| GET | `/record/{record_id}` | 200, запис |
| DELETE | `/record/{record_id}` | 204 |
| GET | `/record?user_id=X&category_id=Y` | 200, відфільтровані записи |

Для `GET /record` обов'язково потрібно передати `user_id`, `category_id` або обидва параметри. Якщо обидва відсутні, повертається HTTP 400 з JSON:
```json
{
  "error": "invalid_request",
  "message": "At least one query parameter ('user_id' or 'category_id') is required for filtration"
}
```

Для цієї помилки API повертає саме вказаний у завданні JSON на верхньому рівні. Некоректні типи та значення полів проходять стандартну валідацію FastAPI (422).

## 4. Bruno

У папці `bruno_collection/` знаходиться OpenCollection у YAML-форматі:
- `opencollection.yml` — метадані колекції;
- `environments/local.yml` — локальний `baseUrl`;
- `environments/production.yml` — приклад змінної для віддаленого сервера;
- окремі YAML-файли запитів із перевірками статус-кодів.

Відкрийте Bruno → Open Collection → виберіть папку `bruno_collection`. Оберіть середовище `local` і запускайте запити. Для віддаленого сервера змініть `baseUrl` у production environment.

Запити створення User та Category записують отримані ID у змінні Bruno, а наступні запити використовують їх. Запускайте сценарій послідовно від створення сутностей до створення запису.

## 5. Автоматичні тести

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Тести перевіряють основні маршрути, фільтрацію, обов'язкову помилку 400, відсутні сутності та валідацію зв'язків.
