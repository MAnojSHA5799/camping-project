from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Literal, Optional

from google import genai
from google.genai import types
from openai import OpenAI

from models import (
    AdCampaignEvidence,
    AdExpenditureDetail,
    AffiliateDetail,
    CampaignCalendarRow,
    CompanyResearchRow,
    OutsourceContact,
    PartnerRankingDetail,
)


def _extract_json_block(text: str, repair_api_key: Optional[str] = None, repair_model: str = "gpt-4o-mini") -> dict:
    """Extract JSON object from model response text, handling markdown fences and minor syntax issues."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fence_match.group(1) if fence_match else ""
    if not candidate:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = text[start : end + 1]
    if not candidate:
        if repair_api_key:
            client = OpenAI(api_key=repair_api_key)
            fixed = client.responses.create(
                model=repair_model,
                input=f"Convert the following research findings into a single strictly valid JSON object matching the requested schema (use 'Not found' / 'Not shown' for missing fields). Return ONLY the JSON object:\n\n{text}",
                text={"format": {"type": "json_object"}},
            )
            return json.loads(fixed.output_text)
        raise ValueError("No valid JSON object found in LLM response")
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        if repair_api_key:
            client = OpenAI(api_key=repair_api_key)
            fixed = client.responses.create(
                model=repair_model,
                input=f"Fix any syntax errors in this JSON so it is strictly valid JSON. Return ONLY the valid JSON object:\n\n{candidate}",
                text={"format": {"type": "json_object"}},
            )
            return json.loads(fixed.output_text)
        raise


def _extract_gemini_grounding_urls(response) -> list[str]:
    """Pull verified source URLs from Gemini Google Search grounding metadata."""
    urls: list[str] = []
    try:
        candidates = getattr(response, "candidates", None) or []
        for cand in candidates:
            meta = getattr(cand, "grounding_metadata", None)
            if not meta:
                continue
            chunks = getattr(meta, "grounding_chunks", None) or []
            for chunk in chunks:
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None):
                    uri = web.uri
                    if uri not in urls:
                        urls.append(uri)
    except Exception:
        pass
    return urls


def _extract_openai_citation_urls(response) -> list[str]:
    """Pull verified source URLs from OpenAI Responses API url_citation annotations."""
    urls: list[str] = []
    try:
        for item in getattr(response, "output", None) or []:
            for content in getattr(item, "content", None) or []:
                for ann in getattr(content, "annotations", None) or []:
                    url = getattr(ann, "url", None)
                    if isinstance(url, str) and url.startswith("http") and url not in urls:
                        urls.append(url)
    except Exception:
        pass
    return urls


def _build_company_instruction(company: str, base_prompt: str, today_str: str) -> str:
    return f"""
{base_prompt}

TODAY'S DATE: {today_str}
TARGET COMPANY TO RESEARCH: {company}

Conduct live web search research on "{company}" (specifically its Indian operations / relevance to GetHyrd, an Indian job portal).
You MUST also search LinkedIn (`site:linkedin.com/in/` for "{company}") to find 1 to 3 real people who manage Social Media, Digital Marketing, Brand/Campaigns, Growth, or Partnerships/Affiliates at "{company}" for the `outsource_contacts` field.

STRICT RULES:
- Never invent commission rates, ad budgets, emails, LinkedIn URLs, or campaign dates.
- ONLY include a `linkedin_url` if that exact `https://www.linkedin.com/in/...` URL appeared verbatim in your web search results. NEVER guess or fabricate a LinkedIn slug/ID (e.g. never use `-12345678` or placeholder slugs). If the exact URL is not in your search results, set `"linkedin_url": ""`.
- Focus `outsource_contacts` on Social Media Managers, Digital Marketing Managers, Brand/Campaign Leads, Growth/Performance Marketing Heads, or Partnerships Managers.
- If an email is not publicly disclosed on the web, set `"email": "Not publicly disclosed"`.
- If ad spend is not publicly disclosed, set `"ad_spend_budget": "Not publicly disclosed"`.
- Distinguish confirmed active ads vs historical campaigns vs unverified.
- Return ONLY a valid JSON object matching this exact schema (no extra commentary outside JSON):

