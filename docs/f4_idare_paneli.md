# F4: baş mühəndisin idarə paneli

Baş mühəndis menyudakı **İdarə paneli** ilə `/idare-paneli/` səhifəsini açır. Digər rolların girişinə icazə verilmir. Panel mövcud modul icazələrini də nəzərə alır.

- Cari növbə və rəisi, həmçinin çeklistlə post qəbul etmiş işçilər göstərilir. Digər işçilərin davamiyyəti tətbiqdə qeyd edilmədiyindən siyahıya əlavə edilmir.
- Açıq nasazlıqlar qurğunun kritikliyi (A, B, C) üzrə sıralanır, nasazlıq kartına keçid verilir.
- Hər zonada bağlı nasazlıqların qeydə alınmış dayanma dəqiqələri bütün tarix üzrə toplanır. Açıq dayanma sayı ayrıca göstərilir; onun davam edən müddəti hesablanmır.
- E5/E6 və F2-dən az qalıq, təkrar nasazlıq və gecikən təhvil xəbərdarlıqları göstərilir. Zavod planına və xəbərdarlıqlara keçid var.

Panel hesablamaları bazanı dəyişmir. Məlumat səhifə açıldıqda yenilənir. Test: `python -m unittest -v tests.test_dashboard`.
