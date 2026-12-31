"""Experimental base-3 Fermat continuation. Never writes Prime95 state."""

from pathlib import Path
import numpy as np
from gmpy2 import mpz, pack, unpack
import hashlib, time

P = 136279841
C = 199995
N = (mpz(1) << P) + C
M = (P + 8) // 9
SIZE = 1 << 25


def read_save(path):
    if not 660 < path.stat().st_size < 52000000 or path.stat().st_size % 4:
        raise ValueError("invalid save size")
    a = np.fromfile(path, dtype="<u4")
    if not (
        165 < len(a) < 13000000
        and list(a[:7]) == [0x87F2A91B, 7, 0, 0x3FF00000, 2, P, C]
        and a[13] == 0
        and list(a[15:22]) == [3, 0, 1, 1, 1, 23, 0]
        and not a[28:162].any()
        and a[23] <= a[14] < a[24] <= a[25] <= P
    ):
        raise ValueError("unsupported PRP v7 state")
    i = 165
    for j in range(3):
        k = int(a[i])
        i += 1
        if not 0 < k <= ((P + 32) // 32) or i + k > len(a) or not a[i + k - 1]:
            raise ValueError("limbs")
        if not j:
            x = mpz.from_bytes(a[i : i + k].tobytes(), "little")
        i += k
    if (
        i != len(a)
        or (int(a[13:].sum()) + len(a) - 168) & 0xFFFFFFFF != a[12]
        or not 0 < x < N
    ):
        raise ValueError("checksum or range")
    return int(a[14]), x


def digest(x):
    return hashlib.sha256(x.to_bytes((P + 8) // 8, "little")).hexdigest()


def finish(x, p=P, c=C):
    n = (mpz(1) << p) + c
    return x * pow(mpz(3), c - 1, n) % n


# 512^M = -16*C (mod N). Signed, centered coefficients.
CUDA = r"""
#define M __DIGITS__
#define K 3199920LL
extern "C" __global__ void fold(const double *y,double *x,long long *out,int *bad){
 int b=blockIdx.x*blockDim.x+threadIdx.x,i=b*16;
 if(i>=M)return;
 long long carry=0;
 for(int j=i;j<i+16 && j<M;++j){
  double a=y[j],h=y[M+j];
  long long l=__double2ll_rn(a),r=__double2ll_rn(h);
  if(!(fabs(a-l)<0.2 && fabs(h-r)<0.2 && fabs(h)<1.2e12 && fabs(a)<1.2e12)){
    atomicExch(bad,1);return;
  }
  long long v=l-K*r+carry;
  carry=(v+256)>>9;
  x[j]=v-carry*512;
 }
 out[b]=carry;
}
extern "C" __global__ void fix(double *x,const long long *out,int *bad){
 int b=blockIdx.x*blockDim.x+threadIdx.x,i=b*16;
 if(i>=M)return;
 long long carry=b?out[b-1]:-K*out[(M-1)/16];
 for(int j=i;j<i+16 && j<M && carry;++j){
  long long v=(long long)x[j]+carry;
  carry=(v+256)>>9;
  x[j]=v-carry*512;
 }
 if(carry>1 || carry< -1)atomicExch(bad,2);
 else if(carry){int j=min(i+16,M)-1;x[j]+=carry*512;if(fabs(x[j])>257)atomicExch(bad,3);}
}
""".replace("__DIGITS__", str(M))


def gpu(x, count):
    import cupy as cp

    # Center the initial residue before squaring.
    bias = ((mpz(1) << (9 * M)) - 1) // 511 * 256
    v = cp.zeros(SIZE, dtype=cp.float64)
    d = np.asarray(unpack(x + bias, 9), dtype=np.float64) - 256
    if len(d) != M:
        raise ValueError("input size")
    v[:M] = cp.asarray(d)
    blocks = (M + 15) // 16
    carry = cp.zeros(blocks, dtype=cp.int64)
    bad = cp.zeros(1, dtype=cp.int32)
    fold, fix = [cp.RawKernel(CUDA, name) for name in ("fold", "fix")]
    grid = ((blocks + 255) // 256,)

    def step():
        z = cp.fft.rfft(v)
        z *= z
        y = cp.fft.irfft(z)
        fold(grid, (256,), (y, v, carry, bad))
        fix(grid, (256,), (v, carry, bad))

    step()
    cp.cuda.Stream.null.synchronize()
    start = time.monotonic()
    for _ in range(count - 1):
        step()
    cp.cuda.Stream.null.synchronize()
    elapsed = time.monotonic() - start
    if int(bad.get()[0]):
        raise ArithmeticError("roundoff or carry")
    a = v[:M].get().astype(np.int32)
    result = (
        pack((a.clip(min=0)).tolist(), 9) - pack(((-a).clip(min=0)).tolist(), 9)
    ) % N
    return result, elapsed * 1000 / max(1, count - 1)


# Split the high coefficient before multiplying by K to avoid int64 overflow.
FAST = r"""
extern "C" __global__ void fold(const double *y,double *x,long long *out,int *bad){
 int b=blockIdx.x*blockDim.x+threadIdx.x,i=b*16;
 if(i>=M)return;
 long long carry=0;
 for(int j=i;j<i+16 && j<M;++j){
  double a=y[j]*S,h=y[M+j]*S;
  long long l=__double2ll_rn(a),r=__double2ll_rn(h);
  if(!(fabs(a-l)<0.2 && fabs(h-r)<0.2 && fabs(h)<6e13 && fabs(a)<6e13)){
    atomicExch(bad,1);return;
  }
  long long v=l-K*(r&(B-1))+carry;
  long long q=(v+B/2)>>W;
  x[j]=v-q*B;
  carry=q-K*(r>>W);
 }
 out[b]=carry;
}
extern "C" __global__ void fix(double *x,const long long *out,int *bad){
 int b=blockIdx.x*blockDim.x+threadIdx.x,i=b*16;
 if(i>=M)return;
 long long carry=b?out[b-1]:out[(M-1)/16];
 if(!b){
  if(carry>50000000000LL||carry< -50000000000LL){atomicExch(bad,4);return;}
  carry*=-K;
 }
 for(int j=i;j<i+16 && j<M && carry;++j){
  long long v=(long long)x[j]+carry;
  carry=(v+B/2)>>W;
  x[j]=v-carry*B;
 }
 if(carry>1 || carry< -1)atomicExch(bad,2);
 else if(carry){int j=min(i+16,M)-1;x[j]+=carry*B;if(fabs(x[j])>B/2+1)atomicExch(bad,3);}
}
"""


def fast_gpu(x, count, bits=12):
    import cupy as cp
    from cupy.cuda import cufft

    size = {9: 33554432, 11: 25165824, 12: 23592960}[bits]
    m = (P + bits - 1) // bits
    base = 1 << bits
    k = C << (m * bits - P)
    if not 0 <= x < N or count < 2 or size < 2 * m:
        raise ValueError("range")
    code = (
        f"#define M {m}\n#define W {bits}\n#define B {base}LL\n#define K {k}LL\n#define S {1 / size!r}\n"
        + FAST
    )
    bias = ((mpz(1) << (bits * m)) - 1) // (base - 1) * (base // 2)
    v = cp.zeros(size, cp.float64)
    v[:m] = cp.asarray(np.asarray(unpack(x + bias, bits), dtype=np.float64) - base // 2)
    y = cp.empty_like(v)
    z = cp.empty(size // 2 + 1, cp.complex128)
    blocks = (m + 15) // 16
    carry = cp.empty(blocks, cp.int64)
    bad = cp.zeros(1, cp.int32)
    grid = ((blocks + 255) // 256,)
    fold, fix = [cp.RawKernel(code, name) for name in ("fold", "fix")]
    forward = cufft.Plan1d(size, cufft.CUFFT_D2Z, 1)
    inverse = cufft.Plan1d(size, cufft.CUFFT_Z2D, 1)

    def step():
        forward.fft(v, z, cufft.CUFFT_FORWARD)
        cp.multiply(z, z, out=z)
        inverse.fft(z, y, cufft.CUFFT_INVERSE)
        fold(grid, (256,), (y, v, carry, bad))
        fix(grid, (256,), (v, carry, bad))

    step()
    cp.cuda.get_current_stream().synchronize()
    start = time.monotonic()
    for _ in range(count - 1):
        step()
    cp.cuda.get_current_stream().synchronize()
    elapsed = time.monotonic() - start
    if int(bad.get()[0]):
        raise ArithmeticError("roundoff or carry", int(bad.get()[0]))
    a = v[:m].get().astype(np.int32)
    result = (
        pack(a.clip(min=0).tolist(), bits) - pack((-a).clip(min=0).tolist(), bits)
    ) % N
    return result, elapsed * 1000 / (count - 1)


def centered12(x, m):
    bias = ((mpz(1) << (12 * m)) - 1) // 4095 * 2048
    raw = np.frombuffer(
        (x + bias).to_bytes(3 * ((m + 1) // 2), "little"), np.uint8
    ).reshape(-1, 3)
    a = np.empty(2 * len(raw), np.int16)
    a[::2] = raw[:, 0].astype(np.int16) + ((raw[:, 1].astype(np.int16) & 15) << 8)
    a[1::2] = (raw[:, 1] >> 4) + (raw[:, 2].astype(np.int16) << 4)
    return a[:m] - 2048


def residue12(a):
    def unsigned(v):
        if len(v) % 2:
            v = np.append(v, np.int16(0))
        lo, hi = v[::2], v[1::2]
        raw = np.empty((len(lo), 3), np.uint8)
        raw[:, 0] = lo
        raw[:, 1] = (lo >> 8) | (hi << 4)
        raw[:, 2] = hi >> 4
        return mpz.from_bytes(raw.tobytes(), "little")

    return (unsigned(a.clip(min=0)) - unsigned((-a).clip(min=0))) % N


def resident(x, count, width=0):
    """Keep x and optional Gerbicz products on device until the final comparison."""
    bits = 12
    import cupy as cp
    from cupy.cuda import cufft

    size = {9: 33554432, 11: 25165824, 12: 23592960}[bits]
    m = (P + bits - 1) // bits
    base = 1 << bits
    k = C << (m * bits - P)
    if not 0 <= x < N or count < 2 or size < 2 * m:
        raise ValueError("range")
    code = (
        f"#define M {m}\n#define W {bits}\n#define B {base}LL\n#define K {k}LL\n#define S {1 / size!r}\n"
        + FAST
    )
    v = cp.zeros(size, cp.float64)
    v[:m] = cp.asarray(centered12(x, m))
    y = cp.empty_like(v)
    z = cp.empty(size // 2 + 1, cp.complex128)
    blocks = (m + 15) // 16
    carry = cp.empty(blocks, cp.int64)
    bad = cp.zeros(1, cp.int32)
    grid = ((blocks + 255) // 256,)
    fold, fix = [cp.RawKernel(code, name) for name in ("fold", "fix")]
    forward = cufft.Plan1d(size, cufft.CUFFT_D2Z, 1)
    inverse = cufft.Plan1d(size, cufft.CUFFT_Z2D, 1)

    def mul(a, b, out):
        forward.fft(a, z, cufft.CUFFT_FORWARD)
        if a is b:
            cp.multiply(z, z, out=z)
        else:
            forward.fft(b, other, cufft.CUFFT_FORWARD)
            cp.multiply(z, other, out=z)
        inverse.fft(z, y, cufft.CUFFT_INVERSE)
        fold(grid, (256,), (y, out, carry, bad))
        fix(grid, (256,), (out, carry, bad))

    def download(a):
        return residue12(a[:m].astype(cp.int16).get())

    if width:
        if width < 1 or count % width:
            raise ValueError("width must divide count")
        first = v.copy()
        prod = v.copy()
        other = cp.empty_like(z)
    mul(v, v, v)
    cp.cuda.get_current_stream().synchronize()
    start = time.monotonic()
    for i in range(1, count):
        if width and i % width == 0:
            mul(prod, v, prod)
        mul(v, v, v)
    cp.cuda.get_current_stream().synchronize()
    elapsed = time.monotonic() - start
    if width:
        rhs = cp.zeros_like(v)
        mul(prod, v, rhs)
        for _ in range(width):
            mul(prod, prod, prod)
        mul(first, prod, prod)
        if download(rhs) != download(prod):
            raise ArithmeticError("Gerbicz mismatch")
    if int(bad.get()[0]):
        raise ArithmeticError("roundoff or carry")
    return download(v), elapsed * 1000 / (count - 1)


def advance(x, steps, engine=fast_gpu, modulus=N, width=1000):
    """Gerbicz block relation; exact CPU tail shorter than width."""
    if steps < 0 or width < 1:
        raise ValueError("invalid range")
    blocks, tail = divmod(steps, width)
    first = x
    product = mpz(1)
    for _ in range(blocks):
        product = product * x % modulus
        x, _ = engine(x, width)
    if (
        blocks
        and first * pow(product, 1 << width, modulus) % modulus != product * x % modulus
    ):
        raise ArithmeticError("Gerbicz relation failed")
    return pow(x, 1 << tail, modulus)


def run(path):
    i, x = read_save(path)
    while i < P:
        count = min(P - i, 1000000)
        x = advance(x, count)
        i += count
        print(i, digest(x), flush=True)
    residue = finish(x)
    print(
        "base-3 Fermat pass only"
        if residue == 1
        else "Fermat witness (verify independently)",
        digest(residue),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="3990 resident GPU steps with Gerbicz checks",
    )
    args = parser.parse_args()
    if args.benchmark:
        i, x = read_save(args.checkpoint)
        if i + 3990 > P:
            parser.error("not enough steps remaining")
        start = time.monotonic()
        result, ms = resident(x, 3990, width=70)
        print(
            "iteration",
            i + 3990,
            "loop_ms",
            ms,
            "call_seconds",
            time.monotonic() - start,
            "sha256",
            digest(result),
        )
    else:
        run(args.checkpoint)
