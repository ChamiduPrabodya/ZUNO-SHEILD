import { useEffect, useState, type FormEvent } from "react";
import {
  Activity, Bell, ChevronDown, CircleHelp, FileText, FlaskConical,
  LayoutDashboard, Menu, PanelsTopLeft, Plug, Settings, ShieldCheck, SlidersHorizontal,
} from "lucide-react";
import { getSystemStatus, login, logout, type SessionAdministrator, type SystemStatus } from "./services/api";
import WorkspacePages from "./components/WorkspacePages";
import PlatformAdminWorkspace from "./components/PlatformAdminWorkspace";
import "./App.css";

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "My Chatbots", icon: PanelsTopLeft },
  { label: "Integrations", icon: Plug },
  { label: "Security Playground", icon: FlaskConical },
  { label: "Security Policies", icon: SlidersHorizontal },
  { label: "Threat Monitoring", icon: Activity },
  { label: "Audit Logs", icon: FileText },
  { label: "Settings", icon: Settings },
] as const;

function App() {
  const [activePage, setActivePage] = useState<(typeof navigation)[number]["label"]>("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [checking, setChecking] = useState(true);
  const [statusError, setStatusError] = useState("");
  const [admin, setAdmin] = useState<SessionAdministrator | null>(null);
  const [loginError, setLoginError] = useState("");
  const [signingIn, setSigningIn] = useState(false);

  async function submitLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setSigningIn(true); setLoginError("");
    try { setAdmin(await login(String(data.get("email") || ""), String(data.get("password") || ""))); }
    catch (error) { setLoginError(error instanceof Error ? error.message : "Unable to sign in."); }
    finally { setSigningIn(false); }
  }

  useEffect(() => {
    let active = true;
    void getSystemStatus().then((result) => { if (active) setStatus(result); })
      .catch((error: unknown) => { if (active) setStatusError(error instanceof Error ? error.message : "Backend unavailable"); })
      .finally(() => { if (active) setChecking(false); });
    return () => { active = false; };
  }, []);

  if (!admin) return <main className="login-shell"><form className="login-card" onSubmit={submitLogin}><div className="brand-icon"><ShieldCheck size={24} /></div><h1>Sign in to ZUNO Shield</h1><p>Use an organization administrator account provisioned by your platform administrator.</p><label>Email<input name="email" type="email" autoComplete="username" required /></label><label>Password<input name="password" type="password" autoComplete="current-password" required /></label>{loginError && <p className="login-error" role="alert">{loginError}</p>}<button type="submit" disabled={signingIn}>{signingIn ? "Signing in…" : "Sign in"}</button></form></main>;
  if (admin.role === "platform_admin") return <PlatformAdminWorkspace email={admin.email} onSignOut={() => { logout(); setAdmin(null); }} />;

  return <div className="app-shell">
    {sidebarOpen && <button className="mobile-overlay" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
    <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
      <div className="brand"><div className="brand-icon"><ShieldCheck size={24} /></div><div><div className="brand-name">ZUNO<span>SHIELD</span></div><div className="brand-caption">ONE SHIELD. EVERY AI.</div></div></div>
      <div className="sidebar-label">WORKSPACE</div>
      <nav className="sidebar-nav">{navigation.map(({ label, icon: Icon }) => <button key={label} className={`nav-item ${activePage === label ? "active" : ""}`} onClick={() => { setActivePage(label); setSidebarOpen(false); }}><Icon size={18} /><span>{label}</span>{label === "Threat Monitoring" && <span className="nav-live-dot" />}</button>)}</nav>
      <div className="sidebar-bottom"><div className="sidebar-demo"><ShieldCheck size={18} /><div><strong>{admin.role.replaceAll("_", " ")}</strong><small>{admin.organization_id || "Platform"}</small></div></div><button className="sidebar-user" onClick={() => { logout(); setAdmin(null); }}><div className="user-avatar">ZS</div><div><strong>{admin.email}</strong><small>Sign out</small></div><ChevronDown size={15} /></button></div>
    </aside>
    <main className="main-content">
      <header className="topbar"><div className="topbar-left"><button className="mobile-menu" aria-label="Open navigation" onClick={() => setSidebarOpen(true)}><Menu size={21} /></button><div className="breadcrumb"><span>Workspace</span><span className="breadcrumb-divider">/</span><strong>{activePage}</strong></div></div>
        <div className="topbar-actions"><div className={`system-pill ${statusError ? "offline" : ""}`}><span className="online-dot" />{checking ? "Checking backend…" : statusError ? "Backend offline" : status?.services.database === "operational" ? "Backend connected" : "Backend unavailable"}</div>
          <div className="notification-wrap"><button className="icon-button" aria-label="Notifications" onClick={() => setNotificationsOpen(!notificationsOpen)}><Bell size={19} /></button>{notificationsOpen && <div className="notification-popover"><strong>System notifications</strong><p>{statusError || status?.message || "Checking the backend status."}</p></div>}</div><button className="help-button" aria-label="Prototype information" title="Prototype: local SQLite and mock university provider"><CircleHelp size={18} /></button>
        </div>
      </header>
      <WorkspacePages page={activePage} />
      <footer className="footer"><span>© 2026 ZUNO Shield · One Shield. Every AI. Every Language.</span><span>Prototype v0.2.0</span></footer>
    </main>
  </div>;
}

export default App;
