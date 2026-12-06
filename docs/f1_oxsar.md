# F1: oxşar nasazlıqlar

Yeni nasazlıq açıldıqdan sonra kartında ən çox üç bağlı nasazlıq görünür. Axtarış `ai/oxsar.py` modulunda scikit-learn TF-IDF və kosinus oxşarlığı ilə təsvir mətni və qurğu tipindən istifadə edir. Təsvirə yazılan qurğu kodları axtarış mətnindən çıxarılır. Uyğunluq üçün təsvirlərdə ortaq mətn olmalıdır. İnternet və ya API açarı tələb olunmur.

Hər təklifdə əvvəlki təsvir, səbəb, görülən iş və mənbə kartına keçid var. Mövcud rol icazələrinə görə istifadəçinin görə bilmədiyi nasazlıqlar axtarışa daxil edilmir. Buna görə təkliflərin sayı hər rol üçün fərqli ola bilər. Uyğun nəticə yoxdursa, bu, kartda göstərilir.

Yoxlama: `python -m unittest -v tests.test_oxsar`. Testlər on müxtəlif təsvir, boş tarixçə, nəticələrin sayı və görünmə icazəsini yoxlayır. Tapşırıq xəritəsindəki mənalılıq meyarı üçün qrup ayrıca on real ssenari üzrə təklifləri nəzərdən keçirməlidir.
