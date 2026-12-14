# MyMoneyLab — regula de intrare și de ieșire, revizuită: planul și rezultatele

> **Parțial istoric** (B63, auditul v2): modulul variantelor, `intrare_iesire_variante`, a ieșit din aplicație pe 18.11.2026 (`0e29222f`, relansarea, etapa B). Codul lor e în git, la commitul de dinaintea scoaterii; restul documentului descrie codul de azi.

*Planul, scris și comis pe 17 noiembrie 2026, înaintea codului și a oricărei rulări a variantelor. Decizia autorului, în
aceeași zi: „întâi regula revizuită, trebuie să găsim o regulă funcțională, altfel e muncă degeaba”. Rezultatele se
adaugă sub „Rezultatele”, fără să schimbe planul; o abatere de la plan se scrie acolo, cu motivul. Nicio variantă nu
ajunge pe pagină fără „da”-ul autorului; până atunci, toate sunt „exercițiu, netestat”.*

## Întrebarea, în cuvinte obișnuite

Regula validată (intrarea la suport, pragul la fundul recent − 2 × ATR, ținta la prima rezistență cu câștigul de cel
puțin 2 ori pierderea) n-a trecut proba (`docs/Intrare-iesire-proba.md`): pe 296 de intrări a câștigat în medie 0,0%,
față de o creștere de 0,7% a unei cumpărări într-o zi oarecare ținute la fel de mult. Pricina văzută: pragul stă des
chiar sub intrare, iar prețul care atinge suportul îl străpunge și atinge și pragul.

Întrebarea de aici: **există o variantă a regulii care, aleasă pe anii vechi, bate reperul și pe anii pe care alegerea
nu i-a văzut?** Dacă nu există, se spune, cu cifrele.

## Ce rămâne ca în proba regulii validate

Titlurile (TGN și cele 22 ale studiului zilei), costurile (comisioanele, fixul și impozitul de pe prima pagină, pe
15.000 de lei, cu cotele din 2026), prețurile cu dividendele adunate, ordinul de cumpărare la limită valabil 5 ședințe,
regula zilei cumpărării (dacă minimul atinge și pragul, ieșirea la prag, ținta nu se ia în seamă), câte o poziție
deodată pe titlu, cel mult 250 de ședințe, zilele rezultatelor (numai anuale și semestriale). Tot ce nu se schimbă mai
jos se face exact ca în `intrare_iesire.proba`.

## Variantele (8, numărul lor stă lângă rezultat)

| | Varianta | Ce se schimbă față de regula validată |
|---|---|---|
| R0 | regula validată | nimic; stă în listă ca referință și poate fi aleasă ca oricare |
| R1 | pragul la cel puțin 3% sub intrare | nu se intră când pragul e mai aproape de 3% sub prețul de intrare |
| R2 | pragul la cel puțin 6% sub intrare | la fel, cu 6% |
| R3 | pragul la cel puțin 9% sub intrare | la fel, cu 9% |
| R4 | pragul la 3 × ATR | pragul = fundul recent − 3 × ATR (celălalt capăt al regulii din Manual, „2–3 ATR”), peste tot unde regula folosea 2 × ATR: la intrare, la raportul țintei și la pragul care urcă |
| R5 | pragul cel puțin 2 × ATR sub intrare | pragul de intrare = cel mai mic dintre pragul regulii și intrarea − 2 × ATR (ATR-ul zilei semnalului); raportul țintei se socotește cu el; apoi urcă odată cu pragul regulii, nu coboară |
| R6 | intrarea la ruperea rezistenței | semnalul: închiderea zilei peste o rezistență (din ultimul an, cu ce se știa în ziua dinainte) sub care închisese ziua dinainte; aceleași opriri pentru trend și rezultate; cumpărarea la deschiderea zilei următoare; pragul ca în regulă (fundul recent − 2 × ATR, care urcă), și dacă nu e sub prețul de cumpărare nu se intră; **fără țintă**: ieșirea numai la prag sau la 250 de ședințe |
| R7 | regula validată cu impulsul pe plus | se intră numai când impulsul 12−1 (creșterea, cu dividende, de acum 12 luni până acum o lună) e pe plus; singurul semn al analizei TGN peste reper și familia cu cele mai multe probe în studii |

