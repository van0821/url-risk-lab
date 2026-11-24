from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scan_id: str
    url_raw: str
    url_canonical: str
    risk_score: float
    label_result: Literal["normal", "phishing"]
    request_source: Literal["api", "cli"]
    model_version: str
    created_at: datetime

class ScanRequest(BaseModel):
    url: str
