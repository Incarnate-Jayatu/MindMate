from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, JSON, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))

class Concept(Base):
    __tablename__ = "concepts"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    prereqs: Mapped[list] = mapped_column(JSON, default=list)

class Misconception(Base):
    __tablename__ = "misconceptions"
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    description: Mapped[str] = mapped_column(String(300))

class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    difficulty: Mapped[int] = mapped_column(Integer, default=1)
    prompt: Mapped[str] = mapped_column(String(1000))
    # [{"key": "A", "text": "...", "misconception_id": null | "id"}]
    options: Mapped[list] = mapped_column(JSON)
    answer_key: Mapped[str] = mapped_column(String(2))

class Attempt(Base):
    __tablename__ = "attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    choice: Mapped[str] = mapped_column(String(2))
    correct: Mapped[bool] = mapped_column(Boolean)
    misconception_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Mastery(Base):
    __tablename__ = "mastery"
    __table_args__ = (UniqueConstraint("user_id", "concept_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    score: Mapped[float] = mapped_column(Float, default=0.5)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10), default="unseen")

class UserTopic(Base):
    """Topics a learner chose to practice. A learner with no rows here practices every topic."""
    __tablename__ = "user_topics"
    __table_args__ = (UniqueConstraint("user_id", "concept_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))

class Account(Base):
    """A Google account linked to one learner (users row). Guests have no account row."""
    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    google_sub: Mapped[str] = mapped_column(String(64), unique=True)
    email: Mapped[str] = mapped_column(String(200), default="")
    name: Mapped[str] = mapped_column(String(120), default="")
    picture: Mapped[str | None] = mapped_column(String(500), nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)

class CodeQuestion(Base):
    """Write-the-function question, graded by running the learner's C++ against hidden tests."""
    __tablename__ = "code_questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    difficulty: Mapped[int] = mapped_column(Integer, default=2)
    title: Mapped[str] = mapped_column(String(100), unique=True)
    prompt: Mapped[str] = mapped_column(String(1200))
    starter: Mapped[str] = mapped_column(Text)
    prelude: Mapped[str] = mapped_column(Text, default="")
    tests: Mapped[list] = mapped_column(JSON)  # [[setup, expression, expected output], ...]
    solution: Mapped[str] = mapped_column(Text)
    hint: Mapped[str] = mapped_column(String(500), default="")
    must_recurse: Mapped[str | None] = mapped_column(String(60), nullable=True)

class CodeAttempt(Base):
    __tablename__ = "code_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    code_question_id: Mapped[int] = mapped_column(ForeignKey("code_questions.id"))
    code: Mapped[str] = mapped_column(Text)
    verdict: Mapped[str] = mapped_column(String(20))
    passed: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    ts: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
