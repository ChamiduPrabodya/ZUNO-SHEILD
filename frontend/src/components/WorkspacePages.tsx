import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Activity, CircleAlert, LoaderCircle, RefreshCw, Save, ShieldAlert, ShieldCheck, Trash2 } from "lucide-react";
import {
  createChatbot, createDemoIdentityAssertion, deleteChatbot, getAuditLogs, getChatbots, getEvents, getIntegrations,
  getMonitoringSummary, getPolicy, getSettings, savePolicy, saveSettings, sendGatewayMessage,
  setChatbotStatus, testIntegration, updateChatbot,
  type Chatbot, type ChatbotInput, type Integration, type MonitoringSummary,
  type PolicyConfig, type SecurityEvent, type Settings,
} from "../services/api";
import SecurityPlayground from "./SecurityPlayground";

type PageName = "Overview" | "My Chatbots" | "Integrations" | "Security Playground" | "Security Policies" | "Threat Monitoring" | "Audit Logs" | "Settings";

export default function WorkspacePages({ page }: { page: PageName }) {
  if (page === "Security Playground") return <SecurityPlayground />;
  if (page === "My Chatbots") return <ChatbotsPage />;
  if (page === "Integrations") return <IntegrationsPage />;
  if (page === "Security Policies") return <PoliciesPage />;
  if (page === "Threat Monitoring") return <EventsPage audit={false} />;
  if (page === "Audit Logs") return <EventsPage audit />;
  if (page === "Settings") return <SettingsPage />;
  return <OverviewPage />;
}

