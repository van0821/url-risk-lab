export type RiskLabel = "normal" | "phishing"
export type RequestSource = "api" | "cli"

export interface ScanHistoryItem {
    scan_id: string;
    url_raw: string;
    url_canonical: string;
    risk_score: number;
    label_result: RiskLabel;
    request_source: RequestSource;
    model_version: string;
    created_at: string;
}

export interface ScanRecord extends ScanHistoryItem {
    key_features: KeyFeature[];
}

export interface KeyFeature {
  feature: string
  value: number
  importance: number
}
