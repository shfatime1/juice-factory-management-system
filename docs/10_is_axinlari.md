# İş axınları (C2, T2)

Status: B5 ekran eskizlərinə (`docs/ekranlar/README.md`) və D5 mentor qərarlarına uyğundur.

Səlahiyyət kodları (`09_selahiyyet.csv`): `-` görmür, `O` oxuyur, `Y` yazır, `T` təsdiqləyir.
Rol adları `03_vezifeler.csv`-dəki `platforma_rolu` ilə eynidir.

## Matrisin qeydləri

- **Əhatə:** operator nasazlıqda yalnız öz açdığı qeydləri, texnik ona yönləndirilən işləri görür. Operator strukturda yalnız öz postunun məlumatını görür. Matris bu "yalnız öz" məhdudiyyətini göstərə bilmir, kodda (D4) tətbiq olunmalıdır.
- **`is_jurnali` modulu ləğv edilib:** B5 eskizlərində ekranı yoxdur, tapşırıq xəritəsində onu quran iş yoxdur və növbə təhvili (axın 1) eyni məlumatı saxlayır. Ona görə matrisdən sütun çıxarılıb. Qrup sonra əlavə etsə, sütun və hüquqlar yenidən yazılır.
- **Matrisdə sütunu olmayan ekranlar:** *Zavod planı* (ekran 10) bütün daxil olmuş istifadəçilərə açıqdır. *İdarə paneli* (ekran 11) yalnız baş mühəndisə açıqdır.
- **Struktur:** UI-da redaktə yoxdur (hamı `O`). Struktur CSV fayllarından yüklənir və v1.0-dan sonra yalnız qrupun razılığı ilə dəyişir.
- **Baş mühəndis:** `T` yoxdur, çünki rolu zavodu izləməkdir (növbə, nasazlıq, anbar, struktur `O`). Təsdiq addımları növbə rəisinə (növbə təhvili) və anbardara (anbar) verilib. İdarə panelini görən yeganə roldur.
- **Admin:** struktur səhifələrini görmür (`-`), çünki rolu yalnız hesabları idarə etməkdir. Zavod planını (ekran 10) hər daxil olmuş istifadəçi kimi görür.
- **Admin (əsas):** eskizdə yalnız hesabların və rolların idarə edilməsi var, ona görə yalnız `istifadeciler` modulunda `T`.

## 1. Növbə qəbulu və təhvili

1. Növbə rəisi növbəni açır (briqada, tarix, başlama vaxtı). Bir xəttdə eyni anda bir açıq növbə ola bilər.
2. Operator öz postunu seçir və qəbul çeklistini doldurur (`07_ceklist.csv`). P10 (laboratoriya) çeklistini laborant doldurur. "Yox" cavabında qeyd məcburidir. Rəqəm tələb edən bənddə vahid göstərilir.
3. Növbə rəisi hansı postda kimin olduğunu və çeklist vəziyyətini görür.
4. Növbə bitəndə cari növbə rəisi təhvili göndərir:
   - **Məcburi:** istehsal miqdarı, dayanmalar (dəq), açıq nasazlıqlar (sistem avtomatik əlavə edir).
   - **İxtiyari:** yarımçıq işlər, növbəti növbəyə qeyd.
5. Növbəti növbə rəisi təhvili görür və təsdiqləyir. Təsdiqə qədər yeni növbə açılmır.

## 2. Nasazlıq

1. Operator nasazlıq açır (növbə rəisi də aça bilər; postu olmayan zonalarda nasazlığı o açır): zona → qurğu → komponent, kataloqdan növ, təsvir, dayanma var/yox. Status: **açıq**.
2. Növə görə elektrik, avtomatika və ya mexanikə avtomatik ötürülür. Sistem oxşar keçmiş nasazlıqları göstərir (F1).
3. Təyin edilmiş texnik **Qəbul et** düyməsini basır. Status: **qəbul edildi**.
4. **İcraya başla**. Status: **icrada**. Lazım olsa, 3-cü axınla ehtiyat hissə götürür.
5. **Bağla**: səbəb, görülən iş, dayanma dəqiqəsi. Status: **bağlandı**.
6. Növbə rəisi və baş mühəndis izləyir (`O`). Təsdiq addımı yoxdur: demo üçün sadəlik, bağlanmış nasazlıqları növbə rəisi növbə təhvilində (axın 1) də görür.

## 3. Ehtiyat hissənin götürülməsi (məxaric)

1. Texnik (mexanik, elektrik və ya avtomatika) nasazlıq kartında **Hissə götür** düyməsini basır, hissəni və miqdarı seçir. Məxaric birbaşa yazılır, təsdiq tələb olunmur (demo ssenarisinə uyğun).
2. Hissə nasazlığa bağlanır, anbar hərəkətinə yazılır (kim, nə vaxt, hansı nasazlıq).
3. Anbardar hərəkəti görür. Qalıq minimumdan aşağı düşəndə anbardara və baş mühəndisə xəbərdarlıq gedir.

## 4. Anbara mədaxil və inventar düzəlişi

1. Anbardar hərəkət formasında növü seçir: **mədaxil** və ya **inventar düzəlişi**. Material, miqdar, qeyd yazır.
2. Qalıq hərəkətlərin cəmindən hesablanır, ayrıca saxlanmır.
3. Hərəkət tarixçəyə yazılır. Minimumdan aşağı xəbərdarlıq yenilənir.

## 5. Laboratoriya postu (P10) və laborant olmayan vaxtlar

1. P10 bazar ertəsi–cümə, I növbədə (08:00–16:00) işləyir. Laborant həmin vaxt P10 çeklistini doldurur.
2. Şənbə, bazar və II növbədə laborant olmur. Növbə qəbulunda P10 çeklisti "bu növbədə işləmir" kimi qeyd olunur və təhvili bloklamır.
3. Həmin növbədə hazır məhsulun keyfiyyət nəzarətini növbə rəisi sadə qeyd kimi yazır. Nəticəni növbəti iş günü laborant yoxlayır.

## B5-in "T2 ilə razılaşdırılacaq məqamlar"ına cavablar

1. **Rolların oxuma/yazma/təsdiq hüquqları:** `09_selahiyyet.csv`-dədir və ana paneldəki əsas əməllərə uyğun qurulub.
2. **Təhvilin məcburi sahələri:** istehsal miqdarı, dayanmalar, açıq nasazlıqlar. İxtiyari: yarımçıq işlər, növbəti növbəyə qeyd. **İstehsal miqdarının vahidi:** **butulka (ədəd)**, çünki Z08 çıxışı kodlanmış butulkadır. D5-də təsdiqlənib: **butulka (ədəd)**.
3. **Məxaricdə mexanik və anbardarın icazələri:** mexanik (və elektrik, avtomatika) məxarici nasazlıq kartından `Y` ilə yazır. Anbardar məxarici görür (`O`), mədaxil və inventar düzəlişini yazır və təsdiqləyir (`T`).

## D5-də qərarlaşdırılanlar

- Laborant P10 çeklistini doldurur (`novbe` hüququ `Y`).
- Növbə rəisi də nasazlıq aça bilir (`nasazliq` hüququ `Y`).
- Təhvildə istehsal miqdarının vahidi butulkadır (ədəd).
- `is_jurnali` modulu çıxarılıb.
