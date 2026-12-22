# Rebooking suggestion service
1. `pip install -r requirements.txt`
2. Create a Supabase project and run `sql/schema.sql` in its SQL editor.
3. `cp .env.example .env` and fill in the keys (Project URL, `sb_secret_...` key, OpenRouter key, any long random SERVICE_API_KEY).
4. `python scripts/check_keys.py`
5. `python scripts/load_data.py path/to/bookings.csv path/to/seats.csv`
6. `uvicorn app.main:app`
7. `curl -X POST localhost:8000/bookings/BKG-10011/suggestion -H "x-api-key: $SERVICE_API_KEY"`

## Assumptions to confirm
- `fare_paid_usd` is the total for the party. `booking_id` is the original confirmation number.
- "Before 9pm" means arrival time earlier than 21:00 local.
- Connection times are not in the data, so connecting bookings are flagged.
- After a confirm, the remaining adjacent-seat count is an estimate; refresh from the seat system.
