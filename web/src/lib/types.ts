export interface RiskScore {
  overallGrade: string;
  overallScore: number;
  collectionScore: number;
  sharingScore: number;
  consistencyScore: number;
  highRiskSdks: number;
  sellsData: boolean;
  computedAt?: string;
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
  discrepancies: Discrepancy[];
  dataTypes: DataTypeItem[];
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
