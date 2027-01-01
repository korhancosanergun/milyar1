# MİLYAR-1 · A billion-digit prime candidate catalog

[Experimental parallel Rust/GMP engine: build and test](native/PARALLEL.md)

[**Türkçe**](README.tr.md) · [Download all 2,702 candidates](https://github.com/korhancosanergun/milyar1/releases/download/v0.3.0/candidates.csv) · [Releases](https://github.com/korhancosanergun/milyar1/releases) · [GPU experiments](docs/GPU.md)

**v0.3.0 · [Experimental Rattle target and Z3 model](verification/README.md)** · Source ZIP only. Rattle compilation pending.

**v0.2.0 · [Experimental GPU continuation](docs/PLUS.md)** for one separate binary candidate. The billion-digit catalog is unchanged.

Explore the first 100,000 integers **strictly above the smallest billion-digit integer**, in descending order. Each row represents one number without asking you to download a billion digits.

> **These are sieve survivors, not known primes or probable primes.** No full billion-digit primality test is claimed. The GPU code measures modular squaring, not primality.

| Interval | Count |
|---|---:|
| Tested offsets, 100000 down to 1 | 100,000 |
| Excluded by a verified divisor ≤ 1,000,000,000 | 97,298 |
| [Remaining offsets](milyar1/candidates.csv) | **2,702** |

For example, the first row means **10^999999999 + 99901**. The exponent is one less than the number of decimal digits. The caret here is mathematical notation; in Python use modular `pow` as below, not XOR.

## Start in 30 seconds

No account, cloud key or GPU needed. Either open the CSV or run the CLI directly with Python 3.10+:

```sh
git clone https://github.com/korhancosanergun/milyar1.git
cd milyar1
python3 -m milyar1 verify
python3 -m milyar1 show 1
python3 -m milyar1 list --limit 3
```

To install the command in a virtual environment, run `python3 -m pip install .` or install the downloaded wheel with `python3 -m pip install milyar1-0.3.0-py3-none-any.whl`. No runtime dependencies for catalog operations. The wheel includes the CSV and CUDA source. Use the source archive for C++, Rust and Lean.

```csv
rank,exponent,offset,status
1,999999999,99901,sieved_only
2,999999999,99831,sieved_only
3,999999999,99819,sieved_only
```

## Split the work

Ranks are stable within this release. For four volunteers, assign distinct values 1/4 through 4/4. There is no central scheduler or automatic reservation.

```sh
python3 -m milyar1 list --shard 1/4 --limit 2702 > team-1.csv
python3 -m milyar1 list --start 501 --limit 50
```

Shard **i/n** gets ranks i, i+n, i+2n, …; start is an inclusive lower bound on the original rank. Limit defaults to 10 output rows. No command sends results anywhere.

## Check a proposed divisor

```sh
python3 -m milyar1 factor 1 17
```

This example intentionally fails: 17 does **not** divide candidate 1. Exit 0 means a verified proper divisor, 1 means nonzero remainder, 2 means invalid arguments. Divisors are limited to 2 through 4,096 bits in size (minimum value 2). A divisor need not itself be prime.

```python
k = 99901
d = 17
print((pow(10, 999_999_999, d) + k) % d)
```

## Reproduce the catalog

```sh
python3 -m unittest discover -s tests
python3 tools/rebuild.py
```

The second command requires a C++17 compiler named `c++`. It enumerates 50,847,534 primes with a segmented sieve. For each p, compute r = 10^999999999 mod p, then mark every positive k congruent to −r modulo p. Python verifies every exclusion with modular exponentiation and compares the survivors byte for byte with the CSV. The fast `verify` command only checks the published digest and structure. [Methods, checksums and interpretation](docs/METHODS.md).

## Research software

- [GPU](docs/GPU.md): experimental CUDA packed FFT. Validates small cases first. No remote execution or provisioning.
- [Rust + GMP](docs/METHODS.md): resumable base-3 Fermat reference for controlled experiments. A positive result is **not proof**.
- [Lean](native/Step.lean): two mathematical identities, not a software correctness certificate.

[Contribute a result](CONTRIBUTING.md) · [MIT license for original code and catalog](LICENSE). Third-party libraries retain their own licenses. This project is independent of GIMPS and EFF.
