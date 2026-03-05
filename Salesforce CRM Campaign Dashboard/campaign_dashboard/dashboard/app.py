"""
Salesforce CRM Campaign Segmentation Dashboard
Streamlit app for tracking targeted solicitation and broad-based email campaign performance.
Run: streamlit run campaign_dashboard/dashboard/app.py
"""

import os
import sys
import sqlite3
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from campaign_dashboard.database.db_manager import (
    load_contacts, load_all_contacts, load_duplicate_pairs,
    load_dedup_stats, load_source_summary
)
from campaign_dashboard.segmentation.rfm import (
    calculate_rfm, get_segment_summary, SEGMENT_COLORS
)

# ─── Page Config ──────────────────────────────────────────
st.set_page_config(
    page_title="Salesforce CRM Campaign Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ───────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    /* Global */
    .main .block-container {
        padding-top: 1rem;
        max-width: 1400px;
    }
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Header */
    .dashboard-header {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: white;
        box-shadow: 0 10px 40px rgba(0,0,0,0.3);
    }
    .dashboard-header h1 {
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        background: linear-gradient(90deg, #f8f9fa, #a8edea);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.5px;
    }
    .dashboard-header p {
        color: #a8a8b3;
        margin: 0.3rem 0 0 0;
        font-size: 0.95rem;
    }
    
    /* KPI Cards */
    .kpi-card {
        background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 14px;
        padding: 1.3rem 1.5rem;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        transition: transform 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 800;
        background: linear-gradient(90deg, #a8edea, #fed6e3);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0.3rem 0;
    }
    .kpi-label {
        font-size: 0.8rem;
        color: #8b8ba3;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        font-weight: 600;
    }
    .kpi-delta {
        font-size: 0.85rem;
        color: #2ecc71;
        font-weight: 500;
    }
    .kpi-delta.negative { color: #e74c3c; }
    
    /* Section Headers */
    .section-header {
        font-size: 1.3rem;
        font-weight: 700;
        color: #e8e8f0;
        margin: 1.5rem 0 0.8rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid rgba(168,237,234,0.2);
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #1a1a2e 100%);
    }
    [data-testid="stSidebar"] .block-container {
        padding-top: 2rem;
    }
    
    .sidebar-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #a8edea;
        margin-bottom: 0.5rem;
        letter-spacing: 0.5px;
    }
    
    /* Tables */
    .dataframe {
        font-size: 0.85rem;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 8px 20px;
        font-weight: 600;
    }
    
    /* Dark plotly */
    .js-plotly-plot .plotly .modebar {
        background: transparent !important;
    }
</style>
""", unsafe_allow_html=True)

# ─── Plotly Theme ─────────────────────────────────────────
PLOTLY_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color="#e8e8f0"),
    margin=dict(l=40, r=40, t=50, b=40),
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        font=dict(size=11)
    )
)

GRADIENT_COLORS = ["#a8edea", "#fed6e3", "#fcb69f", "#ffecd2", "#a18cd1", "#fbc2eb"]
VIBRANT_COLORS = ["#2ecc71", "#3498db", "#9b59b6", "#e74c3c", "#f39c12", "#1abc9c", "#e67e22", "#2c3e50"]


# ─── Cached Data ──────────────────────────────────────────
@st.cache_data(ttl=300)
def get_data():
    """Load and cache all data."""
    db_path = os.path.join(PROJECT_ROOT, "data", "campaign_dashboard.db")
    
    contacts = load_contacts(deduplicated_only=True, db_path=db_path)
    all_contacts = load_all_contacts(db_path=db_path)
    dup_pairs = load_duplicate_pairs(db_path=db_path)
    dedup_stats = load_dedup_stats(db_path=db_path)
    source_summary = load_source_summary(db_path=db_path)
    
    # Calculate RFM
    rfm_contacts = calculate_rfm(contacts)
    segment_summary = get_segment_summary(rfm_contacts)
    
    return {
        "contacts": contacts,
        "all_contacts": all_contacts,
        "rfm_contacts": rfm_contacts,
        "segment_summary": segment_summary,
        "dup_pairs": dup_pairs,
        "dedup_stats": dedup_stats,
        "source_summary": source_summary,
    }


def render_kpi(label, value, delta=None, delta_label=""):
    """Render a KPI card."""
    delta_html = ""
    if delta is not None:
        cls = "negative" if delta < 0 else ""
        delta_html = f'<div class="kpi-delta {cls}">{delta_label}</div>'
    
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)


# ─── SIDEBAR ─────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="sidebar-title">📊 CAMPAIGN DASHBOARD</div>', unsafe_allow_html=True)
        st.markdown("---")
        
        page = st.radio(
            "Navigation",
            ["🏠 Overview", "🎯 RFM Segmentation", "📈 Campaign Analytics",
             "🔍 De-duplication", "👤 Contact Explorer"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown('<div class="sidebar-title">FILTERS</div>', unsafe_allow_html=True)
        
        return page


# ─── PAGE: OVERVIEW ──────────────────────────────────────
def page_overview(data):
    contacts = data["contacts"]
    rfm = data["rfm_contacts"]
    stats = data["dedup_stats"]
    src_summary = data["source_summary"]
    
    # Header
    st.markdown("""
    <div class="dashboard-header">
        <h1>Salesforce CRM Campaign Dashboard</h1>
        <p>University Advancement Digital Engagement • 18,000 Constituent Records</p>
    </div>
    """, unsafe_allow_html=True)
    
    # KPI Row
    total_contacts = len(contacts)
    total_giving = contacts["total_giving"].astype(float).sum()
    avg_engagement = contacts["engagement_score"].astype(float).mean()
    dedup_count = stats.get("records_marked_duplicate", 0)
    
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi("Total Contacts", f"{total_contacts:,}", delta_label="After dedup")
    with k2:
        render_kpi("Total Giving", f"${total_giving:,.0f}", delta_label="Lifetime value")
    with k3:
        render_kpi("Avg Engagement", f"{avg_engagement:.0f}/100", delta_label="Engagement score")
    with k4:
        render_kpi("Duplicates Found", f"{dedup_count:,}", delta_label="Cross-source")
    with k5:
        champions = len(rfm[rfm["rfm_segment"] == "Champions"])
        render_kpi("Champions", f"{champions:,}", delta_label="Top segment")
    
    st.markdown("")
    
    # Row 2: Source Distribution & Capacity Tiers
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">📊 Records by Source</div>', unsafe_allow_html=True)
        source_counts = contacts["source"].value_counts().reset_index()
        source_counts.columns = ["Source", "Count"]
        fig = px.pie(
            source_counts, values="Count", names="Source",
            color_discrete_sequence=GRADIENT_COLORS,
            hole=0.45
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=350, showlegend=True)
        fig.update_traces(textposition='inside', textinfo='percent+label',
                         textfont_size=12, marker=dict(line=dict(color='#1a1a2e', width=2)))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">💎 Gift Capacity Tiers</div>', unsafe_allow_html=True)
        tier_data = contacts[contacts["gift_capacity_tier"].notna()]
        tier_counts = tier_data["gift_capacity_tier"].value_counts().reset_index()
        tier_counts.columns = ["Tier", "Count"]
        tier_order = ["Principal", "Major", "Mid", "Low"]
        tier_counts["Tier"] = pd.Categorical(tier_counts["Tier"], categories=tier_order, ordered=True)
        tier_counts = tier_counts.sort_values("Tier")
        
        fig = px.bar(
            tier_counts, x="Tier", y="Count",
            color="Tier",
            color_discrete_map={
                "Principal": "#a8edea", "Major": "#fed6e3",
                "Mid": "#fcb69f", "Low": "#ffecd2"
            }
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=350, showlegend=False,
                         xaxis_title="", yaxis_title="Count")
        fig.update_traces(marker_line_width=0, opacity=0.9)
        st.plotly_chart(fig, use_container_width=True)
    
    # Row 3: Giving Distribution & Engagement
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">💰 Giving Distribution</div>', unsafe_allow_html=True)
        giving_data = contacts[contacts["total_giving"].astype(float) > 0]["total_giving"].astype(float)
        fig = px.histogram(
            giving_data, nbins=50,
            color_discrete_sequence=["#a8edea"]
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=350, showlegend=False,
                         xaxis_title="Total Giving ($)", yaxis_title="Count")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">📈 Engagement Score Distribution</div>', unsafe_allow_html=True)
        fig = px.histogram(
            contacts, x="engagement_score", nbins=20,
            color_discrete_sequence=["#fed6e3"]
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=350, showlegend=False,
                         xaxis_title="Engagement Score", yaxis_title="Count")
        st.plotly_chart(fig, use_container_width=True)
    
    # Row 4: Grad Year Timeline
    st.markdown('<div class="section-header">🎓 Contacts by Graduation Year</div>', unsafe_allow_html=True)
    grad_counts = contacts["grad_year"].value_counts().sort_index().reset_index()
    grad_counts.columns = ["Year", "Count"]
    fig = px.area(
        grad_counts, x="Year", y="Count",
        color_discrete_sequence=["#a8edea"]
    )
    fig.update_layout(**PLOTLY_LAYOUT, height=300,
                     xaxis_title="Graduation Year", yaxis_title="Count")
    fig.update_traces(line=dict(width=2), fillcolor="rgba(168,237,234,0.15)")
    st.plotly_chart(fig, use_container_width=True)


# ─── PAGE: RFM SEGMENTATION ──────────────────────────────
def page_rfm(data):
    rfm = data["rfm_contacts"]
    seg_summary = data["segment_summary"]
    
    st.markdown("""
    <div class="dashboard-header">
        <h1>🎯 RFM Segmentation Analysis</h1>
        <p>Recency · Frequency · Monetary scoring for targeted campaign strategy</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Segment distribution
    col1, col2 = st.columns([3, 2])
    
    with col1:
        st.markdown('<div class="section-header">Segment Distribution</div>', unsafe_allow_html=True)
        seg_counts = rfm["rfm_segment"].value_counts().reset_index()
        seg_counts.columns = ["Segment", "Count"]
        
        colors = [SEGMENT_COLORS.get(s, "#95a5a6") for s in seg_counts["Segment"]]
        
        fig = px.bar(
            seg_counts, x="Count", y="Segment", orientation="h",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=450, showlegend=False,
                         yaxis=dict(categoryorder="total ascending"),
                         xaxis_title="Number of Contacts", yaxis_title="")
        fig.update_traces(marker_line_width=0, opacity=0.9)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">Segment Breakdown</div>', unsafe_allow_html=True)
        fig = px.pie(
            seg_counts, values="Count", names="Segment",
            color="Segment",
            color_discrete_map=SEGMENT_COLORS,
            hole=0.5
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=450)
        fig.update_traces(textposition='inside', textinfo='percent',
                         textfont_size=10, marker=dict(line=dict(color='#1a1a2e', width=1.5)))
        st.plotly_chart(fig, use_container_width=True)
    
    # RFM Heatmap
    st.markdown('<div class="section-header">📊 RFM Score Heatmap (R vs F)</div>', unsafe_allow_html=True)
    heatmap_data = rfm.groupby(["r_score", "f_score"]).agg(
        count=("unified_id", "count"),
        avg_monetary=("monetary_value", "mean")
    ).reset_index()
    
    pivot = heatmap_data.pivot(index="r_score", columns="f_score", values="count").fillna(0)
    
    fig = px.imshow(
        pivot.values,
        x=[f"F={c}" for c in pivot.columns],
        y=[f"R={r}" for r in pivot.index],
        color_continuous_scale=["#1a1a2e", "#a8edea", "#fed6e3"],
        text_auto=True,
        aspect="auto"
    )
    fig.update_layout(**PLOTLY_LAYOUT, height=400,
                     xaxis_title="Frequency Score", yaxis_title="Recency Score",
                     coloraxis_colorbar=dict(title="Count"))
    st.plotly_chart(fig, use_container_width=True)
    
    # Segment Summary Table
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">📋 Segment Summary</div>', unsafe_allow_html=True)
        display_cols = ["rfm_segment", "count", "avg_recency", "avg_frequency", "avg_monetary", "total_giving"]
        display_df = seg_summary[display_cols].copy()
        display_df.columns = ["Segment", "Count", "Avg Recency (days)", "Avg Frequency", "Avg Monetary ($)", "Total Giving ($)"]
        display_df["Total Giving ($)"] = display_df["Total Giving ($)"].apply(lambda x: f"${x:,.0f}")
        display_df["Avg Monetary ($)"] = display_df["Avg Monetary ($)"].apply(lambda x: f"${x:,.0f}")
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    with col2:
        st.markdown('<div class="section-header">💰 Revenue by Segment</div>', unsafe_allow_html=True)
        fig = px.treemap(
            seg_summary, path=["rfm_segment"], values="total_giving",
            color="total_giving",
            color_continuous_scale=["#1a1a2e", "#a8edea", "#fed6e3"]
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=400)
        fig.update_traces(textinfo="label+value+percent root",
                         textfont=dict(size=12))
        st.plotly_chart(fig, use_container_width=True)
    
    # 3D Scatter
    st.markdown('<div class="section-header">🌐 3D RFM Distribution</div>', unsafe_allow_html=True)
    sample = rfm.sample(min(2000, len(rfm)), random_state=42)
    fig = px.scatter_3d(
        sample, x="recency_days", y="frequency_value", z="monetary_value",
        color="rfm_segment",
        color_discrete_map=SEGMENT_COLORS,
        opacity=0.7,
        size_max=6
    )
    fig.update_layout(**PLOTLY_LAYOUT, height=550,
                     scene=dict(
                         xaxis_title="Recency (days)",
                         yaxis_title="Frequency (engagement)",
                         zaxis_title="Monetary ($)",
                         bgcolor="rgba(0,0,0,0)"
                     ))
    st.plotly_chart(fig, use_container_width=True)


# ─── PAGE: CAMPAIGN ANALYTICS ────────────────────────────
def page_campaign(data):
    contacts = data["rfm_contacts"]
    
    st.markdown("""
    <div class="dashboard-header">
        <h1>📈 Campaign Analytics</h1>
        <p>Channel performance, department analysis, and campaign targeting insights</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        dept_filter = st.multiselect(
            "Department", contacts["department"].dropna().unique().tolist(),
            default=contacts["department"].dropna().unique().tolist()
        )
    with col2:
        tier_filter = st.multiselect(
            "Capacity Tier", contacts["gift_capacity_tier"].dropna().unique().tolist(),
            default=contacts["gift_capacity_tier"].dropna().unique().tolist()
        )
    with col3:
        segment_filter = st.multiselect(
            "RFM Segment", contacts["rfm_segment"].unique().tolist(),
            default=contacts["rfm_segment"].unique().tolist()
        )
    
    # Apply filters
    filtered = contacts.copy()
    if dept_filter:
        filtered = filtered[filtered["department"].isin(dept_filter) | filtered["department"].isna()]
    if tier_filter:
        filtered = filtered[filtered["gift_capacity_tier"].isin(tier_filter) | filtered["gift_capacity_tier"].isna()]
    if segment_filter:
        filtered = filtered[filtered["rfm_segment"].isin(segment_filter)]
    
    # KPIs for filtered data
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi("Filtered Contacts", f"{len(filtered):,}")
    with k2:
        render_kpi("Avg Giving", f"${filtered['total_giving'].astype(float).mean():,.0f}")
    with k3:
        eligible = filtered[filtered["do_not_contact"] == 0]
        render_kpi("Contactable", f"{len(eligible):,}")
    with k4:
        render_kpi("Avg Engagement", f"{filtered['engagement_score'].astype(float).mean():.0f}")
    
    st.markdown("")
    
    # Department Analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">🏢 Department Performance</div>', unsafe_allow_html=True)
        dept_data = filtered[filtered["department"].notna()]
        dept_agg = dept_data.groupby("department").agg(
            contacts=("unified_id", "count"),
            total_giving=("total_giving", lambda x: x.astype(float).sum()),
            avg_engagement=("engagement_score", lambda x: x.astype(float).mean())
        ).reset_index()
        
        fig = px.bar(
            dept_agg, x="department", y="total_giving",
            color="avg_engagement",
            color_continuous_scale=["#1a1a2e", "#a8edea"],
            text_auto=True
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=400, showlegend=False,
                         xaxis_title="", yaxis_title="Total Giving ($)",
                         coloraxis_colorbar=dict(title="Avg Engagement"))
        fig.update_traces(texttemplate='$%{y:,.0f}', textposition='outside',
                         textfont=dict(size=10))
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">📬 Preferred Channel Mix</div>', unsafe_allow_html=True)
        channel_data = filtered[filtered["preferred_channel"].notna()]
        ch_counts = channel_data["preferred_channel"].value_counts().reset_index()
        ch_counts.columns = ["Channel", "Count"]
        
        fig = px.pie(
            ch_counts, values="Count", names="Channel",
            color_discrete_sequence=GRADIENT_COLORS,
            hole=0.45
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=400)
        fig.update_traces(textposition='inside', textinfo='percent+label',
                         textfont_size=12, marker=dict(line=dict(color='#1a1a2e', width=2)))
        st.plotly_chart(fig, use_container_width=True)
    
    # Segment by Department Heatmap
    st.markdown('<div class="section-header">🎯 Segment × Department Heatmap</div>', unsafe_allow_html=True)
    seg_dept = filtered[filtered["department"].notna()].groupby(
        ["rfm_segment", "department"]
    ).size().reset_index(name="count")
    
    pivot = seg_dept.pivot(index="rfm_segment", columns="department", values="count").fillna(0)
    
    fig = px.imshow(
        pivot.values,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        color_continuous_scale=["#1a1a2e", "#a8edea", "#fed6e3"],
        text_auto=True,
        aspect="auto"
    )
    fig.update_layout(**PLOTLY_LAYOUT, height=450,
                     xaxis_title="Department", yaxis_title="RFM Segment")
    st.plotly_chart(fig, use_container_width=True)
    
    # Giving by Grad Year and Segment
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">🎓 Giving by Graduation Decade</div>', unsafe_allow_html=True)
        filtered["decade"] = (filtered["grad_year"].astype(float) // 10 * 10).astype(int)
        decade_data = filtered.groupby("decade").agg(
            total_giving=("total_giving", lambda x: x.astype(float).sum()),
            count=("unified_id", "count")
        ).reset_index()
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(x=decade_data["decade"], y=decade_data["total_giving"],
                   name="Total Giving", marker_color="#a8edea", opacity=0.8),
            secondary_y=False
        )
        fig.add_trace(
            go.Scatter(x=decade_data["decade"], y=decade_data["count"],
                       name="Contact Count", line=dict(color="#fed6e3", width=3)),
            secondary_y=True
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=400,
                         yaxis_title="Total Giving ($)",
                         yaxis2_title="Contact Count")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">🏆 Top Segments by Giving</div>', unsafe_allow_html=True)
        seg_giving = filtered.groupby("rfm_segment").agg(
            total_giving=("total_giving", lambda x: x.astype(float).sum())
        ).reset_index().sort_values("total_giving", ascending=True)
        
        fig = px.bar(
            seg_giving, x="total_giving", y="rfm_segment", orientation="h",
            color="rfm_segment", color_discrete_map=SEGMENT_COLORS
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=400, showlegend=False,
                         xaxis_title="Total Giving ($)", yaxis_title="")
        fig.update_traces(marker_line_width=0, opacity=0.9)
        st.plotly_chart(fig, use_container_width=True)
    
    # Campaign Targeting Recommendations
    st.markdown('<div class="section-header">📋 Campaign Targeting Recommendations</div>', unsafe_allow_html=True)
    
    rec_col1, rec_col2, rec_col3 = st.columns(3)
    
    with rec_col1:
        high_val = filtered[filtered["rfm_segment"].isin(["Champions", "Loyal Donors"])]
        contactable_hv = high_val[high_val["do_not_contact"] == 0]
        st.metric("🎯 Major Gift Solicitation Pool", f"{len(contactable_hv):,}")
        st.caption("Champions + Loyal Donors, contactable")
    
    with rec_col2:
        at_risk = filtered[filtered["rfm_segment"].isin(["At Risk", "Can't Lose Them"])]
        st.metric("⚠️ Re-engagement Needed", f"{len(at_risk):,}")
        st.caption("At Risk + Can't Lose Them segments")
    
    with rec_col3:
        new = filtered[filtered["rfm_segment"].isin(["New Contacts", "Recent Donors"])]
        st.metric("🌟 Stewardship Pipeline", f"{len(new):,}")
        st.caption("New Contacts + Recent Donors")


# ─── PAGE: DEDUPLICATION ─────────────────────────────────
def page_dedup(data):
    stats = data["dedup_stats"]
    dup_pairs = data["dup_pairs"]
    all_contacts = data["all_contacts"]
    src_summary = data["source_summary"]
    
    st.markdown("""
    <div class="dashboard-header">
        <h1>🔍 De-duplication Results</h1>
        <p>Cross-source duplicate detection using exact email matching and fuzzy name matching</p>
    </div>
    """, unsafe_allow_html=True)
    
    # KPIs
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi("Records Before", f"{stats.get('total_records_before', 0):,}")
    with k2:
        render_kpi("Duplicates Found", f"{stats.get('records_marked_duplicate', 0):,}")
    with k3:
        render_kpi("Records After", f"{stats.get('records_after_dedup', 0):,}")
    with k4:
        render_kpi("Dedup Rate", f"{stats.get('dedup_rate', 0)}%")
    
    st.markdown("")
    
    # Source Summary
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">📊 Source-Level Summary</div>', unsafe_allow_html=True)
        if len(src_summary) > 0:
            st.dataframe(src_summary, use_container_width=True, hide_index=True)
        else:
            st.info("No source summary data available.")
    
    with col2:
        st.markdown('<div class="section-header">🔗 Match Type Distribution</div>', unsafe_allow_html=True)
        if len(dup_pairs) > 0:
            match_counts = dup_pairs["match_type"].value_counts().reset_index()
            match_counts.columns = ["Match Type", "Count"]
            fig = px.pie(
                match_counts, values="Count", names="Match Type",
                color_discrete_sequence=["#a8edea", "#fed6e3"],
                hole=0.45
            )
            fig.update_layout(**PLOTLY_LAYOUT, height=350)
            fig.update_traces(textposition='inside', textinfo='percent+label',
                             textfont_size=12)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No duplicate pairs found.")
    
    # Confidence Score Distribution
    if len(dup_pairs) > 0:
        st.markdown('<div class="section-header">📈 Match Confidence Distribution</div>', unsafe_allow_html=True)
        fig = px.histogram(
            dup_pairs, x="confidence_score", nbins=20,
            color="match_type",
            color_discrete_sequence=["#a8edea", "#fed6e3"],
            barmode="overlay"
        )
        fig.update_layout(**PLOTLY_LAYOUT, height=350,
                         xaxis_title="Confidence Score", yaxis_title="Count")
        st.plotly_chart(fig, use_container_width=True)
    
    # Duplicate Pairs Table
    st.markdown('<div class="section-header">📋 Duplicate Pairs (Sample)</div>', unsafe_allow_html=True)
    if len(dup_pairs) > 0:
        display_cols = [c for c in dup_pairs.columns if c != "index"]
        st.dataframe(
            dup_pairs[display_cols].head(100),
            use_container_width=True, hide_index=True
        )
    else:
        st.info("No duplicate pairs to display.")


# ─── PAGE: CONTACT EXPLORER ──────────────────────────────
def page_contacts(data):
    contacts = data["rfm_contacts"]
    
    st.markdown("""
    <div class="dashboard-header">
        <h1>👤 Contact Explorer</h1>
        <p>Search and explore individual constituent records</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Filters
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        search = st.text_input("🔍 Search by name or email", "")
    with col2:
        source_filter = st.multiselect(
            "Source", contacts["source"].unique().tolist(),
            default=contacts["source"].unique().tolist()
        )
    with col3:
        seg_filter = st.multiselect(
            "RFM Segment", contacts["rfm_segment"].unique().tolist(),
            default=contacts["rfm_segment"].unique().tolist()
        )
    with col4:
        sort_by = st.selectbox(
            "Sort by", ["total_giving", "engagement_score", "recency_days", "full_name"],
            index=0
        )
    
    # Apply filters
    filtered = contacts[contacts["source"].isin(source_filter)]
    filtered = filtered[filtered["rfm_segment"].isin(seg_filter)]
    
    if search:
        search_lower = search.lower()
        filtered = filtered[
            filtered["full_name"].str.lower().str.contains(search_lower, na=False) |
            filtered["email"].str.lower().str.contains(search_lower, na=False)
        ]
    
    ascending = sort_by == "full_name"
    filtered = filtered.sort_values(sort_by, ascending=ascending)
    
    # Stats bar
    st.markdown(f"**Showing {len(filtered):,} contacts**")
    
    # Display columns
    display_cols = [
        "unified_id", "full_name", "email", "source", "grad_year",
        "gift_capacity_tier", "total_giving", "engagement_score",
        "rfm_segment", "r_score", "f_score", "m_score",
        "preferred_channel", "do_not_contact"
    ]
    available = [c for c in display_cols if c in filtered.columns]
    
    st.dataframe(
        filtered[available].head(500),
        use_container_width=True,
        hide_index=True,
        column_config={
            "total_giving": st.column_config.NumberColumn("Total Giving", format="$%.2f"),
            "engagement_score": st.column_config.ProgressColumn("Engagement", min_value=0, max_value=100),
            "do_not_contact": st.column_config.CheckboxColumn("DNC"),
        }
    )
    
    # Contact Detail Expander
    st.markdown('<div class="section-header">📋 Contact Detail View</div>', unsafe_allow_html=True)
    
    if len(filtered) > 0:
        selected_id = st.selectbox(
            "Select a contact to view details",
            filtered["unified_id"].head(100).tolist()
        )
        
        if selected_id:
            record = filtered[filtered["unified_id"] == selected_id].iloc[0]
            
            det1, det2, det3 = st.columns(3)
            with det1:
                st.markdown("**Personal Info**")
                st.write(f"**Name:** {record.get('full_name', 'N/A')}")
                st.write(f"**Email:** {record.get('email', 'N/A')}")
                st.write(f"**Phone:** {record.get('phone', 'N/A')}")
                st.write(f"**Grad Year:** {record.get('grad_year', 'N/A')}")
                st.write(f"**Source:** {record.get('source', 'N/A')}")
            
            with det2:
                st.markdown("**Giving Profile**")
                st.write(f"**Capacity Tier:** {record.get('gift_capacity_tier', 'N/A')}")
                st.write(f"**Total Giving:** ${float(record.get('total_giving', 0)):,.2f}")
                st.write(f"**Last Gift:** {record.get('last_gift_date', 'N/A')}")
                st.write(f"**Last Amount:** ${float(record.get('last_gift_amount', 0) or 0):,.2f}")
                st.write(f"**Annual Fund Eligible:** {'Yes' if record.get('annual_fund_eligible') == 1 else 'No'}")
            
            with det3:
                st.markdown("**RFM Scores**")
                st.write(f"**Segment:** {record.get('rfm_segment', 'N/A')}")
                st.write(f"**R Score:** {record.get('r_score', 'N/A')}")
                st.write(f"**F Score:** {record.get('f_score', 'N/A')}")
                st.write(f"**M Score:** {record.get('m_score', 'N/A')}")
                st.write(f"**Engagement:** {record.get('engagement_score', 'N/A')}/100")
                st.write(f"**Channel:** {record.get('preferred_channel', 'N/A')}")


# ─── MAIN ─────────────────────────────────────────────────
def main():
    page = render_sidebar()
    
    # Check if database exists
    db_path = os.path.join(PROJECT_ROOT, "data", "campaign_dashboard.db")
    if not os.path.exists(db_path):
        st.error("⚠️ Database not found. Please run the ETL pipeline first:")
        st.code("python -m etl.generator\npython -m etl.pipeline", language="bash")
        return
    
    data = get_data()
    
    if "Overview" in page:
        page_overview(data)
    elif "RFM" in page:
        page_rfm(data)
    elif "Campaign" in page:
        page_campaign(data)
    elif "De-duplication" in page:
        page_dedup(data)
    elif "Contact" in page:
        page_contacts(data)


if __name__ == "__main__":
    main()
