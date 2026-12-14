import json
import math
import random
from typing import Dict, List, Optional, Tuple

from .database import get_conn, get_project_bundle, utc_now

TEAM_PROFILES = [
    ("Aarav Sharma", "Backend Engineer", "#4f46e5"),
    ("Priya Nair", "Frontend Engineer", "#0891b2"),
    ("Rohan Verma", "AI/ML Engineer", "#7c3aed"),
    ("Sneha Kulkarni", "DevOps & Cloud", "#059669"),
    ("Kabir Mehta", "QA & Security", "#d97706"),
    ("Ananya Iyer", "Full-Stack Engineer", "#db2777"),
]

DOMAIN_BLUEPRINTS: Dict[str, List[dict]] = {
    "AI/ML Platform": [
        ("REQ", "Architecture & Data Spec", "Define ML problem framing, data schema & KPIs", "AI/ML Engineer", "Critical", 5, 2, []),
        ("INF", "Repo, CI/CD & Container Setup", "Configure Docker, GitHub Actions & environment registry", "DevOps & Cloud", "High", 3, 2, ["REQ"]),
        ("DAT", "Data Ingestion & Cleaning Pipeline", "Build automated ETL, validation & feature store", "AI/ML Engineer", "Critical", 8, 3, ["REQ"]),
        ("MDL", "Model Training & Evaluation Engine", "Train baseline & transformer/agent pipeline with metrics", "AI/ML Engineer", "Critical", 8, 4, ["DAT"]),
        ("API", "FastAPI Inference & Orchestration API", "Expose async REST endpoints with schema validation", "Backend Engineer", "Critical", 5, 3, ["MDL", "INF"]),
        ("UI", "Interactive Telemetry & Control Dashboard", "Build responsive SPA with charts, forms & live status", "Frontend Engineer", "High", 8, 3, ["REQ"]),
        ("INT", "Frontend-Backend Real-Time Integration", "Connect UI flows to inference API & error handling", "Frontend Engineer", "Critical", 5, 2, ["API", "UI"]),
        ("SEC", "Auth, Rate Limiting & Automated Test Suite", "Add RBAC, API security tests & E2E verification", "QA & Security", "High", 5, 2, ["INT"]),
        ("DEP", "Production Deployment & Monitoring", "Deploy service with Prometheus alerts & rollback hooks", "DevOps & Cloud", "Critical", 3, 2, ["SEC"]),
    ],
    "E-Commerce": [
        ("REQ", "Domain Modeling & SRS Specification", "Finalize catalog, cart, checkout & order state machine", "Backend Engineer", "Critical", 5, 2, []),
        ("INF", "Cloud Infra, DB & CI Pipeline", "Provision PostgreSQL/SQLite, Redis & CI workflows", "DevOps & Cloud", "High", 3, 2, ["REQ"]),
        ("CAT", "Product Catalog & Search Microservice", "Implement paginated catalog, filters & inventory locks", "Backend Engineer", "Critical", 8, 3, ["REQ"]),
        ("PAY", "Cart, Checkout & Payment Gateway", "Integrate idempotent checkout & webhook verification", "Backend Engineer", "Critical", 8, 3, ["CAT", "INF"]),
        ("UI", "Storefront & Responsive Product UI", "Design product grid, detail view & cart drawer", "Frontend Engineer", "High", 8, 3, ["REQ"]),
        ("ORD", "Order Tracking & Admin Analytics UI", "Connect live order status & revenue dashboard", "Frontend Engineer", "Medium", 5, 2, ["PAY", "UI"]),
        ("REC", "AI Product Recommendation Engine", "Add collaborative filtering & personalized ranking", "AI/ML Engineer", "Medium", 5, 2, ["CAT"]),
        ("QA", "Load Testing & Checkout Security Audit", "Verify OWASP rules, concurrency & payment edge cases", "QA & Security", "Critical", 5, 2, ["PAY", "ORD"]),
        ("REL", "Blue-Green Release & Telemetry", "Roll out production build with uptime alerting", "DevOps & Cloud", "Critical", 3, 1, ["QA", "REC"]),
    ],
    "FinTech": [
        ("REQ", "Compliance, Ledger & Threat Modeling", "Specify double-entry ledger & KYC/AML invariants", "Backend Engineer", "Critical", 5, 2, []),
        ("INF", "Encrypted Vault & Zero-Trust CI/CD", "Set up KMS secrets, audit logs & hardened containers", "DevOps & Cloud", "Critical", 5, 2, ["REQ"]),
        ("LDG", "Core Ledger & Transaction Engine", "Implement ACID transfers, idempotency & reconciliation", "Backend Engineer", "Critical", 8, 4, ["REQ", "INF"]),
        ("FRD", "Real-Time Fraud Scoring Agent", "Build anomaly detection model for suspicious activity", "AI/ML Engineer", "High", 8, 3, ["LDG"]),
        ("UI", "Portfolio, Transfers & Audit Dashboard", "Build high-contrast financial UI with live graphs", "Frontend Engineer", "High", 5, 3, ["REQ"]),
        ("INT", "Secure API Gateway & UI Binding", "Wire MFA flows, statement exports & alerts", "Frontend Engineer", "Critical", 5, 2, ["LDG", "UI"]),
        ("PEN", "Security Penetration & Ledger Invariant QA", "Run automated fuzzing, race condition & compliance tests", "QA & Security", "Critical", 5, 3, ["INT", "FRD"]),
        ("REL", "Production Rollout & SOC2 Telemetry", "Configure immutable audit trail & SLO dashboards", "DevOps & Cloud", "High", 3, 1, ["PEN"]),
    ],
    "Healthcare": [
        ("REQ", "Clinical Workflow & Privacy Spec", "Define EHR schema, RBAC & HIPAA-aligned audit rules", "Backend Engineer", "Critical", 5, 2, []),
        ("INF", "Encrypted Storage & Audit Infrastructure", "Configure TLS, encrypted DB & automated backups", "DevOps & Cloud", "High", 3, 2, ["REQ"]),
        ("PAT", "Patient Intake & Appointment API", "Implement scheduling, slots & medical history records", "Backend Engineer", "Critical", 8, 3, ["REQ"]),
        ("TRI", "AI Symptom Triage & Risk Classifier", "Build clinical NLP triage helper with confidence scores", "AI/ML Engineer", "High", 8, 3, ["PAT"]),
        ("UI", "Doctor & Patient Portal Interface", "Create accessible portal for vitals, notes & booking", "Frontend Engineer", "High", 8, 3, ["REQ"]),
        ("INT", "Portal Integration & Notification Engine", "Connect live appointments, triage alerts & reminders", "Frontend Engineer", "Critical", 5, 2, ["PAT", "TRI", "UI"]),
        ("QA", "Accessibility & Clinical Data QA", "Validate WCAG AA, data isolation & regression suite", "QA & Security", "Critical", 5, 2, ["INT"]),
        ("REL", "Clinical Sandbox Launch & Monitoring", "Deploy staging/prod with health checks & SLA tracking", "DevOps & Cloud", "High", 3, 1, ["QA"]),
    ],
    "Software SaaS": [
        ("REQ", "Product Architecture & API Contract", "Define user stories, multi-tenant schema & OpenAPI spec", "Backend Engineer", "Critical", 5, 2, []),
        ("INF", "Repository, CI/CD & Observability", "Configure automated testing, Docker & structured logs", "DevOps & Cloud", "High", 3, 2, ["REQ"]),
        ("AUTH", "Authentication, RBAC & Tenant Core", "Implement JWT/session auth, org roles & permissions", "Backend Engineer", "Critical", 5, 3, ["REQ", "INF"]),
        ("CORE", "Core Business Logic & Workflow API", "Build domain services, webhooks & async job queue", "Backend Engineer", "Critical", 8, 3, ["AUTH"]),
        ("AI", "Autonomous Copilot / Smart Insights", "Integrate intelligent summarization & anomaly scoring", "AI/ML Engineer", "Medium", 5, 3, ["CORE"]),
        ("UI", "Interactive Workspace & Analytics UI", "Develop responsive dashboard, tables & Kanban views", "Frontend Engineer", "High", 8, 3, ["REQ"]),
        ("INT", "End-to-End State Sync & UX Polish", "Connect REST endpoints, optimistic updates & toasts", "Frontend Engineer", "Critical", 5, 2, ["CORE", "UI"]),
        ("QA", "Automated Unit, Integration & E2E Tests", "Verify edge cases, performance & regression suite", "QA & Security", "Critical", 5, 2, ["INT", "AI"]),
        ("REL", "Production Release & SLA Monitoring", "Deploy application with live telemetry & docs", "DevOps & Cloud", "High", 3, 1, ["QA"]),
    ],
}


