from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentAdmin, DbSession
from app.core.security import hash_password
from app.models import (
    Category,
    Course,
    Lesson,
    Material,
    MaterialType,
    Module,
    Order,
    OrderItem,
    Review,
    Teacher,
    User,
    UserRole,
)
from app.schemas.auth import UserOut
from app.schemas.catalog import (
    CategoryCreate,
    CategoryOut,
    CourseCreate,
    CourseDetail,
    CourseListItem,
    CourseUpdate,
    HomeFeatureUpdate,
    LessonCreate,
    LessonOut,
    MaterialOut,
    ModuleCreate,
    ModuleOut,
    TeacherCreate,
    TeacherOut,
    TeacherUpdate,
)
from app.schemas.commerce import OrderOut
from app.schemas.learning import ReviewOut
from app.services.storage import DOCUMENT_MIME_PREFIXES, save_upload

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(_: CurrentAdmin, db: DbSession) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)).all())


@router.patch("/users/{user_id}/role", response_model=UserOut)
def set_user_role(user_id: int, role: UserRole, _: CurrentAdmin, db: DbSession) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.role = role
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/active", response_model=UserOut)
def set_user_active(user_id: int, is_active: bool, current_admin: CurrentAdmin, db: DbSession) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if not is_active and user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя заблокировать свой аккаунт",
        )
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user


@router.post("/users/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(user_id: int, new_password: str, _: CurrentAdmin, db: DbSession) -> None:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if len(new_password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password too short")
    user.password_hash = hash_password(new_password)
    db.commit()


@router.get("/orders", response_model=list[OrderOut])
def list_orders(_: CurrentAdmin, db: DbSession) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .options(selectinload(Order.items), selectinload(Order.payment))
            .order_by(Order.created_at.desc())
        ).all()
    )


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, _: CurrentAdmin, db: DbSession) -> None:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    course_id = review.course_id
    db.delete(review)
    db.flush()
    from decimal import Decimal

    from sqlalchemy import func

    avg = db.scalar(select(func.avg(Review.rating)).where(Review.course_id == course_id))
    course = db.get(Course, course_id)
    if course:
        course.rating_avg = Decimal("0.00") if avg is None else Decimal(str(avg)).quantize(Decimal("0.01"))
    db.commit()


@router.get("/reviews", response_model=list[ReviewOut])
def list_all_reviews(_: CurrentAdmin, db: DbSession) -> list[ReviewOut]:
    reviews = db.scalars(
        select(Review).options(selectinload(Review.user)).order_by(Review.created_at.desc())
    ).all()
    return [
        ReviewOut(
            id=r.id,
            user_id=r.user_id,
            course_id=r.course_id,
            rating=r.rating,
            text=r.text,
            created_at=r.created_at,
            author_name=f"{r.user.first_name} {r.user.last_name}",
        )
        for r in reviews
    ]


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, _: CurrentAdmin, db: DbSession) -> Category:
    slug = payload.slug.strip().lower()
    existing = db.scalar(select(Category).where(Category.slug == slug))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category slug already taken")
    category = Category(name=payload.name.strip(), slug=slug)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, _: CurrentAdmin, db: DbSession) -> None:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    db.delete(category)
    db.commit()


@router.post("/teachers", response_model=TeacherOut, status_code=status.HTTP_201_CREATED)
def create_teacher(payload: TeacherCreate, _: CurrentAdmin, db: DbSession) -> Teacher:
    teacher = Teacher(
        name=payload.name.strip(),
        bio=payload.bio,
        experience_years=payload.experience_years,
    )
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.patch("/teachers/{teacher_id}", response_model=TeacherOut)
def update_teacher(teacher_id: int, payload: TeacherUpdate, _: CurrentAdmin, db: DbSession) -> Teacher:
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(teacher, key, value)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.post("/teachers/{teacher_id}/photo", response_model=TeacherOut)
def upload_teacher_photo(
    teacher_id: int,
    _: CurrentAdmin,
    db: DbSession,
    file: UploadFile = File(...),
) -> Teacher:
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    saved = save_upload(file, "teachers")
    teacher.photo_path = str(saved["file_path"])
    db.commit()
    db.refresh(teacher)
    return teacher


@router.delete("/teachers/{teacher_id}/photo", response_model=TeacherOut)
def delete_teacher_photo(teacher_id: int, _: CurrentAdmin, db: DbSession) -> Teacher:
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    teacher.photo_path = None
    db.commit()
    db.refresh(teacher)
    return teacher


