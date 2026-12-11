from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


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

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()


class ScanRequest(BaseModel):
    url: str = Field(max_length=2048)


class KeyFeature(BaseModel):
    feature: str
    value: float
    importance: float


class ScanExplanationResponse(ScanResponse):
    key_features: list[KeyFeature]