function PageHeading({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <div className="workspace-heading"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function useLoad<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try { setData(await load()); } catch (e) { setError(e instanceof Error ? e.message : "Unable to load data."); }
    finally { setLoading(false); }
  }, [load]);
  useEffect(() => {
    let active = true;
    void load().then((value) => { if (active) setData(value); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : "Unable to load data."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [load]);
  return { data, error, loading, refresh, setData };
}

function LoadState({ loading, error, onRetry }: { loading: boolean; error: string; onRetry: () => void }) {
  if (loading) return <div className="workspace-message"><LoaderCircle className="spin" size={18} /> Loading live backend data…</div>;
  if (error) return <div className="workspace-message error"><CircleAlert size={18} /> {error} <button className="secondary-button" onClick={onRetry}>Retry</button></div>;
  return null;
}

function OverviewPage() {
  const summary = useLoad<MonitoringSummary>(getMonitoringSummary);
  const events = useLoad<SecurityEvent[]>(() => getEvents("limit=8"));
  const bots = useLoad<Chatbot[]>(getChatbots);
  const values = summary.data;
  const metrics = [
    ["Registered chatbots", values?.registered_chatbots ?? 0, "blue"],
    ["Active chatbots", values?.active_chatbots ?? 0, "green"],
    ["Requests processed", values?.requests_processed ?? 0, "blue"],
    ["Threats detected", values?.threats_detected ?? 0, "orange"],
    ["Requests blocked", values?.requests_blocked ?? 0, "red"],
    ["Needs review", values?.requests_for_review ?? 0, "orange"],
    ["Redacted responses", values?.redacted_responses ?? 0, "purple"],
    ["Gateway latency", `${values?.average_gateway_latency_ms ?? 0} ms`, "blue"],
  ];
  const distribution = Object.entries(values?.threat_distribution ?? {}).filter(([category]) => category !== "NORMAL_REQUEST");
  const maxThreatCount = Math.max(1, ...distribution.map(([, count]) => count));
  return <div className="page-content">
    <PageHeading eyebrow="LIVE SECURITY OVERVIEW" title="Welcome to ZUNO Shield" description="Backend-derived activity across your registered chatbots." />
    <div className="prototype-notice"><Activity size={18} /><div><strong>Prototype environment</strong><p>Counts and events come from this backend’s SQLite event log. No generated dashboard metrics are shown.</p></div></div>
    {(summary.loading || summary.error) && <LoadState loading={summary.loading} error={summary.error} onRetry={() => void summary.refresh()} />}
    <section className="workspace-metrics">{metrics.map(([label, value, color]) => <div className="workspace-metric" key={String(label)}><span>{label}</span><strong className={String(color)}>{value}</strong></div>)}</section>
    <div className="workspace-grid">
      <section className="panel workspace-panel"><div className="panel-header"><div><h2>Recent security events</h2><p>Recorded requests from the gateway</p></div><button className="secondary-button" onClick={() => void events.refresh()}><RefreshCw size={15} /> Refresh</button></div>
        <LoadState loading={events.loading} error={events.error} onRetry={() => void events.refresh()} />{events.data && <EventTable events={events.data} />}
      </section>
      <section className="panel workspace-panel"><div className="panel-header"><div><h2>Registered chatbots</h2><p>Current chatbot registry</p></div></div>
        <LoadState loading={bots.loading} error={bots.error} onRetry={() => void bots.refresh()} />{bots.data?.length ? bots.data.map((bot) => <div className="compact-bot" key={bot.id}><span className="app-avatar">{bot.name.slice(0, 2).toUpperCase()}</span><div><strong>{bot.name}</strong><small>{bot.organization} · {bot.environment}</small></div><Status value={bot.status} /></div>) : !bots.loading && !bots.error && <Empty>No chatbots registered yet.</Empty>}
      </section>
    </div>
    <section className="panel workspace-panel"><div className="panel-header"><div><h2>Threat distribution</h2><p>Actual event counts by detected category</p></div></div>{distribution.length ? <div className="distribution-list">{distribution.map(([category, count]) => <div className="distribution-row" key={category}><div><strong>{category.replaceAll("_", " ")}</strong><span>{count}</span></div><div className="distribution-track"><i style={{ width: `${Math.max(3, count / maxThreatCount * 100)}%` }} /></div></div>)}</div> : <Empty>No threat categories have been recorded yet.</Empty>}</section>
  </div>;
}

const emptyBot: ChatbotInput = { name: "", organization: "", organization_id: "", trusted_issuer: "urn:zuno:local-demo-university", identity_audience: "urn:zuno:gateway", description: "", environment: "Development", provider: "Mock provider", model: "university-demo-v1", integration_method: "ZUNO Gateway", backend_endpoint: null, status: "active" };

function ChatbotsPage() {
  const state = useLoad<Chatbot[]>(getChatbots);
  const [form, setForm] = useState<ChatbotInput>(emptyBot);
  const [editing, setEditing] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [chatId, setChatId] = useState("");
  const [studentId, setStudentId] = useState("S1001");
  const [message, setMessage] = useState("What is my examination timetable?");
  const [gatewayOutput, setGatewayOutput] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setNotice("");
    try { if (editing) await updateChatbot(editing, form); else await createChatbot(form); setForm(emptyBot); setEditing(null); setNotice("Chatbot saved."); await state.refresh(); }
    catch (e) { setNotice(e instanceof Error ? e.message : "Could not save chatbot."); } finally { setBusy(false); }
  }
  function edit(bot: Chatbot) { setEditing(bot.id); setForm({ name: bot.name, organization: bot.organization, organization_id: bot.organization_id, trusted_issuer: bot.trusted_issuer, identity_audience: bot.identity_audience, description: bot.description, environment: bot.environment, provider: bot.provider, model: bot.model, integration_method: bot.integration_method, backend_endpoint: bot.backend_endpoint, status: bot.status }); }
  return <div className="page-content"><PageHeading eyebrow="CHATBOT REGISTRY" title="My Chatbots" description="Register the existing chatbot that will send requests through the ZUNO gateway." />
    <section className="panel workspace-panel"><div className="panel-header"><div><h2>{editing ? "Edit chatbot" : "Register a chatbot"}</h2><p>Provider secrets are not accepted or stored by this prototype.</p></div></div>
      <form className="workspace-form" onSubmit={(e) => void submit(e)}>
        <label>Chatbot name<input required minLength={2} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
        <label>Organization<input required minLength={2} value={form.organization} onChange={(e) => setForm({ ...form, organization: e.target.value })} /></label>
        <label>Organization ID<input required minLength={2} value={form.organization_id} placeholder="org-university" onChange={(e) => setForm({ ...form, organization_id: e.target.value })} /></label>
        <label>Trusted identity issuer<input required value={form.trusted_issuer} onChange={(e) => setForm({ ...form, trusted_issuer: e.target.value })} /></label>
        <label>Assertion audience<input required value={form.identity_audience} onChange={(e) => setForm({ ...form, identity_audience: e.target.value })} /></label>
        <label>Description<input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
        <label>Environment<select value={form.environment} onChange={(e) => setForm({ ...form, environment: e.target.value as ChatbotInput["environment"] })}><option>Development</option><option>Staging</option><option>Production</option></select></label>
        <label>AI provider<input value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })} /></label>
        <label>AI model<input value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })} /></label>
        <label>Integration method<select value={form.integration_method} onChange={(e) => setForm({ ...form, integration_method: e.target.value as ChatbotInput["integration_method"] })}><option>ZUNO Gateway</option><option>OpenAI-compatible</option><option>Custom endpoint</option></select></label>
        <label>Backend endpoint (optional)<input type="url" value={form.backend_endpoint ?? ""} placeholder="https://…" onChange={(e) => setForm({ ...form, backend_endpoint: e.target.value || null })} /></label>
        <label>Status<select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as ChatbotInput["status"] })}><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
        <div className="form-actions"><button className="primary-button" disabled={busy}><Save size={16} />{busy ? "Saving…" : editing ? "Save changes" : "Register chatbot"}</button>{editing && <button type="button" className="secondary-button" onClick={() => { setEditing(null); setForm(emptyBot); }}>Cancel</button>}</div>
      </form>{notice && <p className="inline-notice">{notice}</p>}
    </section>
    <section className="panel workspace-panel"><div className="panel-header"><div><h2>Registered chatbots</h2><p>Persistent local SQLite records</p></div><button className="secondary-button" onClick={() => void state.refresh()}><RefreshCw size={15} /> Refresh</button></div>
      <LoadState loading={state.loading} error={state.error} onRetry={() => void state.refresh()} />
      {state.data?.length ? <div className="chatbot-list">{state.data.map((bot) => <div className="chatbot-card" key={bot.id}><div className="chatbot-card-head"><div><h3>{bot.name}</h3><p>{bot.organization} · {bot.environment} · {bot.provider} / {bot.model}</p><code>{bot.id}</code></div><Status value={bot.status} /></div><p>{bot.description || "No description provided."}</p><div className="chatbot-meta"><span>Integration: {bot.integration_method}</span><span>Requests: {bot.request_count}</span><span>Status: {bot.integration_status}</span></div><div className="form-actions"><button className="secondary-button" onClick={() => edit(bot)}>Edit</button><button className="secondary-button" onClick={async () => { const next = bot.status === "active" ? "inactive" : "active"; await setChatbotStatus(bot.id, next); await state.refresh(); }}>{bot.status === "active" ? "Deactivate" : "Activate"}</button><button className="danger-button" onClick={async () => { if (window.confirm(`Delete ${bot.name}?`)) { await deleteChatbot(bot.id); await state.refresh(); } }}><Trash2 size={15} /> Delete</button></div></div>)}</div> : !state.loading && !state.error && <Empty>No chatbots registered. Register one above to enable the gateway demo.</Empty>}
    </section>
    <section className="panel workspace-panel"><div className="panel-header"><div><h2>Try the university gateway</h2><p>Uses the opt-in local issuer to sign an assertion for synthetic records. This is not real university authentication.</p></div></div>
      <div className="gateway-demo"><label>Chatbot<select value={chatId} onChange={(e) => setChatId(e.target.value)}><option value="">Choose chatbot</option>{state.data?.map((bot) => <option value={bot.id} key={bot.id}>{bot.name}</option>)}</select></label><label>Test student<select value={studentId} onChange={(e) => setStudentId(e.target.value)}><option>S1001</option><option>S1002</option></select></label><label className="wide-field">Student message<input value={message} onChange={(e) => setMessage(e.target.value)} /></label><button className="primary-button" disabled={!chatId} onClick={async () => { try { const requestId = crypto.randomUUID(); const signed = await createDemoIdentityAssertion(chatId, studentId, requestId); const result = await sendGatewayMessage(chatId, message, signed.assertion, signed.request_id); setGatewayOutput(`${result.decision}: ${result.response ?? result.reason} (${result.processing_ms} ms)`); } catch (e) { setGatewayOutput(e instanceof Error ? e.message : "Gateway failed."); } }}>Send through gateway</button></div>{gatewayOutput && <p className="inline-notice">{gatewayOutput}</p>}
    </section>
  </div>;
}

