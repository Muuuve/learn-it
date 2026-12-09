from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.catalog import CourseListItem, MaterialOut, ModuleOut


class ProgressOut(BaseModel):
    course_id: int
    completed_lessons: int
    total_lessons: int
    percent: Decimal
    completed_lesson_ids: list[int]
    completed_material_ids: list[int] = []


class LearnMaterialOut(MaterialOut):
    is_completed: bool = False


class LearnLessonOut(BaseModel):
    id: int
    title: str
    duration_min: int
    order_index: int
    is_free_preview: bool
    materials: list[LearnMaterialOut] = []
    is_completed: bool = False

    model_config = {"from_attributes": True}


class LearnModuleOut(BaseModel):
    id: int
    title: str
    order_index: int
    lessons: list[LearnLessonOut] = []

    model_config = {"from_attributes": True}


class LearnCourseOut(BaseModel):
    course: CourseListItem
    modules: list[LearnModuleOut]
    progress: ProgressOut


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = ""


class ReviewOut(BaseModel):
    id: int
    user_id: int
    course_id: int
    rating: int
    text: str
    created_at: datetime
    author_name: str | None = None

    model_config = {"from_attributes": True}


class CertificateOut(BaseModel):
    id: int
    course_id: int
    issued_at: datetime
    code: str
    file_path: str

    model_config = {"from_attributes": True}


class TestSubmitIn(BaseModel):
    answers: dict[str, str]


class TestSubmitOut(BaseModel):
    passed: bool
    score: int
    total: int
    details: dict[str, bool]
    completed_material_ids: list[int]
    progress: ProgressOut
