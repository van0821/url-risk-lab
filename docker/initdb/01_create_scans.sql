CREATE TABLE IF NOT EXISTS scans (
    scan_id TEXT PRIMARY KEY,
    url_raw TEXT NOT NULL,
    url_canonical TEXT NOT NULL,
    risk_score REAL NOT NULL
        CHECK (risk_score >= 0 AND risk_score <= 1),
    label_result TEXT NOT NULL
        CHECK (label_result IN ('normal', 'phishing')),
    request_source TEXT NOT NULL
        CHECK (request_source IN ('api', 'cli')),
    model_version TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_scans_created_at
    ON scans (created_at DESC);