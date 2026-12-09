"""API-проверки аттестационных сценариев А1–А13 из отчёта верификации.

Страницы браузера (шапка, DOM, карусель) этими тестами не открываются:
проверяются те ответы сети и записи в базе, которые отчёт называет явно.
"""

from decimal import Decimal

from app.models import Review, User, UserRole
from app.services.tests import make_test, q
from tests.helpers import TEXT, TEST, add_course, add_user, auth_header, complete_lessons, db_session, enroll, register

PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x00\x03\x00\x01\x00\x05\xfe\xd4\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_a1_register_login_and_profile(client):
    created = client.post(
        "/api/auth/register",
        json={
            "login": "newstudent",
            "password": "secret12",
            "first_name": "Анна",
            "last_name": "Смирнова",
        },
    )
    assert created.status_code == 201
    token = client.post("/api/auth/login", json={"login": "newstudent", "password": "secret12"}).json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["login"] == "newstudent"
    assert me.json()["first_name"] == "Анна"


def test_a2_catalog_and_free_preview_without_token(client):
    with db_session() as db:
        course, lessons = add_course(
            db,
            title="Открытый курс",
            lessons=[
                {
                    "title": "Бесплатный урок",
                    "is_free_preview": True,
                    "materials": [{"type": TEXT, "content": "Текст бесплатного урока"}],
                },
                {
                    "title": "Платный урок",
                    "is_free_preview": False,
                    "materials": [{"type": TEXT, "content": "Скрытый текст"}],
                },
            ],
        )
        course_id = course.id
    catalog = client.get("/api/courses")
    assert catalog.status_code == 200
    assert any(item["title"] == "Открытый курс" for item in catalog.json())
    detail = client.get(f"/api/courses/{course_id}").json()
    by_title = {lesson["title"]: lesson for module in detail["modules"] for lesson in module["lessons"]}
    assert by_title["Бесплатный урок"]["materials"][0]["content"] == "Текст бесплатного урока"
    assert by_title["Платный урок"]["materials"] == []
    assert "Скрытый текст" not in client.get(f"/api/courses/{course_id}").text
    assert lessons


def test_a3_purchase_puts_course_into_my_learning(client):
    register(client, "demo", "demo123", first_name="Иван", last_name="Иванов")
    headers = auth_header(client, "demo", "demo123")
    with db_session() as db:
        course, _lessons = add_course(db, title="Покупаемый курс", price="500.00")
        course_id = course.id
    assert client.post("/api/cart", headers=headers, json={"course_id": course_id}).status_code == 201
    order = client.post("/api/orders", headers=headers)
    paid = client.post(f"/api/orders/{order.json()['id']}/pay", headers=headers)
    assert paid.status_code == 200
    assert paid.json()["status"] == "paid"
    mine = client.get("/api/my/courses", headers=headers)
    assert any(item["id"] == course_id for item in mine.json())


def test_a4_complete_text_test_and_lesson(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(
            db,
            lessons=[
                {
                    "materials": [
                        {"type": TEXT, "content": "абзац"},
                        {"type": TEST, "content": sample_one()},
                    ]
                }
            ],
        )
        enroll(db, user.id, course.id)
        course_id = course.id
        lesson_id = lessons[0]["lesson"].id
        text_id = lessons[0]["materials"][0].id
        test_id = lessons[0]["materials"][1].id
    assert Decimal(str(client.get(f"/api/courses/{course_id}/progress", headers=headers).json()["percent"])) == 0
    assert client.post(f"/api/materials/{text_id}/complete", headers=headers).status_code == 200
    submitted = client.post(
        f"/api/materials/{test_id}/submit-test",
        headers=headers,
        json={"answers": {"q1": "a", "q2": "c"}},
    )
    assert submitted.json()["passed"] is True
    assert client.post(f"/api/lessons/{lesson_id}/complete", headers=headers).status_code == 200
    progress = client.get(f"/api/courses/{course_id}/progress", headers=headers).json()
    assert Decimal(str(progress["percent"])) > 0


def test_a5_wrong_answer_then_correct_answer(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEST, "content": sample_one()}]}])
        enroll(db, user.id, course.id)
        test_id = lessons[0]["materials"][0].id
    wrong = client.post(
        f"/api/materials/{test_id}/submit-test",
        headers=headers,
        json={"answers": {"q1": "b", "q2": "d"}},
    )
    right = client.post(
        f"/api/materials/{test_id}/submit-test",
        headers=headers,
        json={"answers": {"q1": "a", "q2": "c"}},
    )
    assert wrong.json()["passed"] is False
    assert right.json()["passed"] is True


def test_a6_certificate_download(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEXT, "content": "а"}]}])
        enroll(db, user.id, course.id)
        complete_lessons(db, user.id, [lessons[0]["lesson"].id])
        course_id = course.id
    issued = client.post(f"/api/courses/{course_id}/certificate", headers=headers)
    assert issued.status_code == 200
    download = client.get(f"/api/certificates/{issued.json()['id']}/download", headers=headers)
    assert download.headers["content-type"].startswith("application/pdf")
    assert download.content.startswith(b"%PDF")


