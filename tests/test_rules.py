from app import rules

B = dict(party_size=4, origin_airport="DEN", destination_airport="LAX", waiver_eligible=True, fare_paid_usd=1248,
         earliest_acceptable_departure="2026-11-18T09:00:00", agent_note="Party of 4 must sit together.")

def F(no, total, adj, day="2026-11-20", status="scheduled"):
    return dict(flight_no=no, origin_airport="DEN", destination_airport="LAX", departure_datetime=f"{day}T07:50",
        arrival_datetime=f"{day}T09:20", open_seats_total=total, open_seats_adjacent_max=adj,
        flight_status=status, weather_risk_flag=False, base_fare_usd=154)

def test_family_of_four_with_three_together_needs_consent():
    o = rules.options(B, [F("A", 15, 3)])
    assert o[0]["kind"] == "same_flight_apart" and o[0]["legs"][0]["seats_together"] == 3
    assert o[0]["violations"] and rules.flags(B, o)

def test_four_together_wins():
    o = rules.options(B, [F("A", 15, 3), F("B", 4, 4, "2026-11-21")])
    assert o[0]["legs"][0]["flight_no"] == "B" and not o[0]["violations"]

def test_waiver_rules_filter():
    assert rules.options(B, [F("C", 9, 9, status="cancelled"), F("E", 9, 9, "2026-11-24"),
                             F("G", 9, 9, "2026-11-17")]) == []

def test_three_plus_one_beats_earlier_flight_with_nobody_together():
    o = rules.options(B, [F("A", 4, 1, "2026-11-19"), F("B", 15, 3)])
    assert o[0]["legs"][0]["flight_no"] == "B"
