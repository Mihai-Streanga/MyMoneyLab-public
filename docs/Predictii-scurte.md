# MyMoneyLab — predicțiile pe orizonturi scurte (pasul 4 lărgit)

> **Scos din aplicație pe 18.11.2026** (`0e29222f`, relansarea, etapa B; B63, auditul v2): `forecast_scurte` (fostul `predictii_scurte`), după ce predicțiile scurte (P9) au fost respinse. Codul e în git, la commitul de dinaintea scoaterii; documentul rămâne ca istoric.

*Planul, scris și comis pe 15 noiembrie 2026, înaintea codului. Pasul 3 din un document de lucru privat,
„Revizia — orizonturile scurte”. Rezultatele se adaugă sub „Rezultatele”, fără să schimbe planul; o abatere de la
plan se scrie acolo, cu motivul. Până trece criteriul, orice predicție de aici e „exercițiu, netestat”.*

## Întrebarea, în cuvinte obișnuite

Studiul zilei (`docs/Studiul-zilei.md`) a arătat cât de des acoperă costurile o cumpărare făcută la întâmplare la una
din cele cinci ore: ținută până la închidere, în 1 caz din 9; ținută până a doua zi seara, în 1 din 4. Întrebarea de
aici: **se poate spune dinainte, din ce se vedea în clipa cumpărării, care cazuri vor ieși mai des peste cost decât
media?** Dacă nu se poate, predicțiile de 5 ori pe zi n-au ce aduce, iar tranzacția scurtă e pariu, nu meserie.

Răspunsul se judecă pe istoric, cu o regulă aleasă pe anii 2019–2021 și verificată pe 2022–2026, ani pe care alegerea
nu i-a văzut.

## Ce se prezice

**Un singur eveniment pe orizont: „închiderea orizontului peste pragul de cost”** (coloana 4 din studiul zilei),
adică ținerea fără nicio alegere a momentului de ieșire. Celelalte coloane ale studiului cer o ieșire bine aleasă,
deci nu sunt ce poate face un om cu un ordin pus dinainte.

- **Cumpărarea**: ca în studiul zilei: ask-ul ultimei execuții de dinainte de moment, în aceeași zi; 15.000 de lei,
  cantitatea = partea întreagă din 15.000 / preț; momentele 10:30, 12:00, 13:30, 15:00, 16:30. Fără execuție înainte
  de moment, cazul nu intră și se numără.
- **Orizonturile**:
  1. *până la închidere*: prețul ultimei execuții a zilei, față de pragul de cost cu comisionul „aceeași zi” (0,35%);
  2. *a doua zi*: prețul ultimei execuții din următoarea zi cu execuții a titlului, cu comisionul obișnuit (0,38%);
  3. *o săptămână*: prețul ultimei execuții din a cincea zi cu execuții a titlului de după ziua cumpărării,
     cu comisionul obișnuit. Orizontul nou față de studiul zilei.
- **Pragul de cost**: `costuri.break_even` pe profilul titlului, fixul de 0,3 euro la cursul BNR al zilei, fără impozit
  (la pragul de cost profitul e zero).
- **Evenimentele corporative**: un caz în care între ziua cumpărării (exclusiv) și ziua ieșirii (inclusiv) cade o dată
  ex-dividend (`dividende_bvb`) sau o schimbare a factorului de ajustare (gratuite, split, consolidare; închiderea
  ajustată din `istoric_actiuni` față de cea neajustată) nu intră și se numără. Altfel o scădere mecanică a prețului
  ar arăta ca pierdere.

## Datele

- **Titlurile**: cele 22 ale studiului zilei (`studiul_zilei.TITLURI`), cu aceeași limită: e lista lichidității de
  azi, aplicată anilor trecuți.
- **Anii**: **2018** numai pentru pornire (frecvențele trecute și treimile încep să se adune), **2019–2021 pentru
  alegere**, **2022–2026 (până la 13.11.2026) pentru judecată**, cu cele două jumătăți ale planului (2022–2023,
  2024–2026). Copia locală a tranzacțiilor (`date/cache/tranzactii/`, în afara git) se completează cu 2018–2021 prin
  `studiul_zilei.aduce`.
- Ora din API e ora României: se verifică și pe anii noi, ca în studiul zilei, înainte de calcul.

## Semnele (numai ce se știa în clipa cumpărării)

