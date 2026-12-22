"""Usage: python scripts/load_data.py bookings.csv seats.csv"""
import os, sys, httpx, pandas as pd
from dotenv import load_dotenv
load_dotenv()
key = os.environ["SUPABASE_SECRET_KEY"]
head = {"apikey": key, "Prefer": "resolution=ignore-duplicates"}  # never overwrites decremented seats
if not key.startswith("sb_"): head["Authorization"] = f"Bearer {key}"
for table, path in (("bookings", sys.argv[1]), ("flights", sys.argv[2])):
    d = pd.read_csv(path)
    if table == "flights":
        d = d.dropna()  # drops the truncated WN1154 row
        d[["open_seats_total", "open_seats_adjacent_max"]] = d[["open_seats_total", "open_seats_adjacent_max"]].astype(int)
    rows = d.astype(object).where(d.notna(), None).to_dict("records")
    httpx.post(f"{os.environ['SUPABASE_URL']}/rest/v1/{table}", headers=head, json=rows, timeout=60).raise_for_status()
    print(table, len(rows))
