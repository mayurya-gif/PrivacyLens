from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.vagueness import VaguenessScore as VaguenessScoreModel
from api.services.vagueness_scorer import VaguenessScore


async def save_vagueness_score(
    bundle_id: str,
    v_score: VaguenessScore,
    db: AsyncSession,
) -> None:
    stmt = (
        insert(VaguenessScoreModel)
        .values(
            bundle_id=bundle_id,
            overall_score=v_score.overall_score,
            grade=v_score.grade,
            grade_letter=v_score.grade_letter,
            modality_density=v_score.modality_density,
            condition_density=v_score.condition_density,
            generalization_density=v_score.generalization_density,
            quantifier_density=v_score.quantifier_density,
            reassurance_count=v_score.reassurance_count,
            specificity_score=v_score.specificity_score,
            flesch_kincaid_grade=v_score.flesch_kincaid_grade,
            word_count=v_score.word_count,
            sentence_count=v_score.sentence_count,
            flagged_sentences=v_score.flagged_sentences,
        )
        .on_conflict_do_update(
            constraint="uq_vagueness_bundle_id",
            set_={
                "overall_score": v_score.overall_score,
                "grade": v_score.grade,
                "grade_letter": v_score.grade_letter,
                "modality_density": v_score.modality_density,
                "condition_density": v_score.condition_density,
                "generalization_density": v_score.generalization_density,
                "quantifier_density": v_score.quantifier_density,
                "reassurance_count": v_score.reassurance_count,
                "specificity_score": v_score.specificity_score,
                "flesch_kincaid_grade": v_score.flesch_kincaid_grade,
                "word_count": v_score.word_count,
                "sentence_count": v_score.sentence_count,
                "flagged_sentences": v_score.flagged_sentences,
            },
        )
    )
    await db.execute(stmt)
