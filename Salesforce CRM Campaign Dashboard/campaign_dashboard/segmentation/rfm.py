"""
RFM Segmentation Module for Campaign Dashboard.
Calculates Recency, Frequency, Monetary scores and assigns segment labels.
"""

import pandas as pd
import numpy as np
from datetime import datetime


# RFM Segment definitions based on combined RFM score
SEGMENT_LABELS = {
    (5, 5, 5): "Champions",
    (5, 5, 4): "Champions",
    (5, 4, 5): "Champions",
    (5, 4, 4): "Champions",
    (4, 5, 5): "Champions",
    (4, 5, 4): "Loyal Donors",
    (4, 4, 5): "Loyal Donors",
    (4, 4, 4): "Loyal Donors",
    (5, 3, 5): "Loyal Donors",
    (5, 3, 4): "Loyal Donors",
    (4, 3, 5): "Loyal Donors",
    (5, 5, 3): "Potential Loyalists",
    (5, 4, 3): "Potential Loyalists",
    (4, 5, 3): "Potential Loyalists",
    (5, 3, 3): "Potential Loyalists",
    (4, 4, 3): "Potential Loyalists",
    (4, 3, 4): "Potential Loyalists",
    (3, 5, 5): "Potential Loyalists",
    (3, 5, 4): "Potential Loyalists",
    (3, 4, 5): "Potential Loyalists",
    (3, 4, 4): "Potential Loyalists",
    (5, 5, 1): "Recent Donors",
    (5, 5, 2): "Recent Donors",
    (5, 4, 1): "Recent Donors",
    (5, 4, 2): "Recent Donors",
    (5, 3, 1): "Recent Donors",
    (5, 3, 2): "Recent Donors",
    (5, 2, 1): "Recent Donors",
    (5, 2, 2): "Recent Donors",
    (5, 1, 1): "New Contacts",
    (5, 1, 2): "New Contacts",
    (5, 1, 3): "New Contacts",
    (5, 2, 3): "New Contacts",
    (4, 1, 1): "New Contacts",
    (4, 1, 2): "New Contacts",
    (4, 2, 1): "New Contacts",
    (4, 2, 2): "New Contacts",
    (3, 3, 3): "Need Attention",
    (3, 3, 4): "Need Attention",
    (3, 3, 5): "Need Attention",
    (3, 2, 3): "Need Attention",
    (3, 2, 4): "Need Attention",
    (2, 3, 3): "Need Attention",
    (2, 3, 4): "Need Attention",
    (2, 4, 4): "Need Attention",
    (3, 1, 3): "About to Sleep",
    (3, 1, 4): "About to Sleep",
    (3, 1, 5): "About to Sleep",
    (3, 2, 5): "About to Sleep",
    (3, 1, 1): "About to Sleep",
    (3, 1, 2): "About to Sleep",
    (3, 2, 1): "About to Sleep",
    (3, 2, 2): "About to Sleep",
    (2, 2, 2): "At Risk",
    (2, 2, 3): "At Risk",
    (2, 2, 4): "At Risk",
    (2, 2, 5): "At Risk",
    (2, 3, 5): "At Risk",
    (2, 4, 5): "At Risk",
    (2, 5, 5): "At Risk",
    (2, 5, 4): "At Risk",
    (2, 5, 3): "At Risk",
    (2, 4, 3): "At Risk",
    (1, 3, 3): "Can't Lose Them",
    (1, 3, 4): "Can't Lose Them",
    (1, 3, 5): "Can't Lose Them",
    (1, 4, 4): "Can't Lose Them",
    (1, 4, 5): "Can't Lose Them",
    (1, 5, 4): "Can't Lose Them",
    (1, 5, 5): "Can't Lose Them",
    (1, 5, 3): "Can't Lose Them",
    (1, 4, 3): "Can't Lose Them",
    (2, 1, 1): "Hibernating",
    (2, 1, 2): "Hibernating",
    (2, 1, 3): "Hibernating",
    (2, 1, 4): "Hibernating",
    (2, 1, 5): "Hibernating",
    (1, 1, 1): "Lost",
    (1, 1, 2): "Lost",
    (1, 1, 3): "Lost",
    (1, 1, 4): "Lost",
    (1, 1, 5): "Lost",
    (1, 2, 1): "Lost",
    (1, 2, 2): "Lost",
    (1, 2, 3): "Lost",
    (1, 2, 4): "Lost",
    (1, 2, 5): "Lost",
}

