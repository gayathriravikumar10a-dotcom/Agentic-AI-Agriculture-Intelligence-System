
import { useEffect, useState } from "react";
import {
  LayoutDashboard, Sprout, BrainCircuit, History, FileText,
  Settings, Bell, Search, Plus, ArrowUpRight, Activity,
  Droplets, Leaf, FlaskConical, CloudSun, ShieldCheck,
  Clock3, ChevronRight, Menu, X, RefreshCw, MapPin,
  AlertCircle, CheckCircle2, LoaderCircle
} from "lucide-react";
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis,
  CartesianGrid, Tooltip
} from "recharts";
import "./App.css";

const navigation = [
  { id: "dashboard", label: "Overview", icon: LayoutDashboard },
  { id: "analysis", label: "Farm analysis", icon: Sprout },
  { id: "insights", label: "AI insights", icon: BrainCircuit },
  { id: "history", label: "Analysis history", icon: History },
  { id: "reports", label: "Reports", icon: FileText },
];

const agentNames = {
  crop_recommendation: "Crop Recommendation",
  soil_health: "Soil Health",
  pest_disease: "Pest & Disease",
  weather_irrigation: "Weather & Irrigation",
  farm_planning: "Farm Planning",
};

const reportNames = {
  crop_recommendation: "Crop Recommendation",
  soil_health: "Soil Health Assessment",
  pest_disease: "Pest & Disease Analysis",
  weather_irrigation: "Weather & Irrigation",
  farm_plan: "Integrated Farm Plan",
};