Fiecare semn se calculează din execuțiile titlului de dinainte de moment și din zilele de dinainte. Niciun semn nu
folosește o execuție de la moment sau de după.

| | Semnul | În cuvinte | Formula |
|---|---|---|---|
| S1 | mișcarea de dimineață | cât a urcat sau a coborât de la deschidere până acum | ask la moment / prețul primei execuții a zilei − 1 |
| S2 | ziua de ieri | cum s-a încheiat ziua precedentă | închiderea D−1 / închiderea D−2 − 1 |
| S3 | deschiderea | cu cât a deschis peste sau sub închiderea de ieri | prima execuție a zilei / închiderea D−1 − 1 |
| S4 | spread-ul | cât de departe e ask-ul de bid acum | (ask − bid) / ((ask + bid) / 2), la ultima execuție |
| S5 | agitația obișnuită | cât se mișcă de obicei titlul într-o zi | mediana lui (maxim − minim) / închidere pe ultimele 20 de zile cu execuții |
| S6 | activitatea | se tranzacționează azi mai mult ca de obicei? | valoarea de azi până la moment / media valorii până la aceeași oră în ultimele 20 de zile |
| S7 | piața | cum s-au mișcat celelalte titluri azi | media lui S1 pe celelalte titluri din listă, la același moment |
| S8 | locul în banda zilei | e acum aproape de minimul sau de maximul zilei? | (ask − minimul) / (maximul − minimul) până la moment; 0,5 când maximul = minimul |

„Închiderea” unei zile = prețul ultimei execuții a titlului în acea zi. Un semn care nu se poate calcula (de pildă S2
în primele zile ale unui titlu) lasă varianta să dea frecvența reperului pe acel caz.

## Reperul

**Reperul naiv** („spun mereu cât de des s-a întâmplat până acum”), ca în jurnalul predicțiilor: în ziua D, pe
orizontul și momentul cazului, frecvența evenimentului pe toate cele 22 de titluri, numărată numai pe cazurile
**încheiate înainte de D** (ziua ieșirii < D), de la începutul lui 2018. Pe momente, fiindcă locul diferă de trei ori
între 10:30 și 16:30 (studiul zilei).

Alături, ca informație, frecvențele fixe din studiul zilei. Ele sunt calculate pe toată perioada, deci se uită și în
viitor, iar o predicție care le bate pe ele are o ștachetă mai înaltă, nu mai joasă.

## Variantele (numărul lor stă lângă rezultat)

Pe fiecare orizont, **9 variante**, deci **27 în total**:

- **P1–P8, câte un semn**: în ziua D, semnul împarte cazurile trecute (încheiate înainte de D, același orizont și
  același moment) în trei treimi, după valoarea lui. Predicția = frecvența evenimentului în treimea în care cade cazul
  de azi. Sub 200 de cazuri trecute în treime, predicția = reperul.
- **P9, toate semnele împreună**: regresie logistică pe S1–S8 (standardizate) și pe moment (patru variabile 0/1),
  potrivită la 1 ianuarie a fiecărui an pe toate cazurile încheiate până atunci și folosită tot anul.

## Alegerea și criteriul

1. **Alegerea, pe 2019–2021**: pe fiecare orizont, varianta cu cel mai mare câștig Brier față de reper; numai dacă
   câștigul ei e peste zero. La egalitate, varianta cu un singur semn înaintea lui P9, apoi ordinea din tabel. Dacă
   pe un orizont nicio variantă nu are câștig peste zero, orizontul nu are ce judeca: verdictul e „nimic ales”.
2. **Judecata, pe 2022–2026**: varianta aleasă trece dacă are **câștig Brier peste zero față de reper pe toată
   perioada și pe fiecare jumătate** (2022–2023, 2024–2026). Criteriul planului v2, neschimbat.
3. Câștigul Brier = 1 − Brier-ul variantei / Brier-ul reperului; Brier = media lui (p − rezultat)², cu rezultatul 1
   sau 0.

**Ce se arată alături, ca informație, nu ca criteriu:**
- toate cele 27 de variante pe anii de judecată, ca să se vadă dacă alegerea a nimerit sau a fost noroc;
- intervalul câștigului pe zile: 2.000 de reeșantionări ale zilelor de bursă din anii de judecată (cazurile din
  aceeași zi se mișcă împreună), cu a 5-a și a 95-a percentilă;