def detect_domain(text: str, explicit_domain: str = "") -> str:
    if explicit_domain and explicit_domain in DOMAIN_BLUEPRINTS:
        return explicit_domain
    lower = text.lower()
    if any(k in lower for k in ["shop", "cart", "ecommerce", "e-commerce", "store", "checkout", "marketplace"]):
        return "E-Commerce"
    if any(k in lower for k in ["bank", "fintech", "payment", "ledger", "wallet", "crypto", "fraud", "trading"]):
        return "FinTech"
    if any(k in lower for k in ["health", "patient", "clinic", "hospital", "ehr", "medical", "triage"]):
        return "Healthcare"
    if any(k in lower for k in ["llm", "agent", "ml", "ai ", "neural", "model", "nlp", "rag", "vision", "autonomous"]):
        return "AI/ML Platform"
    return "Software SaaS"


def extract_custom_modules(description: str) -> List[str]:
    keywords = [
        ("authentication", "Auth & Access Control"),
        ("kanban", "Kanban Board Module"),
        ("gantt", "Gantt Timeline Engine"),
        ("analytics", "Telemetry & Analytics"),
        ("notification", "Real-Time Notification Service"),
        ("export", "Report & Export Generator"),
        ("chat", "Conversational Assistant"),
        ("payment", "Billing & Payments"),
        ("search", "Semantic Search Index"),
        ("mobile", "Responsive Mobile Adaptation"),
    ]
    lower = description.lower()
    found = [label for kw, label in keywords if kw in lower]
    return found[:4]