{{
  "company": "{company}",
  "type": "e.g. Job Portal / Job Aggregator / Blue-collar Job App / Professional Network",
  "evidence_status": "Verified | Partially Verified | Unverified",
  "what_i_found": "Concise evidence-backed summary of their advertising, traffic buying, and partnership posture (2024-2026).",
  "proof_source_urls": ["https://..."],
  "live_ads_check": "Checked on {today_str}: summary of Meta Ads Library, Google Ads Transparency Center, LinkedIn, YouTube findings.",
  "affiliate_publisher_program": "Summary of affiliate/publisher/CPL/CPA/CPC/XML feed programs or 'Not publicly disclosed'.",
  "ad_spend_budget": "Disclosed ad/marketing spend with period and currency, or 'Not publicly disclosed'.",
  "partnership_opportunity": "Specific actionable partnership strategy for GetHyrd (sub-publisher, XML feed, CPL, fresher/Tier-2/3 traffic, etc.).",
  "priority": "High | Medium | Low",
  "client_status": "Campaign link found | Affiliate confirmed | No link found",
  "campaign_proof_label": "Campaign page | Affiliate link | Event page | Press proof | Not found",
  "campaign_proof_url": "Exact verified URL of the campaign/affiliate/event/proof page, or empty string",
  "marketing_contact": "Full Name of primary Marketing/Growth/Partnerships contact, or 'Not publicly disclosed'",
  "contact_role": "Exact role with context/date if known (e.g. 'VP Marketing & Growth' or 'Senior Director, Marketing (appointed Feb 2024)')",
  "contact_linkedin_url": "Exact https://www.linkedin.com/in/... ONLY if found verbatim in search results, otherwise empty string",
  "contact_check": "Strong | Verify role | Not found",
  "segment": "Jobs and hiring | Tech and AI courses | Job Aggregator | Blue-collar hiring",
  "published_email": "Publicly disclosed marketing/PR/partnership/support email (e.g. help@unstop.com) or empty string",
  "website": "Official domain without https:// (e.g. unstop.com, apna.co)",
  "client_notes": "Concise actionable BD notes: campaign dates, channels (Telegram/LinkedIn/YouTube), affiliate network tags (e.g. talentnet, scoutit, groimon, Cuelinks), deadlines, and alternate contacts.",
  "outsource_contacts": [
    {{
      "name": "Full Name from LinkedIn or 'Not publicly disclosed'",
      "role": "Exact title (e.g. Social Media Manager / Head of Marketing / Partnerships)",
      "linkedin_url": "https://www.linkedin.com/in/... or empty string if not found",
      "email": "Publicly disclosed email or 'Not publicly disclosed'",
      "other_details": "Location, department, or campaign/post context found in search"
    }}
  ],
  "affiliate_details": {{
    "has_program": true,
    "registration_url": "URL or 'Not publicly disclosed'",
    "publisher_url": "URL or 'Not publicly disclosed'",
    "network_name": "e.g. Impact / Admitad / Cuelinks / Direct / Not publicly disclosed",
    "commission_model": "CPL / CPA / CPC / RevShare / Not publicly disclosed",
    "payment_terms": "Net-30 / Not publicly disclosed",
    "eligible_countries": "India / Global / Not publicly disclosed",
    "indian_publishers_eligible": "Yes / No / Not verified",
    "traffic_approval_requirements": "Requirements or 'Not publicly disclosed'",
    "partnership_contact": "Contact email/page or 'Not publicly disclosed'"
  }},
  "ad_campaigns": [
    {{
      "brand_name": "{company}",
      "platform": "Meta Ads / Google Search / YouTube / LinkedIn / TV & OTT",
      "status": "Active / Historical / Unverified",
      "creative_headline": "Campaign name or slogan",
      "landing_page_url": "https://... or ''",
      "start_date": "Date/year or 'Not publicly disclosed'",
      "target_country": "India",
      "evidence_url": "https://...",
      "checked_date": "{today_str}"
    }}
  ],
  "ad_expenditure": {{
    "has_disclosed_spend": false,
    "amount": "Amount or 'Not publicly disclosed'",
    "period": "FY24 / FY25 / Q3 FY26 / Not publicly disclosed",
    "currency": "INR / USD / ''",
    "scope": "Recruitment-specific | Company-wide | Not publicly disclosed",
    "source_url": "https://... or ''",
    "notes": "Annual report / investor presentation / press context"
  }},
  "partner_ranking": {{
    "overall_score": 75,
    "accessibility": "High | Medium | Low",
    "potential_revenue": "High | Medium | Low",
    "indian_traffic_relevance": "High | Medium | Low",
    "audience_match": "Freshers / White-collar / Blue-collar / Tech",
    "integration_feasibility": "XML Feed / API / Affiliate Link / Direct Insertion Order",
    "third_party_evidence": "Evidence of working with external publishers/aggregators",
    "outreach_proposal": "Exact 2-3 sentence tailored pitch GetHyrd should send to {company}."
  }}
}}
"""


def _run_openai_search(instruction: str, api_key: str, model: str) -> tuple[str, list[str]]:
    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        tools=[{"type": "web_search_preview"}],
        input=instruction,
    )
    raw_text = getattr(response, "output_text", "") or ""
    urls = _extract_openai_citation_urls(response)
    return raw_text, urls


def _run_gemini_search(instruction: str, api_key: str, model: str) -> tuple[str, list[str]]:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=instruction,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.2,
        ),
    )
    raw_text = response.text or ""
    urls = _extract_gemini_grounding_urls(response)
    return raw_text, urls


def resolve_provider_credentials(
    provider: Literal["openai", "gemini"],
    api_key: Optional[str],
    model_name: Optional[str],
) -> tuple[str, str]:
    if provider == "openai":
        key = (api_key or os.getenv("OPENAI_API_KEY", "")).strip()
        if not key or key == "your_openai_api_key_here":
            raise ValueError("OPENAI_API_KEY is not configured.")
        model = model_name or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return key, model

    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if not key or key == "your_gemini_api_key_here":
        raise ValueError("GEMINI_API_KEY is not configured.")
    model = model_name or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return key, model


def _find_marketing_contact_fallback(
    company: str,
    provider: Literal["openai", "gemini"],
    api_key: str,
    model: str,
) -> dict:
    """Dedicated search for Marketing/Growth/Social Media/Partnership lead on LinkedIn."""
    prompt = f"""
