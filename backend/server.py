import io
import json
import mimetypes
import os
import re
import zipfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .agents import (
    AutonomousReplannerAgent,
    advance_sprint_day,
    create_project_via_agents,
    inject_blocker,
    seed_demo_projects,
    update_task_status,
)
from .database import delete_project, get_project_bundle, init_db, list_projects
from .pdf_export import build_complete_project_pdf, build_ppl_pdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


class PlannerHTTPHandler(BaseHTTPRequestHandler):
    server_version = "AgenticPlannerHTTP/1.0"

    def log_message(self, format, *args):
        # Keep console output concise and clean
        print(f"[HTTP] {self.address_string()} - {format % args}")

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status: int, content: str, content_type: str = "text/plain; charset=utf-8", filename: str = "") -> None:
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status: int, body: bytes, content_type: str, filename: str = "", disposition: str = "attachment") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'{disposition}; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"ok": True, "service": "Agentic AI Project Planner"})
                return

            if path == "/api/projects":
                self._send_json(HTTPStatus.OK, {"projects": list_projects()})
                return

            m = re.fullmatch(r"/api/projects/(\d+)", path)
            if m:
                bundle = get_project_bundle(int(m.group(1)))
                if not bundle:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found"})
                    return
                self._send_json(HTTPStatus.OK, bundle)
                return

            m_exp = re.fullmatch(r"/api/projects/(\d+)/export", path)
            if m_exp:
                bundle = get_project_bundle(int(m_exp.group(1)))
                if not bundle:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found"})
                    return
                md = build_markdown_report(bundle)
                safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", bundle["project"]["name"]).strip("_") or "project"
                self._send_text(
                    HTTPStatus.OK,
                    md,
                    content_type="text/markdown; charset=utf-8",
                    filename=f"{safe_name}_Agentic_Plan_Report.md",
                )
                return

            m_pdf = re.fullmatch(r"/api/projects/(\d+)/export-pdf", path)
            if m_pdf:
                bundle = get_project_bundle(int(m_pdf.group(1)))
                if not bundle:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found"})
                    return
                pdf_bytes = build_ppl_pdf(bundle)
                safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", bundle["project"]["name"]).strip("_") or "project"
                disposition = "inline" if "inline=1" in (parsed.query or "") else "attachment"
                self._send_bytes(
                    HTTPStatus.OK,
                    pdf_bytes,
                    content_type="application/pdf",
                    filename=f"{safe_name}_PPL_Report_Viva_Guide.pdf",
                    disposition=disposition,
                )
                return

            m_full = re.fullmatch(r"/api/projects/(\d+)/export-complete-pdf", path)
            if m_full:
                bundle = get_project_bundle(int(m_full.group(1)))
                if not bundle:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found"})
                    return
                pdf_bytes = build_complete_project_pdf(bundle, BASE_DIR)
                safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", bundle["project"]["name"]).strip("_") or "project"
                disposition = "inline" if "inline=1" in (parsed.query or "") else "attachment"
                self._send_bytes(
                    HTTPStatus.OK,
                    pdf_bytes,
                    content_type="application/pdf",
                    filename=f"{safe_name}_Complete_Report_Sources_Code.pdf",
                    disposition=disposition,
                )
                return

            if path == "/api/download-zip":
                zip_bytes = build_project_zip_bytes()
                self._send_bytes(
                    HTTPStatus.OK,
                    zip_bytes,
                    content_type="application/zip",
                    filename="agentic-project-planner.zip",
                    disposition="attachment",
                )
                return

            self._serve_static(path)
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            data = self._read_json_body()

            if path == "/api/projects":
                name = (data.get("name") or "").strip()
                description = (data.get("description") or "").strip()
                if not name or not description:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Project name and description are required."})
                    return
                bundle = create_project_via_agents(
                    name=name,
                    description=description,
                    tech_stack=data.get("tech_stack") or "Python, React, SQLite",
                    domain_hint=data.get("domain") or "",
                    team_size=int(data.get("team_size") or 4),
                    sprint_count=int(data.get("sprint_count") or 3),
                    sprint_length_days=int(data.get("sprint_length_days") or 7),
                )
                self._send_json(HTTPStatus.CREATED, bundle)
                return

            m_adv = re.fullmatch(r"/api/projects/(\d+)/advance", path)
            if m_adv:
                pid = int(m_adv.group(1))
                bundle = advance_sprint_day(pid, auto_replan=bool(data.get("auto_replan", True)))
                self._send_json(HTTPStatus.OK, bundle)
                return

            m_blk = re.fullmatch(r"/api/projects/(\d+)/inject-blocker", path)
            if m_blk:
                pid = int(m_blk.group(1))
                task_id = int(data["task_id"]) if data.get("task_id") else None
                bundle = inject_blocker(pid, task_id=task_id, reason=data.get("reason") or "")
                self._send_json(HTTPStatus.OK, bundle)
                return

            m_rep = re.fullmatch(r"/api/projects/(\d+)/replan", path)
            if m_rep:
                pid = int(m_rep.group(1))
                result = AutonomousReplannerAgent().replan(pid)
                bundle = get_project_bundle(pid)
                self._send_json(HTTPStatus.OK, {"actions": result["actions"], **bundle})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})

    def do_PATCH(self):
        parsed = urlparse(self.path)
        m = re.fullmatch(r"/api/projects/(\d+)/tasks/(\d+)", parsed.path)
        if not m:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
            return
        try:
            data = self._read_json_body()
            bundle = update_task_status(
                project_id=int(m.group(1)),
                task_id=int(m.group(2)),
                status=data.get("status", ""),
                blocker_reason=data.get("blocker_reason", ""),
            )
            self._send_json(HTTPStatus.OK, bundle)
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        m = re.fullmatch(r"/api/projects/(\d+)", parsed.path)
        if not m:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
            return
        deleted = delete_project(int(m.group(1)))
        if not deleted:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found"})
            return
        self._send_json(HTTPStatus.OK, {"deleted": True})

    def _serve_static(self, req_path: str) -> None:
        clean_path = req_path.lstrip("/") or "index.html"
        full_path = os.path.normpath(os.path.join(FRONTEND_DIR, clean_path))
        if not full_path.startswith(os.path.normpath(FRONTEND_DIR)):
            self.send_error(HTTPStatus.FORBIDDEN, "Access denied")
            return
        if not os.path.isfile(full_path):
            full_path = os.path.join(FRONTEND_DIR, "index.html")
        mime, _ = mimetypes.guess_type(full_path)
        with open(full_path, "rb") as f:
            content = f.read()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)


