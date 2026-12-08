# F7: İstifadəçilər modulu (admin paneli)

`09_selahiyyet.csv`-də `admin` rolunun yalnız `istifadeciler` modulunda `T` hüququ var; başqa bölmələri görmür. Bu modul həmin hüququ həyata keçirir: `/istifadeciler/`.

## Nə edir

| Səhifə | Ünvan | Məzmun |
| --- | --- | --- |
| Siyahı | `/istifadeciler/` | Bütün hesablar: login, ad, vəzifə, briqada, parol var/yoxdur, aktiv/bloklanıb. Axtarış və filtr (rol, briqada, vəziyyət, parol). |
| Yeni hesab | `/istifadeciler/yeni` | Login, ad soyad, vəzifə (`03_vezifeler.csv`), briqada, ixtiyari parol (iki dəfə). |
| Hesab kartı | `/istifadeciler/<id>` | Ad, vəzifə və briqadanı dəyişmək; yeni parol təyin etmək; bloklamaq və ya bloku götürmək; bu hesab üzrə dəyişikliklər. |
| Səlahiyyətlər | `/istifadeciler/selahiyyetler` | `09_selahiyyet.csv` matrisinin oxunan görünüşü. Burada dəyişdirilmir. |
| Jurnal | `/istifadeciler/jurnal` | Kim, kimə, nə, nə vaxt: hesab yaradıldı, məlumat dəyişdi, parol təyin edildi, bloklandı, blok götürüldü. |

## Qaydalar

- **Rol vəzifədən gəlir.** Admin rol yox, vəzifə seçir; `platforma_rolu` `positions` cədvəlindən oxunur. Səlahiyyət matrisi dəyişmir.
- **Briqada:** növbə rəisi, operator, elektrik, avtomatika və mexanik üçün məcburidir (A, B, C). Gündüz vəzifələrində (baş mühəndis, anbardar, laborant, admin) briqada seçilmir.
- **Hesab silinmir.** Nasazlıq, növbə və anbar hərəkətləri istifadəçi `id`-sinə istinad edir. Lazım olmayan hesab **bloklanır**: daxil ola bilmir, açıq sessiyası növbəti sorğuda bağlanır, tarixçədəki qeydləri qalır.
- **Açıq iş olan hesab dəyişdirilmir.** Üzərində açıq nasazlıq olan texnikin və açıq növbəsi olan növbə rəisinin vəzifəsi və briqadası dəyişdirilmir, hesabı bloklanmır. Əvvəl iş bağlanır və ya növbə təhvili ilə başqa texnikə keçir (H1 qaydası). Ad dəyişmək olar.
- **Admin özünü** bloklaya və öz vəzifəsini dəyişə bilməz; başqa admin etməlidir.
- **Parol** ən azı 8 simvoldur, iki dəfə yazılır, ekranda görünmür, yalnız hash-i saxlanılır. Köhnə parol dərhal keçərsiz olur.
- **Login** 3–32 simvol: kiçik latın hərfi ilə başlayır; hərf, rəqəm, `_ . -`. Sonradan dəyişmir.

## Baza

- `users.aktiv` (1 və ya 0, standart 1) — `models.py`-də var; köhnə lokal bazaya modul ilk açılanda avtomatik əlavə olunur.
- `user_events` (admin_id, user_id, action, details, vaxt) — jurnal.
- `seed.py --force` istifadəçiləri `13_istifadeciler.csv`-dən yenidən yazır: paneldən əlavə edilən hesablar və parollar itir. Demo üçün məqbuldur; real istifadədə bazanın ehtiyat nüsxəsi admin vəzifəsidir (`03_vezifeler.csv`).
- `flask set-password LOGIN` əmri qalır; panel olmayanda və ya admin parolu itəndə işlədilir.

Test: `python -m unittest -v tests.test_admin`.