- **în bani**: pe anii de judecată, cazurile în care varianta aleasă dă cel puțin dublul reperului: câte sunt, cât de
  des au ieșit peste cost și rezultatul net mediu în lei pe 15.000 de lei. Câștigul Brier spune dacă predicția știe
  ceva; rândul acesta spune dacă ce știe acoperă costul.

## Ce nu acoperă

- Coada ordinelor și impactul unui ordin de 15.000 de lei asupra prețului: cumpărarea la ask e presupusă executată
  (aceeași limită ca în studiul zilei).
- Cazurile nu sunt independente: momentele din aceeași zi au aceeași închidere, iar titlurile din aceeași zi se mișcă
  împreună. De aceea intervalul pe zile, alături.
- Titlurile lichide în trecut și ieșite de atunci, delistările.
- Semnele din afara tranzacțiilor titlului (știrile, rezultatele trimestriale, cursul, dobânda): vin după verdict, în
  ordinea planului.
- Licitațiile de deschidere și de închidere, tratate ca execuții obișnuite.

## Pe scurt, pentru autor (15.11.2026, după întrebările lui)

**Din ce sunt făcute.** O predicție e o probabilitate, nu un „cumpără” sau „vinde”: „dacă cumperi acum și ții până la
închidere (sau până mâine, sau o săptămână), șansa să acoperi costurile e de X%”. Se compară cu reperul: cât de des
s-a întâmplat asta până ieri, la aceeași oră. Un caz real, TLV, joi 12.11.2026, la 12:00:
- ce se vedea atunci (semnele): de la deschidere, +0,16%; ieri, −1,18%; a deschis exact la închiderea de ieri;
  spread-ul, 0,05%; agitația obișnuită, 1,21% pe zi; tranzacționat până atunci, 16% din cât se tranzacționează de
  obicei până la ora 12; celelalte titluri, +0,08% în medie; prețul, la un sfert din banda zilei, mai aproape de minim;
- până la închidere: reperul spunea 12,7%, predicția (P9) 10,3%; s-a întâmplat? nu (−44,10 lei);
- până a doua zi: reperul 23,5%, predicția 21,0%; nu (−53,11 lei).
Ce cântărește în P9, până la închidere (modelul folosit în 2026): o zi de ieri pe plus și o activitate peste obicei
ridică șansa; o deschidere peste închiderea de ieri o coboară; cu cât ora e mai târzie, cu atât șansa e mai mică.

**Pe ce termen.** Aici, numai termene scurte: aceeași zi, a doua zi, o săptămână. Pe termen lung există separat
jurnalul pe 6 și 12 luni (`docs/Jurnal-forecast.md`: bate fondul în 6 luni? câștigă peste 20% net în 12 luni?, din
profitul și capitalul companiei față de preț și din căderea pe 12 luni), încă nejudecat. Pe o lună nu există nimic.
Nimic din proiect nu spune azi „vinde acum” sau „la ce preț intri”.

**Analiza tehnică.** Numai în parte: semnele de aici sunt prețul și volumul din ziua cumpărării și din ultimele 20 de
zile, adică materia primă a analizei tehnice, dar nu indicatorii ei: fără medii mobile, RSI, MACD, suport și
rezistență, trend pe săptămâni sau luni. În proiect mai există două exerciții netestate pe luni: trendul pe TVBETETF cu
media mobilă lunară și momentum-ul între acțiuni (câștigătoarele ultimelor luni), în `docs/Strategii-actiuni.md`.
„Prețul de intrare din analiza tehnică” e punctul 7 din idei, după verdict.

**Unde se văd.** Azi, nicăieri în aplicație: numai tabelele de mai jos și ieșirea comenzii. Predicțiile caz cu caz nu
se păstrează.

**Cum se verifică agentul, pe trei trepte.**
1. *Regulile n-au fost potrivite după rezultat*: planul e comis înaintea codului (`git log`: `de15cd6` planul,
   `2137f3c` codul și rezultatele); o schimbare de după rulare se scrie în „Rezultatele”, ca abatere.
2. *Calculul e corect*: un caz se reface de mână, din execuțiile zilei, cu formulele din „Semnele” (agentul a refăcut
   TLV, 13.11.2026, 12:00). Autorul n-are încă unde vedea execuțiile și semnele unui caz.
3. *Predicția e bună*: bate reperul pe ani pe care nu i-a văzut, iar în bani acoperă costul. Aici, prima da, a doua nu.

