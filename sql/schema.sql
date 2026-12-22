create table if not exists bookings (
  booking_id text primary key, party_size int not null, lead_passenger_name text, cancelled_flight_no text,
  origin_airport text, destination_airport text, scheduled_departure text, cancellation_time text,
  fare_class text, fare_paid_usd numeric, waiver_eligible boolean not null, onward_connection_flight_no text,
  has_checked_bags boolean, needs_wheelchair_assist boolean, travels_with_infant boolean, loyalty_tier text,
  hotel_voucher_issued boolean, earliest_acceptable_departure text, agent_note text);
create table if not exists flights (
  flight_no text primary key, origin_airport text, destination_airport text, departure_datetime text,
  arrival_datetime text, aircraft_type text, open_seats_total int, open_seats_adjacent_max int,
  fare_class_open text, base_fare_usd numeric, flight_status text, weather_risk_flag boolean);
create table if not exists suggestions (
  id bigint generated always as identity primary key, booking_id text not null references bookings,
  options jsonb not null, chosen_option_id text, reason text, picked_by text, flags jsonb,
  needs_agent_review boolean not null, created_at timestamptz default now());
create table if not exists rebookings (
  booking_id text primary key references bookings, suggestion_id bigint references suggestions,
  legs jsonb not null, agent text not null, documentation_line text, confirmed_at timestamptz default now());

alter table bookings enable row level security;
alter table flights enable row level security;
alter table suggestions enable row level security;
alter table rebookings enable row level security;

-- Atomic: locks each flight, rechecks seats and status, then decrements.
create or replace function confirm_rebooking(p_suggestion bigint, p_agent text, p_consent boolean)
returns rebookings language plpgsql as $$
declare s suggestions; o jsonb; leg jsonb; f flights; k int; w boolean; r rebookings;
begin
  select * into s from suggestions where id = p_suggestion;
  if not found then raise exception 'Unknown suggestion'; end if;
  select x into o from jsonb_array_elements(s.options) x where x->>'option_id' = s.chosen_option_id;
  if o is null then raise exception 'Nothing to confirm'; end if;
  if jsonb_array_length(o->'violations') > 0 and not coalesce(p_consent, false) then
    raise exception 'Customer consent required'; end if;
  for leg in select x from jsonb_array_elements(o->'legs') x order by x->>'flight_no' loop
    k := (leg->>'seats')::int;
    select * into f from flights where flight_no = leg->>'flight_no' for update;
    if f.flight_status = 'cancelled' or f.open_seats_total < k
       or f.open_seats_adjacent_max < (leg->>'seats_together')::int then
      raise exception 'Seats changed on %, request a new suggestion', f.flight_no; end if;
    update flights set open_seats_total = f.open_seats_total - k,
      open_seats_adjacent_max = least(f.open_seats_total - k,
        greatest(f.open_seats_adjacent_max - (leg->>'seats_together')::int, 1)) where flight_no = f.flight_no;
  end loop;
  select waiver_eligible into w from bookings where booking_id = s.booking_id;
  insert into rebookings (booking_id, suggestion_id, legs, agent, documentation_line)
  values (s.booking_id, s.id, o->'legs', p_agent,
          case when w then 'STORM WAIVER DEN NOV26 ' || s.booking_id end)  -- 3.6 / 4.4
  returning * into r;
  return r;
end $$;
revoke execute on function confirm_rebooking from public, anon, authenticated;
grant execute on function confirm_rebooking to service_role;

grant select, insert, update, delete
  on bookings, flights, suggestions, rebookings to service_role;
