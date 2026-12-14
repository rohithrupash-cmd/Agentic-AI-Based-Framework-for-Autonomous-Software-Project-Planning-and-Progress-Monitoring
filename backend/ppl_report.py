"""Project-specific PPL Report and Viva Guide generator."""

from typing import Dict, List


def generate_ppl_guide(bundle: dict) -> dict:
    p = bundle["project"]
    m = bundle["metrics"]
    tasks = bundle["tasks"]
    team = bundle["team"]
    risks = bundle["risk_alerts"]

    critical_tasks = [t for t in tasks if t["is_critical"]]
    critical_chain = " -> ".join(f"{t['code']} ({t['title']})" for t in critical_tasks) or "N/A"
    critical_codes = ", ".join(t["code"] for t in critical_tasks) or "None"
    float_tasks = [t for t in tasks if not t["is_critical"]]
    team_summary = ", ".join(f"{mem['name']} ({mem['role']})" for mem in team)
    blocked_tasks = [t for t in tasks if t["status"] == "Blocked"]
    first_crit = critical_tasks[0] if critical_tasks else (tasks[0] if tasks else None)

    abstract = (
        f"This PPL project, '{p['name']}', applies an Agentic AI-Based Framework for Autonomous Software Project "
        f"Planning and Progress Monitoring to the {p['domain']} domain using {p['tech_stack']}. "
        f"Instead of passive manual tracking, five collaborating agents (ReqAgent, PlannerAgent, AllocatorAgent, "
        f"MonitorAgent, and ReplanAgent) decompose the project goal into {len(tasks)} DAG-scheduled tasks "
        f"({m['total_points']} story points across {p['sprint_count']} sprints of {p['sprint_length_days']} days each), "
        f"compute a {m['critical_path_days']}-day Critical Path ({critical_codes}), balance load across {len(team)} engineers, "
        f"and autonomously detect and mitigate execution blockers."
    )

    problem_statement = (
        f"Building '{p['name']}' requires coordinating {len(tasks)} interdependent tasks across {len(team)} specialized roles. "
        f"Conventional project trackers record task changes passively and require manual Critical Path recalculation "
        f"whenever slippage or blockers arise, while single-prompt LLM plans lack dependency invariants and continuous monitoring. "
        f"Our framework closes this loop by pairing topological CPM graph scheduling with autonomous risk detection and re-planning."
    )

    objectives: List[str] = [
        f"Parse the '{p['name']}' specification into structured {p['domain']} epics and {len(tasks)} WBS tasks.",
        f"Construct a dependency DAG and compute exact ES/EF/LS/LF schedules with a {m['critical_path_days']}-day Critical Path.",
        f"Balance {m['total_points']} story points across {len(team)} engineers ({team_summary}).",
        f"Continuously evaluate Earned Value (EV), Planned Value (PV), SPI (currently {p['spi']:.2f}), and Risk Score (currently {p['risk_score']}/100).",
        "Autonomously unblock stalled critical tasks, rebalance capacity, and recompute the Critical Path on anomalies.",
    ]

    presentation_guide: List[dict] = [
        {
            "step": "Step 1: Introduce Problem & Architecture (1 min)",
            "detail": (
                f"Open the 'Agent Architecture & Logs' tab and explain how '{p['name']}' uses a 5-agent closed loop "
                "(ReqAgent -> PlannerAgent -> AllocatorAgent -> MonitorAgent -> ReplanAgent) instead of static tracking."
            ),
        },
        {
            "step": "Step 2: Show Project Plan & Critical Path (1 min)",
            "detail": (
                f"Open 'Gantt & Critical Path' to show the {len(critical_tasks)} zero-slack critical tasks ({critical_codes}) "
                f"spanning {m['critical_path_days']} days versus {len(float_tasks)} float tasks."
            ),
        },
        {
            "step": "Step 3: Demonstrate Live Telemetry & Kanban (1 min)",
            "detail": (
                f"Show 'Command Dashboard' (Completion {m['completion_pct']}%, SPI {p['spi']:.2f}, Risk {p['risk_score']}/100) "
                "and move a task in 'Kanban Execution' to prove live KPI updates."
            ),
        },
        {
            "step": "Step 4: Trigger Autonomous Blocker Recovery (1 min)",
            "detail": (
                f"Click 'Inject Blocker' (or point to {blocked_tasks[0]['code'] if blocked_tasks else (first_crit['code'] if first_crit else 'a critical task')}) "
                "to show MonitorAgent raising a Risk Alert, then click 'Autonomous Re-Plan' to show ReplanAgent self-healing the schedule."
            ),
        },
        {
            "step": "Step 5: Generate a Fresh Project Live (30 sec)",
            "detail": (
                "Open 'AI Project Generator' and run a prompt or preset to prove the 5-agent pipeline works for any software domain."
            ),
        },
    ]

    viva_qa: List[dict] = [
        {
            "question": f"Q1. What is the main objective of '{p['name']}' and why does it fit the {p['domain']} domain?",
            "answer": (
                f"'{p['name']}' addresses {p['description']} Using the Agentic AI Framework, ReqAgent classifies the project "
                f"as {p['domain']}, extracts domain epics, and feeds PlannerAgent to produce {len(tasks)} structured tasks "
                f"tailored to {p['tech_stack']}."
            ),
        },
        {
            "question": "Q2. Why is this an 'Agentic AI' framework rather than a standard Kanban or CRUD web app?",
            "answer": (
                "Each stage is owned by an autonomous goal-driven agent that logs an explicit Thought -> Action -> Observation trace. "
                "Unlike a passive CRUD dashboard, MonitorAgent continuously evaluates SPI and critical blockers, and ReplanAgent "
                "autonomously mutates task assignments, mitigates blockers, and recomputes the project DAG without human intervention."
            ),
        },
        {
            "question": f"Q3. Which tasks form the Critical Path in '{p['name']}' and how did the system compute them?",
            "answer": (
                f"PlannerAgent runs Kahn's Topological Sort followed by Forward Pass (ES, EF) and Backward Pass (LS, LF). "
                f"Tasks with Slack = LS - ES = 0 form the {m['critical_path_days']}-day Critical Path: {critical_chain}. "
                f"Any delay on these {len(critical_tasks)} tasks directly delays final delivery."
            ),
        },
        {
            "question": f"Q4. How did AllocatorAgent distribute work across your {len(team)}-member team?",
            "answer": (
                f"AllocatorAgent matches each task's required engineering role against available roles ({team_summary}) "
                "and selects the engineer with role affinity and minimum current utilization ratio (assigned_points / capacity_points), "
                f"balancing {m['total_points']} total story points fairly."
            ),
        },
        {
            "question": f"Q5. How do you interpret this project's current SPI ({p['spi']:.2f}) and Risk Score ({p['risk_score']}/100)?",
            "answer": (
                f"Schedule Performance Index is computed as SPI = EV / PV, where Earned Value EV = Done_Points + 0.35 * InProgress_Points. "
                f"At Sprint Day {p['current_day']}, '{p['name']}' has {m['done_points']}/{m['total_points']} story points done "
                f"(SPI = {p['spi']:.2f}, Risk = {p['risk_score']}/100, Status = '{p['status']}'). An SPI below 0.85 or a blocked "
                "critical task automatically triggers a MonitorAgent risk alert."
            ),
        },
        {
            "question": "Q6. What exact autonomous actions does ReplanAgent take when a blocker occurs?",
            "answer": (
                f"When a task (such as {blocked_tasks[0]['code'] if blocked_tasks else (first_crit['code'] if first_crit else 'T-02')}) is blocked, "
                "ReplanAgent isolates the blocker via a parallel interface workaround, reassigns it to the least-loaded engineer, "
                "rebalances overloaded team members, fast-tracks eligible critical tasks, resolves the alert, and recomputes CPM."
            ),
        },
        {
            "question": f"Q7. Why did you choose {p['tech_stack']} / Python + SQLite for this implementation?",
            "answer": (
                "The framework uses a lightweight Python REST backend, persistent SQLite storage for projects, tasks, burndown snapshots, "
                "and agent traces, plus a zero-dependency interactive SPA frontend (HTML5/CSS3/ES6 + SVG charts) so the entire "
                "multi-agent system runs reliably offline or online during live evaluation."
            ),
        },
        {
            "question": "Q8. What are the limitations and future enhancements of this framework?",
            "answer": (
                "Currently, ReqAgent uses deterministic domain blueprints + keyword extraction and simulated sprint ticks for repeatable demos. "
                "In production, ReqAgent can plug into an LLM API (e.g., Gemini/OpenAI) for arbitrary SRS parsing, while MonitorAgent "
                "can ingest real GitHub PR, CI/CD, and Jira webhooks."
            ),
        },
    ]

    return {
        "project_id": p["id"],
        "project_name": p["name"],
        "abstract": abstract,
        "problem_statement": problem_statement,
        "objectives": objectives,
        "critical_chain": critical_chain,
        "critical_codes": critical_codes,
        "team_summary": team_summary,
        "active_risk_count": sum(1 for r in risks if not r["resolved"]),
        "presentation_guide": presentation_guide,
        "viva_qa": viva_qa,
    }
