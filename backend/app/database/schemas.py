from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

AdminRole = Literal["platform_admin", "organization_owner", "security_administrator", "viewer"]


class AdminLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class AdminCreate(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=256)
    role: AdminRole


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class OrganizationUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class OrganizationStatus(BaseModel):
    status: Literal["active", "suspended"]


class Organization(BaseModel):
    id: str
    name: str
    slug: str
    status: Literal["active", "suspended"]
    created_at: datetime


class Administrator(BaseModel):
    id: str
    organization_id: str | None
    email: str
    role: AdminRole
    status: Literal["active", "disabled"]
    created_at: datetime


class ChatbotInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)
    environment: Literal["Development", "Staging", "Production"] = "Development"
    provider: str = Field(default="Mock provider", max_length=80)
    model: str = Field(default="university-demo-v1", max_length=100)
    integration_method: Literal["ZUNO Gateway", "OpenAI-compatible", "Custom endpoint"] = "ZUNO Gateway"
    backend_endpoint: HttpUrl | None = None
    status: Literal["active", "inactive"] = "active"
    trusted_issuer: str = Field(default="", max_length=200)
    identity_audience: str = Field(default="urn:zuno:gateway", min_length=4, max_length=200)


class Chatbot(BaseModel):
    id: str
    organization_id: str
    organization: str
    name: str
    description: str
    environment: str
    provider: str
    model: str
    integration_method: str
    backend_endpoint: str | None
    status: str
    trusted_issuer: str
    identity_audience: str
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
