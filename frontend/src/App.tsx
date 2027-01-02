import { useEffect, useMemo, useState } from "react";
import {
  Bot,
  ChevronDown,
  ChevronUp,
  Download,
  ExternalLink,
  Linkedin,
  Mail,
  Play,
  RefreshCw,
  Search,
  Sparkles,
} from "lucide-react";
import type { CampaignCalendarRow, CompanyResearchRow, ResearchSession, SessionSummary } from "./types";

type TabId = "campaign" | "client" | "main" | "affiliates" | "ads" | "spend" | "top15";

export default function App() {
  const [health, setHealth] = useState<{
    serverless?: boolean;
    default_provider?: string;
    openai_key_configured?: boolean;
    gemini_key_configured?: boolean;
    default_openai_model?: string;
    default_gemini_model?: string;
  } | null>(null);
  const [defaultCompanies, setDefaultCompanies] = useState<string[]>([]);
  const [clientFindingCompanies, setClientFindingCompanies] = useState<string[]>([]);
  const [campaignPreset, setCampaignPreset] = useState<string[]>([]);
  const [researchMode, setResearchMode] = useState<"campaign" | "company">("campaign");
  const [targetMonth, setTargetMonth] = useState("Jan-27");
  const [campaignRows, setCampaignRows] = useState<CampaignCalendarRow[]>([]);
  const [campaignProgress, setCampaignProgress] = useState<{ running: boolean; done: number; total: number; current: string }>({
    running: false,
    done: 0,
    total: 0,
    current: "",
  });
  const [companiesText, setCompaniesText] = useState("");
  const [promptText, setPromptText] = useState("");
  const [provider, setProvider] = useState<"openai" | "gemini">("openai");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("gpt-4o-mini");
  const [discoverAdditional, setDiscoverAdditional] = useState(true);
  const [showConfig, setShowConfig] = useState(true);

  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [activeSession, setActiveSession] = useState<ResearchSession | null>(null);
  const [starting, setStarting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<TabId>("campaign");
  const [searchQuery, setSearchQuery] = useState("");
  const [priorityFilter, setPriorityFilter] = useState<string>("ALL");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then((d) => {
        setHealth(d);
        const prov = d.default_provider === "gemini" ? "gemini" : "openai";
        setProvider(prov);
        setModel(prov === "openai" ? d.default_openai_model || "gpt-4o-mini" : d.default_gemini_model || "gemini-2.5-flash");
      })
      .catch(() => {});

    fetch("/api/defaults")
      .then((r) => r.json())
      .then((d) => {
        setDefaultCompanies(d.companies || []);
        setClientFindingCompanies(d.client_finding_companies || []);
        setCampaignPreset(d.campaign_calendar_preset || []);
        setCompaniesText((d.campaign_calendar_preset || d.client_finding_companies || d.companies || []).join("\n"));
        setPromptText(d.prompt || "");
      })
      .catch(() => {});

    try {
      const savedCal = localStorage.getItem("gethyrd_campaign_calendar");
      if (savedCal) setCampaignRows(JSON.parse(savedCal));
    } catch {
      // ignore
    }

    refreshSessions(true);
  }, []);

  async function refreshSessions(autoLoadLatest = false) {
    try {
      const res = await fetch("/api/sessions");
      const list: SessionSummary[] = await res.json();
      if (list.length > 0) {
        setSessions(list);
        if (autoLoadLatest) {
          loadSession(list[0].session_id);
        }
        return;
      }
    } catch {
      // ignore server load error
    }
    try {
      const saved = localStorage.getItem("gethyrd_last_session");
      if (saved && autoLoadLatest) {
        setActiveSession(JSON.parse(saved));
      }
    } catch {
      // ignore
    }
  }

  async function loadSession(sessionId: string) {
    try {
      const res = await fetch(`/api/sessions/${sessionId}`);
      if (!res.ok) return;
      const data: ResearchSession = await res.json();
      setActiveSession(data);
    } catch {
      // ignore
    }
  }

  // Poll while activeSession is running (only in non-serverless local mode)
  useEffect(() => {
    if (!activeSession || activeSession.status !== "running" || health?.serverless) return;
    const timer = setInterval(() => {
      loadSession(activeSession.session_id);
    }, 2500);
    return () => clearInterval(timer);
  }, [activeSession?.session_id, activeSession?.status, health?.serverless]);

  function downloadClientFindingCsv() {
    if (!activeSession) return;
    if (!health?.serverless) {
      window.location.href = `/api/sessions/${activeSession.session_id}/export/client-finding-csv`;
      return;
    }
    const headers = [
      "Company", "Status", "Campaign or proof link", "Campaign Proof URL",
      "Marketing contact", "Role", "LinkedIn", "Contact check",
      "Segment", "Published email", "Website", "Notes",
    ];
    const esc = (v: string) => `"${String(v || "").replace(/"/g, '""')}"`;
    const rows = activeSession.results.map((r) => {
      const name = r.marketing_contact || r.outsource_contacts[0]?.name || "Not publicly disclosed";
      const li = r.contact_linkedin_url || r.outsource_contacts[0]?.linkedin_url || `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(`${name} ${r.company}`)}`;
      return [
        r.company, r.client_status || "", r.campaign_proof_label || "", r.campaign_proof_url || "",
        name, r.contact_role || "", li, r.contact_check || "",
        r.segment || r.type, r.published_email || "", r.website || "", r.client_notes || r.what_i_found,
      ].map(esc).join(",");
    });
    const blob = new Blob([[headers.map(esc).join(","), ...rows].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gethyrd-client-finding-${activeSession.session_id}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function downloadCampaignCalendarCsv() {
    if (campaignRows.length === 0) return;
    const headers = [
      "Month", "Main company (owner)", "Campaign", "Host (runs it)", "Starts", "Last entry date",
      "Ends", "Date status", "Campaign link", "Campaign URL", "Write to first",
      "First email or phone", "Email confidence", "How sure", "Host: who handles it",
      "Host: email or phone", "Host: decision maker", "Host: decision maker email",
      "Main company: email or phone", "Main company: decision maker", "Main company: decision maker email",
      "Fit for your creators", "Pitch from", "Type", "Who it is for", "Country", "City",
      "Notes", "What changed", "Page checked on",
    ];
    const esc = (v: string) => `"${String(v || "").replace(/"/g, '""')}"`;
    const rows = campaignRows.map((r) => [
      r.month, r.main_company, r.campaign, r.host, r.starts, r.last_entry_date,
      r.ends, r.date_status, r.campaign_link_label, r.campaign_link_url,
      `${r.write_to_first_name}${r.write_to_first_org ? ` (${r.write_to_first_org})` : ""}`,
      r.first_contact, r.first_contact_confidence, r.how_sure,
      `${r.host_handler_name}${r.host_handler_role ? ` — ${r.host_handler_role}` : ""}`,
      r.host_contact,
      `${r.host_decision_maker_name}${r.host_decision_maker_role ? ` — ${r.host_decision_maker_role}` : ""}`,
      r.host_decision_maker_email, r.main_company_contact,
      `${r.main_company_dm_name}${r.main_company_dm_role ? ` — ${r.main_company_dm_role}` : ""}`,
      r.main_company_dm_email, r.fit_for_creators, r.pitch_from, r.campaign_type,
      r.who_it_is_for, r.country, r.city, r.notes, r.what_changed, r.page_checked_on,
    ].map(esc).join(","));
    const blob = new Blob([[headers.map(esc).join(","), ...rows].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gethyrd-campaign-calendar-${targetMonth}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function handleStartCampaignCalendar(items: string[]) {
    setCampaignRows([]);
    setCampaignProgress({ running: true, done: 0, total: items.length, current: items[0] || "" });
    setShowConfig(false);
    setActiveTab("campaign");
    const collected: CampaignCalendarRow[] = [];

    for (let i = 0; i < items.length; i++) {
      const q = items[i];
      setCampaignProgress({ running: true, done: i, total: items.length, current: q });
      const res = await fetch("/api/research/campaign-calendar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company: q,
          target_month: targetMonth,
          provider,
          api_key: apiKey.trim() || undefined,
          model,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || `Failed on ${q}`);
        setCampaignProgress((p) => ({ ...p, running: false, current: "" }));
        return;
      }
      collected.push(data);
      setCampaignRows([...collected]);
      localStorage.setItem("gethyrd_campaign_calendar", JSON.stringify(collected));
    }

    setCampaignProgress({ running: false, done: items.length, total: items.length, current: "" });
  }

  async function handleStartResearch() {
    setErrorMsg(null);
    setStarting(true);
    try {
      const companies = companiesText
        .split(/[\n,]+/)
        .map((s) => s.trim())
        .filter(Boolean);

      if (researchMode === "campaign") {
        setStarting(false);
        await handleStartCampaignCalendar(companies);
        return;
      }

      if (health?.serverless) {
        const sid = Math.random().toString(36).slice(2, 10);
        let currentSession: ResearchSession = {
          session_id: sid,
          created_at: new Date().toISOString(),
          status: "running",
          total_companies: companies.length,
          completed_companies: 0,
          current_company: companies[0] || null,
          results: [],
        };
        setActiveSession(currentSession);
        setShowConfig(false);
        setStarting(false);

        for (let i = 0; i < companies.length; i++) {
          const company = companies[i];
          currentSession = { ...currentSession, current_company: company };
          setActiveSession(currentSession);

          const res = await fetch("/api/research/company", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              company,
              custom_prompt: promptText,
              provider,
              api_key: apiKey.trim() || undefined,
              model,
            }),
          });
          const data = await res.json();
          if (!res.ok) {
            setErrorMsg(data.detail || `Failed on ${company}`);
            currentSession = { ...currentSession, status: "failed", current_company: null };
            setActiveSession(currentSession);
            return;
          }
          currentSession = {
            ...currentSession,
            completed_companies: i + 1,
            results: [...currentSession.results, data],
          };
          setActiveSession(currentSession);
          localStorage.setItem("gethyrd_last_session", JSON.stringify(currentSession));
        }

        currentSession = { ...currentSession, status: "completed", current_company: null };
        setActiveSession(currentSession);
        localStorage.setItem("gethyrd_last_session", JSON.stringify(currentSession));
        return;
      }

      const res = await fetch("/api/research/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          companies,
          discover_additional: discoverAdditional,
          custom_prompt: promptText,
          provider,
          api_key: apiKey.trim() || undefined,
          model,
        }),
      });

      const payload = await res.json();
      if (!res.ok) {
        setErrorMsg(payload.detail || "Failed to start research");
        setStarting(false);
        return;
      }

      setActiveSession(payload);
      setShowConfig(false);
      refreshSessions(false);
    } catch (err) {
      setErrorMsg(String(err));
    } finally {
      setStarting(false);
    }
  }

  const results: CompanyResearchRow[] = activeSession?.results || [];

  const filteredResults = useMemo(() => {
    return results.filter((row) => {
      if (priorityFilter !== "ALL" && row.priority !== priorityFilter) return false;
      if (statusFilter !== "ALL" && row.evidence_status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const hay = [
          row.company,
          row.type,
          row.what_i_found,
          row.affiliate_publisher_program,
          row.partnership_opportunity,
          ...row.outsource_contacts.map((c) => `${c.name} ${c.role} ${c.email}`),
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [results, priorityFilter, statusFilter, searchQuery]);

  const kpis = useMemo(() => {
    const total = results.length;
    const verified = results.filter((r) => r.evidence_status === "Verified").length;
    const highPriority = results.filter((r) => r.priority === "High").length;
    const affiliates = results.filter((r) => r.affiliate_details?.has_program).length;
    const contacts = results.reduce((acc, r) => acc + (r.outsource_contacts?.length || 0), 0);
    return { total, verified, highPriority, affiliates, contacts };
  }, [results]);

  const top15 = useMemo(() => {
    return [...filteredResults]
      .sort((a, b) => (b.partner_ranking?.overall_score || 0) - (a.partner_ranking?.overall_score || 0))
      .slice(0, 15);
  }, [filteredResults]);

  function badgeForStatus(status: string) {
    if (status === "Verified") return "badge badge-green";
    if (status === "Partially Verified") return "badge badge-amber";
    return "badge badge-red";
  }

  function badgeForPriority(priority: string) {
    if (priority === "High") return "badge badge-green";
    if (priority === "Medium") return "badge badge-blue";
    return "badge badge-amber";
  }

  const progressPct =
    activeSession && activeSession.total_companies > 0
      ? Math.round((activeSession.completed_companies / activeSession.total_companies) * 100)
      : 0;

  return (
    <div className="app-shell">
      <header className="header">
        <div className="brand">
          <h1>
            <Bot size={26} color="#60a5fa" />
            GetHyrd AI Intelligence Agent
          </h1>
          <p>
            Deep Research: Job Portal Advertising, Affiliate &amp; Partnership Intelligence + LinkedIn Outsource Contact Discovery
          </p>
        </div>

        <div className="header-controls">
          {sessions.length > 0 && (
            <select
              className="select"
              value={activeSession?.session_id || ""}
              onChange={(e) => e.target.value && loadSession(e.target.value)}
            >
              <option value="" disabled>
                Load saved session...
              </option>
              {sessions.map((s) => (
                <option key={s.session_id} value={s.session_id}>
                  Session {s.session_id} ({s.completed_companies}/{s.total_companies} • {s.status})
                </option>
              ))}
            </select>
          )}
          <button className="btn" onClick={() => setShowConfig((v) => !v)}>
            {showConfig ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            Agent Config
          </button>
          {campaignRows.length > 0 && (
            <button type="button" className="btn btn-primary" onClick={downloadCampaignCalendarCsv}>
              <Download size={16} />
              Export Campaign Calendar CSV
            </button>
          )}
          {activeSession && results.length > 0 && (
            <>
              <button type="button" className="btn btn-primary" onClick={downloadClientFindingCsv}>
                <Download size={16} />
                Export Client Finding CSV
              </button>
              {!health?.serverless && (
                <a className="btn" href={`/api/sessions/${activeSession.session_id}/export/csv`}>
                  <Download size={16} />
                  Export Full CSV
                </a>
              )}
            </>
          )}
        </div>
      </header>

      {showConfig && (
        <section className="card">
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 12, alignItems: "center" }}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
              <select
                className="select"
                value={researchMode}
                onChange={(e) => {
                  const m = e.target.value === "company" ? "company" : "campaign";
                  setResearchMode(m);
                  if (m === "campaign") {
                    setActiveTab("campaign");
                    if (campaignPreset.length) setCompaniesText(campaignPreset.join("\n"));
                  } else {
                    setActiveTab("client");
                    if (clientFindingCompanies.length) setCompaniesText(clientFindingCompanies.join("\n"));
                  }
                }}
              >
                <option value="campaign">Mode: Campaign Calendar (28-Col)</option>
                <option value="company">Mode: Client Finding / Job Portals</option>
              </select>
              {researchMode === "campaign" && (
                <input
                  className="input"
                  style={{ width: 95 }}
                  value={targetMonth}
                  onChange={(e) => setTargetMonth(e.target.value)}
                  placeholder="Jan-27"
                  title="Target Month (e.g. Jan-27)"
                />
              )}
              <select
                className="select"
                value={provider}
                onChange={(e) => {
                  const next = e.target.value === "gemini" ? "gemini" : "openai";
                  setProvider(next);
                  setModel(next === "openai" ? "gpt-4o-mini" : "gemini-2.5-flash");
                }}
              >
                <option value="openai">OpenAI (Live Web Search)</option>
                <option value="gemini">Gemini (Google Search Grounding)</option>
              </select>
              <input
                type="password"
                className="input"
                style={{ minWidth: 260 }}
                placeholder={
                  provider === "openai"
                    ? health?.openai_key_configured
                      ? "OPENAI_API_KEY loaded from .env (optional override)"
                      : "Enter OPENAI_API_KEY (sk-...)..."
                    : health?.gemini_key_configured
                      ? "GEMINI_API_KEY loaded from .env (optional override)"
                      : "Enter GEMINI_API_KEY..."
                }
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
              />
              <select className="select" value={model} onChange={(e) => setModel(e.target.value)}>
                {provider === "openai" ? (
                  <>
                    <option value="gpt-4o-mini">gpt-4o-mini (Fast + Web Search)</option>
                    <option value="gpt-4o">gpt-4o (Deepest + Web Search)</option>
                  </>
                ) : (
                  <>
                    <option value="gemini-2.5-flash">gemini-2.5-flash (Fast + Grounding)</option>
                    <option value="gemini-2.5-pro">gemini-2.5-pro (Deepest Reasoning)</option>
                  </>
                )}
              </select>
              <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.85rem", cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={discoverAdditional}
                  onChange={(e) => setDiscoverAdditional(e.target.checked)}
                />
                Discover additional competitors
              </label>
            </div>

            <button
              className="btn btn-primary"
              disabled={starting || activeSession?.status === "running" || campaignProgress.running}
              onClick={handleStartResearch}
            >
              {activeSession?.status === "running" || campaignProgress.running ? <RefreshCw size={16} /> : <Play size={16} />}
              {activeSession?.status === "running" || campaignProgress.running ? "Agent Running..." : "Run Deep Research Agent"}
            </button>
          </div>

          {errorMsg && (
            <div style={{ marginTop: 10, color: "#f87171", fontSize: "0.875rem" }}>
              Error: {errorMsg}
            </div>
          )}

          <div className="config-grid">
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6, gap: 8 }}>
                <label className="label" style={{ marginBottom: 0 }}>Target Companies (one per line)</label>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn"
                    style={{ padding: "3px 8px", fontSize: "0.75rem" }}
                    onClick={() => {
                      setResearchMode("campaign");
                      setActiveTab("campaign");
                      setCompaniesText(campaignPreset.join("\n"));
                    }}
                  >
                    Campaign Calendar (10)
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{ padding: "3px 8px", fontSize: "0.75rem" }}
                    onClick={() => {
                      setResearchMode("company");
                      setActiveTab("client");
                      setCompaniesText(clientFindingCompanies.join("\n"));
                    }}
                  >
                    Client Finding (7)
                  </button>
                  <button
                    type="button"
                    className="btn"
                    style={{ padding: "3px 8px", fontSize: "0.75rem" }}
                    onClick={() => {
                      setResearchMode("company");
                      setActiveTab("client");
                      setCompaniesText(defaultCompanies.join("\n"));
                    }}
                  >
                    All Job Portals (23)
                  </button>
                </div>
              </div>
              <textarea
                className="textarea"
                style={{ minHeight: 170 }}
                value={companiesText}
                onChange={(e) => setCompaniesText(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Deep Research Prompt (Gemini + Google Search Grounding + LinkedIn Outsource)</label>
              <textarea
                className="textarea"
                style={{ minHeight: 170 }}
                value={promptText}
                onChange={(e) => setPromptText(e.target.value)}
              />
            </div>
          </div>
        </section>
      )}

      {campaignProgress.running && (
        <section className="card">
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem" }}>
            <span>
              <Sparkles size={15} style={{ verticalAlign: "middle", marginRight: 6, color: "#60a5fa" }} />
              Researching Campaign: <strong>{campaignProgress.current}</strong>
            </span>
            <span>
              {campaignProgress.done} / {campaignProgress.total} (
              {campaignProgress.total > 0 ? Math.round((campaignProgress.done / campaignProgress.total) * 100) : 0}%)
            </span>
          </div>
          <div className="progress-bar-wrap">
            <div
              className="progress-bar-fill"
              style={{
                width: `${campaignProgress.total > 0 ? Math.round((campaignProgress.done / campaignProgress.total) * 100) : 0}%`,
              }}
            />
          </div>
        </section>
      )}

      {activeSession && activeSession.status === "running" && (
        <section className="card">
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem" }}>
            <span>
              <Sparkles size={15} style={{ verticalAlign: "middle", marginRight: 6, color: "#60a5fa" }} />
              Researching: <strong>{activeSession.current_company || "Preparing..."}</strong>
            </span>
            <span>
              {activeSession.completed_companies} / {activeSession.total_companies} ({progressPct}%)
            </span>
          </div>
          <div className="progress-bar-wrap">
            <div className="progress-bar-fill" style={{ width: `${progressPct}%` }} />
          </div>
        </section>
      )}

      <section className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Companies Researched</div>
          <div className="kpi-value">{kpis.total}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Verified Evidence</div>
          <div className="kpi-value" style={{ color: "#34d399" }}>{kpis.verified}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">High Priority Partners</div>
          <div className="kpi-value" style={{ color: "#60a5fa" }}>{kpis.highPriority}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Confirmed Affiliate Programs</div>
          <div className="kpi-value" style={{ color: "#c084fc" }}>{kpis.affiliates}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Outsource LinkedIn Contacts</div>
          <div className="kpi-value" style={{ color: "#fbbf24" }}>{kpis.contacts}</div>
        </div>
      </section>

      <div className="tabs">
        <button className={`tab ${activeTab === "campaign" ? "active" : ""}`} onClick={() => setActiveTab("campaign")}>
          Campaign Calendar ({campaignRows.length})
        </button>
        <button className={`tab ${activeTab === "client" ? "active" : ""}`} onClick={() => setActiveTab("client")}>
          Client Finding Table ({filteredResults.length})
        </button>
        <button className={`tab ${activeTab === "main" ? "active" : ""}`} onClick={() => setActiveTab("main")}>
          Deep Research Table ({filteredResults.length})
        </button>
        <button className={`tab ${activeTab === "affiliates" ? "active" : ""}`} onClick={() => setActiveTab("affiliates")}>
          A. Affiliate &amp; Publisher Programs
        </button>
        <button className={`tab ${activeTab === "ads" ? "active" : ""}`} onClick={() => setActiveTab("ads")}>
          B. Confirmed Advertising Activity
        </button>
        <button className={`tab ${activeTab === "spend" ? "active" : ""}`} onClick={() => setActiveTab("spend")}>
          C. Disclosed Ad Spend
        </button>
        <button className={`tab ${activeTab === "top15" ? "active" : ""}`} onClick={() => setActiveTab("top15")}>
          D. Top 15 Priority Partners
        </button>
      </div>

      <div className="toolbar">
        <div className="toolbar-left">
          <div style={{ position: "relative" }}>
            <Search size={15} style={{ position: "absolute", left: 10, top: 10, color: "#94a3b8" }} />
            <input
              className="input"
              style={{ paddingLeft: 32, minWidth: 250 }}
              placeholder="Search company, contact, or notes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <select className="select" value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
            <option value="ALL">All Priorities</option>
            <option value="High">High Priority</option>
            <option value="Medium">Medium Priority</option>
            <option value="Low">Low Priority</option>
          </select>
          <select className="select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="ALL">All Evidence Statuses</option>
            <option value="Verified">Verified</option>
            <option value="Partially Verified">Partially Verified</option>
            <option value="Unverified">Unverified</option>
          </select>
        </div>
      </div>

      {activeTab === "campaign" ? (
        campaignRows.length === 0 ? (
          <div className="card empty-state">
            <p style={{ fontSize: "1rem", marginBottom: 6 }}>No Campaign Calendar data loaded yet.</p>
            <p style={{ fontSize: "0.875rem" }}>
              Select <strong>Mode: Campaign Calendar (28-Col)</strong> and click <strong>Run Deep Research Agent</strong> above.
            </p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Month</th>
                  <th>Main company (owner)</th>
                  <th>Campaign</th>
                  <th>Host (runs it)</th>
                  <th>Starts</th>
                  <th>Last entry date</th>
                  <th>Ends</th>
                  <th>Date status</th>
                  <th>Campaign link</th>
                  <th>Write to first</th>
                  <th>First email or phone</th>
                  <th>How sure</th>
                  <th>Host: who handles it</th>
                  <th>Host: email or phone</th>
                  <th>Host: decision maker</th>
                  <th>Host: decision maker email</th>
                  <th>Main company: email or phone</th>
                  <th>Main company: decision maker</th>
                  <th>Main company: decision maker email</th>
                  <th>Fit for your creators</th>
                  <th>Pitch from</th>
                  <th>Type</th>
                  <th>Who it is for</th>
                  <th>Country</th>
                  <th>City</th>
                  <th>Notes</th>
                  <th>What changed</th>
                  <th>Page checked on</th>
                </tr>
              </thead>
              <tbody>
                {campaignRows.map((row, idx) => {
                  const pillClass =
                    row.first_contact_confidence === "green"
                      ? "email-pill-green"
                      : row.first_contact_confidence === "yellow"
                        ? "email-pill-yellow"
                        : row.first_contact_confidence === "orange"
                          ? "email-pill-orange"
                          : "";
                  return (
                    <tr key={`${row.main_company}-${idx}`}>
                      <td>{row.month}</td>
                      <td><strong>{row.main_company}</strong></td>
                      <td style={{ minWidth: 200 }}>{row.campaign}</td>
                      <td>{row.host}</td>
                      <td>{row.starts}</td>
                      <td>{row.last_entry_date}</td>
                      <td>{row.ends}</td>
                      <td><span className={badgeForStatus(row.date_status === "Confirmed" ? "Verified" : "Partially Verified")}>{row.date_status}</span></td>
                      <td>
                        {row.campaign_link_url ? (
                          <a href={row.campaign_link_url} target="_blank" rel="noreferrer">
                            {row.campaign_link_label || "Campaign page"} <ExternalLink size={11} />
                          </a>
                        ) : (
                          row.campaign_link_label || "Not found"
                        )}
                      </td>
                      <td style={{ minWidth: 160 }}>
                        <div><strong>{row.write_to_first_name}</strong></div>
                        {row.write_to_first_org && <div className="outsource-meta">{row.write_to_first_org}</div>}
                      </td>
                      <td style={{ minWidth: 190 }}>
                        <span className={pillClass}>{row.first_contact}</span>
                      </td>
                      <td>{row.how_sure}</td>
                      <td style={{ minWidth: 170 }}>
                        <div>{row.host_handler_name}</div>
                        {row.host_handler_role && <div className="outsource-meta">{row.host_handler_role}</div>}
                      </td>
                      <td>{row.host_contact}</td>
                      <td style={{ minWidth: 170 }}>
                        <div>{row.host_decision_maker_name}</div>
                        {row.host_decision_maker_role && <div className="outsource-meta">{row.host_decision_maker_role}</div>}
                      </td>
                      <td>{row.host_decision_maker_email}</td>
                      <td>{row.main_company_contact}</td>
                      <td style={{ minWidth: 170 }}>
                        <div>{row.main_company_dm_name}</div>
                        {row.main_company_dm_role && <div className="outsource-meta">{row.main_company_dm_role}</div>}
                      </td>
                      <td>{row.main_company_dm_email}</td>
                      <td><span className={badgeForPriority(row.fit_for_creators)}>{row.fit_for_creators}</span></td>
                      <td>{row.pitch_from}</td>
                      <td>{row.campaign_type}</td>
                      <td>{row.who_it_is_for}</td>
                      <td>{row.country}</td>
                      <td>{row.city}</td>
                      <td style={{ minWidth: 300 }}>{row.notes}</td>
                      <td>{row.what_changed}</td>
                      <td>{row.page_checked_on}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )
      ) : results.length === 0 ? (
        <div className="card empty-state">
          <p style={{ fontSize: "1rem", marginBottom: 6 }}>No research data loaded yet.</p>
          <p style={{ fontSize: "0.875rem" }}>
            Enter your Gemini API key (or set it in <code>backend/.env</code>) and click <strong>Run Deep Research Agent</strong> above.
          </p>
        </div>
      ) : (
        <div className="table-wrap">
          {activeTab === "client" && (
            <table>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Status</th>
                  <th>Campaign or proof link</th>
                  <th>Marketing contact</th>
                  <th>Role</th>
                  <th>LinkedIn</th>
                  <th>Contact check</th>
                  <th>Segment</th>
                  <th>Published email</th>
                  <th>Website</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((row) => {
                  const contactName = row.marketing_contact || row.outsource_contacts[0]?.name || "Not publicly disclosed";
                  const contactRole = row.contact_role || row.outsource_contacts[0]?.role || "Not publicly disclosed";
                  const linkedinUrl = row.contact_linkedin_url || row.outsource_contacts[0]?.linkedin_url || "";
                  const searchUrl =
                    contactName !== "Not publicly disclosed"
                      ? `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(`${contactName} ${row.company}`)}`
                      : `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(`${row.company} marketing`)}`;
                  const proofUrl = row.campaign_proof_url || row.proof_source_urls[0] || "";
                  const proofLabel = row.campaign_proof_label || (proofUrl ? "Campaign page" : "Not found");
                  const emailVal =
                    row.published_email ||
                    (row.outsource_contacts[0]?.email &&
                    row.outsource_contacts[0].email.toLowerCase() !== "not publicly disclosed"
                      ? row.outsource_contacts[0].email
                      : "");
                  const checkVal = row.contact_check || (linkedinUrl ? "Strong" : "Verify role");

                  return (
                    <tr key={row.company}>
                      <td><strong>{row.company}</strong></td>
                      <td>
                        <span className={row.client_status === "No link found" ? "badge badge-amber" : "badge badge-green"}>
                          {row.client_status || (proofUrl ? "Campaign link found" : "Unverified")}
                        </span>
                      </td>
                      <td>
                        {proofUrl ? (
                          <a href={proofUrl} target="_blank" rel="noreferrer">
                            {proofLabel} <ExternalLink size={11} />
                          </a>
                        ) : (
                          proofLabel
                        )}
                      </td>
                      <td>{contactName}</td>
                      <td>{contactRole}</td>
                      <td>
                        {linkedinUrl ? (
                          <a href={linkedinUrl} target="_blank" rel="noreferrer">
                            <Linkedin size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                            Profile
                          </a>
                        ) : (
                          <a href={searchUrl} target="_blank" rel="noreferrer">
                            Search by name <ExternalLink size={11} />
                          </a>
                        )}
                      </td>
                      <td>
                        <span className={checkVal === "Strong" ? "badge badge-green" : checkVal === "Verify role" ? "badge badge-amber" : "badge badge-red"}>
                          {checkVal}
                        </span>
                      </td>
                      <td>{row.segment || row.type}</td>
                      <td>
                        {emailVal ? (
                          <a href={`mailto:${emailVal}`}>{emailVal}</a>
                        ) : (
                          <span style={{ color: "#64748b" }}>—</span>
                        )}
                      </td>
                      <td>
                        {row.website ? (
                          <a href={`https://${row.website.replace(/^https?:\/\//, "")}`} target="_blank" rel="noreferrer">
                            {row.website.replace(/^https?:\/\//, "")}
                          </a>
                        ) : (
                          <span style={{ color: "#64748b" }}>—</span>
                        )}
                      </td>
                      <td style={{ minWidth: 280 }}>{row.client_notes || row.what_i_found}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}

          {activeTab === "main" && (
            <table>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Type</th>
                  <th>Evidence Status</th>
                  <th>What I Found</th>
                  <th>Proof / Source URLs</th>
                  <th>Live Ads Check</th>
                  <th>Affiliate / Publisher Program</th>
                  <th>Ad Spend / Budget</th>
                  <th>Partnership Opportunity for GetHyrd</th>
                  <th>Priority</th>
                  <th>Outsource (LinkedIn Social Media / Marketing)</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((row) => (
                  <tr key={row.company}>
                    <td><strong>{row.company}</strong></td>
                    <td>{row.type}</td>
                    <td><span className={badgeForStatus(row.evidence_status)}>{row.evidence_status}</span></td>
                    <td>{row.what_i_found}</td>
                    <td>
                      <div className="url-list">
                        {row.proof_source_urls.slice(0, 5).map((u) => (
                          <a key={u} href={u} target="_blank" rel="noreferrer" className="url-link">
                            {new URL(u).hostname} <ExternalLink size={11} />
                          </a>
                        ))}
                      </div>
                    </td>
                    <td>{row.live_ads_check}</td>
                    <td>{row.affiliate_publisher_program}</td>
                    <td>{row.ad_spend_budget}</td>
                    <td>{row.partnership_opportunity}</td>
                    <td><span className={badgeForPriority(row.priority)}>{row.priority}</span></td>
                    <td style={{ minWidth: 260 }}>
                      {row.outsource_contacts.length === 0 ? (
                        <span style={{ color: "#94a3b8" }}>Not publicly disclosed</span>
                      ) : (
                        row.outsource_contacts.map((c, i) => (
                          <div key={i} className="outsource-card">
                            <div className="outsource-name">{c.name}</div>
                            <div className="outsource-role">{c.role}</div>
                            <div className="outsource-meta">
                              <Mail size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                              {c.email || "Not publicly disclosed"}
                            </div>
                            {c.linkedin_url && (
                              <div className="outsource-meta">
                                <a href={c.linkedin_url} target="_blank" rel="noreferrer">
                                  <Linkedin size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                                  LinkedIn Profile
                                </a>
                              </div>
                            )}
                            {c.other_details && <div className="outsource-meta">{c.other_details}</div>}
                          </div>
                        ))
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {activeTab === "affiliates" && (
            <table>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Program Confirmed?</th>
                  <th>Network</th>
                  <th>Commission Model</th>
                  <th>Indian Publishers Eligible</th>
                  <th>Registration / Publisher URL</th>
                  <th>Payment Terms &amp; Requirements</th>
                  <th>Partnership Contact</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((row) => {
                  const a = row.affiliate_details;
                  return (
                    <tr key={row.company}>
                      <td><strong>{row.company}</strong></td>
                      <td>
                        <span className={a?.has_program ? "badge badge-green" : "badge badge-amber"}>
                          {a?.has_program ? "Confirmed" : "Unverified / None"}
                        </span>
                      </td>
                      <td>{a?.network_name || "Not publicly disclosed"}</td>
                      <td>{a?.commission_model || "Not publicly disclosed"}</td>
                      <td>{a?.indian_publishers_eligible || "Not verified"}</td>
                      <td>
                        {a?.registration_url?.startsWith("http") ? (
                          <a href={a.registration_url} target="_blank" rel="noreferrer">{a.registration_url}</a>
                        ) : (
                          a?.registration_url || "Not publicly disclosed"
                        )}
                      </td>
                      <td>{a?.payment_terms || "Not publicly disclosed"} — {a?.traffic_approval_requirements || ""}</td>
                      <td>{a?.partnership_contact || "Not publicly disclosed"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}

          {activeTab === "ads" && (
            <table>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Platform</th>
                  <th>Status</th>
                  <th>Campaign / Headline</th>
                  <th>Start Date</th>
                  <th>Target Country</th>
                  <th>Landing / Evidence URL</th>
                  <th>Checked Date</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.flatMap((row) =>
                  (row.ad_campaigns.length > 0
                    ? row.ad_campaigns
                    : [{ brand_name: row.company, platform: "N/A", status: "Unverified", creative_headline: "No verified campaign captured", landing_page_url: "", start_date: "-", target_country: "India", evidence_url: "", checked_date: "-" }]
                  ).map((ad, idx) => (
                    <tr key={`${row.company}-${idx}`}>
                      <td><strong>{ad.brand_name || row.company}</strong></td>
                      <td>{ad.platform}</td>
                      <td><span className="badge badge-blue">{ad.status}</span></td>
                      <td>{ad.creative_headline}</td>
                      <td>{ad.start_date}</td>
                      <td>{ad.target_country}</td>
                      <td>
                        {ad.evidence_url?.startsWith("http") ? (
                          <a href={ad.evidence_url} target="_blank" rel="noreferrer">Evidence Link</a>
                        ) : ad.landing_page_url?.startsWith("http") ? (
                          <a href={ad.landing_page_url} target="_blank" rel="noreferrer">Landing Page</a>
                        ) : (
                          "Not publicly disclosed"
                        )}
                      </td>
                      <td>{ad.checked_date}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          )}

          {activeTab === "spend" && (
            <table>
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Disclosed Amount</th>
                  <th>Currency</th>
                  <th>Period</th>
                  <th>Scope</th>
                  <th>Notes &amp; Source</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((row) => {
                  const e = row.ad_expenditure;
                  return (
                    <tr key={row.company}>
                      <td><strong>{row.company}</strong></td>
                      <td>{e?.amount || row.ad_spend_budget}</td>
                      <td>{e?.currency || "-"}</td>
                      <td>{e?.period || "Not publicly disclosed"}</td>
                      <td><span className="badge badge-blue">{e?.scope || "Not publicly disclosed"}</span></td>
                      <td>
                        {e?.notes || ""}{" "}
                        {e?.source_url?.startsWith("http") && (
                          <a href={e.source_url} target="_blank" rel="noreferrer">[Source]</a>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}

          {activeTab === "top15" && (
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Company</th>
                  <th>Score</th>
                  <th>Accessibility</th>
                  <th>Revenue Potential</th>
                  <th>Integration</th>
                  <th>Outsource LinkedIn Contact</th>
                  <th>Exact Outreach Proposal for GetHyrd</th>
                </tr>
              </thead>
              <tbody>
                {top15.map((row, idx) => {
                  const r = row.partner_ranking;
                  const topContact = row.outsource_contacts[0];
                  return (
                    <tr key={row.company}>
                      <td><strong>#{idx + 1}</strong></td>
                      <td><strong>{row.company}</strong></td>
                      <td><span className="badge badge-green">{r?.overall_score ?? 0}/100</span></td>
                      <td>{r?.accessibility || row.priority}</td>
                      <td>{r?.potential_revenue || "-"}</td>
                      <td>{r?.integration_feasibility || "-"}</td>
                      <td>
                        {topContact ? (
                          <div>
                            <strong>{topContact.name}</strong> ({topContact.role})
                            <div className="outsource-meta">{topContact.email}</div>
                            {topContact.linkedin_url && (
                              <a href={topContact.linkedin_url} target="_blank" rel="noreferrer">LinkedIn</a>
                            )}
                          </div>
                        ) : (
                          "Not publicly disclosed"
                        )}
                      </td>
                      <td style={{ minWidth: 300 }}>{r?.outreach_proposal || row.partnership_opportunity}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

