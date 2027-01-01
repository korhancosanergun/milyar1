# MİLYAR-1 · Bir milyar basamaklı asal adayları

[Deneysel çok çekirdekli Rust/GMP motoru: derleme ve test](native/PARALLEL.md)

[English](README.md) · [2.702 adayın tamamını indir](https://github.com/korhancosanergun/milyar1/releases/download/v0.3.0/candidates.csv) · [Sürümler](https://github.com/korhancosanergun/milyar1/releases)

**v0.3.0 · [Deneysel Rattle hedefi ve Z3 modeli](verification/README.md)** · Kaynak ZIP paketindedir. Rattle derlemesi henüz sınanmadı.

**v0.2.0 · [Deneysel GPU modülü](docs/PLUS.md)** ayrı bir ikili aday içindir. Bir milyar basamaklı aday listesi değişmedi.

En küçük bir milyar basamaklı sayı **10^999999999**. Bu sayıya 100.000 ekleyip her seferinde bir azaltarak +1 dahil toplam 100.000 sayıyı taradık. Her adayın bir milyar rakamını yazmak yerine yalnızca üs ve eklenen sayıyı saklıyoruz.

**97.298 sayı için bölen doğrulandı. Kalan 2.702 sayı yalnızca ön elemeyi geçti.** Hiçbiri bu liste nedeniyle asal veya muhtemel asal kabul edilemez. İlk aday `10^999999999 + 99901`. Sıralama olasılığa değil, eklenen sayının büyüklüğüne göredir.

## Kullanım

CSV dosyasını doğrudan açabilirsin. Python 3.10 veya yenisiyle aşağıdaki komutlar GPU veya hesap gerektirmez:

```sh
git clone https://github.com/korhancosanergun/milyar1.git
cd milyar1
python3 -m milyar1 verify
python3 -m milyar1 show 1
python3 -m milyar1 list --limit 10
python3 -m milyar1 list --start 501 --limit 50
python3 -m milyar1 list --shard 1/4 --limit 2702 > ekip-1.csv
```

Sanal ortamda `python3 -m pip install .` ile kurabilir veya sürümdeki .whl dosyasını indirebilirsin. Kurulumdan sonra `milyar1` komutu da kullanılabilir. Katalog için ek çalışma zamanı bağımlılığı yoktur.

- **rank:** Bu sürümdeki sıra numarası. İlk sıra 1.
- **exponent:** 10’un üssü. **offset:** Üs alma işleminden sonra eklenen sayı.
- **status:** `sieved_only` yalnızca ön eleme demektir.
- **verify:** Dosya özeti ve sıralama kontrolü. Elemenin tamamını tekrarlamaz.
- **shard:** Dört kişi 1/4, 2/4, 3/4 ve 4/4 seçerse işleri çakışmaz. İlk kişi 1, 5, 9… sıralarını alır. Merkezi kayıt veya otomatik gönderim yoktur.

## Sonuç doğrulama

`python3 -m milyar1 factor 1 17` ilk adayın 17 ile bölümünden kalanı hesaplar. Bu örnekte 17 bölen değildir. Çıkış kodu 0 doğrulanmış bölen, 1 kalan sıfır değil, 2 geçersiz parametre demektir. Bölenin değeri en az 2, uzunluğu en fazla 4096 bit olmalıdır.

Tüm taramayı tekrarlamak için C++17 derleyicisiyle `python3 tools/rebuild.py` çalıştır. Program 1 milyara kadar 50.847.534 asalı tarar. Her p için 10’un belirtilen kuvvetinin p’ye göre kalanını hesaplar ve buna eklendiğinde kalanı sıfırlayan ekleri eler. Python, elenen her sayının bölenini kontrol eder ve kalan listeyi bayt bayt karşılaştırır.

## Deneyler ve katkı

`python3 -m milyar1 gpu 1 --size small` küçük doğruluk kontrolleridir. `--size 1b --steps 10` ilk adayda on modüler kare alma adımını ölçer; **tam asallık testi değildir**. 100m seçeneği yalnızca aynı ekle daha küçük bir karşılaştırmadır. [GPU gereksinimleri](docs/GPU.md) · [Rust ve Lean](docs/METHODS.md).

Bir bölen bulursan önce yerel olarak doğrula. GitHub Issues üzerinden sıra numarası, ek, bölen, sürüm ve tekrarlama komutunu paylaş. Gizli anahtar veya sunucu bilgisi ekleme. [Katkı rehberi](CONTRIBUTING.md) · [MIT lisansı](LICENSE).
