
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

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