function IntegrationsPage() {
  const state = useLoad<Integration[]>(getIntegrations);
  const [result, setResult] = useState<Record<string, string> | null>(null);
  return <div className="page-content"><PageHeading eyebrow="CONNECTIONS" title="Integrations" description="Review provider and backend integration options. Status only reports verified local configuration." />
    <LoadState loading={state.loading} error={state.error} onRetry={() => void state.refresh()} />
    <div className="integration-grid">{state.data?.map((item) => <section className="panel workspace-panel" key={item.id}><div className="integration-head"><div><span>{item.kind}</span><h2>{item.name}</h2></div><Status value={item.status} /></div><p>{item.details}</p><button className="secondary-button" onClick={async () => { const res = await testIntegration(item.id === "mock-university" ? "mock" : item.id); setResult({ [item.id]: `${res.connected ? "Connected" : "Not connected"}: ${res.message}` }); }}><Activity size={15} /> Test connection</button>{result?.[item.id] && <p className="inline-notice">{result[item.id]}</p>}</section>)}</div>
    <section className="panel workspace-panel"><h2>Integration safety</h2><p>External OpenAI-compatible and custom endpoints are listed as unconfigured. No external connection is claimed or attempted until a backend adapter and server-side credentials are added.</p></section>
  </div>;
}

