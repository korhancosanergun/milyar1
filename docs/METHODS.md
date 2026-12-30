# Reproducibility and CPU reference

The catalog is ASCII CSV, LF terminated, without a BOM. Offsets are distinct, descending and in [1,100000]. It is a frozen research snapshot, not a live reservation system. The billion-digit value is never expanded in the catalog or sieve.

| Artifact | SHA-256 |
| --- | --- |
| candidates.csv | `2ae7bd0f62e6bda329b37e028eecf802a9d7ced2c2017bcc28488bdf3bd2fb00` |
| Witness stream | `17a6169aed411fb5e36d913c94247923c8b8d81c16dc8ea7df029c4aa35ad903` |

Run `python3 tools/rebuild.py` from the repository. To keep all witnesses:

```sh
c++ -O3 -std=c++17 tools/sieve.cpp -o /tmp/milyar-sieve
/tmp/milyar-sieve > witnesses.csv
sha256sum witnesses.csv
```

Each line is offset,smallest_divisor with no header; zero means no divisor in the tested range. A second implementation using a nonsegmented sieve and right-to-left exponentiation produced the same witness digest. A survivor might still have arbitrarily large factors. No estimate of primality follows from its rank.

## CPU experiment

Use Linux x86-64, Rust 1.85+ with Cargo, and GMP 6 with 64-bit limbs and libgmp.so.10. The reference binds this specific ABI. It is not a GPU frontend. From the source tree:

```sh
cd native
cargo build --locked --release
python3 verify.py
target/release/milyar1 prp 3 9 sample.chk 3
target/release/milyar1 prp 3 9 sample.chk 100
```

The example is 1009. Parameters: decimal exponent, positive odd offset up to 100000, private checkpoint path, maximum number of exponent bits this invocation. Only use one writer per path. Resume with identical arguments apart from the budget. The checkpoint stores the remaining bit count, hex residue and a checksum. Writes occur every 1024 bits and at the end of the invocation. Sudden interruption can lose recent work; the digest is not a proof of computation. Use a fresh path for a different number.

The algorithm computes 3^(N−1) modulo N by left-to-right powering. **PENDING** means unfinished; **COMPOSITE** requires a correct computation; **PRP3** just means the residue equals 1. For example, 91 = 7×13 also returns PRP3. Recheck results independently. No Gerbicz check or primality certificate is produced. Large inputs can require gigabytes of memory and impractical runtimes even with a small bit budget. The optional bench subcommand takes a digit count and uses a fixed +99901, not a rank.

The Lean 4 file can be checked with `lean Step.lean` (tested with Lean 4.33.1). It verifies two modular identities only. No FFI, GPU kernel, hardware, complete algorithm or primality claim is formally verified.
