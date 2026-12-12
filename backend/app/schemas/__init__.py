from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.config import env

Short = Annotated[str, Field(min_length=1, max_length=150)]
Line = Annotated[str, Field(min_length=1, max_length=900)]
Id = Annotated[str, Field(pattern=r"^[a-f0-9-]{36}$")]
Score = Annotated[int, Field(ge=0, le=10)]


class Model(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, validate_default=True
    )


class Request(Model):
    choice: Short
    expected_revision: int | None = None
    length: Literal[350, 500, 700] | None = None
    feedback: Literal["hard", "perfect", "easy"] = "perfect"
    threshold: int = Field(
        default=int(env("SCORE_THRESHOLD") or env("MIN_QUALITY_SCORE") or 85),
        ge=0,
        le=100,
    )
    max_iterations: int = Field(default=int(env("MAX_ITERATIONS") or 3), ge=1, le=5)


class Approval(Model):
    expected_revision: int
    iteration_id: UUID


class Rejection(Model):
    comment: str = Field(default="", max_length=300)


class NewStory(Model):
    hero: str = Field(min_length=1, max_length=32)
    age: int = Field(default=8, ge=6, le=12)
    reading: Literal["starting", "steady", "fluent"] = "steady"
    length: Literal[350, 500, 700] = 500
    interests: str = Field(default="", max_length=150)
    personality: Short = "Curiosité"
    tone: Short = "Mystère"
    quest: str = Field(default="", max_length=150)
    theme: Literal["castle", "forest", "sea", "space"]
    level: Literal["CP", "CE1", "CE2", "CM1", "CM2", "6e"]


class Scene(Model):
    description: Line
    character_ids: list[Id] = Field(min_length=1, max_length=8)
    element_ids: list[Id] = Field(max_length=8)


class Plan(Model):
    title: Short
    beat: Short
    consequence: Line
    events: list[Line] = Field(min_length=2, max_length=8)
    scenes: list[Scene] = Field(min_length=2, max_length=2)
    hook: Short


class Segment(Model):
    speaker: Literal["parent", "child"]
    character_id: Id | None
    text: Line


class Draft(Model):
    title: Short
    segments: list[Segment] = Field(min_length=3, max_length=36)
    choices: list[Short] = Field(max_length=2)
    summary: Line

    @model_validator(mode="after")
    def voices(self):
        if len(set(s.speaker for s in self.segments)) != 2:
            raise ValueError("Deux voix obligatoires")
        return self


class Scores(Model):
    engagement: Score
    canon: Score
    visual: Score
    reading: Score
    choice: Score


class Issue(Model):
    category: Literal["engagement", "canon", "visual", "reading", "choice", "safety"]
    blocking: bool
    quote: str = Field(max_length=900)
    fact_id: Id | None
    source_chapter_id: Id | None
    reason: Line
    target: Literal["architect", "writer", "illustrator"]
    scene: int | None = Field(ge=1, le=2)
    correction: Line


class Review(Model):
    scores: Scores
    safety_pass: bool
    issues: list[Issue] = Field(max_length=16)


class Drawing(Model):
    description: Line


class Relation(Model):
    a: Id
    b: Id
    state: Short


class Patch(Model):
    facts: list[Line] = Field(min_length=1, max_length=6)
    obsolete: list[Id] = Field(max_length=6)
    relationships: list[Relation] = Field(max_length=5)
    close_threads: list[Id] = Field(max_length=5)
    open_threads: list[Short] = Field(max_length=3)
