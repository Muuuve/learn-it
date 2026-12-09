from decimal import Decimal
from pathlib import Path

from app.core.config import get_settings
from app.models import (
    CartItem,
    Category,
    Certificate,
    Course,
    Enrollment,
    Favorite,
    LessonProgress,
    MaterialProgress,
    Order,
    OrderItem,
    OrderStatus,
    Payment,
    Review,
    User,
    UserRole,
)
from tests.helpers import (
    TEXT,
    TEST,
    add_course,
    add_user,
    auth_header,
    complete_lessons,
    db_session,
    enroll,
    register,
    sample_test,
)


def _value(item):
    return item.value if hasattr(item, "value") else item


def test_i1_add_published_course_to_cart(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        course, _lessons = add_course(db, price="1000.00")
        course_id = course.id
        user_id = db.query(User).filter(User.login == "student").one().id
    created = client.post("/api/cart", headers=headers, json={"course_id": course_id})
    assert created.status_code == 201
    listed = client.get("/api/cart", headers=headers)
    assert listed.status_code == 200
    assert any(item["course"]["id"] == course_id for item in listed.json())
    with db_session() as db:
        assert db.query(CartItem).filter(CartItem.user_id == user_id, CartItem.course_id == course_id).count() == 1


def test_i2_cart_rejects_duplicate(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        course, _lessons = add_course(db)
        course_id = course.id
        user_id = db.query(User).filter(User.login == "student").one().id
    assert client.post("/api/cart", headers=headers, json={"course_id": course_id}).status_code == 201
    again = client.post("/api/cart", headers=headers, json={"course_id": course_id})
    assert again.status_code == 409
    with db_session() as db:
        assert db.query(CartItem).filter(CartItem.user_id == user_id, CartItem.course_id == course_id).count() == 1


def test_i3_enrolled_course_cannot_be_added_to_cart(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, _lessons = add_course(db)
        enroll(db, user.id, course.id)
        course_id = course.id
        user_id = user.id
    response = client.post("/api/cart", headers=headers, json={"course_id": course_id})
    assert response.status_code == 400
    with db_session() as db:
        assert db.query(CartItem).filter(CartItem.user_id == user_id, CartItem.course_id == course_id).count() == 0


def test_i4_order_and_mock_pay_create_enrollment(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        course, _lessons = add_course(db, price="1000.00")
        course_id = course.id
        user_id = db.query(User).filter(User.login == "student").one().id
    assert client.post("/api/cart", headers=headers, json={"course_id": course_id}).status_code == 201
    order = client.post("/api/orders", headers=headers)
    assert order.status_code == 201
    paid = client.post(f"/api/orders/{order.json()['id']}/pay", headers=headers)
    assert paid.status_code == 200
    with db_session() as db:
        stored = db.get(Order, order.json()["id"])
        assert _value(stored.status) == "paid"
        assert Decimal(stored.total) == Decimal("1000.00")
        payment = db.query(Payment).filter(Payment.order_id == stored.id).one()
        assert Decimal(payment.amount) == Decimal("1000.00")
        assert _value(payment.status) == "mock_success"
        assert db.query(CartItem).filter(CartItem.user_id == user_id).count() == 0
        assert db.query(Enrollment).filter(Enrollment.user_id == user_id, Enrollment.course_id == course_id).count() == 1
    mine = client.get("/api/my/courses", headers=headers)
    assert mine.status_code == 200
    assert any(item["id"] == course_id for item in mine.json())


def test_i5_empty_cart_does_not_create_order(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user_id = db.query(User).filter(User.login == "student").one().id
        before = db.query(Order).filter(Order.user_id == user_id).count()
    response = client.post("/api/orders", headers=headers)
    assert response.status_code == 400
    with db_session() as db:
        assert db.query(Order).filter(Order.user_id == user_id).count() == before


def test_i6_text_and_test_update_progress(client):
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
                        {"type": TEST, "content": sample_test()},
                    ]
                }
            ],
        )
        enroll(db, user.id, course.id)
        course_id = course.id
        lesson_id = lessons[0]["lesson"].id
        text_id = lessons[0]["materials"][0].id
        test_id = lessons[0]["materials"][1].id
        user_id = user.id
    start = client.get(f"/api/courses/{course_id}/progress", headers=headers)
    assert Decimal(str(start.json()["percent"])) == Decimal("0")
    assert client.post(f"/api/materials/{text_id}/complete", headers=headers).status_code == 200
    submitted = client.post(
        f"/api/materials/{test_id}/submit-test",
        headers=headers,
        json={"answers": {"q1": "a", "q2": "c"}},
    )
    assert submitted.status_code == 200
    body = submitted.json()
    assert body["passed"] is True
    assert body["score"] == 2
    assert body["total"] == 2
    finished = client.post(f"/api/lessons/{lesson_id}/complete", headers=headers)
    assert finished.status_code == 200
    progress = client.get(f"/api/courses/{course_id}/progress", headers=headers).json()
    assert Decimal(str(progress["percent"])) > 0
    assert progress["completed_lessons"] == 1
    with db_session() as db:
        assert db.query(MaterialProgress).filter(MaterialProgress.user_id == user_id, MaterialProgress.material_id == text_id).count() == 1
        assert db.query(MaterialProgress).filter(MaterialProgress.user_id == user_id, MaterialProgress.material_id == test_id).count() == 1
        assert db.query(LessonProgress).filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id).count() == 1


