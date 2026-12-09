from jose import jwt

from app.core.security import create_access_token, verify_password
from app.models import Enrollment, Material, Order, OrderStatus, User, UserRole
from tests.helpers import TEST, TEXT, add_course, add_user, auth_header, complete_lessons, db_session, enroll, register, sample_test


def _value(item):
    return item.value if hasattr(item, "value") else item


def test_c1_user_cannot_list_admin_users(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        before = db.query(User).count()
    response = client.get("/api/admin/users", headers=headers)
    assert response.status_code == 403
    assert not isinstance(response.json(), list)
    with db_session() as db:
        assert db.query(User).count() == before


def test_c2_learn_requires_enrollment(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        course, _lessons = add_course(db, lessons=[{"materials": [{"type": TEXT, "content": "секрет"}]}])
        course_id = course.id
    response = client.get(f"/api/courses/{course_id}/learn", headers=headers)
    assert response.status_code == 403
    assert "modules" not in response.json()


def test_c3_other_user_cannot_pay_order(client):
    register(client, "owner")
    register(client, "other")
    owner = auth_header(client, "owner")
    other = auth_header(client, "other")
    with db_session() as db:
        course, _lessons = add_course(db, price="1000.00")
        course_id = course.id
        other_id = db.query(User).filter(User.login == "other").one().id
    assert client.post("/api/cart", headers=owner, json={"course_id": course_id}).status_code == 201
    order = client.post("/api/orders", headers=owner)
    order_id = order.json()["id"]
    response = client.post(f"/api/orders/{order_id}/pay", headers=other)
    assert response.status_code == 404
    with db_session() as db:
        stored = db.get(Order, order_id)
        assert _value(stored.status) == OrderStatus.PENDING.value
        assert db.query(Enrollment).filter(Enrollment.user_id == other_id, Enrollment.course_id == course_id).count() == 0


def test_c4_other_user_cannot_download_certificate(client):
    register(client, "owner")
    register(client, "other")
    owner = auth_header(client, "owner")
    other = auth_header(client, "other")
    with db_session() as db:
        user = db.query(User).filter(User.login == "owner").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEXT, "content": "а"}]}])
        enroll(db, user.id, course.id)
        complete_lessons(db, user.id, [lessons[0]["lesson"].id])
        course_id = course.id
    issued = client.post(f"/api/courses/{course_id}/certificate", headers=owner)
    certificate_id = issued.json()["id"]
    response = client.get(f"/api/certificates/{certificate_id}/download", headers=other)
    assert response.status_code == 404
    assert response.headers.get("content-type", "").split(";")[0] != "application/pdf"
    assert not response.content.startswith(b"%PDF")


def test_c5_learn_hides_correct_option(client):
    register(client, "student")
    headers = auth_header(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEST, "content": sample_test()}]}])
        enroll(db, user.id, course.id)
        course_id = course.id
        material_id = lessons[0]["materials"][0].id
    response = client.get(f"/api/courses/{course_id}/learn", headers=headers)
    assert response.status_code == 200
    assert "correct_option_id" not in response.text
    with db_session() as db:
        assert "correct_option_id" in db.get(Material, material_id).content


def test_c6_password_is_not_returned(client):
    created = register(client, "hashuser")
    assert created.status_code == 201
    assert "password" not in created.json()
    assert "password_hash" not in created.json()
    token = client.post("/api/auth/login", json={"login": "hashuser", "password": "secret12"}).json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert "password" not in me.json()
    assert "password_hash" not in me.json()
    with db_session() as db:
        user = db.query(User).filter(User.login == "hashuser").one()
        assert user.password_hash != "secret12"
        assert verify_password("secret12", user.password_hash) is True


def test_c7_login_injection_does_not_authenticate(client):
    with db_session() as db:
        add_user(db, "demo", "secret12")
        before = db.query(User).count()
    response = client.post("/api/auth/login", json={"login": "' OR '1'='1", "password": "secret12"})
    assert response.status_code == 401
    assert response.status_code != 500
    assert "access_token" not in response.json()
    with db_session() as db:
        assert db.query(User).count() == before


def test_c8_admin_cannot_block_self(client):
    with db_session() as db:
        admin = add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        admin_id = admin.id
    headers = auth_header(client, "admin", "admin123")
    response = client.patch(
        f"/api/admin/users/{admin_id}/active",
        headers=headers,
        params={"is_active": False},
    )
    assert response.status_code == 400
    with db_session() as db:
        assert db.get(User, admin_id).is_active is True
    login = client.post("/api/auth/login", json={"login": "admin", "password": "admin123"})
    assert login.status_code == 200


def test_c9_me_rejects_unusable_tokens(client):
    missing = client.get("/api/auth/me")
    junk = client.get("/api/auth/me", headers={"Authorization": "Bearer junk"})
    foreign = jwt.encode({"sub": "1", "role": "user"}, "other-secret", algorithm="HS256")
    forged = client.get("/api/auth/me", headers={"Authorization": f"Bearer {foreign}"})
    for response in (missing, junk, forged):
        assert response.status_code == 401
        assert "login" not in response.json()


def test_c10_token_role_claim_does_not_grant_admin(client):
    register(client, "student")
    with db_session() as db:
        user = db.query(User).filter(User.login == "student").one()
        token = create_access_token(subject=str(user.id), role="admin")
        user_id = user.id
    response = client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    with db_session() as db:
        assert _value(db.get(User, user_id).role) == "user"
