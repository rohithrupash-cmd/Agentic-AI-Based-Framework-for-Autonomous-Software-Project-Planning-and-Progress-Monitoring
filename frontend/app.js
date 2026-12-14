const state = {
  projects: [],
  currentId: null,
  bundle: null,
  activeView: "dashboard",
  kanbanFilterCritical: false,
  kanbanFilterAssignee: "all",
  logFilterAgent: "all",
};

const PRESETS = [
  {
    label: "Smart Campus Energy AI",
    name: "Smart Campus IoT & AI Energy Optimizer",
    domain: "AI/ML Platform",
    tech_stack: "Python, FastAPI, TimescaleDB, React, PyTorch, MQTT",
    description:
      "Build an autonomous IoT telemetry and ML forecasting platform that monitors campus power usage, predicts peak loads, triggers HVAC automation alerts, and includes analytics and notification service.",
    team_size: 4,
    sprint_count: 3,
  },
  {
    label: "Telemedicine Triage Portal",
    name: "CarePulse AI Telemedicine & Triage",
    domain: "Healthcare",
    tech_stack: "Python, React, PostgreSQL, Docker, NLP Classifier",
    description:
      "Develop a HIPAA-aligned patient intake and appointment system with AI symptom triage scoring, doctor portal dashboard, authentication, and real-time notification reminders.",
    team_size: 5,
    sprint_count: 3,
  },
  {
    label: "Next-Gen E-Commerce Store",
    name: "ShopSphere Autonomous Storefront",
    domain: "E-Commerce",
    tech_stack: "Node/Python, React, SQLite, Stripe Webhook, Redis",
    description:
      "Create a scalable e-commerce marketplace featuring semantic search, AI product recommendations, idempotent checkout payment processing, and live order analytics.",
    team_size: 4,
    sprint_count: 3,
  },
];

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

function showToast(msg) {
  const el = document.getElementById("toastBanner");
  el.innerHTML = `<span>${escapeHtml(msg)}</span><button class="btn btn-sm btn-outline" onclick="this.parentElement.classList.add('hidden')">Dismiss</button>`;
  el.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 4500);
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function initApp() {
  bindNavigation();
  bindTopActions();
  await loadProjects();
}

function bindNavigation() {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeView = btn.dataset.view;
      document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
      document.getElementById(`view-${state.activeView}`).classList.add("active");
      renderActiveView();
    });
  });

  document.getElementById("projectSelect").addEventListener("change", async (e) => {
    await loadBundle(Number(e.target.value));
  });
}

