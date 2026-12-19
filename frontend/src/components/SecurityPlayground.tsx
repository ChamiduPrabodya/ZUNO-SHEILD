
import { useState } from "react";
import {
  analyzeSecurity,
  type SecurityAnalysis,
} from "../services/api";

export default function SecurityPlayground() {
  const [prompt, setPrompt] = useState("");
  const [result, setResult] = useState<SecurityAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAnalyze() {
    if (!prompt.trim()) {
      setError("Please enter some text to analyze.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await analyzeSecurity(prompt);
      setResult(response.analysis);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  const decisionClass = result?.decision.toLowerCase();

  return (
    <section className="security-playground">
      <div className="playground-header">
        <div>
          <h2>Security Playground</h2>
          <p>
            Test prompts using the ZUNO Shield security engine.
          </p>
        </div>
        <span className="playground-version">Prototype v0.1.0</span>
      </div>

      <div className="playground-input">
        <label htmlFor="security-prompt">
          Enter text to analyze
        </label>

        <textarea
          id="security-prompt"
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          placeholder="Enter a prompt or message..."
          rows={6}
          maxLength={10000}
        />

        <div className="playground-actions">
          <span>{prompt.length}/10000 characters</span>

          <button
            onClick={handleAnalyze}
            disabled={loading || !prompt.trim()}
          >
            {loading ? "Analyzing..." : "Analyze Prompt"}
          </button>
        </div>
      </div>

      {error && (
        <div className="playground-error">
          {error}
        </div>
      )}

      {result && (
        <div className="analysis-result">
          <div className="result-heading">
            <h3>Analysis Result</h3>
            <span className={`decision-badge ${decisionClass}`}>
              {result.decision}
            </span>
          </div>

          <div className="risk-section">
            <div>
              <span>Risk Score</span>
              <strong>{result.risk_score}/100</strong>
            </div>

            <div className="risk-track">
              <div
                className="risk-fill"
                style={{ width: `${result.risk_score}%` }}
              />
            </div>
          </div>

          <div className="result-statistics">
            <div>
              <span>Threats</span>
              <strong>{result.threats.length}</strong>
            </div>

            <div>
              <span>Sensitive Data Findings</span>
              <strong>{result.sensitive_data.length}</strong>
            </div>

            <div>
              <span>Total Findings</span>
              <strong>{result.findings_count}</strong>
            </div>
          </div>

          {result.threats.length > 0 && (
            <div className="findings-section">
              <h4>Detected Threats</h4>
              {result.threats.map((threat, index) => (
                <div className="finding-item" key={index}>
                  <strong>{threat.type}</strong>
                  <span>{threat.severity}</span>
                  <p>{threat.description}</p>
                </div>
              ))}
            </div>
          )}

          {result.sensitive_data.length > 0 && (
            <div className="findings-section">
              <h4>Sensitive Data</h4>
              {result.sensitive_data.map((item, index) => (
                <div className="finding-item" key={index}>
                  <strong>{item.data_type}</strong>
                  <span>{item.severity}</span>
                  <p>{item.description}</p>
                </div>
              ))}
            </div>
          )}

          {result.findings_count === 0 && (
            <p className="no-findings">
              No threats or sensitive data were detected
              by the current rules.
            </p>
          )}

          <p className="engine-information">
            Engine: {result.engine} · Version: {result.version}
          </p>
        </div>
      )}
    </section>
  );
}