R6 e „intrarea la ruperea rezistenței”, lăsată la validare ca a doua regulă, „de probat separat”
(deciziile închise (private)). Pragul fix în procente, lăsat tot atunci, nu e variantă aici: R1–R3 nu mută pragul, doar
refuză intrările cu pragul prea aproape; R5 îl mută cu o distanță în ATR, nu în procente.

**Ce s-a văzut înainte de plan.** Pragul de 6% din R2 vine din tabelul probei, socotit pe tot istoricul, deci și pe
anii de judecată. De aceea filtrul are trei valori, iar alegerea dintre ele se face numai pe anii vechi; judecata lui
rămâne totuși mai puțin curată decât a celorlalte variante, și se spune lângă rezultat.

## Anii

- **Alegerea: intrările cu ziua cumpărării în 2017–2021** (de la al doilea an de istoric al fiecărui titlu; pe acești
  ani au istoric 14 titluri, TGN printre ele).
- **Judecata: intrările din 2022 – 16.11.2026**, cu cele două jumătăți: **2022–2023** și **2024–2026**.
- Intrarea se numără în anul zilei de cumpărare; ieșirea poate cădea în anul următor (mediana ținerii în proba
  regulii validate: 5 ședințe).

## Reperul

Ca în proba regulii validate, dar pe aceeași perioadă: pentru fiecare intrare, câștigul net mediu al unei cumpărări la
închiderea unei zile oarecare **din aceeași perioadă** (alegere sau judecată) pe același titlu, ținută tot atâtea
ședințe, cu aceleași costuri. **Avantajul** unei intrări = câștigul ei net − reperul ei.

## Alegerea și criteriul

1. **Alegerea, pe 2017–2021**: varianta cu cel mai mare avantaj mediu pe intrare, dintre cele cu **cel puțin 20 de
   intrări** în acești ani; numai dacă avantajul ei e peste zero. La egalitate, ordinea din tabel. Dacă nicio variantă
   n-are avantaj peste zero, verdictul e „nimic ales”, și se spune.
2. **Judecata, pe 2022–2026**: varianta aleasă trece dacă are, toate deodată:
   - **avantajul mediu peste zero** pe toată perioada **și pe fiecare jumătate** (2022–2023, 2024–2026);
   - **câștigul net mediu pe intrare peste zero** pe toată perioada (o regulă care bate reperul într-o piață care
     scade, dar pierde bani, nu e funcțională);
   - **cel puțin 30 de intrări**.
3. Dacă trece, propunerea către autor e ea, cu cifrele. Dacă nu, nicio variantă nu se propune pe pagină.

**Ce se arată alături, ca informație, nu ca criteriu:**
- toate cele 8 variante pe anii de judecată, ca să se vadă dacă alegerea a nimerit sau a fost noroc;
- intervalul avantajului pentru varianta aleasă: 2.000 de reeșantionări ale lunilor calendaristice din anii de
  judecată (intrările din aceeași lună se mișcă împreună), a 5-a și a 95-a percentilă;
- **în bani**: câștigul net mediu în lei pe 15.000 de lei și numărul intrărilor pe plus, pe ani;
- varianta aleasă pe fiecare titlu, pe anii de judecată.

## Ce nu acoperă

- Aceleași limite ca proba regulii validate: rezultatele pe trimestru lipsesc, coada ordinelor (ordinul atins se
  socotește executat, deci proba e prea optimistă), volumul zilei, mărirea poziției și ieșirea celui care deține.
- R6 cumpără la deschidere, fără coadă, dar și fără să știe cât de departe deschide prețul.
- Intrările nu sunt independente: titlurile se mișcă împreună în aceleași perioade.
- Lista titlurilor e cea a lichidității de azi, aplicată anilor trecuți.

## Rezultatele

