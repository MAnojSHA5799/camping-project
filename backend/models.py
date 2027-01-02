from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class OutsourceContact(BaseModel):
    """LinkedIn social media / marketing / partnership contact for the company."""
    name: str = Field(default="Not publicly disclosed")
    role: str = Field(default="Social Media / Marketing")
    linkedin_url: str = Field(default="")
    email: str = Field(default="Not publicly disclosed")
    other_details: str = Field(default="")


class AffiliateDetail(BaseModel):
    has_program: bool = False
    registration_url: str = "Not publicly disclosed"
    publisher_url: str = "Not publicly disclosed"
    network_name: str = "Not publicly disclosed"
    commission_model: str = "Not publicly disclosed"
    payment_terms: str = "Not publicly disclosed"
    eligible_countries: str = "Not publicly disclosed"
    indian_publishers_eligible: str = "Not verified"
    traffic_approval_requirements: str = "Not publicly disclosed"
    partnership_contact: str = "Not publicly disclosed"


class AdCampaignEvidence(BaseModel):
    brand_name: str = ""
    platform: str = ""
    status: str = "Unverified"
    creative_headline: str = ""
    landing_page_url: str = ""
    start_date: str = "Not publicly disclosed"
    target_country: str = "India"
    evidence_url: str = ""
    checked_date: str = ""


class AdExpenditureDetail(BaseModel):
    has_disclosed_spend: bool = False
    amount: str = "Not publicly disclosed"
    period: str = "Not publicly disclosed"
    currency: str = ""
    scope: Literal["Recruitment-specific", "Company-wide", "Not publicly disclosed"] = "Not publicly disclosed"
    source_url: str = ""
    notes: str = ""


class PartnerRankingDetail(BaseModel):
    overall_score: int = Field(default=0, ge=0, le=100)
    accessibility: str = "Medium"
    potential_revenue: str = "Medium"
    indian_traffic_relevance: str = "High"
    audience_match: str = ""
    integration_feasibility: str = ""
    third_party_evidence: str = ""
    outreach_proposal: str = ""


class CompanyResearchRow(BaseModel):
    company: str
    type: str = "Job Portal"
    evidence_status: Literal["Verified", "Partially Verified", "Unverified"] = "Partially Verified"
    what_i_found: str = ""
    proof_source_urls: list[str] = Field(default_factory=list)
    live_ads_check: str = ""
    affiliate_publisher_program: str = ""
    ad_spend_budget: str = "Not publicly disclosed"
    partnership_opportunity: str = ""
    priority: Literal["High", "Medium", "Low"] = "Medium"
    outsource_contacts: list[OutsourceContact] = Field(default_factory=list)

    # 11-column Client Finding Table fields
    client_status: str = "Unverified"
    campaign_proof_label: str = "Not found"
    campaign_proof_url: str = ""
    marketing_contact: str = "Not publicly disclosed"
    contact_role: str = "Not publicly disclosed"
    contact_linkedin_url: str = ""
    contact_check: Literal["Strong", "Verify role", "Not found"] = "Not found"
    segment: str = "Jobs and hiring"
    published_email: str = ""
    website: str = ""
    client_notes: str = ""

    # Structured data for Detailed Tables A, B, C, D & Top 15
    affiliate_details: Optional[AffiliateDetail] = None
    ad_campaigns: list[AdCampaignEvidence] = Field(default_factory=list)
    ad_expenditure: Optional[AdExpenditureDetail] = None
    partner_ranking: Optional[PartnerRankingDetail] = None
    researched_at: str = ""
    error: Optional[str] = None


class SingleCompanyRequest(BaseModel):
    company: str
    custom_prompt: Optional[str] = None
    provider: Literal["openai", "gemini"] = "openai"
    api_key: Optional[str] = None
    model: Optional[str] = None
    target_month: Optional[str] = None


class CampaignCalendarRow(BaseModel):
    month: str = "Jan-27"
    main_company: str
    campaign: str = ""
    host: str = "Runs it itself"
    starts: str = "Open now"
    last_entry_date: str = "Not shown"
    ends: str = "Not shown"
    date_status: Literal["Confirmed", "Estimated", "Unverified"] = "Confirmed"
    campaign_link_label: str = "Campaign page"
    campaign_link_url: str = ""
    write_to_first_name: str = "Not found"
    write_to_first_org: str = ""
    first_contact: str = "Not found"
    first_contact_confidence: Literal["green", "yellow", "orange", "none"] = "none"
    how_sure: str = "Not found"
    host_handler_name: str = "Same as main company"
    host_handler_role: str = ""
    host_contact: str = "Same as main company"
    host_decision_maker_name: str = "Same as main company"
    host_decision_maker_role: str = ""
    host_decision_maker_email: str = "Same as main company"
    main_company_contact: str = "Not found"
    main_company_dm_name: str = "Not found"
    main_company_dm_role: str = ""
    main_company_dm_email: str = "Not found"
    fit_for_creators: Literal["High", "Medium", "Low"] = "Medium"
    pitch_from: str = "Now"
    campaign_type: str = "Hackathon"
    who_it_is_for: str = "IT"
    country: str = "India"
    city: str = "Online"
    notes: str = ""
    what_changed: str = "New row"
    page_checked_on: str = ""
    error: Optional[str] = None


class ResearchRequest(BaseModel):
    companies: list[str] = Field(default_factory=list)
    discover_additional: bool = True
    custom_prompt: Optional[str] = None
    provider: Literal["openai", "gemini"] = "openai"
    api_key: Optional[str] = None
    model: Optional[str] = None


class ResearchSession(BaseModel):
    session_id: str
    created_at: str
    status: Literal["idle", "running", "completed", "failed"] = "idle"
    total_companies: int = 0
    completed_companies: int = 0
    current_company: Optional[str] = None
    error: Optional[str] = None
    results: list[CompanyResearchRow] = Field(default_factory=list)

