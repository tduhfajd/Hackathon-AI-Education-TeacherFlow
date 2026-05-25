"""Pydantic models for the 2026 Russian school subject catalog."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EducationLevel = Literal["noo", "ooo", "soo"]
RequiredStatus = Literal[
    "required",
    "conditional",
    "profile_or_choice",
    "required_transition",
]
MethodFamily = Literal[
    "math",
    "language_native",
    "language_foreign",
    "literature",
    "social_science",
    "natural_science",
    "informatics",
    "arts",
    "technology",
    "physical_education",
    "safety",
    "project",
    "generic",
]

ALLOWED_REQUIRED_STATUSES: frozenset[str] = frozenset(
    {"required", "conditional", "profile_or_choice", "required_transition"}
)
MIN_GRADE = 1
MAX_GRADE = 11


class CourseEntry(BaseModel):
    slug: str = Field(min_length=1, max_length=50)
    label: str = Field(min_length=1, max_length=120)
    grades: list[int] = Field(min_length=1)

    def model_post_init(self, __context: object) -> None:
        for g in self.grades:
            if g < MIN_GRADE or g > MAX_GRADE:
                raise ValueError(f"course {self.slug!r}: grade {g} out of range 1-11")


class SubjectEntry(BaseModel):
    slug: str = Field(min_length=1, max_length=50)
    label: str = Field(min_length=1, max_length=120)
    education_levels: list[EducationLevel] = Field(min_length=1)
    grades: list[int] = Field(min_length=1)
    required_status: RequiredStatus
    method_family: MethodFamily
    courses: list[CourseEntry] = Field(default_factory=list)
    legacy_aliases: list[str] = Field(default_factory=list)

    def model_post_init(self, __context: object) -> None:
        for g in self.grades:
            if g < MIN_GRADE or g > MAX_GRADE:
                raise ValueError(f"subject {self.slug!r}: grade {g} out of range 1-11")
        if not self.grades and not self.courses:
            raise ValueError(f"subject {self.slug!r}: needs grades and/or courses")


class SubjectCatalog(BaseModel):
    catalog_version: str = Field(min_length=1, max_length=20)
    source_basis: list[str] = Field(min_length=1)
    subjects: list[SubjectEntry] = Field(min_length=1)


class SubjectCatalogResponse(BaseModel):
    catalog_version: str
    source_basis: list[str]
    subjects: list[SubjectEntry]
