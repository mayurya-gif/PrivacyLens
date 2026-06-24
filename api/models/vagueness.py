from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from api.models.app_profile import Base


class VaguenessScore(Base):
    __tablename__ = "vagueness_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bundle_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("app_profiles.bundle_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    grade: Mapped[str] = mapped_column(Text, nullable=False)
    grade_letter: Mapped[str] = mapped_column(Text, nullable=False)
    modality_density: Mapped[float | None] = mapped_column(Float)
    condition_density: Mapped[float | None] = mapped_column(Float)
    generalization_density: Mapped[float | None] = mapped_column(Float)
    quantifier_density: Mapped[float | None] = mapped_column(Float)
    reassurance_count: Mapped[int | None] = mapped_column(Integer)
    specificity_score: Mapped[float | None] = mapped_column(Float)
    flesch_kincaid_grade: Mapped[float | None] = mapped_column(Float)
    word_count: Mapped[int | None] = mapped_column(Integer)
    sentence_count: Mapped[int | None] = mapped_column(Integer)
    flagged_sentences: Mapped[list | None] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = mapped_column(server_default=func.now())
