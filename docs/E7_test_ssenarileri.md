# Test ssenariləri: növbə, nasazlıq və anbar (E7)

Ssenarilərdəki `Yoxlanmayıb` qeydi həmin addımın əl ilə icra nəticəsinin hələ qeyd edilmədiyini bildirir. Avtomatik yoxlamaların faktiki nəticələri ayrıca bölmədədir; əl ilə yoxlandıqdan sonra cədvəldə nəticəni yeniləyin.

## Hazırlıq

1. Layihə qovluğunda terminal aç.
2. Əl ilə sınaq üçün ayrıca test mühiti və bazası hazırlayın. Mövcud şəxsi bazanı `--force` ilə əvəz etməyin.
3. Lazım olan istifadəçilərə parol təyin et (hər biri üçün ayrıca, parol ekranda görünmür): `flask set-password novbe_reisi_a`, sonra `operator_a`, `novbe_reisi_b`, `laborant`, `bas_muhendis`, `anbardar`, `admin`.
4. `flask run`, brauzerdə `http://127.0.0.1:5000` aç.
5. Hər ssenaridən sonra çıxış et və növbəti istifadəçi ilə daxil ol.

Qeyd: P10 yalnız iş günləri 08:00–16:00 arası aktivdir. S3-ü iş saatında və iş saatından kənarda ayrıca yoxla (və ya sistem saatını nəzərə al).

## S1. Növbənin açılması

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 1.1 | `novbe_reisi_a` ilə daxil ol, Növbə səhifəsində A briqadası üçün növbə aç | Növbə "açıq" statusda görünür, post siyahısı çıxır | Yoxlanmayıb |
| 1.2 | Açıq növbə varkən `novbe_reisi_b` ilə yeni növbə açmağa çalış | Rədd edilir (açıq növbə var) | Yoxlanmayıb |
| 1.3 | `novbe_reisi_b` ilə A briqadası üçün açmağa çalış | Rədd edilir (yalnız öz briqadası) | Yoxlanmayıb |

## S2. Post qəbulu (operator)

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 2.1 | `operator_a` ilə daxil ol, "Postu qəbul et", P01 seç | P01-in çeklisti açılır | Yoxlanmayıb |
| 2.2 | Bir bəndə "Yox" yaz, qeydi boş burax, göndər | Xəta: "Yox" üçün qeyd məcburidir, saxlanmır | Yoxlanmayıb |
| 2.3 | Rəqəm bəndinə hərf yaz | Xəta: düzgün rəqəm yazın | Yoxlanmayıb |
| 2.4 | Hamısını düzgün doldur, göndər | "Post qəbul edildi", panelde P01 işçisi görünür | Yoxlanmayıb |
| 2.5 | Eyni operatorla ikinci post qəbul etməyə çalış | Xəta: bu növbədə artıq post qəbul etmisiniz | Yoxlanmayıb |
| 2.6 | `operator_b` (B briqadası) ilə A-nın növbəsində post qəbul etməyə çalış | Rədd edilir | Yoxlanmayıb |
| 2.7 | P03 postu (4 yer): 4 operator qəbul etdikdən sonra 5-cini sına | Xəta: bütün yerlər doludur | Yoxlanmayıb |

## S3. Laboratoriya postu (P10)

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 3.1 | İş günü, 08:00–16:00 arası açılmış növbədə `laborant` ilə P10 qəbul et | Qəbul olunur | Yoxlanmayıb |
| 3.2 | Eyni növbədə `laborant` P01 qəbul etməyə çalış | Rədd edilir | Yoxlanmayıb |
| 3.3 | Şənbə/bazar və ya 16:00-dan sonra açılmış növbədə panelə bax | P10 üçün "Bu növbədə işləmir" | Yoxlanmayıb |
| 3.4 | Həmin növbədə `laborant` P10 qəbul etməyə çalış | Rədd edilir | Yoxlanmayıb |
| 3.5 | Həmin növbədə növbə rəisi "laboratoriya qeydi" yazır | Qeyd saxlanılır, panel və təhvildə görünür | Yoxlanmayıb |
| 3.6 | Həmin növbədə təhvil ver | Təhvil P10 çeklisti olmadan bloklanmır | Yoxlanmayıb |

## S4. Növbə təhvili

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 4.1 | `novbe_reisi_a` təhvil səhifəsini açır | Açıq nasazlıqlar avtomatik siyahıdadır | Yoxlanmayıb |
| 4.2 | Briqadanı A seçir (öz briqadası) | Xəta: növbəti briqada fərqli olmalıdır | Yoxlanmayıb |
| 4.3 | İstehsal sahəsinə hərf, dayanmaya mənfi rəqəm yazır | Xəta: düzgün daxil edin | Yoxlanmayıb |
| 4.4 | Briqada B, istehsal `12000`, dayanma `25`, göndərir | Status "təhvil gözləyir" | Yoxlanmayıb |
| 4.5 | Təhvil gözləyərkən yeni növbə açmağa çalış | Rədd edilir | Yoxlanmayıb |