Search the web and LinkedIn (`site:linkedin.com/in/`) specifically for the current Marketing, Growth, Brand, Social Media, or Partnerships leader at "{company}" (India).
Examples of target roles: VP Marketing, Head of Marketing, Senior Director Marketing, Marketing Manager, Growth Lead, Head of Strategic Partnerships, Social Media Manager.

Return ONLY valid JSON:
{{
  "marketing_contact": "Full Name or 'Not publicly disclosed'",
  "contact_role": "Exact role/title (with date/context if found) or 'Not publicly disclosed'",
  "contact_linkedin_url": "Exact https://www.linkedin.com/in/... URL ONLY if it appeared verbatim in search results, else ''",
  "contact_check": "Strong | Verify role | Not found",
  "published_email": "Publicly disclosed marketing/PR/partnership email or ''"
}}
"""
    try:
        if provider == "openai":
            raw, _ = _run_openai_search(prompt, api_key, model)
            return _extract_json_block(raw, repair_api_key=api_key, repair_model=model)
        else:
            raw, _ = _run_gemini_search(prompt, api_key, model)
            return _extract_json_block(raw)
    except Exception:
        return {}


def research_single_company(
    company: str,
    base_prompt: str,
    provider: Literal["openai", "gemini"] = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
) -> CompanyResearchRow:
    """Run live web-search-grounded research for a single company using OpenAI or Gemini."""
    resolved_key, model = resolve_provider_credentials(provider, api_key, model_name)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    instruction = _build_company_instruction(company, base_prompt, today_str)

    if provider == "openai":
        raw_text, citation_urls = _run_openai_search(instruction, resolved_key, model)
        data = _extract_json_block(raw_text, repair_api_key=resolved_key, repair_model=model)
    else:
        raw_text, citation_urls = _run_gemini_search(instruction, resolved_key, model)
        data = _extract_json_block(raw_text)
    existing_urls = data.get("proof_source_urls") or []
    merged_urls = list(
        dict.fromkeys([u for u in existing_urls if isinstance(u, str) and u.startswith("http")] + citation_urls)
    )
    data["proof_source_urls"] = merged_urls[:12]
    data["researched_at"] = datetime.now(timezone.utc).isoformat()

    outsource = []
    for c in (data.get("outsource_contacts") or []):
        contact = OutsourceContact(**c)
        if re.search(r"(123456|example|placeholder|xxxx)", contact.linkedin_url, re.IGNORECASE):
            contact.linkedin_url = ""
        outsource.append(contact)

    contact_linkedin = str(data.get("contact_linkedin_url") or "").strip()
    if re.search(r"(123456|example|placeholder|xxxx)", contact_linkedin, re.IGNORECASE):
        contact_linkedin = ""
    if not contact_linkedin and outsource and outsource[0].linkedin_url:
        contact_linkedin = outsource[0].linkedin_url

    marketing_contact = str(data.get("marketing_contact") or "").strip()
    if not marketing_contact and outsource:
        marketing_contact = outsource[0].name
    if not marketing_contact:
        marketing_contact = "Not publicly disclosed"

    contact_role = str(data.get("contact_role") or "").strip()
    if not contact_role and outsource:
        contact_role = outsource[0].role
    if not contact_role:
        contact_role = "Not publicly disclosed"

    published_email = str(data.get("published_email") or "").strip()
    if published_email.lower() in ("not publicly disclosed", "none", "n/a"):
        published_email = ""
    if not published_email and outsource and outsource[0].email.lower() not in ("not publicly disclosed", "none", "n/a", ""):
        published_email = outsource[0].email

    if marketing_contact.lower() in ("not publicly disclosed", "none", "n/a", ""):
        fb = _find_marketing_contact_fallback(company, provider, resolved_key, model)
        fb_name = str(fb.get("marketing_contact") or "").strip()
        if fb_name and fb_name.lower() not in ("not publicly disclosed", "none", "n/a"):
            marketing_contact = fb_name
            contact_role = str(fb.get("contact_role") or contact_role).strip() or contact_role
            fb_li = str(fb.get("contact_linkedin_url") or "").strip()
            if fb_li and not re.search(r"(123456|example|placeholder|xxxx)", fb_li, re.IGNORECASE):
                contact_linkedin = fb_li
            if not published_email and fb.get("published_email"):
                published_email = str(fb["published_email"]).strip()
            if fb.get("contact_check") in ("Strong", "Verify role", "Not found"):
                data["contact_check"] = fb["contact_check"]
            if not outsource:
                outsource.append(
                    OutsourceContact(
                        name=marketing_contact,
                        role=contact_role,
                        linkedin_url=contact_linkedin,
                        email=published_email or "Not publicly disclosed",
                        other_details="Found via dedicated LinkedIn/leadership search",
                    )
                )

    raw_check = str(data.get("contact_check") or "Verify role").strip()
    contact_check = raw_check if raw_check in ("Strong", "Verify role", "Not found") else "Verify role"

    aff = AffiliateDetail(**data["affiliate_details"]) if data.get("affiliate_details") else None
    camps = [AdCampaignEvidence(**c) for c in (data.get("ad_campaigns") or [])]
    exp = AdExpenditureDetail(**data["ad_expenditure"]) if data.get("ad_expenditure") else None
    rank = PartnerRankingDetail(**data["partner_ranking"]) if data.get("partner_ranking") else None

    return CompanyResearchRow(
        company=data.get("company", company),
        type=data.get("type", "Job Portal"),
        evidence_status=data.get("evidence_status", "Partially Verified"),
        what_i_found=data.get("what_i_found", ""),
        proof_source_urls=data["proof_source_urls"],
        live_ads_check=data.get("live_ads_check", ""),
        affiliate_publisher_program=data.get("affiliate_publisher_program", "Not publicly disclosed"),
        ad_spend_budget=data.get("ad_spend_budget", "Not publicly disclosed"),
        partnership_opportunity=data.get("partnership_opportunity", ""),
        priority=data.get("priority", "Medium"),
        outsource_contacts=outsource,
        client_status=str(data.get("client_status") or ("Campaign link found" if data.get("campaign_proof_url") else "Unverified")),
        campaign_proof_label=str(data.get("campaign_proof_label") or ("Campaign page" if data.get("campaign_proof_url") else "Not found")),
        campaign_proof_url=str(data.get("campaign_proof_url") or (merged_urls[0] if merged_urls else "")),
        marketing_contact=marketing_contact,
        contact_role=contact_role,
        contact_linkedin_url=contact_linkedin,
        contact_check=contact_check,  # type: ignore[arg-type]
        segment=str(data.get("segment") or data.get("type") or "Jobs and hiring"),
        published_email=published_email,
        website=str(data.get("website") or "").replace("https://", "").replace("http://", "").strip("/"),
        client_notes=str(data.get("client_notes") or data.get("what_i_found") or ""),
        affiliate_details=aff,
        ad_campaigns=camps,
        ad_expenditure=exp,
        partner_ranking=rank,
        researched_at=data["researched_at"],
    )


def research_campaign_calendar_item(
    query: str,
    target_month: str = "Jan-27",
    provider: Literal["openai", "gemini"] = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
) -> CampaignCalendarRow:
    """Research an Indian hackathon/competition/bootcamp/hiring campaign into the 28-column Campaign Calendar schema."""
    resolved_key, model = resolve_provider_credentials(provider, api_key, model_name)
    today_ddmmyy = datetime.now(timezone.utc).strftime("%d-%b-%y")

    instruction = f"""