*Rulate pe 17 noiembrie 2026, după commitul planului (`73b18af`), pe istoricul până la 16.11.2026:
`py -m mymoneylab.intrare_iesire_variante` (modulul `intrare_iesire_variante.py`; testul
`tests/test_intrare_iesire_variante.py` ține că R0 dă exact cele 296 de intrări ale probei regulii validate). Nicio
abatere de la plan.*

### Verdictul: nicio variantă nu trece

**Aleasă pe 2017–2021: R2** (pragul la cel puțin 6% sub intrare), cu avantajul cel mai mare dintre variantele cu cel
puțin 20 de intrări: câștigul net cu 2,9 puncte procentuale peste reper. R3 avea avantajul mai mare (4,5 puncte), dar
numai 9 intrări, sub pragul de 20 al planului.

**Pe 2022–2026, R2 nu trece**: câștigul net mediu e o creștere de 1,2%, dar cumpărarea într-o zi oarecare, ținută la fel
de mult, a adus o creștere de 3,0%; avantajul e deci **−1,8 puncte** (−4,2 pe 2022–2023, +0,6 pe 2024–2026). Intervalul
avantajului pe luni (5%–95%, informație): de la −4,7 la +1,5 puncte. 14 din 40 de intrări pe plus.

Cum alegerea a căzut pe R2, iar R2 n-a trecut, **planul nu are ce propune**. Rândurile de mai jos sunt informație.

### Toate variantele

Câștigul net și reperul, mediile pe intrare (+ creștere, − scădere); avantajul = câștigul net − reperul, în puncte
procentuale.

| | varianta | alegere 2017–2021: intrări · net · reper · avantaj | judecată 2022–2026: intrări · net · reper · avantaj · pe plus | avantaj 2022–2023 | avantaj 2024–2026 |
|---|---|---|---|---|---|
| R0 | regula validată | 108 · +0,7% · +0,1% · +0,6 | 188 · −0,4% · +0,7% · −1,1 · 41 din 188 | −1,7 (84) | −0,5 (104) |
| R1 | pragul ≥ 3% sub intrare | 54 · +1,7% · +0,8% · +0,9 | 95 · +0,1% · +1,6% · −1,5 · 29 din 95 | −2,3 (47) | −0,8 (48) |
| **R2** | **pragul ≥ 6% sub intrare** | **24 · +4,2% · +1,3% · +2,9** | **40 · +1,2% · +3,0% · −1,8 · 14 din 40** | **−4,2 (20)** | **+0,6 (20)** |
| R3 | pragul ≥ 9% sub intrare | 9 · +6,7% · +2,2% · +4,5 | 17 · +3,9% · +3,3% · +0,6 · 8 din 17 | −0,9 (7) | +1,7 (10) |
| R4 | pragul la 3 × ATR | 97 · +1,2% · +0,4% · +0,8 | 141 · −0,6% · +0,8% · −1,4 · 27 din 141 | −2,1 (62) | −0,8 (79) |
| R5 | pragul ≥ 2 × ATR sub intrare | 111 · +1,0% · +0,1% · +0,9 | 183 · +0,1% · +0,7% · −0,6 · 50 din 183 | −1,7 (83) | +0,3 (100) |
| R6 | ruperea rezistenței, fără țintă | 164 · +7,0% · +5,1% · +1,8 | 290 · +7,8% · +7,1% · +0,7 · 110 din 290 | −2,3 (115) | +2,7 (175) |
| R7 | regula validată, cu impulsul pe plus | 74 · −0,2% · +0,1% · −0,2 | 143 · −1,0% · +0,3% · −1,3 · 25 din 143 | −2,0 (52) | −0,9 (91) |

Între paranteze, numărul intrărilor. ATR = cât se mișcă prețul de obicei într-o zi (media pe 14 ședințe).

**Ce se vede.**
- **Alegerea n-a nimerit, și nici n-avea ce nimeri.** Șapte din cele opt variante au avantajul peste zero pe 2017–2021;
  pe 2022–2026, numai două (R3 și R6), și niciuna pe 2022–2023. Ce a mers pe anii vechi nu s-a păstrat.
