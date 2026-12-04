# B5 — Ekran siyahısı və eskizlər

`[Düymə]` istifadəçi əməlini, `▾` seçim siyahısını göstərir. `Z05`, `P05` və `Z05-PRS-01` repodakı zona, post və qurğu kodlarıdır. Ekranların rol bölgüsü [C2 səlahiyyət matrisinə](../09_selahiyyet.csv) və [iş axınlarına](../10_is_axinlari.md) əsaslanır.

## 01. Giriş

**Kim görür** — Bütün istifadəçilər.

```text
Şirə zavodu platforması
İstifadəçi adı [________________]
Parol          [________________]
                          [Daxil ol]
Xəta olduqda: istifadəçi adı və ya parol yanlışdır.
```

## 02. Ana panel

**Kim görür** — Daxil olmuş bütün istifadəçilər. Menyu və qısa yollar rola görə göstərilir.

```text
Şirə zavodu | Ad soyad · Rol                          [Çıxış]
[Ana panel] [Rola uyğun bölmələr…]
Cari növbə və ya rola aid açıq işlər
[Əsas əməl] [İkinci əməl]
```

| Rol | Ana paneldə qısa yollar |
| --- | --- |
| Proses operatoru | Növbəni qəbul et, nasazlıq aç, öz postuna bax |
| Növbə rəisi | Cari növbəyə bax, növbəni təhvil ver və ya qəbul et, nasazlıq aç |
| Mexanik, elektrik, avtomatika mühəndisi | Mənim nasazlıqlarım, qurğu axtar |
| Anbardar | Qalıqlara bax, mədaxil et, hərəkət tarixçəsinə bax |
| Laborant | P10 laboratoriya çeklistini doldur, növbəyə və zavod planında laboratoriya zonasına bax |
| Baş mühəndis | İdarə panelinə, aktiv nasazlıqlara və anbar xəbərdarlıqlarına bax |
| Sistem administratoru | Hesabların və rolların idarə edilməsi. Bu modul ayrıca dəqiqləşdirilir. |

## 03. Növbə qəbulu və çeklist

**Kim görür** — Proses operatoru öz postunun, laborant isə P10 laboratoriya postunun çeklistini doldurur. Növbə rəisi cari növbədə kimlərin hansı postda olduğunu və çeklist vəziyyətini görür.

```text
Növbə qəbulu | Briqada · Tarix · Başlama saatı
Post [P05 · Presləmə postu ▾]
Çeklist bəndi                        Cavab       Qeyd
Pres 1 işləyir (Z05-PRS-01)          [Hə] [Yox]  [__________]
Z20-yə çıxarılan konteyner sayı      [____] ədəd
[Növbəni qəbul et]                   [Tarixçə]
```

Çeklist bəndləri və vahidlər seçilmiş postdan gəlir. “Yox” cavabında qeyd məcburidir. Rəqəm tələb edən bənddə ölçü vahidi göstərilir.

## 04. Növbə təhvili

**Kim görür** — Cari növbə rəisi təhvili göndərir. Növbəti növbə rəisi təhvili görür və təsdiqləyir.

```text
Növbə təhvili | Cari briqada → Növbəti briqada
İstehsal miqdarı [____] butulka  Dayanmalar [____] dəq
Açıq nasazlıqlar (sistem əlavə edir)        [Karta bax]
Yarımçıq işlər [___________________________________]
Növbəti növbəyə qeyd [______________________________]
[Təhvil ver] / [Təhvili qəbul et]              [Tarixçə]
```

Əsas düymə təhvilin vəziyyətinə və istifadəçinin növbəsinə görə dəyişir. Təhvil qəbul edilənədək yeni növbə açılmır. İstehsal miqdarı və dayanma dəqiqəsi məcburidir. Açıq nasazlıqları sistem əlavə edir. Yarımçıq işlər və növbəti növbəyə qeyd ixtiyaridir.

## 05. Nasazlıqlar

**Kim görür** — Operator öz açdığı qeydləri, texniki heyət ona yönləndirilən işləri, növbə rəisi və baş mühəndis açıq nasazlıqları görür. Anbardar ehtiyat hissə hərəkəti üçün aidiyyəti nasazlığı görə bilir.

```text
Nasazlıqlar                                 [Nasazlıq aç]
[Mənim işlərim] [Status ▾] [Zona ▾] [Qurğu ▾] [Axtar]
Kod | Qurğu | Status | Məsul | Açılma vaxtı | [Karta bax]
```

“Nasazlıq aç” düyməsini proses operatoru və növbə rəisi görür. Operator öz postu üzrə, növbə rəisi isə ayrıca postu olmayan zonalarda da nasazlıq aça bilir.

## 06. Nasazlıq kartı

**Kim görür** — Proses operatoru və növbə rəisi nasazlıq aça bilir. Təyin edilmiş mexanik, elektrik və ya avtomatika mühəndisi işi qəbul edir və bağlayır. Növbə rəisi və baş mühəndis gedişatı izləyir. Anbardar bağlı anbar hərəkətini görə bilir.

```text
Nasazlıq kartı | Kod · Status · Məsul · Açılma vaxtı
Zona [Z05 ▾] → Qurğu [Z05-PRS-01 ▾] → Komponent [▾]
Nasazlıq növü [Kataloq ▾]   Dayanma var? [Hə] [Yox]
Təsvir [___________________________________________]
[Nasazlığı aç]

Oxşar bağlı nasazlıqlar (F1)       [Mənbə karta bax]
Ehtiyat hissələr                    [Hissə götür]
[Qəbul et] → [İcraya başla] → [Bağla]
Bağlama zamanı: səbəb · görülən iş · dayanma dəqiqəsi
```

