# E5 və E6: anbar modulu (T3)

Kod: `app/warehouse.py`, şablonlar `app/templates/anbar/`, testlər `test_warehouse.py`.

## E5: Anbar qalıqları

- **Hərəkət cədvəli** `stock_moves`. Növlər:

  | `nov` | İşarə | Mənası |
  |---|---|---|
  | `ilkin_qaliq` | + | başlanğıc qalıq, `seed.py` `15_qaliqlar.csv`-dən yazır |
  | `medaxil` | + | anbara daxil olan hissə |
  | `mexaric` | − | anbardan götürülən hissə |
  | `inventar` | + və ya − | sayımdan sonra düzəliş |

- **Qalıq ayrıca saxlanmır**: `qalıq = SUM(stock_moves.miqdar)` hər material üzrə (`balances()`).
- **Qalıqlar ekranı** `/anbar/`: material, ad, qalıq, vahid, min, max, rəf. Minimumdan aşağı olan sətir qırmızıdır.
  Axtarış və "yalnız minimumdan aşağı" filtri var.
- Görmə hüququ `09_selahiyyet.csv`-dəki `anbar` sütunundandır: baş mühəndis `O`, texniklər `Y`, anbardar `T`.
  Operator, növbə rəisi və laborant anbarı görmür.

## Başqa fayllara toxunan kiçik dəyişikliklər (E5)

- `app/__init__.py`: anbar blueprint-inin qeydiyyatı və `LIVE_MODULES`-ə `anbar`.
- `app/static/platform.css`: minimumdan aşağı sətirin rəngi.
