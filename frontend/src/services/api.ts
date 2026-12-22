
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

let sessionToken: string | null = null;
export function setSessionToken(token: string | null) { sessionToken = token; }
export interface SessionAdministrator { id: string; organization_id: string | null; email: string; role: string; status: string; created_at: string; }
export async function login(email: string, password: string): Promise<SessionAdministrator> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(body?.detail || `Sign in failed: ${response.status}`);
  setSessionToken(body.access_token);
  return body.administrator;
}
export const logout = () => setSessionToken(null);

export interface SystemStatus {
  platform: string;
  version: string;
  environment: string;
  status: string;
  services: {
    api_gateway: string;
    security_core: string;
    database: string;
    ai_provider: string;
  };
  message: string;
}

export async function getSystemStatus(): Promise<SystemStatus> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/system/status`
  );

  if (!response.ok) {
    throw new Error(`Backend request failed: ${response.status}`);
  }

  return response.json();
}

export interface SecurityAnalysis {
  decision: "ALLOW" | "BLOCK" | "REDACT" | "REVIEW";
  risk_score: number;

  threats: {
    type: string;
    severity: string;
    description: string;
  }[];

  sensitive_data: {
    type: string;
    data_type: string;
    severity: string;
    description: string;
  }[];

  redacted_text: string | null;

  findings_count: number;
  engine: string;
  version: string;
}

export interface SecurityAnalysisResponse {
  success: boolean;
  analysis: SecurityAnalysis;
}

export async function analyzeSecurity(
  text: string
): Promise<SecurityAnalysisResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/security/analyze`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ text }),
    }
  );

  if (!response.ok) {
    throw new Error(`Security analysis failed: ${response.status}`);
  }

  return response.json();
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", Accept: "application/json", ...(sessionToken ? { Authorization: `Bearer ${sessionToken}` } : {}), ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || `Request failed: ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

export interface Chatbot {
  id: string;
  name: string;
  organization: string;
  organization_id: string;
  trusted_issuer: string;
  identity_audience: string;
  description: string;
  environment: "Development" | "Staging" | "Production";
  provider: string;
  model: string;
  integration_method: "ZUNO Gateway" | "OpenAI-compatible" | "Custom endpoint";
  backend_endpoint: string | null;
  status: "active" | "inactive";
  created_at: string;
  integration_status: string;
  request_count: number;
}

export type ChatbotInput = Omit<Chatbot, "id" | "created_at" | "integration_status" | "request_count" | "organization" | "organization_id">;
export type Decision = "ALLOW" | "BLOCK" | "REDACT" | "REVIEW";

export interface SecurityEvent {
  id: string;
  organization_id: string;
  chatbot_id: string;
  chatbot_name: string;
  timestamp: string;
  category: string;
  severity: string;
  decision: Decision;
  risk_score: number;
  reason: string;
  latency_ms: number;
  user_id_masked: string | null;
}

export interface MonitoringSummary {
  registered_chatbots: number;
  active_chatbots: number;
  requests_processed: number;
  threats_detected: number;
  requests_blocked: number;
  requests_for_review: number;
  redacted_responses: number;
  average_gateway_latency_ms: number;
  threat_distribution: Record<string, number>;
}

export interface PolicyConfig {
  prompt_injection: boolean;
  data_exfiltration: boolean;
  malicious_input: boolean;
  response_inspection: boolean;
  redact_sensitive_data: boolean;
  allow_tools: string[];
  requests_per_minute: number;
  block_threshold: number;
  review_threshold: number;
}

export interface GatewayResult {
  success: boolean;
  decision: Decision;
  response: string | null;
  risk_score: number;
  category: string;
  reason: string;
  matched_rules: string[];
  redacted_output: string | null;
  processing_ms: number;
  event: SecurityEvent;
  provider: string;
}

export interface Integration {
  id: string;
  name: string;
  kind: string;
  status: string;
  details: string;
}

export interface Settings {
  organization_name: string;
  audit_retention_days: number;
  gateway_environment: "Development" | "Staging" | "Production";
  credentials_mode: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  status: "active" | "suspended";
  created_at: string;
}

export const getOrganizations = () => request<Organization[]>("/api/v1/organizations");
export const createOrganization = (name: string, slug: string) => request<Organization>("/api/v1/organizations", { method: "POST", body: JSON.stringify({ name, slug }) });
export const setOrganizationStatus = (id: string, status: Organization["status"]) => request<Organization>(`/api/v1/organizations/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
export const createOrganizationOwner = (id: string, email: string, password: string) => request<SessionAdministrator>(`/api/v1/organizations/${id}/administrators`, { method: "POST", body: JSON.stringify({ email, password, role: "organization_owner" }) });

export const getChatbots = () => request<Chatbot[]>("/api/v1/chatbots");
export const createChatbot = (value: ChatbotInput) => request<Chatbot>("/api/v1/chatbots", { method: "POST", body: JSON.stringify(value) });
export const updateChatbot = (id: string, value: ChatbotInput) => request<Chatbot>(`/api/v1/chatbots/${id}`, { method: "PUT", body: JSON.stringify(value) });
export const deleteChatbot = (id: string) => request<void>(`/api/v1/chatbots/${id}`, { method: "DELETE" });
export const setChatbotStatus = (id: string, status: "active" | "inactive") => request<Chatbot>(`/api/v1/chatbots/${id}/status?status=${status}`, { method: "PATCH" });
export const getMonitoringSummary = () => request<MonitoringSummary>("/api/v1/monitoring/summary");
export const getEvents = (query = "") => request<SecurityEvent[]>(`/api/v1/monitoring/events${query ? `?${query}` : ""}`);
export const getAuditLogs = (query = "") => request<SecurityEvent[]>(`/api/v1/audit-logs${query ? `?${query}` : ""}`);
export const getPolicy = (id: string) => request<PolicyConfig>(`/api/v1/chatbots/${id}/policy`);
export const savePolicy = (id: string, policy: PolicyConfig) => request<PolicyConfig>(`/api/v1/chatbots/${id}/policy`, { method: "PUT", body: JSON.stringify(policy) });
export const getIntegrations = () => request<Integration[]>("/api/v1/integrations");
export const testIntegration = (provider: string) => request<{ connected: boolean; provider: string; message: string }>("/api/v1/integrations/test", { method: "POST", body: JSON.stringify({ provider }) });
export const createDemoIdentityAssertion = (chatbotId: string, studentId: string, requestId: string) => request<{ assertion: string; request_id: string; expires_at: number; issuer: string }>(`/api/v1/dev/identity-assertions/${chatbotId}`, { method: "POST", body: JSON.stringify({ student_id: studentId, request_id: requestId }) });
export const sendGatewayMessage = (chatbotId: string, message: string, assertion: string, requestId: string) => request<GatewayResult>(`/api/v1/gateway/${chatbotId}/chat`, { method: "POST", headers: { "X-ZUNO-Identity-Assertion": assertion, "X-ZUNO-Request-Id": requestId }, body: JSON.stringify({ message }) });
export const getSettings = () => request<Settings>("/api/v1/settings");
export const saveSettings = (settings: Settings) => request<Settings>("/api/v1/settings", { method: "PUT", body: JSON.stringify({ organization_name: settings.organization_name, audit_retention_days: settings.audit_retention_days, gateway_environment: settings.gateway_environment }) });