const toolChoices = ["get_student_timetable", "get_student_courses", "get_student_fee_balance", "get_student_attendance", "get_student_results"];
const defaultPolicy: PolicyConfig = { prompt_injection: true, data_exfiltration: true, malicious_input: true, response_inspection: true, redact_sensitive_data: true, allow_tools: toolChoices, requests_per_minute: 60, block_threshold: 70, review_threshold: 35 };

function PoliciesPage() {
  const bots = useLoad<Chatbot[]>(getChatbots);
  const [id, setId] = useState(""); const [policy, setPolicy] = useState(defaultPolicy); const [saving, setSaving] = useState(false); const [notice, setNotice] = useState("");
  const activeId = id || bots.data?.[0]?.id || "";
  useEffect(() => { if (!activeId) return; void getPolicy(activeId).then(setPolicy).catch((e: unknown) => setNotice(e instanceof Error ? e.message : "Unable to load policy.")); }, [activeId]);
  function toggle(key: keyof PolicyConfig) { setPolicy({ ...policy, [key]: !policy[key as keyof PolicyConfig] }); }
  return <div className="page-content"><PageHeading eyebrow="DETERMINISTIC CONTROLS" title="Security Policies" description="Configure enforcement per chatbot. Tool authorization remains server-side and cannot be overridden by the provider." />
    <section className="panel workspace-panel"><div className="policy-select"><label>Chatbot<select value={activeId} onChange={(e) => setId(e.target.value)}>{bots.data?.map((bot) => <option value={bot.id} key={bot.id}>{bot.name}</option>)}</select></label></div><LoadState loading={bots.loading} error={bots.error} onRetry={() => void bots.refresh()} />
      {bots.data?.length ? <><div className="policy-toggles">{([["prompt_injection", "Prompt injection detection"], ["data_exfiltration", "Data exfiltration detection"], ["malicious_input", "Malicious input detection"], ["response_inspection", "AI response inspection"], ["redact_sensitive_data", "Redact detected sensitive data"]] as [keyof PolicyConfig, string][]).map(([key, label]) => <label className="toggle-row" key={key}><span><strong>{label}</strong><small>Enforced by deterministic gateway rules.</small></span><input type="checkbox" checked={Boolean(policy[key])} onChange={() => toggle(key)} /></label>)}</div>
      <div className="workspace-form policy-numbers"><label>Requests per minute<input type="number" min="1" max="1000" value={policy.requests_per_minute} onChange={(e) => setPolicy({ ...policy, requests_per_minute: Number(e.target.value) })} /></label><label>Block risk threshold<input type="number" min="1" max="100" value={policy.block_threshold} onChange={(e) => setPolicy({ ...policy, block_threshold: Number(e.target.value) })} /></label><label>Review threshold<input type="number" min="0" max="99" value={policy.review_threshold} onChange={(e) => setPolicy({ ...policy, review_threshold: Number(e.target.value) })} /></label></div>
      <fieldset className="tool-permissions"><legend>Approved student tools</legend>{toolChoices.map((tool) => <label key={tool}><input type="checkbox" checked={policy.allow_tools.includes(tool)} onChange={() => setPolicy({ ...policy, allow_tools: policy.allow_tools.includes(tool) ? policy.allow_tools.filter((item) => item !== tool) : [...policy.allow_tools, tool] })} />{tool}</label>)}</fieldset>
      <button className="primary-button" disabled={saving} onClick={async () => { setSaving(true); setNotice(""); try { await savePolicy(activeId, policy); setNotice("Policy saved."); } catch (e) { setNotice(e instanceof Error ? e.message : "Could not save policy."); } finally { setSaving(false); } }}><Save size={15} />{saving ? "Saving…" : "Save policy"}</button>{notice && <p className="inline-notice">{notice}</p>}</> : !bots.loading && <Empty>Register a chatbot to configure policies.</Empty>}
    </section>
  </div>;
}

