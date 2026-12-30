"""Recompute the complete interval, including a witness for every exclusion."""

from pathlib import Path
import subprocess, tempfile, hashlib

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "sieve"
    subprocess.run(
        ["c++", "-std=c++17", "-O3", root / "tools/sieve.cpp", "-o", exe], check=True
    )
    raw = subprocess.check_output([exe])
rows = [tuple(map(int, line.split(b","))) for line in raw.splitlines()]
if [k for k, p in rows] != list(range(100000, 0, -1)):
    raise ValueError("Incomplete interval")
for k, p in rows:
    if p and not (2 <= p <= 10**9 and (pow(10, 999999999, p) + k) % p == 0):
        raise ValueError((k, p))
offsets = [k for k, p in rows if not p]
csv = "rank,exponent,offset,status\n" + "".join(
    f"{i},999999999,{k},sieved_only\n" for i, k in enumerate(offsets, 1)
)
if (
    len(offsets) != 2702
    or csv.encode() != (root / "milyar1/candidates.csv").read_bytes()
):
    raise ValueError("Candidate mismatch")
print("50,847,534 primes; 97,298 witnesses verified; 2,702 survivors match.")
print("Witness stream SHA256:", hashlib.sha256(raw).hexdigest())
