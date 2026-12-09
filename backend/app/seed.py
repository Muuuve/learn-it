"""Seed users and a rich demo catalog. Safe to run multiple times."""

from decimal import Decimal

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    Category,
    Course,
    Lesson,
    Material,
    MaterialType,
    Module,
    Teacher,
    User,
    UserRole,
)
from app.services.tests import make_test, q


def _ensure_user(db, *, login: str, password: str, first_name: str, last_name: str, role: UserRole) -> User:
    user = db.scalar(select(User).where(User.login == login))
    if user:
        return user
    user = User(
        login=login,
        password_hash=hash_password(password),
        first_name=first_name,
        last_name=last_name,
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def _ensure_category(db, name: str, slug: str) -> Category:
    category = db.scalar(select(Category).where(Category.slug == slug))
    if category:
        return category
    category = Category(name=name, slug=slug)
    db.add(category)
    db.flush()
    return category


def _ensure_teacher(db, *, name: str, bio: str, experience_years: int) -> Teacher:
    teacher = db.scalar(select(Teacher).where(Teacher.name == name))
    if teacher:
        if not teacher.bio:
            teacher.bio = bio
        if teacher.experience_years == 0:
            teacher.experience_years = experience_years
        return teacher
    teacher = Teacher(name=name, bio=bio, experience_years=experience_years)
    db.add(teacher)
    db.flush()
    return teacher


def _build_course_structure(db, course: Course, modules_data: list[dict]) -> None:
    """Fill modules/lessons/materials only when the course has no structure yet.

    Rebuilding on every seed would delete lessons/materials and cascade-wipe
    lesson_progress / material_progress while certificates (by course_id) stay.
    """
    existing = db.scalar(select(Module.id).where(Module.course_id == course.id).limit(1))
    if existing is not None:
        return

    for module_data in modules_data:
        module = Module(
            course_id=course.id,
            title=module_data["title"],
            order_index=module_data["order_index"],
        )
        db.add(module)
        db.flush()
        for lesson_data in module_data["lessons"]:
            lesson = Lesson(
                module_id=module.id,
                title=lesson_data["title"],
                duration_min=lesson_data["duration_min"],
                order_index=lesson_data["order_index"],
                is_free_preview=lesson_data.get("is_free_preview", False),
            )
            db.add(lesson)
            db.flush()
            for material in lesson_data["materials"]:
                db.add(
                    Material(
                        lesson_id=lesson.id,
                        type=material["type"],
                        content=material.get("content"),
                        order_index=material["order_index"],
                    )
                )


def _ensure_course(
    db,
    *,
    title: str,
    description: str,
    category: Category,
    teacher: Teacher,
    price: Decimal,
    duration_weeks: int,
    popularity: int,
    rating_avg: Decimal,
    modules_data: list[dict],
) -> Course:
    course = db.scalar(select(Course).where(Course.title == title))
    if course is None:
        course = Course(
            title=title,
            description=description,
            category_id=category.id,
            teacher_id=teacher.id,
            price=price,
            duration_weeks=duration_weeks,
            popularity=popularity,
            rating_avg=rating_avg,
            is_published=True,
        )
        db.add(course)
        db.flush()
    else:
        course.description = description
        course.category_id = category.id
        course.teacher_id = teacher.id
        course.price = price
        course.duration_weeks = duration_weeks
        course.popularity = popularity
        course.rating_avg = rating_avg
        course.is_published = True

    _build_course_structure(db, course, modules_data)
    return course


def seed() -> None:
    db = SessionLocal()
    try:
        _ensure_user(
            db,
            login="admin",
            password="admin123",
            first_name="Admin",
            last_name="LearnIt",
            role=UserRole.ADMIN,
        )
        _ensure_user(
            db,
            login="demo",
            password="demo123",
            first_name="Demo",
            last_name="User",
            role=UserRole.USER,
        )

        cat_programming = _ensure_category(db, "Программирование", "programming")
        cat_design = _ensure_category(db, "Дизайн", "design")
        cat_analytics = _ensure_category(db, "Аналитика", "analytics")
        cat_exams = _ensure_category(db, "Подготовка к экзаменам", "exams")
        cat_self = _ensure_category(db, "Саморазвитие", "self-development")

        anna = _ensure_teacher(
            db,
            name="Анна Смирнова",
            bio="Преподаватель Python и веб-разработки. 7 лет в IT-образовании, автор практических интенсивов.",
            experience_years=7,
        )
        ilya = _ensure_teacher(
            db,
            name="Илья Ковалёв",
            bio="Full-stack разработчик. Специализируется на HTML, CSS, JavaScript и современных фреймворках.",
            experience_years=9,
        )
        maria = _ensure_teacher(
            db,
            name="Мария Орлова",
            bio="Дизайнер и иллюстратор. Работала с брендами и образовательными платформами, ведёт курсы по Adobe.",
            experience_years=6,
        )
        denis = _ensure_teacher(
            db,
            name="Денис Волков",
            bio="Аналитик данных. Помогает новичкам освоить Excel, SQL и базовую визуализацию данных.",
            experience_years=8,
        )
        elena = _ensure_teacher(
            db,
            name="Елена Панова",
            bio="Репетитор по информатике, готовит к ЕГЭ и олимпиадам. Акцент на понятных разборах задач.",
            experience_years=11,
        )
        roman = _ensure_teacher(
            db,
            name="Роман Белов",
            bio="Коуч по продуктивности. Ведёт короткие курсы по тайм-менеджменту и личной эффективности.",
            experience_years=5,
        )

        _ensure_course(
            db,
            title="Python с нуля",
            description="Базовый курс по Python для начинающих: синтаксис, типы данных, функции, работа с файлами и мини-проекты.",
            category=cat_programming,
            teacher=anna,
            price=Decimal("1499.00"),
            duration_weeks=8,
            popularity=42,
            rating_avg=Decimal("4.80"),
            modules_data=[
                {
                    "title": "Введение в Python",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Как устроен курс",
                            "duration_min": 12,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Добро пожаловать на курс «Python с нуля».\n\n"
                                        "Вы узнаете основы языка, напишете первые скрипты и соберёте небольшие проекты.\n"
                                        "Рекомендуем заниматься 3–4 раза в неделю по 30–40 минут."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Установка и первая программа",
                            "duration_min": 18,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Установите Python 3.12+ и редактор кода.\n\n"
                                        "Первая программа:\nprint('Hello, Learn It!')\n\n"
                                        "Сохраните файл как hello.py и запустите его в терминале."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Какая команда выводит текст в консоль?",
                                            [("a", "echo"), ("b", "print"), ("c", "write")],
                                            "b",
                                        ),
                                        q(
                                            "2",
                                            "С какого символа начинается комментарий в Python?",
                                            [("a", "//"), ("b", "<!--"), ("c", "#")],
                                            "c",
                                        ),
                                    ),
                                },
                            ],
                        },
                    ],
                },
                {
                    "title": "Основы языка",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Переменные и типы данных",
                            "duration_min": 22,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Основные типы: int, float, str, bool, list, dict.\n\n"
                                        "Пример:\nage = 20\nname = 'Анна'\nis_student = True\nscores = [5, 4, 5]"
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Условия и циклы",
                            "duration_min": 25,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "if / elif / else и циклы for / while.\n\n"
                                        "for i in range(5):\n    print(i)\n\n"
                                        "Практическое задание: выведите все чётные числа от 1 до 20."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Функции",
                            "duration_min": 20,
                            "order_index": 3,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Функции помогают переиспользовать код.\n\n"
                                        "def greet(name):\n    return f'Привет, {name}!'\n\n"
                                        "print(greet('Learn It'))"
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Что возвращает функция без return?",
                                            [("a", "0"), ("b", "None"), ("c", "False")],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        },
                    ],
                },
                {
                    "title": "Практика",
                    "order_index": 3,
                    "lessons": [
                        {
                            "title": "Мини-проект: список задач",
                            "duration_min": 30,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Сделайте консольный to-do:\n"
                                        "1. Добавление задачи\n2. Просмотр списка\n3. Удаление задачи\n\n"
                                        "Храните задачи в списке строк."
                                    ),
                                }
                            ],
                        }
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Основы веб-разработки",
            description="HTML, CSS и JavaScript с нуля: вёрстка страниц, адаптив и интерактивность.",
            category=cat_programming,
            teacher=ilya,
            price=Decimal("990.00"),
            duration_weeks=6,
            popularity=37,
            rating_avg=Decimal("4.60"),
            modules_data=[
                {
                    "title": "HTML",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Структура HTML-документа",
                            "duration_min": 15,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Базовый каркас страницы: <!DOCTYPE html>, html, head, body.\n"
                                        "Теги заголовков, абзацев, ссылок и изображений."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Семантика и формы",
                            "duration_min": 20,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Используйте header, main, section, footer.\n"
                                        "Формы: input, button, label, textarea."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "CSS",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Селекторы и каскад",
                            "duration_min": 18,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Классы, вложенность, специфичность.\n"
                                        "Подключайте стили через <link> или отдельный файл styles.css."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Flexbox и адаптив",
                            "duration_min": 24,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "display: flex помогает выстраивать блоки в ряд.\n"
                                        "media queries подстраивают макет под ширину экрана."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Какое свойство включает flex-контейнер?",
                                            [("a", "position"), ("b", "display"), ("c", "float")],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        },
                    ],
                },
                {
                    "title": "JavaScript",
                    "order_index": 3,
                    "lessons": [
                        {
                            "title": "DOM и события",
                            "duration_min": 26,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "document.querySelector, addEventListener, изменение текста и классов.\n"
                                        "Сделайте кнопку, которая меняет цвет блока."
                                    ),
                                }
                            ],
                        }
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Основы Adobe Illustrator",
            description="Бесплатный вводный курс: интерфейс, перо, фигуры, работа с цветом и простые иллюстрации.",
            category=cat_design,
            teacher=maria,
            price=Decimal("0.00"),
            duration_weeks=4,
            popularity=28,
            rating_avg=Decimal("4.70"),
            modules_data=[
                {
                    "title": "Старт в Illustrator",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Интерфейс и артборды",
                            "duration_min": 14,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Панели Tools, Layers, Properties.\n"
                                        "Создайте документ A4 и сохраните рабочее пространство."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Фигуры и заливка",
                            "duration_min": 20,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Rectangle, Ellipse, Polygon.\n"
                                        "Fill, Stroke, Transparency. Соберите простую иконку из фигур."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "Перо и кривые",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Pen Tool на практике",
                            "duration_min": 25,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Опорные точки и направляющие.\n"
                                        "Упражнение: обведите контур простой иллюстрации."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Pen Tool нужен для:",
                                            [
                                                ("a", "растровых кистей"),
                                                ("b", "векторных контуров"),
                                                ("c", "видео"),
                                            ],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        }
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Анализ данных",
            description="Сбор, очистка и визуализация данных: таблицы, SQL-запросы и понятные отчёты.",
            category=cat_analytics,
            teacher=denis,
            price=Decimal("3999.00"),
            duration_weeks=8,
            popularity=33,
            rating_avg=Decimal("4.50"),
            modules_data=[
                {
                    "title": "Данные и таблицы",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Типы данных и качество",
                            "duration_min": 16,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Числовые, категориальные и временные признаки.\n"
                                        "Пропуски, дубликаты и выбросы — как их замечать."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Excel / Google Sheets для аналитика",
                            "duration_min": 22,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Сводные таблицы, фильтры, VLOOKUP/XLOOKUP.\n"
                                        "Соберите отчёт по продажам за месяц."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "SQL",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "SELECT, WHERE, JOIN",
                            "duration_min": 28,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "SELECT name, price FROM courses WHERE price > 0;\n"
                                        "JOIN связывает таблицы пользователей и заказов."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Какая команда выбирает строки?",
                                            [("a", "INSERT"), ("b", "SELECT"), ("c", "UPDATE")],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        },
                        {
                            "title": "Агрегации и GROUP BY",
                            "duration_min": 24,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "COUNT, SUM, AVG и группировка.\n"
                                        "Пример: средний чек по категориям курсов."
                                    ),
                                }
                            ],
                        },
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Курс для подготовки к ЕГЭ по информатике",
            description="Систематическая подготовка к ЕГЭ: алгоритмы, логика, программирование и разбор типовых заданий.",
            category=cat_exams,
            teacher=elena,
            price=Decimal("6490.00"),
            duration_weeks=12,
            popularity=55,
            rating_avg=Decimal("4.90"),
            modules_data=[
                {
                    "title": "Логика и системы счисления",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Булева алгебра",
                            "duration_min": 20,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Конъюнкция, дизъюнкция, отрицание, импликация.\n"
                                        "Таблицы истинности и упрощение выражений."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Системы счисления",
                            "duration_min": 18,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Перевод между 2, 8, 10 и 16 системами.\n"
                                        "Разберите 5 типовых задач ЕГЭ."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "Алгоритмы",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Исполнители и блок-схемы",
                            "duration_min": 22,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Линейные, ветвящиеся и циклические алгоритмы.\n"
                                        "Практикум: напишите алгоритм поиска максимума."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Что делает цикл while?",
                                            [
                                                ("a", "повторяет действия по условию"),
                                                ("b", "объявляет переменную"),
                                                ("c", "завершает программу"),
                                            ],
                                            "a",
                                        ),
                                    ),
                                },
                            ],
                        },
                        {
                            "title": "Программирование задач ЕГЭ",
                            "duration_min": 35,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Разбор заданий 24–27.\n"
                                        "Пишите решения на Python и проверяйте на тестах."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "Пробники",
                    "order_index": 3,
                    "lessons": [
                        {
                            "title": "Пробный вариант №1",
                            "duration_min": 90,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 1,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Чему равно 101101₂ в десятичной системе?",
                                            [("a", "45"), ("b", "53"), ("c", "61")],
                                            "a",
                                        ),
                                        q(
                                            "2",
                                            "Упростите (¬A ∧ B) ∨ (A ∧ B)",
                                            [("a", "A"), ("b", "B"), ("c", "A ∨ B")],
                                            "b",
                                        ),
                                        q(
                                            "3",
                                            "Какой оператор проверяет чётность числа n?",
                                            [
                                                ("a", "n % 2 == 0"),
                                                ("b", "n / 2 == 0"),
                                                ("c", "n // 2"),
                                            ],
                                            "a",
                                        ),
                                    ),
                                }
                            ],
                        }
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Личная эффективность и тайм-менеджмент",
            description="Бесплатный курс о привычках, планировании недели и фокусе без выгорания.",
            category=cat_self,
            teacher=roman,
            price=Decimal("0.00"),
            duration_weeks=3,
            popularity=21,
            rating_avg=Decimal("4.40"),
            modules_data=[
                {
                    "title": "Основы фокуса",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Матрица приоритетов",
                            "duration_min": 12,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Срочно/важно: как отличать шум от реальных приоритетов.\n"
                                        "Составьте список задач на завтра и разложите по квадрантам."
                                    ),
                                }
                            ],
                        },
                        {
                            "title": "Планирование недели",
                            "duration_min": 15,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Три главных результата недели, буферы и отдых.\n"
                                        "Шаблон: цели → блоки времени → ретроспектива."
                                    ),
                                }
                            ],
                        },
                    ],
                },
                {
                    "title": "Привычки",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Система маленьких шагов",
                            "duration_min": 14,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Привычка = триггер + действие + награда.\n"
                                        "Выберите одну привычку на 14 дней и отслеживайте её."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Что важнее для устойчивой привычки?",
                                            [
                                                ("a", "идеальный план на год"),
                                                ("b", "регулярность маленького действия"),
                                                ("c", "мотивационные цитаты"),
                                            ],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        }
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="Figma для начинающих",
            description="Интерфейсы и прототипы в Figma: компоненты, автолейаут, передача в разработку.",
            category=cat_design,
            teacher=maria,
            price=Decimal("2490.00"),
            duration_weeks=5,
            popularity=30,
            rating_avg=Decimal("4.65"),
            modules_data=[
                {
                    "title": "Интерфейс Figma",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Фреймы и слои",
                            "duration_min": 16,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Frames vs Groups, Constraints, страница и компоненты.\n"
                                        "Соберите каркас лендинга из 3 секций."
                                    ),
                                }
                            ],
                        }
                    ],
                },
                {
                    "title": "Компоненты",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Кнопки и карточки",
                            "duration_min": 22,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Variants, Auto Layout, стили текста и цвета.\n"
                                        "Сделайте кнопку Primary/Secondary и карточку курса."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Auto Layout нужен для:",
                                            [
                                                ("a", "анимации видео"),
                                                ("b", "адаптивной компоновки элементов"),
                                                ("c", "экспорта в PDF только"),
                                            ],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        },
                        {
                            "title": "Прототип кликабельного экрана",
                            "duration_min": 20,
                            "order_index": 2,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "Prototype connections, overlays, smart animate.\n"
                                        "Свяжите каталог → карточку курса → корзину."
                                    ),
                                }
                            ],
                        },
                    ],
                },
            ],
        )

        _ensure_course(
            db,
            title="SQL для аналитиков",
            description="Практический SQL: выборки, соединения, оконные функции и отчёты для бизнеса.",
            category=cat_analytics,
            teacher=denis,
            price=Decimal("2990.00"),
            duration_weeks=6,
            popularity=26,
            rating_avg=Decimal("4.55"),
            modules_data=[
                {
                    "title": "Базовые запросы",
                    "order_index": 1,
                    "lessons": [
                        {
                            "title": "Фильтрация и сортировка",
                            "duration_min": 18,
                            "order_index": 1,
                            "is_free_preview": True,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "WHERE, ORDER BY, LIMIT.\n"
                                        "Задача: найдите 10 самых дорогих курсов."
                                    ),
                                }
                            ],
                        }
                    ],
                },
                {
                    "title": "Продвинутый уровень",
                    "order_index": 2,
                    "lessons": [
                        {
                            "title": "Оконные функции",
                            "duration_min": 30,
                            "order_index": 1,
                            "materials": [
                                {
                                    "type": MaterialType.TEXT,
                                    "order_index": 1,
                                    "content": (
                                        "ROW_NUMBER, RANK, SUM() OVER().\n"
                                        "Посчитайте накопительную выручку по дням."
                                    ),
                                },
                                {
                                    "type": MaterialType.TEST,
                                    "order_index": 2,
                                    "content": make_test(
                                        q(
                                            "1",
                                            "Оконная функция отличается от GROUP BY тем, что:",
                                            [
                                                ("a", "удаляет строки"),
                                                ("b", "сохраняет детализацию строк"),
                                                ("c", "работает только с текстом"),
                                            ],
                                            "b",
                                        ),
                                    ),
                                },
                            ],
                        }
                    ],
                },
            ],
        )

        has_featured = db.scalar(select(Course.id).where(Course.featured_on_home.is_(True)).limit(1))
        if has_featured is None:
            top_courses = list(
                db.scalars(
                    select(Course)
                    .where(Course.is_published.is_(True))
                    .order_by(Course.popularity.desc(), Course.id.asc())
                    .limit(5)
                ).all()
            )
            for index, course in enumerate(top_courses):
                course.featured_on_home = True
                course.home_order = index

        db.commit()
        teachers_count = len(db.scalars(select(Teacher)).all())
        courses_count = len(db.scalars(select(Course)).all())
        print(
            "Seed completed: admin/admin123, demo/demo123, "
            f"teachers={teachers_count}, courses={courses_count}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
