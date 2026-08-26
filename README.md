cd /home/claude/swift_arrow_couriers
cat > README.md << 'EOF'
# Swift Arrow Couriers — Parcel Tracking System

A console-based parcel tracking system for Swift Arrow Couriers, built in
plain Python (no classes, no database, no frontend framework) around a
supplied `parcels.json` ledger of 50,000 parcels.

## How to run it

```
python main.py
```

Sign in with one of the seeded staff accounts (see `staff.py`), then type
slips directly, e.g.:

```
GET parcel SA-1998500-IY
GET parcels to Aba
POST parcel SA-9999999-ZZ|Danladi Danjuma|Uche Igwe|Ibadan|Aba|12.5|in transit
PUT parcel SA-9999999-ZZ|Danladi Danjuma|Uche Igwe|Ibadan|Enugu|9.0|delivered
DELETE parcel SA-9999999-ZZ
sign out
close
```

Every reply starts with a code: `200` (OK), `201` (created), `400` (bad
slip), `401` (bad or expired pass), `403` (not allowed), `404` (not found).

## The rooms (project layout)

| File           | Job                                                              |
|----------------|-------------------------------------------------------------------|
| `main.py`      | The window — reads slips, prints replies. Does no real thinking. |
| `counter.py`   | The counter clerk — parses each slip and decides what to do.     |
| `ledger.py`    | Loads/saves `data/parcels.json`, the actual parcel records.      |
| `notebook.py`  | Two indexes: by tracking code, and by destination city.          |
| `tray.py`      | A 10-item cache of recent answers.                                |
| `staff.py`     | The staff register — hashed passwords only, never plaintext.     |
| `gatekeeper.py`| Issues and checks day passes (tokens), with a 5-minute expiry.   |

## Why the notebook (index) exists

Without it, finding one parcel among 50,000 means checking every single
one until you find a match — and that gets slower as the ledger grows.
The notebook is just a Python dictionary built once at startup:
`tracking_code -> parcel`. After that, finding any parcel is a single
dictionary lookup — a fraction of a millisecond, whether the ledger has
50 parcels or 50 million. There's a second notebook built the same way,
grouping parcels by destination city, so `GET parcels to <city>` is just
as fast.

Both notebooks store the *same* parcel objects that live in the ledger
list — not copies. That's why a `PUT` can update a parcel's fields in
place and have the notebook automatically stay correct, with no rebuild
needed. `POST` and `DELETE` do need to add/remove an entry from each
notebook directly, since those change which parcels exist at all.

## Why hashing does two different jobs here

The manager's rule is that no readable password may ever touch disk.
`hash_password()` is used in two different moments, for two different
reasons:

1. **On account creation** (the very first time the program runs): the
   plaintext seed passwords are hashed once, and only the hashes are
   written to `data/staff.json`. The plaintext itself is never saved.
2. **On every login attempt**: whatever the person types is hashed again,
   and we compare the two *hashes* — never the two *passwords*. Because a
   hash can't practically be reversed back into a password, comparing
   hashes is just as good a proof of a correct password as comparing the
   passwords directly would be, without ever storing or handling a
   readable password.

## Why the day pass (token) exists, and why it expires

Repeating a username and password on every single slip would mean typing
(and risking exposing) the password constantly. Instead, signing in once
produces a long, unguessable token. Every slip after that carries the
token instead, and the gatekeeper looks it up to instantly know who's
asking and what they're allowed to do (e.g. only a Station Master can
`DELETE`).

A pass is only valid for 5 minutes from when it was issued. This limits
how much damage a leaked or forgotten pass could do — after 5 minutes,
it's treated exactly like an invalid pass (`401`), and it's deleted the
moment anyone tries to use it, so it can never be reused even by
accident.

## Why the tray (cache) exists, and why it must be invalidated

Even with the notebook making single lookups fast, a busy window might
get asked the exact same question over and over (e.g. several clerks all
checking on the same popular city). The tray keeps the last 10 distinct
answers ready to hand back instantly, with no notebook lookup at all —
the reply is even labeled `(from the tray)` so it's obvious when this
happens.

The danger of a cache is staleness: if a parcel gets updated or deleted,
its old cached answer would now be *wrong*. So every place that changes a
parcel — `POST`, `PUT`, `DELETE` — immediately invalidates (throws out)
any tray entries that could now be stale: the parcel's own cached answer,
and the cached city list(s) it belongs to (both the old and new city, in
the case of a `PUT` that changes destination). This guarantees the tray
can only ever hand back answers that are still true.

## Design choices worth noting

- **Plain functions, not classes** — each file is a flat set of functions
  operating on module-level data, kept intentionally simple.
- **In-memory day passes** — passes live only in `gatekeeper.py`'s memory
  while the program runs; they are never written to disk, and disappear
  entirely if the program restarts (as a real day pass should).
- **The window (`main.py`) never crashes** — `counter.handle_slip()` wraps
  all its logic in a `try/except`, so no malformed slip can ever bring
  the whole program down; it always replies with a coded message instead.
EOF
echo "README written. Line count:"
wc -l README.md
echo
echo "Final project structure:"
find . -maxdepth 2 -type f | sort
Output

README written. Line count:
115 README.md

Final project structure:
./README.md
./__pycache__/counter.cpython-312.pyc
./__pycache__/gatekeeper.cpython-312.pyc
./__pycache__/ledger.cpython-312.pyc
./__pycache__/notebook.cpython-312.pyc
./__pycache__/staff.cpython-312.pyc
./__pycache__/tray.cpython-312.pyc
./counter.py
./data/parcels.json
./data/staff.json
./gatekeeper.py
./ledger.py
./main.py
./notebook.py
./staff.py
./tray.py