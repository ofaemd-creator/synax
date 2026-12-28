# SYNAX 1.0 (`.sx`) — Dil Mimarisi, Komut Listesi ve Pratik Kılavuz

**SYNAX**, yüksek hızlı sayısal/vektörel çekirdekler, yapay zekâ/biyomedikal boru hatları ve donanım-odaklı (`ARM64 NEON`, `AVX2`, `LLVM IR`, `C`, `Q16.16 MCU`) üretim kodları için tasarlanmış **deklaratif + bellek-güvenli + matematiksel olarak doğrulanabilir** bir programlama dilidir.

## Neden Rust'tan Daha Pratik? (Odak Alanında)
Rust genel amaçlı sistem programlamada çok güçlüdür; ancak sayısal çekirdek, SIMD ve güvenlik-kritik sinyal işlemede geliştiriciyi manuel `unsafe` blokları, `NaN/Inf` kontrolleri ve karmaşık ömür (`lifetime`) anotasyonlarıyla yorar. **SYNAX `.sx`** ise odak alanında şunları dilin içine gömer:

1. **Yerleşik IMMUNE Güvenlik Kalkanı (`safety {}`):** `NaN`, `Inf` ve taşma durumlarını derleme/yürütme katmanında otomatik iyileştirir (`heal(...)`) veya reddeder (`reject`).
2. **Sözleşme ve Boyut Kanıtı (`require`):** `require shape(a) == shape(b)` gibi önkoşullar derleme öncesi ve çalışma anında otomatik doğrulanır.
3. **Tek Satırda Donanım Hedefleme (`optimize` / `target`):** Aynı `.sx` kodu `ARM64 NEON`, `x86 AVX2`, `LLVM IR`, `C` veya taşınabilir IEEE-754 yorumlayıcıda (`ReferenceInterpreter`) sıfır kod değişikliğiyle çalışır.
4. **E-Graph + Formal Prover:** Cebirsel ifadeleri eşdeğerlik grafiğiyle (`egraph.py`) sadeleştirir ve biçimsel doğrulayıcıyla (`formal_prover.py`) denetler.

---

## SYNAX 1.0 Temel Yapısı ve Anahtar Kelimeler

| Komut / Blok | Görevi | Örnek |
| :--- | :--- | :--- |
| `synax 1.0` | Dil sürüm başlığı | `synax 1.0` |
| `kernel <ad>(...) -> <tip>` | Çekirdek fonksiyon tanımı | `kernel filtre(x: tensor<f32>, y: tensor<f32>) -> tensor<f32>` |
| `intent "..."` | Çekirdeğin insan/ajan okunur amacı | `intent "Sıfır-sapmalı sinyal filtresi"` |
| `require <koşul>` | Giriş sözleşmesi (shape/aralık) | `require shape(x) == shape(y)` |
| `safety { ... }` | IMMUNE güvenlik politikası | `nonfinite = heal(0.0)` / `range_check = clamp(0.0, 250.0)` |
| `let <ad>: <tip> = ...` | Değişmez (immutable) tip-güvenli bağlama | `let cpp: tensor<f32> = relu(x - y)` |
| `return <ifade>` | Çekirdek çıktısı | `return autoreg` |
| `optimize <hedef>` | Optimizasyon önceliği | `optimize latency` / `optimize energy` / `optimize size` |
| `target <donanım>` | Hedef mimari seçimi | `target auto` / `neon` / `avx2` / `llvm` / `c` |

## Yerleşik Matematik ve Vektör Fonksiyonları