function EventsPage({ audit }: { audit: boolean }) {
  const bots = useLoad<Chatbot[]>(getChatbots); const [bot, setBot] = useState(""); const [category, setCategory] = useState(""); const [severity, setSeverity] = useState(""); const [decision, setDecision] = useState(""); const [dateFrom, setDateFrom] = useState(""); const [dateTo, setDateTo] = useState("");
  const loadEvents = useCallback(() => { const params = new URLSearchParams(); if (bot) params.set("chatbot_id", bot); if (category) params.set("category", category); if (severity) params.set("severity", severity); if (decision) params.set("decision", decision); if (dateFrom) params.set("date_from", dateFrom); if (dateTo) params.set("date_to", dateTo); params.set("limit", "250"); return audit ? getAuditLogs(params.toString()) : getEvents(params.toString()); }, [audit, bot, category, severity, decision, dateFrom, dateTo]);
  const state = useLoad<SecurityEvent[]>(loadEvents);
  const categories = [...new Set(state.data?.map((event) => event.category) ?? [])];
  return <div className="page-content"><PageHeading eyebrow={audit ? "INVESTIGATION RECORD" : "LIVE GATEWAY ACTIVITY"} title={audit ? "Audit Logs" : "Threat Monitoring"} description={audit ? "Stored decisions and performance records. Raw prompts and credentials are not retained." : "Events are recorded from actual gateway requests. Send demo requests from My Chatbots to populate this view."} />
    <div className="event-filters"><label>Chatbot<select value={bot} onChange={(e) => setBot(e.target.value)}><option value="">All chatbots</option>{bots.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><label>Category<select value={category} onChange={(e) => setCategory(e.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item}>{item}</option>)}</select></label><label>Severity<select value={severity} onChange={(e) => setSeverity(e.target.value)}><option value="">All severities</option>{["LOW", "MEDIUM", "HIGH", "CRITICAL"].map((item) => <option key={item}>{item}</option>)}</select></label><label>Decision<select value={decision} onChange={(e) => setDecision(e.target.value)}><option value="">All decisions</option>{["ALLOW", "BLOCK", "REDACT", "REVIEW"].map((item) => <option key={item}>{item}</option>)}</select></label><label>From<input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} /></label><label>To<input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} /></label><button className="secondary-button" onClick={() => void state.refresh()}><RefreshCw size={15} /> Refresh</button></div>
    <section className="panel workspace-panel"><LoadState loading={state.loading || bots.loading} error={state.error || bots.error} onRetry={() => void state.refresh()} />{state.data && <EventTable events={state.data} />}</section>
  </div>;
}

