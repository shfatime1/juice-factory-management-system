# H1/H2: növbə təhvili və anbardar hüququ

## H1 — açıq nasazlığın təyinatı

Təklif edilən və K1-də tətbiq olunan qayda: yeni briqadanın növbə rəisi təhvili **təsdiq etdikdə**, bütün açıq nasazlıqlar növün `kime_oturulur` sahəsinə uyğun yeni briqadadakı texnikə təyin edilir. Nasazlığın statusu, təsviri, həlli və mövcud tarixçəsi dəyişmir. Bağlanmış nasazlıqların texniki dəyişmir. Yeni texnik cari statusdan işi davam etdirir; əvvəlki texnik artıq bu açıq işə təyin edilmiş sayılmır.

Təhvil zamanı təyinat dəyişiklikləri `shift_events` tarixçəsində əvvəlki və yeni texnikin ID-si, nasazlıq ID-si və ixtisası ilə yazılır. Əgər hər hansı açıq nasazlığın ixtisası məlum deyilsə və ya yeni briqadada uyğun texnik bir nəfər kimi müəyyən edilmirsə, sistem təhvili **409** ilə qəbul etmir; heç bir nasazlıq köçürülmür. Əvvəlcə məlumat düzəldilməlidir.

Bu qayda komandanın müzakirəsi üçün seçilmiş işçi qərardır; müəllimin H1 üzrə yekun təsdiqi və brauzer yoxlaması ayrıca aparılmalıdır.

## H2 — anbardarın nasazlıqlara girişi

Hazırkı `09_selahiyyet.csv` anbardara nasazlıq modulu üçün `O` (oxu) verir. Mövcud iş axınına görə o, yalnız ən azı bir anbar hərəkəti ilə əlaqəli nasazlıqları görə bilər; statusu dəyişə bilməz. Əlaqəli nasazlıq yoxdursa, siyahının `200` və boş siyahı qaytarması normaldır. Əlaqəsiz nasazlığın kartına birbaşa giriş `403` verir. Bu qaydanı tətbiq etmək üçün CSV-də dəyişiklik edilməyib.

Avtomatik yoxlama: `python -m unittest -v tests.test_handover_faults tests.test_shifts`. K1 üzrə yeni/köhnə texnik hüquqları, tarixçənin qorunması və təyinat müəyyən edilmədikdə əməliyyatın bütövlüyü; H2 üzrə boş siyahı, əlaqəli/əlaqəsiz qeyd və yazma qadağası yoxlanır.
