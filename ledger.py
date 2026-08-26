"""
ledger.py — the ledger.

This module's only job is to load the parcels from disk into memory,
and to save them back to disk when something changes. It doesn't know
about indexes, caching, passwords, or the menu — just the raw data.
"""

import json
import os

# Where the ledger file lives on disk.
LEDGER_PATH = os.path.join("data", "parcels.json")


def load_ledger():
    """
    Load all parcels from data/parcels.json into a Python list of dicts.

    Handles two calm cases instead of crashing:
      - The data/ folder doesn't exist yet -> create it.
      - The parcels.json file doesn't exist yet -> start with an empty
        ledger (first run), so the program still works with zero parcels.
    """
    # Make sure the data folder exists so save_ledger() never fails later.
    os.makedirs("data", exist_ok=True)

    if not os.path.exists(LEDGER_PATH):
        # First run, or someone deleted the file: start empty rather than
        # crashing. An empty ledger is a valid (if boring) ledger.
        return []

    with open(LEDGER_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            # The file exists but is empty/corrupted (e.g. a crash mid-save).
            # Fail calmly rather than crashing the whole program.
            print("Warning: parcels.json was unreadable. Starting with an empty ledger.")
            return []


def save_ledger(parcels):
    """
    Write the current list of parcels back to data/parcels.json.

    Called any time the ledger changes (POST/PUT/DELETE later on) so that
    changes survive a restart, as the assignment requires.
    """
    os.makedirs("data", exist_ok=True)
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(parcels, f, indent=2)


# --- Quick manual test you can run directly: `python ledger.py` ---
if __name__ == "__main__":
    parcels = load_ledger()
    print(f"Loaded {len(parcels)} parcels.")
    if parcels:
        print("First parcel:", parcels[0])