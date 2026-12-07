from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

GradingMode = Literal["scheme", "ai", "hybrid", "model_answer"]


class Level(BaseModel):
    """A score band with a descriptor, e.g. 8-10: 'Clear thesis argued throughout'."""
    min_score: Optional[float] = Field(default=None, ge=0)
    max_score: Optional[float] = Field(default=None, ge=0)
    descriptor: str


class Criterion(BaseModel):
    model_config = ConfigDict(extra="allow")

    criterion: str = Field(min_length=1)
    max_score: float = Field(gt=0)
    description: Optional[str] = None
    levels: List[Level] = []
    keywords: List[str] = []      # marking-scheme terms; "a|b" accepts either
    key_points: List[str] = []    # marking-scheme statements the answer should make

    @field_validator("keywords", "key_points")
    @classmethod
    def drop_blank(cls, v: List[str]) -> List[str]:
        return [s.strip() for s in v if s and s.strip()]


def _check_scheme(criteria: List[Criterion], mode: Optional[str], model_answer: Optional[str]) -> None:
    if mode not in ("scheme", "model_answer"):
        return
    if model_answer and model_answer.strip():
        return
    missing = [c.criterion for c in criteria if not (c.keywords or c.key_points)]
    if missing:
        raise ValueError(
            "Marking-scheme mode needs keywords or key points for every criterion, or a model answer. "
            f"Missing for: {', '.join(missing)}"
        )


class RubricBase(BaseModel):
    title: str
    description: Optional[str] = None
    criteria: List[Criterion] = Field(min_length=1)
    model_answer: Optional[str] = None
    grading_mode: GradingMode = "hybrid"

    @field_validator("criteria")
    @classmethod
    def unique_names(cls, v: List[Criterion]) -> List[Criterion]:
        names = [c.criterion.strip().lower() for c in v]
        if len(names) != len(set(names)):
            raise ValueError("Criterion names must be unique")
        return v


class RubricCreate(RubricBase):
    @model_validator(mode="after")
    def scheme_has_data(self):
        _check_scheme(self.criteria, self.grading_mode, self.model_answer)
        return self


class RubricUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    criteria: Optional[List[Criterion]] = None
    model_answer: Optional[str] = None
    grading_mode: Optional[GradingMode] = None


class Rubric(RubricBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
