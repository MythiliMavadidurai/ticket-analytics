"""Make messy sample data, clean it with pandas and load it into SQLite."""
import random
import sqlite3

import pandas as pd

CATEGORIES = ["Network", "Email", "Hardware", "Software", "Access"]
TEAMS = ["Alpha", "Bravo", "Charlie"]
SLA_HOURS = {"High": 8, "Medium": 24, "Low": 72}


def make_raw(rows=500):
    random.seed(42)
    data = []
    start = pd.Timestamp("2026-07-01")
    for i in range(1, rows + 1):
        priority = random.choice(list(SLA_HOURS))
        category = random.choice(CATEGORIES)
        data.append({
            "ticket_id": i,
            "created": start + pd.Timedelta(days=random.randint(0, 175)),
            "category": random.choice([category, category.lower(), f" {category.upper()} "]),
            "priority": priority,
            "team": random.choice(TEAMS + [None]),
            "hours": None if random.random() < 0.1 else
                     round(random.uniform(1, SLA_HOURS[priority] * 1.4), 1),
        })
    return pd.DataFrame(data + data[:20])  # 20 duplicate rows


def clean(raw):
    df = raw.drop_duplicates(subset="ticket_id").copy()
    df["category"] = df["category"].str.strip().str.title()
    df["team"] = df["team"].fillna("Unassigned")
    df["month"] = df["created"].dt.strftime("%Y-%m")
    df["created"] = df["created"].dt.strftime("%Y-%m-%d")
    df["sla_hours"] = df["priority"].map(SLA_HOURS)
    df["state"] = "Open"  # no resolution time means still open
    done = df["hours"].notna()
    df.loc[done, "state"] = "Met SLA"
    df.loc[done & (df["hours"] > df["sla_hours"]), "state"] = "Breached"
    return df


def build():
    raw = make_raw()
    raw.to_csv("raw_tickets.csv", index=False)
    df = clean(raw)
    df.to_csv("clean_tickets.csv", index=False)
    con = sqlite3.connect("analytics.db")
    df.to_sql("tickets", con, index=False, if_exists="replace")
    con.close()
    print(f"Raw rows: {len(raw)}, clean rows: {len(df)}")


if __name__ == "__main__":
    build()