@router.delete("/teachers/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_teacher(teacher_id: int, _: CurrentAdmin, db: DbSession) -> None:
    teacher = db.get(Teacher, teacher_id)
    if teacher is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher not found")
    db.delete(teacher)
    db.commit()


@router.get("/courses", response_model=list[CourseListItem])
def admin_list_courses(_: CurrentAdmin, db: DbSession) -> list[Course]:
    return list(
        db.scalars(
            select(Course)
            .options(selectinload(Course.category), selectinload(Course.teacher))
            .order_by(Course.id.desc())
        ).all()
    )


@router.get("/home-courses", response_model=list[CourseListItem])
def admin_list_home_courses(_: CurrentAdmin, db: DbSession) -> list[Course]:
    return list(
        db.scalars(
            select(Course)
            .where(Course.featured_on_home.is_(True))
            .options(selectinload(Course.category), selectinload(Course.teacher))
            .order_by(Course.home_order.asc(), Course.id.asc())
        ).all()
    )


@router.patch("/courses/{course_id}/home", response_model=CourseListItem)
def set_course_home_feature(
    course_id: int,
    payload: HomeFeatureUpdate,
    _: CurrentAdmin,
    db: DbSession,
) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    if payload.featured_on_home and not course.is_published:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only published courses can be featured on home",
        )
    course.featured_on_home = payload.featured_on_home
    course.home_order = payload.home_order if payload.featured_on_home else 0
    db.commit()
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )
    assert course is not None
    return course


@router.post("/courses", response_model=CourseListItem, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate, _: CurrentAdmin, db: DbSession) -> Course:
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    course = db.scalar(
        select(Course)
        .where(Course.id == course.id)
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )
    assert course is not None
    return course


@router.patch("/courses/{course_id}", response_model=CourseListItem)
def update_course(course_id: int, payload: CourseUpdate, _: CurrentAdmin, db: DbSession) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, key, value)
    db.commit()
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )
    assert course is not None
    return course


@router.post("/courses/{course_id}/cover", response_model=CourseListItem)
def upload_course_cover(
    course_id: int,
    _: CurrentAdmin,
    db: DbSession,
    file: UploadFile = File(...),
) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    saved = save_upload(file, "courses")
    course.cover_path = str(saved["file_path"])
    db.commit()
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )
    assert course is not None
    return course


@router.delete("/courses/{course_id}/cover", response_model=CourseListItem)
def delete_course_cover(course_id: int, _: CurrentAdmin, db: DbSession) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    course.cover_path = None
    db.commit()
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(selectinload(Course.category), selectinload(Course.teacher))
    )
    assert course is not None
    return course


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, _: CurrentAdmin, db: DbSession) -> None:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    ordered = db.scalar(select(OrderItem.id).where(OrderItem.course_id == course_id))
    if ordered is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course is in an order")
    db.delete(course)
    db.commit()


@router.get("/courses/{course_id}", response_model=CourseDetail)
def admin_get_course(course_id: int, _: CurrentAdmin, db: DbSession) -> Course:
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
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
    return course


@router.post("/courses/{course_id}/modules", response_model=ModuleOut, status_code=status.HTTP_201_CREATED)
def create_module(course_id: int, payload: ModuleCreate, _: CurrentAdmin, db: DbSession) -> Module:
    if db.get(Course, course_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    module = Module(course_id=course_id, title=payload.title, order_index=payload.order_index)
    db.add(module)
    db.commit()
    db.refresh(module)
    return module


@router.post("/modules/{module_id}/lessons", response_model=LessonOut, status_code=status.HTTP_201_CREATED)
def create_lesson(module_id: int, payload: LessonCreate, _: CurrentAdmin, db: DbSession) -> Lesson:
    if db.get(Module, module_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")
    lesson = Lesson(module_id=module_id, **payload.model_dump())
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


@router.post("/lessons/{lesson_id}/materials", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
def create_material(
    lesson_id: int,
    _: CurrentAdmin,
    db: DbSession,
    type: MaterialType = Form(...),
    content: str | None = Form(default=None),
    order_index: int = Form(default=0),
    file: UploadFile | None = File(default=None),
) -> Material:
    if db.get(Lesson, lesson_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")

    if type == MaterialType.DOCUMENT and file is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File required for this material type")
    if type in {MaterialType.TEXT, MaterialType.TEST} and not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Content required for this material type")

    material = Material(
        lesson_id=lesson_id,
        type=type,
        content=content,
        order_index=order_index,
    )
    if file is not None:
        if type != MaterialType.DOCUMENT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File upload is only allowed for document materials",
            )
        saved = save_upload(file, "materials", allowed_mime_prefixes=DOCUMENT_MIME_PREFIXES)
        material.file_path = str(saved["file_path"])
        material.original_name = str(saved["original_name"])
        material.mime_type = str(saved["mime_type"])
        material.size_bytes = int(saved["size_bytes"])

    db.add(material)
    db.commit()
    db.refresh(material)
    return material


@router.delete("/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_module(module_id: int, _: CurrentAdmin, db: DbSession) -> None:
    module = db.get(Module, module_id)
    if module is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")
    db.delete(module)
    db.commit()


@router.delete("/lessons/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lesson(lesson_id: int, _: CurrentAdmin, db: DbSession) -> None:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    db.delete(lesson)
    db.commit()


@router.delete("/materials/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(material_id: int, _: CurrentAdmin, db: DbSession) -> None:
    material = db.get(Material, material_id)
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found")
    db.delete(material)
    db.commit()
