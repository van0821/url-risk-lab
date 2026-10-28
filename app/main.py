from fastapi import FastAPI

app = FastAPI(title="URL Risk Lab", version="0.1.0")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/ping")
def ping():
    return {"message": "pong"}

@app.post("/api/scan")
def post_scan():
    return {
        "id": "scan_001",
        "risk_score": 0.8,
        "label": "phishing",
        "top_features": [
            {
                "name": "url_length",
                "impact": 1,
            }
        ],
    }

@app.get("/api/scans")
def get_scans():
    return [
        {"id": "get_scan_001",
         "risk_score": 0.4,
         "label": "safe",
         "top_features": [
             {
                 "name": "url_length",
                 "impact": 0.8
             }
         ],
         },
        {"id": "get_scan_002",
         "risk_score": 0.6,
         "label": "safe",
         "top_features": [
             {
                 "name": "having_IP",
                 "impact": 0.7
             }
         ],
         }
    ]