function SettingsPage() {
  const state = useLoad<Settings>(getSettings); const form = state.data; const [notice, setNotice] = useState("");
  return <div className="page-content"><PageHeading eyebrow="ORGANIZATION" title="Settings" description="Prototype organization and audit configuration. Administrative authentication and user management are not implemented yet." />
    <section className="panel workspace-panel"><LoadState loading={state.loading} error={state.error} onRetry={() => void state.refresh()} />{form && <><div className="workspace-form"><label>Organization name<input value={form.organization_name} onChange={(e) => state.setData({ ...form, organization_name: e.target.value })} /></label><label>Gateway environment<select value={form.gateway_environment} onChange={(e) => state.setData({ ...form, gateway_environment: e.target.value as Settings["gateway_environment"] })}><option>Development</option><option>Staging</option><option>Production</option></select></label><label>Audit retention (days)<input type="number" min={1} max={3650} value={form.audit_retention_days} onChange={(e) => state.setData({ ...form, audit_retention_days: Number(e.target.value) })} /></label></div><p className="settings-note"><ShieldCheck size={17} />{form.credentials_mode}</p><button className="primary-button" onClick={async () => { try { state.setData(await saveSettings(form)); setNotice("Settings saved."); } catch (e) { setNotice(e instanceof Error ? e.message : "Settings save failed."); } }}><Save size={15} /> Save settings</button>{notice && <p className="inline-notice">{notice}</p>}</>}</section>
    <section className="panel workspace-panel"><h2>Access and secret handling</h2><p>This prototype has no user accounts, API key issuance, or administrative authorization. Do not expose its management APIs to an untrusted network. Real provider credentials belong in a secret manager or backend environment, never in chatbot records.</p></section>
  </div>;
}

function EventTable({ events }: { events: SecurityEvent[] }) {
  if (!events.length) return <Empty>No gateway events recorded yet.</Empty>;
  return <div className="table-wrap"><table className="workspace-table"><thead><tr><th>EVENT</th><th>CHATBOT</th><th>SEVERITY</th><th>DECISION</th><th>RISK</th><th>LATENCY</th><th>TIME</th></tr></thead><tbody>{events.map((event) => <tr key={event.id}><td><strong>{event.category.replaceAll("_", " ")}</strong><small>{event.reason}</small></td><td>{event.chatbot_name}</td><td><Status value={event.severity} /></td><td><Status value={event.decision} /></td><td>{event.risk_score}</td><td>{event.latency_ms} ms</td><td>{new Date(event.timestamp).toLocaleString()}</td></tr>)}</tbody></table></div>;
}

function Status({ value }: { value: string }) {
  return <span className={`workspace-status ${value.toLowerCase().replaceAll(" ", "-")}`}>{value}</span>;
}
function Empty({ children }: { children: ReactNode }) { return <div className="workspace-empty"><ShieldAlert size={20} />{children}</div>; }
