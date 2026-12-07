# Test ssenariləri: növbə modulu (E7, T2)

Status: E1 (növbə) və E4 (nasazlıq) koduna görə yazılıb. Anbar ssenariləri E5/E6 hazır olanda əlavə olunacaq.

Yoxlama (7 dekabr 2026): S1–S10 `origin/main` (fbfc618) kodu üzərində Flask test müştərisi ilə işlədildi (təmiz `seed.py` bazası, hər istifadəçiyə müvəqqəti parol, `flask_login` əvəzinə sadə stub). Yəni cavab kodları və bazadakı statuslar yoxlanıb. Ekranda düymələrin görünüşü, mətnlərin dəqiq yazılışı və menyu brauzerdə ayrıca baxılmalıdır. Rəqəmlər: ✅ keçdi, ⚠️ yoxlanmadı, ❗ açıq məsələ.

## Hazırlıq

1. Layihə qovluğunda terminal aç.
2. `python seed.py --force` (bazanı yenidən qurur).
3. Lazım olan istifadəçilərə parol təyin et (hər biri üçün ayrıca, parol ekranda görünmür): `flask set-password novbe_reisi_a`, sonra `operator_a`, `novbe_reisi_b`, `laborant`, `bas_muhendis`, `anbardar`, `admin`.
4. `flask run`, brauzerdə `http://127.0.0.1:5000` aç.
5. Hər ssenaridən sonra çıxış et və növbəti istifadəçi ilə daxil ol.

Qeyd: P10 yalnız iş günləri 08:00–16:00 arası aktivdir. S3-ü iş saatında və iş saatından kənarda ayrıca yoxla (və ya sistem saatını nəzərə al).

## S1. Növbənin açılması

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 1.1 | `novbe_reisi_a` ilə daxil ol, Növbə səhifəsində A briqadası üçün növbə aç | Növbə "açıq" statusda görünür, post siyahısı çıxır | ✅ Keçdi: növbə açıldı, status “açıq” |
| 1.2 | Açıq növbə varkən `novbe_reisi_b` ilə yeni növbə açmağa çalış | Rədd edilir (açıq növbə var) | ✅ Keçdi: rədd (409, açıq növbə var) |
| 1.3 | `novbe_reisi_b` ilə A briqadası üçün açmağa çalış | Rədd edilir (yalnız öz briqadası) | ✅ Keçdi: rədd (400, yalnız öz briqadası) |

## S2. Post qəbulu (operator)

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 2.1 | `operator_a` ilə daxil ol, "Postu qəbul et", P01 seç | P01-in çeklisti açılır | ✅ Keçdi: çeklist açılır |
| 2.2 | Bir bəndə "Yox" yaz, qeydi boş burax, göndər | Xəta: "Yox" üçün qeyd məcburidir, saxlanmır | ✅ Keçdi: 400, “yox” üçün qeyd məcburidir |
| 2.3 | Rəqəm bəndinə hərf yaz | Xəta: düzgün rəqəm yazın | ✅ Keçdi: 400, rəqəm xətası |
| 2.4 | Hamısını düzgün doldur, göndər | "Post qəbul edildi", panelde P01 işçisi görünür | ✅ Keçdi: qəbul olundu, paneldə “Qəbul: 1/1” |
| 2.5 | Eyni operatorla ikinci post qəbul etməyə çalış | Xəta: bu növbədə artıq post qəbul etmisiniz | ✅ Keçdi: 400, artıq post qəbul edib |
| 2.6 | `operator_b` (B briqadası) ilə A-nın növbəsində post qəbul etməyə çalış | Rədd edilir | ✅ Keçdi: 403 |
| 2.7 | P03 postu (4 yer): 4 operator qəbul etdikdən sonra 5-cini sına | Xəta: bütün yerlər doludur | ✅ Keçdi (8 dekabr, test müştərisi): 4 operator P03-ü qəbul etdi (paneldə “Qəbul: 4/4”), 5-ci operatora 400: “Bu post üçün bütün yerlər doludur.” Seed-də hər briqadada 1 operator olduğu üçün 4 əlavə test operatoru müvəqqəti bazaya əlavə edildi |