def test_a7_certificate_refused_before_completion(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(
            db,
            lessons=[
                {"materials": [{"type": TEXT, "content": "а"}]},
                {"materials": [{"type": TEXT, "content": "б"}]},
            ],
        )
        enroll(db, user.id, course.id)
        complete_lessons(db, user.id, [lessons[0]["lesson"].id])
        course_id = course.id
    assert Decimal(str(client.get(f"/api/courses/{course_id}/progress", headers=headers).json()["percent"])) == 50
    response = client.post(f"/api/courses/{course_id}/certificate", headers=headers)
    assert response.status_code == 400


def test_a8_profile_name_update(client):
    register(client, "student", first_name="Иван", last_name="Иванов")
    headers = auth_header(client, "student")
    updated = client.patch(
        "/api/users/me",
        headers=headers,
        json={"first_name": "Мария", "last_name": "Петрова"},
    )
    assert updated.status_code == 200
    assert updated.json()["first_name"] == "Мария"
    assert updated.json()["last_name"] == "Петрова"


def test_a9_profile_password_change(client):
    with db_session() as db:
        add_user(db, "demo", "demo123")
    headers = auth_header(client, "demo", "demo123")
    changed = client.post(
        "/api/users/me/change-password",
        headers=headers,
        json={"old_password": "demo123", "new_password": "secret12", "new_password_confirm": "secret12"},
    )
    assert changed.status_code == 204
    assert client.post("/api/auth/login", json={"login": "demo", "password": "secret12"}).status_code == 200
    assert client.post("/api/auth/login", json={"login": "demo", "password": "demo123"}).status_code == 401


def test_a10_admin_toggles_home_carousel(client):
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db, title="Карусель", published=True, featured=False)
        course_id = course.id
    headers = auth_header(client, "admin", "admin123")
    turned_on = client.patch(
        f"/api/admin/courses/{course_id}/home",
        headers=headers,
        json={"featured_on_home": True, "home_order": 0},
    )
    assert turned_on.status_code == 200
    assert any(item["id"] == course_id for item in client.get("/api/courses/home").json())
    turned_off = client.patch(
        f"/api/admin/courses/{course_id}/home",
        headers=headers,
        json={"featured_on_home": False, "home_order": 0},
    )
    assert turned_off.status_code == 200
    assert all(item["id"] != course_id for item in client.get("/api/courses/home").json())


def test_a11_admin_test_material_hides_answer_key(client):
    content = make_test(q("q1", "Сколько будет два плюс два?", [("a", "4"), ("b", "5")], "a"))
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db)
        course_id = course.id
    admin = auth_header(client, "admin", "admin123")
    module = client.post(
        f"/api/admin/courses/{course_id}/modules",
        headers=admin,
        json={"title": "Модуль А", "order_index": 1},
    )
    lesson = client.post(
        f"/api/admin/modules/{module.json()['id']}/lessons",
        headers=admin,
        json={"title": "Урок А", "order_index": 1},
    )
    material = client.post(
        f"/api/admin/lessons/{lesson.json()['id']}/materials",
        headers=admin,
        data={"type": "test", "content": content, "order_index": "1"},
    )
    assert module.status_code == 201
    assert lesson.status_code == 201
    assert material.status_code == 201
    register(client, "student")
    with db_session() as db:
        enroll(db, db.query(User).filter(User.login == "student").one().id, course_id)
    learn = client.get(f"/api/courses/{course_id}/learn", headers=auth_header(client, "student"))
    assert learn.status_code == 200
    assert "q1" in learn.text
    assert "correct_option_id" not in learn.text
    assert "Модуль А" in learn.text
    assert "Урок А" in learn.text


def test_a12_student_creates_and_deletes_review(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, _lessons = add_course(db)
        enroll(db, user.id, course.id)
        course_id = course.id
    created = client.post(
        f"/api/courses/{course_id}/reviews",
        headers=headers,
        json={"rating": 5, "text": "Хороший курс"},
    )
    assert created.status_code == 201
    listed = client.get(f"/api/courses/{course_id}/reviews")
    assert any(item["text"] == "Хороший курс" and item["rating"] == 5 for item in listed.json())
    assert client.delete(f"/api/courses/{course_id}/reviews/me", headers=headers).status_code == 204
    after = client.get(f"/api/courses/{course_id}/reviews")
    assert all(item["text"] != "Хороший курс" for item in after.json())
    with db_session() as db:
        assert db.query(Review).filter(Review.course_id == course_id).count() == 0


def test_a13_uploaded_images_are_served(client):
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db, title="С обложкой")
        course_id = course.id
    headers = auth_header(client, "admin", "admin123")
    teacher = client.post(
        "/api/admin/teachers",
        headers=headers,
        json={"name": "Преподаватель", "bio": "Био", "experience_years": 3},
    )
    assert teacher.status_code == 201
    photo = client.post(
        f"/api/admin/teachers/{teacher.json()['id']}/photo",
        headers=headers,
        files={"file": ("photo.png", PNG, "image/png")},
    )
    cover = client.post(
        f"/api/admin/courses/{course_id}/cover",
        headers=headers,
        files={"file": ("cover.png", PNG, "image/png")},
    )
    assert photo.status_code == 200
    assert cover.status_code == 200
    linked = client.patch(
        f"/api/admin/courses/{course_id}",
        headers=headers,
        json={"teacher_id": teacher.json()["id"]},
    )
    assert linked.status_code == 200
    photo_url = "/media/" + photo.json()["photo_path"]
    cover_url = "/media/" + cover.json()["cover_path"]
    photo_file = client.get(photo_url)
    cover_file = client.get(cover_url)
    assert photo_file.status_code == 200
    assert cover_file.status_code == 200
    assert photo_file.headers["content-type"].startswith("image/png")
    assert cover_file.headers["content-type"].startswith("image/png")
    catalog = client.get("/api/courses").json()
    listed = next(item for item in catalog if item["id"] == course_id)
    assert listed["cover_path"]
    assert cover_url.endswith(listed["cover_path"])


def sample_one():
    return make_test(
        q("q1", "Вопрос 1", [("a", "да"), ("b", "нет")], "a"),
        q("q2", "Вопрос 2", [("c", "да"), ("d", "нет")], "c"),
    )
