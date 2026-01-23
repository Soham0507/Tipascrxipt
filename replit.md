# Healthcare Analytics Portal

## Overview
A comprehensive Streamlit-based healthcare analytics portal that allows users to upload Transaction History Report Excel files and instantly generates dashboards for Utilization, Compliance, and Member Behavior, along with exportable member lists and AI-powered insights.

## Tech Stack
- **Frontend**: Streamlit (Python)
- **Data Processing**: Pandas, DuckDB (in-memory)
- **Visualization**: Plotly
- **AI Insights**: Rule-based (always), OpenAI GPT-4o-mini (optional, if OPENAI_API_KEY set)

## Project Structure
```
├── app.py                 # Main Streamlit application
├── src/
│   ├── __init__.py       # Package init
│   ├── ingest.py         # Excel parsing, header detection, data cleaning
│   ├── metrics.py        # All derived fields and DuckDB aggregations
│   ├── charts.py         # Plotly chart generation
│   └── insights.py       # Rule-based and LLM insight generation
├── .streamlit/
│   └── config.toml       # Streamlit server configuration
└── pyproject.toml        # Python dependencies
```

## Features

### Data Ingestion
- Automatic header row detection (searches for "Transaction Date" and "Transaction Status")
- SSN hashing for privacy (never displays full SSN)
- Derived fields: member_key, txn_month, age_band, status_group, category, timing_bucket
- Configurable category mapping (Food, OTC, Lifestyle, Housing, Utilities)
- Data quality metrics panel

### Dashboards
1. **Utilization**: MoM utilization rate by Division, avg approved amount, zero-user cohort, high-friction members
2. **Compliance**: Spend mix by category, top merchants (approved/denied), denial reasons and trends
3. **Member Behavior**: Transaction trends over time, timing of spend, Food vs OTC by age band

### AI Insights
- Rule-based bullet insights (always available)
- Executive narrative via OpenAI (requires OPENAI_API_KEY environment variable)

### Privacy/Compliance
- SSN and bank account fields removed from exports
- Provider Address hidden by default (configurable toggle)
- Member keys derived from SSN are hashed

## Running the Application
```bash
streamlit run app.py --server.port 5000
```

## Environment Variables
- `OPENAI_API_KEY` (optional): Enables AI-generated executive narratives

## Branding
The application uses custom branding inspired by Tip a ScRxipt:
- **Primary Color**: #32CD32 (lime green)
- **Accent Color**: #B9C2CF
- **Font**: Work Sans
- **Background**: White (#FFFFFF) with light gray secondary (#F8F9FA)
- **Style**: Green gradient headers, green buttons, green accent borders

## Recent Changes
- 2026-01-23: Updated UI branding to match Tip a ScRxipt style
  - Added Work Sans font throughout the application
  - Updated color scheme with lime green (#32CD32) primary color
  - Green gradient header banner
  - Styled buttons, tabs, and charts with brand colors
  - Updated Plotly charts to use consistent green color palette

- 2026-01-14: Initial implementation of healthcare analytics portal
  - Complete data ingestion with automatic header detection
  - DuckDB-powered metrics computation
  - Three dashboard tabs (Utilization, Compliance, Member Behavior)
  - AI Insights with rule-based and optional LLM narratives
  - Export functionality for cleaned data and member cohorts
