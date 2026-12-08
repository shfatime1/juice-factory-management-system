# Şirə Zavodu İdarəetmə Sistemi

Şirə zavodunda növbələri, nasazlıqları, avadanlığı və ehtiyat hissələrini idarə edən Flask tətbiqi.

## Tələblər

- Python 3.9 və ya daha yeni versiya
- pip

## Quraşdırma

Layihə qovluğunda virtual mühit yaradın və aktivləşdirin:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS və ya Linux istifadə edirsinizsə, aktivləşdirmək üçün `source .venv/bin/activate` əmrini işlədin. Sonra asılılıqları quraşdırın:

```bash
python -m pip install -r requirements.txt
```

## Tətbiqin işə salınması

Bazanı hazırlayıb istifadəçiyə parol təyin etdikdən sonra layihə qovluğunda bu əmri işlədin:

```bash
flask run
```

Brauzerdə [http://127.0.0.1:5000](http://127.0.0.1:5000) ünvanını açın.

## İşlənmə üçün bazanın yaradılması

Asılılıqları quraşdırdıqdan sonra layihənin əsas qovluğunda `python seed.py`
əmrini işlədin. Skript `docs/` qovluğundakı CSV fayllarından istifadə edərək
`data/factory.db` bazasını yaradır. Vəzifə, növbə qrafiki və səlahiyyət CSV-ləri
də ayrıca cədvəllərə yüklənir.

`14_nasazliqlar.csv` və `15_qaliqlar.csv` hələ hazır olmadıqda `data/samples/`
qovluğundakı üç sətirlik test faylları istifadə edilir. Eyni adlı fayllar
`docs/` qovluğunda olduqda onlara üstünlük verilir. Tələb olunan sütunlar test
fayllarında göstərilib. Bu nasazlıq növləri və ilkin qalıqlar yoxlanılmış zavod
məlumatları deyil, test məlumatlarıdır.

Mövcud bazanı yenidən qurmaq üçün `python seed.py --force` əmrini işlədin.
Bu əmrlə baza yenisi ilə əvəz olunur və içindəki bütün məlumatlar silinir.
İdxal zamanı xəta baş verərsə, əvvəlki baza qorunur. Başqa baza faylı seçmək
üçün `python seed.py --database PATH` əmrindən istifadə edin.

Baza yaradılarkən istifadəçilər üçün təsadüfi parollar yaradılır, lakin onlar
saxlanılmır. Giriş üçün aşağıda göstərildiyi kimi ayrıca parol təyin edin.
Mənbə məlumatları D5-də yoxlanılanadək cədvəllər arasındakı əlaqələr məcburi
şəkildə yoxlanılmır.

## Giriş və test istifadəçiləri

İlk dəfə `python seed.py` işlədikdən sonra istifadəçi üçün lokal parol təyin edin:

```bash
flask set-password operator_a
flask run
```

Əmr parolu iki dəfə soruşur. Yazılan parol ekranda görünmür və yalnız hash-i lokal bazada saxlanılır. Digər rollar üçün əmri müvafiq istifadəçi adı ilə təkrarlayın. `python seed.py --force` bazanı yenidən qurduğu üçün təyin edilmiş parolları da silir. `data/.session_key` lokal sessiya açarıdır və Git-ə daxil edilmir.

Test istifadəçilərinin adları uydurmadır. Tam siyahı [test hesabları faylındadır](docs/13_istifadeciler.csv). Əsas demo hesabları aşağıdakı cədvəldədir.

| Hesab | Demo rolu |
| --- | --- |
| `novbe_reisi_a`, `novbe_reisi_b` | A və B briqadalarının növbə rəisləri |
| `operator_a` | P05 pres postunu qəbul edən operator |
| `mexanik_a` | Pres nasazlığını qəbul edən mexanik |
| `anbardar` | Ehtiyat hissələrinin qalıqlarına və hərəkətlərinə baxan anbardar |
| `bas_muhendis` | İdarə panelinə və canlı plana baxan baş mühəndis |

Girişdən sonra menyu və bölmələr [C2 səlahiyyət matrisinə](docs/09_selahiyyet.csv) uyğun açılır.

## İstifadəçilər modulu (admin paneli)

`admin` hesabı ilə daxil olduqda **İstifadəçilər** bölməsi (`/istifadeciler/`) açılır: yeni hesab yaratmaq, parol təyin etmək, vəzifə (rol) və briqadanı dəyişmək, hesabı bloklamaq, səlahiyyət matrisinə və dəyişiklik jurnalına baxmaq. Hesab silinmir, bloklanır. Qaydalar [F7 sənədindədir](docs/f7_istifadeciler.md). Admin parolu ilk dəfə `flask set-password admin` ilə təyin edilir.

## Zavodun adı və görünüş

İnterfeys yan menyu, başlıq zolağı və rola görə ana paneldən ibarətdir. Yan menyuda zavodun adı göstərilir; standart ad `Şəfəq Şirə Zavodu`-dur və `PLANT_NAME` mühit dəyişəni ilə dəyişdirilir:

```powershell
$env:PLANT_NAME = 'Öz zavodunuzun adı'
```

Bütün üslub `app/static/platform.css` faylındadır (rəng və ölçü dəyişənləri faylın başındadır).

## Demo bazası

Ayrıca boş bazaya 14 növbə, 18 nasazlıq və 3 anbar hərəkəti əlavə etmək üçün layihə qovluğunda işlədin:

```bash
python seed.py --database data/demo.db
python seed_demo.py --database data/demo.db
```

`data/demo.db` artıq varsa, yeni sınaq üçün hər iki əmrdə başqa fayl adı seçin. Bundan sonra həmin bazanı tətbiqə göstərin.

- Git Bash, macOS və Linux üçün `export FACTORY_DATABASE=data/demo.db` işlədin.
- PowerShell üçün `$env:FACTORY_DATABASE = 'data/demo.db'` işlədin.

Eyni terminalda yuxarıdakı cədvəldən istifadə edəcəyiniz hesablara parol təyin edin və tətbiqi başladın:

```bash
python -m flask --app app set-password bas_muhendis
python -m flask --app app run
```

`bas_muhendis` hesabı ilə idarə panelini, nasazlıq kartlarını, canlı planı, anbar hesabatını və növbə tarixçəsini göstərə bilərsiniz. Özünüz yeni növbə açıb ssenarini sıfırdan işlətmək istəyirsinizsə, ayrıca bazanı yalnız `seed.py` ilə yaradın. Nasazlıq kartında oxşar tövsiyəni göstərmək üçün əvvəlcə eyni roldan görünən bir köhnə nasazlığı qeyd edib bağlayın.

## Növbə modulu

Mövcud lokal baza köhnə səlahiyyət matrisi ilə yaradılıbsa, şifrələri və
növbələri silmədən yeniləmək üçün `flask sync-permissions` işlədin. Sonra
`flask run` ilə tətbiqi açın. Hər istifadəçiyə əvvəlki bölmədə göstərildiyi
kimi lokal parol təyin olunur.

Növbə rəisi öz briqadasının növbəsini açır, operatorlar (P10 üçün laborant)
postlarını qəbul edir. Növbə rəisi təhvil formasında növbəti briqadanı seçir;
seçilmiş briqadanın növbə rəisi öz hesabı ilə daxil olub təhvili qəbul edir.
Bundan sonra həmin briqada yeni növbə aça bilər. Briqada seçimi hazırda
qrafikdən avtomatik müəyyən edilmir; seçimi növbə rəisi edir.

P10 yalnız iş günləri saat 08:00–16:00 başlayan növbədə aktivdir. Digər
növbələrdə növbə rəisi paneldə laboratoriya qeydi yaza bilər; qeyd tarixçədə
təhvilə baxarkən də görünür. Təhvil verilən anda bazadakı açıq nasazlıqların siyahısı saxlanılır və növbəti rəis həmin siyahıda nasazlıq kartlarını aça bilər.

## Oxşar nasazlıq axtarışı

Nasazlıq kartı TF-IDF və kosinus oxşarlığı ilə təsvirə uyğun üçədək bağlanmış halı göstərir. Təklifdə əvvəlki səbəb, görülən iş və mənbə kartına keçid olur. Axtarış istifadəçinin baxa bildiyi qeydlərlə məhdudlaşır və lokal işləyir. Ətraflı məlumat [F1 sənədindədir](docs/f1_oxsar.md).

## Yoxlamalar

Avtomatik testləri `python -m unittest discover -v` ilə işlədin. [H4 və G1 brauzer sınağı](docs/H4_G1_brauzer_yoxlamasi.md) nəticələri və açıq məsələni göstərir.
