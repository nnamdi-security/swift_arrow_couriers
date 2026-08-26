"""
counter.py — the counter clerk.

This is where a slip of text actually gets turned into a reply. It
doesn't talk to the person directly (main.py does that) — it just takes
one line of text and a day pass, and returns one reply string that
always starts with its code (200/400/401/403/404), and it never crashes.
"""

import ledger
import notebook
import gatekeeper
import tray

_parcels = []
_code_index = {}
_city_index = {}


def init():
    global _parcels, _code_index, _city_index
    _parcels = ledger.load_ledger()
    _code_index = notebook.build_code_index(_parcels)
    _city_index = notebook.build_city_index(_parcels)


def handle_slip(slip_text, token):
    try:
        return _route_slip(slip_text, token)
    except Exception:
        return "400 — I could not make sense of that slip."


def _route_slip(slip_text, token):
    staff_member = gatekeeper.verify_pass(token)
    if staff_member is None:
        return "401 — Your day pass is invalid. Please sign in again at the grille."

    words = slip_text.strip().split()
    if not words:
        return "400 — I cannot read an empty slip."

    verb = words[0].upper()

    if verb == "GET":
        return _handle_get(words)
    elif verb == "POST":
        return _handle_post(slip_text)
    elif verb == "PUT":
        return _handle_put(slip_text)
    elif verb == "DELETE":
        return _handle_delete(words, staff_member)
    else:
        return "400 — I cannot read this slip. The verbs are GET, POST, PUT, DELETE."


def _handle_get(words):
    if len(words) >= 3 and words[1].lower() == "parcel":
        tracking_code = words[2]
        return _handle_get_parcel(tracking_code)

    if len(words) >= 4 and words[1].lower() == "parcels" and words[2].lower() == "to":
        # Join the remaining words so multi-word cities (e.g. "Port Harcourt")
        # are read as one city name, not just the first word.
        city = " ".join(words[3:])
        return _handle_get_parcels_to_city(city)

    return "400 — I cannot read this GET slip."


def _handle_get_parcel(tracking_code):
    # Check the tray first — if we answered this exact question recently,
    # hand back the same reply instantly instead of consulting the notebook.
    cache_key = f"parcel:{tracking_code}"
    cached_reply = tray.get(cache_key)
    if cached_reply is not None:
        return cached_reply + "\n(from the tray)"

    parcel, elapsed_ms = notebook.get_parcel_by_code(_code_index, tracking_code)

    if parcel is None:
        # We only cache real, found parcels — a "not found" answer isn't
        # worth caching, since a POST could create that code moments later.
        return f"404 — There is no parcel {tracking_code}."

    reply = (
        f"200 — Found in {elapsed_ms:.3f} ms\n"
        f" {parcel['tracking_code']} | {parcel['sender']} -> {parcel['receiver']}\n"
        f" {parcel['origin']} -> {parcel['destination']} | {parcel['status']} | "
        f"{parcel['weight_kg']} kg | shipped {parcel['date_shipped']}"
    )
    tray.put(cache_key, reply)
    return reply


def _handle_get_parcels_to_city(city):
    """Look up every parcel heading to a city, through the city notebook (index)."""
    cache_key = f"city:{city.lower()}"
    cached_reply = tray.get(cache_key)
    if cached_reply is not None:
        return cached_reply + "\n(from the tray)"

    parcels, elapsed_ms = notebook.get_parcels_by_city(_city_index, city)

    if not parcels:
        return f"404 — No parcels found heading to {city}."

    # A popular city could have thousands of parcels; keep the console
    # readable by showing the first 20 and saying how many more there are.
    DISPLAY_LIMIT = 20
    lines = [f"200 — Found {len(parcels)} parcel(s) to {city} in {elapsed_ms:.3f} ms"]
    for parcel in parcels[:DISPLAY_LIMIT]:
        lines.append(
            f" {parcel['tracking_code']} | {parcel['sender']} -> {parcel['receiver']} | "
            f"{parcel['status']}"
        )
    if len(parcels) > DISPLAY_LIMIT:
        lines.append(f" ...and {len(parcels) - DISPLAY_LIMIT} more.")

    reply = "\n".join(lines)
    tray.put(cache_key, reply)
    return reply


# ---------------------------------------------------------------------
# POST / PUT / DELETE
#
# To keep everything typeable as one line, the extra parcel fields are
# separated by "|" after the tracking code, in this fixed order:
#   sender | receiver | origin | destination | weight_kg | status
#
# Example:
#   POST parcel SA-9999999-ZZ|Danladi Danjuma|Uche Igwe|Ibadan|Aba|12.5|in transit
# ---------------------------------------------------------------------

_EXPECTED_FIELD_COUNT = 6  # sender, receiver, origin, destination, weight_kg, status


def _split_slip_into_head_and_fields(slip_text):
    """
    Split a POST/PUT slip into:
      - head_words: the words before the first "|" (e.g. ["POST", "parcel", "SA-..."])
      - fields: the list of "|"-separated values after that (may be empty)
    """
    head, _, rest = slip_text.partition("|")
    head_words = head.strip().split()
    if rest == "" and "|" not in slip_text:
        fields = []
    else:
        fields = [field.strip() for field in rest.split("|")]
    return head_words, fields


