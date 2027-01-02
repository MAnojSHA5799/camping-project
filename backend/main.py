from __future__ import annotations

import csv
import io
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from agent import (
    discover_additional_competitors,
    research_campaign_calendar_item,
    research_single_company,
    resolve_provider_credentials,
)
from models import (
    CampaignCalendarRow,
    CompanyResearchRow,
    ResearchRequest,
    ResearchSession,
    SingleCompanyRequest,
)
from prompts import (
    CAMPAIGN_CALENDAR_PRESET,
    CLIENT_FINDING_COMPANIES,
    DEEP_RESEARCH_PROMPT,
    DEFAULT_COMPANIES,
)
from storage import delete_session, get_session, load_all_sessions, save_session

load_dotenv(Path(__file__).parent / ".env")

app = FastAPI(title="GetHyrd AI Research Agent", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_research_job(
    session_id: str,
    companies: list[str],
    discover_additional: bool,
    prompt_text: str,
    provider: str,
    api_key: str | None,
    model_name: str | None,
) -> None:
    session = get_session(session_id)
    if not session:
        return

    try:
        target_list = list(dict.fromkeys([c.strip() for c in companies if c.strip()]))
        if discover_additional:
            session.current_company = "Discovering additional competitors..."
            save_session(session)
            extra = discover_additional_competitors(
                target_list,
                provider=provider,  # type: ignore[arg-type]
                api_key=api_key,
                model_name=model_name,
            )
            target_list.extend(extra)

        session.total_companies = len(target_list)
        session.status = "running"
        save_session(session)

        for idx, company in enumerate(target_list):
            session.current_company = company
            save_session(session)
            try:
                row = research_single_company(
                    company=company,
                    base_prompt=prompt_text,
                    provider=provider,  # type: ignore[arg-type]
                    api_key=api_key,
                    model_name=model_name,
                )
            except Exception as exc:
                row = CompanyResearchRow(
                    company=company,
                    evidence_status="Unverified",
                    what_i_found=f"Research failed: {exc}",
                    priority="Low",
                    researched_at=datetime.now(timezone.utc).isoformat(),
                    error=str(exc),
                )

            session.results.append(row)
            session.completed_companies = idx + 1
            save_session(session)

        session.current_company = None
        session.status = "completed"
        save_session(session)
    except Exception as exc:
        session.status = "failed"
        session.error = str(exc)
        session.current_company = None
        save_session(session)


@app.get("/api/health")
def health() -> dict:
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    return {
        "status": "ok",
        "serverless": bool(os.getenv("VERCEL")),
        "default_provider": os.getenv("LLM_PROVIDER", "openai"),
        "openai_key_configured": bool(openai_key and openai_key != "your_openai_api_key_here"),
        "gemini_key_configured": bool(gemini_key and gemini_key != "your_gemini_api_key_here"),
        "default_openai_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "default_gemini_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    }


@app.get("/api/defaults")
def get_defaults() -> dict:
    return {
        "companies": DEFAULT_COMPANIES,
        "client_finding_companies": CLIENT_FINDING_COMPANIES,
        "campaign_calendar_preset": CAMPAIGN_CALENDAR_PRESET,
        "prompt": DEEP_RESEARCH_PROMPT,
    }


@app.get("/api/sessions")
def list_sessions() -> list[dict]:
    sessions = load_all_sessions()
    ordered = sorted(sessions.values(), key=lambda s: s.created_at, reverse=True)
    return [
        {
            "session_id": s.session_id,
            "created_at": s.created_at,
            "status": s.status,
            "total_companies": s.total_companies,
            "completed_companies": s.completed_companies,
            "current_company": s.current_company,
        }
        for s in ordered
    ]


@app.get("/api/sessions/{session_id}")
def read_session(session_id: str) -> ResearchSession:
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.delete("/api/sessions/{session_id}")
def remove_session(session_id: str) -> dict:
    if not delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"deleted": True}