class RequirementAnalyzerAgent:
    name = "ReqAgent (Requirement Analyzer)"

    def analyze(self, name: str, description: str, tech_stack: str, domain_hint: str) -> dict:
        domain = detect_domain(f"{name} {description}", domain_hint)
        modules = extract_custom_modules(description)
        complexity = "High" if len(description) > 160 or len(modules) >= 3 else "Moderate"
        epics = [
            "Foundation & Architecture",
            f"{domain} Core Services",
            "User Experience & Integration",
            "Quality Assurance & Deployment",
        ]
        log = {
            "agent_name": self.name,
            "stage": "1. Requirement Analysis",
            "thought": (
                f"Parsing project prompt '{name}' ({len(description)} chars) using tech stack '{tech_stack}'. "
                f"Detected domain='{domain}' and complexity='{complexity}'."
            ),
            "action": (
                f"Extracted {len(epics)} high-level epics"
                + (f" and domain features ({', '.join(modules)})" if modules else "")
                + " with acceptance invariants."
            ),
            "observation": f"Structured specification ready for WBS decomposition and dependency DAG synthesis.",
            "impact_level": "info",
        }
        return {"domain": domain, "modules": modules, "complexity": complexity, "epics": epics, "log": log}


class WBSPlannerAgent:
    name = "PlannerAgent (WBS & CPM Scheduler)"

    def generate_plan(
        self,
        project_name: str,
        analysis: dict,
        sprint_count: int,
        sprint_length_days: int,
        tech_stack: str,
    ) -> dict:
        domain = analysis["domain"]
        blueprint = DOMAIN_BLUEPRINTS.get(domain, DOMAIN_BLUEPRINTS["Software SaaS"])
        total_horizon = max(sprint_count * sprint_length_days, 10)

        # Build task nodes
        tasks = []
        code_to_idx = {}
        for idx, item in enumerate(blueprint):
            code, title, desc, role, priority, pts, dur, deps = item
            # Scale duration slightly to fit requested sprint horizon cleanly
            scaled_dur = max(1, round(dur * (total_horizon / 21.0)))
            epic = self._map_epic(code, analysis["epics"])
            enriched_desc = f"{desc} (Stack: {tech_stack}; Project: {project_name})."
            code_to_idx[code] = idx
            tasks.append(
                {
                    "code": f"T-{idx + 1:02d}",
                    "raw_code": code,
                    "epic": epic,
                    "title": title,
                    "description": enriched_desc,
                    "role": role,
                    "priority": priority,
                    "story_points": pts,
                    "duration_days": scaled_dur,
                    "raw_deps": deps,
                    "dependencies": [],
                }
            )

        # Optionally inject 1 custom requirement task if user mentioned specific modules
        if analysis["modules"]:
            mod_name = analysis["modules"][0]
            idx = len(tasks)
            tasks.append(
                {
                    "code": f"T-{idx + 1:02d}",
                    "raw_code": "CUS",
                    "epic": analysis["epics"][2],
                    "title": f"Implement {mod_name}",
                    "description": f"Deliver requested {mod_name} capability aligned with {project_name} requirements.",
                    "role": "Full-Stack Engineer",
                    "priority": "High",
                    "story_points": 5,
                    "duration_days": max(2, round(2 * (total_horizon / 21.0))),
                    "raw_deps": [tasks[0]["raw_code"]],
                    "dependencies": [],
                }
            )
            code_to_idx["CUS"] = idx
            # Make QA depend on CUS too if QA exists
            for t in tasks:
                if t["raw_code"] in ("QA", "SEC", "PEN"):
                    t["raw_deps"] = list(t["raw_deps"]) + ["CUS"]

        for t in tasks:
            t["dependencies"] = [tasks[code_to_idx[d]]["code"] for d in t["raw_deps"] if d in code_to_idx]

        self.recompute_cpm(tasks, sprint_count, sprint_length_days)
        critical_codes = [t["code"] for t in tasks if t["is_critical"]]
        project_duration = max((t["ef"] for t in tasks), default=1)
        total_pts = sum(t["story_points"] for t in tasks)

        log = {
            "agent_name": self.name,
            "stage": "2. WBS & Critical Path (CPM)",
            "thought": (
                f"Decomposing {domain} project into {len(tasks)} DAG-linked tasks totaling {total_pts} story points. "
                "Running topological forward/backward pass for Critical Path Method."
            ),
            "action": (
                f"Computed ES/EF/LS/LF and float slack across {len(tasks)} nodes. "
                f"Identified {len(critical_codes)} critical-path tasks ({', '.join(critical_codes)})."
            ),
            "observation": f"Minimum critical-path duration is {project_duration} days across {sprint_count} sprints.",
            "impact_level": "success",
        }
        return {"tasks": tasks, "project_duration": project_duration, "log": log}

    @staticmethod
    def _map_epic(code: str, epics: List[str]) -> str:
        if code in ("REQ", "INF"):
            return epics[0]
        if code in ("UI", "INT", "ORD", "CUS"):
            return epics[2]
        if code in ("QA", "SEC", "PEN", "DEP", "REL"):
            return epics[3]
        return epics[1]

    @staticmethod
    def recompute_cpm(tasks: List[dict], sprint_count: int, sprint_length_days: int) -> int:
        by_code = {t["code"]: t for t in tasks}
        # Topological order (tasks are already topologically ordered, but sort safely by Kahn's algorithm)
        in_deg = {t["code"]: 0 for t in tasks}
        children = {t["code"]: [] for t in tasks}
        for t in tasks:
            for dep in t.get("dependencies", []):
                if dep in by_code:
                    in_deg[t["code"]] += 1
                    children[dep].append(t["code"])

        queue = [c for c, deg in in_deg.items() if deg == 0]
        topo = []
        while queue:
            cur = queue.pop(0)
            topo.append(cur)
            for nxt in children[cur]:
                in_deg[nxt] -= 1
                if in_deg[nxt] == 0:
                    queue.append(nxt)
        if len(topo) < len(tasks):
            topo = [t["code"] for t in tasks]

        # Forward pass
        for code in topo:
            t = by_code[code]
            preds = [by_code[d] for d in t.get("dependencies", []) if d in by_code]
            es = max((p["ef"] for p in preds), default=0)
            dur = max(1, int(t["duration_days"]))
            t["es"] = es
            t["ef"] = es + dur
            t["start_day"] = es
            t["end_day"] = es + dur
            t["sprint_num"] = min(sprint_count, max(1, (es // max(1, sprint_length_days)) + 1))

        total_dur = max((t["ef"] for t in tasks), default=1)

        # Backward pass
        for code in reversed(topo):
            t = by_code[code]
            succs = [by_code[c] for c in children[code]]
            lf = min((s["ls"] for s in succs), default=total_dur)
            dur = max(1, int(t["duration_days"]))
            t["lf"] = lf
            t["ls"] = lf - dur
            t["slack"] = max(0, t["ls"] - t["es"])
            t["is_critical"] = t["slack"] == 0

        return total_dur


class ResourceAllocatorAgent:
    name = "AllocatorAgent (Team & Load Balancer)"

    def allocate(self, tasks: List[dict], team_size: int, sprint_count: int) -> dict:
        size = max(2, min(6, team_size))
        cap_per_member = max(12, sprint_count * 7)
        members = []
        for i in range(size):
            name, role, color = TEAM_PROFILES[i]
            members.append(
                {
                    "temp_idx": i,
                    "name": name,
                    "role": role,
                    "capacity_points": cap_per_member,
                    "assigned_points": 0,
                    "avatar_color": color,
                }
            )

        for t in tasks:
            # Score members by role match and lowest current load ratio
            best = min(
                members,
                key=lambda m: (
                    0 if m["role"] == t["role"] else (1 if "Full-Stack" in m["role"] else 2),
                    m["assigned_points"] / max(1, m["capacity_points"]),
                ),
            )
            t["assignee_idx"] = best["temp_idx"]
            best["assigned_points"] += t["story_points"]

        max_util = max(round((m["assigned_points"] / m["capacity_points"]) * 100) for m in members)
        min_util = min(round((m["assigned_points"] / m["capacity_points"]) * 100) for m in members)

        log = {
            "agent_name": self.name,
            "stage": "3. Resource Allocation",
            "thought": (
                f"Balancing {len(tasks)} tasks across {len(members)} engineers "
                f"(capacity {cap_per_member} pts each) using role-affinity + min-load heuristic."
            ),
            "action": "Assigned task ownership and computed per-engineer story point utilization.",
            "observation": f"Utilization balanced between {min_util}% and {max_util}% across all roles.",
            "impact_level": "info",
        }
        return {"members": members, "log": log}


class ProgressMonitorAgent:
    name = "MonitorAgent (Telemetry & Risk Detector)"

    def evaluate_project(self, project_id: int, log_event: bool = True) -> dict:
        bundle = get_project_bundle(project_id)
        if not bundle:
            return {}
        proj = bundle["project"]
        tasks = bundle["tasks"]
        team = bundle["team"]

        total_points = max(1, sum(t["story_points"] for t in tasks))
        done_points = sum(t["story_points"] for t in tasks if t["status"] == "Done")
        in_prog_points = sum(t["story_points"] for t in tasks if t["status"] in ("In Progress", "Review"))
        effective_ev = done_points + 0.35 * in_prog_points

        total_horizon = max(1, max((t["ef"] for t in tasks), default=proj["sprint_count"] * proj["sprint_length_days"]))
        current_day = proj["current_day"]

        # Planned Value at current_day based on task end_day schedule
        planned_points = sum(
            t["story_points"]
            for t in tasks
            if t["end_day"] <= current_day
        ) + sum(
            t["story_points"] * max(0.0, min(1.0, (current_day - t["start_day"]) / max(1, t["duration_days"])))
            for t in tasks
            if t["start_day"] < current_day < t["end_day"]
        )

        if current_day == 0:
            spi = 1.0
        else:
            spi = round(min(1.4, max(0.35, effective_ev / max(1.0, planned_points))), 2)

        blocked_tasks = [t for t in tasks if t["status"] == "Blocked"]
        critical_blocked = [t for t in blocked_tasks if t["is_critical"]]
        overloaded = [m for m in team if m["assigned_points"] > m["capacity_points"]]
        overdue = [
            t
            for t in tasks
            if current_day > t["end_day"] and t["status"] not in ("Done",)
        ]

        risk_score = 10
        risk_score += len(critical_blocked) * 28
        risk_score += (len(blocked_tasks) - len(critical_blocked)) * 15
        risk_score += len(overdue) * 8
        risk_score += len(overloaded) * 10
        if spi < 0.85:
            risk_score += int((0.85 - spi) * 100)
        risk_score = max(5, min(98, risk_score))

        status = "At Risk" if (risk_score >= 55 or critical_blocked) else ("Completed" if done_points == total_points else "Active")

        with get_conn() as conn:
            conn.execute(
                "UPDATE projects SET spi = ?, risk_score = ?, status = ? WHERE id = ?",
                (spi, risk_score, status, project_id),
            )
            # Update burndown snapshot for current_day
            planned_rem = round(max(0.0, total_points - planned_points), 1)
            actual_rem = round(max(0.0, total_points - done_points), 1)
            existing_bd = conn.execute(
                "SELECT id FROM burndown_points WHERE project_id = ? AND day_num = ?",
                (project_id, current_day),
            ).fetchone()
            if existing_bd:
                conn.execute(
                    "UPDATE burndown_points SET planned_remaining = ?, actual_remaining = ? WHERE id = ?",
                    (planned_rem, actual_rem, existing_bd["id"]),
                )
            else:
                conn.execute(
                    "INSERT INTO burndown_points (project_id, day_num, planned_remaining, actual_remaining) VALUES (?, ?, ?, ?)",
                    (project_id, current_day, planned_rem, actual_rem),
                )

            # Generate risk alerts if needed
            for bt in blocked_tasks:
                already = conn.execute(
                    "SELECT id FROM risk_alerts WHERE project_id = ? AND task_id = ? AND resolved = 0",
                    (project_id, bt["id"]),
                ).fetchone()
                if not already:
                    sev = "Critical" if bt["is_critical"] else "High"
                    reason = bt["blocker_reason"] or "Upstream technical dependency or API uncertainty"
                    conn.execute(
                        """
                        INSERT INTO risk_alerts (project_id, task_id, severity, title, diagnosis, recommendation, resolved, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                        """,
                        (
                            project_id,
                            bt["id"],
                            sev,
                            f"{bt['code']} Blocked: {bt['title']}",
                            f"Task {bt['code']} ({'Critical Path' if bt['is_critical'] else 'Float'}) stalled due to: {reason}.",
                            "Invoke Autonomous ReplanAgent to split task, bypass dependency, or rebalance assignee load.",
                            utc_now(),
                        ),
                    )

            if spi < 0.85 and current_day >= 2:
                slip_exists = conn.execute(
                    "SELECT id FROM risk_alerts WHERE project_id = ? AND task_id IS NULL AND resolved = 0 AND title LIKE '%Schedule Slippage%'",
                    (project_id,),
                ).fetchone()
                if not slip_exists:
                    conn.execute(
                        """
                        INSERT INTO risk_alerts (project_id, task_id, severity, title, diagnosis, recommendation, resolved, created_at)
                        VALUES (?, NULL, 'High', ?, ?, ?, 0, ?)
                        """,
                        (
                            project_id,
                            f"Schedule Slippage Detected (SPI = {spi})",
                            f"Earned Value ({round(effective_ev,1)} pts) lags Planned Value ({round(planned_points,1)} pts) on Day {current_day}.",
                            "Rebalance backlog to underutilized engineers and fast-track critical path items.",
                            utc_now(),
                        ),
                    )

            if log_event:
                impact = "warning" if risk_score >= 50 else "info"
                conn.execute(
                    """
                    INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        self.name,
                        "4. Progress Monitoring",
                        f"Evaluating Sprint Day {current_day}: {done_points}/{total_points} pts completed, {len(blocked_tasks)} blocked.",
                        f"Calculated SPI={spi}, RiskScore={risk_score}/100, Overdue={len(overdue)}.",
                        f"Project health classified as '{status}'.",
                        impact,
                        utc_now(),
                    ),
                )

        return {"spi": spi, "risk_score": risk_score, "status": status}


class AutonomousReplannerAgent:
    name = "ReplanAgent (Autonomous Re-Planner)"

    def replan(self, project_id: int) -> dict:
        bundle = get_project_bundle(project_id)
        if not bundle:
            return {"actions": []}

        proj = bundle["project"]
        tasks = bundle["tasks"]
        team = bundle["team"]
        actions_taken = []

        # Recalculate team assigned points accurately
        pts_by_member = {m["id"]: 0 for m in team}
        for t in tasks:
            if t["assignee_id"] in pts_by_member and t["status"] != "Done":
                pts_by_member[t["assignee_id"]] += t["story_points"]

        with get_conn() as conn:
            # 1. Unblock / mitigate blocked tasks autonomously
            blocked = [t for t in tasks if t["status"] == "Blocked"]
            for bt in blocked:
                # Reassign if current owner has high load, or convert to Review/In Progress with mitigation note
                least_loaded = min(team, key=lambda m: pts_by_member.get(m["id"], 0))
                new_status = "In Progress"
                mitigation_note = f"[Auto-Mitigated by ReplanAgent on Day {proj['current_day']}] Isolated blocker & enabled parallel mock/interface."
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = ?, blocker_reason = '', assignee_id = ?, description = ?
                    WHERE id = ?
                    """,
                    (
                        new_status,
                        least_loaded["id"],
                        f"{bt['description']} {mitigation_note}",
                        bt["id"],
                    ),
                )
                conn.execute(
                    "UPDATE risk_alerts SET resolved = 1 WHERE project_id = ? AND task_id = ? AND resolved = 0",
                    (project_id, bt["id"]),
                )
                actions_taken.append(
                    f"Unblocked {bt['code']} ({bt['title']}) via parallel interface workaround & reassigned to {least_loaded['name']}."
                )

            # 2. Rebalance overloaded engineers on non-done tasks
            if len(team) >= 2:
                loads = sorted(team, key=lambda m: m["assigned_points"], reverse=True)
                busiest = loads[0]
                freest = loads[-1]
                if busiest["assigned_points"] - freest["assigned_points"] >= 6:
                    movable = [
                        t
                        for t in tasks
                        if t["assignee_id"] == busiest["id"] and t["status"] in ("Backlog", "In Progress")
                    ]
                    if movable:
                        pick = movable[-1]
                        conn.execute(
                            "UPDATE tasks SET assignee_id = ? WHERE id = ?",
                            (freest["id"], pick["id"]),
                        )
                        actions_taken.append(
                            f"Rebalanced {pick['code']} ({pick['story_points']} pts) from {busiest['name']} to {freest['name']}."
                        )

            # 3. Fast-track overdue critical tasks by trimming 1 day via parallelization (min 1 day)
            overdue_crit = [
                t
                for t in tasks
                if t["is_critical"] and t["status"] not in ("Done",) and t["duration_days"] > 1
            ]
            if overdue_crit and proj["spi"] < 0.95:
                target = overdue_crit[0]
                conn.execute(
                    "UPDATE tasks SET duration_days = ? WHERE id = ?",
                    (target["duration_days"] - 1, target["id"]),
                )
                actions_taken.append(
                    f"Fast-tracked critical task {target['code']} duration ({target['duration_days']}d -> {target['duration_days'] - 1}d) via parallel QA."
                )

            # Resolve general schedule slippage alerts after intervention
            conn.execute(
                "UPDATE risk_alerts SET resolved = 1 WHERE project_id = ? AND task_id IS NULL AND resolved = 0",
                (project_id,),
            )

            # Recompute team assigned_points
            refreshed_tasks = [
                dict(r)
                for r in conn.execute("SELECT * FROM tasks WHERE project_id = ?", (project_id,)).fetchall()
            ]
            for t in refreshed_tasks:
                t["dependencies"] = json.loads(t.get("dependencies_json", "[]"))

            # Recompute CPM schedule
            WBSPlannerAgent.recompute_cpm(refreshed_tasks, proj["sprint_count"], proj["sprint_length_days"])
            for t in refreshed_tasks:
                conn.execute(
                    """
                    UPDATE tasks
                    SET start_day = ?, end_day = ?, es = ?, ef = ?, ls = ?, lf = ?, slack = ?, is_critical = ?, sprint_num = ?
                    WHERE id = ?
                    """,
                    (
                        t["start_day"],
                        t["end_day"],
                        t["es"],
                        t["ef"],
                        t["ls"],
                        t["lf"],
                        t["slack"],
                        1 if t["is_critical"] else 0,
                        t["sprint_num"],
                        t["id"],
                    ),
                )

            for m in team:
                total_m_pts = sum(t["story_points"] for t in refreshed_tasks if t["assignee_id"] == m["id"])
                conn.execute("UPDATE team_members SET assigned_points = ? WHERE id = ?", (total_m_pts, m["id"]))

            if not actions_taken:
                actions_taken.append("Verified optimal critical path and balanced team workload; no structural shifts required.")

            conn.execute(
                """
                INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    self.name,
                    "5. Autonomous Re-Planning",
                    f"Analyzed blockers ({len(blocked)}), SPI ({proj['spi']}), and team capacity skew.",
                    " | ".join(actions_taken),
                    "Recomputed DAG Critical Path (CPM) and refreshed risk telemetry.",
                    "success",
                    utc_now(),
                ),
            )

        ProgressMonitorAgent().evaluate_project(project_id, log_event=False)
        return {"actions": actions_taken}


def create_project_via_agents(
    name: str,
    description: str,
    tech_stack: str = "Python, React, SQLite, Docker",
    domain_hint: str = "",
    team_size: int = 4,
    sprint_count: int = 3,
    sprint_length_days: int = 7,
    initial_day: int = 0,
) -> dict:
    req_agent = RequirementAnalyzerAgent()
    planner_agent = WBSPlannerAgent()
    allocator_agent = ResourceAllocatorAgent()

    analysis = req_agent.analyze(name, description, tech_stack, domain_hint)
    plan = planner_agent.generate_plan(name, analysis, sprint_count, sprint_length_days, tech_stack)
    alloc = allocator_agent.allocate(plan["tasks"], team_size, sprint_count)

    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO projects (name, description, domain, tech_stack, team_size, sprint_count, sprint_length_days, current_day, status, spi, risk_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active', 1.0, 12, ?)
            """,
            (
                name.strip(),
                description.strip(),
                analysis["domain"],
                tech_stack.strip(),
                max(2, min(6, team_size)),
                max(1, min(6, sprint_count)),
                max(3, min(14, sprint_length_days)),
                initial_day,
                utc_now(),
            ),
        )
        project_id = cur.lastrowid

        member_ids = {}
        for m in alloc["members"]:
            mcur = conn.execute(
                """
                INSERT INTO team_members (project_id, name, role, capacity_points, assigned_points, avatar_color)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    m["name"],
                    m["role"],
                    m["capacity_points"],
                    m["assigned_points"],
                    m["avatar_color"],
                ),
            )
            member_ids[m["temp_idx"]] = mcur.lastrowid

        for t in plan["tasks"]:
            conn.execute(
                """
                INSERT INTO tasks (
                    project_id, code, epic, title, description, role, priority,
                    story_points, duration_days, sprint_num, start_day, end_day,
                    es, ef, ls, lf, slack, is_critical, status, blocker_reason,
                    assignee_id, dependencies_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (
                    project_id,
                    t["code"],
                    t["epic"],
                    t["title"],
                    t["description"],
                    t["role"],
                    t["priority"],
                    t["story_points"],
                    t["duration_days"],
                    t["sprint_num"],
                    t["start_day"],
                    t["end_day"],
                    t["es"],
                    t["ef"],
                    t["ls"],
                    t["lf"],
                    t["slack"],
                    1 if t["is_critical"] else 0,
                    "In Progress" if t["es"] == 0 else "Backlog",
                    member_ids.get(t["assignee_idx"]),
                    json.dumps(t["dependencies"]),
                ),
            )

        for log in [analysis["log"], plan["log"], alloc["log"]]:
            conn.execute(
                """
                INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    log["agent_name"],
                    log["stage"],
                    log["thought"],
                    log["action"],
                    log["observation"],
                    log["impact_level"],
                    utc_now(),
                ),
            )

    ProgressMonitorAgent().evaluate_project(project_id, log_event=True)
    return get_project_bundle(project_id)


def update_task_status(project_id: int, task_id: int, status: str, blocker_reason: str = "") -> dict:
    valid = {"Backlog", "In Progress", "Blocked", "Review", "Done"}
    if status not in valid:
        raise ValueError(f"Invalid status: {status}")

    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND project_id = ?", (task_id, project_id)
        ).fetchone()
        if not row:
            raise ValueError("Task not found")
        reason = blocker_reason if status == "Blocked" else ""
        conn.execute(
            "UPDATE tasks SET status = ?, blocker_reason = ? WHERE id = ?",
            (status, reason, task_id),
        )
        if status != "Blocked":
            conn.execute(
                "UPDATE risk_alerts SET resolved = 1 WHERE project_id = ? AND task_id = ? AND resolved = 0",
                (project_id, task_id),
            )
        conn.execute(
            """
            INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                "MonitorAgent (Telemetry & Risk Detector)",
                "4. Task State Transition",
                f"Detected state transition on {row['code']} ({row['title']}): {row['status']} -> {status}.",
                "Recalculating Earned Value (EV), SPI, and Critical Path health.",
                f"Task {row['code']} updated" + (f" (Blocker: {reason})" if reason else "."),
                "warning" if status == "Blocked" else "info",
                utc_now(),
            ),
        )

    ProgressMonitorAgent().evaluate_project(project_id, log_event=False)
    return get_project_bundle(project_id)


def advance_sprint_day(project_id: int, auto_replan: bool = True) -> dict:
    bundle = get_project_bundle(project_id)
    if not bundle:
        raise ValueError("Project not found")

    proj = bundle["project"]
    tasks = bundle["tasks"]
    next_day = proj["current_day"] + 2
    by_code = {t["code"]: t for t in tasks}

    progressed = []
    started = []
    with get_conn() as conn:
        conn.execute("UPDATE projects SET current_day = ? WHERE id = ?", (next_day, project_id))

        for t in tasks:
            deps_done = all(by_code[d]["status"] == "Done" for d in t["dependencies"] if d in by_code)
            if t["status"] == "Review":
                conn.execute("UPDATE tasks SET status = 'Done' WHERE id = ?", (t["id"],))
                t["status"] = "Done"
                progressed.append(f"{t['code']} -> Done")
            elif t["status"] == "In Progress":
                if next_day >= t["end_day"] or random.random() > 0.35:
                    conn.execute("UPDATE tasks SET status = 'Review' WHERE id = ?", (t["id"],))
                    t["status"] = "Review"
                    progressed.append(f"{t['code']} -> Review")
            elif t["status"] == "Backlog" and deps_done and next_day >= t["start_day"]:
                conn.execute("UPDATE tasks SET status = 'In Progress' WHERE id = ?", (t["id"],))
                t["status"] = "In Progress"
                started.append(t["code"])

        summary = []
        if progressed:
            summary.append("Advanced: " + ", ".join(progressed))
        if started:
            summary.append("Started: " + ", ".join(started))
        if not summary:
            summary.append("Active sprint tasks progressing within tolerance.")

        conn.execute(
            """
            INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                "ExecutionSimulator & MonitorAgent",
                "4. Autonomous Sprint Tick",
                f"Advancing project clock to Day {next_day} and checking DAG dependency unlocks.",
                "; ".join(summary),
                "Updating burndown trajectory and Schedule Performance Index (SPI).",
                "info",
                utc_now(),
            ),
        )

    health = ProgressMonitorAgent().evaluate_project(project_id, log_event=True)
    if auto_replan and (health.get("risk_score", 0) >= 65 or health.get("spi", 1.0) < 0.82):
        AutonomousReplannerAgent().replan(project_id)

    return get_project_bundle(project_id)


def inject_blocker(project_id: int, task_id: Optional[int] = None, reason: str = "") -> dict:
    bundle = get_project_bundle(project_id)
    if not bundle:
        raise ValueError("Project not found")
    tasks = bundle["tasks"]
    target = None
    if task_id:
        target = next((t for t in tasks if t["id"] == task_id), None)
    if not target:
        candidates = [t for t in tasks if t["status"] in ("In Progress", "Review", "Backlog") and t["is_critical"]]
        if not candidates:
            candidates = [t for t in tasks if t["status"] != "Done"]
        target = candidates[0] if candidates else tasks[0]

    reasons = [
        "Third-party OAuth/API rate limit error in staging",
        "Database migration lock conflict across parallel branches",
        "Inference latency spike exceeding 800ms SLA threshold",
        "Scope change on API response contract from stakeholder review",
    ]
    chosen_reason = reason.strip() or random.choice(reasons)

    with get_conn() as conn:
        conn.execute(
            "UPDATE tasks SET status = 'Blocked', blocker_reason = ? WHERE id = ?",
            (chosen_reason, target["id"]),
        )
        conn.execute(
            """
            INSERT INTO agent_logs (project_id, agent_name, stage, thought, action, observation, impact_level, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                "MonitorAgent (Anomaly & Blocker Alert)",
                "4. Blocker Escalation",
                f"Critical bottleneck detected on {target['code']} ({target['title']}).",
                f"Flagged task as Blocked: '{chosen_reason}'. Raised risk alert.",
                "Autonomous ReplanAgent intervention recommended to protect delivery deadline.",
                "danger",
                utc_now(),
            ),
        )

    ProgressMonitorAgent().evaluate_project(project_id, log_event=False)
    return get_project_bundle(project_id)


def seed_demo_projects() -> None:
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    if count > 0:
        return

    # Demo Project 1: This exact PPL Project topic!
    b1 = create_project_via_agents(
        name="Agentic AI Project Planner & Monitor",
        description=(
            "Build an autonomous multi-agent AI system that decomposes software requirements into WBS tasks, "
            "computes critical paths, balances team capacity, tracks real-time progress with Kanban & Gantt charts, "
            "and autonomously re-plans when blockers or schedule slippage occur."
        ),
        tech_stack="Python 3.12, SQLite, Multi-Agent CPM Engine, React/HTML5, SVG Analytics",
        domain_hint="AI/ML Platform",
        team_size=5,
        sprint_count=3,
        sprint_length_days=7,
    )
    pid1 = b1["project"]["id"]
    # Simulate a few days of realistic progress on Demo Project 1
    advance_sprint_day(pid1, auto_replan=False)
    advance_sprint_day(pid1, auto_replan=False)
    advance_sprint_day(pid1, auto_replan=False)

    # Demo Project 2: FinTech App with an active blocker ready to demonstrate ReplanAgent
    b2 = create_project_via_agents(
        name="FinPulse Autonomous Ledger & Fraud Guard",
        description=(
            "Cloud-native FinTech platform with double-entry ledger, real-time AI fraud scoring, "
            "portfolio analytics dashboard, and automated security audit pipeline."
        ),
        tech_stack="Python, FastAPI, PostgreSQL, React, Docker, PyTorch",
        domain_hint="FinTech",
        team_size=4,
        sprint_count=3,
        sprint_length_days=7,
    )
    pid2 = b2["project"]["id"]
    advance_sprint_day(pid2, auto_replan=False)
    advance_sprint_day(pid2, auto_replan=False)
    inject_blocker(pid2, reason="Payment webhook signature mismatch in sandbox integration")
