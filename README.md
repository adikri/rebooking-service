# Rebooking suggestion service

A FastAPI service that filters available flights for cancelled Denver storm bookings, asks an OpenRouter model to choose an option, and saves the suggestion in Supabase. Agents review seating compromises.

## Family of four

For booking `BKG-10023` (DEN → HOU), flight `WN1140` has 13 open seats and a maximum of three adjacent seats. The service proposes four seats on the same flight, with three together and one apart. The customer's note requests togetherness, so the response flags the compromise and requires agent review and customer consent.

In the live example, the API returned HTTP 200, selected `O1` and reported `picked_by: "model"`. Availability and model responses may change.

## Prompt excerpt

> Build a working FastAPI rebooking suggestion service using REBOOKING_SPEC.md and the provided source files. Prefer keeping the entire party together. If four passengers have only three adjacent seats, identify the 3+1 seating compromise.

## Review notes

I checked the Houston family example and ran the four existing rule tests. I changed the default to a free OpenRouter model and increased the response token budget after a truncated model response. A live request then returned a model selection. The service can fall back to rules when the model is unavailable.

## Run locally

1. Create a Python virtual environment and install dependencies.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create a Supabase project and run `sql/schema.sql` in its SQL Editor.
3. Copy `.env.example` to `.env` and fill in your project URL, Supabase secret key, OpenRouter key and local service key. The default model is `nvidia/nemotron-3.5-super-vl:free`. Free endpoints may be rate limited.
4. Check connections and import the two supplied CSVs. Substitute their local paths if needed.

   ```bash
   python scripts/check_keys.py
   python scripts/load_data.py "path/to/Cancelled Bookings - Denver Storm Queue.csv" "path/to/Open Seat Availability - Rebooking Window.csv"
   ```

   The loader skips incomplete rows such as WN1154. The source CSVs are not included in this repository.

5. Start the API with `uvicorn app.main:app --reload`.
6. Open http://localhost:8000/docs and execute `POST /bookings/{booking_id}/suggestion` with `BKG-10023` and the local service key.

The example environment sets `AS_OF=2026-11-17` to replay the storm. Clear it for current-date behavior.

## Tests

```bash
python -m pytest
```

The rule tests cover seating compromises, together-first selection, waiver filtering and split ranking. Live model availability is checked separately through the API.