async function downloadBlobFile(url, fallbackFilename) {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Download failed (${res.status})`);
    const blob = await res.blob();
    const disp = res.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : fallbackFilename;
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
    showToast(`Downloaded ${filename}`);
  } catch (err) {
    showToast(`Export error: ${err.message}`);
  }
}

window.downloadBlobFile = downloadBlobFile;

function bindTopActions() {
  document.getElementById("btnAdvanceDay").addEventListener("click", async () => {
    if (!state.currentId) return;
    try {
      state.bundle = await api(`/api/projects/${state.currentId}/advance`, {
        method: "POST",
        body: JSON.stringify({ auto_replan: true }),
      });
      await refreshProjectListOnly();
      renderAll();
      showToast(`MonitorAgent advanced project to Day ${state.bundle.project.current_day}.`);
    } catch (err) {
      showToast(`Error: ${err.message}`);
    }
  });

  document.getElementById("btnInjectBlocker").addEventListener("click", async () => {
    if (!state.currentId) return;
    try {
      state.bundle = await api(`/api/projects/${state.currentId}/inject-blocker`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      await refreshProjectListOnly();
      renderAll();
      showToast("Injected critical-path blocker. MonitorAgent raised a live Risk Alert!");
    } catch (err) {
      showToast(`Error: ${err.message}`);
    }
  });

  document.getElementById("btnReplan").addEventListener("click", async () => {
    if (!state.currentId) return;
    try {
      const res = await api(`/api/projects/${state.currentId}/replan`, {
        method: "POST",
        body: JSON.stringify({}),
      });
      state.bundle = res;
      await refreshProjectListOnly();
      renderAll();
      showToast(`ReplanAgent executed: ${(res.actions || [])[0] || "Schedule optimized."}`);
    } catch (err) {
      showToast(`Error: ${err.message}`);
    }
  });

  document.getElementById("btnExport").addEventListener("click", () => {
    if (!state.currentId) return;
    downloadBlobFile(`/api/projects/${state.currentId}/export-pdf`, "PPL_Report_Viva_Guide.pdf");
  });
}

async function refreshProjectListOnly() {
  const data = await api("/api/projects");
  state.projects = data.projects || [];
  renderProjectSelect();
}

async function loadProjects() {
  const data = await api("/api/projects");
  state.projects = data.projects || [];
  if (!state.projects.length) {
    renderProjectSelect();
    return;
  }
  if (!state.currentId || !state.projects.some((p) => p.id === state.currentId)) {
    state.currentId = state.projects[0].id;
  }
  renderProjectSelect();
  await loadBundle(state.currentId);
}

async function loadBundle(projectId) {
  state.currentId = projectId;
  state.bundle = await api(`/api/projects/${projectId}`);
  renderAll();
}

function renderProjectSelect() {
  const sel = document.getElementById("projectSelect");
  sel.innerHTML = state.projects
    .map(
      (p) =>
        `<option value="${p.id}" ${p.id === state.currentId ? "selected" : ""}>${escapeHtml(p.name)} (${p.status})</option>`
    )
    .join("");
}

function renderAll() {
  if (!state.bundle) return;
  const p = state.bundle.project;
  document.getElementById("projectTitle").textContent = p.name;
  document.getElementById("projectDomainBadge").textContent = `${p.domain} • Day ${p.current_day} • ${p.status}`;
  renderActiveView();
}

function renderActiveView() {
  switch (state.activeView) {
    case "dashboard":
      renderDashboard();
      break;
    case "generator":
      renderGenerator();
      break;
    case "kanban":
      renderKanban();
      break;
    case "gantt":
      renderGantt();
      break;
    case "agents":
      renderAgentsView();
      break;
    case "ppl":
      renderPPLDocs();
      break;
  }
}

function renderDashboard() {
  const el = document.getElementById("view-dashboard");
  const { project: p, metrics: m, team, risk_alerts: risks, agent_logs: logs, burndown } = state.bundle;

  const spiColor = p.spi >= 0.95 ? "var(--success)" : p.spi >= 0.8 ? "var(--warning)" : "var(--danger)";
  const riskColor = p.risk_score < 35 ? "var(--success)" : p.risk_score < 60 ? "var(--warning)" : "var(--danger)";

  el.innerHTML = `
    <div class="card" style="margin-bottom:18px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
      <div>
        <div style="font-size:13px; color:var(--muted);">${escapeHtml(p.description)}</div>
        <div style="margin-top:8px; display:flex; gap:8px; flex-wrap:wrap;">
          <span class="badge badge-info">Stack: ${escapeHtml(p.tech_stack)}</span>
          <span class="badge badge-neutral">${p.sprint_count} Sprints &times; ${p.sprint_length_days}d</span>
          <span class="badge ${p.status === 'At Risk' ? 'badge-danger' : 'badge-success'}">${escapeHtml(p.status)}</span>
        </div>
      </div>
      <button class="btn btn-outline btn-sm" onclick="switchView('generator')">+ New AI Project</button>
    </div>

    <div class="kpi-grid">
      <div class="card">
        <div class="kpi-label">Completion</div>
        <div class="kpi-value">${m.completion_pct}%</div>
        <div class="kpi-sub">${m.done_points} / ${m.total_points} Story Points (${m.done_tasks}/${m.total_tasks} tasks)</div>
      </div>
      <div class="card">
        <div class="kpi-label">Schedule Index (SPI)</div>
        <div class="kpi-value" style="color:${spiColor}">${p.spi.toFixed(2)}</div>
        <div class="kpi-sub">${p.spi >= 0.95 ? "On or ahead of schedule" : "Slippage detected by MonitorAgent"}</div>
      </div>
      <div class="card">
        <div class="kpi-label">Autonomous Risk Score</div>
        <div class="kpi-value" style="color:${riskColor}">${p.risk_score}<span style="font-size:15px;color:var(--muted)">/100</span></div>
        <div class="kpi-sub">${m.active_risks} active risk alert(s)</div>
      </div>
      <div class="card">
        <div class="kpi-label">Critical Path</div>
        <div class="kpi-value">${m.critical_path_days}d</div>
        <div class="kpi-sub">${m.critical_tasks_done}/${m.critical_tasks_total} critical tasks done</div>
      </div>
      <div class="card">
        <div class="kpi-label">Blocked Tasks</div>
        <div class="kpi-value" style="color:${m.blocked_tasks ? 'var(--danger)' : 'var(--success)'}">${m.blocked_tasks}</div>
        <div class="kpi-sub">${m.critical_tasks_blocked} on critical path</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Sprint Burndown Trajectory (Planned vs Actual)</h3>
          <span class="badge badge-info">Earned Value Telemetry</span>
        </div>
        ${renderBurndownSVG(burndown, m.total_points)}
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Team Capacity &amp; Agent Load Balancing</h3>
          <span class="badge badge-neutral">${team.length} Engineers</span>
        </div>
        ${team
          .map((member) => {
            const pct = Math.min(100, Math.round((member.assigned_points / Math.max(1, member.capacity_points)) * 100));
            return `
              <div class="team-row">
                <div class="team-row-top">
                  <span><span class="avatar-dot" style="background:${member.avatar_color}"></span><strong>${escapeHtml(member.name)}</strong> <span style="color:var(--muted)">(${escapeHtml(member.role)})</span></span>
                  <span><strong>${member.assigned_points}</strong> / ${member.capacity_points} pts (${pct}%)</span>
                </div>
                <div class="progress-track">
                  <div class="progress-fill" style="width:${pct}%; background:${pct > 95 ? 'var(--danger)' : member.avatar_color}"></div>
                </div>
              </div>`;
          })
          .join("")}
      </div>
    </div>

    <div class="grid-equal">
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Active Risk &amp; Bottleneck Alerts</h3>
          ${m.active_risks > 0 ? `<button class="btn btn-primary btn-sm" onclick="document.getElementById('btnReplan').click()">Auto-Resolve All</button>` : `<span class="badge badge-success">Healthy</span>`}
        </div>
        ${
          risks.length
            ? risks
                .slice(0, 5)
                .map(
                  (r) => `
                <div class="alert-item ${r.resolved ? "resolved" : ""}">
                  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <strong>${escapeHtml(r.title)}</strong>
                    <span class="badge ${r.resolved ? "badge-success" : r.severity === "Critical" ? "badge-danger" : "badge-warning"}">
                      ${r.resolved ? "Resolved" : escapeHtml(r.severity)}
                    </span>
                  </div>
                  <div style="font-size:12px; color:var(--muted); margin-bottom:4px;">${escapeHtml(r.diagnosis)}</div>
                  <div style="font-size:12px;"><strong>Agent Action:</strong> ${escapeHtml(r.recommendation)}</div>
                </div>`
                )
                .join("")
            : `<p style="color:var(--muted); font-size:13px;">No active risks detected. Click <strong>Inject Blocker</strong> above to test autonomous recovery.</p>`
        }
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Recent Multi-Agent Reasoning Trace</h3>
          <button class="btn btn-outline btn-sm" onclick="switchView('agents')">Full Logs &rarr;</button>
        </div>
        ${logs
          .slice(0, 5)
          .map(
            (l) => `
          <div class="log-item ${escapeHtml(l.impact_level)}">
            <div class="log-meta">
              <span>${escapeHtml(l.agent_name)}</span>
              <span style="color:var(--muted)">${escapeHtml(l.stage)}</span>
            </div>
            <div><strong>Thought:</strong> ${escapeHtml(l.thought)}</div>
            <div><strong>Action:</strong> ${escapeHtml(l.action)}</div>
          </div>`
          )
          .join("")}
      </div>
    </div>
  `;
}

function renderBurndownSVG(points, totalPoints) {
  const data = points && points.length ? points : [{ day_num: 0, planned_remaining: totalPoints, actual_remaining: totalPoints }];
  const w = 540;
  const h = 220;
  const padL = 42;
  const padR = 18;
  const padT = 18;
  const padB = 32;
  const innerW = w - padL - padR;
  const innerH = h - padT - padB;
  const maxDay = Math.max(10, ...data.map((d) => d.day_num));
  const maxY = Math.max(10, totalPoints || 10);

  const x = (day) => padL + (day / maxDay) * innerW;
  const y = (val) => padT + innerH - (val / maxY) * innerH;

  const plannedPath = data.map((d, i) => `${i === 0 ? "M" : "L"}${x(d.day_num).toFixed(1)},${y(d.planned_remaining).toFixed(1)}`).join(" ");
  const actualPath = data.map((d, i) => `${i === 0 ? "M" : "L"}${x(d.day_num).toFixed(1)},${y(d.actual_remaining).toFixed(1)}`).join(" ");

  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:auto; display:block;">
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${h - padB}" stroke="#cbd5e1" stroke-width="1.5" />
      <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="#cbd5e1" stroke-width="1.5" />
      <text x="10" y="${padT + 8}" font-size="11" fill="#64748b">${maxY}pt</text>
      <text x="14" y="${h - padB}" font-size="11" fill="#64748b">0</text>
      <text x="${padL}" y="${h - 10}" font-size="11" fill="#64748b">Day 0</text>
      <text x="${w - padR - 42}" y="${h - 10}" font-size="11" fill="#64748b">Day ${maxDay}</text>
      <path d="${plannedPath}" fill="none" stroke="#94a3b8" stroke-width="2.5" stroke-dasharray="6 4" />
      <path d="${actualPath}" fill="none" stroke="#4f46e5" stroke-width="3" />
      ${data.map((d) => `<circle cx="${x(d.day_num)}" cy="${y(d.actual_remaining)}" r="4" fill="#4f46e5" />`).join("")}
      <rect x="${w - 190}" y="8" width="12" height="3" fill="#94a3b8" />
      <text x="${w - 172}" y="13" font-size="11" fill="#475569">Planned</text>
      <rect x="${w - 110}" y="8" width="12" height="3" fill="#4f46e5" />
      <text x="${w - 92}" y="13" font-size="11" fill="#475569">Actual Remaining</text>
    </svg>
  `;
}

