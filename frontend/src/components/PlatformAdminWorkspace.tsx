import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Building2, CircleAlert, LoaderCircle, RefreshCw, ShieldCheck, UserPlus } from "lucide-react";
import { createOrganization, createOrganizationOwner, getOrganizations, setOrganizationStatus, type Organization } from "../services/api";

export default function PlatformAdminWorkspace({ email, onSignOut }: { email: string; onSignOut: () => void }) {
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try { setOrganizations(await getOrganizations()); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load organizations."); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    let active = true;
    void getOrganizations().then((items) => { if (active) setOrganizations(items); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : "Could not load organizations."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function submitOrganization(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setNotice("");
    const form = event.currentTarget;
    const data = new FormData(form);
    try {
      await createOrganization(String(data.get("name") || ""), String(data.get("slug") || ""));
      form.reset(); setNotice("Organization created."); await refresh();
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not create organization."); }
    finally { setBusy(false); }
  }

  async function submitOwner(event: FormEvent<HTMLFormElement>, organization: Organization) {
    event.preventDefault(); setBusy(true); setNotice("");
    const form = event.currentTarget;
    const data = new FormData(form);
    try {
      await createOrganizationOwner(organization.id, String(data.get("email") || ""), String(data.get("password") || ""));
      form.reset(); setNotice(`Organization Owner added to ${organization.name}. They can now sign in to the tenant workspace.`);
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not add Organization Owner."); }
    finally { setBusy(false); }
  }

  async function toggleStatus(organization: Organization) {
    setBusy(true); setNotice("");
    try { await setOrganizationStatus(organization.id, organization.status === "active" ? "suspended" : "active"); await refresh(); }
    catch (e) { setNotice(e instanceof Error ? e.message : "Could not change organization status."); }
    finally { setBusy(false); }
  }

  return <main className="platform-admin-shell">
    <header className="platform-admin-header"><div className="brand"><div className="brand-icon"><ShieldCheck size={24} /></div><div><div className="brand-name">ZUNO<span>SHIELD</span></div><div className="brand-caption">PLATFORM ADMINISTRATION</div></div></div><div className="platform-admin-account"><span>{email}</span><button className="secondary-button" onClick={onSignOut}>Sign out</button></div></header>
    <div className="platform-admin-content"><div className="workspace-heading"><div><span className="eyebrow">GLOBAL ORGANIZATION MANAGEMENT</span><h1>Organizations</h1><p>Create organizations, assign their first owner, and control activation.</p></div><button className="secondary-button" onClick={() => void refresh()}><RefreshCw size={15} /> Refresh</button></div>
      <section className="panel workspace-panel"><div className="panel-header"><div><h2>Create organization</h2><p>Each organization gets independent settings and tenant-scoped resources.</p></div></div><form className="platform-admin-form" onSubmit={(e) => void submitOrganization(e)}><label>Organization name<input name="name" required minLength={2} maxLength={120} /></label><label>Unique slug<input name="slug" required minLength={2} pattern="[a-z0-9]+(-[a-z0-9]+)*" placeholder="example-company" /></label><button className="primary-button" type="submit" disabled={busy}><Building2 size={16} /> Create organization</button></form></section>
      {loading && <div className="workspace-message"><LoaderCircle className="spin" size={18} /> Loading organizations…</div>}
      {error && <div className="workspace-message error"><CircleAlert size={18} /> {error}</div>}
      {notice && <div className="workspace-message">{notice}</div>}
      {!loading && organizations.map((organization) => <section className="panel workspace-panel" key={organization.id}><div className="panel-header"><div><h2>{organization.name}</h2><p>{organization.slug} · {organization.id}</p></div><div className="organization-status"><span className={`status-pill ${organization.status}`}>{organization.status}</span><button className="secondary-button" disabled={busy} onClick={() => void toggleStatus(organization)}>{organization.status === "active" ? "Suspend" : "Activate"}</button></div></div>
        <form className="platform-admin-form" onSubmit={(e) => void submitOwner(e, organization)}><label>First owner email<input name="email" type="email" required autoComplete="off" /></label><label>Temporary password<input name="password" type="password" required minLength={12} autoComplete="new-password" /></label><button className="primary-button" type="submit" disabled={busy || organization.status !== "active"}><UserPlus size={16} /> Add Organization Owner</button></form>
      </section>)}
      {!loading && organizations.length === 0 && <div className="workspace-message">No organizations have been created.</div>}
    </div>
  </main>;
}
