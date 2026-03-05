"""
Synthetic Data Generator for Salesforce CRM Campaign Segmentation Dashboard.
Uses Faker to generate realistic constituent data from 3 sources:
- salesforce_contacts.csv (10,000 rows)
- google_sheets_prospects.csv (5,000 rows, 800 email overlaps with SF)
- internal_api_alumni.csv (3,000 rows)
"""

import os
import random
import numpy as np
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta

fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "inputs")


def generate_salesforce_contacts(n=10000):
    """Generate salesforce_contacts.csv with 10,000 rows."""
    print(f"[1/3] Generating {n} Salesforce contacts...")

    departments = [
        "Annual Giving", "Alumni Relations", "Major Gifts",
        "Planned Giving", "Corporate Partnerships"
    ]
    capacity_tiers = ["Low", "Mid", "Major", "Principal"]
    capacity_weights = [0.50, 0.30, 0.15, 0.05]
    channels = ["email", "phone", "mail"]

    records = []
    emails = []

    for i in range(1, n + 1):
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{fake.free_email_domain()}"
        emails.append(email)

        grad_year = random.randint(1970, 2022)
        tier = random.choices(capacity_tiers, weights=capacity_weights, k=1)[0]

        # last_gift_date: 40% NULL
        if random.random() < 0.40:
            last_gift_date = None
            last_gift_amount = None
        else:
            days_ago = random.randint(30, 2500)
            last_gift_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            if tier == "Principal":
                last_gift_amount = round(random.uniform(10000, 250000), 2)
            elif tier == "Major":
                last_gift_amount = round(random.uniform(1000, 50000), 2)
            elif tier == "Mid":
                last_gift_amount = round(random.uniform(100, 5000), 2)
            else:
                last_gift_amount = round(random.uniform(10, 500), 2)

        # total_giving: sum of simulated giving history
        num_gifts = random.randint(0, 20)
        if tier == "Principal":
            total_giving = round(sum(random.uniform(5000, 100000) for _ in range(num_gifts)), 2)
        elif tier == "Major":
            total_giving = round(sum(random.uniform(500, 25000) for _ in range(num_gifts)), 2)
        elif tier == "Mid":
            total_giving = round(sum(random.uniform(50, 2000) for _ in range(num_gifts)), 2)
        else:
            total_giving = round(sum(random.uniform(5, 250) for _ in range(num_gifts)), 2)

        engagement_score = random.randint(0, 100)
        do_not_contact = 1 if random.random() < 0.05 else 0
        annual_fund_eligible = random.choice([0, 1])

        records.append({
            "contact_id": f"SF-{i:05d}",
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": f"{random.randint(200,999)}{random.randint(200,999)}{random.randint(1000,9999)}",
            "grad_year": grad_year,
            "department": random.choice(departments),
            "gift_capacity_tier": tier,
            "last_gift_date": last_gift_date,
            "last_gift_amount": last_gift_amount,
            "total_giving": total_giving,
            "engagement_score": engagement_score,
            "preferred_channel": random.choice(channels),
            "do_not_contact": do_not_contact,
            "annual_fund_eligible": annual_fund_eligible,
            "source": "salesforce"
        })

    df = pd.DataFrame(records)
    return df, emails


def generate_google_sheets_prospects(sf_emails, n=5000, overlap=800):
    """Generate google_sheets_prospects.csv with 5,000 rows. 800 emails match SF contacts."""
    print(f"[2/3] Generating {n} Google Sheets prospects ({overlap} email overlaps)...")

    interest_areas = ["Athletics", "Arts", "Scholarships", "Research", "Community"]
    events = [
        "Alumni Homecoming Gala", "Spring Career Fair", "Annual Fund Kickoff",
        "Research Symposium", "Athletic Hall of Fame", "Arts Festival",
        "Community Service Day", "Scholarship Awards Night", "Leadership Summit",
        "Donor Appreciation Dinner", "Campus Open House", "Mentorship Mixer"
    ]

    # Pick 800 random emails from SF contacts for overlap
    overlap_emails = random.sample(sf_emails, overlap)

    records = []
    for i in range(1, n + 1):
        first_name = fake.first_name()
        last_name = fake.last_name()

        if i <= overlap:
            email = overlap_emails[i - 1]
        else:
            email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{fake.free_email_domain()}"

        full_name = f"{first_name} {last_name}"
        grad_year = random.randint(1970, 2022)

        # last_event_attended and event_date
        if random.random() < 0.35:
            last_event = None
            event_date = None
        else:
            last_event = random.choice(events)
            days_ago = random.randint(30, 1500)
            event_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

        records.append({
            "prospect_id": f"GS-{i:05d}",
            "full_name": full_name,
            "email": email,
            "phone": f"{random.randint(200,999)}{random.randint(200,999)}{random.randint(1000,9999)}",
            "grad_year": grad_year,
            "interest_area": random.choice(interest_areas),
            "last_event_attended": last_event,
            "event_date": event_date,
            "volunteer_flag": random.choice([0, 1]),
            "source": "google_sheets"
        })

    df = pd.DataFrame(records)
    return df


