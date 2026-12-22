import os, httpx

def _req(method, path, **kw):
    key = os.environ["SUPABASE_SECRET_KEY"]  # server only
    headers = {"apikey": key, **kw.pop("headers", {})}
    if not key.startswith("sb_"):            # legacy service_role JWT
        headers["Authorization"] = f"Bearer {key}"
    r = httpx.request(method, f"{os.environ['SUPABASE_URL']}/rest/v1/{path}", headers=headers, timeout=15, **kw)
    r.raise_for_status()
    return r.json() if r.content else None

def booking(booking_id):
    rows = _req("GET", "bookings", params={"booking_id": f"eq.{booking_id}"})
    return rows[0] if rows else None

def flights(origin, destination):
    return _req("GET", "flights", params={"origin_airport": f"eq.{origin}", "destination_airport": f"eq.{destination}"})

def save_suggestion(row):
    return _req("POST", "suggestions", json=row, headers={"Prefer": "return=representation"})[0]

def confirm(suggestion_id, agent, consent):
    return _req("POST", "rpc/confirm_rebooking",
                json={"p_suggestion": suggestion_id, "p_agent": agent, "p_consent": consent})