def build_project_zip_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(BASE_DIR):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", ".venv")]
            for fn in sorted(files):
                if fn.endswith(".pyc"):
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, BASE_DIR)
                zf.write(full, os.path.join("agentic-project-planner", rel))
    return buf.getvalue()


def build_markdown_report(bundle: dict) -> str:
    p = bundle["project"]
    m = bundle["metrics"]
    guide = bundle.get("ppl_guide", {})
    lines = [
        f"# {p['name']} — PPL Project Report, Plan & Viva Guide",
        "",
        f"- **Domain**: {p['domain']}",
        f"- **Tech Stack**: {p['tech_stack']}",
        f"- **Status**: {p['status']} (Sprint Day {p['current_day']})",
        f"- **Schedule Performance Index (SPI)**: {p['spi']}",
        f"- **Risk Score**: {p['risk_score']}/100",
        f"- **Completion**: {m['completion_pct']}% ({m['done_points']}/{m['total_points']} Story Points)",
        f"- **Critical Path Duration**: {m['critical_path_days']} days ({guide.get('critical_codes', 'N/A')})",
        "",
        "## 1. Abstract",
        guide.get("abstract", p["description"]),
        "",
        "## 2. Problem Statement",
        guide.get("problem_statement", ""),
        "",
        "## 3. Core Objectives",
    ]
    for obj in guide.get("objectives", []):
        lines.append(f"- {obj}")

    lines.extend([
        "",
        "## 4. Project Goal",
        p["description"],
        "",
        "## 5. Work Breakdown Structure (WBS) & Critical Path",
        "| Code | Task | Role | Priority | Pts | ES-EF | Slack | Critical | Assignee | Status |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |",
    ])
    for t in bundle["tasks"]:
        crit = "YES" if t["is_critical"] else "No"
        lines.append(
            f"| {t['code']} | {t['title']} | {t['role']} | {t['priority']} | {t['story_points']} | "
            f"D{t['es']}-D{t['ef']} | {t['slack']}d | {crit} | {t['assignee_name']} | {t['status']} |"
        )
    lines.extend(["", "## 6. Autonomous Agent Reasoning Trace"])
    for log in bundle["agent_logs"][:12]:
        lines.append(f"- **[{log['created_at']}] {log['agent_name']} ({log['stage']})**")
        lines.append(f"  - *Thought*: {log['thought']}")
        lines.append(f"  - *Action*: {log['action']}")
        lines.append(f"  - *Observation*: {log['observation']}")

    lines.extend(["", "## 7. Step-by-Step PPL Demo & Presentation Guide"])
    for item in guide.get("presentation_guide", []):
        lines.append(f"- **{item['step']}**: {item['detail']}")

    lines.extend(["", "## 8. Project-Specific Viva Voce Questions & Model Answers"])
    for qa in guide.get("viva_qa", []):
        lines.append(f"### {qa['question']}")
        lines.append(qa["answer"])
        lines.append("")

    return "\n".join(lines)


def run_server(host: str = "127.0.0.1", port: int = 8060) -> None:
    init_db()
    seed_demo_projects()
    httpd = ThreadingHTTPServer((host, port), PlannerHTTPHandler)
    print(f"============================================================")
    print(f" Agentic AI Project Planner & Monitor is LIVE!")
    print(f" Open in browser: http://{host}:{port}")
    print(f"============================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8060"))
    default_host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    host = os.environ.get("HOST", default_host)
    run_server(host=host, port=port)
