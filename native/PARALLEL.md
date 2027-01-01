# Parallel Fermat PRP / Paralel Fermat testi

Run from `native/` with Rust, Python 3 and GMP on Linux x86-64. The final argument selects 1–3 threads. The example runs 32 steps, not a complete test. Checkpoints are not interchangeable with MPrime.

```sh
cargo build --locked --release
python3 verify.py
python3 parallel_check.py
target/release/milyar1 prp2 136279841 199499 sample.chk 32 3
```

prp2: 2^e+k; prp: 10^e+k. Son parametre 1 (varsayılan), 2 veya 3 iş parçacığı. Küçük kalanlar seri. Aynı kayıt için tek süreç. Fermat taban 3; pozitif sonuç ispat değildir. Bu motor MPrime kayıtlarını okuyamaz.
