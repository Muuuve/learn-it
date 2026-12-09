from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.deps import CurrentUser, DbSession
from app.models import (
    Certificate,
    Course,
    Enrollment,
    Lesson,
    LessonProgress,
    Material,
    MaterialProgress,
    MaterialType,
    Module,
    Review,
)
from app.schemas.catalog import CourseListItem
from app.schemas.learning import (
    CertificateOut,
    LearnCourseOut,
    LearnLessonOut,
    LearnMaterialOut,
    LearnModuleOut,
    ProgressOut,
    ReviewCreate,
    ReviewOut,
    TestSubmitIn,
    TestSubmitOut,
)
from app.services.certificates import generate_certificate_pdf
from app.services.tests import grade_test, sanitize_test_content

router = APIRouter(tags=["learning"])


def _require_enrollment(db: DbSession, user_id: int, course_id: int) -> Enrollment:
    enrollment = db.scalar(
        select(Enrollment).where(Enrollment.user_id == user_id, Enrollment.course_id == course_id)
    )
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нет доступа к этому курсу")
    return enrollment


def _course_lesson_ids(db: DbSession, course_id: int) -> list[int]:
    return list(
        db.scalars(
            select(Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
            .order_by(Module.order_index, Lesson.order_index)
        ).all()
    )


def _course_material_ids(db: DbSession, course_id: int) -> list[int]:
    return list(
        db.scalars(
            select(Material.id)
            .join(Lesson, Material.lesson_id == Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
        ).all()
    )


def _completed_material_ids(db: DbSession, user_id: int, course_id: int) -> list[int]:
    material_ids = _course_material_ids(db, course_id)
    if not material_ids:
        return []
    return list(
        db.scalars(
            select(MaterialProgress.material_id).where(
                MaterialProgress.user_id == user_id,
                MaterialProgress.material_id.in_(material_ids),
            )
        ).all()
    )


def _build_progress(db: DbSession, user_id: int, course_id: int) -> ProgressOut:
    lesson_ids = _course_lesson_ids(db, course_id)
    total = len(lesson_ids)
    completed_ids = (
        list(
            db.scalars(
                select(LessonProgress.lesson_id).where(
                    LessonProgress.user_id == user_id,
                    LessonProgress.lesson_id.in_(lesson_ids),
                )
            ).all()
        )
        if lesson_ids
        else []
    )
    completed = len(completed_ids)
    percent = (
        Decimal("0.00")
        if total == 0
        else (Decimal(completed) * Decimal("100") / Decimal(total)).quantize(Decimal("0.01"))
    )
    return ProgressOut(
        course_id=course_id,
        completed_lessons=completed,
        total_lessons=total,
        percent=percent,
        completed_lesson_ids=completed_ids,
        completed_material_ids=_completed_material_ids(db, user_id, course_id),
    )


def _mark_material_done(
    db: DbSession,
    user_id: int,
    material_id: int,
    *,
    score: int | None = None,
    total: int | None = None,
) -> None:
    existing = db.scalar(
        select(MaterialProgress).where(
            MaterialProgress.user_id == user_id,
            MaterialProgress.material_id == material_id,
        )
    )
    if existing:
        existing.score = score if score is not None else existing.score
        existing.total = total if total is not None else existing.total
        db.add(existing)
        return
    db.add(
        MaterialProgress(
            user_id=user_id,
            material_id=material_id,
            score=score,
            total=total,
        )
    )


def _lesson_materials_ready(db: DbSession, user_id: int, lesson: Lesson) -> bool:
    materials = list(lesson.materials or [])
    if not materials:
        return True
    done_ids = set(
        db.scalars(
            select(MaterialProgress.material_id).where(
                MaterialProgress.user_id == user_id,
                MaterialProgress.material_id.in_([item.id for item in materials]),
            )
        ).all()
    )
    return all(item.id in done_ids for item in materials)


def _serialize_learn_course(db: DbSession, course: Course, user_id: int, course_id: int) -> LearnCourseOut:
    progress = _build_progress(db, user_id, course_id)
    done_materials = set(progress.completed_material_ids)
    done_lessons = set(progress.completed_lesson_ids)

    modules_out: list[LearnModuleOut] = []
    for module in course.modules:
        lessons_out: list[LearnLessonOut] = []
        for lesson in module.lessons:
            materials_out: list[LearnMaterialOut] = []
            for material in lesson.materials:
                content = material.content
                if material.type == MaterialType.TEST:
                    content = sanitize_test_content(content)
                materials_out.append(
                    LearnMaterialOut(
                        id=material.id,
                        type=material.type.value if hasattr(material.type, "value") else str(material.type),
                        content=content,
                        file_path=material.file_path,
                        original_name=material.original_name,
                        mime_type=material.mime_type,
                        size_bytes=material.size_bytes,
                        order_index=material.order_index,
                        is_completed=material.id in done_materials,
                    )
                )
            lessons_out.append(
                LearnLessonOut(
                    id=lesson.id,
                    title=lesson.title,
                    duration_min=lesson.duration_min,
                    order_index=lesson.order_index,
                    is_free_preview=lesson.is_free_preview,
                    materials=materials_out,
                    is_completed=lesson.id in done_lessons,
                )
            )
        modules_out.append(
            LearnModuleOut(
                id=module.id,
                title=module.title,
                order_index=module.order_index,
                lessons=lessons_out,
            )
        )

    return LearnCourseOut(
        course=CourseListItem.model_validate(course).model_copy(update={"is_enrolled": True}),
        modules=modules_out,
        progress=progress,
    )


@router.get("/my/courses", response_model=list[CourseListItem])
def my_courses(current_user: CurrentUser, db: DbSession) -> list[CourseListItem]:
    enrollments = db.scalars(
        select(Enrollment)
        .where(Enrollment.user_id == current_user.id)
        .options(
            selectinload(Enrollment.course).selectinload(Course.category),
            selectinload(Enrollment.course).selectinload(Course.teacher),
        )
    ).all()
    return [
        CourseListItem.model_validate(item.course).model_copy(update={"is_enrolled": True})
        for item in enrollments
    ]


@router.get("/courses/{course_id}/learn", response_model=LearnCourseOut)
def learn_course(course_id: int, current_user: CurrentUser, db: DbSession) -> LearnCourseOut:
    _require_enrollment(db, current_user.id, course_id)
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Курс не найден")
    return _serialize_learn_course(db, course, current_user.id, course_id)


@router.get("/courses/{course_id}/progress", response_model=ProgressOut)
def course_progress(course_id: int, current_user: CurrentUser, db: DbSession) -> ProgressOut:
    _require_enrollment(db, current_user.id, course_id)
    return _build_progress(db, current_user.id, course_id)


@router.post("/materials/{material_id}/complete", response_model=ProgressOut)
def complete_material(material_id: int, current_user: CurrentUser, db: DbSession) -> ProgressOut:
    material = db.scalar(
        select(Material)
        .where(Material.id == material_id)
        .options(selectinload(Material.lesson).selectinload(Lesson.module))
    )
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Материал не найден")

    course_id = material.lesson.module.course_id
    _require_enrollment(db, current_user.id, course_id)

    if material.type == MaterialType.TEST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Тест нужно пройти с выбором ответов",
        )

    _mark_material_done(db, current_user.id, material.id)
    db.commit()
    return _build_progress(db, current_user.id, course_id)


@router.post("/materials/{material_id}/submit-test", response_model=TestSubmitOut)
def submit_test(
    material_id: int,
    payload: TestSubmitIn,
    current_user: CurrentUser,
    db: DbSession,
) -> TestSubmitOut:
    material = db.scalar(
        select(Material)
        .where(Material.id == material_id)
        .options(selectinload(Material.lesson).selectinload(Lesson.module))
    )
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Материал не найден")
    if material.type != MaterialType.TEST:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Это не тест")

    course_id = material.lesson.module.course_id
    _require_enrollment(db, current_user.id, course_id)

    try:
        passed, score, total, details = grade_test(material.content, payload.answers)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if passed:
        _mark_material_done(db, current_user.id, material.id, score=score, total=total)
        db.commit()

    progress = _build_progress(db, current_user.id, course_id)
    return TestSubmitOut(
        passed=passed,
        score=score,
        total=total,
        details=details,
        completed_material_ids=progress.completed_material_ids,
        progress=progress,
    )


@router.post("/lessons/{lesson_id}/complete", response_model=ProgressOut)
def complete_lesson(lesson_id: int, current_user: CurrentUser, db: DbSession) -> ProgressOut:
    lesson = db.scalar(
        select(Lesson)
        .where(Lesson.id == lesson_id)
        .options(
            selectinload(Lesson.module),
            selectinload(Lesson.materials),
        )
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Урок не найден")

    course_id = lesson.module.course_id
    _require_enrollment(db, current_user.id, course_id)

    if not _lesson_materials_ready(db, current_user.id, lesson):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сначала изучите все материалы урока и пройдите тесты",
        )

    existing = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == current_user.id,
            LessonProgress.lesson_id == lesson_id,
        )
    )
    if existing is None:
        db.add(LessonProgress(user_id=current_user.id, lesson_id=lesson_id))
        db.commit()

    return _build_progress(db, current_user.id, course_id)


