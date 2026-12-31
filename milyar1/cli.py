"""Commands never materialize a billion-digit integer in catalog mode."""

import argparse, csv, sys
from . import catalog, EXP, DIGEST


def main():
    parser = argparse.ArgumentParser(
        prog="milyar1",
        description="Billion-digit candidate catalog (not proven primes)",
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.3.0")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify", help="Validate the shipped CSV, not primality")
    ls = sub.add_parser("list", help="Print a CSV subset using 1-based ranks")
    ls.add_argument("--start", type=int, default=1)
    ls.add_argument("--limit", type=int, default=10)
    ls.add_argument("--shard", default="1/1", metavar="I/N")
    for name, desc in [
        ("show", "Show a symbolic candidate"),
        ("factor", "Verify a proposed divisor"),
        ("gpu", "Experimental CUDA modular-square benchmark only"),
    ]:
        p = sub.add_parser(name, help=desc)
        p.add_argument("rank", type=int)
        if name == "factor":
            p.add_argument("divisor", type=int)
        if name == "gpu":
            p.add_argument("--size", choices=["small", "100m", "1b"], default="small")
            p.add_argument("--steps", type=int, default=10)
    args = parser.parse_args()
    ks = catalog()
    if args.cmd == "verify":
        print(f"OK: {len(ks)} sieved candidates; SHA256 {DIGEST}")
        return
    if args.cmd == "list":
        try:
            i, n = map(int, args.shard.split("/"))
        except ValueError:
            parser.error("Use --shard I/N")
        if not (
            1 <= i <= n <= len(ks) and 1 <= args.start <= len(ks) and args.limit > 0
        ):
            parser.error("Invalid rank, limit or shard")
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(["rank", "exponent", "offset", "status"])
        ranks = range(args.start + (i - args.start) % n, len(ks) + 1, n)
        for j in ranks[: args.limit]:
            out.writerow([j, EXP, ks[j - 1], "sieved_only"])
        return
    if not 1 <= args.rank <= len(ks):
        parser.error("Rank must be 1..2702")
    k = ks[args.rank - 1]
    if args.cmd == "show":
        print(f"#{args.rank}: 10^{EXP} + {k} | 1000000000 digits | sieved_only")
    elif args.cmd == "factor":
        d = args.divisor
        if d < 2 or d.bit_length() > 4096:
            parser.error("Divisor must be >=2 and at most 4096 bits")
        residue = (pow(10, EXP, d) + k) % d
        print(f"rank={args.rank} offset={k} divisor={d} remainder={residue}")
        if residue:
            raise SystemExit(1)
        print("Verified proper divisor: composite.")
    else:
        if not 1 <= args.steps <= 1000:
            parser.error("Steps must be 1..1000")
        try:
            from .gpu import benchmark

            benchmark(k, args.size, args.steps)
        except (ImportError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