Qəbul, icra və bağlama düymələrinin görünməsi statusdan və roldan asılıdır. Oxşar hallar bölməsində nəticələrin həlli və mənbə kartına keçid göstərilir.

## 07. Anbar qalıqları

**Kim görür** — Anbardar və baş mühəndis. Texniki heyət ehtiyat hissə seçərkən müvafiq qalığı görə bilir.

```text
Anbar qalıqları                        [Hərəkət tarixçəsi]
[Material kodu və ya adı ilə axtar] [Yalnız aşağı qalıq]
Kod | Material | Qalıq | Vahid | Minimum | Rəf | Vəziyyət
                                             [Mədaxil et]
```

Minimumdan aşağı qalıq qırmızı rənglə və “Minimumdan aşağı” mətni ilə göstərilir. Qalıq anbar hərəkətlərindən hesablanır.

## 08. Anbar hərəkəti

**Kim görür** — Anbardar mədaxil və inventar düzəlişi edir, tarixçəni görür. Təyin edilmiş mexanik, elektrik və ya avtomatika mühəndisi nasazlıq kartından məxaric edir. Baş mühəndis hərəkətlərə baxa bilir.

```text
Anbar hərəkəti
Növ [Mədaxil / Məxaric / İnventar düzəlişi ▾]
Material [Kod və ya ad ▾]    Mövcud qalıq: …
Miqdar [____] [vahid]        Qeyd [__________________]
Nasazlıq [kartdan avtomatik] (məxaric zamanı)
[Yadda saxla] [Ləğv et]
Tarixçə: Vaxt | Növ | Material | Miqdar | Kim | Nasazlıq
```

Qalıq minimumdan aşağı düşdükdə anbardar və baş mühəndis xəbərdarlıq alır.

## 09. Struktur

**Kim görür** — Baş mühəndis, növbə rəisi, texniki heyət və işinə aid struktur məlumatına baxan operator. Anbardar komponentin ehtiyat koduna və qalığına baxa bilir.

```text
Struktur                       [Tag və ya adla axtar]
[Z05 · Presləmə] → [Z05-PRS-01 · Pres] → [Komponent]
Komponent kartı
Kod | Kateqoriya | Texniki atributlar | Mənbə
Ehtiyat hissə kodu | Qalıq                [Qurğuya qayıt]
```

## 10. Zavod planı

**Kim görür** — Daxil olmuş istifadəçilər. Nasazlıq və növbə detallarına keçid rola görə göstərilir.

```text
Zavod planı                                    [Postları göstər]
İnteraktiv xəritə: [Z04] [Z05 · P05] [Z06] …
Seçilmiş zona: Z05 · Presləmə
Funksiya | Gigiyena sinfi | Operator postları | Qurğular
[Strukturda aç]                 [Açıq nasazlıqlara bax]
```

D3 üçün zona kartları CSV ilə tutuşdurulur. Yeri məlum olan postlar nöqtə ilə göstərilir. Yeri təsdiqlənməyən post kartda ayrıca qeyd edilir. E8-də xəritəyə canlı vəziyyət və növbədəki operator əlavə olunur.

## 11. İdarə paneli

**Kim görür** — Baş mühəndis.

```text
İdarə paneli                            [Cari növbə ▾]
Növbədə kim var?    | Açıq nasazlıqlar (kritikliyə görə)
Zonalar üzrə dayanma | Anbar və qayda xəbərdarlıqları
[Növbəyə bax] [Nasazlıqlara bax] [Anbara bax] [Planı aç]
```

## Növbə ekranlarının E1 ilə birləşdirilməsi

E2 şablonları C2 iş axınına və D5 rəyində təsdiqlənən qərarlara əsaslanır. Aşağıdakı sahə adları E1-i hazırlayanlarla dəqiqləşdirilir.

| Şablon | E1-dən gözlənilən məlumat |
| --- | --- |
| `shifts/panel.html` | `shift` (briqada, başlama vaxtı, status), `assignments` (post, işçi, çeklist vəziyyəti), rola uyğun `actions` (etiket və URL) |
| `shifts/checklist.html` | Rola uyğun `posts` (laborant üçün P10), `selected_post`, `items` (`07_ceklist.csv` sahələri və varsa `answer`, `note`), `checklist_url` və `submit_url` |
| `shifts/handoff.html` | `handoff` (cari və növbəti briqada, butulka sayı, dayanma, yarımçıq iş və qeyd), sistemdən gələn `open_faults`, mərhələ və rola uyğun `submit_url` və ya `accept_url` |
| `shifts/history.html` | İstifadəçinin görə bildiyi `shifts` (briqada, başlama, bitmə, status və varsa təhvil URL-i) |

Çeklist forması `post_kodu` və hər bənd üçün `cavab_<sira>`, “Hə/Yox” bəndlərində isə `qeyd_<sira>` göndərir. Təhvil forması `istehsal_miqdari` (mənfi olmayan tam butulka sayı), `dayanma_deqiqesi`, `yarimciq_isler` və `novbeti_novbeye_qeyd` göndərir. E1 postu, səlahiyyətləri, məcburi sahələri və növbənin vəziyyətini serverdə yoxlayır. Forma xətası olduqda şablona `error` və daxil edilmiş dəyərlər qaytarılır.
 test istifadəçilərinin adları (13_istifadeciler.csv) uydurmadır, real şəxslərə aid deyil.
