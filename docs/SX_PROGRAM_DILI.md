# SX program dili

`.sx` iki biçimde yazılır: tek `kernel` içeren doğrulanmış sayısal çekirdek ve bu belgede anlatılan **program**.
Program tür denetiminden geçer, C11'e çevrilir ve clang/gcc ile makine koduna derlenir.

    synax run program.sx [değerler...]     synax check program.sx     synax build program.sx -o program

```sx
synax 2.0
use kernel "aktivasyon.sx"              // çekirdeği [float], [float] -> [float] fonksiyonu yapar

struct Hasta { ad: str, nabız: int }

fn main(args: [str]) -> int {
  let kayıt = Hasta{ad: "A", nabız: 110}
  var say: {str: int} = map()
  for k in split(read(args[0]), " ") {
    if has(say, k) { say[k] += 1 } else { say[k] = 1 }
  }
  for k in say { print(k, say[k]) }
  return 0
}
```

## Türler
`int` (64 bit), `float` (64 bit), `bool`, `str` (UTF-8 baytları, değişmez), `[T]` liste, `{K: V}` sözlük (`K`: `int` veya `str`, ekleme sırası korunur), `struct`.
`[u8]`, `[u16]`, `[u32]` yer kazandıran listelerdir; öğeleri `int` olarak okunur. Liste, sözlük ve yapı başvuruyla aktarılır.
Örtük dönüşüm yoktur: `int(x)`, `float(x)`, `str(x)`.

## Deyimler
`let` (yeniden atanamaz), `var`, `= += -= *= /= %= &= |= ^= <<= >>=`, `if / else if / else`, `while`, `for i in a..b`, `for x in liste|metin|sözlük`, `break`, `continue`, `return`.
Dilim: `x[a..b]`, `x[a..]`, `x[..b]`. `'a'` bir baytın sayı değeridir. Satır sonu veya boşluk deyimleri ayırır. Değerler soldan sağa hesaplanır.

## Yerleşikler
| Alan | Fonksiyonlar |
|---|---|
| Çıktı | `print` `eprint` `panic` `exit` |
| Metin | `len` `str` `int` `float` `split` `join` `find` `trim` `chr` `bytes` `text` |
| Liste, sözlük | `push` `pop` `fill(n, değer)` `sort` `map()` `has` `keys` |
| Dosya | `read` `write` `exists` `is_dir` `is_link` `mkdir` `list_dir` `rename` |
| Matematik, zaman | `sqrt` `floor` `ceil` `exp` `log` `sin` `cos` `pow` `clock` |

## Güvenlik
Tamsayı taşması, sıfıra bölme, sınır dışı indeks/dilim, olmayan anahtar ve dosya hataları programı `dosya:satır` bilgisiyle ve 101 koduyla durdurur.

## Henüz yok
Modüller, genel (generic) fonksiyonlar, hata yakalama, eşzamanlılık, ağ, arayüz ve çöp toplama. Metin ve yapı belleği program bitince bırakılır; dil şimdilik komut satırı araçlarına uygundur, uzun ömürlü sunuculara değil. Windows desteklenmez.

## Örnek: SynaxMagicZIP (`programs/smz.sx`)
Tamamı SX ile yazılmış kayıpsız arşivleyici. Yalnız tamsayı kullanır, ek model gerektirmez.

    synax build programs/smz.sx -o smz
    ./smz paketle arsiv.smz klasor     ./smz ac arsiv.smz hedef     ./smz liste arsiv.smz

Bayt olarak ölçüm (28 Aralık 2026, Apple M1; rakipler en yüksek ayarda, PPMd dört ayarın en iyisi):

| Veri | Özgün | zip | xz | brotli | 7-Zip PPMd | SMZ |
|---|---|---|---|---|---|---|
| Türkçe kitap | 630.976 | 187.267 | 154.832 | 153.486 | 127.008 | **123.656** |
| Python kodu | 974.909 | 272.959 | 215.404 | 211.389 | 187.301 | **183.626** |
| Markdown belgeler | 65.522 | 24.619 | 22.800 | 21.140 | **20.122** | 20.148 |
| Makine kodu | 75.488 | 16.337 | **13.132** | 13.504 | 14.543 | 14.788 |

Sınırlar: saniyede yaklaşık 0,1 MB (doğrulama dahil) ile zip'ten çok yavaştır, ~150 MB bellek kullanır, dosyaları belleğe alır; izin ve tarih saklamaz, sembolik bağları atlar. paq8/cmix gibi araştırma sıkıştırıcılarıyla karşılaştırılmadı.

## Synax SMZ App (macOS, Windows, Linux)
`apps/smz-klasor`: kurulum gerektirmeyen, klasör gibi gezilen sıkıştırma uygulaması. İçine bırakılan dosya, klasör ve programlar sıkıştırılır, geri açılarak doğrulanır, özgünleri çöp kutusuna taşınır. Dışarı sürüklemek açar; Dosya menüsü standart ZIP içe aktarır ve ZIP olarak verir. Hazır paketler: [synax-magic-zip sürümleri](https://github.com/ofaemd-creator/synax-magic-zip/releases).

    apps/smz-klasor/derle.sh "$HOME/Desktop/Synax SMZ App.app"      # macOS 14+: Swift (Apple çipi ve Intel)
    python apps/smz-klasor/uygulama.py                              # Windows, Linux: Python + Tk; paketleme .github/workflows/smz-app.yml içinde

Her öğe ayrı saklanır: 1 MB'a kadar metinlerde SMZ ve LZMA'dan küçük olan, diğerlerinde LZMA, Mac paketlerinde Apple Archive, zaten sıkışık olanlarda ham veri. Kasa biçimi üç sistemde aynıdır; yalnız Apple Archive öğeleri Mac dışında açılamaz.

Kasa macOS'ta uygulamanın içindedir (`Contents/Icerik`): **uygulamayı silmek içindekileri de siler.** Windows ve Linux'ta programın yanındaki `Synax SMZ Kasa` klasörüdür. Paketler kod imzalı değildir; ilk açılışta Gatekeeper veya SmartScreen uyarı verir.
