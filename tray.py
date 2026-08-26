"""
tray.py — the tray (cache).

Keeps the last 10 distinct answers ready to hand back instantly, without
asking the notebook (index) or ledger again. If the same question comes
in twice, the second time is answered straight from the tray.

Only 10 answers fit on the tray at once. When an 11th distinct answer
needs a spot, the least-recently-asked-for answer is thrown out to make
room (this is called an LRU cache: Least Recently Used).

Because an answer can go stale the moment a parcel is changed or removed,
whatever changes a parcel MUST call invalidate() for it — the tray never
knows on its own that its contents are out of date.
"""

MAX_ITEMS = 10

_cache = {}     # key -> cached value
_recency = []   # keys ordered oldest -> most-recently-used


def get(key):
    """
    Look up something on the tray. Returns the cached value, or None on
    a miss. A hit refreshes the key so it isn't the next thing evicted.
    """
    if key not in _cache:
        return None
    _touch(key)
    return _cache[key]


def put(key, value):
    """
    Place something on the tray. If it's already full and this is a
    brand-new key, the least-recently-used item is thrown out first.
    """
    if key not in _cache and len(_cache) >= MAX_ITEMS:
        oldest_key = _recency.pop(0)
        del _cache[oldest_key]

    _cache[key] = value
    _touch(key)


def invalidate(key):
    """Remove one entry from the tray, if present (used after PUT/DELETE)."""
    if key in _cache:
        del _cache[key]
        _recency.remove(key)


def clear():
    """Empty the tray completely."""
    _cache.clear()
    _recency.clear()


def _touch(key):
    """Move a key to the most-recently-used end of the recency list."""
    if key in _recency:
        _recency.remove(key)
    _recency.append(key)


# --- Quick manual test you can run directly: `python tray.py` ---
if __name__ == "__main__":
    for i in range(12):
        put(f"key{i}", f"value{i}")

    print("Cache size after 12 inserts (max 10):", len(_cache))
    print("key0 evicted? ->", get("key0") is None)   # True: it was pushed out
    print("key11 still there? ->", get("key11"))       # "value11"

    invalidate("key11")
    print("key11 after invalidate ->", get("key11"))   # None