def generate_internal_api_alumni(n=3000):
    """Generate internal_api_alumni.csv with 3,000 rows."""
    print(f"[3/3] Generating {n} Internal API alumni records...")

    degree_types = ["BS", "BA", "MS", "MBA", "PhD"]
    degree_weights = [0.30, 0.25, 0.20, 0.15, 0.10]
    majors = [
        "Computer Science", "Business Administration", "Biology",
        "English Literature", "Mechanical Engineering", "Psychology",
        "Political Science", "Chemistry", "Mathematics", "Economics",
        "History", "Communications", "Nursing", "Education", "Finance"
    ]
    channels = ["email", "phone", "mail"]

    records = []
    for i in range(1, n + 1):
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{fake.free_email_domain()}"
        grad_year = random.randint(1970, 2022)

        # last_gift_date: 40% NULL
        if random.random() < 0.40:
            last_gift_date = None
            last_gift_amount = None
        else:
            days_ago = random.randint(30, 2500)
            last_gift_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            last_gift_amount = round(random.uniform(25, 10000), 2)

        num_gifts = random.randint(0, 15)
        total_giving = round(sum(random.uniform(10, 5000) for _ in range(num_gifts)), 2)
        engagement_score = random.randint(0, 100)

        records.append({
            "alumni_id": f"AL-{i:05d}",
            "full_name": f"{first_name} {last_name}",
            "email": email,
            "phone": f"{random.randint(200,999)}{random.randint(200,999)}{random.randint(1000,9999)}",
            "grad_year": grad_year,
            "degree_type": random.choices(degree_types, weights=degree_weights, k=1)[0],
            "major": random.choice(majors),
            "last_gift_date": last_gift_date,
            "last_gift_amount": last_gift_amount,
            "total_giving": total_giving,
            "engagement_score": engagement_score,
            "preferred_channel": random.choice(channels),
            "source": "internal_api"
        })

    df = pd.DataFrame(records)
    return df


def main():
    """Generate all synthetic data files."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Output directory: {OUTPUT_DIR}\n")

    # File 1: Salesforce Contacts
    sf_df, sf_emails = generate_salesforce_contacts(10000)
    sf_path = os.path.join(OUTPUT_DIR, "salesforce_contacts.csv")
    sf_df.to_csv(sf_path, index=False)
    print(f"  -> Saved {len(sf_df)} rows to {sf_path}")

    # File 2: Google Sheets Prospects
    gs_df = generate_google_sheets_prospects(sf_emails, 5000, 800)
    gs_path = os.path.join(OUTPUT_DIR, "google_sheets_prospects.csv")
    gs_df.to_csv(gs_path, index=False)
    print(f"  -> Saved {len(gs_df)} rows to {gs_path}")

    # File 3: Internal API Alumni
    ia_df = generate_internal_api_alumni(3000)
    ia_path = os.path.join(OUTPUT_DIR, "internal_api_alumni.csv")
    ia_df.to_csv(ia_path, index=False)
    print(f"  -> Saved {len(ia_df)} rows to {ia_path}")

    # Summary
    total = len(sf_df) + len(gs_df) + len(ia_df)
    print(f"\n{'='*50}")
    print(f"Total records generated: {total:,}")
    print(f"  Salesforce contacts:     {len(sf_df):,}")
    print(f"  Google Sheets prospects:  {len(gs_df):,}")
    print(f"  Internal API alumni:      {len(ia_df):,}")
    print(f"  Cross-source duplicates:  800 (SF ↔ GS)")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
