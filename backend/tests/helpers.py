from contextlib import contextmanager
from decimal import Decimal

from app.core.deps import get_db
from app.core.security import hash_password
from app.main import app as fastapi_app
from app.models import (
    Course,
    Enrollment,
    Lesson,
    LessonProgress,
    Material,
    MaterialType,
    Module,
    User,
    UserRole,
)
from app.services.tests import make_test, q


@contextmanager
def db_session():
    generator = fastapi_app.dependency_overrides[get_db]()
    db = next(generator)
    try:
        yield db
    finally:
        try:
            next(generator)
        except StopIteration:
            pass


def register(client, login, password="secret12", first_name="Иван", last_name="Иванов"):
    return client.post(
        "/api/auth/register",
        json={
            "login": login,
            "password": password,
            "first_name": first_name,
            "last_name": last_name,
        },
    )


def auth_header(client, login, password="secret12"):
    token = client.post("/api/auth/login", json={"login": login, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def add_user(db, login, password="secret12", role=UserRole.USER, is_active=True):
    user = User(
        login=login,
        password_hash=hash_password(password),
        first_name="Иван",
        last_name="Иванов",
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def add_course(
    db,
    *,
    title="Курс",
    price="1000.00",
    published=True,
    featured=False,
    home_order=0,
    lessons=None,
):
    course = Course(
        title=title,
        description="Описание",
        price=Decimal(price),
        duration_weeks=4,
        is_published=published,
        featured_on_home=featured,
        home_order=home_order,
    )
    db.add(course)
    db.flush()
    created_lessons = []
    if lessons:
        module = Module(course_id=course.id, title="Модуль", order_index=1)
        db.add(module)
        db.flush()
        for index, lesson_data in enumerate(lessons, start=1):
            lesson = Lesson(
                module_id=module.id,
                title=lesson_data.get("title", f"Урок {index}"),
                duration_min=10,
                order_index=index,
                is_free_preview=lesson_data.get("is_free_preview", False),
            )
            db.add(lesson)
            db.flush()
            materials = []
            for material_index, material_data in enumerate(lesson_data.get("materials", []), start=1):
                material = Material(
                    lesson_id=lesson.id,
                    type=material_data["type"],
                    content=material_data.get("content"),
                    order_index=material_index,
                )
                db.add(material)
                db.flush()
                materials.append(material)
            created_lessons.append({"lesson": lesson, "materials": materials})
    db.commit()
    db.refresh(course)
    return course, created_lessons


def enroll(db, user_id, course_id):
    db.add(Enrollment(user_id=user_id, course_id=course_id))
    db.commit()


def complete_lessons(db, user_id, lesson_ids):
    for lesson_id in lesson_ids:
        db.add(LessonProgress(user_id=user_id, lesson_id=lesson_id))
    db.commit()


def sample_test(correct=("a", "c")):
    return make_test(
        q("q1", "Вопрос 1", [("a", "да"), ("b", "нет")], correct[0]),
        q("q2", "Вопрос 2", [("c", "да"), ("d", "нет")], correct[1]),
    )


TEXT = MaterialType.TEXT
TEST = MaterialType.TEST
