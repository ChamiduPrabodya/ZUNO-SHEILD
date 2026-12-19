
import { useEffect, useState, type ReactNode } from "react";
import SecurityPlayground from "./components/SecurityPlayground";

import {
  ShieldCheck,
  LayoutDashboard,
  PanelsTopLeft,
  FlaskConical,
  SlidersHorizontal,
  Activity,
  FileText,
  Settings,
  Bell,
  ChevronDown,
  ArrowUpRight,
  ArrowDownRight,
  ShieldAlert,
  ShieldX,
  CheckCircle2,
  Clock3,
  Globe2,
  Server,
  Zap,
  Menu,
  X,
  CircleHelp,
} from "lucide-react";

import {
  getSystemStatus,
  type SystemStatus,
} from "./services/api";

import "./App.css";

// Navigation items
const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Applications", icon: PanelsTopLeft },
  { label: "Security Playground", icon: FlaskConical },
  { label: "Security Policies", icon: SlidersHorizontal },
  { label: "Threat Monitoring", icon: Activity },
  { label: "Audit Logs", icon: FileText },
];

// Illustrative sample data - not live security measurements
const events = [
  {
    type: "Prompt Injection",
    app: "Customer Support AI",
    severity: "High",
    action: "Blocked",
    time: "2 min ago",
  },
  {
    type: "Sensitive Data",
    app: "Finance Assistant",
    severity: "Medium",
    action: "Redacted",
    time: "8 min ago",
  },
  {
    type: "Normal Request",
    app: "Travel Assistant",
    severity: "Low",
    action: "Allowed",
    time: "12 min ago",
  },
  {
    type: "Jailbreak Attempt",
    app: "Customer Support AI",
    severity: "High",
    action: "Blocked",
    time: "18 min ago",
  },
  {
    type: "Normal Request",
    app: "Finance Assistant",
    severity: "Low",
    action: "Allowed",
    time: "25 min ago",
  },
];

