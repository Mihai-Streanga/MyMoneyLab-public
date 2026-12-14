# Netul fiscal pe acțiuni și ETF-uri

*Pasul 2 al planului v2, punctul 3 (un document de lucru privat). Început pe 12.11.2026.*

**Ce înseamnă, în cuvinte obișnuite.** Când vinzi acțiuni cu câștig, brokerul reține impozitul pe câștig. Câștigul nu
se socotește pe fiecare cumpărare separat, ci față de **prețul mediu** plătit pe toate acțiunile aceleiași companii,
cu comisioanele incluse. Cota depinde însă de cât timp ai ținut acțiunile: cele ținute cel puțin un an plătesc mai
puțin. O pierdere nu scade impozitul altei vânzări. Acțiunile primite gratuit (TLV le dă odată cu dividendele) nu
costă nimic, deci scad prețul mediu.

## Planul (comis înaintea codului și a rulării, 12.11.2026)

**Regula** (textul legii citit la pasul 1: art. 97 alin. (8^1), (8^2), (8^5) din Codul fiscal, în materialul ANAF
Iași din 2.06.2022; `docs/Actiuni-ETF.md`, „Ce nu se știe încă”, 5):
1. **Costul fiscal** = media ponderată pe simbol: tot ce s-a plătit pe acțiunile ținute (prețul și costurile
   cumpărării) / câte sunt ținute. O vânzare scoate din cost cantitatea vândută × costul mediu; costul mediu al celor
   rămase nu se schimbă.
2. **Câștigul unei vânzări** = primit după costurile vânzării − cantitatea × costul mediu.
3. **Cota**, pe fiecare parte a cantității vândute după vechimea lotului ei, primul intrat, primul ieșit: cel puțin
   365 de zile, cota mică; altfel, cota mare. 2026: 3% și 6% (Legea 239/2025, numai din presă); până în 2025: 1% și
   3% (materialul ANAF). Cota se alege după ziua vânzării.
4. **Pierderea**: impozit zero; nu se compensează cu alte vânzări și nu se reportează (alin. (8^5)).
5. **Acțiunile gratuite**: intră în cantitate fără cost (costul total rămâne, costul mediu scade), fără impozit la
   primire (art. 7 pct. 11 lit. a, art. 93 alin. (2) lit. f; `docs/Randament-total.md`, „B”, 4), ca lot nou cu ziua
   primirii.
6. **Vechimea** = zilele dintre ziua tranzacției de cumpărare (sau a primirii) și ziua tranzacției de vânzare.
7. **Rotunjirea**: impozitul la ban, jumătatea în sus.
Punctele 5 (ziua lotului gratuit), 6 și 7 sunt concluzia agentului, nu text de lege citit: se verifică pe nota
brokerului la prima vânzare de acțiuni.

**Codul:** `impozit_actiuni.py`, o funcție care primește operațiile unui simbol (cumpărare, primire gratuită,
vânzare, fiecare cu ziua, cantitatea și suma în lei) și dă, pe fiecare vânzare: costul vândut, câștigul, părțile pe
vechime, impozitul, netul.

**Proba:**
1. Exemple sintetice refăcute de mână în teste: două cumpărări la prețuri diferite, acțiuni gratuite între ele, o
   vânzare care ia din loturi de vârste diferite, o pierdere, o vânzare în 2025 față de una în 2026.
2. Același impozit ca regula exercițiilor (`tinta_actiuni._lei`, `exercitiu_momentum_actiuni`) pe cazul lor: un
   singur lot pe simbol, cumpărat și vândut o dată.
3. Pe contul real (codul citește `date/personal/`; pe ecran numai numărători și diferențe): costul mediu din modul =
   costul din `istoric.calculeaza` = cantitatea × `AvgPrice` al platformei, la ban, pe fiecare poziție de acțiuni și
   ETF-uri; câte vânzări de acțiuni există (dacă există, impozitul refăcut se arată lângă cel reținut).

**Ce nu acoperă:** fără o vânzare de acțiuni în cont, cotele, rotunjirea și ziua lotului gratuit rămân nedovedite la
ban; titlurile de stat (Fidelis) nu intră aici (dobânda lor e neimpozabilă, iar câștigul din preț e altă discuție);
dividendele au impozitul lor (`dividende_bvb.IMPOZIT`).

## Rezultatul (12.11.2026, `py -m mymoneylab.impozit_actiuni`, `tests/test_impozit_actiuni.py`)

**Pe scurt.** Regula e în cod (`impozit_actiuni.vanzari`) și trece pe exemplele refăcute de mână. Pe contul real nu
există încă nicio vânzare de acțiuni, deci impozitul nu s-a putut compara cu cel reținut de broker; costul mediu ținut
se potrivește cu istoricul aplicației pe toate cele 6 poziții și cu platforma pe 4.

1. **Exemplele sintetice** (testele `CostMediu`): două cumpărări (1.005 și 1.407 lei pe câte 100 de acțiuni), 40 de
   acțiuni gratuite, vânzarea a 150 pe 2.250 de lei: costul mediu 2.412 / 240 = 10,05; câștigul 2.250 − 1.507,5 =
   742,5; loturile: 100 ținute 396 de zile (3%) și 50 ținute 212 zile (6%); impozitul 14,85 + 14,85 = **29,70 lei**.
   Pierderea dă impozit zero și nu scade impozitul vânzării următoare; 365 de zile exact iau cota mică; o vânzare din
   2025 ia 1%, din 2026 3%; una dinainte de 2023 se refuză.
2. **Ca exercițiile** (testul `CaExercitiile`): pe un singur lot, netul e același ca în `tinta_actiuni._lei`, la
   rotunjirea la ban, pe câștig sub un an, peste un an și pe pierdere. Exercițiile nu trebuie schimbate.
3. **Contul real** (cod pe `date/personal/`, pe ecran numai numărători și diferențe): 6 titluri de acțiuni și
   ETF-uri, 6 poziții ținute, **0 vânzări**. Costul ținut = `istoric.calculeaza` la ban în **6 din 6**. Față de
   `AvgPrice` al platformei (ținut ca float pe 32 de biți și dat cu 4 zecimale): **4 din 6** egale la precizia
   aceasta; 2 diferă, amândouă dintr-o singură cumpărare: +0,000067 și −0,000150 lei pe acțiune (pe total, 0 și 1
   ban). Cauza n-am găsit-o după două încercări (rotunjirea la 4 zecimale, apoi și float-ul pe 32 de biți); la impozit
   înseamnă cel mult 6% dintr-un ban.

**Rămâne** (nedovedit la ban până la prima vânzare de acțiuni, pe nota brokerului): cotele din 2026, rotunjirea
impozitului, ziua lotului gratuit, vechimea pe zilele tranzacțiilor și baza exactă a costului (suma plătită sau
`AvgPrice`, la cele două titluri de mai sus). Acțiunile gratuite nu apar în `Activity` (numai cumpărări și vânzări):
când contul le primește, costul mediu al aplicației trebuie să le adauge din altă sursă, altfel cantitatea nu se
potrivește cu platforma (proba le-ar număra la „altă cantitate”).
