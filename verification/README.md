# Experimental Rattle target · Deneysel Rattle hedefi

Source distribution only. No runtime changes. The model mirrors one rounded
coefficient of the 12-bit FAST fold in ../milyar1/plus.py. With B=4096,
m=ceil(136279841/12), B^m is congruent to -199995*128 modulo N.
Split high into quotient and remainder before multiplication to avoid overflow.

From the source root:
- `python3 verification/check.py` compiles the same body with rustc and checks 189 boundary vectors generated with Python divmod(low − 25599360 × high + incoming + 2048, 4096), output remainder minus 2048 then quotient.
- `uv run --no-project --with z3-solver python verification/prove.py` checks the independent integer model for |low|, |high| ≤ 6×10^13 and |incoming| ≤ 4×10^17. It checks reconstruction, centered digits, carry closure and signed 64-bit intermediates.
- For Rattle use a fresh, trusted [upstream checkout](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle) with its toolchain built. Set RATTLE_ROOT to its rattle/ directory, then run:
```sh
test -d "${RATTLE_ROOT:?}/tests" && test ! -e "$RATTLE_ROOT/tests/milyar_fold" &&
cp -R verification/rattle "$RATTLE_ROOT/tests/milyar_fold" &&
(cd "$RATTLE_ROOT" && bazel test //tests/milyar_fold:milyar_fold_test)
```

Rattle compilation is **untested**, not a functional correctness proof.
No equivalence between the model and the CUDA binary is claimed. This does
not verify FFT precision, cross-block carries, primality, or a full PRP.

Türkçe: Rattle hedefi deneysel ve henüz Rattle ile derlenmedi. Rust ile 189
sınır örneği geçti. Z3 yalnız belirtilen aralıklardaki tek basamaklı modeli
denetledi. GPU kodunun tamamı veya sayının asallığı ispatlanmış değildir.