const chartData = [
  { day: "Mon", value: 38 },
  { day: "Tue", value: 62 },
  { day: "Wed", value: 48 },
  { day: "Thu", value: 78 },
  { day: "Fri", value: 55 },
  { day: "Sat", value: 88 },
  { day: "Sun", value: 68 },
];

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);

  // Backend connection state
  const [systemStatus, setSystemStatus] =
    useState<SystemStatus | null>(null);

  const [backendLoading, setBackendLoading] = useState(true);
  const [backendError, setBackendError] = useState<string | null>(null);

  // Check the actual backend when the dashboard loads
  useEffect(() => {
    let active = true;

    async function checkBackend() {
      try {
        setBackendLoading(true);
        setBackendError(null);

        const data = await getSystemStatus();

        if (active) {
          setSystemStatus(data);
        }
      } catch (error) {
        if (active) {
          setBackendError(
            error instanceof Error
              ? error.message
              : "Unable to connect to the backend"
          );

          setSystemStatus(null);
        }
      } finally {
        if (active) {
          setBackendLoading(false);
        }
      }
    }

    checkBackend();

    return () => {
      active = false;
    };
  }, []);

  const isOverview = activePage === "Overview";

  const backendConnected =
    !backendLoading && !backendError && systemStatus !== null;

  return (
    <div className="app-shell">

      {/* Mobile overlay */}
      {sidebarOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`sidebar ${
          sidebarOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={24} />
          </div>

          <div>
            <div className="brand-name">
              ZUNO<span>SHIELD</span>
            </div>
            <div className="brand-caption">
              AI SECURITY PLATFORM
            </div>
          </div>

          <button
            className="mobile-close"
            aria-label="Close sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        {/* Workspace */}
        <div className="workspace">
          <div className="workspace-avatar">Z</div>

          <div className="workspace-info">
            <strong>ZUNO Workspace</strong>
            <span>Free prototype plan</span>
          </div>

          <ChevronDown size={16} />
        </div>

        <div className="nav-label">WORKSPACE</div>

        {/* Navigation */}
        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.label}
                className={`nav-item ${
                  activePage === item.label ? "active" : ""
                }`}
                onClick={() => {
                  setActivePage(item.label);
                  setSidebarOpen(false);
                }}
              >
                <Icon size={18} />

                <span>{item.label}</span>

                {item.label === "Threat Monitoring" && (
                  <span className="nav-count">3</span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Sidebar bottom */}
        <div className="sidebar-bottom">

          <div className="upgrade-card">
            <div className="upgrade-icon">
              <Zap size={18} />
            </div>

            <strong>
              Secure every AI interaction.
            </strong>

            <p>
              Explore the ZUNO Shield security engine
              and its capabilities.
            </p>

            <button
              onClick={() =>
                setActivePage("Security Playground")
              }
            >
              Open Playground
              <ArrowUpRight size={14} />
            </button>
          </div>

          <button className="nav-item">
            <CircleHelp size={18} />
            <span>Help & Documentation</span>
          </button>

          <button
            className="nav-item"
            onClick={() => setActivePage("Settings")}
          >
            <Settings size={18} />
            <span>Settings</span>
          </button>

          <div className="user-profile">
            <div className="user-avatar">ZU</div>

            <div className="user-info">
              <strong>Workspace Admin</strong>
              <span>Administrator</span>
            </div>

            <ChevronDown size={16} />
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="main-content">

        {/* Top navigation */}
        <header className="topbar">
          <div className="topbar-left">

            <button
              className="mobile-menu"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={21} />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-divider">/</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-actions">

            {/* Real backend connection indicator */}
            <div className="system-pill">
              <span className="online-dot" />

              {backendLoading
                ? "Checking backend..."
                : backendError
                  ? "Backend offline"
                  : backendConnected
                    ? "Backend connected"
                    : "Backend unavailable"}
            </div>

            {/* Notifications */}
            <div className="notification-wrap">
              <button
                className="icon-button"
                aria-label="Notifications"
                onClick={() =>
                  setNotificationsOpen(!notificationsOpen)
                }
              >
                <Bell size={19} />
                <span className="notification-dot" />
              </button>

              {notificationsOpen && (
                <div className="notification-popover">
                  <strong>Notifications</strong>
                  <p>
                    Your ZUNO prototype is ready for testing.
                  </p>
                  <p>No new system alerts.</p>
                </div>
              )}
            </div>

            <button
              className="help-button"
              aria-label="Help"
            >
              <CircleHelp size={18} />
            </button>
          </div>
        </header>

        {/* Security Playground page */}
        {activePage === "Security Playground" ? (

          <div className="page-content">
            <SecurityPlayground />
          </div>

        ) : isOverview ? (

          /* Overview page */
          <div className="page-content">

            {/* Page heading */}
            <div className="page-heading">
              <div>
                <div className="eyebrow">
                  SECURITY OVERVIEW
                </div>

                <h1>Welcome to ZUNO Shield</h1>

                <p>
                  Monitor and protect your AI applications
                  from a single security platform.
                </p>
              </div>

              <button className="date-button">
                <Clock3 size={16} />
                Last 7 days
                <ChevronDown size={15} />
              </button>
            </div>

            {/* Backend connection panel */}
            <div className="backend-status-panel">
              <div>
                <strong>ZUNO Backend Connection</strong>

                <p>
                  {backendLoading
                    ? "Checking backend connection..."
                    : backendError
                      ? backendError
                      : systemStatus?.message}
                </p>
              </div>

              <span
                className={`backend-status-indicator ${
                  backendLoading
                    ? "checking"
                    : backendError
                      ? "offline"
                      : "online"
                }`}
              >
                {backendLoading
                  ? "CHECKING"
                  : backendError
                    ? "OFFLINE"
                    : "CONNECTED"}
              </span>
            </div>

            {/* Backend service statuses */}
            {systemStatus && (
              <div className="backend-services">
                <p>
                  API Gateway:{" "}
                  {systemStatus.services.api_gateway}
                </p>

                <p>
                  Security Core:{" "}
                  {systemStatus.services.security_core}
                </p>

                <p>
                  Database:{" "}
                  {systemStatus.services.database}
                </p>

                <p>
                  AI Provider:{" "}
                  {systemStatus.services.ai_provider}
                </p>
              </div>
            )}

            {/* Prototype notice */}
            <div className="prototype-notice">
              <span className="notice-icon">
                <Activity size={17} />
              </span>

              <div>
                <strong>Prototype environment</strong>

                <p>
                  Dashboard figures below are illustrative
                  sample data, not live security measurements.
                </p>
              </div>
            </div>

            {/* Statistics */}
            <section className="stats-grid">

              <StatCard
                label="Requests inspected"
                value="12,840"
                change="+12.8%"
                positive
                icon={<Activity size={19} />}
                color="blue"
              />

              <StatCard
                label="Threats detected"
                value="284"
                change="+8.2%"
                positive={false}
                icon={<ShieldAlert size={19} />}
                color="orange"
              />

              <StatCard
                label="Requests blocked"
                value="196"
                change="+5.4%"
                positive={false}
                icon={<ShieldX size={19} />}
                color="red"
              />

              <StatCard
                label="Requests allowed"
                value="12,356"
                change="+14.2%"
                positive
                icon={<CheckCircle2 size={19} />}
                color="green"
              />

            </section>

            {/* Dashboard charts */}
            <section className="dashboard-grid">

              {/* Security activity */}
              <div className="panel traffic-panel">

                <div className="panel-header">
                  <div>
                    <h2>Security activity</h2>
                    <p>
                      Illustrative request activity over
                      the last 7 days
                    </p>
                  </div>

                  <button className="select-button">
                    This week
                    <ChevronDown size={14} />
                  </button>
                </div>

                <div className="chart-legend">
                  <span>
                    <i className="legend-blue" />
                    Requests inspected
                  </span>

                  <span>
                    <i className="legend-orange" />
                    Threats detected
                  </span>
                </div>

                <div className="chart">

                  <div className="chart-y-labels">
                    <span>100</span>
                    <span>75</span>
                    <span>50</span>
                    <span>25</span>
                    <span>0</span>
                  </div>

                  <div className="chart-area">

                    <div className="chart-grid-lines">
                      <i />
                      <i />
                      <i />
                      <i />
                      <i />
                    </div>

                    <div className="chart-bars">
                      {chartData.map((item) => (
                        <div
                          className="chart-column"
                          key={item.day}
                        >
                          <div className="bar-pair">
                            <div
                              className="bar bar-blue"
                              style={{
                                height: `${item.value}%`,
                              }}
                            />

                            <div
                              className="bar bar-orange"
                              style={{
                                height: `${Math.max(
                                  10,
                                  item.value * 0.25
                                )}%`,
                              }}
                            />
                          </div>

                          <span>{item.day}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Threat distribution */}
              <div className="panel distribution-panel">

                <div className="panel-header">
                  <div>
                    <h2>Threat distribution</h2>
                    <p>Sample threat categories</p>
                  </div>

                  <button className="more-button">
                    •••
                  </button>
                </div>

                <div className="distribution-visual">
                  <div className="donut">
                    <div className="donut-inner">
                      <strong>284</strong>
                      <span>Threats</span>
                    </div>
                  </div>
                </div>

                <div className="threat-legend">
                  <Legend
                    color="purple"
                    label="Prompt injection"
                    value="42%"
                  />

                  <Legend
                    color="orange"
                    label="Jailbreak attempts"
                    value="28%"
                  />

                  <Legend
                    color="blue"
                    label="Sensitive data"
                    value="20%"
                  />

                  <Legend
                    color="gray"
                    label="Other threats"
                    value="10%"
                  />
                </div>
              </div>
            </section>

            {/* Recent events */}
            <section className="panel events-panel">

              <div className="panel-header">
                <div>
                  <h2>Recent security events</h2>
                  <p>
                    Sample activity across AI applications
                  </p>
                </div>

                <button
                  className="view-all"
                  onClick={() => setActivePage("Audit Logs")}
                >
                  View all events
                  <ArrowUpRight size={15} />
                </button>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>EVENT</th>
                      <th>APPLICATION</th>
                      <th>SEVERITY</th>
                      <th>DECISION</th>
                      <th>TIME</th>
                    </tr>
                  </thead>

                  <tbody>
                    {events.map((event, index) => (
                      <tr key={index}>
                        <td>
                          <span className="event-name">
                            {event.type}
                          </span>
                        </td>

                        <td>{event.app}</td>

                        <td>
                          <span
                            className={`severity ${event.severity.toLowerCase()}`}
                          >
                            {event.severity}
                          </span>
                        </td>

                        <td>
                          <span
                            className={`decision ${event.action.toLowerCase()}`}
                          >
                            {event.action}
                          </span>
                        </td>

                        <td className="event-time">
                          {event.time}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Bottom dashboard panels */}
            <div className="bottom-grid">

              {/* Connected applications */}
              <div className="panel app-panel">

                <div className="panel-header">
                  <div>
                    <h2>Connected applications</h2>
                    <p>Sample application records</p>
                  </div>

                  <button
                    className="view-all"
                    onClick={() =>
                      setActivePage("Applications")
                    }
                  >
                    View all
                    <ArrowUpRight size={15} />
                  </button>
                </div>

                <Application
                  name="Customer Support AI"
                  type="Customer service"
                  initials="CS"
                />

                <Application
                  name="Finance Assistant"
                  type="Financial services"
                  initials="FA"
                />

                <Application
                  name="Travel Assistant"
                  type="Travel & tourism"
                  initials="TA"
                />
              </div>

              {/* System status */}
              <div className="panel status-panel">

                <div className="panel-header">
                  <div>
                    <h2>System status</h2>
                    <p>Backend service indicators</p>
                  </div>

                  <span
                    className={`status-live ${
                      backendConnected ? "" : "status-demo"
                    }`}
                  >
                    <i />
                    {backendLoading
                      ? "CHECKING"
                      : backendConnected
                        ? "CONNECTED"
                        : "OFFLINE"}
                  </span>
                </div>

                <StatusRow
                  icon={<Server size={17} />}
                  label="API Gateway"
                  status={
                    systemStatus?.services.api_gateway ===
                    "operational"
                      ? "Operational"
                      : backendLoading
                        ? "Checking"
                        : "Unavailable"
                  }
                />

                <StatusRow
                  icon={<ShieldCheck size={17} />}
                  label="Security Core"
                  status={
                    systemStatus?.services.security_core ===
                    "operational"
                      ? "Operational"
                      : backendLoading
                        ? "Checking"
                        : "Unavailable"
                  }
                />

                <StatusRow
                  icon={<Globe2 size={17} />}
                  label="Provider Adapter"
                  status={
                    systemStatus?.services.ai_provider ===
                    "operational"
                      ? "Operational"
                      : "Not configured"
                  }
                />
              </div>
            </div>

            {/* Footer */}
            <footer className="footer">
              <span>
                © 2026 ZUNO Shield. Universal AI Application Security.
              </span>

              <span>Prototype v0.1.0</span>
            </footer>
          </div>

        ) : (

          /* Other workspace pages */
          <div className="page-content placeholder-page">

            <div className="eyebrow">
              ZUNO SHIELD WORKSPACE
            </div>

            <h1>{activePage}</h1>

            <p>
              This module is part of the ZUNO Shield
              prototype roadmap.
            </p>

            <div className="panel coming-soon">

              <div className="coming-icon">
                <ShieldCheck size={28} />
              </div>

              <h2>{activePage} module</h2>

              <p>
                We're building this module step by step.
                The dashboard is ready; the next stage
                will connect this section to the ZUNO
                Security Core API.
              </p>

              <button
                className="primary-button"
                onClick={() => setActivePage("Overview")}
              >
                Back to overview
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

// Statistics card
function StatCard({
  label,
  value,
  change,
  positive,
  icon,
  color,
}: {
  label: string;
  value: string;
  change: string;
  positive: boolean;
  icon: ReactNode;
  color: string;
}) {
  return (
    <div className="stat-card">

      <div className="stat-top">
        <span>{label}</span>
        <div className={`stat-icon ${color}`}>
          {icon}
        </div>
      </div>

      <div className="stat-value">{value}</div>

      <div className="stat-change">
        <span
          className={
            positive ? "change-up" : "change-down"
          }
        >
          {positive ? (
            <ArrowUpRight size={14} />
          ) : (
            <ArrowDownRight size={14} />
          )}

          {change}
        </span>

        <span>vs previous period</span>
      </div>
    </div>
  );
}

// Threat legend item
function Legend({
  color,
  label,
  value,
}: {
  color: string;
  label: string;
  value: string;
}) {
  return (
    <div className="legend-row">
      <span className={`legend-dot ${color}`} />
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

// Connected application item
function Application({
  name,
  type,
  initials,
}: {
  name: string;
  type: string;
  initials: string;
}) {
  return (
    <div className="application-row">

      <div className="app-avatar">
        {initials}
      </div>

      <div className="application-info">
        <strong>{name}</strong>
        <span>{type}</span>
      </div>

      <span className="app-connected">
        <i />
        Sample
      </span>
    </div>
  );
}

// Backend service status item
function StatusRow({
  icon,
  label,
  status,
}: {
  icon: ReactNode;
  label: string;
  status: string;
}) {
  const isOperational = status === "Operational";

  return (
    <div className="status-row">

      <div className="status-service-icon">
        {icon}
      </div>

      <strong>{label}</strong>

      <span
        className={
          isOperational ? "status-ok" : "status-demo"
        }
      >
        {status}
      </span>
    </div>
  );
}

export default App;
