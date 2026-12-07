# Kadr hesabı və növbə qrafiki (C3)

Hazırlayan: T2. Hesab `03_novbe_rejimi.md`-dəki təsdiqlənmiş rejimə əsaslanır: gündə 2 növbə, həftədə 7 gün, 3 briqada (A, B, C).

## Addım 1. Hər növbədə postlarda operatorlar (`06_postlar.csv`)

| Post | Operator | Mənbə |
|---|---|---|
| P01 Xammal qəbulu | 1 | fərz etdik |
| P02 Anbar və yükləmə | 1 | fərz etdik (ortaq post) |
| P03 Yuma və çeşidləmə | 4 | plandan |
| P04 Doğrama və əzmə | 1 | fərz etdik |
| P05 Presləmə | 1 | fərz etdik |
| P06 Filtrasiya | 1 | fərz etdik |
| P07 Pasterizasiya | 1 | fərz etdik |
| P08 Doldurma və bağlama | 1 | fərz etdik |
| P09 Etiket və qablaşdırma | 1 | fərz etdik |
| P11 SCADA və idarəetmə | 1 | fərz etdik |
| **Cəmi** | **13** | |

P10 (laboratoriya, laborant) gündüz postudur, növbəli sayılmır.

## Addım 2. Hər növbədə heyət

- Operatorlar: 13
- Növbə rəisi: 1 (hər növbədə 1)
- Növbə texniklər: 3 (elektrik 1, avtomatika 1, mexanik 1; texniki otaq Z19 post deyil, onları texniklər əhatə edir)
- **Bir növbədə: 17 nəfər**

## Addım 3. Briqada sayı

Növbə 8 saat (I: 08:00–16:00, II: 16:00–24:00), həftəlik norma 40 saat. Mənbə: Azərbaycan Respublikası Əmək Məcəlləsi, maddə 89 (normal iş vaxtı gündə 8 saatdan, həftədə 40 saatdan çox olmamalıdır); məlumat: https://azertag.az/xeber/1954718

- Həftədə örtülməli saat: 2 növbə × 8 saat × 7 gün = 112 saat
- 112 ÷ 40 = 2,8, yuxarı yuvarlaqlaşdırırıq: **3 briqada**

## Addım 4. Növbəli heyət

17 × 3 = **51 nəfər**

## Addım 5. Ehtiyat

Ehtiyat 10% (məzuniyyət, xəstəlik, işdən çıxma üçün). 51 × 0,10 = 5,1, yuxarı yuvarlaqlaşdırırıq: **6 nəfər** (hər briqadaya 2).

## Addım 6. Gündüz heyəti və yekun

| Rol | Say |
|---|---|
| Baş mühəndis | 1 |
| Anbardar | 1 |
| Laborant | 1 |
| Admin | 1 |
| **Gündüz cəmi** | **4** |

**Yekun: 51 + 6 + 4 = 61 nəfər**

## Alternativ: həftədə 5 gün

- 2 × 8 × 5 = 80 saat, 80 ÷ 40 = 2 briqada
- 17 × 2 = 34, ehtiyat 10% = 4, gündüz 4, cəmi **42 nəfər**
- Üstünlük: az kadr. Çatışmazlıq: şənbə və bazar istehsal yoxdur.

## Laboratoriya postu (P10)

Zavod həftədə 7 gün işləyir, laborant isə 1 nəfərdir və gündüz işləyir. Qərar:

- P10 yalnız iş günləri (bazar ertəsi–cümə) I növbədə, 08:00–16:00 işləyir. Həftədə 5 × 8 = 40 saat, yəni 1 laborant kifayətdir.
- Şənbə, bazar və II növbədə laborant olmur. Bu vaxtlarda lab nəzarətini növbə rəisi sadə qeyd şəklində aparır (bax: `10_is_axinlari.md`).
- Kadr dəyişmir: gündüz heyəti 4 nəfər, yekun 61 nəfər.
- Alternativ: P10 həftədə 7 gün I növbədə işləsə, 56 saat ÷ 40 = 1,4, yəni 2 laborant lazımdır (gündüz heyəti 5, cəmi 62).

## Növbə qrafiki

`08_novbe_qrafiki.csv`: 30 gün, 6 günlük dövr. Hər briqada 6 gündən 4-ündə işləyir (2 gün I növbə, 2 gün II növbə), 2 gün istirahət edir. 30 gündə hər briqada 20 növbə işləyir (orta         həftədə ~37 saat). Eyni briqada axşam növbəsindən dərhal səhər növbəsinə düşmür (yoxlanıb).

Qeyd: `13_istifadeciler.csv`-dəki adlar uydurmadır, real şəxslərə aid deyil. Yalnız test və demo üçündür.
