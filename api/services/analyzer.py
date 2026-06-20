from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.app_profile import (
    AppProfile,
    Discrepancy,
    NutritionLabel,
    PolicySignal,
    RiskScore as RiskScoreModel,
    SdkMatch,
)
from api.models.schemas import AppProfileSchema, DataTypeItem
from api.services.appstore import fetch_app_metadata, fetch_nutrition_label
from api.services.consistency import check_discrepancies
from api.services.policy_analyzer import extract_policy_signals
from api.services.policy_fetcher import fetch_policy_text
from api.services.scorer import compute_score
from api.services.tracker_db import cross_reference_sdks


async def analyze_app(bundle_id: str, db: AsyncSession) -> AppProfileSchema:
    """Full analysis pipeline for a single app."""
    metadata = await fetch_app_metadata(bundle_id)
    if not metadata:
        raise ValueError(f"App not found: {bundle_id}")

    # Upsert app profile
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = AppProfile(bundle_id=bundle_id, app_name=metadata["app_name"])
        db.add(profile)

    profile.app_name = metadata["app_name"]
    profile.developer_name = metadata.get("developer_name")
    profile.app_store_url = metadata.get("app_store_url")
    profile.icon_url = metadata.get("icon_url")
    profile.category = metadata.get("category")
    profile.privacy_policy_url = metadata.get("privacy_policy_url")
    profile.apple_id = metadata.get("apple_id")
    await db.flush()

    # Fetch nutrition label
    nutrition = await fetch_nutrition_label(metadata.get("apple_id", ""))

    # Clear old nutrition labels and insert fresh
    old_labels = await db.execute(
        select(NutritionLabel).where(NutritionLabel.bundle_id == bundle_id)
    )
    for old in old_labels.scalars():
        await db.delete(old)

    nutrition_row = NutritionLabel(
        bundle_id=bundle_id,
        data_types=nutrition.get("data_types"),
        is_tracking=nutrition.get("is_tracking"),
        tracking_domains=nutrition.get("tracking_domains"),
        declared_sdks=nutrition.get("declared_sdks"),
    )
    db.add(nutrition_row)

    # Fetch and analyze privacy policy
    policy_text = None
    if profile.privacy_policy_url:
        policy_text = await fetch_policy_text(profile.privacy_policy_url)

    policy_signals = await extract_policy_signals(policy_text or "")

    old_signals = await db.execute(
        select(PolicySignal).where(PolicySignal.bundle_id == bundle_id)
    )
    for old in old_signals.scalars():
        await db.delete(old)

    signal_row = PolicySignal(
        bundle_id=bundle_id,
        sells_data=policy_signals.get("sells_data"),
        named_third_parties=policy_signals.get("named_third_parties"),
        retention_period=policy_signals.get("retention_period"),
        has_opt_out=policy_signals.get("has_opt_out"),
        transfers_internationally=policy_signals.get("transfers_internationally"),
        red_flags=policy_signals.get("red_flags"),
        raw_policy_text=policy_text,
    )
    db.add(signal_row)

    # SDK cross-reference
    sdk_match_dicts = await cross_reference_sdks(
        nutrition.get("declared_sdks") or [], db
    )

    old_sdks = await db.execute(select(SdkMatch).where(SdkMatch.bundle_id == bundle_id))
    for old in old_sdks.scalars():
        await db.delete(old)

    for match in sdk_match_dicts:
        db.add(SdkMatch(bundle_id=bundle_id, **match))

    # Discrepancies
    discrepancy_dicts = await check_discrepancies(nutrition, policy_signals)

    old_disc = await db.execute(select(Discrepancy).where(Discrepancy.bundle_id == bundle_id))
    for old in old_disc.scalars():
        await db.delete(old)

    for disc in discrepancy_dicts:
        db.add(Discrepancy(bundle_id=bundle_id, **disc))

    # Compute score
    score = compute_score(nutrition, policy_signals, sdk_match_dicts, discrepancy_dicts)

    old_scores = await db.execute(select(RiskScoreModel).where(RiskScoreModel.bundle_id == bundle_id))
    for old in old_scores.scalars():
        await db.delete(old)

    score_row = RiskScoreModel(
        bundle_id=bundle_id,
        overall_grade=score.overall_grade,
        overall_score=score.overall_score,
        collection_score=score.collection_score,
        sharing_score=score.sharing_score,
        consistency_score=score.consistency_score,
        high_risk_sdks=score.high_risk_sdks,
        sells_data=score.sells_data,
    )
    db.add(score_row)

    profile.last_analyzed_at = datetime.now(UTC)
    await db.flush()

    return await build_profile_response(profile, db)


async def get_app_profile(bundle_id: str, db: AsyncSession) -> AppProfileSchema | None:
    result = await db.execute(select(AppProfile).where(AppProfile.bundle_id == bundle_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        return None
    return await build_profile_response(profile, db)


async def build_profile_response(profile: AppProfile, db: AsyncSession) -> AppProfileSchema:
    bundle_id = profile.bundle_id

    score_result = await db.execute(
        select(RiskScoreModel)
        .where(RiskScoreModel.bundle_id == bundle_id)
        .order_by(RiskScoreModel.computed_at.desc())
        .limit(1)
    )
    score = score_result.scalar_one_or_none()

    signal_result = await db.execute(
        select(PolicySignal)
        .where(PolicySignal.bundle_id == bundle_id)
        .order_by(PolicySignal.analyzed_at.desc())
        .limit(1)
    )
    signals = signal_result.scalar_one_or_none()

    sdk_result = await db.execute(select(SdkMatch).where(SdkMatch.bundle_id == bundle_id))
    sdks = sdk_result.scalars().all()

    disc_result = await db.execute(select(Discrepancy).where(Discrepancy.bundle_id == bundle_id))
    discs = disc_result.scalars().all()

    label_result = await db.execute(
        select(NutritionLabel)
        .where(NutritionLabel.bundle_id == bundle_id)
        .order_by(NutritionLabel.fetched_at.desc())
        .limit(1)
    )
    label = label_result.scalar_one_or_none()

    data_types = []
    if label and label.data_types:
        for name, linkage in label.data_types.items():
            data_types.append(
                DataTypeItem(name=name.replace("_", " ").title(), linked=linkage == "linked")
            )

    from api.models.schemas import (
        DiscrepancySchema,
        PolicySignalsSchema,
        RiskScoreSchema,
        SdkMatchSchema,
    )

    return AppProfileSchema(
        bundle_id=profile.bundle_id,
        app_name=profile.app_name,
        developer_name=profile.developer_name,
        app_store_url=profile.app_store_url,
        icon_url=profile.icon_url,
        category=profile.category,
        privacy_policy_url=profile.privacy_policy_url,
        last_analyzed_at=profile.last_analyzed_at,
        risk_score=RiskScoreSchema.model_validate(score) if score else None,
        policy_signals=PolicySignalsSchema.model_validate(signals) if signals else None,
        sdk_matches=[SdkMatchSchema.model_validate(s) for s in sdks],
        discrepancies=[DiscrepancySchema.model_validate(d) for d in discs],
        data_types=data_types,
        analysis_status="complete" if score else "pending",
    )