function renderGenerator() {
  const el = document.getElementById("view-generator");
  el.innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Autonomous Multi-Agent Project Planner</h3>
          <div style="font-size:13px; color:var(--muted);">Describe any software project. Five specialized AI agents will decompose requirements, compute Critical Path (CPM), allocate engineers, and initialize telemetry.</div>
        </div>
        <span class="badge badge-info">5-Agent Pipeline</span>
      </div>

      <div class="preset-chips">
        <span style="font-size:12px; font-weight:700; color:var(--muted); align-self:center;">Quick Demo Presets:</span>
        ${PRESETS.map((p, idx) => `<button type="button" class="chip" onclick="applyPreset(${idx})">${escapeHtml(p.label)}</button>`).join("")}
      </div>

      <form id="generatorForm">
        <div class="form-grid">
          <div class="form-group">
            <label for="genName">Project Name</label>
            <input id="genName" class="form-control" required placeholder="e.g., Autonomous Campus Attendance & Analytics" />
          </div>
          <div class="form-group">
            <label for="genDomain">Domain</label>
            <select id="genDomain" class="form-control">
              <option value="">Auto-Detect from Prompt</option>
              <option value="AI/ML Platform">AI/ML Platform</option>
              <option value="Software SaaS">Software SaaS</option>
              <option value="FinTech">FinTech</option>
              <option value="E-Commerce">E-Commerce</option>
              <option value="Healthcare">Healthcare</option>
            </select>
          </div>
        </div>

        <div class="form-group">
          <label for="genDesc">Project Goal / SRS Prompt</label>
          <textarea id="genDesc" class="form-control" rows="3" required placeholder="Describe core features, modules (e.g., authentication, analytics, notification, export, kanban), and goals..."></textarea>
        </div>

        <div class="form-grid">
          <div class="form-group">
            <label for="genStack">Tech Stack</label>
            <input id="genStack" class="form-control" value="Python, React, SQLite, Docker" />
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:10px;">
            <div class="form-group">
              <label for="genTeam">Team Size</label>
              <input id="genTeam" type="number" min="2" max="6" class="form-control" value="4" />
            </div>
            <div class="form-group">
              <label for="genSprints">Sprints</label>
              <input id="genSprints" type="number" min="1" max="6" class="form-control" value="3" />
            </div>
            <div class="form-group">
              <label for="genDays">Days/Sprint</label>
              <input id="genDays" type="number" min="5" max="14" class="form-control" value="7" />
            </div>
          </div>
        </div>

        <button type="submit" class="btn btn-primary" id="btnRunAgents">Launch 5-Agent Autonomous Planning</button>
      </form>

      <div class="pipeline-steps" id="pipelineSteps">
        <div class="pipe-step" data-step="0">1. ReqAgent<br><small>SRS &amp; Epics</small></div>
        <div class="pipe-step" data-step="1">2. PlannerAgent<br><small>WBS &amp; DAG CPM</small></div>
        <div class="pipe-step" data-step="2">3. AllocatorAgent<br><small>Capacity Balance</small></div>
        <div class="pipe-step" data-step="3">4. MonitorAgent<br><small>Baseline &amp; SPI</small></div>
        <div class="pipe-step" data-step="4">5. ReplanAgent<br><small>Ready for Guard</small></div>
      </div>
    </div>
  `;

  document.getElementById("generatorForm").addEventListener("submit", handleGenerateSubmit);
}

window.applyPreset = function (idx) {
  const p = PRESETS[idx];
  if (!p) return;
  document.getElementById("genName").value = p.name;
  document.getElementById("genDomain").value = p.domain;
  document.getElementById("genDesc").value = p.description;
  document.getElementById("genStack").value = p.tech_stack;
  document.getElementById("genTeam").value = p.team_size;
  document.getElementById("genSprints").value = p.sprint_count;
};

async function handleGenerateSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById("btnRunAgents");
  btn.disabled = true;
  btn.textContent = "Agents Collaborating...";

  const steps = document.querySelectorAll("#pipelineSteps .pipe-step");
  for (let i = 0; i < steps.length; i++) {
    steps[i].classList.add("active");
    await new Promise((r) => setTimeout(r, 170));
    steps[i].classList.remove("active");
    steps[i].classList.add("done");
  }

  try {
    const payload = {
      name: document.getElementById("genName").value,
      domain: document.getElementById("genDomain").value,
      description: document.getElementById("genDesc").value,
      tech_stack: document.getElementById("genStack").value,
      team_size: Number(document.getElementById("genTeam").value),
      sprint_count: Number(document.getElementById("genSprints").value),
      sprint_length_days: Number(document.getElementById("genDays").value),
    };
    const bundle = await api("/api/projects", { method: "POST", body: JSON.stringify(payload) });
    await refreshProjectListOnly();
    state.currentId = bundle.project.id;
    state.bundle = bundle;
    renderProjectSelect();
    switchView("dashboard");
    showToast(`5-Agent Pipeline created '${bundle.project.name}' with ${bundle.tasks.length} WBS tasks!`);
  } catch (err) {
    showToast(`Error: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "Launch 5-Agent Autonomous Planning";
  }
}

