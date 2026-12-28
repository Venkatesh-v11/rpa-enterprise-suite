"""
export_dashboard.py
Builds a self-contained HTML operations console from rpa_master.db.
Run: python Scripts/export_dashboard.py
"""
from __future__ import annotations
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\RPA_Enterprise_Suite")
DB = ROOT / "Database" / "rpa_master.db"
CFG = ROOT / "Config" / "config.json"
OUT = ROOT / "Dashboard" / "index.html"

DELAY_STATUS = "DELAY_ALERT_SENT"
RECENT_LOG_LIMIT = 25

HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Enterprise RPA Suite - Operations Console</title>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=Cormorant+Garamond:wght@400;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
    --bg: #07090f; --bg-2: #0d1120; --panel: #121829;
    --gold: #d4af37; --gold-bright: #f4d03f; --gold-soft: rgba(212,175,55,0.35);
    --ivory: #f5f1e8; --text: #cfc9ba; --text-dim: #7a7466;
    --success: #6ee7a0; --warn: #fbbf24; --danger: #f87171; --info: #93c5fd;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
    font-family: 'Cormorant Garamond', Georgia, serif; background: var(--bg);
    color: var(--text); min-height: 100vh; font-size: 17px; line-height: 1.6;
    background-image: radial-gradient(ellipse at 15% 0%, rgba(212,175,55,0.09), transparent 55%),
                      radial-gradient(ellipse at 85% 100%, rgba(30,58,138,0.14), transparent 55%);
    background-attachment: fixed;
}
.container { max-width: 1400px; margin: 0 auto; padding: 3rem 2rem 4rem; }
header { text-align: center; padding: 2.5rem 0 3rem; margin-bottom: 3.5rem; }
h1 { font-family: 'Cinzel', serif; font-size: 3rem; font-weight: 600; letter-spacing: 0.14em; color: var(--gold); text-shadow: 0 0 30px rgba(212,175,55,0.45); }
h1 .sub { display: block; font-family: 'Cormorant Garamond', serif; font-size: 1.05rem; letter-spacing: 0.4em; color: var(--text-dim); margin-top: 0.8rem; text-transform: uppercase; }
.date-stamp { margin-top: 1.4rem; font-size: 0.95rem; color: var(--text-dim); font-style: italic; }
.section-title { font-family: 'Cinzel', serif; font-size: 1.35rem; letter-spacing: 0.22em; text-transform: uppercase; color: var(--gold); margin-bottom: 1.5rem; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1.4rem; margin-bottom: 4rem; }
.stat { background: linear-gradient(145deg, var(--panel), var(--bg-2)); border: 1px solid var(--gold-soft); padding: 1.6rem 1.2rem; text-align: center; transition: transform 0.35s, border-color 0.35s; }
.stat:hover { transform: translateY(-5px); border-color: var(--gold); }
.stat-value { font-family: 'Cinzel', serif; font-size: 2.1rem; font-weight: 600; color: var(--gold-bright); line-height: 1; margin-bottom: 0.5rem; }
.stat-label { font-size: 0.8rem; letter-spacing: 0.18em; text-transform: uppercase; color: var(--text-dim); }
.projects { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.75rem; margin-bottom: 4rem; }
.project { background: linear-gradient(145deg, var(--panel), var(--bg-2)); border: 1px solid var(--gold-soft); padding: 1.8rem; transition: transform 0.45s, border-color 0.45s; }
.project:hover { transform: translateY(-6px); border-color: var(--gold); }
.project-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 1rem; }
.project-icon { font-size: 2.2rem; }
.project-id { font-family: 'Cinzel', serif; font-size: 0.78rem; letter-spacing: 0.25em; color: var(--text-dim); }
.project-title { font-family: 'Cinzel', serif; font-size: 1.2rem; font-weight: 500; color: var(--ivory); margin-bottom: 0.7rem; word-break: break-word; }
.project-desc { font-size: 0.95rem; color: var(--text-dim); margin-bottom: 1.2rem; font-style: italic; }
.project-metrics { display: flex; gap: 1.6rem; padding-top: 1rem; border-top: 1px solid rgba(212,175,55,0.22); margin-top: 1rem; }
.metric { display: flex; flex-direction: column; }
.metric-value { font-family: 'Cinzel', serif; font-size: 1.35rem; color: var(--gold-bright); font-weight: 600; }
.metric-label { font-size: 0.72rem; letter-spacing: 0.16em; text-transform: uppercase; color: var(--text-dim); }
.badge { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.28rem 0.7rem; font-size: 0.72rem; letter-spacing: 0.14em; text-transform: uppercase; font-family: 'JetBrains Mono', monospace; }
.badge.success { color: var(--success); border: 1px solid rgba(110,231,160,0.42); background: rgba(110,231,160,0.08); }
.badge.warn    { color: var(--warn);    border: 1px solid rgba(251,191,36,0.42);  background: rgba(251,191,36,0.08); }
.badge.danger  { color: var(--danger);  border: 1px solid rgba(248,113,113,0.42); background: rgba(248,113,113,0.08); }
.log-table { width: 100%; border-collapse: collapse; background: linear-gradient(145deg, var(--panel), var(--bg-2)); border: 1px solid var(--gold-soft); }
.log-table th, .log-table td { padding: 0.85rem 1.2rem; text-align: left; font-size: 0.95rem; border-bottom: 1px solid rgba(212,175,55,0.1); vertical-align: top; }
.log-table th { font-family: 'Cinzel', serif; font-size: 0.78rem; letter-spacing: 0.18em; text-transform: uppercase; color: var(--gold); background: rgba(212,175,55,0.06); }
.log-table tr:last-child td { border-bottom: none; }
.log-time { font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; color: var(--text-dim); white-space: nowrap; }
.log-project { font-family: 'Cinzel', serif; font-size: 0.85rem; letter-spacing: 0.1em; color: var(--ivory); }
.log-subflow { font-style: italic; color: var(--text-dim); }
.empty { text-align: center; padding: 2.5rem; color: var(--text-dim); font-style: italic; }
footer { text-align: center; margin-top: 4rem; padding-top: 2.5rem; border-top: 1px solid var(--gold-soft); font-size: 0.88rem; color: var(--text-dim); font-style: italic; }
@media (max-width: 768px) {
    h1 { font-size: 2rem; }
    .container { padding: 2rem 1rem; }
    .log-table th:nth-child(4), .log-table td:nth-child(4) { display: none; }
}
</style>
</head>
<body>
<div class="container">
    <header>
        <h1>Enterprise RPA Suite<span class="sub">Operations Console</span></h1>
        <div class="date-stamp" id="dateStamp"></div>
    </header>

    <section>
        <h2 class="section-title">Telemetry Overview</h2>
        <div class="stats" id="statsGrid"></div>
    </section>

    <section>
        <h2 class="section-title">Bot Fleet</h2>
        <div class="projects" id="projectsGrid"></div>
    </section>

    <section>
        <h2 class="section-title">Recent Activity</h2>
        <table class="log-table">
            <thead>
                <tr><th>Timestamp</th><th>Project</th><th>Subflow</th><th>Status</th><th>Details</th></tr>
            </thead>
            <tbody id="logBody"></tbody>
        </table>
    </section>

    <footer>Enterprise RPA Automation Suite<br>Self-Healing Workflows and Resilient Business Process Orchestration</footer>
