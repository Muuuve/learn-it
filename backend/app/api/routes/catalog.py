from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import Select, or_, select
from sqlalchemy.orm import selectinload

from app.core.deps import DbSession, OptionalUser
from app.models import Category, Course, Enrollment, Lesson, MaterialType, Module, Teacher
from app.schemas.catalog import CategoryOut, CourseDetail, CourseListItem, TeacherOut
from app.services.tests import sanitize_test_content

router = APIRouter(tags=["catalog"])


def _published_courses_query() -> Select:
    return (
        select(Course)
        .where(Course.is_published.is_(True))
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )


def _enrolled_ids(db: DbSession, user_id: int | None) -> set[int]:
    if user_id is None:
        return set()
    return set(db.scalars(select(Enrollment.course_id).where(Enrollment.user_id == user_id)).all())


def _to_list_item(course: Course, enrolled: set[int]) -> CourseListItem:
    item = CourseListItem.model_validate(course)
    return item.model_copy(update={"is_enrolled": course.id in enrolled})


def _to_detail(course: Course, enrolled: set[int]) -> CourseDetail:
    item = CourseDetail.model_validate(course)
    return item.model_copy(update={"is_enrolled": course.id in enrolled})


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: DbSession) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.name)).all())


@router.get("/teachers", response_model=list[TeacherOut])
def list_teachers(db: DbSession, q: str | None = None) -> list[Teacher]:
    stmt = select(Teacher)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Teacher.name.ilike(pattern), Teacher.bio.ilike(pattern)))
    return list(db.scalars(stmt.order_by(Teacher.name)).all())


@router.get("/teachers/{teacher_id}", response_model=TeacherOut)
def get_teacher(teacher_id: int, db: DbSession) -> Teacher:
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    return teacher


@router.get("/courses/home", response_model=list[CourseListItem])
def list_home_courses(db: DbSession, user: OptionalUser) -> list[CourseListItem]:
    courses = list(
        db.scalars(
            _published_courses_query()
            .where(Course.featured_on_home.is_(True))
            .order_by(Course.home_order.asc(), Course.popularity.desc(), Course.id.asc())
        )
        .unique()
        .all()
    )
    enrolled = _enrolled_ids(db, user.id if user else None)
    return [_to_list_item(course, enrolled) for course in courses]


@router.get("/courses", response_model=list[CourseListItem])
def list_courses(
    db: DbSession,
    user: OptionalUser,
    q: str | None = None,
    category_id: int | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    min_duration: int | None = None,
    max_duration: int | None = None,
    min_rating: Decimal | None = None,
    free_only: bool = False,
    sort: str | None = Query(default=None, pattern="^(popularity|price|rating|duration|created_at)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
) -> list[CourseListItem]:
    stmt = _published_courses_query()

    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.outerjoin(Teacher).where(
            or_(Course.title.ilike(pattern), Course.description.ilike(pattern), Teacher.name.ilike(pattern))
        )
    if category_id is not None:
        stmt = stmt.where(Course.category_id == category_id)
    if free_only:
        stmt = stmt.where(Course.price == 0)
    else:
        if min_price is not None:
            stmt = stmt.where(Course.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Course.price <= max_price)
    if min_duration is not None:
        stmt = stmt.where(Course.duration_weeks >= min_duration)
    if max_duration is not None:
        stmt = stmt.where(Course.duration_weeks <= max_duration)
    if min_rating is not None:
        stmt = stmt.where(Course.rating_avg >= min_rating)

    if sort:
        sort_map = {
            "popularity": Course.popularity,
            "price": Course.price,
            "rating": Course.rating_avg,
            "duration": Course.duration_weeks,
            "created_at": Course.created_at,
        }
        sort_col = sort_map[sort]
        stmt = stmt.order_by(sort_col.asc() if order == "asc" else sort_col.desc(), Course.id.asc())
    else:
        stmt = stmt.order_by(Course.id.asc())

    courses = list(db.scalars(stmt).unique().all())
    enrolled = _enrolled_ids(db, user.id if user else None)
    return [_to_list_item(course, enrolled) for course in courses]


@router.get("/courses/{course_id}", response_model=CourseDetail)
def get_course(course_id: int, db: DbSession, user: OptionalUser) -> CourseDetail:
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id, Course.is_published.is_(True))
        .options(
            selectinload(Course.category),
            selectinload(Course.teacher),
            selectinload(Course.modules)
            .selectinload(Module.lessons)
            .selectinload(Lesson.materials),
        )
    )
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    for module in course.modules:
        for lesson in module.lessons:
            if not lesson.is_free_preview:
                lesson.materials = []
            else:
                for material in lesson.materials:
                    if material.type == MaterialType.TEST:
                        material.content = sanitize_test_content(material.content)

    enrolled = _enrolled_ids(db, user.id if user else None)
    return _to_detail(course, enrolled)
