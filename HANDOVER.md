# Təhvil qeydi: dizaynın yenilənməsi və admin paneli (08.12.2026)

Bu qeyd layihə komandası üçündür. Mentorun yoxlaması zamanı bu nüsxədə nə dəyişdirildiyi, dəyişiklikləri repozitoriyaya necə götürəcəyiniz və nəyin hələ açıq qaldığı burada yazılıb.

## 1. Nə edilib

### Saytın bütövlükdə yeni görünüşü
- Vahid dizayn sistemi `app/static/platform.css` faylındadır (tam yenidən yazılıb). Rənglər, boşluqlar, kartlar, cədvəllər, nişanlar, düymələr, formalar, bildirişlər, çap və mobil qaydalar bir fayldadır.
- Yeni səhifə karkası `app/templates/base.html`: zavodun adı ilə tünd yaşıl yan menyu, qruplaşdırılmış bölmələr, aktiv səhifənin işıqlanması, anbar xəbərdarlıq nişanı, istifadəçi kartı və çıxış düyməsi, yuxarı paneldə "çörək qırıntısı" və cari növbə çipi.
- İkon spraytı `app/templates/_icons.html`, loqo `app/static/logo.svg`.
- Zavodun adı susmaya görə "Şəfəq Şirə Zavodu"-dur. `PLANT_NAME` mühit dəyişəni ilə dəyişdirilir (bax README).
- Bütün səhifələr yeni karkasa köçürülüb: `home.html`, `login.html`, `dashboard.html`, `alerts.html`, `structure.html`, `shifts/`, `faults/`, `anbar/` qovluqlarındakı bütün şablonlar, əlavə olaraq yeni `error.html` (400/403/404/409/503) və `plan.html` (zavod planı saytın içində, "yeni pəncərədə aç" düyməsi ilə).
- Ana səhifə rola görədir: KPI kartları, qısa yollar və son nasazlıqlar istifadəçinin roluna görə dəyişir (`app/__init__.py` içində `quick_actions()` və `home_stats()`).
- Daxil olmamış ziyarətçi `/login` səhifəsinə yönləndirilir.

### Admin paneli (istifadəçilər modulu)
- Yeni blueprint `app/admin.py`, URL prefiksi `/istifadeciler`, səlahiyyət matrisində `istifadeciler` modulu. Yalnız `admin` rolu (sistem administratoru, demo bazada `admin` hesabı) aça bilər. Baş mühəndis bu bölməni görmür.
- Səhifələr: filtrli istifadəçi siyahısı, yeni istifadəçi, redaktə (vəzifə, briqada), parol təyini, bloklama/açma, yalnız oxunan səlahiyyət matrisi, dəyişiklik jurnalı.
- Qaydalar: login şablonu `^[a-z][a-z0-9_.-]{2,31}$`; parol ən azı 8 simvol; növbə rolları üçün briqada məcburidir; öz vəzifənizi dəyişə və özünüzü bloklaya bilməzsiniz; açıq nasazlığı olan texnik və ya açıq növbəsi olan növbə rəisi başqa briqadaya keçirilə və ya bloklana bilməz.
- Baza: `users.aktiv` sütunu və `user_events` cədvəli (`models.py`-da əlavə edilib; köhnə bazalar ilk istifadədə avtomatik yenilənir).
- Bloklanmış istifadəçi daxil ola bilmir, açıq sessiyası da bağlanır.
- Sənəd: `docs/f7_istifadeciler.md`; README-də modul və zavod adı üçün yeni bölmələr var.

### Parollar necə idarə olunur
- **Sistem administratoru** (`admin` rolu) bütün istifadəçilərin, o cümlədən öz hesabının parolunu paneldən təyin edir: İstifadəçilər → istifadəçi → "Parol" kartı (`/istifadeciler/<id>/parol`). Hər dəyişiklik jurnala yazılır.
- Adi istifadəçi öz parolunu özü dəyişə bilmir. Giriş səhifəsində də belə yazılıb: "Parolunuzu unutmusunuz? Sistem administratoru yeni parol təyin edir."
- Komanda sətri yalnız ilk quraşdırma və ya adminin öz parolunu itirdiyi hal üçündür (panelə girişi olmadıqda):

```powershell
.\venv\Scripts\python.exe -m flask --app app set-password admin
```

- Yeni istifadəçi parolsuz da yaradıla bilər; o halda admin sonradan parol təyin edənə qədər hesab daxil ola bilmir.

### Testlər
- `tests/test_admin.py` (6 test). `tests/test_auth.py`-da naviqasiya yoxlaması yeni işarələməyə (`data-module` + `nav-text`) uyğunlaşdırılıb.
- Tam dəst: 77 test, hamısı keçir (`python -m unittest discover`).
- Müstəqil kod yoxlaması 5 qüsur tapdı (plan içindəki keçidlər, eyni loginin paralel yaradılması, gizli xəta qutusu, mobil menyuda fokus, CSS dəyişənində səhv). Hamısı düzəldilib.

### Digər fayllar
- `.claude/launch.json`: mentorun alətləri üçün önizləmə konfiqurasiyası. Silmək olar.
- `docs/plan.html`: bir sətir əlavə edilib (`<base target="_top">`) ki, plan içindəki keçidlər tam səhifədə açılsın.

## 2. Repozitoriyaya necə götürməli
1. Bu qovluğu öz nüsxənizin üstünə köçürün (`venv/`, `__pycache__/`, `data/*.db` köçürülmür).
2. Testləri işə salın: `python -m unittest discover`.
3. İstəsəniz hissə-hissə commit edin: (a) `platform.css`, `base.html`, `_icons.html`, `logo.svg`, `error.html`, `plan.html`, `home.html`, `login.html`; (b) köçürülmüş şablonlar; (c) `app/admin.py`, `admin/*.html`, `models.py`, `tests/test_admin.py`, sənədlər.
4. Hər bazada bir dəfə admin parolunu təyin edin: `flask --app app set-password admin`. Sonrakı bütün parol işləri paneldən görülür.

## 3. Nə qalıb
- **Hər rolla əl ilə yoxlama.** Baş mühəndis, növbə rəisi, operator, texnik və anbardar kimi daxil olub öz ekranlarınızı gəzin. Testlər davranışı yoxlayır, görünüşü yox.
- **Zavodun adı.** "Şəfəq Şirə Zavodu" qalır; başqa ad lazımdırsa `PLANT_NAME` ilə verin.
- **README-dəki şəkillər.** Mətn yenilənib, amma `docs/` içində köhnə dizaynın ekran görüntüləri varsa, onlar köhnədir.
- **Son admin qoruması (istəyə bağlı).** Nəzəri olaraq iki admin eyni anda bir-birini bloklaya bilər. "Ən azı bir aktiv admin qalmalıdır" qaydası bunu bağlayar.
- **İstifadəçinin öz parolunu dəyişməsi (istəyə bağlı).** Hazırda yalnız admin dəyişir. "Parolumu dəyiş" səhifəsi (köhnə parol + yeni parol) əlavə edilə bilər.
- **Kiçik əlçatanlıq cilası (istəyə bağlı):** admin formasında qeyri-aktiv düymələrin yanında görünən izah; çox dar ekranlarda növbə çipinə mətn; `alerts.html`-də əməl sütunları üçün `sr-only` başlıq; çap olunan növbə hesabatında növbə nömrəsi.
- **Təmizlik.** İstifadə etmirsinizsə `.claude/launch.json` faylını silin.
