# Şirə Zavodu İdarəetmə Sistemi

Flask əsasında hazırlanan şirə zavodu idarəetmə platformasının başlanğıc versiyası.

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

Virtual mühit aktiv olduqda layihə qovluğunda bu əmri işlədin:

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

Əmr parolu iki dəfə soruşur; yazılan parol ekranda görünmür və yalnız hash-i
lokal bazada saxlanılır. İstifadəçi adları `docs/13_istifadeciler.csv`
faylındadır. Digər test hesabları üçün əmri onların istifadəçi adı ilə
təkrarlayın. `python seed.py --force` bazanı yenidən qurduğu üçün təyin edilmiş
parolları da silir. `data/.session_key` lokal sessiya açarıdır və Git-ə daxil edilmir.

Girişdən sonra menyu C2 səlahiyyət matrisinə əsaslanır. Hələ hazırlanmadığı
üçün keçidi olmayan bölmələr “tezliklə” kimi göstərilir. Növbə, nasazlıq və
digər modullar qurulanda onların marşrutlarında `permission_required`
dekoratoru tətbiq edilməli və C2-dəki istifadəçiyə aid məlumat məhdudiyyətləri
ayrıca yoxlanmalıdır.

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
təhvilə baxarkən də görünür. Təhvil verilən anda bazadakı açıq nasazlıqların
siyahısı saxlanılır; nasazlıq modulu E4 ayrıca hazırlanır.

Yoxlamalar: `python -m unittest -v test_shifts test_seed test_auth test_plan`.
