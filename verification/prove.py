"""Integer model only. No claims about FFT error or CUDA translation."""

from z3 import Ints, Or, Solver, unsat

l, h, c = Ints("low high incoming")
b = 4096
k = 199995 << (-136279841 % 12)
limit = 60_000_000_000_000
bound = 400_000_000_000_000_000
s = Solver()
for x, t in [(l, limit), (h, limit), (c, bound)]:
    s.add(-t <= x, x <= t)
v = l - k * (h % b) + c
q = (v + b // 2) / b
digit = v - q * b
carry = q - k * (h / b)
bad = [
    digit < -2048,
    digit >= 2048,
    carry < -bound,
    carry > bound,
    digit + b * carry != l - k * h + c,
]
for x in [k * (h % b), l - k * (h % b), v, v + 2048, q * b, digit, k * (h / b), carry]:
    bad.extend([x < -(1 << 63), x >= (1 << 63)])
s.add(Or(*bad))
if s.check() != unsat:
    raise RuntimeError("counterexample or unknown")
print("Z3: no counterexample for the bounded 12-bit scalar fold model")
