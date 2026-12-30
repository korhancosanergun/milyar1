"""Offline catalog. No network calls, background jobs or GPU imports."""

import csv
from hashlib import sha256
from importlib.resources import files

EXP = 999_999_999
DIGEST = "2ae7bd0f62e6bda329b37e028eecf802a9d7ced2c2017bcc28488bdf3bd2fb00"


def catalog():
    raw = files(__package__).joinpath("candidates.csv").read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Invalid catalog digest. Reinstall from a verified release.")
    rows = list(csv.DictReader(raw.decode("ascii").splitlines()))
    offsets = tuple(int(r["offset"]) for r in rows)
    if len(rows) != 2702 or tuple(sorted(set(offsets), reverse=True)) != offsets:
        raise ValueError("Invalid catalog ordering")
    for i, row in enumerate(rows, 1):
        if (int(row["rank"]), int(row["exponent"]), row["status"]) != (
            i,
            EXP,
            "sieved_only",
        ):
            raise ValueError("Invalid catalog row")
    return offsets