You are a Senior Partnership & Creator Campaign Intelligence Researcher for GetHyrd (India).
TODAY'S DATE: {today_ddmmyy}
TARGET MONTH: {target_month}
CAMPAIGN / COMPANY QUERY: {query}

Conduct live web search on "{query}" (focusing on India, active/upcoming hackathons, competitions, bootcamps, or hiring campaigns around {target_month}).
You MUST separate:
1. **Main company (owner)**: The brand sponsoring or owning the campaign (e.g., iQOO, WealthNest, Odoo India, Zoho, Honda Digital Innovation India).
2. **Host (runs it)**: The platform/agency running operations (e.g., Reskilll, Unstop, Internshala, Hack2skill, T-Hub). If the main company runs it directly without an external host, set `"host": "Runs it itself"`, and set `host_handler_name`, `host_contact`, `host_decision_maker_name`, `host_decision_maker_email` to `"Same as main company"`.

EMAIL / PHONE CONFIDENCE COLOR RULE (CRITICAL):
- `"green"`: Email/phone explicitly printed on the official campaign/company/host page.
- `"yellow"`: Likely / verified team or role email from official domain or credible source.
- `"orange"`: Educated pattern guess (must be clearly marked as likely/guess in `how_sure`).
- `"none"`: If no email/phone is found (set `first_contact` to `"Not found"`).