@app.post("/api/research/campaign-calendar")
def research_campaign_calendar_sync(req: SingleCompanyRequest) -> CampaignCalendarRow:
    try:
        resolved_key, resolved_model = resolve_provider_credentials(req.provider, req.api_key, req.model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        return research_campaign_calendar_item(
            query=req.company.strip(),
            target_month=req.target_month or "Jan-27",
            provider=req.provider,
            api_key=resolved_key,
            model_name=resolved_model,
        )
    except Exception as exc:
        return CampaignCalendarRow(
            month=req.target_month or "Jan-27",
            main_company=req.company.strip(),
            campaign="Research failed",
            date_status="Unverified",
            notes=f"Research failed: {exc}",
            error=str(exc),
        )


@app.post("/api/research/company")
def research_company_sync(req: SingleCompanyRequest) -> CompanyResearchRow:
    try:
        resolved_key, resolved_model = resolve_provider_credentials(req.provider, req.api_key, req.model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    prompt_text = req.custom_prompt or DEEP_RESEARCH_PROMPT
    try:
        return research_single_company(
            company=req.company.strip(),
            base_prompt=prompt_text,
            provider=req.provider,
            api_key=resolved_key,
            model_name=resolved_model,
        )
    except Exception as exc:
        return CompanyResearchRow(
            company=req.company.strip(),
            evidence_status="Unverified",
            what_i_found=f"Research failed: {exc}",
            priority="Low",
            researched_at=datetime.now(timezone.utc).isoformat(),
            error=str(exc),
        )


@app.post("/api/research/start")
def start_research(req: ResearchRequest) -> ResearchSession:
    try:
        resolved_key, resolved_model = resolve_provider_credentials(req.provider, req.api_key, req.model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    companies = req.companies or DEFAULT_COMPANIES
    prompt_text = req.custom_prompt or DEEP_RESEARCH_PROMPT
    session_id = str(uuid.uuid4())[:8]

    session = ResearchSession(
        session_id=session_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        status="running",
        total_companies=len(companies),
        completed_companies=0,
        current_company=companies[0] if companies else None,
        results=[],
    )
    save_session(session)

    thread = Thread(
        target=_run_research_job,
        args=(
            session_id,
            companies,
            req.discover_additional,
            prompt_text,
            req.provider,
            resolved_key,
            resolved_model,
        ),
        daemon=True,
    )
    thread.start()
    return session


@app.get("/api/sessions/{session_id}/export/client-finding-csv")
def export_client_finding_csv(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company",
        "Status",
        "Campaign or proof link",
        "Campaign Proof URL",
        "Marketing contact",
        "Role",
        "LinkedIn",
        "Contact check",
        "Segment",
        "Published email",
        "Website",
        "Notes",
    ])

    for r in session.results:
        linkedin_cell = (
            r.contact_linkedin_url
            if r.contact_linkedin_url
            else f"https://www.linkedin.com/search/results/people/?keywords={r.marketing_contact} {r.company}".replace(" ", "%20")
        )
        writer.writerow([
            r.company,
            r.client_status,
            r.campaign_proof_label,
            r.campaign_proof_url,
            r.marketing_contact,
            r.contact_role,
            linkedin_cell,
            r.contact_check,
            r.segment,
            r.published_email,
            r.website,
            r.client_notes,
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=gethyrd-client-finding-{session_id}.csv"},
    )


@app.get("/api/sessions/{session_id}/export/csv")
def export_csv(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Company",
        "Type",
        "Evidence Status",
        "What I Found",
        "Proof / Source URLs",
        "Live Ads Check",
        "Affiliate / Publisher Program",
        "Ad Spend / Budget",
        "Partnership Opportunity for GetHyrd",
        "Priority",
        "Outsource (LinkedIn Social Media / Marketing Contacts)",
    ])

    for r in session.results:
        outsource_str = " | ".join(
            f"{c.name} ({c.role}) - Email: {c.email} - LinkedIn: {c.linkedin_url or 'N/A'} - {c.other_details}"
            for c in r.outsource_contacts
        ) or "Not publicly disclosed"
        writer.writerow([
            r.company,
            r.type,
            r.evidence_status,
            r.what_i_found,
            ", ".join(r.proof_source_urls),
            r.live_ads_check,
            r.affiliate_publisher_program,
            r.ad_spend_budget,
            r.partnership_opportunity,
            r.priority,
            outsource_str,
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=gethyrd-research-{session_id}.csv"},
    )
