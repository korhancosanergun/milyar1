Experimental local continuation: python -m milyar1.plus COPY_OF_SAVE
Requires numpy, gmpy2, cupy-cuda12x (tested <14), CUDA. Only for v7 Gerbicz state 23, unshifted base 3 on 2^136279841+199995. Never replace the original save. Does not export Prime95 proof/state. The run command starts a potentially long job, not a benchmark.
H100 HBM3: 113403870 to 113407860, matching the second Prime95 residue digest; first eight steps also matched GMP. 3.48834 ms/square excluding first step, transfers, conversion, Gerbicz and setup. Full run not tested. No primality claim.

Second H100 test on the same pair of saves. Optimized cuFFT with preallocated
buffers and inverse normalization fused into modular reduction. Each width
matched GMP after 8 steps and the Prime95 digest after 3990 steps.
Width / loop ms / entire call seconds: 9 / 3.126 / 28.61;
11 / 2.544 / 23.41; 12 / 2.479 / 22.01. Default experimental width 12.
The CLI calls the engine per Gerbicz segment, not once per entire test.
Do not use loop throughput as a completion estimate.

resident(x,3990,width=70) keeps the running product and all intermediate
squares on device. Same H100 interval: 10.672 s with Gerbicz, 10.085 s
without, after warmup. Both end digests matched Prime95. Width 4 for
8 steps matched GMP. Experimental function only, not a production migration.

## Installation / Kurulum

For Linux with CUDA 12 and a compatible NVIDIA driver, in a fresh virtual environment:
```sh
python -m pip install '.[plus]'
python -m milyar1.plus COPY_OF_SAVE --benchmark
```
For the downloaded wheel use `python -m pip install 'milyar1-0.2.0-py3-none-any.whl[plus]'`.
The benchmark executes 3,990 steps with width 70, then prints a digest. The first call may include CUDA initialization. Use only a trusted, stationary copy. No save files or credentials are distributed. Compare the digest with a separately verified endpoint at the same iteration.

**Türkçe:** Bu modül yalnızca 2^136279841 + 199995 için deneysel bir araçtır. Milyar basamaklı katalogdan bağımsızdır. Yukarıdaki komutta COPY_OF_SAVE yerine uyumlu Prime95 v7 kayıt dosyasının sabit bir kopyasını kullanın. --benchmark ile 3.990 adım çalışır. Bu seçenek olmadan uzun hesap başlar; Prime95 kaydı veya ispat dosyası üretmez. H100 üzerinde hata kontrolüyle 10,672 saniye ölçüldü. Tam test doğrulanmadı, asal sonucu yoktur.
