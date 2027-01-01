//! Exact split square: (a + 2^h b)^2 = A + 2^h(C-A-B) + 2^(2h) B.
use super::*;
extern "C" {
    fn __gmpz_fdiv_r_2exp(r: *mut Z, x: *const Z, h: u64);
    fn __gmpz_fdiv_q_2exp(r: *mut Z, x: *const Z, h: u64);
    fn __gmpz_mul_2exp(r: *mut Z, x: *const Z, h: u64);
    fn __gmpz_add(r: *mut Z, x: *const Z, y: *const Z);
    fn __gmpz_sub(r: *mut Z, x: *const Z, y: *const Z);
}
// Each worker exclusively owns independent GMP allocations; no shared writes.
unsafe impl Send for Z {}
fn square(x: Z) -> Z {
    let mut t = Z::new();
    unsafe { __gmpz_mul(&mut t, &x, &x) }
    t
}
pub(super) fn step(x: &Z, n: &Z, threads: usize) -> Z {
    if threads == 1 || x.size < 128 {
        return x.step(n);
    }
    let h = ((x.size as u64 + 1) / 2) * 64;
    let (mut a, mut b, mut c) = (Z::new(), Z::new(), Z::new());
    unsafe {
        __gmpz_fdiv_r_2exp(&mut a, x, h);
        __gmpz_fdiv_q_2exp(&mut b, x, h);
        __gmpz_add(&mut c, &a, &b);
    }
    let (a, mut b, mut c) = std::thread::scope(|s| {
        let lo = s.spawn(move || square(a));
        let (hi, sum) = if threads == 3 {
            let hi = s.spawn(move || square(b));
            let sum = square(c);
            (hi.join().unwrap(), sum)
        } else {
            (square(b), square(c))
        };
        (lo.join().unwrap(), hi, sum)
    });
    let mut out = Z::new();
    unsafe {
        let cp = &raw mut c;
        let bp = &raw mut b;
        __gmpz_sub(cp, cp, &a);
        __gmpz_sub(cp, cp, bp);
        __gmpz_mul_2exp(bp, bp, h);
        __gmpz_add(cp, cp, bp);
        __gmpz_mul_2exp(cp, cp, h);
        __gmpz_add(cp, cp, &a);
        __gmpz_mod(&mut out, cp, n);
    }
    out
}
