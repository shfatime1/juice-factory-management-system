# E5 və E6: anbar modulu (T3)

Kod: `app/warehouse.py`, şablonlar `app/templates/anbar/`, testlər `test_warehouse.py`.

## E5: Anbar qalıqları

- **Hərəkət cədvəli** `stock_moves`. Növlər:

  | `nov` | İşarə | Kim yazır |
  |---|---|---|
  | `ilkin_qaliq` | + | `seed.py` (`15_qaliqlar.csv`) |
  | `medaxil` | + | anbardar |
  | `mexaric` | − | nasazlığa təyin olunmuş texnik, nasazlıq kartından |
  | `inventar` | + və ya − | anbardar, sayımdan sonra (səbəb məcburidir) |

- **Qalıq ayrıca saxlanmır**: `qalıq = SUM(stock_moves.miqdar)` hər material üzrə (`balances()`).
- **Qalıqlar ekranı** `/anbar/`: material, ad, qalıq, vahid, min, max, rəf. Minimumdan aşağı olan sətir qırmızıdır.
  Axtarış və "yalnız minimumdan aşağı" filtri var.
- Görmə hüququ `09_selahiyyet.csv`-dəki `anbar` sütunundandır: baş mühəndis `O`, texniklər `Y`, anbardar `T`.

## E6: Anbar hərəkətləri və nasazlığa bağlama

- **Məxaric nasazlıq kartından edilir** (`POST /anbar/mexaric/<nasazlıq>`): yalnız nasazlığa təyin olunmuş texnik,
  nasazlıq "qəbul edildi" və ya "icrada" olanda. Komponentin öz ehtiyat kodu formada əvvəlcədən seçilir.
  Hərəkət `nasazliq_id` ilə nasazlığa bağlanır; kartda götürülən hissələr görünür.
- **Yoxlamalar**: miqdar müsbət olmalıdır, `ədəd` və `dəst` üçün tam ədəd; qalıqdan çox götürmək olmaz
  (qalıq mənfi olmur). Yoxlama və yazı bir tranzaksiyadadır (`BEGIN IMMEDIATE`).
- **Xəbərdarlıq**: qalıq minimumdan aşağı düşəndə anbardar və baş mühəndis menyuda `Anbar (N xəbərdarlıq)`,
  anbar səhifəsində isə hissələrin siyahısını görür. Texnik götürmədən sonra eyni mesajı alır.
  `low_stock()` funksiyası F2 (qaydalar) və F4 (idarə paneli) üçün də istifadə oluna bilər.
- **Mədaxil forması** `/anbar/medaxil` (yalnız anbardar, `T`): mədaxil və ya inventar düzəlişi.
  İnventarda faktiki sayılan miqdar yazılır, sistem fərqi özü hesablayır.
- **Hərəkət tarixçəsi** `/anbar/hereketler`: material və növ filtri, nasazlığa keçid, kim və nə vaxt.

## Demo ssenarisi (addım 4–5)

`SP-RUL-0005` (presin şnek valı rulmanı) `15_qaliqlar.csv`-də minimumdadır (3).
Mexanik presin nasazlığını qəbul edib bu rulmanı götürəndə qalıq 2 olur və xəbərdarlıq çıxır.
`test_warehouse.py` bu addımları yoxlayır.

## Başqa fayllara toxunan kiçik dəyişikliklər

- `app/__init__.py`: blueprint qeydiyyatı, `LIVE_MODULES`-ə `anbar`, menyuda xəbərdarlıq sayı.
- `app/fault_pages.py` və `app/templates/faults/detail.html`: kartda "Ehtiyat hissələr" bölməsi.
- `models.py`: `stock_moves` cədvəlinə `qeyd` sütunu. Köhnə lokal bazaya bu sütun avtomatik əlavə olunur, hərəkətlər silinmir.
- `app/static/platform.css`: minimumdan aşağı sətirin rəngi.