</div>

<script>
const DATA = __DATA__;

/* HTML-escape helper: every database value passes through this before innerHTML */
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const fmt = (n) => (n ?? 0).toLocaleString();
const tsShort = (s) => s ? String(s).replace('T', ' ').slice(0, 19) : '-';
const timeAgo = (s) => {
    if (!s) return '-';
    const diff = (Date.now() - new Date(String(s).replace(' ', 'T')).getTime()) / 1000;
    if (isNaN(diff) || diff < 0) return 'just now';
    if (diff < 60) return Math.floor(diff) + 's ago';
    if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
    if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
    return Math.floor(diff / 86400) + 'd ago';
};

document.getElementById('dateStamp').textContent =
    'Generated ' + new Date(DATA.generated).toLocaleString() + ' (refresh the page to update)';

/* Stats */
const s = DATA.stats;
const stats = [
    { v: fmt(s.total_logs),      l: 'Total Runs' },
    { v: fmt(s.success_count),   l: 'Successful' },
    { v: fmt(s.exception_count), l: 'Exceptions' },
    { v: fmt(s.prices_tracked),  l: 'Prices Tracked' },
    { v: fmt(s.heals_total),     l: 'Auto-Healed' },
    { v: String(DATA.business_rules.amount_tolerance), l: 'Ledger Tolerance' },
];
document.getElementById('statsGrid').innerHTML = stats.map(x => `
    <div class="stat">
        <div class="stat-value">${esc(x.v)}</div>
        <div class="stat-label">${esc(x.l)}</div>
    </div>`).join('');

/* Bot cards: one per project found in the logs */
const projectsGrid = document.getElementById('projectsGrid');
if (!DATA.projects.length) {
    projectsGrid.innerHTML = '<p class="empty">No bot projects have logged runs yet.</p>';
} else {
    projectsGrid.innerHTML = DATA.projects.map((p, i) => {
        const rate = p.runs ? Math.round((p.successes / p.runs) * 100) : 0;
        const status = rate === 100 ? 'success' : rate >= 50 ? 'warn' : 'danger';
        const statusText = rate === 100 ? 'All Green' : rate >= 50 ? 'Partial' : 'Failing';
        return `
        <div class="project">
            <div class="project-header">
                <div class="project-icon">⚙️</div>
                <div class="project-id">P${esc(String(i + 1).padStart(2, '0'))}</div>
            </div>
            <h3 class="project-title">${esc(p.project_name)}</h3>
            <p class="project-desc">Last run ${esc(timeAgo(p.last_run))}.</p>
            <span class="badge ${status}">${esc(statusText)}</span>
            <div class="project-metrics">
                <div class="metric"><span class="metric-value">${esc(fmt(p.runs))}</span><span class="metric-label">Runs</span></div>
                <div class="metric"><span class="metric-value">${esc(rate)}%</span><span class="metric-label">Success</span></div>
            </div>
        </div>`;
    }).join('');
}