window.switchView = function (viewName) {
  const btn = document.querySelector(`.nav-item[data-view="${viewName}"]`);
  if (btn) btn.click();
};

function renderKanban() {
  const el = document.getElementById("view-kanban");
  const { tasks, team } = state.bundle;
  const cols = ["Backlog", "In Progress", "Blocked", "Review", "Done"];

  const filtered = tasks.filter((t) => {
    if (state.kanbanFilterCritical && !t.is_critical) return false;
    if (state.kanbanFilterAssignee !== "all" && String(t.assignee_id) !== state.kanbanFilterAssignee) return false;
    return true;
  });

  el.innerHTML = `
    <div class="card">
      <div class="kanban-controls">
        <div>
          <h3 class="card-title">Autonomous Task Execution Board</h3>
          <div style="font-size:12px; color:var(--muted);">Moving any task updates Earned Value, SPI, and Risk Alerts via MonitorAgent.</div>
        </div>
        <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
          <label style="font-size:13px; display:flex; align-items:center; gap:6px; cursor:pointer;">
            <input type="checkbox" id="chkCrit" ${state.kanbanFilterCritical ? "checked" : ""} /> Critical Path Only
          </label>
          <select id="selAssignee" class="form-control" style="padding:6px 10px; font-size:13px;">
            <option value="all">All Engineers</option>
            ${team.map((m) => `<option value="${m.id}" ${String(m.id) === state.kanbanFilterAssignee ? "selected" : ""}>${escapeHtml(m.name)}</option>`).join("")}
          </select>
        </div>
      </div>

      <div class="kanban-board">
        ${cols
          .map((col) => {
            const colTasks = filtered.filter((t) => t.status === col);
            return `
              <div class="kanban-col">
                <div class="kanban-col-header">
                  <span>${col}</span>
                  <span class="badge badge-neutral">${colTasks.length}</span>
                </div>
                ${colTasks
                  .map(
                    (t) => `
                  <div class="task-card ${t.is_critical ? "critical" : ""}">
                    <div class="task-top">
                      <span class="task-code">${t.code} &bull; S${t.sprint_num}</span>
                      <span class="badge ${t.is_critical ? "badge-danger" : "badge-info"}">${t.is_critical ? "Critical" : `${t.slack}d float`}</span>
                    </div>
                    <div class="task-title">${escapeHtml(t.title)}</div>
                    <div class="task-meta">
                      ${escapeHtml(t.assignee_name)} &bull; ${t.story_points} pts &bull; D${t.es}-D${t.ef}
                    </div>
                    ${t.blocker_reason ? `<div style="font-size:11px; color:var(--danger); margin-bottom:8px;"><strong>Blocker:</strong> ${escapeHtml(t.blocker_reason)}</div>` : ""}
                    <select class="status-select" onchange="changeTaskStatus(${t.id}, this.value)">
                      ${cols.map((c) => `<option value="${c}" ${c === t.status ? "selected" : ""}>Move: ${c}</option>`).join("")}
                    </select>
                  </div>`
                  )
                  .join("")}
              </div>`;
          })
          .join("")}
      </div>
    </div>
  `;

  document.getElementById("chkCrit").addEventListener("change", (e) => {
    state.kanbanFilterCritical = e.target.checked;
    renderKanban();
  });
  document.getElementById("selAssignee").addEventListener("change", (e) => {
    state.kanbanFilterAssignee = e.target.value;
    renderKanban();
  });
}