| Fonksiyon | Açıklama |
| :--- | :--- |
| `relu(x)` | `max(0.0, x)` |
| `sigmoid(x)` | `1.0 / (1.0 + exp(-x))` |
| `tanh(x)` | Hiperbolik tanjant aktivasyonu |
| `abs(x)`, `sqrt(x)`, `exp(x)`, `log(x)` | Elemanter matematiksel operatörler |
| `fma(a, b, c)` | Tek çevrimde kaynaşık çarpma-toplama (`a * b + c`) |
| `select(cond, t, f)` | Dallanmasız (`branchless`) vektörel seçim |
| `clamp(min, max)` | Güvenli aralık sınırlama (`safety` içinde veya ifadede) |
| `sum(x)`, `mean(x)`, `max(x)`, `min(x)` | Vektör indirgeme (`reduction`) operatörleri |

---

## Pratik Kod Örneği (`ornek.sx`)

```synax
synax 1.0

kernel akilli_filtre(
  sinyal: tensor<f32>,
  esik: tensor<f32>
) -> tensor<f32> {
  intent "Dallanmasız, NaN-korumalı gerçek zamanlı sinyal filtresi"

  require shape(sinyal) == shape(esik)

  safety {
    nonfinite = heal(0.0)
    range_check = clamp(0.0, 100.0)
  }

  let fark: tensor<f32> = relu(sinyal - esik)
  let kapi: tensor<f32> = sigmoid(fark * 0.25)
  let sonuc: tensor<f32> = select(fark - 5.0, fma(fark, kapi, 1.0), fark * 0.5)
  return sonuc

  optimize latency
  target auto
}
```

## CLI ile Tek Komutla Çalıştırma

```bash
# Tüm yerleşik operatörleri ve komutları listele
PYTHONPATH=src:. python3 -m synax.cli list-ops

# .sx dosyasını doğrula (parse + IR hash + safety kontrolü)
PYTHONPATH=src:. python3 -m synax.cli check examples/synax_v1_showcase.sx

# .sx çekirdeğini gerçek veriyle çalıştır
PYTHONPATH=src:. python3 -m synax.cli run examples/synax_v1_showcase.sx --a 90,85,70 --b 15,20,25

# SYNAX 2.0 programını (döngü + dosya + SMZ zip + polyglot) çalıştır
PYTHONPATH=src:. python3 -m synax.cli run examples/synax_v2_program.sx

# Python / C / Java / HTML / React çıktısı üret
PYTHONPATH=src:. python3 -m synax.cli emit examples/synax_v2_program.sx --lang react
```

---

## SYNAX 2.0 (`program`) — Döngüler, Dosya Sistemi, SMZ ZIP ve Polyglot Üretim

`synax 2.0` ile `.sx` dosyaları yalnızca tekil matematiksel çekirdek değil, tam bir **programlama ve otomasyon dili** olarak çalışır:

| Özellik | Sözdizimi / Komut | Açıklama |
| :--- | :--- | :--- |
| Program bloğu | `program ad { ... }` | Genel amaçlı `.sx` program giriş noktası |
| Değişken & mutasyon | `let x = 1` / `mut sayac = 0` | Varsayılan değişmez (`immutable`), `mut` ile güncellenebilir |
| Fonksiyon | `fn topla(a, b) { return a + b }` | Yerel kapsamlı kullanıcı fonksiyonları |
| Koşul & Döngüler | `if (...) { ... } else { ... }`, `for i in 1..10`, `while cond` | Sonsuz döngü korumalı (`max_steps = 50000`) kontrol akışı |
| Korumalı Dosya Sistemi | `fs.read`, `fs.write`, `fs.append`, `fs.exists`, `fs.list` | Çalışma klasörü (`workspace`) dışına çıkamayan güvenli G/Ç |
| Yerleşik SMZ Sıkıştırma | `smz.zip`, `smz.unzip`, `smz.pack_zip`, `smz.remember`, `smz.recall` | `zlib` seviye-9 sıkıştırma, `.zip` paketleme ve sinaptik bellek |
| Çoklu Dil Üretimi | `poly.emit("python"\|"c"\|"java"\|"html"\|"react", ad, aciklama)` | Tek kaynaktan Python, C, Java, HTML ve React/JSX kodu üretir |