/* Recent activity */
const statusBadge = (st) => {
    if (st === 'SUCCESS') return '<span class="badge success">Success</span>';
    if (st === 'BUSINESS_EXCEPTION') return '<span class="badge warn">Business</span>';
    return '<span class="badge danger">System</span>';
};
const logBody = document.getElementById('logBody');
if (!DATA.logs.length) {
    logBody.innerHTML = '<tr><td colspan="5" class="empty">No activity recorded yet.</td></tr>';
} else {
    logBody.innerHTML = DATA.logs.map(l => `
        <tr>
            <td class="log-time">${esc(tsShort(l.timestamp))}<br><span style="opacity:0.55;">${esc(timeAgo(l.timestamp))}</span></td>
            <td class="log-project">${esc(l.project_name)}</td>
            <td class="log-subflow">${esc(l.subflow_name || '-')}</td>
            <td>${statusBadge(l.status)}</td>
            <td style="font-size:0.88rem;color:var(--text-dim);">${esc(l.error_message || '-')}</td>
        </tr>`).join('');
}
</script>
</body>
</html>
'''


def require_database(db_path: Path = DB) -> None:
    """Stop with a clear message instead of silently creating an empty database."""
    if not db_path.exists():
        sys.exit(f"Database not found: {db_path}")


def load_business_rules(cfg_path: Path = CFG) -> dict:
    if not cfg_path.exists():
        sys.exit(f"Config file not found: {cfg_path}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if "business_rules" not in cfg or "amount_tolerance" not in cfg["business_rules"]:
        sys.exit("config.json must contain business_rules.amount_tolerance")
    return cfg["business_rules"]


def _scalar(con: sqlite3.Connection, sql: str, params: tuple = ()):
    return con.execute(sql, params).fetchone()[0]


def query_data(db_path: Path = DB, business_rules: dict | None = None) -> dict:
    require_database(db_path)
    rules = business_rules or load_business_rules()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        logs = [dict(r) for r in con.execute(
            "SELECT log_id, project_name, subflow_name, status, error_message, timestamp "
            "FROM bot_execution_logs ORDER BY log_id DESC LIMIT ?", (RECENT_LOG_LIMIT,))]

        projects = [dict(r) for r in con.execute(
            "SELECT project_name, COUNT(*) AS runs, "
            "SUM(CASE WHEN status='SUCCESS' THEN 1 ELSE 0 END) AS successes, "
            "MAX(timestamp) AS last_run "
            "FROM bot_execution_logs GROUP BY project_name ORDER BY project_name")]

        stats = {
            "total_logs":        _scalar(con, "SELECT COUNT(*) FROM bot_execution_logs"),
            "success_count":     _scalar(con, "SELECT COUNT(*) FROM bot_execution_logs WHERE status='SUCCESS'"),
            "exception_count":   _scalar(con, "SELECT COUNT(*) FROM bot_execution_logs WHERE status!='SUCCESS'"),
            "prices_tracked":    _scalar(con, "SELECT COUNT(*) FROM price_targets"),
            "heals_total":       _scalar(con, "SELECT COALESCE(SUM(heal_count), 0) FROM price_targets"),
            "shipments_total":   _scalar(con, "SELECT COUNT(*) FROM shipments"),
            "shipments_delayed": _scalar(con, "SELECT COUNT(*) FROM shipments WHERE status=?", (DELAY_STATUS,)),
            "qa_total":          _scalar(con, "SELECT COUNT(*) FROM qa_test_results"),
            "qa_pass":           _scalar(con, "SELECT COUNT(*) FROM qa_test_results WHERE result='PASS'"),
        }
    finally:
        con.close()

    return {
        "generated": datetime.now().isoformat(),
        "business_rules": {"amount_tolerance": rules["amount_tolerance"]},
        "stats": stats,
        "projects": projects,
        "logs": logs,
    }


def render_html(data: dict) -> str:
    # Escape "</" so embedded JSON cannot close the surrounding <script> tag.
    data_json = json.dumps(data).replace("</", "<\\/")
    return HTML_TEMPLATE.replace("__DATA__", data_json)


def main() -> None:
    data = query_data()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render_html(data), encoding="utf-8")
    print(f"[OK] Dashboard generated: {OUT}")
    print(f"[OK] File size: {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()