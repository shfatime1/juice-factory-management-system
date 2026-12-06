# E5, E6 və F5: anbar modulu (T3)

Kod: `app/warehouse.py`, şablonlar `app/templates/anbar/`, testlər `tests/test_warehouse.py`.

## E5: Anbar qalıqları

- **Hərəkət cədvəli** `stock_moves`. Növlər:

  | `nov` | İşarə | Mənası |
  |---|---|---|
  | `ilkin_qaliq` | + | başlanğıc qalıq, `seed.py` `15_qaliqlar.csv`-dən yazır |
  | `medaxil` | + | anbara daxil olan hissə |
  | `mexaric` | − | anbardan götürülən hissə (E6-da nasazlıq kartından) |
  | `inventar` | + və ya − | sayımdan sonra düzəliş |

- **Qalıq ayrıca saxlanmır**: `qalıq = SUM(stock_moves.miqdar)` hər material üzrə (`balances()`).
- **Qalıqlar ekranı** `/anbar/`: material, ad, qalıq, vahid, min, max, rəf. Minimumdan aşağı olan sətir qırmızıdır.
  Axtarış və "yalnız minimumdan aşağı" filtri var.
- Görmə hüququ `09_selahiyyet.csv`-dəki `anbar` sütunundandır: baş mühəndis `O`, texniklər `Y`, anbardar `T`.
  Operator, növbə rəisi və laborant anbarı görmür.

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

## F5: Anbar hesabatı

Səhifə: `/anbar/hesabat` (anbar səhifəsindəki "Anbar hesabatı" linki). Görmə hüququ anbar modulu ilə eynidir.

- **Sifariş siyahısı**: qalığı minimumdan aşağı olan hissələr; sifariş miqdarı = `max_qaliq − qalıq`.
  Qalıq E5-dəki kimi hərəkətlərin cəmidir, ona görə siyahı həmişə qalıqlarla üst-üstə düşür (`order_list()`).
- **Sərfiyyat**: məxaric hərəkətləri hissə və qurğu üzrə qruplaşdırılır: hansı hissə, nə qədər, hansı qurğuya,
  neçə nasazlıq üçün (`consumption()`). Mədaxil və inventar sərfiyyata düşmür. Başlama və bitmə tarixi ilə süzülür.
- "Çap et" düyməsi səhifəni menyu və filtrlər olmadan çap edir.
- Testlər: `tests/test_warehouse_report.py`.

## Demo ssenarisi (addım 4–5)

`SP-RUL-0005` (presin şnek valı rulmanı) `15_qaliqlar.csv`-də minimumdadır (3).
Mexanik presin nasazlığını qəbul edib bu rulmanı götürəndə qalıq 2 olur və xəbərdarlıq çıxır.
`tests/test_warehouse.py` bu addımları yoxlayır.

## Başqa fayllara toxunan kiçik dəyişikliklər (E5)

- `app/__init__.py`: anbar blueprint-inin qeydiyyatı və `LIVE_MODULES`-ə `anbar`.
- `app/static/platform.css`: minimumdan aşağı sətirin rəngi.

## Başqa fayllara toxunan kiçik dəyişikliklər (E6)

- `app/__init__.py`: menyuda anbardar və baş mühəndis üçün xəbərdarlıq sayı.
- `app/fault_pages.py` və `app/templates/faults/detail.html`: kartda "Ehtiyat hissələr" bölməsi.
- `models.py`: `stock_moves` cədvəlinə `qeyd` sütunu. Köhnə lokal bazaya bu sütun avtomatik əlavə olunur, hərəkətlər silinmir.