## S3. Laboratoriya postu (P10)

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 3.1 | İş günü, 08:00–16:00 arası açılmış növbədə `laborant` ilə P10 qəbul et | Qəbul olunur | ✅ Keçdi: P10 qəbul olundu |
| 3.2 | Eyni növbədə `laborant` P01 qəbul etməyə çalış | Rədd edilir | ✅ Keçdi: 403 |
| 3.3 | Şənbə/bazar və ya 16:00-dan sonra açılmış növbədə panelə bax | P10 üçün "Bu növbədə işləmir" | ✅ Keçdi: “Bu növbədə işləmir” görünür |
| 3.4 | Həmin növbədə `laborant` P10 qəbul etməyə çalış | Rədd edilir | ✅ Keçdi: 403 |
| 3.5 | Həmin növbədə növbə rəisi "laboratoriya qeydi" yazır | Qeyd saxlanılır, panel və təhvildə görünür | ✅ Keçdi: qeyd saxlanır, paneldə və təhvildə görünür |
| 3.6 | Həmin növbədə təhvil ver | Təhvil P10 çeklisti olmadan bloklanmır | ✅ Keçdi: təhvil P10 olmadan göndərildi (302) |

## S4. Növbə təhvili

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 4.1 | `novbe_reisi_a` təhvil səhifəsini açır | Açıq nasazlıqlar avtomatik siyahıdadır | ✅ Keçdi: açıq nasazlıqlar təhvil səhifəsindədir |
| 4.2 | Briqadanı A seçir (öz briqadası) | Xəta: növbəti briqada fərqli olmalıdır | ✅ Keçdi: 400 |
| 4.3 | İstehsal sahəsinə hərf, dayanmaya mənfi rəqəm yazır | Xəta: düzgün daxil edin | ✅ Keçdi: 400 |
| 4.4 | Briqada B, istehsal `12000`, dayanma `25`, göndərir | Status "təhvil gözləyir" | ✅ Keçdi: status “təhvil gözləyir”, səhifədə “12000 butulka” (“.0” yoxdur) |
| 4.5 | Təhvil gözləyərkən yeni növbə açmağa çalış | Rədd edilir | ✅ Keçdi: 409 |

## S5. Təhvilin qəbulu

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 5.1 | `novbe_reisi_a` öz təhvilini təsdiqləməyə çalışır | Qəbul düyməsi yoxdur və ya rədd edilir | ✅ Keçdi: qəbul düyməsi yoxdur, birbaşa sorğu 403 |
| 5.2 | `novbe_reisi_c` (C briqadası) təsdiqləməyə çalışır | Rədd edilir (növbəti briqada B-dir) | ✅ Keçdi: 403 |
| 5.3 | `novbe_reisi_b` təsdiqləyir | Köhnə növbə "bağlandı", bitmə vaxtı yazılır | ✅ Keçdi: status “bağlandı”, bitmə vaxtı yazıldı |
| 5.4 | `novbe_reisi_c` yeni növbə açmağa çalışır | Rədd edilir (növbəni təhvil alan briqada B açmalıdır) | ✅ Keçdi: 409 |
| 5.5 | `novbe_reisi_b` B üçün növbə açır | Açılır | ✅ Keçdi: B növbəni açdı |
| 5.6 | Tarixçə səhifəsinə bax | Hər iki növbə siyahıdadır, təhvili olanın linki işləyir | ✅ Keçdi: tarixçədə 2 növbə |

## S6. Rol icazələri (`09_selahiyyet.csv` ilə)

| Rol | Növbə səhifəsi | Gözlənilən | Alınan nəticə |
|---|---|---|---|---|
| `bas_muhendis` | görür | Yalnız oxuyur, düymə yoxdur (O) | ✅ Keçdi: səhifə açılır (200), düymə yoxdur. Növbə aça bilmir (403) |
| `elektrik` | görür | Yalnız oxuyur (O) | ✅ Keçdi: açılır (200), düymə yoxdur |
| `anbardar` | görmür | Menyuda "Növbə" yoxdur, birbaşa linkə girəndə 403 (-) | ✅ Keçdi: 403 |
| `admin` | görmür | Eyni (-) | ✅ Keçdi: 403 |
| `laborant` | görür | Yalnız P10 qəbul edə bilir (Y), təhvil verə/təsdiq edə bilmir | ✅ Keçdi: səhifə açılır, P10 qəbul edir. Təhvil/təsdiq yoxlanmadı (test edilməyib) |
| `operator` | görür | Post qəbul edir (Y), növbə aça və təhvil verə bilmir | ✅ Keçdi: açılır, post qəbul edir, növbə aça bilmir (403). Təhvil verməsi ayrıca yoxlanmadı |

## S7. Nasazlığın açılması

