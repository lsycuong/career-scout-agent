import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import uvicorn
import yaml
from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from hunter.evaluator import evaluate_job, load_profiles
from hunter.storage import (
    get_job_by_id,
    get_stats,
    list_jobs,
    save_evaluation,
    update_job_status,
)
from run_hunter import cmd_eval, cmd_scan

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

_task_lock = threading.Lock()
_task_state: dict[str, Any] = {"running": False, "label": "", "last_msg": "Sẵn sàng"}


def _load_cfg() -> dict[str, Any]:
    with open(ROOT / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _run_bg(label: str, fn) -> bool:
    with _task_lock:
        if _task_state["running"]:
            return False
        _task_state["running"] = True
        _task_state["label"] = label
        _task_state["last_msg"] = f"Đang chạy: {label}..."

    def worker():
        try:
            fn()
            with _task_lock:
                _task_state["last_msg"] = f"Hoàn tất: {label}"
        except Exception as exc:
            with _task_lock:
                _task_state["last_msg"] = f"Lỗi ({label}): {exc}"
        finally:
            with _task_lock:
                _task_state["running"] = False

    threading.Thread(target=worker, daemon=True).start()
    return True


async def index(request: Request) -> HTMLResponse:
    return HTMLResponse(HTML_PAGE)


async def api_jobs(request: Request) -> JSONResponse:
    qp = request.query_params
    min_score_raw = qp.get("min_score", "")
    min_score = float(min_score_raw) if min_score_raw else None
    jobs = list_jobs(
        status=qp.get("status", ""),
        persona=qp.get("persona", ""),
        engagement_type=qp.get("engagement_type", ""),
        min_score=min_score,
        q=qp.get("q", ""),
        limit=250,
    )
    return JSONResponse({"stats": get_stats(), "jobs": jobs})


async def api_task_status(request: Request) -> JSONResponse:
    return JSONResponse(_task_state)


async def api_scan(request: Request) -> JSONResponse:
    body = await request.json() if await request.body() else {}
    skip_jobspy = bool(body.get("skip_jobspy", False))
    cfg = _load_cfg()
    label = "Quét nhanh (RemoteOK/WWR/Reddit)" if skip_jobspy else "Quét đầy đủ (+JobSpy)"
    ok = _run_bg(label, lambda: cmd_scan(cfg, skip_jobspy=skip_jobspy))
    return JSONResponse({"started": ok, "state": _task_state})


async def api_eval_batch(request: Request) -> JSONResponse:
    body = await request.json() if await request.body() else {}
    limit = int(body.get("limit", 15))
    cfg = _load_cfg()
    ok = _run_bg(f"Chấm {limit} job qua DeepSeek", lambda: cmd_eval(cfg, limit=limit))
    return JSONResponse({"started": ok, "state": _task_state})


async def api_eval_one(request: Request) -> JSONResponse:
    job_id = int(request.path_params["job_id"])
    job = get_job_by_id(job_id)
    if not job:
        return JSONResponse({"error": "Not found"}, status_code=404)
    cfg = _load_cfg()
    profiles = load_profiles(cfg["personas"])
    min_score = float(cfg.get("scoring", {}).get("min_score_to_draft", 3.5))
    exclude_kw = cfg.get("filters", {}).get("exclude_keywords", [])
    res = evaluate_job(job, profiles, cfg.get("llm", {}), exclude_kw)
    status = "drafted" if res["score"] >= min_score else "evaluated"
    save_evaluation(
        job_id=job_id,
        matched_persona=res["matched_persona"],
        engagement_type=res["engagement_type"],
        score=res["score"],
        summary_vi=res["summary_vi"],
        proposal_draft=res["proposal_draft"],
        status=status,
    )
    return JSONResponse({"job": get_job_by_id(job_id)})


async def api_update_status(request: Request) -> JSONResponse:
    job_id = int(request.path_params["job_id"])
    body = await request.json()
    status = str(body.get("status", "")).strip()
    if status not in {"new", "evaluated", "drafted", "applied", "skipped"}:
        return JSONResponse({"error": "Invalid status"}, status_code=400)
    ok = update_job_status(job_id, status)
    return JSONResponse({"ok": ok})


async def api_apply(request: Request) -> JSONResponse:
    job_id = int(request.path_params["job_id"])
    job = get_job_by_id(job_id)
    if not job:
        return JSONResponse({"error": "Not found"}, status_code=404)
    subprocess.Popen(
        [sys.executable, str(ROOT / "run_hunter.py"), "apply", str(job_id)],
        cwd=str(ROOT),
    )
    return JSONResponse({"launched": True, "job_id": job_id})


async def api_profiles_get(request: Request) -> JSONResponse:
    profiles_dir = ROOT / "profiles"
    items = {}
    for p in sorted(profiles_dir.glob("*.md")):
        items[p.stem] = p.read_text(encoding="utf-8")
    return JSONResponse({"profiles": items})


async def api_profiles_save(request: Request) -> JSONResponse:
    name = request.path_params["name"]
    if name not in {"dev_fullstack", "design_uiux", "ai_automation"}:
        return JSONResponse({"error": "Invalid profile"}, status_code=400)
    body = await request.json()
    content = str(body.get("content", ""))
    (ROOT / "profiles" / f"{name}.md").write_text(content, encoding="utf-8")
    return JSONResponse({"ok": True})


HTML_PAGE = r"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Job Hunter Control Center</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen">
  <div class="max-w-7xl mx-auto px-4 py-6 space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-white">Job Hunter Control Center</h1>
        <p class="text-xs text-slate-400 mt-0.5">JobSpy + RemoteOK + WWR + Reddit • Model: <span class="text-emerald-400 font-mono">deepseek-v4-flash-0731</span> • Auto-fill: <span class="text-cyan-400 font-mono">browser-use</span></p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button onclick="triggerScan(true)" class="px-3 py-2 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 border border-slate-700">Quét nhanh (RSS/API)</button>
        <button onclick="triggerScan(false)" class="px-3 py-2 text-xs font-medium rounded bg-cyan-600 hover:bg-cyan-500 text-white">Quét đầy đủ (+JobSpy)</button>
        <button onclick="triggerEval()" class="px-3 py-2 text-xs font-medium rounded bg-emerald-600 hover:bg-emerald-500 text-white">Chấm 15 tin mới</button>
        <button onclick="openProfiles()" class="px-3 py-2 text-xs font-medium rounded bg-slate-800 hover:bg-slate-700 border border-slate-700">Sửa Profiles</button>
      </div>
    </header>

    <div id="statusBar" class="text-xs font-mono px-3 py-2 rounded bg-slate-900 border border-slate-800 text-slate-300 flex justify-between items-center">
      <span id="taskText">Đang tải dữ liệu...</span>
      <span class="text-slate-500">DB: data/jobs.db</span>
    </div>

    <section class="grid grid-cols-2 sm:grid-cols-5 gap-3" id="statsGrid"></section>

    <section class="grid grid-cols-1 sm:grid-cols-5 gap-3 bg-slate-900/70 p-3 rounded-lg border border-slate-800">
      <input id="q" type="text" placeholder="Tìm theo tiêu đề, công ty, từ khóa..." oninput="loadJobs()" class="bg-slate-950 border border-slate-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-cyan-500" />
      <select id="persona" onchange="loadJobs()" class="bg-slate-950 border border-slate-700 rounded px-3 py-2 text-sm">
        <option value="">Tất cả ngách (Persona)</option>
        <option value="dev_fullstack">dev_fullstack</option>
        <option value="design_uiux">design_uiux</option>
        <option value="ai_automation">ai_automation</option>
      </select>
      <select id="engagement" onchange="loadJobs()" class="bg-slate-950 border border-slate-700 rounded px-3 py-2 text-sm">
        <option value="">Tất cả hình thức (Ngắn / Dài)</option>
        <option value="quick_task">Sửa / Nâng cấp ngắn hạn</option>
        <option value="one_off_project">Dự án trọn gói 1 lần (A-Z)</option>
        <option value="monthly_retainer">Lương tháng / Dài hạn</option>
        <option value="hourly_contract">Hợp đồng theo giờ</option>
        <option value="bounty_contest">Bounty / Giải thưởng</option>
        <option value="equity_commission">Cổ phần / Hoa hồng (Né)</option>
      </select>
      <select id="status" onchange="loadJobs()" class="bg-slate-950 border border-slate-700 rounded px-3 py-2 text-sm">
        <option value="">Tất cả trạng thái</option>
        <option value="drafted">drafted (đã soạn proposal)</option>
        <option value="new">new (chưa chấm)</option>
        <option value="evaluated">evaluated (điểm thấp)</option>
        <option value="applied">applied (đã nộp)</option>
        <option value="skipped">skipped (bỏ qua)</option>
      </select>
      <select id="minScore" onchange="loadJobs()" class="bg-slate-950 border border-slate-700 rounded px-3 py-2 text-sm">
        <option value="">Mọi mức điểm</option>
        <option value="3.5">Điểm >= 3.5</option>
        <option value="4.0">Điểm >= 4.0</option>
      </select>
    </section>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div id="jobList" class="lg:col-span-6 space-y-2.5 max-h-[72vh] overflow-y-auto pr-1"></div>
      <div id="jobDetail" class="lg:col-span-6 bg-slate-900 border border-slate-800 rounded-lg p-5 max-h-[72vh] overflow-y-auto">
        <p class="text-sm text-slate-400">Chọn một job bên trái để xem chi tiết, tóm tắt AI và proposal nháp.</p>
      </div>
    </div>
  </div>

  <!-- Profiles Modal -->
  <div id="profilesModal" class="hidden fixed inset-0 bg-black/80 z-50 flex items-center justify-center p-4">
    <div class="bg-slate-900 border border-slate-700 rounded-lg max-w-3xl w-full p-5 space-y-4">
      <div class="flex justify-between items-center">
        <h2 class="text-lg font-semibold">Chỉnh sửa Hồ sơ (Profiles)</h2>
        <button onclick="closeProfiles()" class="text-slate-400 hover:text-white text-sm px-2 py-1 border border-slate-700 rounded">Đóng</button>
      </div>
      <div class="flex gap-2" id="profileTabs"></div>
      <textarea id="profileEditor" rows="14" class="w-full bg-slate-950 border border-slate-700 rounded p-3 font-mono text-xs text-slate-200"></textarea>
      <div class="flex justify-end gap-2">
        <button onclick="saveProfile()" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 rounded text-sm font-medium">Lưu Profile</button>
      </div>
    </div>
  </div>

<script>
let allJobs = [];
let activeJobId = null;
let profilesCache = {};
let activeProfileName = 'dev_fullstack';

function esc(s) {
  return String(s || '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
}

const ENGAGEMENT_LABELS = {
  quick_task: ['Sửa/Nâng cấp ngắn', 'bg-amber-500/15 text-amber-300 border-amber-500/30'],
  one_off_project: ['Trọn gói 1 lần', 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'],
  monthly_retainer: ['Lương tháng/Dài hạn', 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30'],
  hourly_contract: ['Theo giờ', 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30'],
  bounty_contest: ['Bounty/Thi đấu', 'bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/30'],
  equity_commission: ['Cổ phần/Hoa hồng', 'bg-rose-500/15 text-rose-300 border-rose-500/30'],
};

function renderEngagementBadge(eng) {
  if (!eng) return '';
  const [label, cls] = ENGAGEMENT_LABELS[eng] || [eng, 'bg-slate-800 text-slate-300 border-slate-700'];
  return `<span class="px-1.5 py-0.5 rounded border text-[10px] font-mono ${cls}">${esc(label)}</span>`;
}

async function loadJobs() {
  const params = new URLSearchParams();
  const q = document.getElementById('q').value.trim();
  const persona = document.getElementById('persona').value;
  const engagement = document.getElementById('engagement').value;
  const status = document.getElementById('status').value;
  const minScore = document.getElementById('minScore').value;
  if (q) params.set('q', q);
  if (persona) params.set('persona', persona);
  if (engagement) params.set('engagement_type', engagement);
  if (status) params.set('status', status);
  if (minScore) params.set('min_score', minScore);

  const res = await fetch('/api/jobs?' + params.toString());
  const data = await res.json();
  allJobs = data.jobs || [];
  renderStats(data.stats || {});
  renderList();
  if (activeJobId) {
    const found = allJobs.find(j => j.id === activeJobId);
    if (found) renderDetail(found);
  }
}

function renderStats(s) {
  const bs = s.by_status || {};
  const cards = [
    ['Tổng job', s.total || 0, 'text-white'],
    ['Đạt chuẩn (>=3.5)', s.high_fit || 0, 'text-emerald-400'],
    ['Chưa chấm (new)', bs.new || 0, 'text-amber-400'],
    ['Đã soạn proposal', bs.drafted || 0, 'text-cyan-400'],
    ['Đã nộp (applied)', bs.applied || 0, 'text-indigo-400'],
  ];
  document.getElementById('statsGrid').innerHTML = cards.map(([k, v, c]) => `
    <div class="bg-slate-900 border border-slate-800 rounded-lg p-3">
      <div class="text-xs text-slate-400">${k}</div>
      <div class="text-2xl font-bold mt-1 ${c}">${v}</div>
    </div>
  `).join('');
}

function renderList() {
  const el = document.getElementById('jobList');
  if (!allJobs.length) {
    el.innerHTML = '<div class="text-sm text-slate-500 p-4 border border-slate-800 rounded">Không có job nào khớp bộ lọc.</div>';
    return;
  }
  el.innerHTML = allJobs.map(j => {
    const score = j.score != null ? j.score.toFixed(1) : '-';
    const scoreCls = j.score >= 3.5 ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' : (j.score != null ? 'bg-slate-800 text-slate-300 border-slate-700' : 'bg-amber-500/10 text-amber-300 border-amber-500/30');
    const selected = j.id === activeJobId ? 'border-cyan-500 bg-slate-900' : 'border-slate-800 bg-slate-900/50 hover:border-slate-700';
    const persona = j.matched_persona || j.persona_hint || '-';
    return `
      <div onclick="selectJob(${j.id})" class="cursor-pointer border rounded-lg p-3 transition ${selected}">
        <div class="flex items-center justify-between gap-2 mb-1">
          <div class="flex items-center gap-2 text-[11px] font-mono flex-wrap">
            <span class="px-1.5 py-0.5 rounded border ${scoreCls}">${score}</span>
            <span class="text-cyan-400">${esc(persona)}</span>
            ${renderEngagementBadge(j.engagement_type)}
            <span class="text-slate-500">${esc(j.source)}</span>
          </div>
          <span class="text-[11px] font-mono text-slate-400">#${j.id} • ${esc(j.status)}</span>
        </div>
        <div class="font-medium text-sm text-white">${esc(j.title)}</div>
        <div class="text-xs text-slate-400 mt-0.5">${esc(j.company || 'Remote')} ${j.salary ? '• ' + esc(j.salary) : ''}</div>
      </div>
    `;
  }).join('');
}

function selectJob(id) {
  activeJobId = id;
  const job = allJobs.find(j => j.id === id);
  renderList();
  if (job) renderDetail(job);
}

function renderDetail(j) {
  const persona = j.matched_persona || j.persona_hint || '-';
  const score = j.score != null ? `${j.score.toFixed(1)} / 5.0` : 'Chưa chấm';
  document.getElementById('jobDetail').innerHTML = `
    <div class="space-y-4">
      <div class="flex items-start justify-between gap-3">
        <div>
          <div class="text-xs font-mono text-cyan-400 flex items-center gap-2 flex-wrap">#${j.id} • ${esc(persona)} • ${esc(j.source)} ${renderEngagementBadge(j.engagement_type)}</div>
          <h2 class="text-lg font-bold text-white mt-1">${esc(j.title)}</h2>
          <div class="text-xs text-slate-400 mt-1">${esc(j.company || '')} • ${esc(j.location || 'Remote')} ${j.salary ? '• ' + esc(j.salary) : ''}</div>
        </div>
        <span class="px-2.5 py-1 rounded text-xs font-mono bg-slate-800 border border-slate-700 shrink-0">${score}</span>
      </div>

      <div class="flex flex-wrap gap-2">
        <a href="${esc(j.url)}" target="_blank" class="px-3 py-1.5 text-xs rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-cyan-300">Mở Link Gốc ↗</a>
        <button onclick="evalOne(${j.id})" class="px-3 py-1.5 text-xs rounded bg-emerald-700 hover:bg-emerald-600 text-white">Chấm điểm AI</button>
        <button onclick="launchApply(${j.id})" class="px-3 py-1.5 text-xs rounded bg-indigo-600 hover:bg-indigo-500 text-white">Auto-fill (browser-use)</button>
        <button onclick="setStatus(${j.id}, 'applied')" class="px-3 py-1.5 text-xs rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-emerald-300">Đã nộp</button>
        <button onclick="setStatus(${j.id}, 'skipped')" class="px-3 py-1.5 text-xs rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-rose-300">Bỏ qua</button>
      </div>

      ${j.summary_vi ? `
        <div class="bg-slate-950 border border-slate-800 rounded p-3">
          <div class="text-xs font-mono text-emerald-400 mb-1">TÓM TẮT & ĐÁNH GIÁ AI</div>
          <p class="text-sm text-slate-200 leading-relaxed">${esc(j.summary_vi)}</p>
        </div>
      ` : ''}

      ${j.proposal_draft ? `
        <div class="bg-slate-950 border border-cyan-900/50 rounded p-3 space-y-2">
          <div class="flex justify-between items-center">
            <span class="text-xs font-mono text-cyan-400">PROPOSAL NHÁP</span>
            <button onclick="copyProposal(${j.id})" class="text-xs px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-white">Copy</button>
          </div>
          <pre id="prop_${j.id}" class="text-xs text-slate-200 whitespace-pre-wrap font-sans leading-relaxed">${esc(j.proposal_draft)}</pre>
        </div>
      ` : ''}

      <details class="bg-slate-950 border border-slate-800 rounded p-3">
        <summary class="text-xs font-mono text-slate-400 cursor-pointer">Xem mô tả gốc (JD)</summary>
        <pre class="text-xs text-slate-400 whitespace-pre-wrap mt-2 font-sans leading-relaxed">${esc(j.description)}</pre>
      </details>
    </div>
  `;
}

function copyProposal(id) {
  const txt = document.getElementById('prop_' + id).innerText;
  navigator.clipboard.writeText(txt);
  document.getElementById('taskText').innerText = 'Đã copy proposal của job #' + id;
}

async function setStatus(id, status) {
  await fetch(`/api/jobs/${id}/status`, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({status})
  });
  await loadJobs();
}

async function evalOne(id) {
  document.getElementById('taskText').innerText = `Đang chấm điểm job #${id} qua deepseek-v4-flash-0731...`;
  const res = await fetch(`/api/eval/${id}`, {method: 'POST'});
  const data = await res.json();
  await loadJobs();
  if (data.job) renderDetail(data.job);
  document.getElementById('taskText').innerText = `Đã chấm xong job #${id}`;
}

async function launchApply(id) {
  await fetch(`/api/apply/${id}`, {method: 'POST'});
  document.getElementById('taskText').innerText = `Đã mở browser-use cho job #${id} — kiểm tra cửa sổ trình duyệt mới.`;
}

async function triggerScan(skipJobspy) {
  await fetch('/api/scan', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({skip_jobspy: skipJobspy})
  });
  pollTask();
}

async function triggerEval() {
  await fetch('/api/eval', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({limit: 15})
  });
  pollTask();
}

async function pollTask() {
  const res = await fetch('/api/task-status');
  const st = await res.json();
  document.getElementById('taskText').innerText = st.last_msg || 'Sẵn sàng';
  if (st.running) {
    setTimeout(pollTask, 2000);
  } else {
    loadJobs();
  }
}

async function openProfiles() {
  const res = await fetch('/api/profiles');
  const data = await res.json();
  profilesCache = data.profiles || {};
  const tabs = Object.keys(profilesCache);
  activeProfileName = tabs[0] || 'dev_fullstack';
  renderProfileTabs(tabs);
  document.getElementById('profileEditor').value = profilesCache[activeProfileName] || '';
  document.getElementById('profilesModal').classList.remove('hidden');
}

function renderProfileTabs(tabs) {
  document.getElementById('profileTabs').innerHTML = tabs.map(t => `
    <button onclick="switchProfile('${t}')" class="px-3 py-1.5 text-xs font-mono rounded border ${t === activeProfileName ? 'bg-cyan-600 border-cyan-500 text-white' : 'bg-slate-800 border-slate-700 text-slate-300'}">${t}</button>
  `).join('');
}

function switchProfile(name) {
  profilesCache[activeProfileName] = document.getElementById('profileEditor').value;
  activeProfileName = name;
  renderProfileTabs(Object.keys(profilesCache));
  document.getElementById('profileEditor').value = profilesCache[name] || '';
}

async function saveProfile() {
  const content = document.getElementById('profileEditor').value;
  profilesCache[activeProfileName] = content;
  await fetch(`/api/profiles/${activeProfileName}`, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({content})
  });
  document.getElementById('taskText').innerText = `Đã lưu profile ${activeProfileName}.md`;
  closeProfiles();
}

function closeProfiles() {
  document.getElementById('profilesModal').classList.add('hidden');
}

loadJobs();
pollTask();
</script>
</body>
</html>
"""

app = Starlette(
    routes=[
        Route("/", index),
        Route("/api/jobs", api_jobs),
        Route("/api/task-status", api_task_status),
        Route("/api/scan", api_scan, methods=["POST"]),
        Route("/api/eval", api_eval_batch, methods=["POST"]),
        Route("/api/eval/{job_id:int}", api_eval_one, methods=["POST"]),
        Route("/api/jobs/{job_id:int}/status", api_update_status, methods=["POST"]),
        Route("/api/apply/{job_id:int}", api_apply, methods=["POST"]),
        Route("/api/profiles", api_profiles_get),
        Route("/api/profiles/{name}", api_profiles_save, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    print("Job Hunter Control Center: http://127.0.0.1:8787")
    uvicorn.run(app, host="127.0.0.1", port=8787, log_level="info")
