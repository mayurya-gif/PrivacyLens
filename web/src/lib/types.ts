export interface RiskScore {
  overallGrade: string;
  overallScore: number;
  collectionScore: number;
  sharingScore: number;
  consistencyScore: number;
  highRiskSdks: number;
  sellsData: boolean;
  verdict?: string;
  criticalCount?: number;
  highCount?: number;
  mediumCount?: number;
  infoCount?: number;
  firedSignals?: string[];
  computedAt?: string;
}

export interface ScoreBreakdownLine {
  label: string;
  points: number;
}

export interface KpiScoreBreakdown {
  riskPoints: number;
  maxRiskPoints: number;
  score: number;
  scorePercent: number;
  formula: string;
  lines: ScoreBreakdownLine[];
}

export interface ScoreBreakdown {
  collection: KpiScoreBreakdown;
  sharing: KpiScoreBreakdown;
  transparency: KpiScoreBreakdown;
}

export interface PolicySignals {
  sellsData?: boolean;
  namedThirdParties?: string[];
  retentionPeriod?: string;
  hasOptOut?: boolean;
  transfersInternationally?: boolean;
  redFlags?: string[];
  analyzedAt?: string;
}

export interface SdkMatch {
  sdkName?: string;
  trackerCategory?: string;
  riskLevel?: string;
  dataSharedWith?: string;
}

export interface Discrepancy {
  flagType?: string;
  description?: string;
  severity?: string;
}

export interface DataTypeItem {
  name: string;
  linked: boolean;
}

export type SignalTier = "critical" | "high" | "medium" | "info";

export interface ThreatSignal {
  signalKey: string;
  tier: SignalTier;
  title: string;
  description: string;
  source: string;
  evidence?: string;
  detectedAt?: string;
}

export interface SignalGroup {
  critical: ThreatSignal[];
  high: ThreatSignal[];
  medium: ThreatSignal[];
  info: ThreatSignal[];
}

export interface PolicyChange {
  id: number;
  changeType: string;
  severity: string;
  description: string;
  oldValue?: string;
  newValue?: string;
  detectedAt: string;
}

export interface PeerComparison {
  rank: number;
  total: number;
  percentile: number;
  category: string;
  verdict: string;
}

export interface AppProfile {
  bundleId: string;
  appName: string;
  developerName?: string;
  appStoreUrl?: string;
  iconUrl?: string;
  category?: string;
  privacyPolicyUrl?: string;
  lastAnalyzedAt?: string;
  riskScore?: RiskScore;
  policySignals?: PolicySignals;
  sdkMatches: SdkMatch[];
  analyticsSdks?: SdkMatch[];
  discrepancies: Discrepancy[];
  dataTypes: DataTypeItem[];
  scoreBreakdown?: ScoreBreakdown;
  analysisStatus: string;
  jobId?: string;
}

export interface SearchResult {
  bundleId: string;
  appName: string;
  developerName?: string;
  iconUrl?: string;
  category?: string;
}

export interface AnalyzedAppSummary {
  bundleId: string;
  appName: string;
  developerName?: string;
  iconUrl?: string;
  category?: string;
  lastAnalyzedAt?: string;
  overallGrade?: string;
  overallScore?: number;
  analysisStatus: string;
}

export interface AnalyzedAppsList {
  apps: AnalyzedAppSummary[];
  total: number;
}

export interface HealthScore {
  score: number;
  grade: string;
  appsScanned: number;
  criticalApps: number;
  topRisk: string;
  improvementTip: string;
  collectionAvg: number;
  sharingAvg: number;
  consistencyAvg: number;
}

export interface BreachResult {
  breachName: string;
  breachDate?: string;
  dataClasses: string[];
  isSensitive: boolean;
  firstDetected: string;
  emailMasked: string;
}

export interface BreachRegisterResponse {
  emailMasked: string;
  breachCount: number;
  breaches: BreachResult[];
}

export interface RightsRequestType {
  id: string;
  title: string;
  law: string;
}

export interface RightsTemplate {
  requestType: string;
  title: string;
  subject: string;
  body: string;
  lawReference: string;
  recipientHint: string;
  appName: string;
  developerName?: string;
  privacyPolicyUrl?: string;
}

export interface RemovalStatus {
  status: string;
  sitesFound?: number;
  sitesRemoved?: number;
  provider?: string;
  profileId?: string;
}
