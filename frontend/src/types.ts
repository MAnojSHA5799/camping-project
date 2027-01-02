export interface OutsourceContact {
  name: string;
  role: string;
  linkedin_url: string;
  email: string;
  other_details: string;
}

export interface AffiliateDetail {
  has_program: boolean;
  registration_url: string;
  publisher_url: string;
  network_name: string;
  commission_model: string;
  payment_terms: string;
  eligible_countries: string;
  indian_publishers_eligible: string;
  traffic_approval_requirements: string;
  partnership_contact: string;
}

export interface AdCampaignEvidence {
  brand_name: string;
  platform: string;
  status: string;
  creative_headline: string;
  landing_page_url: string;
  start_date: string;
  target_country: string;
  evidence_url: string;
  checked_date: string;
}

export interface AdExpenditureDetail {
  has_disclosed_spend: boolean;
  amount: string;
  period: string;
  currency: string;
  scope: "Recruitment-specific" | "Company-wide" | "Not publicly disclosed";
  source_url: string;
  notes: string;
}

export interface PartnerRankingDetail {
  overall_score: number;
  accessibility: string;
  potential_revenue: string;
  indian_traffic_relevance: string;
  audience_match: string;
  integration_feasibility: string;
  third_party_evidence: string;
  outreach_proposal: string;
}

export interface CompanyResearchRow {
  company: string;
  type: string;
  evidence_status: "Verified" | "Partially Verified" | "Unverified";
  what_i_found: string;
  proof_source_urls: string[];
  live_ads_check: string;
  affiliate_publisher_program: string;
  ad_spend_budget: string;
  partnership_opportunity: string;
  priority: "High" | "Medium" | "Low";
  outsource_contacts: OutsourceContact[];
  client_status?: string;
  campaign_proof_label?: string;
  campaign_proof_url?: string;
  marketing_contact?: string;
  contact_role?: string;
  contact_linkedin_url?: string;
  contact_check?: "Strong" | "Verify role" | "Not found";
  segment?: string;
  published_email?: string;
  website?: string;
  client_notes?: string;
  affiliate_details?: AffiliateDetail | null;
  ad_campaigns: AdCampaignEvidence[];
  ad_expenditure?: AdExpenditureDetail | null;
  partner_ranking?: PartnerRankingDetail | null;
  researched_at: string;
  error?: string | null;
}

export interface CampaignCalendarRow {
  month: string;
  main_company: string;
  campaign: string;
  host: string;
  starts: string;
  last_entry_date: string;
  ends: string;
  date_status: "Confirmed" | "Estimated" | "Unverified";
  campaign_link_label: string;
  campaign_link_url: string;
  write_to_first_name: string;
  write_to_first_org: string;
  first_contact: string;
  first_contact_confidence: "green" | "yellow" | "orange" | "none";
  how_sure: string;
  host_handler_name: string;
  host_handler_role: string;
  host_contact: string;
  host_decision_maker_name: string;
  host_decision_maker_role: string;
  host_decision_maker_email: string;
  main_company_contact: string;
  main_company_dm_name: string;
  main_company_dm_role: string;
  main_company_dm_email: string;
  fit_for_creators: "High" | "Medium" | "Low";
  pitch_from: string;
  campaign_type: string;
  who_it_is_for: string;
  country: string;
  city: string;
  notes: string;
  what_changed: string;
  page_checked_on: string;
  error?: string | null;
}

export interface ResearchSession {
  session_id: string;
  created_at: string;
  status: "idle" | "running" | "completed" | "failed";
  total_companies: number;
  completed_companies: number;
  current_company?: string | null;
  error?: string | null;
  results: CompanyResearchRow[];
}

export interface SessionSummary {
  session_id: string;
  created_at: string;
  status: string;
  total_companies: number;
  completed_companies: number;
  current_company?: string | null;
}