def test_i7_lesson_complete_waits_for_test(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEST, "content": sample_test()}]}])
        enroll(db, user.id, course.id)
        lesson_id = lessons[0]["lesson"].id
        user_id = user.id
    response = client.post(f"/api/lessons/{lesson_id}/complete", headers=headers)
    assert response.status_code == 400
    with db_session() as db:
        assert db.query(LessonProgress).filter(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id).count() == 0


def test_i8_certificate_refused_below_100(client):
    register(client, "student")
    headers = auth_header(client, "student")
    root = Path(get_settings().certificates_root)
    before = set(root.glob("*.pdf"))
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
        user_id = user.id
    progress = client.get(f"/api/courses/{course_id}/progress", headers=headers)
    assert Decimal(str(progress.json()["percent"])) == Decimal("50")
    response = client.post(f"/api/courses/{course_id}/certificate", headers=headers)
    assert response.status_code == 400
    with db_session() as db:
        assert db.query(Certificate).filter(Certificate.user_id == user_id, Certificate.course_id == course_id).count() == 0
    assert set(root.glob("*.pdf")) == before


def test_i9_certificate_pdf_at_full_progress(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEXT, "content": "а"}]}])
        enroll(db, user.id, course.id)
        complete_lessons(db, user.id, [lessons[0]["lesson"].id])
        course_id = course.id
        user_id = user.id
    progress = client.get(f"/api/courses/{course_id}/progress", headers=headers)
    assert Decimal(str(progress.json()["percent"])) == Decimal("100")
    issued = client.post(f"/api/courses/{course_id}/certificate", headers=headers)
    assert issued.status_code == 200
    certificate_id = issued.json()["id"]
    with db_session() as db:
        stored = db.get(Certificate, certificate_id)
        assert stored.user_id == user_id
        assert stored.course_id == course_id
        file_path = Path(get_settings().certificates_root) / stored.file_path
        assert file_path.is_file()
    download = client.get(f"/api/certificates/{certificate_id}/download", headers=headers)
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/pdf")
    assert download.content.startswith(b"%PDF")


