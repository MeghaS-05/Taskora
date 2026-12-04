import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Bot, CalendarDays,
  Check, CheckCircle2, ChevronDown, CircleHelp, ClipboardList, Clock3,
  FolderKanban, LayoutDashboard, LogOut, Menu, MessageCircle, Plus,
  Send, Settings, Sparkles, Users, X, AlertCircle, RefreshCw, NotebookPen
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, Pie, PieChart, Cell, ResponsiveContainer,
  Tooltip, XAxis, YAxis, BarChart, Bar
} from "recharts";
import { api, getToken } from "./services/api";
import "./App.css";

const PALETTE = ["#2c8790", "#a8d78c", "#e9c95e", "#195c70"];

function formatDate(value) {
  if (!value) return "No date";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function initials(name = "Taskora User") {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

function StatCard({ label, value, note, icon: Icon, tone = "yellow" }) {
  return (
    <article className={`stat-card stat-${tone}`}>
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon"><Icon size={19} /></span>
      </div>
      <div className="stat-value">{value ?? 0}</div>
      <div className="stat-note">{note}</div>
    </article>
  );
}

function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await api.login(email.trim(), password);
      if (!result?.access_token) throw new Error("The login response did not include an access token.");
      localStorage.setItem("taskora_token", result.access_token);
      onLogin();
    } catch (err) {
      setError(err.message || "We couldn't sign you in. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-paper">
        <div className="brand-mark"><NotebookPen size={25} /></div>
        <p className="eyebrow">A little more organized, every day</p>
        <h1>Welcome back<span>.</span></h1>
        <p className="login-intro">Pick up where your team left off. Your projects are right where you left them.</p>
        <form onSubmit={submit} className="login-form">
          <label htmlFor="email">Email address</label>
          <input id="email" type="email" autoComplete="username" placeholder="you@company.com" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <label htmlFor="password">Password</label>
          <input id="password" type="password" autoComplete="current-password" placeholder="Enter your password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          {error && <div className="inline-error"><AlertCircle size={16} />{error}</div>}
          <button className="primary-button login-submit" disabled={busy}>{busy ? "Signing you in..." : "Sign in"} <ArrowRight size={17} /></button>
        </form>
        <p className="login-foot">A calmer place to plan, make progress and get things done.</p>
      </section>
      <aside className="login-note">
        <div className="note-lines">
          <span className="note-label">TODAY'S NOTE</span>
          <h2>Good work<br />happens one<br /><em>small step</em><br />at a time.</h2>
          <div className="note-check"><CheckCircle2 size={18} /> Make a plan</div>
          <div className="note-check"><CheckCircle2 size={18} /> Do the next thing</div>
          <div className="note-check"><CheckCircle2 size={18} /> Celebrate progress</div>
        </div>
        <span className="paper-tape" />
      </aside>
    </main>
  );
}

function Sidebar({ active, setActive, onLogout, mobileOpen, closeMobile }) {
  const nav = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "projects", label: "Projects", icon: FolderKanban },
    { id: "tasks", label: "My tasks", icon: ClipboardList },
    { id: "team", label: "Team", icon: Users },
    { id: "assistant", label: "AI assistant", icon: Sparkles },
  ];
  return (
    <>
      {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={closeMobile} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-mark small"><NotebookPen size={20} /></div>
          <span>taskora<span className="brand-dot">.</span></span>
          <button className="icon-button mobile-close" onClick={closeMobile} aria-label="Close menu"><X size={19} /></button>
        </div>
        <div className="workspace-switch">
          <div className="workspace-avatar">T</div>
          <div><strong>My workspace</strong><small>Personal space</small></div>
          <ChevronDown size={16} />
        </div>
        <p className="nav-caption">WORKSPACE</p>
        <nav className="main-nav">
          {nav.map(({ id, label, icon: Icon }) => (
            <button key={id} className={`nav-link ${active === id ? "active" : ""}`} onClick={() => { setActive(id); closeMobile(); }}>
              <Icon size={18} /><span>{label}</span>{id === "assistant" && <span className="nav-new">AI</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-tip"><Sparkles size={17} /><strong>A small reminder</strong><p>Progress isn't always loud. Keep showing up.</p></div>
          <button className="nav-link" onClick={onLogout}><LogOut size={18} /><span>Sign out</span></button>
        </div>
      </aside>
    </>
  );
}

function Dashboard({ data, loading, onRefresh, onNavigate }) {
  const summary = data?.summary || {};
  const statusData = data?.task_status_chart || [];
  const projects = data?.project_progress || [];
  const workload = data?.team_workload || [];
  const deadlines = data?.upcoming_deadlines || [];
  const activity = data?.recent_activity || [];
  const overdue = data?.overdue?.tasks || [];

  const completion = summary.total_tasks
    ? Math.round((summary.completed_tasks / summary.total_tasks) * 100)
    : 0;

  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <p className="eyebrow">YOUR WORKSPACE, AT A GLANCE</p>
          <h1>Good things are <em>in progress.</em></h1>
          <p className="page-subtitle">Here's what's happening across your projects today.</p>
        </div>
        <button className="outline-button" onClick={onRefresh} disabled={loading}><RefreshCw size={16} className={loading ? "spin" : ""} /> Refresh</button>
      </div>

      {loading && !data ? <div className="loading-paper"><RefreshCw className="spin" /> Gathering your workspace notes...</div> : (
        <>
          <section className="stats-grid">
            <StatCard label="Projects" value={summary.total_projects} note="Across your workspaces" icon={FolderKanban} tone="yellow" />
            <StatCard label="All tasks" value={summary.total_tasks} note={`${completion}% completed so far`} icon={ClipboardList} tone="green" />
            <StatCard label="In progress" value={summary.in_progress_tasks} note="Work currently moving" icon={Activity} tone="aqua" />
            <StatCard label="Past due" value={summary.overdue_tasks} note="Worth a closer look" icon={Clock3} tone="rose" />
          </section>

          <section className="dashboard-grid">
            <article className="paper-card status-card">
              <div className="card-heading"><div><p className="eyebrow">THE BIG PICTURE</p><h2>Task progress</h2></div><span className="round-icon"><Activity size={18} /></span></div>
              <div className="chart-row">
                <div className="donut-wrap">
                  <ResponsiveContainer width="100%" height={190}>
                    <PieChart><Pie data={statusData} dataKey="count" nameKey="status" innerRadius={58} outerRadius={78} paddingAngle={4} stroke="none">
                      {statusData.map((entry, index) => <Cell key={entry.status} fill={PALETTE[index % PALETTE.length]} />)}
                    </Pie><Tooltip /></PieChart>
                  </ResponsiveContainer>
                  <div className="donut-center"><strong>{completion}%</strong><span>complete</span></div>
                </div>
                <div className="legend-list">
                  {statusData.map((item, index) => <div className="legend-item" key={item.status}><span className="legend-dot" style={{ background: PALETTE[index % PALETTE.length] }} /><span>{item.status.replace("_", " ")}</span><strong>{item.count}</strong></div>)}
                </div>
              </div>
              <div className="completion-track"><span style={{ width: `${completion}%` }} /></div>
              <p className="muted-small">{summary.completed_tasks || 0} of {summary.total_tasks || 0} tasks completed. Keep the momentum going.</p>
            </article>

            <article className="paper-card deadline-card">
              <div className="card-heading"><div><p className="eyebrow">COMING UP</p><h2>Next deadlines</h2></div><CalendarDays size={19} /></div>
              {deadlines.length ? <div className="deadline-list">{deadlines.slice(0, 5).map((task) => <div className="deadline-item" key={task.task_id}><div className="deadline-date"><strong>{new Date(task.due_date).getDate()}</strong><span>{new Date(task.due_date).toLocaleDateString(undefined, { month: "short" })}</span></div><div className="deadline-info"><strong>{task.title || "Untitled task"}</strong><span>{task.status?.replace("_", " ") || "Task"}</span></div><ArrowUpRight size={16} /></div>)}</div> : <div className="empty-note"><CheckCircle2 size={22} /><p>Nothing due in the next seven days. Enjoy the breathing room.</p></div>}
            </article>

            <article className="paper-card projects-card">
              <div className="card-heading"><div><p className="eyebrow">WHAT'S MOVING</p><h2>Project progress</h2></div><button className="text-button" onClick={() => onNavigate("projects")}>See all <ArrowRight size={15} /></button></div>
              {projects.length ? <div className="project-list">{projects.slice(0, 5).map((project) => <div className="project-row" key={project.project_id}><div className="project-row-top"><div><span className="project-bullet" /><strong>{project.name || "Untitled project"}</strong></div><span className="project-percent">{Math.round(project.progress_percentage || 0)}%</span></div><div className="progress-track"><span style={{ width: `${Math.min(100, Math.max(0, project.progress_percentage || 0))}%` }} /></div><p>{project.completed_tasks || 0} of {project.total_tasks || 0} tasks done</p></div>)}</div> : <div className="empty-note">No projects to show yet.</div>}
            </article>

            <article className="paper-card overdue-card">
              <div className="card-heading"><div><p className="eyebrow">A GENTLE NUDGE</p><h2>Needs attention</h2></div><span className="overdue-count">{summary.overdue_tasks || 0}</span></div>
              {overdue.length ? <div className="simple-list">{overdue.slice(0, 4).map((task) => <div className="simple-list-item" key={task.task_id}><AlertCircle size={16} /><div><strong>{task.title || "Untitled task"}</strong><span>Due {formatDate(task.due_date)}</span></div></div>)}</div> : <div className="empty-note"><Check size={21} /><p>You're all caught up. No overdue tasks.</p></div>}
            </article>

            <article className="paper-card workload-card">
              <div className="card-heading"><div><p className="eyebrow">THE TEAM</p><h2>Workload</h2></div><Users size={19} /></div>
              {workload.length ? <div className="workload-list">{workload.slice(0, 5).map((member) => <div className="workload-row" key={member.user_id}><div className="person-avatar">{initials(member.name)}</div><div className="workload-person"><strong>{member.name}</strong><span>{member.total_assigned} assigned · {member.completed} done</span></div><div className="workload-mini"><span style={{ width: `${member.total_assigned ? (member.completed / member.total_assigned) * 100 : 0}%` }} /></div></div>)}</div> : <div className="empty-note">Team assignments will appear here.</div>}
            </article>

            <article className="paper-card activity-card">
              <div className="card-heading"><div><p className="eyebrow">THE LATEST</p><h2>Recent activity</h2></div><MessageCircle size={19} /></div>
              {activity.length ? <div className="activity-list">{activity.slice(0, 6).map((item) => <div className="activity-item" key={item.activity_id}><div className="activity-avatar">{initials(item.user_name)}</div><div><p><strong>{item.user_name}</strong> {item.action || "updated a task"}</p><span>{item.task_title || "A task"} · {item.created_at ? new Date(item.created_at).toLocaleString() : "Recently"}</span></div></div>)}</div> : <div className="empty-note">Updates from your team will show up here.</div>}
            </article>
          </section>
        </>
      )}
    </div>
  );
}

function Assistant({ onAsk }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    if (!question.trim()) return;
    setBusy(true); setError(""); setAnswer("");
    try {
      const result = await onAsk(question.trim());
      setAnswer(result.answer || "I couldn't find an answer in the available project data.");
    } catch (err) {
      setError(err.message || "The assistant couldn't respond just now.");
    } finally { setBusy(false); }
  }

  return <div className="page-content assistant-page">
    <div className="page-heading"><div><p className="eyebrow">A HELPFUL SECOND BRAIN</p><h1>Ask your <em>project assistant.</em></h1><p className="page-subtitle">Get a clearer picture of your work, spot blockers and decide what to tackle next.</p></div><span className="assistant-large-icon"><Bot size={27} /></span></div>
    <section className="assistant-panel">
      <div className="assistant-welcome"><Sparkles size={22} /><h2>What would you like to figure out?</h2><p>I'll use the project information available in your Taskora workspace to help.</p></div>
      <div className="suggestion-row">
        {["Summarize my project progress", "What should I focus on next?", "Which tasks are overdue?", "How is the team workload looking?"].map((suggestion) => <button key={suggestion} className="suggestion-chip" onClick={() => setQuestion(suggestion)}>{suggestion}</button>)}
      </div>
      <form className="assistant-form" onSubmit={submit}><textarea value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask something about your projects..." rows={3} /><button className="primary-button" disabled={busy || !question.trim()}>{busy ? "Thinking..." : "Ask Taskora"} <Send size={16} /></button></form>
      {error && <div className="inline-error"><AlertCircle size={16} />{error}</div>}
      {answer && <article className="answer-paper"><div className="answer-heading"><Bot size={18} /><strong>Taskora says</strong></div><p>{answer}</p></article>}
    </section>
  </div>;
}

function SimplePage({ type, onNavigate }) {
  const content = {
    projects: ["Your projects", "A home for the work you're moving forward.", "Project management screens are the next integration step."],
    tasks: ["Your tasks", "The next small steps, all in one place.", "Task lists and task updates are coming in the next frontend step."],
    team: ["Your people", "Good work is better when it's shared.", "Workspace members and team roles will appear here once connected."],
  }[type];
  return <div className="page-content"><div className="page-heading"><div><p className="eyebrow">TASKORA WORKSPACE</p><h1>{content[0]}</h1><p className="page-subtitle">{content[1]}</p></div></div><section className="paper-card coming-soon"><div className="coming-icon"><NotebookPen size={24} /></div><h2>Let's fill this page in.</h2><p>{content[2]}</p><button className="primary-button" onClick={() => onNavigate("overview")}>Back to overview <ArrowRight size={16} /></button></section></div>;
}

export default function App() {
  const [authenticated, setAuthenticated] = useState(Boolean(getToken()));
  const [active, setActive] = useState("overview");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true); setError("");
    try { setData(await api.dashboard()); }
    catch (err) {
      setError(err.message || "We couldn't load your dashboard.");
      if (/token|credential|unauthorized|401/i.test(err.message || "")) {
        localStorage.removeItem("taskora_token");
        setAuthenticated(false);
      }
    } finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (authenticated) loadDashboard();
  }, [authenticated, loadDashboard]);

  function logout() {
    localStorage.removeItem("taskora_token");
    setData(null); setAuthenticated(false); setActive("overview");
  }

  if (!authenticated) return <Login onLogin={() => setAuthenticated(true)} />;

  return <div className="app-shell">
    <Sidebar active={active} setActive={setActive} onLogout={logout} mobileOpen={mobileOpen} closeMobile={() => setMobileOpen(false)} />
    <main className="main-area">
      <header className="topbar">
        <button className="icon-button menu-trigger" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={21} /></button>
        <div className="breadcrumb">My workspace <span>/</span> <strong>{active === "overview" ? "Overview" : active === "assistant" ? "AI assistant" : active[0].toUpperCase() + active.slice(1)}</strong></div>
        <div className="topbar-right"><span className="today-label">{new Date().toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}</span><div className="profile-avatar">T</div></div>
      </header>
      {error && <div className="global-error"><AlertCircle size={17} />{error}<button onClick={loadDashboard}>Try again</button></div>}
      {active === "overview" && <Dashboard data={data} loading={loading} onRefresh={loadDashboard} onNavigate={setActive} />}
      {active === "assistant" && <Assistant onAsk={(question) => api.askAI(question)} />}
      {["projects", "tasks", "team"].includes(active) && <SimplePage type={active} onNavigate={setActive} />}
    </main>
  </div>;
}
