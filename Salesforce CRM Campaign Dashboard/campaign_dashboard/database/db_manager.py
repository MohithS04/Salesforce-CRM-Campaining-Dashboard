"""
Database Manager — handles all SQLite queries for the dashboard.
"""

import os
import sqlite3
import pandas as pd

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "campaign_dashboard.db"
)


def get_connection(db_path=None):
    """Get SQLite connection."""
    path = db_path or DB_PATH
    return sqlite3.connect(path)


def load_contacts(deduplicated_only=True, db_path=None):
    """Load contacts from SQLite."""
    conn = get_connection(db_path)
    table = "contacts_deduped" if deduplicated_only else "contacts"
    df = pd.read_sql(f"SELECT * FROM {table}", conn)
    conn.close()
    return df


def load_all_contacts(db_path=None):
    """Load all contacts (including duplicates)."""
    return load_contacts(deduplicated_only=False, db_path=db_path)


def load_duplicate_pairs(db_path=None):
    """Load duplicate pair records."""
    conn = get_connection(db_path)
    try:
        df = pd.read_sql("SELECT * FROM duplicate_pairs", conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df


def load_dedup_stats(db_path=None):
    """Load deduplication statistics."""
    conn = get_connection(db_path)
    try:
        df = pd.read_sql("SELECT * FROM dedup_stats", conn)
        if len(df) > 0:
            return df.iloc[0].to_dict()
    except Exception:
        pass
    conn.close()
    return {}


def load_source_summary(db_path=None):
    """Load source-level summary statistics."""
    conn = get_connection(db_path)
    try:
        df = pd.read_sql("SELECT * FROM source_summary", conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df


def get_table_names(db_path=None):
    """Get all table names in the database."""
    conn = get_connection(db_path)
    tables = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table'", conn
    )
    conn.close()
    return tables["name"].tolist()
