"""Zero-dependency pure-Python PDF 1.4 generator for project-specific PPL Reports & Viva Guides."""

import os
import textwrap
from typing import List


def _pdf_escape(text: str) -> str:
    # Normalize unicode punctuation to ASCII-safe equivalents for built-in Type1 Helvetica
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2192": "->",
        "\u2022": "*",
        "\u00d7": "x",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    ascii_text = text.encode("latin-1", "replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class SimplePDFBuilder:
    def __init__(self) -> None:
        self.pages: List[List[str]] = [[]]
        self.y = 790
        self.margin_x = 48
        self.bottom_y = 52
        self.page_width = 595  # A4 portrait in points
        self.page_height = 842

    def _new_page(self) -> None:
        self.pages.append([])
        self.y = 790

    def _ensure_space(self, needed: int) -> None:
        if self.y - needed < self.bottom_y:
            self._new_page()

    def add_title(self, text: str) -> None:
        wrapped = textwrap.wrap(text, width=58) or [text]
        self._ensure_space(len(wrapped) * 22 + 12)
        for line in wrapped:
            self.pages[-1].append(
                f"BT /F2 16 Tf {self.margin_x} {self.y} Td ({_pdf_escape(line)}) Tj ET"
            )
            self.y -= 21
        self.y -= 6

    def add_heading(self, text: str) -> None:
        self._ensure_space(34)
        self.y -= 6
        self.pages[-1].append(
            f"BT /F2 12 Tf {self.margin_x} {self.y} Td ({_pdf_escape(text)}) Tj ET"
        )
        self.y -= 16

    def add_subheading(self, text: str) -> None:
        wrapped = textwrap.wrap(text, width=82) or [text]
        self._ensure_space(len(wrapped) * 14 + 8)
        self.y -= 3
        for line in wrapped:
            self.pages[-1].append(
                f"BT /F2 10 Tf {self.margin_x} {self.y} Td ({_pdf_escape(line)}) Tj ET"
            )
            self.y -= 13

    def add_paragraph(self, text: str, indent: int = 0, font_size: int = 10) -> None:
        width = max(40, 88 - indent // 4)
        wrapped = textwrap.wrap(text, width=width) or [""]
        for line in wrapped:
            self._ensure_space(14)
            x = self.margin_x + indent
            self.pages[-1].append(
                f"BT /F1 {font_size} Tf {x} {self.y} Td ({_pdf_escape(line)}) Tj ET"
            )
            self.y -= 13
        self.y -= 4

    def add_bullet(self, text: str) -> None:
        wrapped = textwrap.wrap(text, width=82) or [""]
        for idx, line in enumerate(wrapped):
            self._ensure_space(14)
            prefix = "- " if idx == 0 else "  "
            self.pages[-1].append(
                f"BT /F1 10 Tf {self.margin_x + 8} {self.y} Td ({_pdf_escape(prefix + line)}) Tj ET"
            )
            self.y -= 13
        self.y -= 2

    def add_code_file(self, rel_path: str, content: str) -> None:
        self.add_subheading(f"File: {rel_path}")
        lines = content.splitlines()
        for line_no, raw_line in enumerate(lines, start=1):
            prefix = f"{line_no:4d} | "
            # Expand tabs and wrap long code lines to fit A4 width in 8pt Courier
            expanded = raw_line.replace("\t", "    ")
            chunks = [expanded[i : i + 92] for i in range(0, len(expanded), 92)] or [""]
            for c_idx, chunk in enumerate(chunks):
                self._ensure_space(11)
                text_line = (prefix + chunk) if c_idx == 0 else ("       " + chunk)
                self.pages[-1].append(
                    f"BT /F3 8 Tf {self.margin_x} {self.y} Td ({_pdf_escape(text_line)}) Tj ET"
                )
                self.y -= 10
        self.y -= 8

    def build_bytes(self) -> bytes:
        objects: List[bytes] = []

        def add_obj(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
        font_mono_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

        page_ids: List[int] = []
        pages_placeholder_id = add_obj(b"")  # placeholder, updated below

        for idx, cmds in enumerate(self.pages, start=1):
            footer = f"BT /F1 8 Tf {self.margin_x} 28 Td (AgenticPM - Complete PPL Report, Sources & Code | Page {idx} of {len(self.pages)}) Tj ET"
            stream_data = ("\n".join(cmds + [footer])).encode("latin-1", "replace")
            content_obj = (
                f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
                + stream_data
                + b"\nendstream"
            )
            content_id = add_obj(content_obj)
            page_obj = (
                f"<< /Type /Page /Parent {pages_placeholder_id} 0 R "
                f"/MediaBox [0 0 {self.page_width} {self.page_height}] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R /F3 {font_mono_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
            page_ids.append(add_obj(page_obj))

        kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[pages_placeholder_id - 1] = (
            f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>"
        ).encode("ascii")

        catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_placeholder_id} 0 R >>".encode("ascii"))

        out = bytearray(b"%PDF-1.4\n")
        offsets: List[int] = [0]
        for obj_id, obj_bytes in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{obj_id} 0 obj\n".encode("ascii"))
            out.extend(obj_bytes)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        out.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
                "ascii"
            )
        )
        return bytes(out)


def build_ppl_pdf(bundle: dict) -> bytes:
    p = bundle["project"]
    m = bundle["metrics"]
    guide = bundle.get("ppl_guide", {})
    tasks = bundle["tasks"]
    team = bundle["team"]

    pdf = SimplePDFBuilder()
    pdf.add_title(f"{p['name']} -- PPL Project Report & Viva Guide")
    pdf.add_paragraph(
        f"Domain: {p['domain']} | Tech Stack: {p['tech_stack']} | Status: {p['status']} (Sprint Day {p['current_day']})"
    )
    pdf.add_paragraph(
        f"Completion: {m['completion_pct']}% ({m['done_points']}/{m['total_points']} Story Points) | "
        f"SPI: {p['spi']:.2f} | Risk Score: {p['risk_score']}/100 | Critical Path: {m['critical_path_days']} days"
    )

    pdf.add_heading("1. Abstract")
    pdf.add_paragraph(guide.get("abstract", p["description"]))

    pdf.add_heading("2. Problem Statement")
    pdf.add_paragraph(guide.get("problem_statement", ""))

    pdf.add_heading("3. Core Objectives")
    for obj in guide.get("objectives", []):
        pdf.add_bullet(obj)

    pdf.add_heading("4. Multi-Agent Architecture & Mathematical Model")
    pdf.add_bullet("ReqAgent: Parses SRS prompt & tech stack into domain, epics, and feature modules.")
    pdf.add_bullet("PlannerAgent: Runs Kahn's Topological Sort + CPM Forward/Backward passes (ES, EF, LS, LF, Slack).")
    pdf.add_bullet("AllocatorAgent: Balances story points across team roles using affinity + min-utilization heuristic.")
    pdf.add_bullet("MonitorAgent: Evaluates Earned Value (EV = Done + 0.35*InProgress), SPI = EV/PV, and Risk Score.")
    pdf.add_bullet("ReplanAgent: Mitigates blocked tasks, rebalances load, fast-tracks critical tasks, and re-runs CPM.")

    pdf.add_heading("5. Team Allocation")
    for mem in team:
        pdf.add_bullet(f"{mem['name']} ({mem['role']}): {mem['assigned_points']}/{mem['capacity_points']} story points")

    pdf.add_heading("6. Work Breakdown Structure (WBS) & Critical Path")
    for t in tasks:
        crit_label = "CRITICAL" if t["is_critical"] else f"Slack {t['slack']}d"
        pdf.add_bullet(
            f"{t['code']} | {t['title']} | {t['story_points']} pts | D{t['es']}-D{t['ef']} | {crit_label} | {t['assignee_name']} | {t['status']}"
        )

    pdf.add_heading("7. Step-by-Step PPL Demo & Presentation Guide")
    for item in guide.get("presentation_guide", []):
        pdf.add_subheading(item["step"])
        pdf.add_paragraph(item["detail"], indent=8)

    pdf.add_heading("8. Project-Specific Viva Voce Questions & Model Answers")
    for qa in guide.get("viva_qa", []):
        pdf.add_subheading(qa["question"])
        pdf.add_paragraph(qa["answer"], indent=8)

    return pdf.build_bytes()


SOURCES_AND_REFERENCES = [
    ("Critical Path Method (CPM)", "Kelley, J. E., & Walker, M. R. (1959). Critical-path planning and scheduling. Forward/Backward pass for ES, EF, LS, LF, and Total Slack."),
    ("Kahn's Topological Sort", "Kahn, A. B. (1962). Topological sorting of large networks (CACM). Used by PlannerAgent to order DAG task dependencies safely."),
    ("Earned Value Management (EVM)", "PMI PMBOK Guide Standard: Planned Value (PV), Earned Value (EV), and Schedule Performance Index (SPI = EV / PV) for slippage detection."),
    ("ReAct Agent Pattern", "Yao et al. (2022/2023). Synergizing Reasoning and Acting in Language/Agent Models. Used for Thought -> Action -> Observation audit logs."),
    ("OODA Closed-Loop Control", "Observe-Orient-Decide-Act feedback loop connecting MonitorAgent risk detection to ReplanAgent autonomous DAG re-optimization."),
    ("Python 3.12 Standard Library", "http.server.ThreadingHTTPServer, sqlite3, json, urllib.parse, textwrap, mimetypes, datetime (zero external pip dependencies)."),
    ("SQLite 3 Relational Database", "Embedded ACID database storing projects, team_members, tasks, agent_logs, risk_alerts, and burndown_points."),
    ("Frontend Web & SVG Standards", "HTML5, CSS3 (Grid, Flexbox, @media print), Vanilla ES6 JavaScript (fetch & Blob downloads), and inline SVG charts (Burndown, Gantt, Architecture)."),
    ("PDF 1.4 Specification", "Custom pure-Python PDF generator (backend/pdf_export.py) using standard Type1 fonts (Helvetica, Helvetica-Bold, Courier)."),
]

SOURCE_FILES_ORDER = [
    "backend/__init__.py",
    "backend/database.py",
    "backend/agents.py",
    "backend/ppl_report.py",
    "backend/pdf_export.py",
    "backend/server.py",
    "frontend/index.html",
    "frontend/styles.css",
    "frontend/app.js",
    "run.bat",
    "Procfile",
    "render.yaml",
    "requirements.txt",
    "README.md",
]


def build_complete_project_pdf(bundle: dict, base_dir: str) -> bytes:
    p = bundle["project"]
    m = bundle["metrics"]
    guide = bundle.get("ppl_guide", {})
    tasks = bundle["tasks"]
    team = bundle["team"]

    pdf = SimplePDFBuilder()
    pdf.add_title("AgenticPM: Agentic AI-Based Framework for Autonomous Software Project Planning & Progress Monitoring")
    pdf.add_paragraph(
        f"Complete PPL Documentation, Sources/References, Viva Guide & Full Source Code | Reference Project: {p['name']}"
    )
    pdf.add_paragraph(
        f"Domain: {p['domain']} | Tech Stack: {p['tech_stack']} | Completion: {m['completion_pct']}% | "
        f"SPI: {p['spi']:.2f} | Risk Score: {p['risk_score']}/100 | Critical Path: {m['critical_path_days']} days"
    )

    pdf.add_heading("1. Abstract")
    pdf.add_paragraph(guide.get("abstract", p["description"]))

    pdf.add_heading("2. Problem Statement & Objectives")
    pdf.add_paragraph(guide.get("problem_statement", ""))
    for obj in guide.get("objectives", []):
        pdf.add_bullet(obj)

    pdf.add_heading("3. Sources, Algorithms & Technologies Used")
    for title, desc in SOURCES_AND_REFERENCES:
        pdf.add_subheading(title)
        pdf.add_paragraph(desc, indent=8)

    pdf.add_heading("4. Multi-Agent Architecture & Mathematical Model")
    pdf.add_bullet("ReqAgent: Parses SRS prompt & tech stack into domain, epics, and feature modules.")
    pdf.add_bullet("PlannerAgent: Runs Kahn's Topological Sort + CPM Forward/Backward passes (ES, EF, LS, LF, Slack).")
    pdf.add_bullet("AllocatorAgent: Balances story points across team roles using affinity + min-utilization heuristic.")
    pdf.add_bullet("MonitorAgent: Evaluates Earned Value (EV = Done + 0.35*InProgress), SPI = EV/PV, and Risk Score.")
    pdf.add_bullet("ReplanAgent: Mitigates blocked tasks, rebalances load, fast-tracks critical tasks, and re-runs CPM.")

    pdf.add_heading("5. Team Allocation & WBS Critical Path Summary")
    for mem in team:
        pdf.add_bullet(f"{mem['name']} ({mem['role']}): {mem['assigned_points']}/{mem['capacity_points']} story points")
    for t in tasks:
        crit_label = "CRITICAL" if t["is_critical"] else f"Slack {t['slack']}d"
        pdf.add_bullet(
            f"{t['code']} | {t['title']} | {t['story_points']} pts | D{t['es']}-D{t['ef']} | {crit_label} | {t['assignee_name']} | {t['status']}"
        )

    pdf.add_heading("6. Step-by-Step PPL Demo & Execution Guide")
    pdf.add_bullet("Run command: python -u -m backend.server (or double-click run.bat) inside agentic-project-planner/")
    pdf.add_bullet("Open http://127.0.0.1:8060 in Chrome or any modern browser.")
    for item in guide.get("presentation_guide", []):
        pdf.add_subheading(item["step"])
        pdf.add_paragraph(item["detail"], indent=8)

    pdf.add_heading("7. Viva Voce Questions & Model Answers")
    for qa in guide.get("viva_qa", []):
        pdf.add_subheading(qa["question"])
        pdf.add_paragraph(qa["answer"], indent=8)

    pdf._new_page()
    pdf.add_title("Appendix: Complete Project Source Code")
    pdf.add_paragraph("All backend, frontend, launcher, and deployment source files included below.")
    for rel_path in SOURCE_FILES_ORDER:
        full_path = os.path.join(base_dir, rel_path)
        if os.path.isfile(full_path):
            with open(full_path, "r", encoding="utf-8") as f:
                pdf.add_code_file(rel_path, f.read())

    return pdf.build_bytes()