window.changeTaskStatus = async function (taskId, newStatus) {
  let blockerReason = "";
  if (newStatus === "Blocked") {
    blockerReason = "Manual blocker flagged during sprint execution review";
  }
  try {
    state.bundle = await api(`/api/projects/${state.currentId}/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus, blocker_reason: blockerReason }),
    });
    await refreshProjectListOnly();
    renderAll();
    showToast(`Task updated to '${newStatus}'. MonitorAgent refreshed KPIs.`);
  } catch (err) {
    showToast(`Error: ${err.message}`);
  }
};

function renderGantt() {
  const el = document.getElementById("view-gantt");
  const { tasks, project: p } = state.bundle;
  const maxDay = Math.max(10, ...tasks.map((t) => t.ef), p.current_day + 1);
  const currentPct = Math.min(100, (p.current_day / maxDay) * 100);

  el.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <div class="card-header">
        <div>
          <h3 class="card-title">Gantt Schedule &amp; Critical Path Method (CPM)</h3>
          <div style="font-size:12px; color:var(--muted);">Coral bars indicate Zero-Slack Critical Path tasks (Slack = 0d). Dashed vertical line marks Sprint Day ${p.current_day}.</div>
        </div>
        <span class="badge badge-danger">Critical Path = ${Math.max(...tasks.map((t) => t.ef), 1)} Days</span>
      </div>

      <div class="gantt-wrap">
        <div class="gantt-row" style="font-size:11px; font-weight:700; color:var(--muted);">
          <div>Task (Code &amp; Owner)</div>
          <div style="display:flex; justify-content:space-between;">
            <span>Day 0</span><span>Day ${Math.round(maxDay / 2)}</span><span>Day ${maxDay}</span>
          </div>
        </div>
        ${tasks
          .map((t) => {
            const left = (t.es / maxDay) * 100;
            const width = Math.max(4, ((t.ef - t.es) / maxDay) * 100);
            const barColor = t.status === "Done" ? "#059669" : t.status === "Blocked" ? "#b91c1c" : t.is_critical ? "#ef4444" : "#4f46e5";
            return `
              <div class="gantt-row">
                <div>
                  <div style="font-size:13px; font-weight:700;">${t.code}: ${escapeHtml(t.title)}</div>
                  <div style="font-size:11px; color:var(--muted);">${escapeHtml(t.assignee_name)} &bull; ${t.status}</div>
                </div>
                <div class="gantt-track">
                  <div style="position:absolute; left:${currentPct}%; top:0; bottom:0; border-left:2px dashed #0f172a; z-index:2;"></div>
                  <div class="gantt-bar" style="left:${left}%; width:${width}%; background:${barColor};">
                    D${t.es}-D${t.ef} (${t.story_points}p)
                  </div>
                </div>
              </div>`;
          })
          .join("")}
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Topological CPM Matrix (ES / EF / LS / LF / Slack)</h3>
      </div>
      <div style="overflow-x:auto;">
        <table class="data-table">
          <thead>
            <tr>
              <th>Code</th><th>Task</th><th>Deps</th><th>Dur</th><th>ES-EF</th><th>LS-LF</th><th>Slack</th><th>Critical</th><th>Status</th>
            </tr>
          </thead>
          <tbody>
            ${tasks
              .map(
                (t) => `
              <tr>
                <td><strong>${t.code}</strong></td>
                <td>${escapeHtml(t.title)}</td>
                <td>${t.dependencies.length ? t.dependencies.join(", ") : "&mdash;"}</td>
                <td>${t.duration_days}d</td>
                <td>D${t.es} &rarr; D${t.ef}</td>
                <td>D${t.ls} &rarr; D${t.lf}</td>
                <td>${t.slack}d</td>
                <td><span class="badge ${t.is_critical ? "badge-danger" : "badge-neutral"}">${t.is_critical ? "CRITICAL" : "Float"}</span></td>
                <td>${escapeHtml(t.status)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderAgentsView() {
  const el = document.getElementById("view-agents");
  const { agent_logs: logs } = state.bundle;

  el.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <div class="card-header">
        <h3 class="card-title">Closed-Loop Multi-Agent Architecture (OODA / ReAct Cycle)</h3>
        <span class="badge badge-info">Autonomous Orchestration</span>
      </div>
      <svg viewBox="0 0 920 200" style="width:100%; height:auto; display:block;">
        <defs>
          <marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto">
            <path d="M0,0 L0,6 L9,3 z" fill="#4f46e5" />
          </marker>
        </defs>
        ${[
          { x: 18, title: "1. ReqAgent", sub: "NLP Spec & Epics", color: "#eef2ff", stroke: "#4f46e5" },
          { x: 198, title: "2. PlannerAgent", sub: "WBS DAG & CPM", color: "#ecfeff", stroke: "#0891b2" },
          { x: 378, title: "3. AllocatorAgent", sub: "Role & Load Balance", color: "#f5f3ff", stroke: "#7c3aed" },
          { x: 558, title: "4. MonitorAgent", sub: "EV, SPI & Risk Score", color: "#fffbeb", stroke: "#d97706" },
          { x: 738, title: "5. ReplanAgent", sub: "Mitigate & Re-CPM", color: "#ecfdf5", stroke: "#059669" },
        ]
          .map(
            (b, i) => `
          <rect x="${b.x}" y="35" width="155" height="78" rx="12" fill="${b.color}" stroke="${b.stroke}" stroke-width="2" />
          <text x="${b.x + 77}" y="68" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">${b.title}</text>
          <text x="${b.x + 77}" y="90" text-anchor="middle" font-size="11" fill="#475569">${b.sub}</text>
          ${i < 4 ? `<line x1="${b.x + 155}" y1="74" x2="${b.x + 180}" y2="74" stroke="#4f46e5" stroke-width="2.2" marker-end="url(#arrow)" />` : ""}
        `
          )
          .join("")}
        <path d="M 815 113 L 815 162 L 275 162 L 275 117" fill="none" stroke="#059669" stroke-width="2.2" stroke-dasharray="6 4" marker-end="url(#arrow)" />
        <text x="545" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#059669">Autonomous Feedback Loop: Re-compute CPM &amp; Rebalance Tasks on Slippage / Blocker</text>
      </svg>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Live Agent Decision Trace (Thought &rarr; Action &rarr; Observation)</h3>
        <span class="badge badge-neutral">${logs.length} Events</span>
      </div>
      ${logs
        .map(
          (l) => `
        <div class="log-item ${escapeHtml(l.impact_level)}">
          <div class="log-meta">
            <span>${escapeHtml(l.agent_name)} &bull; ${escapeHtml(l.stage)}</span>
            <span style="color:var(--muted)">${escapeHtml(l.created_at)}</span>
          </div>
          <div><strong>Thought:</strong> ${escapeHtml(l.thought)}</div>
          <div><strong>Action:</strong> ${escapeHtml(l.action)}</div>
          <div><strong>Observation:</strong> ${escapeHtml(l.observation)}</div>
        </div>`
        )
        .join("")}
    </div>
  `;
}

function renderPPLDocs() {
  const el = document.getElementById("view-ppl");
  const { project: p, metrics: m, ppl_guide: guide, tasks } = state.bundle;
  const g = guide || {};
  const objectives = g.objectives || [];
  const presGuide = g.presentation_guide || [];
  const vivaQa = g.viva_qa || [];

  el.innerHTML = `
    <div class="card ppl-section">
      <div class="card-header" style="flex-wrap:wrap; gap:12px;">
        <div>
          <span class="badge badge-info">Tailored for: ${escapeHtml(p.name)} (${escapeHtml(p.domain)})</span>
          <h2 style="margin:8px 0 0;">PPL Project Report &amp; Viva Guide — ${escapeHtml(p.name)}</h2>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;" class="no-print">
          <button class="btn btn-outline btn-sm" onclick="window.print()">&#128424; Print View</button>
          <button class="btn btn-outline btn-sm" onclick="downloadBlobFile('/api/projects/${p.id}/export', 'PPL_Report.md')">&#8681; Markdown (.md)</button>
          <a class="btn btn-outline btn-sm" style="text-decoration:none;" href="/api/projects/${p.id}/export-pdf?inline=1" target="_blank" rel="noopener">&#128196; Open PDF</a>
          <button class="btn btn-outline btn-sm" onclick="downloadBlobFile('/api/projects/${p.id}/export-pdf', 'PPL_Report_Viva_Guide.pdf')">&#8681; Report PDF</button>
          <button class="btn btn-outline btn-sm" onclick="downloadBlobFile('/api/download-zip', 'agentic-project-planner.zip')">&#128230; Download ZIP</button>
          <button class="btn btn-primary btn-sm" onclick="downloadBlobFile('/api/projects/${p.id}/export-complete-pdf', 'AgenticPM_Complete_Report_Sources_Code.pdf')">&#8681; Complete PDF (Report + Sources + Code)</button>
        </div>
      </div>

      <p><strong>Abstract:</strong> ${escapeHtml(g.abstract || p.description)}</p>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:10px;">
        <span class="badge badge-neutral">Tech Stack: ${escapeHtml(p.tech_stack)}</span>
        <span class="badge badge-neutral">Tasks: ${tasks.length} (${m.total_points} pts)</span>
        <span class="badge badge-danger">Critical Path: ${m.critical_path_days}d (${escapeHtml(g.critical_codes || "N/A")})</span>
        <span class="badge ${p.spi >= 0.95 ? "badge-success" : "badge-warning"}">Live SPI: ${p.spi.toFixed(2)}</span>
      </div>
    </div>

    <div class="grid-equal">
      <div class="card">
        <h3 class="card-title">Problem Statement &amp; Research Gap</h3>
        <p style="font-size:14px;">${escapeHtml(g.problem_statement || "")}</p>
        <ul style="font-size:13px;">
          <li><strong>Traditional PM Tools:</strong> Static tracking; human managers must manually detect slippage and recalculate dependencies.</li>
          <li><strong>Single-Shot LLM Prompts:</strong> Unstructured checklists without formal DAG scheduling or continuous monitoring.</li>
          <li><strong>Agentic AI Solution:</strong> Deterministic CPM + Earned Value telemetry driven by 5 autonomous agents.</li>
        </ul>
      </div>

      <div class="card">
        <h3 class="card-title">Project-Specific Objectives (${escapeHtml(p.name)})</h3>
        <ul style="font-size:14px;">
          ${objectives.map((o) => `<li>${escapeHtml(o)}</li>`).join("")}
        </ul>
      </div>
    </div>

    <div class="card ppl-section">
      <h3 class="card-title">Step-by-Step PPL Demo &amp; Presentation Guide</h3>
      <div style="display:grid; gap:10px; margin-top:10px;">
        ${presGuide
          .map(
            (s) => `
          <div class="log-item info" style="margin-bottom:0;">
            <div style="font-weight:700; margin-bottom:2px;">${escapeHtml(s.step)}</div>
            <div style="font-size:13px;">${escapeHtml(s.detail)}</div>
          </div>`
          )
          .join("")}
      </div>
    </div>

    <div class="card ppl-section">
      <h3 class="card-title">Mathematical &amp; Algorithmic Foundations (Live Values for ${escapeHtml(p.name)})</h3>
      <div class="formula-box">
Critical Path Method (CPM) — Current Critical Path (${m.critical_path_days} days): ${escapeHtml(g.critical_chain || "")}
  Forward Pass:  ES(v) = max_{u in Pred(v)} EF(u),   EF(v) = ES(v) + Duration(v)
  Backward Pass: LF(u) = min_{v in Succ(u)} LS(v),   LS(u) = LF(u) - Duration(u)
  Total Slack:   Slack(u) = LS(u) - ES(u)     [Critical Task iff Slack(u) == 0]

Earned Value &amp; Autonomous Monitoring (Sprint Day ${p.current_day}):
  Done Points = ${m.done_points} pts  |  In-Progress = ${m.in_progress_points} pts  |  Total = ${m.total_points} pts
  Earned Value (EV) = Done_Points + 0.35 * InProgress_Points
  Schedule Performance Index (SPI) = EV / PV = ${p.spi.toFixed(2)}   [Risk Score = ${p.risk_score}/100]
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Project-Specific Viva Voce Questions &amp; Model Answers (${vivaQa.length} Q&amp;A)</h3>
        <span class="badge badge-success">Updated Live with Project Metrics</span>
      </div>
      <div style="display:grid; gap:12px;">
        ${vivaQa
          .map(
            (qa) => `
          <div style="border:1px solid var(--border); border-radius:10px; padding:12px 14px; background:var(--surface-alt);">
            <div style="font-weight:700; color:var(--primary-dark); margin-bottom:6px;">${escapeHtml(qa.question)}</div>
            <div style="font-size:13.5px; color:var(--text);">${escapeHtml(qa.answer)}</div>
          </div>`
          )
          .join("")}
      </div>
    </div>
  `;
}

initApp();
