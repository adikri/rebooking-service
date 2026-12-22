import os, secrets
from datetime import date
import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
from . import db, rules, picker

load_dotenv()
app = FastAPI(title="Rebooking suggestion service")

def auth(x_api_key: str = Header(default="")):
    expected = os.getenv("SERVICE_API_KEY", "")
    if not expected or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(401, "Bad API key")

@app.post("/bookings/{booking_id}/suggestion", dependencies=[Depends(auth)])
def suggest(booking_id: str):
    # clause 2.5. AS_OF lets you replay the storm; unset in live use.
    today = os.getenv("AS_OF") or date.today().isoformat()
    if today > rules.WINDOW[1]:
        raise HTTPException(409, "Waiver window closed: send to Revenue Management.")
    b = db.booking(booking_id)
    if not b:
        raise HTTPException(404, "Unknown booking")
    opts = rules.options(b, db.flights(b["origin_airport"], b["destination_airport"]))
    chosen, reason, source = picker.pick(b, opts) if opts else (None, "No usable flights.", "rules")
    flags = rules.flags(b, opts)
    return db.save_suggestion({"booking_id": booking_id, "options": opts, "chosen_option_id": chosen,
        "reason": reason, "picked_by": source, "flags": flags,
        "needs_agent_review": bool(flags)})

class Confirm(BaseModel):
    agent: str
    customer_consented: bool = False

@app.post("/suggestions/{suggestion_id}/confirm", dependencies=[Depends(auth)])
def confirm(suggestion_id: int, body: Confirm):
    try:
        return db.confirm(suggestion_id, body.agent, body.customer_consented)
    except httpx.HTTPStatusError as e:
        raise HTTPException(409, e.response.json().get("message", "Could not confirm"))
