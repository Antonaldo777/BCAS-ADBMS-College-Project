import { useCallback, useEffect, useMemo, useState } from "react";
import GradientASCII from "./GradientASCII.jsx";

const ENTITIES = [
  { key: "branches", label: "Branches", short: "BR" },
  { key: "employees", label: "Employees", short: "EM" },
  { key: "customers", label: "Customers", short: "CU" },
  { key: "accounts", label: "Accounts", short: "AC" },
  { key: "transactions", label: "Transactions", short: "TR" },
  { key: "investments", label: "Investments", short: "IN" },
  { key: "cibil_scores", label: "CIBIL scores", short: "CI" },
];

const CURRENCY = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});
const NUMBER = new Intl.NumberFormat("en-IN");

async function api(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    credentials: "include",
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || "Something went wrong. Please try again.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function formatCurrency(value) {
  return CURRENCY.format(Number(value || 0));
}

function formatDate(value, includeTime = false) {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return String(value);
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    ...(includeTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  }).format(parsed);
}

function displayValue(value, field) {
  if (value === null || value === undefined || value === "") return "—";
  if (field?.key === "balance" || field?.key.includes("amount") || field?.key === "salary") {
    return formatCurrency(value);
  }
  if (field?.type === "date" || field?.type === "datetime") {
    return formatDate(value, field.type === "datetime");
  }
  if (field?.type === "boolean") return value ? "Yes" : "No";
  return String(value);
}

function initials(name = "Admin") {
  return name
    .split(/[\s_@.-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

function Icon({ name, size = 18 }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>,
    database: <><ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5" /><path d="M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    logout: <><path d="M10 17l5-5-5-5" /><path d="M15 12H3" /><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6" /></>,
    plus: <><path d="M12 5v14" /><path d="M5 12h14" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    arrow: <><path d="M7 17 17 7" /><path d="M7 7h10v10" /></>,
    edit: <><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z" /></>,
    trash: <><path d="M3 6h18" /><path d="M8 6V4h8v2" /><path d="m19 6-1 14H6L5 6" /><path d="M10 11v5m4-5v5" /></>,
    close: <><path d="m18 6-12 12M6 6l12 12" /></>,
    bank: <><path d="m3 10 9-7 9 7" /><path d="M4 10h16M5 10v9m5-9v9m4-9v9m5-9v9M3 21h18" /></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16" /></>,
  };
  return (
    <svg
      aria-hidden="true"
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name] || paths.database}
    </svg>
  );
}