def test_i10_review_updates_course_rating(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, _lessons = add_course(db, lessons=[{"materials": [{"type": TEXT, "content": "а"}]}])
        enroll(db, user.id, course.id)
        course_id = course.id
    created = client.post(
        f"/api/courses/{course_id}/reviews",
        headers=headers,
        json={"rating": 5, "text": "Полезный курс"},
    )
    assert created.status_code == 201
    with db_session() as db:
        review = db.query(Review).filter(Review.course_id == course_id).one()
        assert review.rating == 5
        assert Decimal(db.get(Course, course_id).rating_avg) > 0
    deleted = client.delete(f"/api/courses/{course_id}/reviews/me", headers=headers)
    assert deleted.status_code == 204
    with db_session() as db:
        assert db.query(Review).filter(Review.course_id == course_id).count() == 0
        assert Decimal(db.get(Course, course_id).rating_avg) == Decimal("0")


def test_i11_favorites_follow_enrollment(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        open_course, _lessons = add_course(db, title="Открытый")
        owned_course, _owned = add_course(db, title="Купленный")
        enroll(db, user.id, owned_course.id)
        open_id = open_course.id
        owned_id = owned_course.id
        user_id = user.id
    added = client.post(f"/api/favorites/{open_id}", headers=headers)
    assert added.status_code == 201
    listed = client.get("/api/favorites", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == open_id for item in listed.json())
    removed = client.delete(f"/api/favorites/{open_id}", headers=headers)
    assert removed.status_code == 204
    after = client.get("/api/favorites", headers=headers)
    assert all(item["id"] != open_id for item in after.json())
    denied = client.post(f"/api/favorites/{owned_id}", headers=headers)
    assert denied.status_code == 400
    with db_session() as db:
        assert db.query(Favorite).filter(Favorite.user_id == user_id, Favorite.course_id == owned_id).count() == 0


def test_i12_home_lists_featured_courses_by_order(client):
    with db_session() as db:
        course_a, _a = add_course(db, title="A", featured=True, home_order=1)
        course_b, _b = add_course(db, title="B", featured=True, home_order=0)
        course_c, _c = add_course(db, title="C", featured=False)
        ids = (course_a.id, course_b.id, course_c.id)
    response = client.get("/api/courses/home")
    assert response.status_code == 200
    listed = [item["id"] for item in response.json()]
    assert listed[:2] == [ids[1], ids[0]]
    assert ids[2] not in listed


def test_i13_admin_publishes_and_features_course(client):
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db, published=False, featured=False)
        course_id = course.id
    headers = auth_header(client, "admin", "admin123")
    public = client.get("/api/courses").json()
    home = client.get("/api/courses/home").json()
    assert all(item["id"] != course_id for item in public)
    assert all(item["id"] != course_id for item in home)
    published = client.patch(f"/api/admin/courses/{course_id}", headers=headers, json={"is_published": True})
    assert published.status_code == 200
    public = client.get("/api/courses").json()
    home = client.get("/api/courses/home").json()
    assert any(item["id"] == course_id for item in public)
    assert all(item["id"] != course_id for item in home)
    featured = client.patch(
        f"/api/admin/courses/{course_id}/home",
        headers=headers,
        json={"featured_on_home": True, "home_order": 0},
    )
    assert featured.status_code == 200
    public = client.get("/api/courses").json()
    home = client.get("/api/courses/home").json()
    assert any(item["id"] == course_id for item in public)
    assert any(item["id"] == course_id for item in home)
    with db_session() as db:
        stored = db.get(Course, course_id)
        assert stored.is_published is True
        assert stored.featured_on_home is True


def test_i14_admin_structure_is_visible_to_student(client):
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db)
        course_id = course.id
    admin = auth_header(client, "admin", "admin123")
    module = client.post(
        f"/api/admin/courses/{course_id}/modules",
        headers=admin,
        json={"title": "Модуль 1", "order_index": 1},
    )
    assert module.status_code == 201
    lesson = client.post(
        f"/api/admin/modules/{module.json()['id']}/lessons",
        headers=admin,
        json={"title": "Урок 1", "order_index": 1},
    )
    assert lesson.status_code == 201
    material = client.post(
        f"/api/admin/lessons/{lesson.json()['id']}/materials",
        headers=admin,
        data={"type": "text", "content": "Абзац", "order_index": "1"},
    )
    assert material.status_code == 201
    register(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        enroll(db, user.id, course_id)
    student = auth_header(client, "student")
    learn = client.get(f"/api/courses/{course_id}/learn", headers=student)
    assert learn.status_code == 200
    raw = learn.text
    assert "Модуль 1" in raw
    assert "Урок 1" in raw
    assert "Абзац" in raw


def test_i15_role_and_block_change_access(client):
    register(client, "student")
    login = client.post("/api/auth/login", json={"login": "student", "password": "secret12"})
    token = login.json()["access_token"]
    student = {"Authorization": f"Bearer {token}"}
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        user = db.query(User).filter(User.login == "student").one()
        user_id = user.id
    admin = auth_header(client, "admin", "admin123")
    role = client.patch(f"/api/admin/users/{user_id}/role", headers=admin, params={"role": "admin"})
    assert role.status_code == 200
    listed = client.get("/api/admin/users", headers=student)
    assert listed.status_code == 200
    blocked = client.patch(
        f"/api/admin/users/{user_id}/active",
        headers=admin,
        params={"is_active": False},
    )
    assert blocked.status_code == 200
    denied = client.post("/api/auth/login", json={"login": "student", "password": "secret12"})
    assert denied.status_code == 403
    me = client.get("/api/auth/me", headers=student)
    assert me.status_code == 403
    with db_session() as db:
        stored = db.get(User, user_id)
        assert _value(stored.role) == "admin"
        assert stored.is_active is False


def test_i16_duplicate_category_slug(client):
    with db_session() as db:
        add_user(db, "admin", "admin123", role=UserRole.ADMIN)
    headers = auth_header(client, "admin", "admin123")
    body = {"name": "Языки", "slug": "lang"}
    first = client.post("/api/admin/categories", headers=headers, json=body)
    assert first.status_code == 201
    failure = None
    try:
        second = client.post("/api/admin/categories", headers=headers, json=body)
    except Exception as exc:
        second = None
        failure = exc
    with db_session() as db:
        stored = db.query(Category).filter(Category.slug == "lang").count()
    assert failure is None, (
        f"Повтор slug вернул необработанное исключение {type(failure).__name__}. Ожидался HTTP 409."
    )
    assert second.status_code == 409
    assert stored == 1


def test_i17_cannot_delete_purchased_course(client):
    with db_session() as db:
        admin = add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        course, _lessons = add_course(db, title="Купленный курс", price="100.00")
        order = Order(user_id=admin.id, total=Decimal("100.00"), status=OrderStatus.PAID)
        db.add(order)
        db.flush()
        db.add(OrderItem(order_id=order.id, course_id=course.id, price=Decimal("100.00")))
        db.commit()
        course_id = course.id
        order_id = order.id
    headers = auth_header(client, "admin", "admin123")
    response = client.delete(f"/api/admin/courses/{course_id}", headers=headers)
    with db_session() as db:
        course_left = db.get(Course, course_id) is not None
        item = db.query(OrderItem).filter(OrderItem.order_id == order_id).one()
        item_course_id = item.course_id
    assert response.status_code == 409, (
        f"Удаление купленного курса вернуло {response.status_code}. "
        f"Курс на месте: {course_left}. course_id в заказе: {item_course_id}."
    )
    assert course_left
    assert item_course_id == course_id
