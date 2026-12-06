# F2: qayda əsaslı xəbərdarlıqlar

Xəbərdarlıqlar `/xeberdarliqlar/` səhifəsində göstərilir. Qaydalar `app.alerts.alerts(connection)` funksiyasında hesablanır; F4 idarə paneli eyni funksiyadan istifadə edə bilər. Funksiya məlumatları dəyişdirmir, nəticələr sorğu zamanı yenidən hesablanır.

- **Təkrar nasazlıq:** eyni qurğuda son 7 gün ərzində 3 və daha çox nasazlıq (açıq və bağlı). Gələcək vaxtlı qeydlər sayılmır. Bu hədd təsadüfi tək nasazlıqdan çox təkrarlanan problemi göstərmək üçündür.
- **Az qalıq:** ehtiyat hissənin hərəkətlərdən hesablanmış qalığı minimumdan aşağıdır. E5/E6-nın `low_stock()` funksiyası istifadə olunur.
- **Gecikən təhvil:** növbə açıqdır və ya təhvilin qəbulunu gözləyir, bitməsi gözlənilən vaxtdan ən az 30 dəqiqə keçib. Xırda gecikmələrə görə tez-tez xəbərdarlıq yaratmamaq üçün 30 dəqiqə seçilib.

E1 hazırda planlaşdırılmış bitmə vaxtı saxlamadığına görə gözlənilən vaxt **növbənin faktiki açılışı + 8 saat** kimi götürülür. Növbə gec açılıbsa, xəbərdarlıq da buna uyğun gec hesablanacaq. Bu fərziyyə komanda ilə dəqiqləşdirilə və planlaşdırılmış vaxt saxlananda yenilənə bilər. Bağlanmış növbə artıq aktiv xəbərdarlıq yaratmır.

Baş mühəndis hər üç qaydanı, növbə rəisi nasazlıq və təhvil, anbardar isə anbar xəbərdarlıqlarını görür; hər məlumat üçün müvafiq modulun mövcud oxuma icazəsi də yoxlanır. Bunlar tətbiq daxilində görünən xəbərdarlıqlardır, ayrıca mesaj göndərilmir.

Test: `python -m unittest -v tests.test_alerts`.
