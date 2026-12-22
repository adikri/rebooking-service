"""Deterministic eligibility. Clause numbers refer to the Denver storm waiver bulletin (15 Nov 2026)."""
from itertools import permutations

WINDOW = ("2026-11-18", "2026-11-23")  # clause 2.1
SPLIT_RISK = ("Two children", "Lap infant", "Wheelchair")

def usable(b, f):
    """Return True if flight f may be offered to booking b."""
    if f.get("open_seats_total") is None or f.get("departure_datetime") is None:
        return False
    dep, note = f["departure_datetime"], b.get("agent_note") or ""
    if "Land before 9pm" in note and f["arrival_datetime"][11:16] >= "21:00":
        return False
    return (f["origin_airport"] == b["origin_airport"]                    # 2.2
            and f["destination_airport"] == b["destination_airport"]
            and f["flight_status"] in ("scheduled", "delayed")            # 2.3
            and WINDOW[0] <= dep[:10] <= WINDOW[1]                        # 2.1
            and dep[:16] >= b["earliest_acceptable_departure"][:16]       # 2.4
            and f["open_seats_total"] >= 1)

def _leg(f, seats):
    return {"flight_no": f["flight_no"], "seats": seats,
            "seats_together": int(min(seats, f["open_seats_adjacent_max"])),
            "departs": f["departure_datetime"][:16], "arrives": f["arrival_datetime"][:16],
            "status": f["flight_status"], "weather_risk": str(f["weather_risk_flag"]).lower() == "true",
            "base_fare_usd": f["base_fare_usd"]}

def options(b, flights, limit=5):
    n, note = b["party_size"], b.get("agent_note") or ""
    ok = sorted((f for f in flights if usable(b, f)), key=lambda f: f["arrival_datetime"])
    out = [("together" if f["open_seats_adjacent_max"] >= n else "same_flight_apart", [_leg(f, n)])
           for f in ok if f["open_seats_total"] >= n]
    pairs = []
    for a, c in permutations(ok, 2):                                      # 3.5
        k = int(min(n - 1, a["open_seats_adjacent_max"]))
        if k >= 1 and k >= n - k and c["open_seats_adjacent_max"] >= n - k:
            pairs.append(("split_flights", [_leg(a, k), _leg(c, n - k)]))
    pairs.sort(key=lambda p: (max(l["arrives"] for l in p[1]), -p[1][0]["seats"]))
    result = []
    for kind, legs in out + pairs[:3]:
        v = []
        if kind != "together" and "must sit together" in note:
            v.append("Note says the party must sit together.")
        elif kind == "split_flights" and "Happy to split" not in note:
            v.append("Customer has not agreed to split across flights.")
        elif kind == "same_flight_apart" and "Happy to split" not in note:
            v.append("Party cannot sit together on this flight.")
        if kind == "split_flights" and (any(s in note for s in SPLIT_RISK)
                or b.get("travels_with_infant") or b.get("needs_wheelchair_assist")):
            v.append("Check an adult or assistance travels with each group.")
        fare = 0.0                                                        # 3.1
        if not b["waiver_eligible"]:                                      # 4.1; fare_paid assumed party total
            new = sum(l["base_fare_usd"] * l["seats"] for l in legs)
            fare = round(max(0.0, new - b["fare_paid_usd"]), 2)
        result.append({"kind": kind, "legs": legs, "violations": v, "extra_fare_usd": fare})
    rank = {"together": 0, "same_flight_apart": 1, "split_flights": 2}
    result.sort(key=lambda o: (len(o["violations"]), -max(l["seats_together"] for l in o["legs"]), rank[o["kind"]],
                               max(l["arrives"] for l in o["legs"]),
                               any(l["weather_risk"] for l in o["legs"])))
    clean = [o for o in result if not o["violations"]]
    top = clean[:limit]
    if not clean:  # keep one of each shape so the agent sees real alternatives
        firsts = {o["kind"]: o for o in reversed(result)}
        top = sorted(firsts.values(), key=result.index) + [o for o in result if o not in firsts.values()]
        top = top[:limit]
    return [{"option_id": f"O{i+1}", **o} for i, o in enumerate(top)]

def flags(b, opts):
    f = []
    if not opts: f.append("No usable option: send to Revenue Management.")
    elif opts[0]["violations"]: f.append("No option meets every constraint: agent must get customer consent.")
    if b.get("onward_connection_flight_no"): f.append("Onward connection time is not in the data: verify it.")
    if not b["waiver_eligible"]: f.append("Not waiver eligible: original fare rules apply.")
    return f
