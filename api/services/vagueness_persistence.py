import asyncio

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import AppProfile, PolicySignal
from api.models.vagueness import VaguenessScore as VaguenessScoreModel
from api.services.appstore import fetch_app_metadata
from api.services.policy_analyzer import explain_vague_sentences
from api.services.policy_fetcher import resolve_policy_text
from api.services.vagueness_scorer import VaguenessScore, score_policy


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


async def _load_cached_policy_text(bundle_id: str, db: AsyncSession) -> str | None:
    result = await db.execute(
        select(PolicySignal.raw_policy_text)
        .where(PolicySignal.bundle_id == bundle_id)
        .order_by(PolicySignal.id.desc())
        .limit(1)
    )
    text = result.scalar_one_or_none()
    if text and len(text.strip()) >= 200:
        return text.strip()
    return None


async def compute_and_save_vagueness_score(
    bundle_id: str,
    app_name: str,
    policy_text: str,
    db: AsyncSession,
) -> VaguenessScore:
    v_score = await asyncio.to_thread(score_policy, policy_text)
    v_score.flagged_sentences = await explain_vague_sentences(
        v_score.flagged_sentences,
        app_name,
    )
    await save_vagueness_score(bundle_id, v_score, db)
    return v_score


async def ensure_vagueness_score(
    bundle_id: str,
    db: AsyncSession,
) -> VaguenessScoreModel | None:
    """
    Compute and persist a vagueness score when one is missing.

    Discovers privacy policy URLs from the App Store when iTunes lookup
    does not provide one, then fetches policy text from multiple candidates.
    """
    result = await db.execute(
        select(VaguenessScoreModel)
        .where(VaguenessScoreModel.bundle_id == bundle_id)
        .limit(1)
    )
    existing = result.scalar_one_or_none()
    if existing is not None:
        return existing

    profile_result = await db.execute(
        select(AppProfile).where(AppProfile.bundle_id == bundle_id)
    )
    profile = profile_result.scalar_one_or_none()
    if profile is None:
        return None

    metadata = await fetch_app_metadata(bundle_id)
    seller_url = metadata.get("seller_url") if metadata else None
    if metadata and metadata.get("privacy_policy_url"):
        profile.privacy_policy_url = metadata["privacy_policy_url"]

    policy_text = await _load_cached_policy_text(bundle_id, db)
    resolved_url = profile.privacy_policy_url

    if not policy_text:
        policy_text, resolved_url = await resolve_policy_text(
            profile.privacy_policy_url,
            profile.apple_id,
            seller_url,
        )
        if resolved_url:
            profile.privacy_policy_url = resolved_url

    if not policy_text or not policy_text.strip():
        await db.flush()
        return None

    await compute_and_save_vagueness_score(
        bundle_id,
        profile.app_name,
        policy_text,
        db,
    )
    await db.flush()

    saved = await db.execute(
        select(VaguenessScoreModel)
        .where(VaguenessScoreModel.bundle_id == bundle_id)
        .limit(1)
    )
    return saved.scalar_one_or_none()
