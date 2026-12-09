from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models import Course, Enrollment, Favorite
from app.schemas.catalog import CourseListItem

router = APIRouter(prefix="/favorites", tags=["favorites"])


def _to_list_item(course: Course, enrolled: bool) -> CourseListItem:
    return CourseListItem.model_validate(course).model_copy(update={"is_enrolled": enrolled})


@router.get("", response_model=list[CourseListItem])
def list_favorites(current_user: CurrentUser, db: DbSession) -> list[CourseListItem]:
    favorites = db.scalars(
        select(Favorite)
        .where(Favorite.user_id == current_user.id)
        .options(
            selectinload(Favorite.course).selectinload(Course.category),
            selectinload(Favorite.course).selectinload(Course.teacher),
        )
    ).all()
    enrolled_ids = set(
        db.scalars(select(Enrollment.course_id).where(Enrollment.user_id == current_user.id)).all()
    )
    return [_to_list_item(item.course, item.course_id in enrolled_ids) for item in favorites]


@router.post("/{course_id}", status_code=status.HTTP_201_CREATED)
def add_favorite(course_id: int, current_user: CurrentUser, db: DbSession) -> dict[str, str]:
    course = db.get(Course, course_id)
    if course is None or not course.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    enrolled = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == current_user.id,
            Enrollment.course_id == course_id,
        )
    )
    if enrolled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Owned courses cannot be added to favorites",
        )

    existing = db.scalar(
        select(Favorite).where(Favorite.user_id == current_user.id, Favorite.course_id == course_id)
    )
    if existing:
        return {"status": "ok"}

    db.add(Favorite(user_id=current_user.id, course_id=course_id))
    db.commit()
    return {"status": "ok"}


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(course_id: int, current_user: CurrentUser, db: DbSession) -> None:
    favorite = db.scalar(
        select(Favorite).where(Favorite.user_id == current_user.id, Favorite.course_id == course_id)
    )
    if favorite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Favorite not found")
    db.delete(favorite)
    db.commit()
