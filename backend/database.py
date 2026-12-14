import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "planner.db")


def utc_now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                domain TEXT NOT NULL,
                tech_stack TEXT NOT NULL,
                team_size INTEGER NOT NULL DEFAULT 4,
                sprint_count INTEGER NOT NULL DEFAULT 3,
                sprint_length_days INTEGER NOT NULL DEFAULT 7,
                current_day INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Active',
                spi REAL NOT NULL DEFAULT 1.0,
                risk_score INTEGER NOT NULL DEFAULT 12,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                capacity_points INTEGER NOT NULL DEFAULT 20,
                assigned_points INTEGER NOT NULL DEFAULT 0,
                avatar_color TEXT NOT NULL DEFAULT '#4f46e5',
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                epic TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                role TEXT NOT NULL,
                priority TEXT NOT NULL,
                story_points INTEGER NOT NULL,
                duration_days INTEGER NOT NULL,
                sprint_num INTEGER NOT NULL,
                start_day INTEGER NOT NULL DEFAULT 0,
                end_day INTEGER NOT NULL DEFAULT 1,
                es INTEGER NOT NULL DEFAULT 0,
                ef INTEGER NOT NULL DEFAULT 1,
                ls INTEGER NOT NULL DEFAULT 0,
                lf INTEGER NOT NULL DEFAULT 1,
                slack INTEGER NOT NULL DEFAULT 0,
                is_critical INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Backlog',
                blocker_reason TEXT DEFAULT '',
                assignee_id INTEGER,
                dependencies_json TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (assignee_id) REFERENCES team_members(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                agent_name TEXT NOT NULL,
                stage TEXT NOT NULL,
                thought TEXT NOT NULL,
                action TEXT NOT NULL,
                observation TEXT NOT NULL,
                impact_level TEXT NOT NULL DEFAULT 'info',
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS risk_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                task_id INTEGER,
                severity TEXT NOT NULL,
                title TEXT NOT NULL,
                diagnosis TEXT NOT NULL,
                recommendation TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS burndown_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                day_num INTEGER NOT NULL,
                planned_remaining REAL NOT NULL,
                actual_remaining REAL NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """
        )


def list_projects():
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                (SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id) AS total_tasks,
                (SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id AND t.status = 'Done') AS done_tasks,
                (SELECT COALESCE(SUM(story_points), 0) FROM tasks t WHERE t.project_id = p.id) AS total_points,
                (SELECT COALESCE(SUM(story_points), 0) FROM tasks t WHERE t.project_id = p.id AND t.status = 'Done') AS done_points,
                (SELECT COUNT(*) FROM risk_alerts r WHERE r.project_id = p.id AND r.resolved = 0) AS active_risks
            FROM projects p
            ORDER BY p.id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_project_bundle(project_id: int):
    with get_conn() as conn:
        proj = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not proj:
            return None
        members = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM team_members WHERE project_id = ? ORDER BY id ASC", (project_id,)
            ).fetchall()
        ]
        member_map = {m["id"]: m for m in members}
        tasks = []
        for r in conn.execute(
            "SELECT * FROM tasks WHERE project_id = ? ORDER BY es ASC, id ASC", (project_id,)
        ).fetchall():
            item = dict(r)
            item["dependencies"] = json.loads(item.pop("dependencies_json", "[]"))
            item["is_critical"] = bool(item["is_critical"])
            assignee = member_map.get(item["assignee_id"])
            item["assignee_name"] = assignee["name"] if assignee else "Unassigned"
            item["assignee_role"] = assignee["role"] if assignee else item["role"]
            item["assignee_color"] = assignee["avatar_color"] if assignee else "#64748b"
            tasks.append(item)

        logs = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM agent_logs WHERE project_id = ? ORDER BY id DESC LIMIT 60",
                (project_id,),
            ).fetchall()
        ]
        risks = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM risk_alerts WHERE project_id = ? ORDER BY resolved ASC, id DESC",
                (project_id,),
            ).fetchall()
        ]
        for r in risks:
            r["resolved"] = bool(r["resolved"])

        burndown = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM burndown_points WHERE project_id = ? ORDER BY day_num ASC",
                (project_id,),
            ).fetchall()
        ]

        total_points = sum(t["story_points"] for t in tasks)
        done_points = sum(t["story_points"] for t in tasks if t["status"] == "Done")
        in_progress_points = sum(
            t["story_points"] for t in tasks if t["status"] in ("In Progress", "Review")
        )
        blocked_count = sum(1 for t in tasks if t["status"] == "Blocked")
        critical_tasks = [t for t in tasks if t["is_critical"]]
        critical_done = sum(1 for t in critical_tasks if t["status"] == "Done")
        critical_blocked = sum(1 for t in critical_tasks if t["status"] == "Blocked")
        total_duration = max((t["ef"] for t in tasks), default=1)

        proj_dict = dict(proj)
        metrics = {
            "total_tasks": len(tasks),
            "done_tasks": sum(1 for t in tasks if t["status"] == "Done"),
            "blocked_tasks": blocked_count,
            "total_points": total_points,
            "done_points": done_points,
            "in_progress_points": in_progress_points,
            "completion_pct": round((done_points / total_points) * 100, 1) if total_points else 0.0,
            "critical_path_days": total_duration,
            "critical_tasks_total": len(critical_tasks),
            "critical_tasks_done": critical_done,
            "critical_tasks_blocked": critical_blocked,
            "velocity_per_day": round(done_points / max(proj_dict["current_day"], 1), 2)
            if proj_dict["current_day"] > 0
            else 0.0,
            "active_risks": sum(1 for r in risks if not r["resolved"]),
        }

        bundle = {
            "project": proj_dict,
            "metrics": metrics,
            "team": members,
            "tasks": tasks,
            "agent_logs": logs,
            "risk_alerts": risks,
            "burndown": burndown,
        }
        from .ppl_report import generate_ppl_guide
        bundle["ppl_guide"] = generate_ppl_guide(bundle)
        return bundle


def delete_project(project_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        return cur.rowcount > 0
