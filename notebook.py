"""
notebook.py — the notebook (index).

Mr. Adio's trick: instead of reading the whole ledger to find one parcel,
keep a notebook that says exactly where each parcel is. In Python terms,
that notebook is a dictionary: tracking_code -> parcel.

Building the dictionary once costs a little time up front, but after that,
looking up any single parcel is instant (a dict lookup), no matter whether
the ledger holds 50 parcels or 50 million. That's the whole point.
"""

import time


def build_code_index(parcels):
    """
    Build the notebook: a dict mapping tracking_code -> parcel dict.
    """
    index = {}
    for parcel in parcels:
        index[parcel["tracking_code"]] = parcel
    return index


def get_parcel_by_code(code_index, tracking_code):
    """
    Look up a single parcel by tracking code using the notebook.
    Returns a tuple: (parcel_or_None, elapsed_ms)
    """
    start = time.perf_counter()
    parcel = code_index.get(tracking_code)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return parcel, elapsed_ms


# ---------------------------------------------------------------------
# The SECOND notebook: destination city -> list of parcels heading there.
# Same idea as the tracking-code notebook, just grouped by city instead
# of keyed one-to-one, since many parcels can share a destination.
# ---------------------------------------------------------------------

def build_city_index(parcels):
    """
    Build the city notebook: a dict mapping a lowercased destination city
    to the list of parcels (same objects as the ledger, not copies)
    heading there.
    """
    index = {}
    for parcel in parcels:
        city_key = parcel["destination"].lower()
        index.setdefault(city_key, []).append(parcel)
    return index


def get_parcels_by_city(city_index, city):
    """
    Look up every parcel heading to a city.
    Returns a tuple: (list_of_parcels, elapsed_ms). The list is empty
    (not an error) if no parcels are heading there.
    """
    start = time.perf_counter()
    parcels = city_index.get(city.lower(), [])
    elapsed_ms = (time.perf_counter() - start) * 1000
    return parcels, elapsed_ms


def add_to_city_index(city_index, parcel):
    """Add a parcel to its destination city's bucket (used after POST)."""
    city_key = parcel["destination"].lower()
    city_index.setdefault(city_key, []).append(parcel)


def remove_from_city_index(city_index, parcel):
    """
    Remove a parcel from its destination city's bucket (used after
    DELETE, and after a PUT that changes the destination).

    Matches by identity (is), not by value, so this can never
    accidentally remove a different parcel that happens to look the same.
    """
    city_key = parcel["destination"].lower()
    bucket = city_index.get(city_key)
    if not bucket:
        return
    for i, candidate in enumerate(bucket):
        if candidate is parcel:
            bucket.pop(i)
            break
    if not bucket:
        del city_index[city_key]


if __name__ == "__main__":
    from ledger import load_ledger

    parcels = load_ledger()
    code_index = build_code_index(parcels)
    print(f"Notebook built for {len(code_index)} parcels.")

    if parcels:
        real_code = parcels[0]["tracking_code"]
        parcel, ms = get_parcel_by_code(code_index, real_code)
        print(f"Found {real_code} in {ms:.4f} ms -> {parcel}")

    parcel, ms = get_parcel_by_code(code_index, "SA-0000000-ZZ")
    print(f"Lookup for missing code took {ms:.4f} ms -> {parcel}")