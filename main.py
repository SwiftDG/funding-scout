"""
Funding Scout - HTTP layer.

The agent never submits anything anywhere. It reads a listing, reports what it
found with quotes, and stops. Every opportunity and every draft waits for the
founder to approve, edit or reject it before it enters the shortlist.
"""

import json
import os
import re
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import agent

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "funding_scout.db"))
FETCH_TIMEOUT = 25.0
MAX_FETCH_BYTES = 600_000

app = FastAPI(title="Funding Scout", version="1.0.0")


# --- storage ----------------------------------------------------------------

def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(db()) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS runs (
                   id TEXT PRIMARY KEY,
                   created_at TEXT NOT NULL,
                   opportunity_name TEXT,
                   source_label TEXT,
                   source_text TEXT,
                   analysis_json TEXT NOT NULL,
                   owner TEXT DEFAULT '',
                   status TEXT DEFAULT 'pending'
               )"""
        )
        # Older databases predate the owner/status columns.
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(runs)")}
        for column, ddl in (("owner", "TEXT DEFAULT ''"), ("status", "TEXT DEFAULT 'pending'")):
            if column not in existing:
                conn.execute(f"ALTER TABLE runs ADD COLUMN {column} {ddl}")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS decisions (
                   id TEXT PRIMARY KEY,
                   run_id TEXT NOT NULL,
                   decided_at TEXT NOT NULL,
                   decision TEXT NOT NULL,
                   final_pitch TEXT,
                   note TEXT,
                   FOREIGN KEY (run_id) REFERENCES runs (id)
               )"""
        )


init_db()


# --- request models ----------------------------------------------------------

class Profile(BaseModel):
    startup_name: str = ""
    sector: str = ""
    stage: str = ""
    country: str = ""
    registered: str = ""
    founder_age: str = ""
    team_size: str = ""
    traction: str = ""


class AnalyseRequest(BaseModel):
    profile: Profile
    source_name: str = ""
    source_text: str = ""
    source_url: str = ""
    owner: str = ""


class DecisionRequest(BaseModel):
    run_id: str
    decision: Literal["approved", "rejected", "needs_more_info"]
    final_pitch: str = ""
    note: str = ""


class FetchRequest(BaseModel):
    url: str = Field(min_length=4)


# --- helpers ------------------------------------------------------------------

def _strip_html(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", html)
    html = re.sub(r"(?is)<br\s*/?>", "\n", html)
    html = re.sub(r"(?is)</(p|div|li|tr|h[1-6])>", "\n", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    for entity, char in (
        ("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
        ("&quot;", '"'), ("&#39;", "'"), ("&rsquo;", "'"), ("&euro;", "EUR"),
    ):
        text = text.replace(entity, char)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --- endpoints ------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict:
    providers = agent.available_providers()
    return {
        "ok": bool(providers),
        "providers_configured": providers,
        "note": "Runtime uses free tiers only. No paid credits, no paid plan."
        if providers
        else "No API key set. Add GEMINI_API_KEY or GROQ_API_KEY.",
    }


@app.post("/api/fetch")
async def fetch_listing(req: FetchRequest) -> dict:
    """Pull the readable text of a public listing page so the founder does not
    have to copy and paste it. The text is treated as untrusted data."""
    url = req.url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        async with httpx.AsyncClient(
            timeout=FETCH_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "FundingScout/1.0 (hackathon project)"},
        ) as client:
            r = await client.get(url)
            r.raise_for_status()
            body = r.text[:MAX_FETCH_BYTES]
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"The page returned HTTP {exc.response.status_code}. Paste the listing text instead.",
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not load that page ({type(exc).__name__}). Paste the listing text instead.",
        )

    text = _strip_html(body)
    if len(text) < 200:
        raise HTTPException(
            status_code=400,
            detail="That page had almost no readable text, probably because it needs JavaScript. "
            "Open it in your browser, copy the rules, and paste them in.",
        )
    return {"url": url, "chars": len(text), "text": text}


@app.post("/api/analyse")
async def analyse(req: AnalyseRequest) -> dict:
    source_text = req.source_text.strip()
    if not source_text and req.source_url.strip():
        fetched = await fetch_listing(FetchRequest(url=req.source_url))
        source_text = fetched["text"]
    if len(source_text) < 100:
        raise HTTPException(
            status_code=400,
            detail="Paste the listing's rules, or give a URL. At least 100 characters are needed "
            "so that quotes can be checked against a real source.",
        )

    profile = req.profile.model_dump()
    if not any(str(v).strip() for v in profile.values()):
        raise HTTPException(status_code=400, detail="Fill in the startup profile first.")

    try:
        analysis = await agent.analyse_opportunity(profile, req.source_name, source_text)
    except agent.AgentError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:  # noqa: BLE001 - surface the real cause to the founder
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}")

    run_id = uuid.uuid4().hex[:12]
    with closing(db()) as conn, conn:
        conn.execute(
            "INSERT INTO runs (id, created_at, opportunity_name, source_label, source_text,"
            " analysis_json, owner, status) VALUES (?,?,?,?,?,?,?,'pending')",
            (
                run_id,
                _now(),
                analysis.get("opportunity_name") or req.source_name or "Untitled opportunity",
                req.source_url.strip() or "pasted text",
                source_text,
                json.dumps(analysis),
                req.owner.strip(),
            ),
        )

    return {
        "run_id": run_id,
        "analysis": analysis,
        "awaiting_human_review": True,
        "owner": req.owner.strip(),
        "source_chars": len(source_text),
    }