- **Filtrul distanței (R1–R3) face mai puține intrări, dar nu mai bune decât reperul.** Cu cât pragul cerut e mai
  departe, cu atât mai puține intrări și cu atât mai lungi; reperul crește odată cu ținerea (o acțiune ținută mai mult
  urcă de obicei mai mult), iar câștigul nu ține pasul. R3 e pe plus cu 0,6 puncte pe 17 intrări: prea puține ca să
  spună ceva, și sub pragul planului și pe alegere.
- **R6, cumpărarea la ruperea rezistenței, singura cu avantaj pe plus pe tot intervalul judecății** (+0,7 puncte, 290
  de intrări), **nu trece**: pe 2022–2023 pierde 2,3 puncte față de reper. Pe ani, avantajul e pe plus numai în 4 din
  10 (2019, 2020, 2021, 2025), iar 2025 singur (+15,0 puncte, 52 de intrări) duce media; fără el, judecata ar fi pe
  minus (−2,4 puncte). Intervalul pe luni: de la −2,4 la +4,7 puncte, deci zero e înăuntru. Ținerea, mediana pe ani, între 21 și 95 de
  ședințe; iese
  aproape mereu la prag (418 din 454 de intrări). Pe TGN, pe 2022–2026: 15 intrări, 7 pe plus, avantaj +4,5 puncte.
- **R0, regula validată, pe judecată**: avantajul −1,1 puncte, intervalul pe luni de la −2,0 la −0,1, deci sub zero de
  tot; pe 2017–2021 părea pe plus (+0,6).

### R2 pe ani (informație)

| anul | intrări | pe plus | câștigul net mediu, lei pe 15.000 | avantajul |
|---|---:|---:|---:|---:|
| 2018 | 6 | 1 | scădere de 632 | −6,7 |
| 2019 | 6 | 4 | creștere de 1.371 | +8,0 |
| 2020 | 12 | 6 | creștere de 888 | +5,2 |
| 2022 | 13 | 3 | scădere de 112 | −4,9 |
| 2023 | 7 | 2 | creștere de 40 | −2,9 |
| 2024 | 5 | 1 | scădere de 941 | −7,1 |
| 2025 | 9 | 6 | creștere de 1.221 | +4,2 |
| 2026 | 6 | 2 | creștere de 344 | +1,7 |

În 2017 și 2021, nicio intrare. Pe titluri, pe 2022–2026, R2 are 1–8 intrări pe fiecare: prea puține ca să se spună
ceva pe un titlu anume.

### R6 pe ani (informație, în afara criteriului)

| anul | intrări | pe plus | net mediu | reperul | avantajul | ținerea, mediana în ședințe |
|---|---:|---:|---:|---:|---:|---:|
| 2017 | 12 | 8 | +5,0% | +6,4% | −1,4 | 94,5 |
| 2018 | 42 | 6 | −2,9% | +1,9% | −4,8 | 22,5 |
| 2019 | 28 | 15 | +11,4% | +9,5% | +1,9 | 59,5 |
| 2020 | 47 | 23 | +15,6% | +6,5% | +9,1 | 46 |
| 2021 | 35 | 12 | +4,3% | +3,2% | +1,1 | 35 |
| 2022 | 56 | 17 | +1,2% | +5,8% | −4,6 | 38,5 |
| 2023 | 59 | 27 | +8,5% | +8,7% | −0,2 | 47 |
| 2024 | 65 | 13 | +0,1% | +4,2% | −4,2 | 32 |
| 2025 | 52 | 27 | +30,0% | +15,0% | +15,0 | 64,5 |
| 2026 | 58 | 26 | +2,4% | +3,1% | −0,7 | 21 |

### Ce urmează din asta

Pe istoricul de care dispune proiectul, **nici regula validată, nici cele șapte variante ale ei nu bat cumpărarea
într-o zi oarecare** pe anii pe care alegerea nu i-a văzut. O a doua rundă de variante pe același istoric ar alege din
nou printre ani deja văzuți: tocmai potrivirea pe trecut de care planul voia să se ferească. Propunerea către autor:
un document de lucru privat.
