# Learn It

Веб-платформа для продажи и прохождения онлайн-курсов.

## Запуск

Нужен **Docker Desktop**.

```bash
docker compose up --build
```

| URL | Назначение |
|-----|------------|
| http://localhost:5173 | Frontend |
| http://localhost:8000/docs | API Swagger |
| http://localhost:8000/health | Healthcheck |

### Учётные записи

| login | password | role  |
|-------|----------|-------|
| admin | admin123 | admin |
| demo  | demo123  | user  |

## Возможности

- Главная с каруселью курсов
- Каталог, карточка курса, преподаватели
- Регистрация и вход
- Корзина и имитация оплаты
- Личный кабинет, избранное, прохождение курса, PDF-сертификаты
- Админ-панель: пользователи, категории, курсы и их структура, преподаватели, курсы на главной, заказы, отзывы

## Тесты

Файлы тестов лежат в `backend/tests`.

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest tests/ -v
```

Оценка покрытия пакета `app`:

```bash
python -m pip install coverage
python -m coverage run --branch --source=app -m pytest tests
python -m coverage report --precision=1
```
