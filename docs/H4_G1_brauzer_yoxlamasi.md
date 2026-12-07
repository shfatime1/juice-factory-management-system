# H4 və G1 — brauzer sınağı

**7 dekabr 2026 · Yoxlanmış versiya `473cbab`**

Pres ssenarisi Chrome-da ayrıca sınaq bazası ilə yoxlanıldı. Sınaqda P05 postu, `Z05-PRS-01` presi və `SP-RUL-0005` ehtiyat rulmanı istifadə edildi. Oxşar nasazlıq üçün operatorun baxa bildiyi bir bağlanmış nümunə əvvəlcədən yaradıldı.

| Addım | Faktiki nəticə |
| --- | --- |
| G1/1 · Növbə və P05 çeklisti | Növbə açıldı, operator P05-i qəbul etdi. Brauzerdə “Yox” cavabı üçün qeyd sahəsi məcburi oldu. |
| G1/2–3 · Nasazlıq və oxşar hal | Pres nasazlığı mexanikə yönləndirildi. Kart əvvəlki həlli və mənbə nasazlığı göstərdi. Operator texnikin status düymələrini görmədi. |
| G1/4–5 · Ehtiyat hissə və xəbərdarlıq | Mexanik bir rulman götürdü. Qalıq 3-dən 2-yə düşdü. Anbardar və baş mühəndis aşağı qalıq xəbərdarlığını gördü. |
| G1/6 · Təmirin bağlanması | Mexanik səbəbi, görülən işi və 15 dəqiqə dayanmanı qeyd edib nasazlığı bağladı. |
| G1/7 · Növbə təhvili | B briqadasının rəisi təhvili qəbul etdi. Açıq qalan nasazlığın keçidi göründü. Bağlanmış nasazlıq açıq məsələlərə daxil edilmədi. |
| G1/8 · Baş mühəndisin paneli | Panel cari post işçisini, açıq nasazlığı və anbar xəbərdarlığını göstərdi. Canlı xəritənin vəziyyət sorğusunda Z05 üzrə dayanma göründü. |
| H4 · Çap | Növbə və anbar hesabatlarında “Çap et” işləyir. Brauzerin çap rejimində başlıq və hesabat qalır, çap düyməsi gizlənir. |

İlk yeddi addım ayrıca müvəqqəti bazalarda pres və `Z06-UFQ-02` filtrasiya qurğusu ilə də avtomatik sınaqdan keçirilib. Son layihə versiyasında `python -m unittest discover -v` uğurla bitib.

## Açıq məsələ və təkrar sınaq

**H1/K1 — növbə dəyişəndə açıq nasazlığın təyinatı.** A briqadasında açılan və təhvildə qalan nasazlığı B-nin rəisi görə bilir. B-nin mexaniki həmin karta keçəndə `403` alır, çünki qeyd hələ A-nın mexanikinə təyin olunub. Növbəti briqadanın texnikinin işi davam etdirməsi tələb olunursa, bu hal onu dayandırır.

Təyinat qaydası razılaşdırılıb K1 tətbiq ediləndən sonra eyni A → B təhvilini brauzerdə təkrarlayın. Yeni və əvvəlki texnikin kartı görməsi və statusu dəyişməsi barədə nəticəni razılaşdırılmış qayda ilə tutuşdurun. Yekun G1 rol oyunu və G3 demo ayrıca qalır.