Return ONLY a valid JSON object matching this exact schema:
{{
  "month": "{target_month}",
  "main_company": "Owner brand name",
  "campaign": "Exact campaign / hackathon / competition name",
  "host": "Reskilll | Unstop | Internshala | Hack2skill | T-Hub | Runs it itself | ...",
  "starts": "DD-MMM-YY or 'Open now'",
  "last_entry_date": "DD-MMM-YY or 'Before ...' or 'Not shown'",
  "ends": "DD-MMM-YY or 'Not shown'",
  "date_status": "Confirmed | Estimated | Unverified",
  "campaign_link_label": "Campaign page | Listing page | Event page",
  "campaign_link_url": "Exact verified URL of the campaign/listing page",
  "write_to_first_name": "Best first person(s) to email (e.g. 'Arpit Khandelwal and Sameera') or 'Not found'",
  "write_to_first_org": "Their org/role (e.g. 'Reskilll (host)' or 'Odoo India')",
  "first_contact": "Best email(s) or phone, or 'Not found'",
  "first_contact_confidence": "green | yellow | orange | none",
  "how_sure": "Named on the page | Right team, check | Shown running it | Team inbox | Not found",
  "host_handler_name": "Person who handles ops at Host, or 'Same as main company'",
  "host_handler_role": "Their role/context (e.g. 'Client Engagement; runs brand campaigns') or ''",
  "host_contact": "Host handler email/phone, or 'Same as main company'",
  "host_decision_maker_name": "Host decision maker (CEO/VP/Director), or 'Same as main company'",
  "host_decision_maker_role": "Their title or ''",
  "host_decision_maker_email": "Host DM email, or 'Same as main company'",
  "main_company_contact": "Main company email/phone, or 'Not found'",
  "main_company_dm_name": "Main company decision maker name, or 'Not found'",
  "main_company_dm_role": "Their title/role or ''",
  "main_company_dm_email": "Main company DM email, or 'Not found'",
  "fit_for_creators": "High | Medium | Low",
  "pitch_from": "Now | Date/timeframe",
  "campaign_type": "Hackathon | Competition | Bootcamp | Hiring Challenge | Job Drive",
  "who_it_is_for": "IT | Both | Non-IT",
  "country": "India",
  "city": "e.g. 'Online' or 'Bengaluru' or 'Pune, Hyderabad, Delhi'",
  "notes": "Actionable BD notes: deadlines, prize pool, team size, multi-event deal opportunity, barter vs budget, creator fit, and who runs ops vs sign-ups.",
  "what_changed": "New row",
  "page_checked_on": "{today_ddmmyy}"
}}
"""

    if provider == "openai":
        raw_text, citation_urls = _run_openai_search(instruction, resolved_key, model)
        data = _extract_json_block(raw_text, repair_api_key=resolved_key, repair_model=model)
    else:
        raw_text, citation_urls = _run_gemini_search(instruction, resolved_key, model)
        data = _extract_json_block(raw_text)

    if not data.get("campaign_link_url") and citation_urls:
        data["campaign_link_url"] = citation_urls[0]

    conf = str(data.get("first_contact_confidence") or "none").lower()
    if conf not in ("green", "yellow", "orange", "none"):
        conf = "yellow" if data.get("first_contact") not in (None, "", "Not found") else "none"
    data["first_contact_confidence"] = conf

    fit = str(data.get("fit_for_creators") or "Medium")
    if fit not in ("High", "Medium", "Low"):
        fit = "Medium"
    data["fit_for_creators"] = fit

    dstat = str(data.get("date_status") or "Confirmed")
    if dstat not in ("Confirmed", "Estimated", "Unverified"):
        dstat = "Confirmed"
    data["date_status"] = dstat
    data["page_checked_on"] = today_ddmmyy

    if not data.get("main_company"):
        data["main_company"] = str(data.get("company") or query.split()[0])
    if not data.get("campaign"):
        ev = data.get("event")
        if isinstance(ev, dict):
            data["campaign"] = str(ev.get("name") or query)
        elif isinstance(ev, str):
            data["campaign"] = ev
        else:
            data["campaign"] = query

    valid_fields = set(CampaignCalendarRow.model_fields.keys())
    clean_data = {k: v for k, v in data.items() if k in valid_fields and v is not None}
    return CampaignCalendarRow(**clean_data)


def discover_additional_competitors(
    existing_companies: list[str],
    provider: Literal["openai", "gemini"] = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    limit: int = 7,
) -> list[str]:
    """Discover additional Indian & international recruitment/aggregator companies."""
    try:
        resolved_key, model = resolve_provider_credentials(provider, api_key, model_name)
    except ValueError:
        return []

    prompt = f"""
Search the web for additional Indian and international job portals, job aggregators, blue-collar hiring apps, and recruitment affiliate platforms that operate in or accept traffic from India, NOT already in this list:
{", ".join(existing_companies)}

Examples of categories: programmatic job ad platforms, global aggregators (like Appcast, ZipRecruiter, Careerjet, Jora, WhatJobs, Gigajob, PlacementIndia, WisdomJobs, Snaphunt, Wellfound, etc.) — verify which ones are active in 2024-2026.

Return ONLY a JSON object: {{"additional_companies": ["Company 1", "Company 2", ...]}} with at most {limit} companies.
"""
    try:
        if provider == "openai":
            raw_text, _ = _run_openai_search(prompt, resolved_key, model)
        else:
            raw_text, _ = _run_gemini_search(prompt, resolved_key, model)
        data = _extract_json_block(raw_text)
        found = data.get("additional_companies") or []
        existing_lower = {c.lower() for c in existing_companies}
        return [c for c in found if isinstance(c, str) and c.lower() not in existing_lower][:limit]
    except Exception:
        return []