## Rezultatele

*Numele variantelor: P1–P9, de la „predicție” (cererea autorului, 15.11.2026: „V9 se încurcă cu versiunile”); în
planul comis și în prima rulare se numeau V1–V9. Definițiile nu s-au schimbat.*

**Rulat pe 15.11.2026** (`py -m mymoneylab.forecast_scurte`, 6–8 minute, de două ori cu aceleași cifre; anii 2018–2021 aduși cu
`py -m mymoneylab.studiul_zilei --aduce 2018`, 55 s, copia locală crește de la 40 la 50 MB). Exercițiu, netestat: vezi
„Ce înseamnă”, punctul 4.

**Verificările de dinainte de cifre.**
- Ora, pe anii noi: TLV 2018–2021, mediana primei execuții 10:00:06 iarna (236 de zile) și 10:00:02 vara (255), a
  ultimei 17:58: ora României, ca pe 2022–2026.
- Anii fără execuții în copie sunt listări: PE, CFH, H2O, PTENGETF fără nimic pe 2018–2021; ONE, TTS, AQ, EVER numai
  din 2021.
- Aceleași cazuri ca în studiul zilei: până la închidere, pe 2022–2026, **121.802**, exact numărul de acolo.
- Un caz refăcut de mână, din execuțiile brute: TLV, 13.11.2026, 12:00: S1 = 0, S2 = +0,6529%, S3 = 0,
  S4 = 0,1082%, S8 = 0,857, la fel ca în cod; pragul de cost 37,2901 (ca în studiul zilei), închiderea 37, deci
  evenimentul nu s-a petrecut, iar netul e −117,10 lei, costul dus-întors.
- Cazuri: 566.808 pe 2018–2026, pe toate orizonturile. Lăsate deoparte: 3.473 de momente fără preț, 660 fără zi de
  ieșire (sfârșitul datelor), 832 a doua zi și 4.151 pe o săptămână pentru un eveniment corporativ în orizont.

**Precizări, fără schimbarea planului** (planul nu le spunea; alese înainte de rulare, nu după):
- S8 poate trece de 1 sau coborî sub 0: ask-ul de la moment poate fi peste maximul sau sub minimul execuțiilor de
  până atunci. Formula e cea din plan, netăiată.
- În regresie, semnele standardizate se taie la ±5 (S6 are zile de 50 de ori media), iar potrivirea are o
  penalizare de 0,000001 pe coeficienți, numai pentru stabilitatea calculului.
- Până la închidere, un caz fără nicio execuție după moment are evenimentul „nepetrecut” (n-ai la cine vinde) și
  intră fără net în rândul „în bani”, ca în studiul zilei.

**Variantele: 9 pe orizont, 27 în total**; s-a judecat câte una pe orizont, cea aleasă pe 2019–2021. Câștigul Brier
față de reper (peste zero: varianta ghicește mai bine decât reperul):

| varianta | închidere: alegere | judecată | 22–23 | 24–26 | a doua zi: alegere | judecată | 22–23 | 24–26 | săptămâna: alegere | judecată | 22–23 | 24–26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 S1 mișcarea de dimineață | +0,0016 | +0,0029 | +0,0021 | +0,0033 | +0,0043 | +0,0062 | +0,0059 | +0,0064 | +0,0006 | +0,0018 | +0,0014 | +0,0021 |
| P2 S2 ziua de ieri | +0,0066 | +0,0037 | +0,0037 | +0,0037 | +0,0040 | +0,0037 | +0,0020 | +0,0046 | +0,0000 | +0,0015 | +0,0011 | +0,0017 |
| P3 S3 deschiderea | +0,0005 | +0,0006 | +0,0021 | −0,0002 | +0,0004 | +0,0003 | +0,0013 | −0,0003 | −0,0003 | −0,0003 | −0,0003 | −0,0004 |
| P4 S4 spread-ul | +0,0004 | +0,0003 | +0,0007 | +0,0001 | +0,0013 | +0,0004 | +0,0007 | +0,0003 | +0,0017 | +0,0006 | +0,0014 | +0,0001 |
| P5 S5 agitația obișnuită | +0,0099 | +0,0086 | +0,0006 | +0,0124 | +0,0116 | +0,0079 | +0,0003 | +0,0121 | +0,0035 | −0,0002 | −0,0063 | +0,0033 |
| P6 S6 activitatea | +0,0012 | +0,0020 | +0,0020 | +0,0019 | +0,0018 | +0,0020 | +0,0020 | +0,0021 | −0,0010 | +0,0009 | +0,0012 | +0,0008 |
| P7 S7 piața | +0,0003 | +0,0016 | +0,0018 | +0,0016 | +0,0032 | +0,0049 | +0,0062 | +0,0042 | +0,0010 | +0,0022 | +0,0020 | +0,0024 |
| P8 S8 locul în banda zilei | +0,0008 | +0,0011 | +0,0007 | +0,0012 | +0,0002 | +0,0010 | +0,0007 | +0,0011 | −0,0001 | +0,0001 | −0,0000 | +0,0002 |
| **P9 toate semnele** | **+0,0104** | **+0,0131** | **+0,0089** | **+0,0151** | **+0,0243** | **+0,0147** | **+0,0090** | **+0,0177** | **+0,0097** | **+0,0040** | **−0,0016** | **+0,0073** |

