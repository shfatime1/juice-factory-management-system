# İş axınları (C2, T2)

Status: B5 ekran eskizlərinə (`docs/ekranlar/README.md`) uyğun hazırlanıb. Aşağıdakı "Qalan açıq suallar" qrupla razılaşdırılır.

Səlahiyyət kodları (`09_selahiyyet.csv`): `-` görmür, `O` oxuyur, `Y` yazır, `T` təsdiqləyir.
Rol adları `03_vezifeler.csv`-dəki `platforma_rolu` ilə eynidir.

## Matrisin qeydləri

- **Əhatə:** operator nasazlıqda yalnız öz açdığı qeydləri, texnik ona yönləndirilən işləri görür. Operator strukturda yalnız öz postunun məlumatını görür. Matris bu "yalnız öz" məhdudiyyətini göstərə bilmir, kodda (D4) tətbiq olunmalıdır.
- **`is_jurnali` modulu ləğv edilib:** B5 eskizlərində ekranı yoxdur, tapşırıq xəritəsində onu quran iş yoxdur və növbə təhvili (axın 1) eyni məlumatı saxlayır. Ona görə matrisdən sütun çıxarılıb. Qrup sonra əlavə etsə, sütun və hüquqlar yenidən yazılır.
- **Matrisdə sütunu olmayan ekranlar:** *Zavod planı* (ekran 10) bütün daxil olmuş istifadəçilərə açıqdır. *İdarə paneli* (ekran 11) yalnız baş mühəndisə açıqdır.
- **Struktur:** UI-da redaktə yoxdur (hamı `O`). Struktur CSV fayllarından yüklənir və v1.0-dan sonra yalnız qrupun razılığı ilə dəyişir.
- **Baş mühəndis:** `T` yoxdur, çünki rolu zavodu izləməkdir (növbə, nasazlıq, anbar, struktur `O`). Təsdiq addımları növbə rəisinə (növbə təhvili, nasazlığın bağlanması) və anbardara (anbar) verilib. İdarə panelini görən yeganə roldur.
- **Admin:** struktur səhifələrini görmür (`-`), çünki rolu yalnız hesabları idarə etməkdir. Zavod planını (ekran 10) hər daxil olmuş istifadəçi kimi görür.
- **Admin (əsas):** eskizdə yalnız hesabların və rolların idarə edilməsi var, ona görə yalnız `istifadeciler` modulunda `T`.

## 1. Növbə qəbulu və təhvili

1. Növbə rəisi növbəni açır (briqada, tarix, başlama vaxtı). Bir xəttdə eyni anda bir açıq növbə ola bilər.
2. Operator öz postunu seçir və qəbul çeklistini doldurur (`07_ceklist.csv`). "Yox" cavabında qeyd məcburidir. Rəqəm tələb edən bənddə vahid göstərilir.
3. Növbə rəisi hansı postda kimin olduğunu və çeklist vəziyyətini görür.
4. Növbə bitəndə cari növbə rəisi təhvili göndərir:
   - **Məcburi:** istehsal miqdarı, dayanmalar (dəq), açıq nasazlıqlar (sistem avtomatik əlavə edir).
   - **İxtiyari:** yarımçıq işlər, növbəti növbəyə qeyd.
5. Növbəti növbə rəisi təhvili görür və təsdiqləyir. Təsdiqə qədər yeni növbə açılmır.

## 2. Nasazlıq

1. Operator nasazlıq açır: zona → qurğu → komponent, kataloqdan növ, təsvir, dayanma var/yox. Status: **açıq**.
2. Növə görə elektrik, avtomatika və ya mexanikə avtomatik ötürülür. Sistem oxşar keçmiş nasazlıqları göstərir (F1).
3. Təyin edilmiş texnik **Qəbul et** düyməsini basır. Status: **qəbul edildi**.
4. **İcraya başla**. Status: **icrada**. Lazım olsa, 3-cü axınla ehtiyat hissə götürür.
5. **Bağla**: səbəb, görülən iş, dayanma dəqiqəsi. Status: **bağlandı**.
6. Növbə rəisi bağlanmış nasazlığı yoxlayıb **Təsdiqlə** düyməsini basır (`T`). Təsdiq ayrıca status deyil, qeyd sahəsidir (kim və nə vaxt təsdiqləyib). Baş mühəndis izləyir (`O`).

## 3. Ehtiyat hissənin götürülməsi (məxaric)

1. Texnik (mexanik, elektrik və ya avtomatika) nasazlıq kartında **Hissə götür** düyməsini basır, hissəni və miqdarı seçir. Məxaric birbaşa yazılır, təsdiq tələb olunmur (demo ssenarisinə uyğun).
2. Hissə nasazlığa bağlanır, anbar hərəkətinə yazılır (kim, nə vaxt, hansı nasazlıq).
3. Anbardar hərəkəti görür. Qalıq minimumdan aşağı düşəndə anbardara və baş mühəndisə xəbərdarlıq gedir.

## 4. Anbara mədaxil və inventar düzəlişi

1. Anbardar hərəkət formasında növü seçir: **mədaxil** və ya **inventar düzəlişi**. Material, miqdar, qeyd yazır.
2. Qalıq hərəkətlərin cəmindən hesablanır, ayrıca saxlanmır.
3. Hərəkət tarixçəyə yazılır. Minimumdan aşağı xəbərdarlıq yenilənir.

## B5-in "T2 ilə razılaşdırılacaq məqamlar"ına cavablar

1. **Rolların oxuma/yazma/təsdiq hüquqları:** `09_selahiyyet.csv`-dədir və ana paneldəki əsas əməllərə uyğun qurulub.
2. **Təhvilin məcburi sahələri:** istehsal miqdarı, dayanmalar, açıq nasazlıqlar. İxtiyari: yarımçıq işlər, növbəti növbəyə qeyd. **İstehsal miqdarının vahidi açıqdır.** Təklif: **butulka (ədəd)**, çünki Z08 çıxışı kodlanmış butulkadır. Alternativlər: litr, palet. Qrup seçsin və səbəbini yazsın.
3. **Məxaricdə mexanik və anbardarın icazələri:** mexanik (və elektrik, avtomatika) məxarici nasazlıq kartından `Y` ilə yazır. Anbardar məxarici görür (`O`), mədaxil və inventar düzəlişini yazır və təsdiqləyir (`T`).

## Qalan açıq suallar

1. Laborant: eskizdə yalnız "laboratoriya zonasına və postuna bax" var. Lab postunun çeklistini kim doldurur? Laborant doldurursa, `novbe` sütununda `Y` olmalıdır (Aysu ilə).
2. Nasazlıq açma səlahiyyəti: eskizə görə yalnız operator açır. Növbə rəisi də açsın?
