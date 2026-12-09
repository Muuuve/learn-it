from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi import HTTPException
from jose import jwt
from pydantic import ValidationError

from app.api.routes.admin import create_course
from app.api.routes.auth import change_password, login, register
from app.api.routes.cart import add_to_cart
from app.api.routes.learning import complete_material, course_progress, submit_test
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models import CartItem, Course, MaterialProgress, Review, User, UserRole
from app.schemas.auth import ChangePassword, UserLogin, UserRegister
from app.schemas.catalog import CourseCreate
from app.schemas.commerce import CartAdd
from app.schemas.learning import ReviewCreate
from app.schemas.learning import TestSubmitIn as SubmitIn
from app.services.tests import grade_test, parse_test
from tests.helpers import (
    TEST,
    TEXT,
    add_course,
    add_user,
    complete_lessons,
    db_session,
    enroll,
    sample_test,
)


def test_b1_register_normalizes_login(client):
    with db_session() as db:
        user = register(
            UserRegister(login="DemoUser", password="secret12", first_name="Иван", last_name="Иванов"),
            db,
        )
        assert user.login == "demouser"
        stored = db.query(User).filter(User.login == "demouser").one()
        assert stored.password_hash != "secret12"
        assert verify_password("secret12", stored.password_hash)


def test_b2_register_rejects_login_with_spaces(client):
    with db_session() as db:
        before = db.query(User).count()
    with pytest.raises(ValidationError, match="Login must not contain spaces"):
        UserRegister(login="demo user", password="secret12", first_name="Иван", last_name="Иванов")
    with db_session() as db:
        assert db.query(User).count() == before


def test_b3_register_rejects_short_password(client):
    with pytest.raises(ValidationError):
        UserRegister(login="newuser", password="12345", first_name="Иван", last_name="Иванов")
    with db_session() as db:
        assert db.query(User).filter(User.login == "newuser").count() == 0


def test_b4_register_rejects_duplicate_login(client):
    with db_session() as db:
        add_user(db, "demo")
        with pytest.raises(HTTPException) as caught:
            register(
                UserRegister(login="demo", password="secret12", first_name="Иван", last_name="Иванов"),
                db,
            )
        assert caught.value.status_code == 409
        assert db.query(User).filter(User.login == "demo").count() == 1


def test_b5_login_returns_usable_token(client):
    with db_session() as db:
        user = add_user(db, "demo", "demo123")
        body = login(UserLogin(login="demo", password="demo123"), db)
        assert body.access_token
        assert body.token_type == "bearer"
        payload = decode_access_token(body.access_token)
        assert payload["sub"] == str(user.id)
        assert payload["role"] == "user"


def test_b6_login_rejects_wrong_password(client):
    with db_session() as db:
        add_user(db, "demo", "demo123")
        with pytest.raises(HTTPException) as caught:
            login(UserLogin(login="demo", password="wrong1"), db)
        assert caught.value.status_code == 401


def test_b7_login_rejects_inactive_user(client):
    with db_session() as db:
        add_user(db, "demo", "demo123", is_active=False)
        with pytest.raises(HTTPException) as caught:
            login(UserLogin(login="demo", password="demo123"), db)
        assert caught.value.status_code == 403
        assert db.query(User).filter(User.login == "demo").one().is_active is False


def test_b8_password_hash_roundtrip():
    hashed = hash_password("secret12")
    assert hashed != "secret12"
    assert hashed.startswith("$2")
    assert verify_password("secret12", hashed) is True
    assert verify_password("other12", hashed) is False


def test_b9_token_contains_sub_role_and_exp():
    token = create_access_token(subject="42", role="user")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "user"
    assert payload["exp"] > datetime.now(UTC).timestamp()


def test_b10_invalid_token_is_rejected():
    with pytest.raises(ValueError, match="Invalid token"):
        decode_access_token("not.a.jwt")
    foreign = jwt.encode({"sub": "1", "role": "user"}, "other-secret", algorithm="HS256")
    with pytest.raises(ValueError, match="Invalid token"):
        decode_access_token(foreign)


def test_b11_grade_test_all_correct():
    content = sample_test()
    assert parse_test(content) is not None
    assert grade_test(content, {"q1": "a", "q2": "c"}) == (True, 2, 2, {"q1": True, "q2": True})


def test_b12_grade_test_one_wrong():
    result = grade_test(sample_test(), {"q1": "a", "q2": "d"})
    assert result == (False, 1, 2, {"q1": True, "q2": False})