Cazuri pe 2019–2021 / 2022–2026: închidere 52.935 / 121.802, a doua zi 52.730 / 121.143, o săptămână 51.918 / 118.505.
Brier-ul reperului pe 2022–2026: 0,0943, 0,1785, 0,2382.

**Verdictul, pe criteriul planului** (aleasă pe 2019–2021, în toate trei cazurile P9):

| orizont | verdict | interval pe zile, 5%–95% (informație) | față de frecvențele fixe (informație) |
|---|---|---|---|
| până la închidere | **trece** | +0,0093 … +0,0168 | +0,0123 |
| a doua zi | **trece** | +0,0092 … +0,0200 | +0,0136 |
| o săptămână | **nu trece** (2022–2023: −0,0016) | +0,0005 … +0,0077 | +0,0024 |

**În bani** (informație, 2022–2026, 15.000 de lei pe caz, fără impozit):

| orizont | cazurile cu predicția ≥ 2 × reperul | peste cost | netul mediu pe caz | toate cazurile: netul mediu |
|---|---|---|---|---|
| până la închidere | 3.380 | 19,2% (la întâmplare, 10,7%, studiul zilei) | **−129,80 lei** | −140,43 lei |
| a doua zi | 1.361 | 39,5% (la întâmplare, 23,2%, studiul zilei) | **−29,04 lei** | −133,96 lei |
| o săptămână | 0 (reperul e ~40%; dublul lui nu se prezice) | — | — | −72,80 lei |

**Ce înseamnă, în cuvinte obișnuite.**
1. **Predicția știe ceva, puțin, iar pe ambele jumătăți**: până la închidere și a doua zi, alege cazurile care ies
   peste cost cu 1,3–1,5% mai bine decât reperul (câștigul Brier), iar intervalul pe zile nu atinge zero. Nu e noroc
   pe o perioadă.
2. **Cea mai mare parte din ce știe vine din agitația titlului** (S5): titlurile care se mișcă mult trec pragul de cost
   mai des, dar coboară și mai des sub el. Asta înseamnă că predicția prinde cât de mult se mișcă prețul, nu în ce
   direcție. Pe a doua zi ajută și mișcarea de dimineață (S1) și piața (S7).
3. **În bani, tot pierde.** Când predicția vede un caz de cel puțin două ori mai bun decât de obicei, cazul iese
   peste cost de aproape două ori mai des, dar netul mediu rămâne negativ: −130 de lei în aceeași zi (față de −140
   la întâmplare) și −29 de lei a doua zi (față de −134). Impozitul pe câștiguri n-ar face decât să-l scadă. A doua zi
   e cel mai aproape de zero, deci locul în care un semn nou ar putea face diferența.
4. **Criteriul planului a trecut pe două orizonturi, dar el măsoară dacă predicția știe ceva, nu dacă ce știe acoperă
   costul.** De aceea predicțiile rămân aici marcate „exercițiu, netestat”: dacă ajung recomandare, cu criteriul
   Brier sau și cu o condiție în bani, decide autorul (un document de lucru privat).
   **Decizia autorului, 15.11.2026**: nici una, nici alta: predicțiile nu sunt bune, iar scopul e un algoritm mai
   bun, pe care autorul să-l poată vedea și verifica (un document de lucru privat).
5. **Pe o săptămână, nu trece**: pe 2022–2023, varianta aleasă ghicește mai prost decât reperul.
