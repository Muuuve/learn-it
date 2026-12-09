from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: int
    name: str
    slug: str

    model_config = {"from_attributes": True}


class TeacherOut(BaseModel):
    id: int
    name: str
    bio: str | None
    photo_path: str | None
    experience_years: int

    model_config = {"from_attributes": True}


class MaterialOut(BaseModel):
    id: int
    type: str
    content: str | None = None
    file_path: str | None = None
    original_name: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    order_index: int

    model_config = {"from_attributes": True}


class LessonOut(BaseModel):
    id: int
    title: str
    duration_min: int
    order_index: int
    is_free_preview: bool
    materials: list[MaterialOut] = []

    model_config = {"from_attributes": True}


class ModuleOut(BaseModel):
    id: int
    title: str
    order_index: int
    lessons: list[LessonOut] = []

    model_config = {"from_attributes": True}


class CourseListItem(BaseModel):
    id: int
    title: str
    description: str
    cover_path: str | None
    price: Decimal
    duration_weeks: int
    rating_avg: Decimal
    popularity: int
    is_published: bool
    featured_on_home: bool = False
    home_order: int = 0
    created_at: datetime
    category: CategoryOut | None = None
    teacher: TeacherOut | None = None
    is_enrolled: bool = False

    model_config = {"from_attributes": True}


class CourseDetail(CourseListItem):
    modules: list[ModuleOut] = []


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = ""
    category_id: int | None = None
    teacher_id: int | None = None
    price: Decimal = Field(default=Decimal("0.00"), ge=0)
    duration_weeks: int = Field(default=1, ge=1)
    is_published: bool = False


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    category_id: int | None = None
    teacher_id: int | None = None
    price: Decimal | None = Field(default=None, ge=0)
    duration_weeks: int | None = Field(default=None, ge=1)
    is_published: bool | None = None
    featured_on_home: bool | None = None
    home_order: int | None = None


class HomeFeatureUpdate(BaseModel):
    featured_on_home: bool
    home_order: int = 0


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)


class TeacherCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    bio: str | None = None
    experience_years: int = 0


class TeacherUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    bio: str | None = None
    experience_years: int | None = None


class ModuleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    order_index: int = 0


class LessonCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    duration_min: int = 0
    order_index: int = 0
    is_free_preview: bool = False


class MaterialCreate(BaseModel):
    type: str
    content: str | None = None
    order_index: int = 0
