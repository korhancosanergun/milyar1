"""Experimental, bounded, offline modular-square benchmark."""

import ctypes as C
from importlib.resources import files
from pathlib import Path
import tempfile, subprocess, shutil, time, random


def vectors(k):
    # For B=1000^m, N=B+k and x=floor(N/3), choose |q|<=4
    # such that 9r = (N%3)^2 + q*N. Return balanced low, middle, repeated digits.
    s = (k + 1) % 3
    if not s or not 1 <= k <= 100000:
        raise ValueError("Invalid offset")
    q = next(j for j in range(-4, 5) if (s * s + j * (1 + k)) % 9 == 0)

    def digits(high, extra):
        c, lo = divmod(high + extra + 500, 1000)
        return lo - 500, high + c, high

    return digits(333, (k + 1 - s) // 3), digits(111 * q, (s * s + q * (k + 1)) // 9)


def benchmark(k, size, steps):
    import torch as t

    nvcc = shutil.which("nvcc") or "/usr/local/cuda/bin/nvcc"
    if not t.cuda.is_available():
        raise RuntimeError("PyTorch cannot access CUDA. See docs/GPU.md")
    if not Path(nvcc).is_file():
        raise RuntimeError("nvcc compiler not found. See docs/GPU.md")
    if not __debug__:
        raise RuntimeError("Run without -O for verification")
    initial, expected = vectors(k)
    with tempfile.TemporaryDirectory() as tmp:
        cu = Path(tmp) / "packed.cu"
        so = Path(tmp) / "packed.so"
        cu.write_bytes(files("milyar1").joinpath("packed.cu").read_bytes())
        arch = "sm_" + "".join(map(str, t.cuda.get_device_capability()))
        args = [
            nvcc,
            "-O3",
            "-arch=" + arch,
            "-shared",
            "-Xcompiler",
            "-fPIC",
            f"-DOFFSET={k}LL",
        ]
        args.extend(
            f"-D{key}={value}" for key, value in zip(("LOW", "MID", "HIGH"), expected)
        )
        if subprocess.run(args + [str(cu), "-o", str(so)]).returncode:
            raise RuntimeError("nvcc build failed")
        lib = C.CDLL(str(so))
        P = C.c_void_p
        lib.fuse.argtypes = [P, C.c_int, P, P]
        lib.run.argtypes = [P, P, P, C.c_int, P, C.c_int, P, C.c_double]

        def trial(m, length, control):
            n = length // 2
            stream = t.cuda.current_stream().cuda_stream
            w = t.arange(n // 2 + 1, device="cuda", dtype=t.float64) * (
                -2 * 3.141592653589793 / n
            )
            w = t.stack((w.cos(), w.sin()), -1).contiguous()
            x = t.zeros(length, dtype=t.float64, device="cuda")
            flags = t.zeros(2, dtype=t.int32, device="cuda")
            carry = t.empty(m // 16, dtype=t.int64, device="cuda")

            def step(check):
                y = t.fft.fft(t.view_as_complex(x.view(-1, 2)))
                if lib.fuse(y.data_ptr(), n, w.data_ptr(), stream):
                    raise RuntimeError("Spectrum kernel failed")
                a = t.fft.ifft(y, norm="forward")
                if lib.run(
                    a.data_ptr(),
                    x.data_ptr(),
                    carry.data_ptr(),
                    m,
                    flags.data_ptr(),
                    check,
                    stream,
                    1.0 / n,
                ):
                    raise RuntimeError("Carry kernel failed")

            def init():
                x[:m].fill_(initial[2])
                x[0] = initial[0]
                x[1] = initial[1]

            def check_flags():
                code = flags[0].item()
                if code:
                    raise RuntimeError(f"GPU validation failed, flags={code}")

            if control:
                modulus = 10 ** (3 * m) + k
                rng = random.Random(3101)
                for digits in [
                    [0] * m,
                    [-500] * m,
                    [499] * m,
                    [rng.randrange(-500, 500) for _ in range(m)],
                ]:
                    x[:m] = t.tensor(digits, device="cuda", dtype=x.dtype)
                    z = sum(v * 1000**i for i, v in enumerate(digits))
                    for _ in range(8):
                        step(0)
                        z = z * z % modulus
                        if (
                            sum(int(v) * 1000**i for i, v in enumerate(x[:m].tolist()))
                            % modulus
                            != z
                        ):
                            raise RuntimeError("Python reference mismatch")
                init()
                step(1)
                check_flags()
                return
            init()
            step(1)
            check_flags()
            init()
            t.cuda.synchronize()
            start = time.perf_counter()
            for j in range(steps):
                step(int(j == 0))
            t.cuda.synchronize()
            elapsed = time.perf_counter() - start
            check_flags()
            print(
                f"digits={3 * m + 1} offset={k} steps={steps} ms_per_square={1000 * elapsed / steps:.6f} max_rounding_distance={flags.view(t.float32)[1].item()} benchmark_only"
            )

        print(t.cuda.get_device_name(), t.__version__, flush=True)
        for m in [16, 17, 31, 32, 63, 255, 1024, 2047, 2048, 2049, 3333]:
            trial(m, 2 * m, True)
        print("352 small residue checks passed", flush=True)
        if size != "small":
            m, length = {"100m": (33333333, 67108864), "1b": (333333333, 679477248)}[
                size
            ]
            trial(m, length, False)
