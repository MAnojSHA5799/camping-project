# GetHyrd AI Intelligence Agent

AI-powered Deep Research Agent & Dashboard for **GetHyrd (HiringStores)** using **Gemini API + Google Search Grounding**.

## Features
- **Deep Research AI Agent** (`backend/agent.py`): Researches each job portal/aggregator using live Google Search grounding for:
  - Active vs historical advertising (Meta Ads Library, Google Ads Transparency Center, LinkedIn, YouTube, TV/OTT)
  - Affiliate, publisher, CPL/CPA/CPC, and XML/API job feed programs
  - Publicly disclosed ad spend & financial reports
  - Actionable partnership strategy for GetHyrd
  - **Outsource Column (LinkedIn Contact Discovery)**: Searches LinkedIn (`site:linkedin.com/in/`) for Social Media, Digital Marketing, and Partnerships contacts at each company (Name, Role, LinkedIn URL, publicly disclosed Email, and context).
- **Interactive Web Dashboard** (`frontend/`):
  - Main Research Table (all 10 required columns + **Outsource** column)
  - Detailed Tabs: **A. Affiliate Programs**, **B. Confirmed Advertising**, **C. Disclosed Ad Spend**, **D. Top 15 Priority Partners**
  - Search, Priority/Evidence Status filters, Saved Sessions, and **CSV Export**.

## Setup
1. Copy `backend/.env.example` to `backend/.env` and add your `GEMINI_API_KEY`:
   ```bash
   cp backend/.env.example backend/.env
   ```
   *(Or paste your Gemini API key directly in the dashboard UI.)*
2. Start both Backend & Frontend:
   ```bash
   chmod +x start.sh
   ./start.sh
   ```
3. Open [http://127.0.0.1:5173](http://127.0.0.1:5173) in your browser.

