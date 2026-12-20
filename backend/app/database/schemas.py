from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class ChatbotInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    organization: str = Field(min_length=2, max_length=120)
    organization_id: str = Field(default="", min_length=0, max_length=120)
    trusted_issuer: str = Field(default="", max_length=200)
    identity_audience: str = Field(default="urn:zuno:gateway", min_length=4, max_length=200)
    description: str = Field(default="", max_length=500)
    environment: Literal["Development", "Staging", "Production"] = "Development"
    provider: str = Field(default="Mock provider", max_length=80)
    model: str = Field(default="university-demo-v1", max_length=100)
    integration_method: Literal["ZUNO Gateway", "OpenAI-compatible", "Custom endpoint"] = "ZUNO Gateway"
    backend_endpoint: HttpUrl | None = None
    status: Literal["active", "inactive"] = "active"


class Chatbot(ChatbotInput):
    id: str
    created_at: datetime
    integration_status: str = "Configured"
    request_count: int = 0


class DemoIdentityRequest(BaseModel):
    student_id: str = Field(min_length=3, max_length=80)
    request_id: str = Field(min_length=16, max_length=80)


class PolicyConfig(BaseModel):
    prompt_injection: bool = True
    data_exfiltration: bool = True
    malicious_input: bool = True
    response_inspection: bool = True
    redact_sensitive_data: bool = True
    allow_tools: list[str] = Field(default_factory=lambda: [
        "get_student_timetable", "get_student_courses", "get_student_fee_balance",
        "get_student_attendance", "get_student_results",
    ])
    requests_per_minute: int = Field(default=60, ge=1, le=1000)
    block_threshold: int = Field(default=70, ge=1, le=100)
    review_threshold: int = Field(default=35, ge=0, le=99)


class GatewayRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)


class SecurityEvent(BaseModel):
    id: str
    organization_id: str
    chatbot_id: str
    chatbot_name: str
    timestamp: datetime
    category: str
    severity: str
    decision: str
    risk_score: int
    reason: str
    latency_ms: float
    user_id_masked: str | None = None
