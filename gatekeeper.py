"""
gatekeeper.py — the day pass (token).

Sign in once, and the gatekeeper hands you a long, unguessable pass.
From then on, every slip you pass through the window shows that pass
instead of your username and password. The window looks the pass up
in this module and instantly knows who you are and what you're allowed
to do — no password repeated, ever.

A pass is only good for 5 minutes. After that, it's treated exactly
like an invalid pass (401) and is thrown out the moment anyone tries
to use it — it doesn't wait around to be cleaned up later.
"""

import secrets
import time

PASS_LIFETIME_SECONDS = 5 * 60  # 5 minutes

_active_passes = {}


def issue_pass(staff_member):
    token = secrets.token_urlsafe(12)
    _active_passes[token] = {
        "username": staff_member["username"],
        "position": staff_member["position"],
        "issued_at": time.time(),
    }
    return token


def verify_pass(token):
    """
    Check a pass shown on a slip.

    Returns the staff info dict {"username", "position"} if the pass is
    known AND still within its 5-minute lifetime. Returns None if it's
    missing, forged, or has expired — an expired pass is deleted right
    here, the moment it's noticed, so it can never be used again.
    """
    record = _active_passes.get(token)
    if record is None:
        return None

    age_seconds = time.time() - record["issued_at"]
    if age_seconds > PASS_LIFETIME_SECONDS:
        del _active_passes[token]  # expired passes don't get to linger
        return None

    return {"username": record["username"], "position": record["position"]}


def revoke_pass(token):
    _active_passes.pop(token, None)


if __name__ == "__main__":
    clerk = {"username": "kemi_dispatch", "position": "Clerk"}

    token = issue_pass(clerk)
    print("Issued pass:", token)

    print("Verify real pass ->", verify_pass(token))
    print("Verify forged pass ->", verify_pass("not-a-real-token"))

    # Simulate 5+ minutes passing, without actually waiting, by
    # backdating this pass's issued_at time directly.
    _active_passes[token]["issued_at"] = time.time() - (PASS_LIFETIME_SECONDS + 1)
    print("Verify pass after simulated expiry ->", verify_pass(token))
    print("Pass still in _active_passes after expiry check? ->", token in _active_passes)

    # Sign-out still works as before, on a fresh pass.
    token2 = issue_pass(clerk)
    revoke_pass(token2)
    print("Verify pass after sign-out ->", verify_pass(token2))