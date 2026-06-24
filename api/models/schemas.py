from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RiskScoreSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    overall_grade: str = Field(alias="overallGrade")
    overall_score: float = Field(alias="overallScore")
    collection_score: float = Field(alias="collectionScore")
    sharing_score: float = Field(alias="sharingScore")
    consistency_score: float = Field(alias="consistencyScore")
    high_risk_sdks: int = Field(alias="highRiskSdks")
    sells_data: bool = Field(alias="sellsData")
    verdict: str | None = None
    critical_count: int | None = Field(default=None, alias="criticalCount")
    high_count: int | None = Field(default=None, alias="highCount")
    medium_count: int | None = Field(default=None, alias="mediumCount")
    info_count: int | None = Field(default=None, alias="infoCount")
    fired_signals: list[str] | None = Field(default=None, alias="firedSignals")
    model_version: str | None = Field(default=None, alias="modelVersion")
    computed_grade: str | None = Field(default=None, alias="computedGrade")
    override_reason: str | None = Field(default=None, alias="overrideReason")
    computed_at: datetime | None = Field(default=None, alias="computedAt")


class PolicySignalsSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    sells_data: bool | None = Field(default=None, alias="sellsData")
    named_third_parties: list[str] | None = Field(default=None, alias="namedThirdParties")
    retention_period: str | None = Field(default=None, alias="retentionPeriod")
    has_opt_out: bool | None = Field(default=None, alias="hasOptOut")
    transfers_internationally: bool | None = Field(default=None, alias="transfersInternationally")
    red_flags: list[str] | None = Field(default=None, alias="redFlags")
    analyzed_at: datetime | None = Field(default=None, alias="analyzedAt")


class SdkMatchSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    sdk_name: str | None = Field(default=None, alias="sdkName")
    tracker_category: str | None = Field(default=None, alias="trackerCategory")
    risk_level: str | None = Field(default=None, alias="riskLevel")
    data_shared_with: str | None = Field(default=None, alias="dataSharedWith")


class DiscrepancySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    flag_type: str | None = Field(default=None, alias="flagType")
    description: str | None = None
    severity: str | None = None


class DataTypeItem(BaseModel):
    name: str
    linked: bool = False


class ScoreBreakdownLineSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    label: str
    points: float


class KpiScoreBreakdownSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    risk_points: float = Field(alias="riskPoints")
    max_risk_points: float = Field(alias="maxRiskPoints")
    score: float
    score_percent: int = Field(alias="scorePercent")
    formula: str
    lines: list[ScoreBreakdownLineSchema]


class ScoreBreakdownSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    collection: KpiScoreBreakdownSchema
    sharing: KpiScoreBreakdownSchema
    transparency: KpiScoreBreakdownSchema


class AppProfileSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    bundle_id: str = Field(alias="bundleId")
    app_name: str = Field(alias="appName")
    developer_name: str | None = Field(default=None, alias="developerName")
    app_store_url: str | None = Field(default=None, alias="appStoreUrl")
    icon_url: str | None = Field(default=None, alias="iconUrl")
    category: str | None = None
    privacy_policy_url: str | None = Field(default=None, alias="privacyPolicyUrl")
    last_analyzed_at: datetime | None = Field(default=None, alias="lastAnalyzedAt")
    risk_score: RiskScoreSchema | None = Field(default=None, alias="riskScore")
    policy_signals: PolicySignalsSchema | None = Field(default=None, alias="policySignals")
    sdk_matches: list[SdkMatchSchema] = Field(default_factory=list, alias="sdkMatches")
    discrepancies: list[DiscrepancySchema] = Field(default_factory=list)
    data_types: list[DataTypeItem] = Field(default_factory=list, alias="dataTypes")
    score_breakdown: ScoreBreakdownSchema | None = Field(default=None, alias="scoreBreakdown")
    analytics_sdks: list[SdkMatchSchema] = Field(default_factory=list, alias="analyticsSdks")
    analysis_status: str = Field(default="complete", alias="analysisStatus")
    job_id: str | None = Field(default=None, alias="jobId")


class AnalysisStatusSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    bundle_id: str = Field(alias="bundleId")
    job_id: str | None = Field(default=None, alias="jobId")
    status: str
    error: str | None = None


class AnalyzeRequest(BaseModel):
    bundle_id: str = Field(alias="bundleId")

    model_config = ConfigDict(populate_by_name=True)


class ThreatSignalSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    signal_key: str = Field(alias="signalKey")
    tier: str
    title: str
    description: str
    source: str
    evidence: str | None = None
    detected_at: datetime | None = Field(default=None, alias="detectedAt")


class SignalGroupSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    critical: list[ThreatSignalSchema] = Field(default_factory=list)
    high: list[ThreatSignalSchema] = Field(default_factory=list)
    medium: list[ThreatSignalSchema] = Field(default_factory=list)
    info: list[ThreatSignalSchema] = Field(default_factory=list)


class PolicyChangeSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    id: int
    change_type: str = Field(alias="changeType")
    severity: str
    description: str
    old_value: str | None = Field(default=None, alias="oldValue")
    new_value: str | None = Field(default=None, alias="newValue")
    detected_at: datetime = Field(alias="detectedAt")


class PeerComparisonSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    rank: int
    total: int
    percentile: float
    category: str
    verdict: str


class DeviceRegisterRequest(BaseModel):
    token: str


class SearchResultSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    bundle_id: str = Field(alias="bundleId")
    app_name: str = Field(alias="appName")
    developer_name: str | None = Field(default=None, alias="developerName")
    icon_url: str | None = Field(default=None, alias="iconUrl")
    category: str | None = None


class AnalyzedAppSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    bundle_id: str = Field(alias="bundleId")
    app_name: str = Field(alias="appName")
    developer_name: str | None = Field(default=None, alias="developerName")
    icon_url: str | None = Field(default=None, alias="iconUrl")
    category: str | None = None
    last_analyzed_at: datetime | None = Field(default=None, alias="lastAnalyzedAt")
    overall_grade: str | None = Field(default=None, alias="overallGrade")
    overall_score: float | None = Field(default=None, alias="overallScore")
    analysis_status: str = Field(default="complete", alias="analysisStatus")


class AnalyzedAppsListSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    apps: list[AnalyzedAppSummarySchema]
    total: int


class HealthResponse(BaseModel):
    status: str
    version: str = "0.1.0"


class FlaggedSentenceSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    text: str
    score: float
    is_high_stakes: bool = Field(alias="isHighStakes")
    explanation: str | None = None
    vague_signals: list[list[str]] | None = Field(default=None, alias="vagueSignals")
    specificity_signals: list[str] | None = Field(default=None, alias="specificitySignals")


class VaguenessScoreSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, serialize_by_alias=True)

    overall_score: float = Field(alias="overallScore")
    grade: str
    grade_letter: str = Field(alias="gradeLetter")
    modality_density: float | None = Field(default=None, alias="modalityDensity")
    condition_density: float | None = Field(default=None, alias="conditionDensity")
    generalization_density: float | None = Field(default=None, alias="generalizationDensity")
    quantifier_density: float | None = Field(default=None, alias="quantifierDensity")
    reassurance_count: int | None = Field(default=None, alias="reassuranceCount")
    specificity_score: float | None = Field(default=None, alias="specificityScore")
    flesch_kincaid_grade: float | None = Field(default=None, alias="fleschKincaidGrade")
    word_count: int | None = Field(default=None, alias="wordCount")
    sentence_count: int | None = Field(default=None, alias="sentenceCount")
    flagged_sentences: list[FlaggedSentenceSchema] = Field(default_factory=list, alias="flaggedSentences")
    computed_at: datetime | None = Field(default=None, alias="computedAt")