def _build_parcel_from_fields(tracking_code, fields):
    """
    Turn the tracking code + the 6 pipe-separated fields into a parcel
    dict, or raise ValueError with a human-readable reason if something
    doesn't look right (wrong count, weight isn't a number, etc.).
    """
    if len(fields) != _EXPECTED_FIELD_COUNT:
        raise ValueError(
            f"expected {_EXPECTED_FIELD_COUNT} fields "
            "(sender|receiver|origin|destination|weight_kg|status), "
            f"got {len(fields)}"
        )

    sender, receiver, origin, destination, weight_text, status = fields

    try:
        weight_kg = float(weight_text)
    except ValueError:
        raise ValueError(f"weight_kg must be a number, got '{weight_text}'")

    return {
        "tracking_code": tracking_code,
        "sender": sender,
        "receiver": receiver,
        "origin": origin,
        "destination": destination,
        "weight_kg": weight_kg,
        "status": status,
        # date_shipped isn't supplied on the slip — stamp it as unset
        # rather than guessing at a date that wasn't given.
        "date_shipped": "unspecified",
    }


def _handle_post(slip_text):
    """POST parcel <code>|sender|receiver|origin|destination|weight_kg|status"""
    head_words, fields = _split_slip_into_head_and_fields(slip_text)

    if len(head_words) < 3 or head_words[1].lower() != "parcel":
        return (
            "400 — I cannot read this POST slip. Expected: "
            "POST parcel <code>|sender|receiver|origin|destination|weight_kg|status"
        )

    tracking_code = head_words[2]

    if tracking_code in _code_index:
        return f"400 — Parcel {tracking_code} already exists. Use PUT to update it."

    try:
        new_parcel = _build_parcel_from_fields(tracking_code, fields)
    except ValueError as e:
        return f"400 — Could not create parcel: {e}"

    _parcels.append(new_parcel)
    _code_index[tracking_code] = new_parcel  # keep the code notebook in sync
    notebook.add_to_city_index(_city_index, new_parcel)  # keep the city notebook in sync
    ledger.save_ledger(_parcels)
    tray.invalidate(f"city:{new_parcel['destination'].lower()}")  # that city's list just grew

    return f"201 — Parcel {tracking_code} created."


def _handle_put(slip_text):
    """PUT parcel <code>|sender|receiver|origin|destination|weight_kg|status"""
    head_words, fields = _split_slip_into_head_and_fields(slip_text)

    if len(head_words) < 3 or head_words[1].lower() != "parcel":
        return (
            "400 — I cannot read this PUT slip. Expected: "
            "PUT parcel <code>|sender|receiver|origin|destination|weight_kg|status"
        )

    tracking_code = head_words[2]
    existing_parcel = _code_index.get(tracking_code)

    if existing_parcel is None:
        return f"404 — There is no parcel {tracking_code} to update."

    try:
        updated_fields = _build_parcel_from_fields(tracking_code, fields)
    except ValueError as e:
        return f"400 — Could not update parcel: {e}"

    # Capture the OLD destination before mutating anything, so we can
    # move this parcel to the right bucket in the city notebook.
    old_destination = existing_parcel["destination"]
    notebook.remove_from_city_index(_city_index, existing_parcel)

    # Update the SAME dict object in place (don't replace it), so the
    # code notebook — which points at this exact object — stays correct
    # automatically, with no rebuilding required.
    existing_parcel.update(updated_fields)

    # Now that destination may have changed, re-file it in the city notebook.
    notebook.add_to_city_index(_city_index, existing_parcel)

    ledger.save_ledger(_parcels)
    tray.invalidate(f"parcel:{tracking_code}")               # the old cached answer is now stale
    tray.invalidate(f"city:{old_destination.lower()}")        # old city's list just shrank
    tray.invalidate(f"city:{existing_parcel['destination'].lower()}")  # new city's list just grew

    return f"200 — Parcel {tracking_code} updated."


def _handle_delete(words, staff_member):
    """DELETE parcel <code> — Station Master only."""
    if staff_member["position"] != "Station Master":
        return "403 — Only a Station Master may delete a parcel."

    if len(words) < 3 or words[1].lower() != "parcel":
        return "400 — I cannot read this DELETE slip. Expected: DELETE parcel <code>"

    tracking_code = words[2]

    if tracking_code not in _code_index:
        return f"404 — There is no parcel {tracking_code} to delete."

    parcel_to_remove = _code_index[tracking_code]

    del _code_index[tracking_code]
    notebook.remove_from_city_index(_city_index, parcel_to_remove)
    _parcels[:] = [p for p in _parcels if p["tracking_code"] != tracking_code]
    ledger.save_ledger(_parcels)
    tray.invalidate(f"parcel:{tracking_code}")  # gone from the ledger, so gone from the tray too
    tray.invalidate(f"city:{parcel_to_remove['destination'].lower()}")  # that city's list just shrank

    return f"200 — Parcel {tracking_code} deleted."