def test_b13_grade_test_empty_answers():
    passed, score, total, _details = grade_test(sample_test(), {})
    assert (passed, score, total) == (False, 0, 2)


def test_b14_invalid_test_json():
    assert parse_test("не json") is None
    with pytest.raises(ValueError, match="Некорректный формат теста"):
        grade_test("не json", {})


def test_b14_submit_invalid_test_returns_400(client):
    with db_session() as db:
        user = add_user(db, "student")
        _course, lessons = add_course(
            db,
            lessons=[{"materials": [{"type": TEST, "content": "не json"}]}],
        )
        enroll(db, user.id, _course.id)
        material_id = lessons[0]["materials"][0].id
        with pytest.raises(HTTPException) as caught:
            submit_test(material_id, SubmitIn(answers={}), user, db)
        assert caught.value.status_code == 400
        assert caught.value.detail == "Некорректный формат теста"


def test_b15_cannot_complete_test_without_answers(client):
    with db_session() as db:
        user = add_user(db, "student")
        course, lessons = add_course(db, lessons=[{"materials": [{"type": TEST, "content": sample_test()}]}])
        enroll(db, user.id, course.id)
        material_id = lessons[0]["materials"][0].id
        with pytest.raises(HTTPException) as caught:
            complete_material(material_id, user, db)
        assert caught.value.status_code == 400
        assert (
            db.query(MaterialProgress)
            .filter(MaterialProgress.user_id == user.id, MaterialProgress.material_id == material_id)
            .count()
            == 0
        )


def test_b16_review_rating_out_of_range(client):
    with db_session() as db:
        before = db.query(Review).count()
    for rating in (0, 6):
        with pytest.raises(ValidationError):
            ReviewCreate(rating=rating, text="Короткий отзыв")
    with db_session() as db:
        assert db.query(Review).count() == before


def test_b17_change_password_rejects_wrong_current(client):
    with db_session() as db:
        user = add_user(db, "demo", "demo123")
        before = user.password_hash
        with pytest.raises(HTTPException) as caught:
            change_password(
                ChangePassword(
                    old_password="wrong1",
                    new_password="secret12",
                    new_password_confirm="secret12",
                ),
                user,
                db,
            )
        assert caught.value.status_code == 400
        assert db.query(User).filter(User.login == "demo").one().password_hash == before


def test_b18_progress_is_zero_without_lessons(client):
    with db_session() as db:
        user = add_user(db, "student")
        course, _lessons = add_course(db)
        enroll(db, user.id, course.id)
        progress = course_progress(course.id, user, db)
        assert progress.total_lessons == 0
        assert progress.completed_lessons == 0
        assert progress.percent == Decimal("0")


def test_b19_progress_is_100_when_all_lessons_done(client):
    with db_session() as db:
        user = add_user(db, "student")
        course, lessons = add_course(
            db,
            lessons=[
                {"materials": [{"type": TEXT, "content": "а"}]},
                {"materials": [{"type": TEXT, "content": "б"}]},
            ],
        )
        enroll(db, user.id, course.id)
        complete_lessons(db, user.id, [item["lesson"].id for item in lessons])
        progress = course_progress(course.id, user, db)
        assert progress.completed_lessons == 2
        assert progress.total_lessons == 2
        assert progress.percent == Decimal("100")


def test_b20_cannot_add_unpublished_course_to_cart(client):
    with db_session() as db:
        user = add_user(db, "student")
        course, _lessons = add_course(db, published=False)
        with pytest.raises(HTTPException) as caught:
            add_to_cart(CartAdd(course_id=course.id), user, db)
        assert caught.value.status_code == 404
        assert db.query(CartItem).filter(CartItem.course_id == course.id).count() == 0


def test_b21_course_price_rejects_negative(client):
    with db_session() as db:
        admin = add_user(db, "admin", "admin123", role=UserRole.ADMIN)
        before = db.query(Course).count()
        problems = []
        try:
            payload = CourseCreate(
                title="Минус",
                description="",
                price=Decimal("-10.00"),
                duration_weeks=1,
                is_published=True,
            )
        except ValidationError:
            payload = None
        else:
            problems.append("ValidationError не выброшен")
            create_course(payload, admin, db)
        if db.query(Course).filter(Course.title == "Минус").count() != 0:
            problems.append('строка title="Минус" записана')
        if db.query(Course).count() != before:
            problems.append("COUNT(*) изменился")
        assert not problems, "; ".join(problems)
