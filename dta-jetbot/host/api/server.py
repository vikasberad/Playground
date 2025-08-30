from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from host.api.schemas import EventModel, ReportRequest
from host.api.storage import init_db, insert_event, list_events, list_sessions


app = FastAPI(title="DTA Host API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


@app.get("/")
def root() -> Dict[str, Any]:
    return {"status": "ok"}


@app.post("/ingest_event")
def ingest_event(ev: EventModel) -> Dict[str, Any]:
    insert_event(ev.model_dump())
    return {"ok": True}


@app.get("/sessions")
def sessions() -> List[Dict[str, Any]]:
    return list_sessions()


def render_stub_report_html(session_id: str, trainee_name: str, events: List[Dict[str, Any]]) -> str:
    html = [
        f"<h1>DTA Report - {trainee_name}</h1>",
        f"<p>Session: {session_id}</p>",
        "<h2>Summary</h2>",
        f"<p>Events ingested: {len(events)}</p>",
        "<h2>Event Timeline</h2>",
        "<ul>",
    ]
    for e in events:
        html.append(
            f"<li>{e.get('t', 0):.2f}s - {e.get('type','')} - {e.get('metrics',{})}</li>"
        )
    html.append("</ul>")
    html = "\n".join(html)
    return f"<!doctype html><html><head><meta charset='utf-8'><title>DTA Report</title></head><body>{html}</body></html>"


@app.post("/report")
def report(req: ReportRequest) -> Dict[str, Any]:
    session_id = req.session_id
    events = list_events(session_id)
    if not events:
        raise HTTPException(status_code=404, detail="No events for session")
    html = render_stub_report_html(session_id, req.trainee_name, events)
    reports_dir = Path(os.getcwd()) / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    html_path = reports_dir / f"{session_id}.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    # Stub PDF path
    pdf_path = reports_dir / f"{session_id}.pdf"
    with open(pdf_path, "wb") as f:
        f.write(b"%PDF-1.4\n% Stub PDF. Use WeasyPrint/ReportLab in future.\n")
    return {"html": str(html_path), "pdf": str(pdf_path)}


# Minimal dashboard scaffold (static HTML)
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard() -> str:
    sessions_data = list_sessions()
    rows = []
    for s in sessions_data:
        sid = s.get("session_id")
        rows.append(
            f"<tr><td>{sid}</td><td>{s.get('started_at','')}</td><td><form method='post' action='/report' onsubmit=\"event.preventDefault(); fetch('/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:'{sid}', trainee_name:'Trainee'})}).then(r=>r.json()).then(d=>alert('Report: '+d.pdf));\">"
            f"<button type='submit'>Generate Report</button></form></td></tr>"
        )
    html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8" />
      <title>DTA Dashboard</title>
      <style>body{{font-family:sans-serif; max-width:1000px; margin:20px auto}} table,td,th{{border:1px solid #ccc; border-collapse:collapse; padding:6px 10px}} </style>
    </head>
    <body>
      <h1>DTA Dashboard</h1>
      <table>
        <thead><tr><th>Session</th><th>Started</th><th>Actions</th></tr></thead>
        <tbody>
        {''.join(rows)}
        </tbody>
      </table>
    </body>
    </html>
    """
    return html