## S5. Təhvilin qəbulu

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 5.1 | `novbe_reisi_a` öz təhvilini təsdiqləməyə çalışır | Qəbul düyməsi yoxdur və ya rədd edilir | Yoxlanmayıb |
| 5.2 | `novbe_reisi_c` (C briqadası) təsdiqləməyə çalışır | Rədd edilir (növbəti briqada B-dir) | Yoxlanmayıb |
| 5.3 | `novbe_reisi_b` təsdiqləyir | Köhnə növbə "bağlandı", bitmə vaxtı yazılır | Yoxlanmayıb |
| 5.4 | `novbe_reisi_c` yeni növbə açmağa çalışır | Rədd edilir (növbəni təhvil alan briqada B açmalıdır) | Yoxlanmayıb |
| 5.5 | `novbe_reisi_b` B üçün növbə açır | Açılır | Yoxlanmayıb |
| 5.6 | Tarixçə səhifəsinə bax | Hər iki növbə siyahıdadır, təhvili olanın linki işləyir | Yoxlanmayıb |

## S6. Rol icazələri (`09_selahiyyet.csv` ilə)

| Rol | Növbə səhifəsi | Gözlənilən | Alınan nəticə |
|---|---|---|---|
| `bas_muhendis` | görür | Yalnız oxuyur, düymə yoxdur (O) | Yoxlanmayıb |
| `elektrik` | görür | Yalnız oxuyur (O) | Yoxlanmayıb |
| `anbardar` | görmür | Menyuda "Növbə" yoxdur, birbaşa linkə girəndə 403 (-) | Yoxlanmayıb |
| `admin` | görmür | Eyni (-) | Yoxlanmayıb |
| `laborant` | görür | Yalnız P10 qəbul edə bilir (Y), təhvil verə/təsdiq edə bilmir | Yoxlanmayıb |
| `operator` | görür | Post qəbul edir (Y), növbə aça və təhvil verə bilmir | Yoxlanmayıb |

## S7. Nasazlığın açılması

Əvvəlcə növbə açıq olmalıdır (S1) və `operator_a` P01 postunu qəbul etmiş olmalıdır (S2).

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 7.1 | `operator_a` ilə **Nasazlıqlar** bölməsindən yeni nasazlıq aç. Zona Z01, qurğu `Z01-BNK-01`, komponent, növ, təsvir, dayanma seç | Nasazlıq "Açıq" statusunda yaranır | Yoxlanmayıb |
| 7.2 | Seçimlərə bax | Yalnız operatorun qəbul etdiyi postun qurğuları (P01: Z01-TRZ-01, Z01-BNK-01, Z01-KNV-01) görünür | Yoxlanmayıb |
| 7.3 | Başqa postun qurğusu ilə açmağa çalış (məsələn Z05-PRS-01) | Rədd edilir və ya siyahıda yoxdur | Yoxlanmayıb |
| 7.4 | Komponentə uyğun olmayan növ seç (məsələn motor komponenti, sensor növü) | Xəta: komponent və növ uyğun deyil | Yoxlanmayıb |
| 7.5 | Kartda "texnik" sahəsinə bax | Növün `kime_oturulur` rolundan və cari briqadanın texniki təyin olunub (məs. A briqadası üçün `elektrik_a`) | Yoxlanmayıb |
| 7.6 | Növbə açılmadan (və ya post qəbul etmədən) `operator_a` nasazlıq açmağa çalış | Rədd edilir, seçimlər boşdur | Yoxlanmayıb |
| 7.7 | `novbe_reisi_a` ilə nasazlıq aç | Açıla bilir (növbə rəisi bütün qurğulara) | Yoxlanmayıb |

## S8. Texnikin işi

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 8.1 | Təyin olunmuş texnik (məs. `elektrik_a`) ilə daxil ol, nasazlığı aç | "Qəbul et" düyməsi var | Yoxlanmayıb |
| 8.2 | **Qəbul et** | Status "Qəbul edildi" | Yoxlanmayıb |
| 8.3 | **İcraya başla** | Status "İcrada" | Yoxlanmayıb |
| 8.4 | **Bağla**: səbəb, görülən iş, dayanma dəqiqəsi yaz | Status "Bağlandı", tarixçədə 4 addım və vaxtlar | Yoxlanmayıb |
| 8.5 | Bağlayanda bir sahəni boş burax | Xəta, bağlanmır | Yoxlanmayıb |
| 8.6 | Dayanma "yox" seçilmiş nasazlığı 15 dəqiqə ilə bağlamağa çalış | Xəta: dayanma yoxdursa dəqiqə 0 olmalıdır | Yoxlanmayıb |
| 8.7 | Başqa texnik (məs. `mexanik_a`) həmin nasazlığı qəbul etməyə çalışır | Rədd edilir | Yoxlanmayıb |
| 8.8 | Status ardıcıllığını pozmağa çalış (məs. "Açıq" nasazlığı birbaşa bağla) | Rədd edilir | Yoxlanmayıb |

