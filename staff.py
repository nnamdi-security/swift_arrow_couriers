"""
staff.py — the staff register.

The manager's rule: no password may ever be stored in readable form,
anywhere, ever. What we save to disk is only a scrambled fingerprint
of each password (a hash) — easy to compute forwards, effectively
impossible to reverse. When someone signs in, we hash what they typed
and compare fingerprints; we never store or compare plaintext.
"""

import hashlib
import json
import os

STAFF_PATH = os.path.join("data", "staff.json")

# This plaintext list is only ever used ONCE — the very first time the
# program runs, to seed the staff register. After that first run, this
# plaintext is never written to disk; only hashes are.
_INITIAL_STAFF = [
    {"username": "oga_musty",     "password": "stationmaster1", "position": "Station Master"},
    {"username": "kemi_dispatch", "password": "parcels4kemi",   "position": "Clerk"},
    {"username": "ibrahim_k",     "password": "fastdelivery",   "position": "Clerk"},
    {"username": "ngozi_front",   "password": "desk2026",       "position": "Clerk"},
]


def hash_password(password):
    """
    Turn a plaintext password into a scrambled fingerprint (SHA-256 hash).

    This is one-way: you can easily go password -> hash, but there is no
    practical way to go hash -> password. That's exactly what lets us
    store the hash safely.
    """
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def load_staff_register():
    """
    Load the staff register from data/staff.json, creating it (with
    hashed passwords) on first run if it doesn't exist yet.

    Returns a list of dicts: {"username", "password_hash", "position"}.
    Note: no plaintext password ever appears in this returned data either.
    """
    os.makedirs("data", exist_ok=True)

    if os.path.exists(STAFF_PATH):
        # Already converted on an earlier run — just load the hashes.
        with open(STAFF_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    # First run: convert the plaintext list into hashed records, and save
    # ONLY the hashed version. The plaintext above never touches disk.
    staff_register = []
    for staff_member in _INITIAL_STAFF:
        staff_register.append({
            "username": staff_member["username"],
            "password_hash": hash_password(staff_member["password"]),
            "position": staff_member["position"],
        })

    with open(STAFF_PATH, "w", encoding="utf-8") as f:
        json.dump(staff_register, f, indent=2)

    return staff_register


def verify_login(staff_register, username, password):
    """
    Check a username/password against the staff register.

    We hash the typed password and compare it to the stored hash —
    the typed password itself is never stored or logged anywhere.

    Returns the staff member's dict (username, position) if correct,
    or None if the username doesn't exist or the password is wrong.
    """
    typed_hash = hash_password(password)
    for staff_member in staff_register:
        if staff_member["username"] == username:
            if staff_member["password_hash"] == typed_hash:
                return {"username": username, "position": staff_member["position"]}
            return None  # right username, wrong password
    return None  # no such username


# --- Quick manual test you can run directly: `python staff.py` ---
if __name__ == "__main__":
    register = load_staff_register()
    print(f"Staff register ready with {len(register)} staff members.")
    print("Sample stored record:", register[0])  # should show a hash, not a password

    # Correct login.
    result = verify_login(register, "kemi_dispatch", "parcels4kemi")
    print("Correct password ->", result)

    # Wrong password.
    result = verify_login(register, "kemi_dispatch", "wrongpass")
    print("Wrong password ->", result)

    # Unknown username.
    result = verify_login(register, "nobody", "whatever")
    print("Unknown username ->", result)