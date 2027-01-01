mod parallel;
use std::{env, mem::MaybeUninit, time::Instant};
#[repr(C)]
struct Z {
    alloc: i32,
    size: i32,
    data: *mut u64,
}
#[link(name = "libgmp.so.10", kind = "dylib", modifiers = "+verbatim")]
extern "C" {
    fn __gmpz_init(a: *mut Z);
    fn __gmpz_clear(a: *mut Z);
    fn __gmpz_ui_pow_ui(a: *mut Z, b: u64, e: u64);
    fn __gmpz_add_ui(a: *mut Z, b: *const Z, c: u64);
    fn __gmpz_fdiv_q_ui(a: *mut Z, b: *const Z, c: u64) -> u64;
    fn __gmpz_mul(a: *mut Z, b: *const Z, c: *const Z);
    fn __gmpz_mul_ui(a: *mut Z, b: *const Z, c: u64);
    fn __gmpz_mod(a: *mut Z, b: *const Z, c: *const Z);
    fn __gmpz_cmp_ui(a: *const Z, b: u64) -> i32;
    fn __gmpz_cmp(a: *const Z, b: *const Z) -> i32;
    fn __gmpz_sizeinbase(a: *const Z, b: i32) -> usize;
}
impl Z {
    fn new() -> Self {
        unsafe {
            let mut a = MaybeUninit::uninit();
            __gmpz_init(a.as_mut_ptr());
            a.assume_init()
        }
    }
    fn candidate(e: u64, k: u64) -> Self {
        let mut a = Self::new();
        unsafe {
            __gmpz_ui_pow_ui(&mut a, 10, e);
            let p = &raw mut a;
            __gmpz_add_ui(p, p, k);
        }
        a
    }
    fn step(&self, n: &Z) -> Z {
        let mut t = Z::new();
        let mut r = Z::new();
        unsafe {
            __gmpz_mul(&mut t, self, self);
            __gmpz_mod(&mut r, &t, n);
        }
        r
    }
}
impl Drop for Z {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(self) }
    }
}
fn bench(d: u64) {
    assert!((6..=1_000_000_000).contains(&d));
    let t = Instant::now();
    let n = Z::candidate(d - 1, 99901);
    let mut x = Z::new();
    let rem = unsafe { __gmpz_fdiv_q_ui(&mut x, &n, 3) };
    assert_eq!(rem, 2);
    let setup = t.elapsed().as_secs_f64();
    let t = Instant::now();
    let r = x.step(&n);
    let seconds = t.elapsed().as_secs_f64();
    // For x=(N-2)/3, 9*x^2 = 4 mod N. gcd(9,N)=1.
    unsafe {
        assert!(r.size >= 0 && __gmpz_cmp(&r, &n) < 0);
        let mut a = Z::new();
        __gmpz_mul_ui(&mut a, &r, 9);
        let mut b = Z::new();
        __gmpz_mod(&mut b, &a, &n);
        assert_eq!(__gmpz_cmp_ui(&b, 4), 0);
        println!(
            "{d},{},{setup:.6},{seconds:.6},OK",
            __gmpz_sizeinbase(&n, 2)
        );
    }
}
use sha2::{Digest, Sha256};
use std::{ffi::CString, fs, io::Write, path::Path};
extern "C" {
    fn __gmpz_tstbit(a: *const Z, i: u64) -> i32;
    fn __gmpz_get_str(s: *mut i8, b: i32, a: *const Z) -> *mut i8;
    fn __gmpz_set_str(a: *mut Z, s: *const i8, b: i32) -> i32;
}
impl Z {
    fn hex(&self) -> String {
        unsafe {
            let mut v = vec![0u8; __gmpz_sizeinbase(self, 16) + 2];
            __gmpz_get_str(v.as_mut_ptr().cast(), 16, self);
            v.truncate(v.iter().position(|&b| b == 0).unwrap());
            String::from_utf8(v).unwrap()
        }
    }
    fn parse(s: &str) -> Self {
        assert!(!s.is_empty() && s.bytes().all(|b| b.is_ascii_hexdigit()));
        let mut a = Self::new();
        let c = CString::new(s).unwrap();
        unsafe { assert_eq!(__gmpz_set_str(&mut a, c.as_ptr(), 16), 0) }
        a
    }
}
fn save(path: &Path, tag: &str, left: usize, r: &Z) {
    let data = format!("{tag}:{left}:{}", r.hex());
    let tmp = path.with_extension(format!("tmp-{}", std::process::id()));
    let mut f = fs::File::create_new(&tmp).unwrap();
    writeln!(f, "{data}:{:x}", Sha256::digest(data.as_bytes())).unwrap();
    f.sync_all().unwrap();
    fs::rename(tmp, path).unwrap();
    fs::File::open(
        path.parent()
            .filter(|x| !x.as_os_str().is_empty())
            .unwrap_or(Path::new(".")),
    )
    .unwrap()
    .sync_all()
    .unwrap();
}
fn prp(e: u64, k: u64, path: &Path, budget: usize, threads: usize, base: u64) {
    assert!((1..=3).contains(&threads));
    assert!((1..=999999999).contains(&e) && k <= 999999 && k % 2 == 1);
    let make = |offset| {
        let mut z = Z::new();
        unsafe {
            __gmpz_ui_pow_ui(&mut z, base, e);
            let p = &raw mut z;
            __gmpz_add_ui(p, p, offset);
        }
        z
    };
    let n = make(k);
    let exp = make(k - 1);
    let bits = unsafe { __gmpz_sizeinbase(&exp, 2) };
    let tag = if base == 10 {
        format!("v1-3-{e}-{k}")
    } else {
        format!("v1-3-bin-{e}-{k}")
    };
    let (mut left, mut r) = if path.try_exists().unwrap() {
        let s = fs::read_to_string(path).unwrap();
        let (data, h) = s.trim_end().rsplit_once(':').unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(data.as_bytes())), h);
        let mut it = data.split(':');
        assert_eq!(it.next().unwrap(), tag);
        let i = it.next().unwrap().parse::<usize>().unwrap();
        let a = Z::parse(it.next().unwrap());
        assert!(i <= bits && it.next().is_none() && unsafe { __gmpz_cmp(&a, &n) < 0 });
        (i, a)
    } else {
        (bits, Z::parse("1"))
    };
    for _ in 0..budget.min(left) {
        left -= 1;
        r = parallel::step(&r, &n, threads);
        unsafe {
            if __gmpz_tstbit(&exp, left as u64) != 0 {
                let mut t = Z::new();
                __gmpz_mul_ui(&mut t, &r, 3);
                __gmpz_mod(&mut r, &t, &n);
            }
        }
        if left % 1024 == 0 && left > 0 {
            save(path, &tag, left, &r)
        }
    }
    save(path, &tag, left, &r);
    let result = if left > 0 {
        "PENDING"
    } else if unsafe { __gmpz_cmp_ui(&r, 1) } == 0 {
        "PRP3"
    } else {
        "COMPOSITE"
    };
    println!("{result} remaining={left} bits={bits}");
}
fn main() {
    let a: Vec<_> = env::args().collect();
    match a.get(1).map(String::as_str) {
        Some("bench") if a.len() == 3 => bench(a[2].parse().unwrap()),
        Some("prp" | "prp2") if (6..=7).contains(&a.len()) => prp(
            a[2].parse().unwrap(),
            a[3].parse().unwrap(),
            Path::new(&a[4]),
            a[5].parse().unwrap(),
            a.get(6).map_or(1, |v| v.parse().unwrap()),
            if a[1] == "prp2" { 2 } else { 10 },
        ),
        _ => {
            eprintln!(
                "bench digits | prp/prp2 exponent odd_offset checkpoint bit_budget [threads:1..3]"
            );
            std::process::exit(2)
        }
    }
}