## S9. Kim nəyi görür (nasazlıq)

| Rol | Gözlənilən | Alınan nəticə |
|---|---|---|
| `operator_a` | Yalnız özünün açdığı nasazlıqlar | Yoxlanmayıb |
| texnik | Yalnız ona təyin olunanlar | Yoxlanmayıb |
| `novbe_reisi_a`, `bas_muhendis` | Hamısı, yalnız baxır (baş mühəndis üçün düymə yoxdur) | Yoxlanmayıb |
| `laborant`, `admin` | Nasazlıqlar bölməsinə giriş yoxdur (403) | Yoxlanmayıb |
| `anbardar` | Yalnız anbar hərəkəti ilə bağlı nasazlıqlar (E5-dən sonra yoxla) | Yoxlanmayıb |

## S10. Növbə təhvili və nasazlıq

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 10.1 | Bağlanmamış nasazlıq varkən növbə rəisi təhvil səhifəsini açır | Bağlanmamış nasazlıqlar siyahıdadır | Yoxlanmayıb |
| 10.2 | Hamısını bağla, təhvil səhifəsini yenilə | "Göstəriləcək açıq nasazlıq yoxdur" | Yoxlanmayıb |
| 10.3 | Açıq nasazlıqla təhvili göndər və B briqadası təsdiqləyir | Nasazlıq təhvildə qalır; **açıq sual**: B-nin texniki onu görürmü və bağlaya bilirmi? (qrupda qərar gözlənilir) | Yoxlanmayıb |

## S11. Anbar (E5 və E6)

| # | Addım | Gözlənilən nəticə | Alınan nəticə |
|---|---|---|---|
| 11.1 | `anbardar` ilə Anbar səhifəsini aç | Qalıq, minimum və rəf göstərilir; minimumdan aşağı sətir qırmızıdır | Avtomatik testdə keçdi |
| 11.2 | `anbardar` hissə üçün mədaxil yaz | Hərəkət tarixçəyə yazılır və qalıq artır | Avtomatik testdə keçdi |
| 11.3 | `anbardar` sayım miqdarını və səbəbi yaz | İnventar fərqi hərəkət kimi yazılır və qalıq yenilənir | Avtomatik testdə keçdi |
| 11.4 | Təyin olunmuş texnik qəbul etdiyi nasazlıqdan hissə götürür | Məxaric nasazlıqla əlaqələnir və qalıq azalır | Avtomatik testdə keçdi |
| 11.5 | Texnik qalığı minimumdan aşağı salır | Anbardar və baş mühəndis xəbərdarlığı görür | Avtomatik testdə keçdi |
| 11.6 | Texnik mövcud qalıqdan çox və ya qeyri-düzgün miqdar götürməyə çalışır | Əməliyyat yazılmır | Avtomatik testdə keçdi |
| 11.7 | Operator və ya laborant anbar səhifəsinə daxil olmağa çalışır | Giriş rədd edilir | Avtomatik testdə keçdi |

## Avtomatik yoxlamaların faktiki nəticələri

Müvəqqəti test bazalarında `python -m unittest discover -v` ilə yoxlanılır. E1/E4 və E5/E6 üçün rol icazələri, növbə təhvili, nasazlıq axını və yuxarıdakı anbar ssenariləri avtomatik testlərlə yoxlanır. S11 nəticələri `tests/test_warehouse.py` testlərinə əsaslanır; bu, digər cədvəllərdəki bütün əl sınaqlarının keçirildiyi anlamına gəlmir.

## Nümunə məlumat (1 həftə)

Ayrıca baza yaradıb nümunələri oraya yazın:

```powershell
python seed.py --database data/demo.db
python seed_demo.py --database data/demo.db
```

Bu əmrlər `data/factory.db` faylını dəyişmir. Demo bazasını PowerShell-də tətbiqlə açmaq üçün eyni terminalda aşağıdakıları işlədin:

```powershell
$env:FACTORY_DATABASE = 'data/demo.db'
flask set-password novbe_reisi_a
flask run
```

Digər demo istifadəçiləri üçün də ayrıca parol təyin edin. Flask-ı dayandırdıqdan sonra adi bazaya qayıtmaq üçün `Remove-Item Env:FACTORY_DATABASE` işlədin və tətbiqi yenidən başladın. Bu seçim yalnız həmin terminala aiddir. Təkrar yoxlama üçün yeni, fərqli adlı baza yaradın. `seed_demo.py` mövcud əməliyyatlara toxunmur, `--force` qəbul etmir; `seed.py --force` isə göstərilən bazanı tam əvəz edir.

Nümunədə 14 növbə, 18 nasazlıq (16 bağlı, 2 açıq), təkrar nasazlıqlar, təhvil və tarixçələr, həmçinin mədaxil, nasazlığa bağlı məxaric və inventar düzəlişi yaradılır. Parollar təyin edilmir.
