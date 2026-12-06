# E4 backend — T5 ilə inteqrasiya

Bu API Flask-Login sessiyasından istifadə edir. E4 ekranları T5 tərəfindən
hazırlanacaq; indiki API ayrıca görünüş və ya menyu bağlantısı yaratmır.
İstifadəçi əvvəlcə `/login` ilə daxil olmalıdır.

Bütün ünvanların başlanğıcı `/api/nasazliqlar`-dır. Yazma sorğuları JSON
göndərir və `X-CSRF-Token` başlığını tələb edir. Tokeni eyni sessiyada
`GET /api/nasazliqlar/csrf` sorğusundan `csrf_token` sahəsində alın. Mövcud
Jinja şablonları `{{ csrf_token() }}` funksiyasından da istifadə edə bilər.
Token daxil olmaq və çıxış zamanı dəyişir.

## Seçimlər və nasazlıq açmaq

`GET /api/nasazliqlar/secimler` yalnız nasazlıq aça bilən cari növbə rəisi
və qəbul etdiyi postu olan operator üçün seçimlər qaytarır:

- `zonalar`: `kod`, `ad`
- `qurgular`: `tag`, `ad`, `zona_kodu`
- `komponentler`: `tag`, `qurgu_tag`, `kateqoriya`, `ad`
- `novler`: `kod`, `kateqoriya`, `ad`, `elamet`, `kime_oturulur`
- `csrf_token`

Ekran qurğuları seçilmiş zonaya, komponentləri seçilmiş qurğuya, növləri
isə komponentin kateqoriyasına görə süzməlidir. Server bütün uyğunluqları və
səlahiyyətləri təkrar yoxlayır. Açıq növbə və ya icazəli post yoxdursa,
operatorun seçimləri boş olur.

`POST /api/nasazliqlar`:

```json
{
  "zona_kodu": "Z01",
  "qurgu_tag": "Z01-BNK-01",
  "komponent_tag": "Z01-BNK-01-M01",
  "nov_kodu": "N-MOT-01",
  "tesvir": "Mühərrikdə qızma müşahidə edildi",
  "dayanma": "he"
}
```

`dayanma` yalnız `he` və ya `yox` ola bilər. Uğurlu cavab `201` və
`{"nasazliq": {...}}` formatındadır. Zona qurğudan müəyyən edilir; ayrıca
baza sütunu kimi saxlanmır. Server statusu `aciq` qoyur, açan şəxsi və vaxtı
yazır, növün `kime_oturulur` sahəsinə uyğun cari briqadanın texnikini təyin
edir. Uyğun texnik yoxdursa və ya birdən çoxdursa, əməliyyat `409` qaytarır;
heç kim təsadüfi seçilmir.

## Siyahı, kart və statuslar

- `GET /api/nasazliqlar` — `nasazliqlar` siyahısı. İxtiyari sorğu sahələri:
  `status`, `zona_kodu`, `qurgu_tag`, `q`, `menim=1`.
- `GET /api/nasazliqlar/<id>` — `nasazliq` və `tarixce` (`user_id`, `status`, `vaxt`).
- `POST /api/nasazliqlar/<id>/qebul` — `aciq` → `qebul_edildi`.
- `POST /api/nasazliqlar/<id>/icra` — `qebul_edildi` → `icrada`.
- `POST /api/nasazliqlar/<id>/bagla` — `icrada` → `baglandi`.

Qəbul və icra sorğularına JSON gövdəsi lazım deyil. Bağlama gövdəsi:

```json
{"sebeb": "Nasaz hissə", "gorulen_is": "Hissə dəyişdirildi", "dayanma_deq": 15}
```

Üç sahə də məcburidir; dəqiqə mənfi ola bilməz və `dayanma` `yox` olduqda
0 olmalıdır. Yalnız təyin edilmiş texnik status dəyişir. Hər keçiddə status,
istifadəçi və vaxt `fault_events`-ə yazılır. E1 təhvilində `baglandi` xaric
olan nasazlıqlar açıq sayılır; T5 status dəyərlərini dəyişdirməməlidir.

Operator yalnız öz açdığı, texnik yalnız ona təyin olunmuş qeydləri görür.
Növbə rəisi və baş mühəndis qeydlərə baxır. Anbardar yalnız anbar hərəkəti
ilə əlaqələndirilmiş nasazlığı görür. Girişsiz sorğular login səhifəsinə
yönləndirilir; səlahiyyətsiz sorğular `403`, səhv giriş `400`, mövcud olmayan
qeyd `404`, status və ya təyinat ziddiyyəti `409` qaytarır. Mövcud Flask xəta
cavabları HTML-dir, uğurlu API cavabları JSON-dur.

Köhnə lokal bazalarda ilk API kartı və ya yazma əməliyyatı `fault_events`
cədvəlini əlavə edir; mövcud nasazlıqlar və parollar silinmir. E5 anbar
hərəkətləri və F1 oxşar nasazlıq təklifləri bu tapşırıqda hazırlanmayıb.
