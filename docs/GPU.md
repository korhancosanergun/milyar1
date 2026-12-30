# CUDA benchmark · GPU deneyi

**Experimental modular arithmetic, not a prime search worker.** The CLI does not rent resources, contact a server or submit results. Use an existing Linux NVIDIA GPU with a matching CUDA toolkit, nvcc, a host C++ compiler, and [CUDA-enabled PyTorch](https://pytorch.org/get-started/locally/). Confirm that PyTorch can see your device and nvcc supports its architecture. Small mode first:

```sh
python3 -m milyar1 gpu 1 --size small
python3 -m milyar1 gpu 1 --size 100m --steps 10
python3 -m milyar1 gpu 1 --size 1b --steps 10
```

Only **1b** uses the actual catalog exponent. **100m** uses 99999999 with the selected offset, a different number. Step count 1–1000. Use a high-memory GPU for 1b: the padded double vector alone is about 5.44 GB; complex transforms, twiddles, carry arrays and CUDA workspaces require additional memory. 80 GB is a test configuration, not a minimum. An out-of-memory error is not a mathematical result.

## How it works

The code writes N as 1000^m + k and stores signed digits. It packs even and odd coefficients into a complex FFT. A CUDA kernel pairs conjugate frequencies, squares and repacks the spectra. Unnormalized inverse output is scaled during folding. Terms at position m+i are multiplied by −k and folded into position i. Blocks normalize digits and pass carries to their neighbors. The final wrap also uses −k. See [packed.cu](../milyar1/packed.cu).

Small mode checks 11 dimensions, four initial patterns and eight steps each against Python integers. The large benchmark starts with x=floor(N/3). For s=N mod 3 the first square satisfies 9r=s² mod N; the code checks an explicit signed representative digit by digit. Later steps track rounding distance and carry bounds, **not** an independent exact residue. A low rounding distance alone cannot rule out integer-sized errors. A failed check invalidates the run. Timings exclude compilation, setup and warm-up. Never extrapolate this directly to a complete Fermat test.

**Türkçe:** GPU modülü yalnızca ölçüm yapar. CUDA destekli PyTorch ve nvcc gerekir. 1b gerçek listedeki sayı, 100m farklı bir karşılaştırma sayısıdır. İlk adımda beklenen sonuç basamak basamak kontrol edilir. Sonraki adımlarda yuvarlama ve taşıma sınırları izlenir; bu denetimler asallık kanıtı değildir. Yazılım sunucu kiralamaz, veri göndermez.

**v0.1.0 validation scope:** the release environment did not pass the CUDA/PyTorch compiler preflight. This optional backend is unverified in this build. Run small mode before attempting a large benchmark. Catalog verification is independent of CUDA.
