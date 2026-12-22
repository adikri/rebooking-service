import os, httpx
from dotenv import load_dotenv
load_dotenv()
r = httpx.get("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"})
print("OpenRouter:", r.status_code)
r = httpx.get(f"{os.environ['SUPABASE_URL']}/rest/v1/bookings?limit=1", headers={"apikey": os.environ["SUPABASE_SECRET_KEY"]})
print("Supabase:", r.status_code)