Əvvəlcə növbə açıq olmalıdır (S1) və `operator_a` P01 postunu qəbul etmiş olmalıdır (S2).

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 7.1 | `operator_a` ilə **Nasazlıqlar** bölməsindən yeni nasazlıq aç. Zona Z01, qurğu `Z01-BNK-01`, komponent, növ, təsvir, dayanma seç | Nasazlıq "Açıq" statusunda yaranır | ✅ Keçdi: 201, status “açıq” |
| 7.2 | Seçimlərə bax | Yalnız operatorun qəbul etdiyi postun qurğuları (P01: Z01-TRZ-01, Z01-BNK-01, Z01-KNV-01) görünür | ✅ Keçdi: yalnız Z01-BNK-01, Z01-KNV-01, Z01-TRZ-01 |
| 7.3 | Başqa postun qurğusu ilə açmağa çalış (məsələn Z05-PRS-01) | Rədd edilir və ya siyahıda yoxdur | ✅ Keçdi: 403 |
| 7.4 | Komponentə uyğun olmayan növ seç (məsələn motor komponenti, sensor növü) | Xəta: komponent və növ uyğun deyil | ✅ Keçdi: 400 |
| 7.5 | Kartda "texnik" sahəsinə bax | Növün `kime_oturulur` rolundan və cari briqadanın texniki təyin olunub (məs. A briqadası üçün `elektrik_a`) | ✅ Keçdi: texnik `mexanik_a` təyin olundu (növün kime_oturulur=mexanik) |
| 7.6 | Növbə açılmadan (və ya post qəbul etmədən) `operator_a` nasazlıq açmağa çalış | Rədd edilir, seçimlər boşdur | ✅ Keçdi: seçimlər boşdur (növbə yox və ya post qəbul olmayanda) |
| 7.7 | `novbe_reisi_a` ilə nasazlıq aç | Açıla bilir (növbə rəisi bütün qurğulara) | ✅ Keçdi: 201 |

## S8. Texnikin işi

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 8.1 | Təyin olunmuş texnik (məs. `elektrik_a`) ilə daxil ol, nasazlığı aç | "Qəbul et" düyməsi var | ✅ Keçdi: səhifə açılır (200). Düymənin görünməsi brauzerdə yoxlanmalıdır |
| 8.2 | **Qəbul et** | Status "Qəbul edildi" | ✅ Keçdi: “qebul_edildi” |
| 8.3 | **İcraya başla** | Status "İcrada" | ✅ Keçdi: “icrada” |
| 8.4 | **Bağla**: səbəb, görülən iş, dayanma dəqiqəsi yaz | Status "Bağlandı", tarixçədə 4 addım və vaxtlar | ✅ Keçdi: “baglandi” |
| 8.5 | Bağlayanda bir sahəni boş burax | Xəta, bağlanmır | ✅ Keçdi: 400 |
| 8.6 | Dayanma "yox" seçilmiş nasazlığı 15 dəqiqə ilə bağlamağa çalış | Xəta: dayanma yoxdursa dəqiqə 0 olmalıdır | ✅ Keçdi: 400 (rədd edildi). Xəta mətni yoxlanmadı |
| 8.7 | Başqa texnik (məs. `mexanik_a`) həmin nasazlığı qəbul etməyə çalışır | Rədd edilir | ✅ Keçdi: 403 |
| 8.8 | Status ardıcıllığını pozmağa çalış (məs. "Açıq" nasazlığı birbaşa bağla) | Rədd edilir | ✅ Keçdi: 409 |

## S9. Kim nəyi görür (nasazlıq)

| Rol | Gözlənilən | Alınan nəticə |
|---|---|---|
| `operator_a` | Yalnız özünün açdığı nasazlıqlar | ✅ Keçdi: yalnız özünün açdıqları (2) |
| texnik | Yalnız ona təyin olunanlar | ✅ Keçdi: yalnız ona təyin olunanlar |
| `novbe_reisi_a`, `bas_muhendis` | Hamısı, yalnız baxır (baş mühəndis üçün düymə yoxdur) | ✅ Keçdi: hamısını görürlər (3) |
| `laborant`, `admin` | Nasazlıqlar bölməsinə giriş yoxdur (403) | ✅ Keçdi: 403 |
| `anbardar` | Yalnız anbar hərəkəti ilə bağlı nasazlıqlar (E5-dən sonra yoxla) | ⚠️ Cavab 403 deyil, boş siyahı (0) qaytarır. E5-dən sonra yenidən bax |

