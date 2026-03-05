"""
De-duplication module using FuzzyWuzzy for cross-source record matching.
Identifies and merges duplicate contacts across Salesforce, Google Sheets, and Internal API.
"""

import pandas as pd
from fuzzywuzzy import fuzz
from fuzzywuzzy import process


def normalize_email(email):
    """Normalize email for comparison."""
    if pd.isna(email) or email is None:
        return ""
    return str(email).strip().lower()


def normalize_name(name):
    """Normalize name for comparison."""
    if pd.isna(name) or name is None:
        return ""
    return str(name).strip().lower()


def find_email_duplicates(df, email_col="email"):
    """Find exact email duplicates across sources."""
    df["_norm_email"] = df[email_col].apply(normalize_email)
    
    # Group by normalized email — any group with >1 record is a duplicate
    dup_groups = df[df["_norm_email"] != ""].groupby("_norm_email").filter(
        lambda x: len(x) > 1
    )
    
    duplicate_pairs = []
    grouped = dup_groups.groupby("_norm_email")
    
    for email, group in grouped:
        ids = group["unified_id"].tolist()
        sources = group["source"].tolist()
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                duplicate_pairs.append({
                    "record_1_id": ids[i],
                    "record_1_source": sources[i],
                    "record_2_id": ids[j],
                    "record_2_source": sources[j],
                    "match_type": "exact_email",
                    "match_email": email,
                    "confidence_score": 100
                })
    
    df.drop(columns=["_norm_email"], inplace=True)
    return pd.DataFrame(duplicate_pairs)


def find_fuzzy_name_duplicates(df, name_col="full_name", threshold=85):
    """Find fuzzy name matches across different sources."""
    df["_norm_name"] = df[name_col].apply(normalize_name)
    
    # Only compare across different sources for efficiency
    sources = df["source"].unique()
    fuzzy_pairs = []
    
    if len(sources) < 2:
        df.drop(columns=["_norm_name"], inplace=True)
        return pd.DataFrame(fuzzy_pairs)
    
    # Compare source pairs
    for i in range(len(sources)):
        for j in range(i + 1, len(sources)):
            src1_df = df[df["source"] == sources[i]].copy()
            src2_df = df[df["source"] == sources[j]].copy()
            
            # Sample for performance (fuzzy matching is O(n*m))
            if len(src1_df) > 500:
                src1_df = src1_df.sample(n=500, random_state=42)
            if len(src2_df) > 500:
                src2_df = src2_df.sample(n=500, random_state=42)
            
            src2_names = src2_df["_norm_name"].tolist()
            src2_ids = src2_df["unified_id"].tolist()
            
            # Build a dict for index lookup
            name_to_idx = {name: i for i, name in enumerate(src2_names)}
            
            for _, row in src1_df.iterrows():
                if not row["_norm_name"]:
                    continue
                matches = process.extract(
                    row["_norm_name"], src2_names,
                    scorer=fuzz.token_sort_ratio,
                    limit=3
                )
                for match_result in matches:
                    match_name = match_result[0]
                    score = match_result[1]
                    # Get index from name lookup
                    match_idx = name_to_idx.get(match_name, None)
                    if match_idx is not None and score >= threshold and score < 100:
                        fuzzy_pairs.append({
                            "record_1_id": row["unified_id"],
                            "record_1_source": sources[i],
                            "record_2_id": src2_ids[match_idx],
                            "record_2_source": sources[j],
                            "match_type": "fuzzy_name",
                            "match_name_1": row["_norm_name"],
                            "match_name_2": match_name,
                            "confidence_score": score
                        })
    
    df.drop(columns=["_norm_name"], inplace=True)
    return pd.DataFrame(fuzzy_pairs)


def merge_duplicate_records(df, dup_pairs_df):
    """
    Mark duplicate records — keep the one from the highest-priority source.
    Priority: salesforce > internal_api > google_sheets
    """
    source_priority = {"salesforce": 1, "internal_api": 2, "google_sheets": 3}
    
    # Build a set of IDs to mark as duplicate
    ids_to_mark = set()
    
    for _, pair in dup_pairs_df.iterrows():
        src1_priority = source_priority.get(pair["record_1_source"], 99)
        src2_priority = source_priority.get(pair["record_2_source"], 99)
        
        # Mark the lower-priority (higher number) source as duplicate
        if src1_priority <= src2_priority:
            ids_to_mark.add(pair["record_2_id"])
        else:
            ids_to_mark.add(pair["record_1_id"])
    
    df["is_duplicate"] = df["unified_id"].isin(ids_to_mark).astype(int)
    
    return df


def run_deduplication(df):
    """
    Run the full deduplication pipeline.
    Returns: (deduplicated_df, duplicate_pairs_df, stats_dict)
    """
    print("\n[Deduplication] Starting cross-source deduplication...")
    
    # Step 1: Exact email matching
    print("  -> Finding exact email duplicates...")
    email_dups = find_email_duplicates(df)
    print(f"     Found {len(email_dups)} exact email duplicate pairs")
    
    # Step 2: Fuzzy name matching
    print("  -> Finding fuzzy name duplicates (threshold=85)...")
    fuzzy_dups = find_fuzzy_name_duplicates(df, threshold=85)
    print(f"     Found {len(fuzzy_dups)} fuzzy name duplicate pairs")
    
    # Combine duplicate pairs
    all_dups = pd.concat([email_dups, fuzzy_dups], ignore_index=True)
    
    # Step 3: Merge/mark duplicates
    print("  -> Marking duplicate records...")
    df = merge_duplicate_records(df, all_dups)
    
    total_dups = df["is_duplicate"].sum()
    deduped_df = df[df["is_duplicate"] == 0].copy()
    
    stats = {
        "total_records_before": len(df),
        "exact_email_pairs": len(email_dups),
        "fuzzy_name_pairs": len(fuzzy_dups),
        "total_duplicate_pairs": len(all_dups),
        "records_marked_duplicate": int(total_dups),
        "records_after_dedup": len(deduped_df),
        "dedup_rate": round(total_dups / len(df) * 100, 2) if len(df) > 0 else 0
    }
    
    print(f"  -> Deduplication complete: {stats['records_marked_duplicate']} duplicates found")
    print(f"     Records before: {stats['total_records_before']:,}")
    print(f"     Records after:  {stats['records_after_dedup']:,}")
    print(f"     Dedup rate:     {stats['dedup_rate']}%")
    
    return df, all_dups, stats