function Login({ onLogin }) {
  const [username, setUsername] = useState("bcas_admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const admin = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      onLogin(admin);
    } catch (loginError) {
      setError(loginError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-mark"><Icon name="bank" size={24} /></div>
          <div>
            <span className="brand-title">BCAS</span>
            <span className="brand-subtitle">Banking workspace</span>
          </div>
        </div>
        <div className="login-copy">
          <span className="eyebrow">ADMIN ACCESS</span>
          <h1>Welcome back.</h1>
          <p>Sign in with the MySQL admin account configured for this app.</p>
        </div>
        <form className="login-form" onSubmit={submit}>
          <label>
            Username
            <input
              autoComplete="username"
              onChange={(event) => setUsername(event.target.value)}
              placeholder="MySQL admin username"
              required
              value={username}
            />
          </label>
          <label>
            Password
            <input
              autoComplete="current-password"
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              required
              type="password"
              value={password}
            />
          </label>
          {error && <div className="form-error" role="alert">{error}</div>}
          <button className="button button-primary login-submit" disabled={busy} type="submit">
            {busy ? "Signing in…" : "Sign in to workspace"}
          </button>
        </form>
        <div className="login-note"><Icon name="shield" size={16} /> Access is restricted to the configured admin.</div>
      </section>
      <div className="login-aside">
        <div className="login-aside-content">
          <div className="aside-kicker"><span /> BANKING COMPANY ACCOUNTING SYSTEM</div>
          <h2>One clear view<br />of your banking data.</h2>
          <p>Manage your branches, customers and accounts from a thoughtfully simple workspace.</p>
          <div className="aside-stats">
            <div><strong>01</strong><span>Admin access</span></div>
            <div><strong>07</strong><span>Connected tables</span></div>
            <div><strong>24/7</strong><span>Data visibility</span></div>
          </div>
        </div>
        <div className="aside-bottom">BCAS · PRIVATE ADMIN CONSOLE</div>
      </div>
    </main>
  );
}

function Sidebar({ active, entities, admin, onNavigate, onLogout, open, onClose }) {
  return (
    <>
      {open && <button className="sidebar-backdrop" onClick={onClose} aria-label="Close navigation" />}
      <aside className={`sidebar${open ? " sidebar-open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-mark"><Icon name="bank" size={22} /></div>
          <div><strong>BCAS</strong><span>ADMIN WORKSPACE</span></div>
          <button className="icon-button sidebar-close" onClick={onClose} aria-label="Close navigation"><Icon name="close" /></button>
        </div>
        <div className="sidebar-section-label">WORKSPACE</div>
        <nav className="main-nav" aria-label="Main navigation">
          <button className={`nav-link${active === "overview" ? " active" : ""}`} onClick={() => onNavigate("overview")}>
            <Icon name="grid" /><span>Overview</span>
          </button>
          <div className="sidebar-section-label data-label">DATA MANAGEMENT</div>
          {ENTITIES.map((entity) => (
            <button
              className={`nav-link${active === entity.key ? " active" : ""}`}
              key={entity.key}
              onClick={() => onNavigate(entity.key)}
            >
              <span className="nav-entity-icon">{entity.short}</span>
              <span>{entity.label}</span>
              <span className="nav-count">{entities.find((item) => item.key === entity.key)?.count ?? "—"}</span>
            </button>
          ))}
          <div className="sidebar-section-label data-label">SYSTEM</div>
          <button className={`nav-link${active === "integrity" ? " active" : ""}`} onClick={() => onNavigate("integrity")}>
            <Icon name="shield" /><span>Data integrity</span>
          </button>
        </nav>
        <div className="sidebar-footer">
          <div className="admin-identity">
            <div className="avatar">{initials(admin)}</div>
            <div className="identity-copy"><strong>{admin}</strong><span>Administrator</span></div>
            <button className="icon-button logout-button" onClick={onLogout} aria-label="Sign out" title="Sign out"><Icon name="logout" size={17} /></button>
          </div>
          <div className="sidebar-version">Secure banking management</div>
        </div>
      </aside>
    </>
  );
}

function Header({ title, subtitle, onMenu, children }) {
  return (
    <header className="page-header">
      <button className="icon-button mobile-menu" onClick={onMenu} aria-label="Open navigation"><Icon name="menu" /></button>
      <div className="header-title">
        <span className="eyebrow">BANKING COMPANY ACCOUNTING SYSTEM</span>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      <div className="header-actions">
        <span className="connection-pill"><span /> Admin session active</span>
        {children}
      </div>
    </header>
  );
}

function StatCard({ label, value, note, icon, tone = "" }) {
  return (
    <article className={`stat-card ${tone}`}>
      <div className="stat-top"><span>{label}</span><span className="stat-icon"><Icon name={icon} size={19} /></span></div>
      <div className="stat-value">{value}</div>
      <div className="stat-note">{note}</div>
    </article>
  );
}

function Dashboard({ dashboard, onNewTransaction, onNavigate, refresh }) {
  const [error, setError] = useState("");
  useEffect(() => {
    if (!dashboard) {
      setError("");
      refresh().catch((loadError) => setError(loadError.message));
    }
  }, [dashboard, refresh]);

  if (error) return <ErrorState message={error} onRetry={() => refresh().catch((loadError) => setError(loadError.message))} />;
  if (!dashboard) return <Loading />;

  const { summary, counts, recent_transactions, branch_summary } = dashboard;
  const transactionCount = counts.transactions || 0;
  const accountCount = counts.accounts || 0;

  return (
    <>
      <Header
        title="Overview"
        subtitle="A clear picture of your banking operations."
        onMenu={() => window.dispatchEvent(new Event("open-sidebar"))}
      >
        <button className="button button-primary" onClick={onNewTransaction}><Icon name="plus" size={17} /> New transaction</button>
      </Header>
      <section className="stats-grid">
        <StatCard label="Total account balance" value={formatCurrency(summary.total_balance)} note={`${NUMBER.format(accountCount)} accounts`} icon="bank" tone="stat-green" />
        <StatCard label="Active accounts" value={NUMBER.format(summary.active_accounts)} note={`of ${NUMBER.format(accountCount)} total accounts`} icon="database" />
        <StatCard label="Total investments" value={formatCurrency(summary.total_invested)} note={`${NUMBER.format(counts.investments)} investment records`} icon="arrow" />
        <StatCard label="Average CIBIL score" value={NUMBER.format(summary.average_cibil)} note={`${NUMBER.format(counts.cibil_scores)} score records`} icon="shield" tone="stat-sand" />
      </section>

      <section className="dashboard-grid">
        <article className="panel recent-panel">
          <div className="panel-heading">
            <div><h2>Recent transactions</h2><p>The latest activity across all accounts</p></div>
            <button className="text-button" onClick={() => onNavigate("transactions")}>View all <Icon name="arrow" size={15} /></button>
          </div>
          {recent_transactions.length ? (
            <div className="table-scroll">
              <table className="data-table compact-table">
                <thead><tr><th>TRANSACTION</th><th>CUSTOMER</th><th>DATE</th><th>AMOUNT</th></tr></thead>
                <tbody>
                  {recent_transactions.map((item) => (
                    <tr key={item.transaction_id}>
                      <td><span className={`transaction-kind ${item.transaction_type.toLowerCase()}`}>{item.transaction_type === "Deposit" ? "↓" : "↑"}</span><span className="table-primary">{item.transaction_type}</span></td>
                      <td>{item.customer_name}<span className="table-secondary">Account #{item.account_id}</span></td>
                      <td>{formatDate(item.transaction_date, true)}</td>
                      <td className={`amount ${item.transaction_type === "Deposit" ? "positive" : ""}`}>{item.transaction_type === "Deposit" ? "+" : "−"}{formatCurrency(item.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <EmptyState title="No transactions yet" text="Transactions will appear here as accounts are used." />}
          <div className="panel-footnote"><span className="status-dot" /> {NUMBER.format(transactionCount)} recorded transactions</div>
        </article>

        <article className="panel health-panel">
          <div className="panel-heading">
            <div><h2>Portfolio snapshot</h2><p>Customer and branch overview</p></div>
            <div className="panel-heading-icon"><Icon name="grid" size={18} /></div>
          </div>
          <div className="portfolio-total">
            <span>Customers</span><strong>{NUMBER.format(counts.customers)}</strong>
            <span className="portfolio-note">{NUMBER.format(counts.employees)} employees across {NUMBER.format(counts.branches)} branches</span>
          </div>
          <div className="portfolio-divider" />
          <div className="portfolio-line"><span>KYC pending</span><strong className={summary.pending_kyc > 0 ? "warning-text" : ""}>{NUMBER.format(summary.pending_kyc)}</strong></div>
          <div className="portfolio-line"><span>Investment records</span><strong>{NUMBER.format(counts.investments)}</strong></div>
          <div className="portfolio-line"><span>Credit score records</span><strong>{NUMBER.format(counts.cibil_scores)}</strong></div>
          <button className="button button-subtle full-width" onClick={() => onNavigate("customers")}>Review customer records <Icon name="arrow" size={15} /></button>
        </article>
      </section>

      <section className="panel branch-panel">
        <div className="panel-heading">
          <div><h2>Branch performance</h2><p>Account distribution and current balances</p></div>
          <button className="text-button" onClick={() => onNavigate("branches")}>Manage branches <Icon name="arrow" size={15} /></button>
        </div>
        {branch_summary.length ? (
          <div className="branch-list">
            {branch_summary.map((branch, index) => {
              const share = summary.total_balance
                ? (Number(branch.total_balance) / Number(summary.total_balance)) * 100
                : 0;
              return (
                <div className="branch-row" key={branch.branch_id}>
                  <div className="branch-name"><span className={`branch-symbol branch-${index % 3}`}>{initials(branch.branch_name)}</span><div><strong>{branch.branch_name}</strong><span>{NUMBER.format(branch.account_count)} accounts · {NUMBER.format(branch.active_accounts)} active</span></div></div>
                  <div className="branch-progress"><span style={{ width: `${Math.min(share, 100)}%` }} /></div>
                  <strong className="branch-balance">{formatCurrency(branch.total_balance)}</strong>
                </div>
              );
            })}
          </div>
        ) : <EmptyState title="No branches found" text="Add a branch to start tracking operations." />}
      </section>
    </>
  );
}

function EntityPage({ entity, meta, onCreate, onEdit, onDelete, refresh }) {
  const [data, setData] = useState(null);
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState("");
  const pageSize = 25;

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQuery(query.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [query]);

  const load = useCallback(async () => {
    setError("");
    const params = new URLSearchParams({ limit: String(pageSize), offset: String(offset) });
    if (debouncedQuery) params.set("q", debouncedQuery);
    const response = await api(`/entities/${entity}?${params}`);
    setData(response);
  }, [entity, offset, debouncedQuery]);

  useEffect(() => {
    load().catch((loadError) => setError(loadError.message));
  }, [load, refresh]);

  useEffect(() => { setOffset(0); }, [entity, debouncedQuery]);

  if (error) return <ErrorState message={error} onRetry={() => load().catch((loadError) => setError(loadError.message))} />;
  if (!data) return <Loading />;

  const descriptor = ENTITIES.find((item) => item.key === entity);
  const primaryKey = data.fields.find((field) => field.primary)?.key;
  const displayFields = data.fields.filter((field) => !field.primary).slice(0, 5);
  const start = data.total === 0 ? 0 : offset + 1;
  const end = Math.min(offset + pageSize, data.total);

  return (
    <>
      <Header title={descriptor?.label || "Data"} subtitle={`Browse and manage ${descriptor?.label.toLowerCase() || "records"} in BCAS_DB.`} onMenu={() => window.dispatchEvent(new Event("open-sidebar"))}>
        {!data.read_only && <button className="button button-primary" onClick={onCreate}><Icon name="plus" size={17} /> Add record</button>}
      </Header>
      <section className="panel entity-panel">
        <div className="entity-toolbar">
          <div className="entity-count"><span className="entity-count-number">{NUMBER.format(data.total)}</span> records</div>
          <label className="search-field">
            <Icon name="search" size={17} />
            <input aria-label={`Search ${descriptor?.label}`} onChange={(event) => setQuery(event.target.value)} placeholder="Search records…" value={query} />
            {query && <button className="icon-button clear-search" onClick={() => setQuery("")} aria-label="Clear search"><Icon name="close" size={15} /></button>}
          </label>
        </div>
        {data.records.length ? (
          <div className="table-scroll">
            <table className="data-table records-table">
              <thead><tr><th>{primaryKey?.replaceAll("_", " ").toUpperCase() || "ID"}</th>{displayFields.map((field) => <th key={field.key}>{field.label.toUpperCase()}</th>)}{!data.read_only && <th className="actions-heading">ACTIONS</th>}</tr></thead>
              <tbody>
                {data.records.map((record) => (
                  <tr key={record[primaryKey]}>
                    <td><span className="record-id">#{record[primaryKey]}</span></td>
                    {displayFields.map((field) => <td key={field.key}>{field.key.includes("status") || field.key === "kyc_status" ? <span className={`status-badge ${String(record[field.key] || "pending").toLowerCase()}`}>{displayValue(record[field.key], field)}</span> : <span className={field.key.includes("name") ? "table-primary" : ""}>{displayValue(record[field.key], field)}</span>}</td>)}
                    {!data.read_only && <td className="row-actions"><button className="icon-button action-button" onClick={() => onEdit(record)} aria-label={`Edit record ${record[primaryKey]}`} title="Edit"><Icon name="edit" size={16} /></button><button className="icon-button action-button delete-action" onClick={() => onDelete(record[primaryKey])} aria-label={`Delete record ${record[primaryKey]}`} title="Delete"><Icon name="trash" size={16} /></button></td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState title={query ? "No matching records" : "This table is empty"} text={query ? "Try a different search term." : "Create the first record to get started."} />}
        <div className="table-pagination">
          <span>Showing {start}–{end} of {NUMBER.format(data.total)}</span>
          <div><button className="button button-page" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - pageSize))}>Previous</button><button className="button button-page" disabled={offset + pageSize >= data.total} onClick={() => setOffset(offset + pageSize)}>Next</button></div>
        </div>
      </section>
      {meta?.read_only && <p className="readonly-note"><Icon name="shield" size={15} /> Transaction history is read-only. Use the transaction action to update account balances safely.</p>}
    </>
  );
}

function IntegrityPage({ refresh }) {
  const [checks, setChecks] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    setError("");
    setChecks(await api("/integrity"));
  }, []);

  useEffect(() => { load().catch((loadError) => setError(loadError.message)); }, [load, refresh]);

  if (error) return <ErrorState message={error} onRetry={() => load().catch((loadError) => setError(loadError.message))} />;
  if (!checks) return <Loading />;
  const issueCount = checks.reduce((total, check) => total + check.issues, 0);

  return (
    <>
      <Header title="Data integrity" subtitle="Review relational links and key banking data checks." onMenu={() => window.dispatchEvent(new Event("open-sidebar"))}>
        <span className={`integrity-summary ${issueCount ? "has-issues" : ""}`}><span />{issueCount ? `${issueCount} items to review` : "All checks passed"}</span>
      </Header>
      <section className="panel integrity-panel">
        <div className="panel-heading">
          <div><h2>Database health checks</h2><p>Read-only checks based on the BCAS schema and integrity rules.</p></div>
          <button className="button button-subtle" onClick={() => load().catch((loadError) => setError(loadError.message))}>Run checks again</button>
        </div>
        <div className="integrity-list">
          {checks.map((check) => (
            <div className="integrity-row" key={check.name}>
              <span className={`integrity-indicator ${check.issues ? "review" : ""}`}>{check.issues ? "!" : "✓"}</span>
              <span className="integrity-name">{check.name}</span>
              <span className={`integrity-result ${check.issues ? "review" : ""}`}>{check.issues ? `${NUMBER.format(check.issues)} found` : "Passed"}</span>
            </div>
          ))}
        </div>
        <p className="integrity-footnote">These checks report data inconsistencies only; they never modify records.</p>
      </section>
    </>
  );
}

function RecordDialog({ entity, record, onClose, onSaved }) {
  const [values, setValues] = useState({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const fields = useMemo(() => entity?.fields?.filter((field) => field.writable) || [], [entity]);

  useEffect(() => {
    const initial = {};
    for (const field of fields) {
      const value = record?.[field.key];
      initial[field.key] = field.type === "datetime" && value
        ? String(value).slice(0, 16)
        : field.type === "date" && value
          ? String(value).slice(0, 10)
          : value ?? "";
    }
    setValues(initial);
  }, [fields, record]);

  async function save(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const body = {};
    for (const field of fields) {
      const value = values[field.key];
      if (value !== "" && value !== undefined) body[field.key] = field.type === "number" ? Number(value) : value;
      else if (field.nullable && record?.[field.key] != null) body[field.key] = null;
    }
    try {
      const method = record ? "PATCH" : "POST";
      const primaryKey = entity.fields.find((field) => field.primary)?.key;
      const path = `/entities/${entity.key}${record ? `/${record[primaryKey]}` : ""}`;
      await api(path, { method, body: JSON.stringify(body) });
      await onSaved();
      onClose();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section aria-labelledby="dialog-title" aria-modal="true" className="record-dialog" role="dialog">
        <div className="dialog-heading">
          <div><span className="eyebrow">{record ? "UPDATE RECORD" : "NEW RECORD"}</span><h2 id="dialog-title">{record ? "Edit" : "Add"} {entity.name.toLowerCase()}</h2></div>
          <button className="icon-button" onClick={onClose} aria-label="Close dialog"><Icon name="close" /></button>
        </div>
        <form onSubmit={save}>
          <div className="dialog-fields">
            {fields.map((field) => (
              <label className={field.type === "text" && field.key.includes("address") ? "field-wide" : ""} key={field.key}>
                {field.label}{field.required && <span className="required-mark"> *</span>}
                {field.choices.length ? (
                  <select onChange={(event) => setValues({ ...values, [field.key]: event.target.value })} required={field.required} value={values[field.key] ?? ""}>
                    <option value="">Select {field.label.toLowerCase()}</option>
                    {field.choices.map((choice) => <option key={choice} value={choice}>{choice}</option>)}
                  </select>
                ) : (
                  <input
                    max={field.key.includes("score") ? 900 : undefined}
                    min={field.type === "number" ? (field.key.includes("score") ? 300 : 0) : undefined}
                    onChange={(event) => setValues({ ...values, [field.key]: event.target.value })}
                    placeholder={field.nullable ? "Optional" : `Enter ${field.label.toLowerCase()}`}
                    required={field.required}
                    step={field.type === "number" ? (field.key.includes("score") || field.key.endsWith("_id") ? "1" : "0.01") : undefined}
                    type={field.type === "number" ? "number" : field.type === "datetime" ? "datetime-local" : field.type}
                    value={values[field.key] ?? ""}
                  />
                )}
              </label>
            ))}
          </div>
          {error && <div className="form-error" role="alert">{error}</div>}
          <div className="dialog-actions"><button className="button button-subtle" onClick={onClose} type="button">Cancel</button><button className="button button-primary" disabled={busy} type="submit">{busy ? "Saving…" : record ? "Save changes" : "Create record"}</button></div>
        </form>
      </section>
    </div>
  );
}

function TransactionDialog({ onClose, onSaved }) {
  const [accounts, setAccounts] = useState([]);
  const [values, setValues] = useState({ account_id: "", transaction_type: "Deposit", amount: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api("/entities/accounts?limit=100")
      .then((result) => setAccounts(result.records.filter((account) => account.account_status === "Active")))
      .catch((loadError) => setError(loadError.message))
      .finally(() => setLoading(false));
  }, []);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/transactions", {
        method: "POST",
        body: JSON.stringify({
          account_id: Number(values.account_id),
          transaction_type: values.transaction_type,
          amount: Number(values.amount),
        }),
      });
      await onSaved();
      onClose();
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section aria-labelledby="transaction-dialog-title" aria-modal="true" className="record-dialog transaction-dialog" role="dialog">
        <div className="dialog-heading">
          <div><span className="eyebrow">ACCOUNT OPERATION</span><h2 id="transaction-dialog-title">New transaction</h2></div>
          <button className="icon-button" onClick={onClose} aria-label="Close dialog"><Icon name="close" /></button>
        </div>
        <p className="dialog-intro">The balance update and transaction record are saved together.</p>
        <form onSubmit={submit}>
          <div className="dialog-fields one-column">
            <label>Account <span className="required-mark">*</span>
              <select onChange={(event) => setValues({ ...values, account_id: event.target.value })} required value={values.account_id}>
                <option value="">{loading ? "Loading accounts…" : "Select an active account"}</option>
                {accounts.map((account) => <option key={account.account_id} value={account.account_id}>Account #{account.account_id} · {account.account_type} · {formatCurrency(account.balance)}</option>)}
              </select>
            </label>
            <label>Transaction type
              <select onChange={(event) => setValues({ ...values, transaction_type: event.target.value })} value={values.transaction_type}><option>Deposit</option><option>Withdrawal</option></select>
            </label>
            <label>Amount (INR) <span className="required-mark">*</span>
              <input min="0.01" onChange={(event) => setValues({ ...values, amount: event.target.value })} placeholder="0.00" required step="0.01" type="number" value={values.amount} />
            </label>
          </div>
          {error && <div className="form-error" role="alert">{error}</div>}
          <div className="dialog-actions"><button className="button button-subtle" onClick={onClose} type="button">Cancel</button><button className="button button-primary" disabled={busy || loading || accounts.length === 0} type="submit">{busy ? "Processing…" : "Confirm transaction"}</button></div>
        </form>
      </section>
    </div>
  );
}

function Loading() {
  return <div className="loading-state"><span className="spinner" /><span>Loading your workspace…</span></div>;
}

function ErrorState({ message, onRetry }) {
  return <div className="error-state"><div className="error-symbol">!</div><h2>We couldn’t load this data</h2><p>{message}</p><button className="button button-subtle" onClick={onRetry}>Try again</button></div>;
}

function EmptyState({ title, text }) {
  return <div className="empty-state"><div className="empty-icon"><Icon name="database" size={20} /></div><strong>{title}</strong><span>{text}</span></div>;
}

export default function App() {
  const [admin, setAdmin] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [active, setActive] = useState("overview");
  const [entities, setEntities] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [refresh, setRefresh] = useState(0);
  const [dialog, setDialog] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [appError, setAppError] = useState("");

  useEffect(() => {
    api("/auth/me")
      .then(setAdmin)
      .catch((error) => {
        if (error.status !== 401) setAppError(error.message);
      })
      .finally(() => setCheckingSession(false));
  }, []);

  const loadEntities = useCallback(async () => {
    setEntities(await api("/entities"));
  }, []);

  const loadDashboard = useCallback(async () => {
    const result = await api("/dashboard");
    setDashboard(result);
    return result;
  }, []);

  useEffect(() => {
    if (!admin) return;
    loadEntities().catch((error) => setAppError(error.message));
  }, [admin, loadEntities, refresh]);

  useEffect(() => {
    const open = () => setSidebarOpen(true);
    window.addEventListener("open-sidebar", open);
    return () => window.removeEventListener("open-sidebar", open);
  }, []);

  async function logout() {
    try {
      await api("/auth/logout", { method: "POST" });
      setAdmin(null);
      setEntities([]);
      setDashboard(null);
      setActive("overview");
      setAppError("");
    } catch (error) {
      setAppError(error.message);
    }
  }

  function navigate(page) {
    setActive(page);
    setSidebarOpen(false);
    setAppError("");
  }

  async function saveDialog() {
    setRefresh((value) => value + 1);
    setDashboard(null);
  }

  if (checkingSession) return <div className="initial-loading"><Loading /></div>;
  if (!admin) {
    if (appError) return <div className="initial-loading"><ErrorState message={appError} onRetry={() => window.location.reload()} /></div>;
    return <Login onLogin={(user) => { setAppError(""); setAdmin(user); }} />;
  }

  const currentEntity = entities.find((item) => item.key === active);
  const title = active === "overview" ? "Overview" : active === "integrity" ? "Data integrity" : currentEntity?.name || "BCAS";

  return (
    <div className="app-shell">
      <Sidebar
        active={active}
        admin={admin.username}
        entities={entities}
        onClose={() => setSidebarOpen(false)}
        onLogout={logout}
        onNavigate={navigate}
        open={sidebarOpen}
      />
      <main className="main-content">
        <GradientASCII
          className="app-gradient-background"
          colors={["#2f725d", "#eaf3ee", "#a5d8ff", "#38bdf8"]}
          density={0.45}
          dpr={1}
          glow={0.12}
          mouseInteraction={false}
          speed={0.2}
        />
        <div className="content-inner">
          {appError && <div className="toast-error" role="alert"><span>{appError}</span><button className="icon-button" onClick={() => setAppError("")} aria-label="Dismiss error"><Icon name="close" size={15} /></button></div>}
          {active === "overview" && <Dashboard dashboard={dashboard} onNavigate={navigate} onNewTransaction={() => setDialog({ type: "transaction" })} refresh={loadDashboard} />}
          {active === "integrity" && <IntegrityPage refresh={refresh} />}
          {active !== "overview" && active !== "integrity" && !currentEntity && <Loading />}
          {currentEntity && <EntityPage key={active} entity={active} meta={currentEntity} onCreate={() => setDialog({ type: "record", entity: currentEntity })} onDelete={async (id) => {
            if (!window.confirm(`Delete record #${id}? This cannot be undone.`)) return;
            try { await api(`/entities/${active}/${id}`, { method: "DELETE" }); await saveDialog(); }
            catch (error) { setAppError(error.message); }
          }} onEdit={(record) => setDialog({ type: "record", entity: currentEntity, record })} refresh={refresh} />}
          <footer className="page-footer"><span>BCAS ADMIN WORKSPACE</span><span><span className="status-dot" /> Protected admin session</span></footer>
        </div>
      </main>
      {dialog?.type === "record" && <RecordDialog entity={dialog.entity} onClose={() => setDialog(null)} onSaved={saveDialog} record={dialog.record} />}
      {dialog?.type === "transaction" && <TransactionDialog onClose={() => setDialog(null)} onSaved={saveDialog} />}
      <span className="sr-only" aria-live="polite">{title}</span>
    </div>
  );
}