@router.get("/courses/{course_id}/reviews", response_model=list[ReviewOut])
def list_reviews(course_id: int, db: DbSession) -> list[ReviewOut]:
    reviews = db.scalars(
        select(Review)
        .where(Review.course_id == course_id)
        .options(selectinload(Review.user))
        .order_by(Review.created_at.desc())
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


def _refresh_course_rating(db: DbSession, course_id: int) -> None:
    avg = db.scalar(select(func.avg(Review.rating)).where(Review.course_id == course_id))
    course = db.get(Course, course_id)
    if course:
        course.rating_avg = (
            Decimal("0.00") if avg is None else Decimal(str(avg)).quantize(Decimal("0.01"))
        )


@router.post("/courses/{course_id}/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(course_id: int, payload: ReviewCreate, current_user: CurrentUser, db: DbSession) -> ReviewOut:
    _require_enrollment(db, current_user.id, course_id)
    existing = db.scalar(
        select(Review).where(Review.user_id == current_user.id, Review.course_id == course_id)
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Отзыв уже оставлен")

    review = Review(
        user_id=current_user.id,
        course_id=course_id,
        rating=payload.rating,
        text=payload.text.strip(),
    )
    db.add(review)
    db.flush()
    _refresh_course_rating(db, course_id)

    db.commit()
    db.refresh(review)
    return ReviewOut(
        id=review.id,
        user_id=review.user_id,
        course_id=review.course_id,
        rating=review.rating,
        text=review.text,
        created_at=review.created_at,
        author_name=f"{current_user.first_name} {current_user.last_name}",
    )


@router.delete("/courses/{course_id}/reviews/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_review(course_id: int, current_user: CurrentUser, db: DbSession) -> None:
    review = db.scalar(
        select(Review).where(Review.user_id == current_user.id, Review.course_id == course_id)
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    db.delete(review)
    db.flush()
    _refresh_course_rating(db, course_id)
    db.commit()


@router.post("/courses/{course_id}/certificate", response_model=CertificateOut)
def issue_certificate(course_id: int, current_user: CurrentUser, db: DbSession) -> Certificate:
    _require_enrollment(db, current_user.id, course_id)
    progress = _build_progress(db, current_user.id, course_id)
    if progress.total_lessons == 0 or progress.percent < Decimal("100"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Курс ещё не завершён. Пройдите все уроки, чтобы получить сертификат",
        )

    existing = db.scalar(
        select(Certificate).where(
            Certificate.user_id == current_user.id,
            Certificate.course_id == course_id,
        )
    )
    if existing:
        return existing

    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Курс не найден")

    issued_at = datetime.now(UTC)
    file_name, code = generate_certificate_pdf(
        user_full_name=f"{current_user.first_name} {current_user.last_name}",
        course_title=course.title,
        issued_at=issued_at,
    )
    cert = Certificate(
        user_id=current_user.id,
        course_id=course_id,
        issued_at=issued_at,
        code=code,
        file_path=file_name,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert


@router.get("/certificates", response_model=list[CertificateOut])
def list_certificates(current_user: CurrentUser, db: DbSession) -> list[Certificate]:
    return list(
        db.scalars(
            select(Certificate)
            .where(Certificate.user_id == current_user.id)
            .order_by(Certificate.issued_at.desc())
        ).all()
    )


@router.get("/certificates/{certificate_id}/download")
def download_certificate(certificate_id: int, current_user: CurrentUser, db: DbSession) -> FileResponse:
    cert = db.get(Certificate, certificate_id)
    if cert is None or cert.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Сертификат не найден")
    path = Path(get_settings().certificates_root) / cert.file_path
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл сертификата не найден")
    return FileResponse(path, media_type="application/pdf", filename=f"certificate-{cert.code}.pdf")
