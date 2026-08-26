"""
main.py — the window.

This file's only job is to sit at the window: greet whoever sits down,
read the slips they pass through, and print whatever reply comes back.
All the real thinking happens in counter.py (and the modules it uses).
"""

import counter
import staff
import gatekeeper

BANNER = (
    "==============================================\n"
    " SWIFT ARROW COURIERS — TRACKING WINDOW\n"
    "=============================================="
)

MENU = (
    "--------- WINDOW MENU ---------\n"
    " GET parcel <code>          — track one parcel\n"
    " GET parcels to <city>      — all parcels heading to a city\n"
    " POST parcel                — register a new parcel\n"
    " PUT parcel <code>          — update a parcel\n"
    " DELETE parcel <code>       — remove a parcel (Station Master only)\n"
    " sign out                   — sign out\n"
    " close                      — close the window\n"
    "-------------------------------"
)


def sign_in():
    """
    Show the grille and keep asking for a username/password until the
    login succeeds. Returns (token, staff_member) once signed in.
    """
    staff_register = staff.load_staff_register()

    while True:
        print("--- THE GRILLE (sign in first) ---")
        username = input("Username: ").strip()
        password = input("Password: ").strip()

        staff_member = staff.verify_login(staff_register, username, password)
        if staff_member is None:
            print("401 — Wrong username or password. Please try again.")
            continue

        token = gatekeeper.issue_pass(staff_member)
        print(f"200 — Welcome, {staff_member['username']} ({staff_member['position']}).")
        print(f"Your day pass: {token}")
        print("(This pass is attached to your session for every slip you pass through.)")
        return token, staff_member


def main():
    counter.init()
    print(BANNER)

    while True:  # allows signing back in again after a sign-out
        token, staff_member = sign_in()
        print(MENU)

        while True:  # the window loop — one slip at a time
            slip = input("Pass slip: ").strip()

            if not slip:
                continue  # ignore blank lines, ask again

            lowered = slip.lower()

            if lowered in ("sign out", "6"):
                gatekeeper.revoke_pass(token)
                print("You have signed out. Your day pass has been destroyed.")
                break  # go back to sign_in()

            if lowered in ("close", "close the window", "7"):
                print("Closing the window. Goodbye.")
                return  # exit the whole program

            reply = counter.handle_slip(slip, token)
            print(reply)


if __name__ == "__main__":
    main()