@app.post("/api/decision")
def record_decision(req: DecisionRequest) -> dict:
    """The human checkpoint. Nothing reaches the shortlist without passing here."""
    with closing(db()) as conn, conn:
        row = conn.execute("SELECT id FROM runs WHERE id = ?", (req.run_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Unknown run_id.")
        decision_id = uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO decisions (id, run_id, decided_at, decision, final_pitch, note)"
            " VALUES (?,?,?,?,?,?)",
            (decision_id, req.run_id, _now(), req.decision, req.final_pitch.strip(), req.note.strip()),
        )
        # Leaving it pending would mean it reappears in the queue forever; a
        # "needs more info" item stays pending on purpose, because it is still
        # waiting on a person.
        if req.decision in ("approved", "rejected"):
            conn.execute("UPDATE runs SET status = 'decided' WHERE id = ?", (req.run_id,))
    return {"decision_id": decision_id, "recorded": req.decision, "submitted_anywhere": False}


@app.get("/api/queue")
def queue() -> dict:
    """Opportunities that have been checked but that nobody has decided on yet.

    This is the part that addresses how opportunities are actually lost: not
    because the check is slow, but because no named person ever looked.
    """
    with closing(db()) as conn:
        rows = conn.execute(
            "SELECT id, created_at, opportunity_name, source_label, owner, analysis_json"
            " FROM runs WHERE status = 'pending' ORDER BY created_at DESC"
        ).fetchall()

    items = []
    for row in rows:
        analysis = agent.enrich_timing(json.loads(row["analysis_json"]))
        items.append(
            {
                "run_id": row["id"],
                "opportunity_name": row["opportunity_name"],
                "source_label": row["source_label"],
                "owner": row["owner"] or "",
                "checked_at": row["created_at"],
                "overall": analysis.get("overall"),
                "summary": analysis.get("summary"),
                "deadline_text": analysis.get("deadline_text"),
                "days_left": analysis.get("days_left"),
                "deadline_status": analysis.get("deadline_status"),
                "priority": analysis.get("priority", 99999),
                "blockers": analysis.get("blockers", []),
                "unconfirmed_blockers": analysis.get("unconfirmed_blockers", []),
            }
        )
    items.sort(key=lambda i: i["priority"])
    return {
        "count": len(items),
        "unowned": sum(1 for i in items if not i["owner"]),
        "closing_within_3_days": sum(1 for i in items if i["deadline_status"] == "urgent"),
        "items": items,
    }


@app.get("/api/shortlist")
def shortlist() -> dict:
    with closing(db()) as conn:
        rows = conn.execute(
            """SELECT d.decision, d.decided_at, d.final_pitch, d.note,
                      r.id AS run_id, r.opportunity_name, r.source_label, r.analysis_json
               FROM decisions d JOIN runs r ON r.id = d.run_id
               ORDER BY d.decided_at DESC"""
        ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        analysis = json.loads(row["analysis_json"])
        items.append(
            {
                "run_id": row["run_id"],
                "opportunity_name": row["opportunity_name"],
                "source_label": row["source_label"],
                "decision": row["decision"],
                "decided_at": row["decided_at"],
                "final_pitch": row["final_pitch"],
                "note": row["note"],
                "overall": analysis.get("overall"),
                "deadline_text": analysis.get("deadline_text"),
                "blockers": analysis.get("blockers", []),
            }
        )
    return {"count": len(items), "items": items}


@app.get("/api/run/{run_id}")
def get_run(run_id: str) -> dict:
    with closing(db()) as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown run_id.")
    return {
        "run_id": row["id"],
        "created_at": row["created_at"],
        "opportunity_name": row["opportunity_name"],
        "source_label": row["source_label"],
        "owner": row["owner"] or "",
        "status": row["status"],
        "analysis": agent.enrich_timing(json.loads(row["analysis_json"])),
        "source_chars": len(row["source_text"] or ""),
    }


app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
@app.head("/")
def index() -> FileResponse:
    """Uptime checkers and Render's own probe send HEAD, which a GET-only route
    answers with 405. Accepting both keeps those checks green."""
    return FileResponse(BASE_DIR / "static" / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
