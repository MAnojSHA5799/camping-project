CAMPAIGN_CALENDAR_PRESET = [
    "iQOO TechQuest hackathon Reskilll",
    "WealthNest National Case Study Challenge Unstop",
    "IAMAI NMIT Bengaluru National AI Hackathon Robothon Internshala",
    "IRYS AI Olympiad Prove and Build Hack2skill",
    "Odoo India JG University Hackathon",
    "Ceptra Labs Flat Hack 605",
    "CoBuild SkillOP CodeBuild 2.0 DTU",
    "Honda Digital Innovation India SOZO T-Hub",
    "Zoho Developer Community Hackathon",
    "Krish Naik Academy AI System Design bootcamp",
]

CLIENT_FINDING_COMPANIES = [
    "Newton School",
    "Coding Ninjas",
    "Scaler",
    "Unstop",
    "Internshala",
    "Apna",
    "AlgoUniversity",
]

DEFAULT_COMPANIES = [
    "Naukri",
    "Indeed India",
    "Apna",
    "foundit",
    "Shine.com",
    "WorkIndia",
    "Hirect",
    "Adzuna",
    "LinkedIn Jobs",
    "TimesJobs",
    "Glassdoor",
    "Job Hai",
    "Instahyre",
    "Cutshort",
    "Hirist",
    "Jooble",
    "Talent.com",
    "Jobrapido",
    "QuikrJobs",
    "Freshersworld",
    "Internshala",
    "Monster India",
    "OLX Jobs",
]

DEEP_RESEARCH_PROMPT = """# Deep Research Prompt: Client Finding, Advertising, Affiliate & Partnership Intelligence for GetHyrd

Act as a Senior Market Research Analyst, Competitive Intelligence Researcher, and Performance Marketing Strategist.

I want you to conduct deep, evidence-based research on companies operating in the Indian recruitment, job portal, job app, job aggregator, and career/tech-upskilling industry.

**Business context:**
We operate GetHyrd (HiringStores), an Indian job portal. Our objective is to identify companies that:
1. Spend money on advertising, creator/influencer campaigns, Telegram/community promotions, and user acquisition.
2. Run campaigns on Meta Ads, Google Ads, YouTube, TV, LinkedIn, or creator/Telegram channels.
3. Have affiliate, publisher, referral, CPL, CPA, CPC, UTM-tagged partner links, or revenue-sharing programs.
4. Purchase traffic, job applications, registrations, or candidate/student leads from third parties or affiliate networks (e.g., Cuelinks, Admitad, Impact, Talentnet, Scoutit, Groimon, etc.).
5. Accept job feeds or partnerships from external job boards and aggregators.

## Research Rules (Mandatory)
1. Use live web research, not assumptions or general knowledge.
2. Prioritize information from 2024–2026. Historical info must include its date.
3. Every important finding must have a clickable source URL.
4. Prefer official sources over secondary sources.
5. Verify affiliate links, campaign pages, and registration pages before including them.
6. Never invent commission rates, ad budgets, emails, LinkedIn URLs, or partnership opportunities.
7. If information is unavailable, explicitly write "Not publicly disclosed" or leave email empty when not disclosed.
8. Separate confirmed facts from analysis and recommendations.

## Client Finding & Outsource Contact Discovery (Critical)
For each company, you MUST also produce clean, actionable **Client Finding** intelligence:
- **Status**: e.g. `Campaign link found` (if active/recent campaign, affiliate, or event link found), `Affiliate confirmed`, or `No link found`.
- **Campaign or proof link**: Label (`Campaign page`, `Affiliate link`, `Event page`, `Ad library / Press proof`) + the exact verified URL.
- **Marketing contact & Role**: Search LinkedIn (`site:linkedin.com/in/`) and press/company pages for the key Marketing, Growth, Brand, Social Media, or Strategic Partnerships leader at that company (include appointment/context date if found).
- **LinkedIn & Contact check**: ONLY include `contact_linkedin_url` if the exact `https://www.linkedin.com/in/...` URL appears verbatim in search results; otherwise leave it empty (the dashboard will show a "Search by name" LinkedIn link). Set `contact_check` to `Strong` if both LinkedIn/official profile and role/email are verified, `Verify role` if the person/role should be double-checked, or `Not found`.
- **Segment**: e.g. `Jobs and hiring`, `Tech and AI courses`, `Blue-collar hiring`, `Job Aggregator`.
- **Published email**: Only publicly disclosed marketing, PR, partnership, or official contact email (e.g., `help@...`, `pr@...`, `partnerships@...`); otherwise `""`.
- **Website**: Official domain (e.g., `apna.co`, `unstop.com`).
- **Notes**: Concise, high-signal BD notes — include recent campaign dates, channels (Telegram, YouTube, LinkedIn creators), affiliate network tags found in links (e.g., `talentnet`, `scoutit`, `groimon`, `Cuelinks`), offer deadlines, or alternate partnership contacts.
"""