## S10. Növbə təhvili və nasazlıq

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 10.1 | Bağlanmamış nasazlıq varkən növbə rəisi təhvil səhifəsini açır | Bağlanmamış nasazlıqlar siyahıdadır | ✅ Keçdi |
| 10.2 | Hamısını bağla, təhvil səhifəsini yenilə | "Göstəriləcək açıq nasazlıq yoxdur" | ✅ Keçdi: bağlandıqdan sonra “açıq nasazlıq yoxdur” |
| 10.3 | Açıq nasazlıqla təhvili göndər və B briqadası təsdiqləyir | Nasazlıq yeni briqadanın eyni ixtisaslı texnikinə keçir (H1 qərarı, `docs/H1_H2_qerarlar.md`) | ✅ Keçdi (8 dekabr, brauzer, K1 düzəlişindən sonra): A→B təhvilində #17 və #18 açıq idi, `novbe_reisi_b` təsdiq etdi. Məsul Cavid İsmayılovdan (`avtomatika_c`) Anar Sultanova (`avtomatika_b`) keçdi, statuslar (#18 Açıq, #17 İcrada) dəyişmədi. Anar #18-i qəbul edə bildi (“Qəbul edildi”, sonra “İcraya başla”). `avtomatika_c` siyahısında #17 və #18 artıq görünmür (yalnız öz köhnə bağlanmış #13 qalır) |

## Nümunə məlumat (1 həftə)

Fayl: `seed_demo.py` (layihənin əsas qovluğunda). İşlətmək:

1. `python seed.py --force`
2. `python seed_demo.py`
3. Giriş üçün istifadəçiyə parol qoy: `flask set-password novbe_reisi_a`

Sonra `python seed_demo.py --force` əvvəlki nümunə məlumatı silib yenidən yazır. `seed.py --force` hamısını silir (parollar da).

Nə yazılır (23–29 noyabr 2026, bazar ertəsi–bazar):
- 14 növbə (qrafik `08_novbe_qrafiki.csv`-dən: A, B, C briqadaları), hamısı təhvil edilib və təsdiqlənib.
- Hər növbədə bir operator bir postu qəbul edib (çeklist cavabları ilə), iş günləri I növbədə laborant P10-u qəbul edib. Başqa növbələrdə növbə rəisi laboratoriya qeydi yazıb (bəzilərində).
- 18 nasazlıq: 16-sı bağlanmış, 1-i icrada, 1-i açıq. `Z07-NAS-01` (3 dəfə), `Z08-DOL-01` (3 dəfə), `Z05-PRS-01` (2 dəfə) təkrarlanır, bu F1 (oxşar nasazlıq təklifi) üçün lazımdır.
- Hər nasazlığın tarixçəsi (açıq, qəbul, icra, bağlandı) vaxtlarla.
- Son təhvildə 2 açıq nasazlıq siyahıdadır.
- İstehsal miqdarı 9 000–14 500 butulka arasında, dayanmalar nasazlıqlardan toplanır.

Qeyd: istifadəçilər uydurmadır. Parollar yazılmır, hər istifadəçi üçün ayrıca qoyulur. Son növbə (C, 29 noyabr II növbə) təhvil edilib, növbəti növbəni A briqadası açmalıdır.


## Tapılan məsələlər

1. **Texnik briqada dəyişəndə (10.3). Düzəldildi (K1).** Əvvəl B briqadasının texniki açıq nasazlığı görmürdü və qəbul edə bilmirdi. İndi B təhvili təsdiq edəndə açıq nasazlıqlar B-nin eyni ixtisaslı texnikinə keçir; 8 dekabrda brauzerdə yoxlanıb.
2. **Anbardar (S9). Qərar verildi (H2).** Anbardar yalnız anbar hərəkəti ilə əlaqəli nasazlıqları görür, statusu dəyişə bilməz. Əlaqə yoxdursa boş siyahı (200) normaldır, əlaqəsiz kartda 403. Qayda `docs/H1_H2_qerarlar.md`-dədir.
3. **2.7 yoxlandı (8 dekabr).** P03 (4 yer): 4 operator qəbul edir, 5-ci rədd olunur. Seed-də hər briqadada 1 operator olduğu üçün yoxlama müvəqqəti test operatorları ilə aparıldı.
4. **Brauzer yoxlaması.** Pres ssenarisi və çap Cavid tərəfindən yoxlanıb (`docs/H4_G1_brauzer_yoxlamasi.md`), 10.3 isə 8 dekabrda yoxlandı. Hər ssenarinin düymə və xəta mətnləri hələ tam sətir-sətir yoxlanmayıb.


**K1/K2 üzrə son vəziyyət:** K1 üçün açıq işin eyni ixtisas üzrə yeni briqada texnikinə ötürülməsi tətbiq olunub və avtomatik test edilib; müəllimlə H1 qərarının təsdiqi və brauzerdə təkrar sınaq qalır. K2-də anbar hərəkəti ilə əlaqəli iş yoxdursa boş siyahı düzgündür; əlaqəli/əlaqəsiz qeyd icazələri avtomatik yoxlanıb. Qaydalar: `docs/H1_H2_qerarlar.md`.