# Segment color mapping for dashboard
SEGMENT_COLORS = {
    "Champions": "#2ecc71",
    "Loyal Donors": "#27ae60",
    "Potential Loyalists": "#3498db",
    "Recent Donors": "#1abc9c",
    "New Contacts": "#9b59b6",
    "Need Attention": "#f39c12",
    "About to Sleep": "#e67e22",
    "At Risk": "#e74c3c",
    "Can't Lose Them": "#c0392b",
    "Hibernating": "#95a5a6",
    "Lost": "#7f8c8d",
}


def get_segment_label(r, f, m):
    """Get segment label from RFM scores. Falls back to score-based logic."""
    key = (r, f, m)
    if key in SEGMENT_LABELS:
        return SEGMENT_LABELS[key]
    
    # Fallback logic
    avg = (r + f + m) / 3.0
    if avg >= 4.0:
        return "Champions"
    elif avg >= 3.5:
        return "Loyal Donors"
    elif avg >= 3.0:
        return "Potential Loyalists"
    elif avg >= 2.5:
        return "Need Attention"
    elif avg >= 2.0:
        return "At Risk"
    elif avg >= 1.5:
        return "Hibernating"
    else:
        return "Lost"


def calculate_rfm(df, reference_date=None):
    """
    Calculate RFM scores for all contacts.
    
    Parameters:
        df: DataFrame with columns: last_gift_date, total_giving, engagement_score
        reference_date: Date to calculate recency from (default: today)
    
    Returns:
        DataFrame with RFM scores and segment labels added
    """
    if reference_date is None:
        reference_date = datetime.now()
    
    rfm_df = df.copy()
    
    # --- Recency ---
    # Days since last gift (lower = better = higher score)
    rfm_df["last_gift_date_parsed"] = pd.to_datetime(rfm_df["last_gift_date"], errors="coerce")
    rfm_df["recency_days"] = (reference_date - rfm_df["last_gift_date_parsed"]).dt.days
    # Records with no gift date get max recency (worst)
    max_recency = rfm_df["recency_days"].max()
    rfm_df["recency_days"] = rfm_df["recency_days"].fillna(max_recency if pd.notna(max_recency) else 3000)
    
    # --- Frequency ---
    # Use engagement_score as proxy for frequency (0-100)
    rfm_df["frequency_value"] = pd.to_numeric(rfm_df["engagement_score"], errors="coerce").fillna(0)
    
    # --- Monetary ---
    # Total giving amount
    rfm_df["monetary_value"] = pd.to_numeric(rfm_df["total_giving"], errors="coerce").fillna(0)
    
    # --- Score 1-5 using quintiles ---
    # Recency: lower days = higher score (reverse)
    rfm_df["r_score"] = pd.qcut(
        rfm_df["recency_days"].rank(method="first"), q=5, labels=[5, 4, 3, 2, 1]
    ).astype(int)
    
    # Frequency: higher = better
    rfm_df["f_score"] = pd.qcut(
        rfm_df["frequency_value"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]
    ).astype(int)
    
    # Monetary: higher = better
    rfm_df["m_score"] = pd.qcut(
        rfm_df["monetary_value"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]
    ).astype(int)
    
    # Combined RFM score
    rfm_df["rfm_score"] = rfm_df["r_score"] * 100 + rfm_df["f_score"] * 10 + rfm_df["m_score"]
    
    # Segment labels
    rfm_df["rfm_segment"] = rfm_df.apply(
        lambda row: get_segment_label(row["r_score"], row["f_score"], row["m_score"]), axis=1
    )
    
    # Clean up temp columns
    rfm_df.drop(columns=["last_gift_date_parsed"], inplace=True, errors="ignore")
    
    return rfm_df


def get_segment_summary(rfm_df):
    """Get summary statistics per RFM segment."""
    summary = rfm_df.groupby("rfm_segment").agg(
        count=("unified_id", "count"),
        avg_recency=("recency_days", "mean"),
        avg_frequency=("frequency_value", "mean"),
        avg_monetary=("monetary_value", "mean"),
        avg_r_score=("r_score", "mean"),
        avg_f_score=("f_score", "mean"),
        avg_m_score=("m_score", "mean"),
        total_giving=("monetary_value", "sum")
    ).round(2).reset_index()
    
    summary = summary.sort_values("count", ascending=False)
    return summary
