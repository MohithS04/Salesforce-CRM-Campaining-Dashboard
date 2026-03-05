# 📊 Salesforce CRM Campaign Segmentation Dashboard

<div align="center">

**A data pipeline and analytics application for university advancement teams**

Consolidates 18,000 constituent records from multiple sources, applies intelligent de-duplication,
performs RFM segmentation, and delivers actionable campaign insights through an interactive Streamlit dashboard.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.29-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![Plotly](https://img.shields.io/badge/Plotly-5.18-3F4F75?logo=plotly&logoColor=white)](https://plotly.com)

</div>

---

## 🎯 Project Overview

This project was built for a **university advancement digital engagement team** managing 18,000 contact records across disconnected data sources. The core challenges addressed:

- **Data Fragmentation** — Constituent data scattered across Salesforce, Google Sheets, and an internal alumni API with no unified view
- **Duplicate Records** — Cross-source duplicates leading to redundant outreach and inflated metrics
- **No Segmentation Strategy** — Lack of data-driven targeting for major gift solicitation vs. broad-based email campaigns
- **Limited Visibility** — No centralized dashboard for campaign performance monitoring

### What This Project Does

1. **Generates realistic synthetic data** using Faker to simulate a real-world university CRM environment
2. **Consolidates 3 data sources** into a unified SQLite database with normalized schemas
3. **Identifies and removes duplicates** using exact email matching and FuzzyWuzzy fuzzy name matching
4. **Applies RFM (Recency, Frequency, Monetary) segmentation** to classify constituents into actionable segments
5. **Presents insights** through a 5-page interactive Streamlit dashboard with Plotly visualizations

---

## 🛠️ Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python 3.12** | Core language for pipeline and dashboard |
| **Pandas** | Data manipulation, schema normalization, aggregations |
| **Faker** | Synthetic data generation with realistic patterns |
| **FuzzyWuzzy** | Fuzzy string matching for cross-source deduplication |
| **python-Levenshtein** | Optimized string distance calculations |
| **SQLite** | Lightweight relational storage for processed data |
| **Streamlit** | Interactive web dashboard framework |
| **Plotly** | Rich, interactive data visualizations (3D scatter, heatmaps, treemaps) |
| **NumPy** | Numerical operations and scoring |

---

## 🚀 Quick Start

```bash
# Clone the repository
git clone <repo-url>
cd "Salesforce CRM Campaign Dashboard"

# Install dependencies
pip install -r requirements.txt

# Step 1: Generate synthetic data (18,000 records → data/inputs/)
python -m etl.generator

# Step 2: Run ETL pipeline (consolidate, deduplicate, store to SQLite)
python -m etl.pipeline

# Step 3: Launch the dashboard
streamlit run campaign_dashboard/dashboard/app.py
```

The dashboard will be available at `http://localhost:8501`

---

## 📁 Repository Structure

```
Salesforce CRM Campaign Dashboard/
│
├── data/
│   ├── inputs/                            # Source CSV files (generated)
│   │   ├── salesforce_contacts.csv              10,000 records
│   │   ├── google_sheets_prospects.csv           5,000 records
│   │   └── internal_api_alumni.csv               3,000 records
│   └── campaign_dashboard.db             # SQLite database (pipeline output)
│
├── etl/                                   # Extract-Transform-Load pipeline
│   ├── __init__.py
│   ├── generator.py                       # Faker-based synthetic data generation
│   ├── pipeline.py                        # Source loading, consolidation, SQLite storage
│   └── deduplication.py                   # Cross-source duplicate detection & resolution
│
├── campaign_dashboard/                    # Dashboard application
│   ├── database/
│   │   ├── __init__.py
│   │   └── db_manager.py                  # SQLite query layer & data access
│   ├── segmentation/
│   │   ├── __init__.py
│   │   └── rfm.py                         # RFM scoring engine & segment classification
│   └── dashboard/
│       ├── __init__.py
│       └── app.py                         # Streamlit app — 5-page dashboard
│
├── requirements.txt                       # Python dependencies
└── README.md
```

---

## 📊 Data Pipeline

### Stage 1: Synthetic Data Generation (`etl/generator.py`)

Generates three source files simulating real-world university CRM data using the Faker library:

#### File 1: `salesforce_contacts.csv` — 10,000 rows
| Field | Type | Details |
|-------|------|---------|
| `contact_id` | string | Unique: SF-00001 to SF-10000 |
| `first_name`, `last_name` | string | Realistic names via Faker |
| `email` | string | 800 emails shared with Google Sheets for dedup testing |
| `phone` | string | 10-digit US format |
| `grad_year` | int | 1970–2022 |
| `department` | string | Annual Giving, Alumni Relations, Major Gifts, Planned Giving, Corporate Partnerships |
| `gift_capacity_tier` | string | Low (50%), Mid (30%), Major (15%), Principal (5%) — weighted |
| `last_gift_date` | date/null | 40% NULL to simulate non-donors |
| `last_gift_amount` | float/null | Scaled by capacity tier |
| `total_giving` | float | Sum of simulated giving history |
| `engagement_score` | int | 0–100 |
| `preferred_channel` | string | email, phone, or mail |
| `do_not_contact` | int | 0 or 1 (5% flagged) |
| `annual_fund_eligible` | int | 0 or 1 |

#### File 2: `google_sheets_prospects.csv` — 5,000 rows
| Field | Type | Details |
|-------|------|---------|
| `prospect_id` | string | Unique: GS-00001 to GS-05000 |
| `full_name`, `email`, `phone`, `grad_year` | mixed | Same schema as File 1 |
| `interest_area` | string | Athletics, Arts, Scholarships, Research, Community |
| `last_event_attended` | string/null | Event names (12 realistic events) |
| `event_date` | date/null | 35% NULL |
| `volunteer_flag` | int | 0 or 1 |

> **Cross-source duplicates:** Exactly 800 emails match salesforce_contacts.csv emails to test the deduplication pipeline.

#### File 3: `internal_api_alumni.csv` — 3,000 rows
| Field | Type | Details |
|-------|------|---------|
| `alumni_id` | string | Unique: AL-00001 to AL-03000 |
| `full_name`, `email`, `phone`, `grad_year` | mixed | Same schema |
| `degree_type` | string | BS (30%), BA (25%), MS (20%), MBA (15%), PhD (10%) |
| `major` | string | 15 realistic university majors |
| `last_gift_date`, `last_gift_amount`, `total_giving` | mixed | Giving history |
| `engagement_score` | int | 0–100 |

---

### Stage 2: ETL Pipeline (`etl/pipeline.py`)

```
┌──────────────────┐    ┌─────────────────────┐    ┌────────────────────┐
│  Salesforce CSV   │    │  Google Sheets CSV   │    │  Internal API CSV  │
│   (10,000 rows)   │    │    (5,000 rows)      │    │   (3,000 rows)     │
└────────┬─────────┘    └──────────┬──────────┘    └─────────┬──────────┘
         │                        │                          │
         ▼                        ▼                          ▼
   ┌─────────────────────────────────────────────────────────────┐
   │              Schema Normalization & Consolidation            │
   │  • Parse full_name → first/last    • Unify column names     │
   │  • Add missing columns             • Type casting           │
   └──────────────────────────┬──────────────────────────────────┘
                              │
                              ▼ 18,000 records
   ┌──────────────────────────────────────────────────────────────┐
   │                    De-duplication Engine                      │
   │  • Exact email matching → 800 pairs found                    │
   │  • Fuzzy name matching (FuzzyWuzzy, threshold=85) → 41 pairs│
   │  • Source priority: Salesforce > Internal API > Google Sheets│
   │  • Total: 835 duplicates removed                             │
   └──────────────────────────┬───────────────────────────────────┘
                              │
                              ▼ 17,165 unique records
   ┌──────────────────────────────────────────────────────────────┐
   │                      SQLite Storage                          │
   │  Tables: contacts, contacts_deduped, duplicate_pairs,        │
   │          dedup_stats, source_summary                          │
   └──────────────────────────────────────────────────────────────┘
```

### Stage 3: De-duplication (`etl/deduplication.py`)

The deduplication engine uses a two-pass approach:

1. **Exact Email Matching** — Normalizes emails (lowercase, trim) and finds records sharing the same email across different sources
2. **Fuzzy Name Matching** — Uses FuzzyWuzzy's `token_sort_ratio` scorer with a confidence threshold of 85% to catch name variations (e.g., "Robert Smith" ↔ "Bob Smith")

**Conflict resolution:** When duplicates are found, the record from the highest-priority source is kept:
- Priority 1: Salesforce (most complete data)
- Priority 2: Internal API (has degree data)
- Priority 3: Google Sheets (prospect-level data)

---

### Stage 4: RFM Segmentation (`campaign_dashboard/segmentation/rfm.py`)

Each constituent is scored on three dimensions using **quintile-based scoring (1–5)**:

| Dimension | Metric | Score 5 (Best) | Score 1 (Worst) |
|-----------|--------|----------------|-----------------|
| **Recency** | Days since last gift | Recent donor | Long lapsed |
| **Frequency** | Engagement score (0–100) | Highly engaged | Disengaged |
| **Monetary** | Total lifetime giving | Major donor | Non/minimal donor |

#### Segment Classifications

The 125 possible RFM score combinations are mapped to **11 actionable segments**:

| Segment | RFM Profile | Recommended Action |
|---------|-------------|-------------------|
| 🏆 **Champions** | R≥4, F≥4, M≥4 | Thank them, ask for referrals, engage as ambassadors |
| 💚 **Loyal Donors** | R≥4, F≥3, M≥4 | Upsell to major gift programs, invite to exclusive events |
| 🔵 **Potential Loyalists** | R≥3, F≥3, M≥3 | Offer stewardship, build relationship with personalized outreach |
| 🌟 **Recent Donors** | R=5, F≤3, M≤3 | Welcome series, nurture relationship, first-gift acknowledgment |
| 💜 **New Contacts** | R≥4, F≤2, M≤3 | Introduce giving opportunities, event invitations |
| 🟡 **Need Attention** | R=3, F=3, M=3 | Re-engage with targeted campaigns, survey for interests |
| 🟠 **About to Sleep** | R=3, F≤2, M≤5 | Urgent re-engagement, limited-time matching gift offers |
| 🔴 **At Risk** | R=2, F≥2, M≥2 | Personalized outreach, understand reason for disengagement |
| 🔥 **Can't Lose Them** | R=1, F≥3, M≥3 | Immediate intervention, personal call from leadership |
| ⚪ **Hibernating** | R=2, F=1, M any | Low-cost touchpoints, newsletter, social media |
| ⬛ **Lost** | R=1, F≤2, M any | Win-back campaign or archive |

---

## 🖥️ Dashboard Pages

### 🏠 Overview
- **5 KPI cards**: Total Contacts, Total Giving, Avg Engagement, Duplicates Found, Champions Count
- **Source distribution** donut chart (Salesforce 58.3%, Google Sheets 24.3%, Internal API 17.4%)
- **Gift Capacity Tier** bar chart with tier-specific colors
- **Giving Distribution** histogram
- **Engagement Score** distribution
- **Graduation Year** area chart timeline

### 🎯 RFM Segmentation
- **Segment distribution** horizontal bar chart with segment-specific colors
- **Segment breakdown** donut chart
- **RFM Score Heatmap** (Recency × Frequency) with count density
- **Segment Summary Table** with avg recency, frequency, monetary, and total giving
- **Revenue by Segment** treemap visualization
- **3D RFM Distribution** interactive scatter plot (rotatable, zoomable)

### 📈 Campaign Analytics
- **Interactive filters**: Department, Capacity Tier, RFM Segment
- **Department performance** bar chart colored by engagement score
- **Preferred Channel Mix** donut chart
- **Segment × Department Heatmap** for cross-dimensional targeting
- **Giving by Graduation Decade** dual-axis chart (giving + count)
- **Campaign targeting recommendations**: Major Gift Pool, Re-engagement Needed, Stewardship Pipeline

### 🔍 De-duplication
- **Dedup KPIs**: Records Before/After, Duplicates Found, Dedup Rate
- **Source-level summary** table
- **Match Type Distribution** (exact email vs. fuzzy name)
- **Match Confidence Distribution** histogram
- **Duplicate Pairs** browseable table (sample of 100)

### 👤 Contact Explorer
- **Search** by name or email
- **Multi-select filters**: Source, RFM Segment
- **Sortable columns**: Total Giving, Engagement Score, Recency, Name
- **Interactive data table** with progress bars for engagement scores
- **Contact Detail View**: Personal Info, Giving Profile, RFM Scores

---

## 📈 Key Metrics & Results

| Metric | Value |
|--------|-------|
| Total Records Generated | 18,000 |
| Unique Contacts (post-dedup) | 17,165 |
| Duplicates Identified | 835 |
| Exact Email Matches | 800 |
| Fuzzy Name Matches | 41 |
| De-duplication Rate | 4.64% |
| Total Lifetime Giving | $560,372,722 |
| Avg Engagement Score | 45/100 |
| Champions Segment Size | 1,285 |
| RFM Segments | 11 |

---

## 🏗️ Architecture

```
                    ┌─────────────────────────────────┐
                    │        Data Sources (CSV)        │
                    │  Salesforce · Google · Internal   │
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────▼─────────────────┐
                    │       ETL Pipeline (Python)       │
                    │  Load → Normalize → Deduplicate   │
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────▼─────────────────┐
                    │        SQLite Database            │
                    │   contacts · duplicate_pairs      │
                    │   dedup_stats · source_summary    │
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────▼─────────────────┐
                    │     RFM Segmentation Engine       │
                    │   Quintile scoring → 11 segments  │
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────▼─────────────────┐
                    │     Streamlit Dashboard (5pp)     │
                    │   Plotly charts · Dark UI theme   │
                    └─────────────────────────────────┘
```

---

## 📦 Dependencies

```
pandas==2.1.4
faker==22.0.0
fuzzywuzzy==0.18.0
python-Levenshtein==0.23.0
streamlit==1.29.0
plotly==5.18.0
numpy==1.26.2
```

---

## 📄 License

This project is for educational and portfolio demonstration purposes.

---

<div align="center">

**Built by Mohith Reddy Seelam**
*Associate Data Analyst, Digital Engagement*

</div>
