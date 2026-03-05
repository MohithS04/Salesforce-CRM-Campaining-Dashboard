"""
ETL Pipeline — Load, Transform, Consolidate, and store in SQLite.
Reads 3 source CSVs, normalizes schemas, runs deduplication, and writes to SQLite DB.
"""

import os
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime

from etl.deduplication import run_deduplication

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, "data", "inputs")
DB_PATH = os.path.join(BASE_DIR, "data", "campaign_dashboard.db")


def load_salesforce_contacts():
    """Load and normalize Salesforce contacts."""
    path = os.path.join(INPUT_DIR, "salesforce_contacts.csv")
    df = pd.read_csv(path)
    
    # Create full_name from first/last
    df["full_name"] = df["first_name"] + " " + df["last_name"]
    
    # Rename contact_id to unified_id
    df["unified_id"] = df["contact_id"]
    
    # Ensure consistent columns
    df["interest_area"] = None
    df["last_event_attended"] = None
    df["event_date"] = None
    df["volunteer_flag"] = None
    df["degree_type"] = None
    df["major"] = None
    
    return df


def load_google_sheets_prospects():
    """Load and normalize Google Sheets prospects."""
    path = os.path.join(INPUT_DIR, "google_sheets_prospects.csv")
    df = pd.read_csv(path)
    
    # Parse full_name into first/last
    name_parts = df["full_name"].str.split(" ", n=1, expand=True)
    df["first_name"] = name_parts[0]
    df["last_name"] = name_parts[1].fillna("")
    
    df["unified_id"] = df["prospect_id"]
    
    # Add missing columns
    df["department"] = None
    df["gift_capacity_tier"] = None
    df["last_gift_date"] = None
    df["last_gift_amount"] = None
    df["total_giving"] = 0.0
    df["engagement_score"] = np.random.randint(0, 60, size=len(df))
    df["preferred_channel"] = "email"
    df["do_not_contact"] = 0
    df["annual_fund_eligible"] = None
    df["degree_type"] = None
    df["major"] = None
    
    return df


def load_internal_api_alumni():
    """Load and normalize Internal API alumni records."""
    path = os.path.join(INPUT_DIR, "internal_api_alumni.csv")
    df = pd.read_csv(path)
    
    # Parse full_name into first/last
    name_parts = df["full_name"].str.split(" ", n=1, expand=True)
    df["first_name"] = name_parts[0]
    df["last_name"] = name_parts[1].fillna("")
    
    df["unified_id"] = df["alumni_id"]
    
    # Add missing columns
    df["department"] = None
    df["gift_capacity_tier"] = None
    df["do_not_contact"] = 0
    df["annual_fund_eligible"] = None
    df["interest_area"] = None
    df["last_event_attended"] = None
    df["event_date"] = None
    df["volunteer_flag"] = None
    
    return df


def consolidate_sources(sf_df, gs_df, ia_df):
    """Consolidate all sources into a single DataFrame with unified schema."""
    
    # Define unified column set
    unified_cols = [
        "unified_id", "first_name", "last_name", "full_name", "email", "phone",
        "grad_year", "source", "department", "gift_capacity_tier",
        "last_gift_date", "last_gift_amount", "total_giving",
        "engagement_score", "preferred_channel", "do_not_contact",
        "annual_fund_eligible", "interest_area", "last_event_attended",
        "event_date", "volunteer_flag", "degree_type", "major"
    ]
    
    # Ensure all DataFrames have all columns
    for df in [sf_df, gs_df, ia_df]:
        for col in unified_cols:
            if col not in df.columns:
                df[col] = None
    
    # Select only unified columns from each
    sf_unified = sf_df[unified_cols].copy()
    gs_unified = gs_df[unified_cols].copy()
    ia_unified = ia_df[unified_cols].copy()
    
    # Concatenate
    consolidated = pd.concat([sf_unified, gs_unified, ia_unified], ignore_index=True)
    
    return consolidated


def store_to_sqlite(df, dup_pairs_df, dedup_stats, db_path=DB_PATH):
    """Store processed data and metadata to SQLite."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    
    # Main contacts table
    df.to_sql("contacts", conn, if_exists="replace", index=False)
    
    # Deduplicated contacts only
    deduped = df[df["is_duplicate"] == 0].copy()
    deduped.to_sql("contacts_deduped", conn, if_exists="replace", index=False)
    
    # Duplicate pairs
    if len(dup_pairs_df) > 0:
        dup_pairs_df.to_sql("duplicate_pairs", conn, if_exists="replace", index=False)
    
    # Store dedup stats
    stats_df = pd.DataFrame([dedup_stats])
    stats_df["run_timestamp"] = datetime.now().isoformat()
    stats_df.to_sql("dedup_stats", conn, if_exists="replace", index=False)
    
    # Source summary
    source_summary = df.groupby("source").agg(
        total_records=("unified_id", "count"),
        duplicates=("is_duplicate", "sum"),
        unique_records=("is_duplicate", lambda x: (x == 0).sum())
    ).reset_index()
    source_summary.to_sql("source_summary", conn, if_exists="replace", index=False)
    
    conn.close()
    print(f"\n[SQLite] Data stored to {db_path}")
    print(f"  Tables: contacts, contacts_deduped, duplicate_pairs, dedup_stats, source_summary")


def run_pipeline():
    """Execute the full ETL pipeline."""
    print("=" * 60)
    print("  SALESFORCE CRM CAMPAIGN DASHBOARD — ETL PIPELINE")
    print("=" * 60)
    
    # Step 1: Load sources
    print("\n[Step 1/4] Loading source data...")
    sf_df = load_salesforce_contacts()
    print(f"  -> Salesforce contacts:    {len(sf_df):,} rows")
    
    gs_df = load_google_sheets_prospects()
    print(f"  -> Google Sheets prospects: {len(gs_df):,} rows")
    
    ia_df = load_internal_api_alumni()
    print(f"  -> Internal API alumni:     {len(ia_df):,} rows")
    
    # Step 2: Consolidate
    print("\n[Step 2/4] Consolidating sources into unified schema...")
    consolidated = consolidate_sources(sf_df, gs_df, ia_df)
    print(f"  -> Consolidated: {len(consolidated):,} total records")
    
    # Step 3: Deduplication
    print("\n[Step 3/4] Running deduplication...")
    deduped_df, dup_pairs, dedup_stats = run_deduplication(consolidated)
    
    # Step 4: Store to SQLite
    print("\n[Step 4/4] Storing to SQLite database...")
    store_to_sqlite(deduped_df, dup_pairs, dedup_stats)
    
    print("\n" + "=" * 60)
    print("  ETL PIPELINE COMPLETE")
    print("=" * 60)
    
    return deduped_df, dup_pairs, dedup_stats


if __name__ == "__main__":
    run_pipeline()
