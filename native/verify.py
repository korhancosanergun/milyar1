from pathlib import Path
import tempfile, subprocess, hashlib


def run(e, k, p, b, ok=True):
    a = subprocess.run(
        ["target/release/milyar1", "prp", str(e), str(k), p, str(b)],
        capture_output=True,
        text=True,
    )
    assert (a.returncode == 0) == ok, (e, k, a.stderr)
    if ok:
        s = p.read_text().strip()
        tag, left, r, h = s.split(":")
        assert hashlib.sha256(s.rsplit(":", 1)[0].encode()).hexdigest() == h
        n = 10**e + k
        assert int(r, 16) == pow(3, (n - 1) >> int(left), n)
        assert a.stdout.split()[0] == (
            "PENDING" if int(left) else "PRP3" if int(r, 16) == 1 else "COMPOSITE"
        )
        return s


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    cases = [(1, 81), (3, 9), (3, 1)] + [
        (e, k)
        for e in [2, 6, 25, 100, 400, 1000]
        for k in [1, 3, 7, 9, 99901, 99831, 99819, 99813, 99759]
    ]
    for i, (e, k) in enumerate(cases):
        a = d / f"a{i}"
        b = d / f"b{i}"
        run(e, k, a, 3)
        assert run(e, k, a, 10000) == run(e, k, b, 10000)
    run(e, k + 2, a, 1, False)
    a.write_text(a.read_text()[:-5] + "00000")
    run(e, k, a, 1, False)
    print(
        len(cases),
        "exact Python pow comparisons with pause/resume passed; mismatched and corrupt states rejected; 91 is a base-3 pseudoprime",
    )