function App() {
  const [page, setPage] = useState("dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiOnline, setApiOnline] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("agrisense-history") || "[]");
    } catch {
      return [];
    }
  });

  useEffect(() => {
    checkBackend();
  }, []);

  async function checkBackend() {
    try {
      const response = await fetch("/health");
      setApiOnline(response.ok);
    } catch {
      setApiOnline(false);
    }
  }

  function saveHistory(entry) {
    const updated = [entry, ...history].slice(0, 30);
    setHistory(updated);
    localStorage.setItem("agrisense-history", JSON.stringify(updated));
  }

  async function submitAnalysis(formData) {
    setLoading(true);
    setError("");

    try {
      const response = await fetch("/api/v1/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis request failed.");
      }

      const entry = {
        id: data.execution_id,
        createdAt: new Date().toISOString(),
        farm: formData,
        result: data,
      };

      setLatest(entry);
      saveHistory(entry);
      setPage("insights");
    } catch (err) {
      setError(
        err.message || "Unable to connect to the backend."
      );
    } finally {
      setLoading(false);
    }
  }

  function openHistory(entry) {
    setLatest(entry);
    setPage("insights");
  }

  const summary = latest?.result?.workflow_summary || {};

  return (
    <div className="app-shell">
      {mobileOpen && (
        <div className="mobile-overlay" onClick={() => setMobileOpen(false)} />
      )}

      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><Sprout size={25} /></div>
          <div>
            <div className="brand-name">AgriSense<span> AI</span></div>
            <div className="brand-caption">INTELLIGENT FARMING</div>
          </div>
          <button className="mobile-close" onClick={() => setMobileOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>
        <nav className="nav-list">
          {navigation.map(item => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-item ${page === item.id ? "active" : ""}`}
                onClick={() => {
                  setPage(item.id);
                  setMobileOpen(false);
                }}
              >
                <Icon size={19} />
                <span>{item.label}</span>
                {item.id === "insights" && latest && (
                  <span className="nav-dot" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-label tools-label">PREFERENCES</div>
        <button
          className={`nav-item ${page === "settings" ? "active" : ""}`}
          onClick={() => setPage("settings")}
        >
          <Settings size={19} />
          <span>Settings</span>
        </button>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon"><BrainCircuit size={20} /></div>
            <strong>AI-powered agriculture</strong>
            <p>Five specialist agents working together to support farm decisions.</p>
          </div>
          <div className="profile">
            <div className="profile-avatar">AS</div>
            <div className="profile-info">
              <strong>Farm workspace</strong>
              <span>Local environment</span>
            </div>
            <Settings size={17} className="profile-settings" />
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" onClick={() => setMobileOpen(true)}>
              <Menu size={22} />
            </button>
            <div className="breadcrumb">Workspace <ChevronRight size={14} /> <strong>{navigation.find(n => n.id === page)?.label || "Settings"}</strong></div>
          </div>
          <div className="topbar-right">
            <div className={`connection ${apiOnline ? "online" : "offline"}`}>
              <span className="connection-dot" />
              API {apiOnline ? "Connected" : "Offline"}
            </div>
            <button className="icon-button" title="Notifications">
              <Bell size={19} />
            </button>
            <div className="top-avatar">AS</div>
          </div>
        </header>

        <div className="page-content">
          {page === "dashboard" && (
            <Dashboard
              history={history}
              latest={latest}
              summary={summary}
              onNew={() => setPage("analysis")}
              onOpenHistory={openHistory}
            />
          )}

          {page === "analysis" && (
            <AnalysisPage
              loading={loading}
              error={error}
              onSubmit={submitAnalysis}
            />
          )}

          {page === "insights" && (
            <InsightsPage latest={latest} onNew={() => setPage("analysis")} />
          )}

          {page === "history" && (
            <HistoryPage history={history} onOpen={openHistory} />
          )}

          {page === "reports" && (
            <ReportsPage latest={latest} onOpen={() => setPage("insights")} />
          )}

          {page === "settings" && (
            <SettingsPage apiOnline={apiOnline} onRefresh={checkBackend} />
          )}
        </div>
        <footer className="footer">
          <span>AgriSense AI · Intelligent Agriculture Platform</span>
          <span>AI recommendations require local expert verification.</span>
        </footer>
      </main>
    </div>
  );
}

function Dashboard({ history, latest, summary, onNew, onOpenHistory }) {
  const chartData = Array.from({ length: 7 }, (_, index) => {
    const date = new Date();
    date.setDate(date.getDate() - (6 - index));
    const key = date.toDateString();
    return {
      day: date.toLocaleDateString("en", { weekday: "short" }),
      analyses: history.filter(
        item => new Date(item.createdAt).toDateString() === key
      ).length,
    };
  });

  return (
    <>
      <div className="welcome-row">
        <div>
          <div className="eyebrow">AGRICULTURAL INTELLIGENCE</div>
          <h1>Farm overview</h1>
          <p className="page-description">
            Monitor your farm insights and manage AI-powered agricultural analysis.
          </p>
        </div>
        <button className="primary-button" onClick={onNew}>
          <Plus size={18} /> New farm analysis
        </button>
      </div>

      <div className="hero-banner">
        <div className="hero-content">
          <div className="hero-kicker"><span className="hero-spark">✦</span> INTELLIGENCE FOR EVERY FIELD</div>
          <h2>Make smarter decisions.<br />Grow with confidence.</h2>
          <p>Bring crop, soil, pest, weather and farm planning intelligence together in one place.</p>
          <button className="hero-button" onClick={onNew}>
            Start farm analysis <ArrowUpRight size={17} />
          </button>
        </div>
        <div className="hero-visual">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="hero-plant"><Sprout size={112} strokeWidth={1.1} /></div>
          <div className="floating-tag tag-one"><Leaf size={15} /> Crop intelligence</div>
          <div className="floating-tag tag-two"><Droplets size={15} /> Soil & water insights</div>
        </div>
      </div>

      <div className="section-heading">
        <div><h2>Platform overview</h2><p>Your analysis activity at a glance</p></div>
      </div>

      <div className="metric-grid">
        <MetricCard icon={Activity} label="Total analyses" value={history.length} note="Saved in this browser" />
        <MetricCard icon={CheckCircle2} label="Successful agents" value={summary.successful_agents ?? "—"} note="Latest analysis" />
        <MetricCard icon={BrainCircuit} label="AI specialists" value="05" note="Connected to LangGraph" />
        <MetricCard icon={Clock3} label="Latest duration" value={summary.total_execution_time != null ? `${summary.total_execution_time.toFixed(1)}s` : "—"} note="Latest workflow" />
      </div>

      <div className="dashboard-grid">
        <section className="panel activity-panel">
          <div className="panel-heading">
            <div><h3>Analysis activity</h3><p>Analyses saved over the last seven days</p></div>
            <span className="subtle-tag">7 DAYS</span>
          </div>
          {history.length ? (
            <div className="chart-wrap">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="analysisGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#2c8b60" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#2c8b60" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#edf1ed" />
                  <XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: "#849188", fontSize: 12 }} />
                  <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#849188", fontSize: 12 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="analyses" stroke="#27865a" strokeWidth={2.5} fill="url(#analysisGradient)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="chart-empty">
              <div className="empty-icon"><Activity size={25} /></div>
              <strong>Your activity will appear here</strong>
              <span>Complete your first farm analysis to start tracking activity.</span>
              <button className="text-button" onClick={onNew}>Create first analysis <ArrowUpRight size={15} /></button>
            </div>
          )}
        </section>

        <section className="panel agent-panel">
          <div className="panel-heading">
            <div><h3>AI specialist network</h3><p>Five connected intelligence agents</p></div>
            <span className="live-tag"><span /> READY</span>
          </div>
          <AgentMini icon={Sprout} name="Crop recommendation" detail="Crop suitability insights" />
          <AgentMini icon={FlaskConical} name="Soil health" detail="Soil and nutrient assessment" />
          <AgentMini icon={ShieldCheck} name="Pest & disease" detail="Plant health analysis" />
          <AgentMini icon={CloudSun} name="Weather & irrigation" detail="Water and weather guidance" />
          <AgentMini icon={BrainCircuit} name="Farm planning" detail="Integrated farm strategy" />
        </section>
      </div>

      <section className="panel recent-panel">
        <div className="panel-heading">
          <div><h3>Recent analyses</h3><p>Your latest farm analysis sessions</p></div>
          <button className="text-button" onClick={() => onOpenHistory(history[0])} disabled={!history.length}>View all <ArrowUpRight size={15} /></button>
        </div>
        {history.length ? history.slice(0, 4).map(item => (
          <button className="history-row" key={item.id} onClick={() => onOpenHistory(item)}>
            <div className="history-icon"><Sprout size={19} /></div>
            <div className="history-main">
              <strong>{item.farm.intended_crop || "Farm analysis"}</strong>
              <span><MapPin size={12} /> {item.farm.location} · {item.farm.season}</span>
            </div>
            <StatusPill status={item.result.status} />
            <ChevronRight size={17} className="row-chevron" />
          </button>
        )) : <div className="empty-row">No analyses yet. Your completed sessions will appear here.</div>}
      </section>
    </>
  );
}

function MetricCard({ icon: Icon, label, value, note }) {
  return (
    <div className="metric-card">
      <div className="metric-top"><span>{label}</span><div className="metric-icon"><Icon size={19} /></div></div>
      <div className="metric-value">{value}</div>
      <div className="metric-note">{note}</div>
    </div>
  );
}

function AgentMini({ icon: Icon, name, detail }) {
  return (
    <div className="agent-mini">
      <div className="agent-mini-icon"><Icon size={17} /></div>
      <div className="agent-mini-text"><strong>{name}</strong><span>{detail}</span></div>
      <span className="ready-dot" />
    </div>
  );
}

function AnalysisPage({ loading, error, onSubmit }) {
  const [form, setForm] = useState({
    location: "", soil_type: "Loamy", soil_ph: 6.5,
    water_availability: "Moderate irrigation", season: "Kharif",
    intended_crop: "", symptoms: "", growth_stage: "Vegetative stage",
    weather_information: "",
  });

  function update(key, value) {
    setForm(current => ({ ...current, [key]: value }));
  }

  function handleSubmit(event) {
    event.preventDefault();
    onSubmit({
      ...form,
      location: form.location.trim(),
      intended_crop: form.intended_crop.trim() || null,
      symptoms: form.symptoms.trim() || null,
      weather_information: form.weather_information.trim() || null,
    });
  }

  return (
    <>
      <div className="welcome-row">
        <div><div className="eyebrow">FARM INTELLIGENCE</div><h1>New farm analysis</h1><p className="page-description">Provide your farm details to receive a coordinated assessment from five AI specialists.</p></div>
      </div>

      <div className="analysis-layout">
        <form className="panel analysis-form" onSubmit={handleSubmit}>
          <div className="form-section-title"><div className="form-section-icon"><MapPin size={19} /></div><div><h3>Farm details</h3><p>Where is your farm located?</p></div></div>
          <div className="field full"><label>Farm location <span>*</span></label><input required minLength={2} placeholder="e.g. Mysuru, Karnataka, India" value={form.location} onChange={e => update("location", e.target.value)} /></div>

          <div className="form-section-title section-spaced"><div className="form-section-icon"><FlaskConical size={19} /></div><div><h3>Soil & growing conditions</h3><p>Describe your field environment</p></div></div>
          <div className="field-grid">
            <div className="field"><label>Soil type <span>*</span></label><select value={form.soil_type} onChange={e => update("soil_type", e.target.value)}>{["Loamy", "Clay", "Sandy", "Silty", "Black soil", "Red soil", "Other"].map(x => <option key={x}>{x}</option>)}</select></div>
            <div className="field"><label>Soil pH <span>*</span></label><input type="number" min="0" max="14" step="0.1" required value={form.soil_ph} onChange={e => update("soil_ph", Number(e.target.value))} /></div>
            <div className="field"><label>Water availability <span>*</span></label><select value={form.water_availability} onChange={e => update("water_availability", e.target.value)}>{["Low", "Moderate irrigation", "High", "Rainfed"].map(x => <option key={x}>{x}</option>)}</select></div>
            <div className="field"><label>Growing season <span>*</span></label><select value={form.season} onChange={e => update("season", e.target.value)}>{["Kharif", "Rabi", "Zaid", "Year-round"].map(x => <option key={x}>{x}</option>)}</select></div>
            <div className="field"><label>Current / intended crop</label><input placeholder="e.g. Maize" value={form.intended_crop} onChange={e => update("intended_crop", e.target.value)} /></div>
            <div className="field"><label>Growth stage</label><select value={form.growth_stage} onChange={e => update("growth_stage", e.target.value)}>{["Unknown", "Seedling", "Vegetative stage", "Flowering", "Fruiting", "Maturity"].map(x => <option key={x}>{x}</option>)}</select></div>
          </div>

          <div className="form-section-title section-spaced"><div className="form-section-icon"><ShieldCheck size={19} /></div><div><h3>Crop health & environment</h3><p>Optional observations improve the assessment</p></div></div>
          <div className="field full"><label>Symptoms or pest observations</label><textarea rows="3" placeholder="Describe leaf discoloration, spots, holes, wilting or other observations..." value={form.symptoms} onChange={e => update("symptoms", e.target.value)} /></div>
          <div className="field full"><label>Weather information</label><textarea rows="2" placeholder="Enter known weather observations, or leave blank if unavailable." value={form.weather_information} onChange={e => update("weather_information", e.target.value)} /></div>

          {error && <div className="error-banner"><AlertCircle size={18} />{error}</div>}

          <div className="form-footer">
            <span><ShieldCheck size={15} /> Your inputs are sent to your local backend.</span>
            <button className="primary-button" type="submit" disabled={loading}>
              {loading ? <><LoaderCircle className="spin" size={18} /> Running analysis...</> : <><BrainCircuit size={18} /> Run AI analysis</>}
            </button>
          </div>
        </form>

        <aside className="analysis-aside">
          <div className="panel workflow-card">
            <div className="eyebrow">YOUR ANALYSIS WORKFLOW</div>
            <h3>Five specialist agents</h3>
            <p>Each specialist contributes a focused assessment to your integrated farm plan.</p>
            <AgentStep number="01" title="Crop recommendation" detail="Crop suitability and alternatives" />
            <AgentStep number="02" title="Soil health" detail="Soil quality and nutrient insights" />
            <AgentStep number="03" title="Pest & disease" detail="Symptoms and plant health" />
            <AgentStep number="04" title="Weather & irrigation" detail="Water and weather guidance" />
            <AgentStep number="05" title="Farm planning" detail="Integrated recommendations" last />
          </div>
          <div className="notice-card"><AlertCircle size={19} /><div><strong>Important guidance</strong><p>AI-generated recommendations are decision support, not a substitute for soil testing or advice from local agricultural experts.</p></div></div>
        </aside>
      </div>
      {loading && <div className="loading-banner"><LoaderCircle className="spin" size={20} /><div><strong>AI agents are working on your farm analysis</strong><span>The current backend runs agents sequentially. This can take several minutes. Keep this page open.</span></div></div>}
    </>
  );
}

function AgentStep({ number, title, detail, last }) {
  return <div className={`agent-step ${last ? "last" : ""}`}><span className="step-number">{number}</span><div><strong>{title}</strong><span>{detail}</span></div><CheckCircle2 size={16} className="step-check" /></div>;
}

function StatusPill({ status }) {
  const label = (status || "unknown").replaceAll("_", " ");
  return <span className={`status-pill ${status || "unknown"}`}>{label}</span>;
}

function InsightsPage({ latest, onNew }) {
  if (!latest) return <EmptyState title="No AI insights yet" text="Run a farm analysis to see reports from your five specialist agents." onAction={onNew} />;

  const result = latest.result;
  const reports = result.reports || {};
  return (
    <>
      <div className="welcome-row">
        <div><div className="eyebrow">SPECIALIST INTELLIGENCE</div><h1>AI insights</h1><p className="page-description">Your coordinated agricultural assessment and agent findings.</p></div>
        <button className="primary-button" onClick={onNew}><Plus size={18} /> New analysis</button>
      </div>
      <div className="result-banner">
        <div><div className="eyebrow">ANALYSIS EXECUTION</div><h2>{latest.farm.intended_crop || "Farm assessment"}</h2><p><MapPin size={14} /> {latest.farm.location} · {latest.farm.season} · Soil pH {latest.farm.soil_ph}</p></div>
        <StatusPill status={result.status} />
      </div>
      <div className="metric-grid result-metrics">
        <MetricCard icon={Activity} label="Total agents" value={result.workflow_summary?.total_agents ?? 0} note="Workflow specialists" />
        <MetricCard icon={CheckCircle2} label="Successful" value={result.workflow_summary?.successful_agents ?? 0} note="Latest execution" />
        <MetricCard icon={AlertCircle} label="Needs review" value={result.workflow_summary?.agents_needing_review ?? 0} note="Check recommendations" />
        <MetricCard icon={Clock3} label="Total duration" value={`${(result.workflow_summary?.total_execution_time ?? 0).toFixed(1)}s`} note="Workflow execution" />
      </div>
      <div className="report-grid">
        {Object.entries(reportNames).map(([key, title], index) => (
          <article className={`panel report-card ${key === "farm_plan" ? "featured-report" : ""}`} key={key}>
            <div className="report-card-top"><span className="report-index">0{index + 1}</span><StatusPill status={result.agent_status?.[key === "farm_plan" ? "farm_planning" : key]} /></div>
            <h3>{title}</h3>
            <div className="report-content">{reports[key] || "No report was returned by this agent."}</div>
            <div className="report-time"><Clock3 size={13} /> {Number(result.agent_execution_times?.[key === "farm_plan" ? "farm_planning" : key] || 0).toFixed(2)} seconds</div>
          </article>
        ))}
      </div>
      {result.errors?.length > 0 && <div className="error-banner"><AlertCircle size={18} /><div>{result.errors.join(" · ")}</div></div>}
      <div className="notice-card"><ShieldCheck size={19} /><div><strong>Review before implementation</strong><p>Numerical recommendations and crop protection decisions should be verified with reliable local agricultural guidance.</p></div></div>
    </>
  );
}

function HistoryPage({ history, onOpen }) {
  return <>
    <div className="welcome-row"><div><div className="eyebrow">YOUR WORKSPACE</div><h1>Analysis history</h1><p className="page-description">Review previous farm analysis sessions saved in this browser.</p></div></div>
    <section className="panel table-panel">
      <div className="panel-heading"><div><h3>All analysis sessions</h3><p>{history.length} saved sessions</p></div></div>
      {history.length ? history.map(item => (
        <button className="history-row" key={item.id} onClick={() => onOpen(item)}>
          <div className="history-icon"><Sprout size={19} /></div>
          <div className="history-main"><strong>{item.farm.intended_crop || "Farm analysis"}</strong><span><MapPin size={12} /> {item.farm.location} · {item.farm.season} · {new Date(item.createdAt).toLocaleString()}</span></div>
          <StatusPill status={item.result.status} /><ChevronRight size={17} className="row-chevron" />
        </button>
      )) : <div className="empty-row">No saved analyses yet. Start by creating a new farm analysis.</div>}
    </section>
  </>;
}

function ReportsPage({ latest, onOpen }) {
  return <>
    <div className="welcome-row"><div><div className="eyebrow">DOCUMENT CENTRE</div><h1>Reports</h1><p className="page-description">Access your latest integrated agricultural assessment.</p></div></div>
    {latest ? <section className="panel report-download-panel"><div className="report-download-icon"><FileText size={28} /></div><div><h3>Latest farm intelligence report</h3><p>{latest.farm.location} · {new Date(latest.createdAt).toLocaleString()}</p><span className="subtle-tag">EXECUTION {latest.id}</span></div><button className="primary-button" onClick={onOpen}>View report <ArrowUpRight size={16} /></button></section> : <EmptyState title="No reports available" text="Complete your first farm analysis to generate reports." onAction={() => { window.dispatchEvent(new CustomEvent("navigate-analysis")); }} />}
    <div className="notice-card"><AlertCircle size={19} /><div><strong>Report export</strong><p>PDF export and server-side report storage are planned for the next integration stage.</p></div></div>
  </>;
}

function SettingsPage({ apiOnline, onRefresh }) {
  return <>
    <div className="welcome-row"><div><div className="eyebrow">CONFIGURATION</div><h1>Settings</h1><p className="page-description">Application connectivity and environment information.</p></div></div>
    <section className="panel settings-panel"><h3>Backend connection</h3><p>AgriSense communicates with the local FastAPI service through the Vite development proxy.</p><div className="setting-row"><div><strong>FastAPI service</strong><span>http://127.0.0.1:8000</span></div><StatusPill status={apiOnline ? "success" : "failed"} /></div><button className="secondary-button" onClick={onRefresh}><RefreshCw size={16} /> Check connection</button></section>
    <section className="panel settings-panel"><h3>Application architecture</h3><div className="architecture-list"><span>Frontend <strong>React + Vite</strong></span><span>Backend <strong>FastAPI</strong></span><span>Agent orchestration <strong>LangGraph</strong></span><span>Vector retrieval <strong>ChromaDB</strong></span><span>Language model <strong>OpenRouter</strong></span></div></section>
    <div className="notice-card"><AlertCircle size={19} /><div><strong>Local history storage</strong><p>Analysis history is currently stored in this browser. It is not yet shared across devices or users.</p></div></div>
  </>;
}

function EmptyState({ title, text, onAction }) {
  return <div className="empty-state panel"><div className="empty-icon"><Sprout size={28} /></div><h2>{title}</h2><p>{text}</p><button className="primary-button" onClick={onAction}><Plus size={17} /> Start farm analysis</button></div>;
}

export default App;

