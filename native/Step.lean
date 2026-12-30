theorem squareStep (n e : Nat) :
    ((3^e % n) * (3^e % n)) % n = 3^(e+e) % n := by
  rw [Nat.pow_add, ← Nat.mul_mod]
theorem oneStep (n e : Nat) :
    (((3^e % n) * (3^e % n)) % n * 3) % n = 3^(e+e+1) % n := by
  rw [squareStep, Nat.pow_succ, Nat.mod_mul_mod]
#print axioms squareStep
#print axioms oneStep
