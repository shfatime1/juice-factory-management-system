# A1 — Başlanğıc razılaşması

Qrup meyvə şirəsi zavodu konsepti üzrə işləyir. Zonalar, material axını, operator postları, qurğular və ehtiyat hissələri platformanın strukturunu təşkil edir. Zavodun sxemi və zona kartları [izahlı planda](plan.html) göstərilir.

## Rol bölgüsü

| Rol | Tələbə | Cavabdeh olduğu iş və ilk tapşırıq |
| --- | --- | --- |
| T1 | Aysu | Zavod strukturu və operator postları. B1 — zona reyestri və proses axını. |
| T2 | Mehman | Kadrlar, növbələr və səlahiyyətlər. B2 — vəzifələr, təşkilati sxem və növbə rejimi. |
| T3 | Ləman | Qurğular, komponentlər, anbar və nasazlıq kataloqu. B3 — qurğu siyahısı və kritiklik. |
| T4 | Fatimə | Flask tətbiqi, SQLite bazası, CSV idxalı və giriş. B4 — repo və tətbiq skeleti. |
| T5 | Cavidan | Ekranlar, planın platformaya qoşulması və oxşar nasazlıq axtarışı. B5 — ekran siyahısı və eskizlər. |

## Vahid kodlar və məlumat mənbələri

| Obyekt | Kod formatı | Nümunə |
| --- | --- | --- |
| Zona | `Z` və iki rəqəm | `Z05` |
| Operator postu | `P` və iki rəqəm | `P05` |
| Qurğu | Zona kodu, qurğu tipi və sıra nömrəsi | `Z05-PRS-01` |
| Komponent | Qurğu kodu, komponent kateqoriyasının qısaltması və sıra nömrəsi | `Z05-PRS-01-M01` |
| Ehtiyat hissəsi | `SP`, kateqoriya və dörd rəqəm | `SP-MOT-0001` |
| Vəzifə | Sabit qısa kod | `OPER`, `NOV_REIS`, `BAS_MUH` |

Kodlar öz siyahısında unikaldır. Digər fayllar həmin kodlara istinad edir. Bir kodla tanınan obyekt üçün növbəti faylda eyni kod işlədilir.

Struktur cədvəlləri `docs/` qovluğunda UTF-8 CSV kimi saxlanılır və `seed.py` ilə bazaya yüklənir. Ölçü, texniki göstərici və sayların mənbəyi və ya hesablanma səbəbi göstərilir. Təsdiqlənməmiş göstəricilər mənbə sahəsində `fərziyyə` kimi qeyd olunur. Zona, post və qurğu məlumatları dəyişəndə izahlı plan da CSV-lərlə tutuşdurulur.

## Texnologiya və mərhələlər

Platforma Python 3, Flask, Flask-Login və SQLite ilə işləyir. İnterfeys HTML, Jinja, CSS və JavaScript ilə hazırlanır. İşə salma qaydası [README](../README.md) faylındadır. [Ortaq GitHub reposu](https://github.com/shfatime1/juice-factory-management-system) komandanın iş fayllarını saxlayır.

D5-də qrup və mentor struktur məlumatlarını və idxal nəticəsini yoxlayır. Mentor struktur v1.0-ı təsdiqlədikdən sonra həmin versiya `struktur-v1.0` Git etiketi ilə qeyd olunur və platforma mərhələsi davam edir.
