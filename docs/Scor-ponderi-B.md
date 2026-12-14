# MyMoneyLab — ponderile scorului pe ținta B: planul, comis înaintea primei rulări

> **Scos din aplicație pe 18.11.2026** (relansarea, etapa B), odată cu bucla seară → dimineață: „Predicții” alege din nou după randament. Codul e în git, la commitul de dinaintea scoaterii; documentul rămâne ca istoric.

*7 noiembrie 2026. Ținta aleasă de autor: **B**, câștigul net pe o săptămână. Decizia de fond: ponderile se scot din
bucla seară → dimineață → seara următoare, pe cifre, nu din preferințe (un document de lucru privat, 3.11.2026).
Planul de față fixează, înainte de orice cifră, ținta, cohortele, formula ponderilor și ce se raportează; o schimbare
după prima rulare se face cu commit separat și cu motivul scris aici, nu în tăcere. Codul: `src/mymoneylab/ponderi_scor.py`.*

## Ținta B, pe o emisiune dintr-o cohortă

O **cohortă** = o seară a buclei: ședința `s1` din `descarcari/«s1»/bucla.json` (numai ședințele cu ziua întreagă,
`bucla_cumulata.sedinte`), cu seara ei `z0` (`zi_seara`) și emisiunile ei (aceleași pe care le judecă bucla).
`s5` = a cincea zi de bursă după `z0` (s1, s2, …, s5; `zile_bursa`). Cohorta intră numai când `s5` are ziua întreagă
descărcată (rândul zilei în istoricul lipit); până atunci e „deschisă” și se numără separat.

- **Cumpărarea:** în ședința `s1`, la referința din seara `z0` (închiderea ultimei zile cu tranzacții pe REGT până la
  `z0`, ca în `seara.py`), decontarea T+2. Cantitatea = cât cumpără suma autorului (`lichiditate.SUMA`, 10.000 de lei):
  ⌊SUMA / ((referința + dobânda acumulată la decontare) × (1 + comisionul))⌋, cel puțin 1.
- **Vânzarea:** în ședința `s5`, la închiderea ultimei zile cu tranzacții pe REGT până la `s5` inclusiv. O emisiune
  fără nicio tranzacție între `s1` și `s5` nu intră (prețul ei ar fi tot cel din seara `z0`) și se numără separat.
- **B** = profitul net din `calculator.calculeaza` (din preț + dobânda câștigată − comisioanele de cumpărare și de
  vânzare, cu profilul emisiunii) / totalul plătit la cumpărare × 100, în %.

## Componentele, în seara `z0`

Valorile din `scor.valori`, pe raportul pe „toate” din ziua `z0` (`raport.rapoarte(z0)`): exact ce ar vedea scorul
pus în seara aceea. Toate cele nouă: `y`, `lichiditate`, `bid_ask`, `curba`, `saptamana`, `dm`, `fata_de_100`,
`valoare`, `volum`.

## Ponderile

1. Pe fiecare cohortă și componentă: corelația de rang Spearman ρ între valoarea componentei și B, pe emisiunile cu
   amândouă (egalitățile, rangul mediu). Cohortele cu mai puțin de 10 perechi pe o componentă nu intră la ea.
2. ρ al componentei = media ρ pe cohorte, ponderată cu numărul perechilor.
3. **Pragul zgomotului** = 2 / √n, n = mediana perechilor pe cohortă (cohortele se suprapun în 4 din 5 ședințe, deci
   nu sunt independente: pragul pe o singură cohortă e cel prudent). |ρ| sub prag → ponderea 0, „în zgomot”.
4. Direcția:
   - componentele cu direcția scrisă în `scor.COMPONENTE` (`y`, `lichiditate`, `bid_ask`, `dm` — la `dm`, preferința
     autorului): ponderea = ρ × direcția, când e peste prag; măsurată în sens opus direcției → ponderea 0, spusă ca
     atare (direcția nu se întoarce aici);
   - componentele fără direcție (`curba`, `saptamana`, `fata_de_100`, `valoare`, `volum`): direcția = semnul lui ρ,
     ponderea = |ρ|, când e peste prag.
5. Ponderile se împart la suma lor (Σ = 1), la 3 zecimale. Dacă toate sunt 0, fișierul ponderilor nu se scrie.

## Ce se scrie

- `date/scor_ponderi.json` (`scor.PONDERI`): `{"tinta": "B", "stare": "exercițiu, netestat", "cohorte": k,
  "perechi": N, "ponderi": {…}, "directii": {…}}`; `scor.incarca_ponderi` citește și forma veche (numai ponderile).
- `date/piata/bvb/istoric/descarcari/ponderi-scor.txt`: pe componentă, ρ, câte perechi, pragul, direcția, ponderea;
  cohortele intrate, deschise și emisiunile scoase (fără tranzacții în săptămână).
- Alături, nefolosit la ponderi: B mediu pe cohortă și B numai pe emisiunile la care cumpărarea la referință a fost
  atinsă în `s1` (`in_zi` la „la ref.” din buclă), ca să se vadă cât schimbă presupunerea execuției.

Rularea: `py -m mymoneylab.ponderi_scor`. Prima rulare pe date reale, după acest commit. Se reface la cerere, pe măsură
ce se încheie cohortele.

## Ce nu acoperă

- Execuția: B presupune cumpărarea la referință în `s1` și vânzarea la închiderea lui `s5`; nici una nu e garantată
  (la referință, în zi, s-a atins 58% din cazuri pe primele 4 ședințe ale buclei).
- Rotația zilnică a autorului (vânzarea la ~0,3% în orice zi a săptămânii) nu e B: B fixează ieșirea la 5 ședințe.
- Câteva cohorte nu fac o regulă (datoria 11): ponderile ies „exercițiu, netestat”, cu numărul cohortelor alături.
- Spearman vede numai legături monotone; o componentă bună numai la mijloc (de pildă, o durată medie) apare slabă.

## Schimbări ale planului

- **8 noiembrie 2026, suma de la cumpărare: 5.000 → 10.000 de lei.** Motivul: autorul a mărit suma pe care o investește
  în Fidelis la 10.000 de lei, iar lichiditatea și cantitatea se măsoară la suma lui (`lichiditate.SUMA`, decizia din
  un document de lucru privat). Făcută înaintea oricărei cifre: rularea de pe disc avea 0 cohorte încheiate. Efectul
  pe B (în % din totalul plătit) e numai rotunjirea la ban a cantității; componenta „lichiditatea” a scorului se
  schimbă, fiindcă numără zilele care acoperă cantitatea.

## Rulările

- **9 noiembrie 2026, 19:23, după seara de luni** (rularea de la 19:03: 54 de emisiuni din API, 1 eroare, la R2711B,
  valoarea tranzacțiilor refăcută 2716,61 față de 2716,51 în `DailyValues`; rândul zilei, între rularea de la 18:19, care
  nu-l avea, și cea de la 19:03). O cohortă încheiată: ședința 03.11 (seara 02.11 → 09.11), cu **2 emisiuni**, nu ~76: în
  dimineața de 03.11 s-au descărcat numai 2 (`jurnal.txt`, 10:35), iar bucla ședinței judecă ce a venit dimineața; din
  04.11, 73–76. Sub `MIN_PERECHI` (10), cohorta nu intră la nicio componentă: toate ponderile 0, fișierul ponderilor nu se
  scrie. Planul nu se schimbă. Prima cohortă cu ~76 de emisiuni, ședința 04.11, se încheie cu seara de marți, 10.11:
  atunci intră singură (cea de 03.11 rămâne sub prag), deci tot pe o cohortă, cum a hotărât autorul.
- **9 noiembrie 2026, seara: dimineața de 03.11, refăcută** (decizia autorului, „refă”). Planul nu se schimbă: aceeași
  regulă, cohorta = emisiunile buclei. Dimineața de 03.11 fusese proba de mână a descărcării de dimineață (rulată la
  10:35:31, pe R3201A și R3010A); cea programată, pe toate, merge din 04.11. Tranzacțiile zilei întregi de 03.11, pe
  toate cele 76, cu ora, erau pe disc (seara de la 18:19). Pe celelalte 74, fișierul dimineții s-a refăcut din ele:
  aceleași rânduri, până la 10:35:31 inclusiv (`descarcat` din `dimineata/sursa.json`); 16 au tranzacții până atunci
  (39 de rânduri), 58 numai capul. R3201A și R3010A, neatinse (`cmp` față de copie). În `dimineata/sursa.json`, numărătorile
  celor 74 și cheia `refacut` (ziua, lista, de unde); nicio citire nu se strică de ea (`deschidere.dimineata`, `_taieturi`,
  `datele`: probate). Copia dinainte: `tmp-copie-inainte-de-refacerea-diminetii-3nov/`, în rădăcină. Bucla de 03.11,
  rescrisă cu `bucla.salveaza` (`py -m mymoneylab.bucla` numai afișează): **2 emisiuni înainte, 76 acum**, 17 cu
  tranzacții dimineața; intrările lui R3201A și R3010A din `bucla.json`, identice; bucla cumulată, 300 → 374 de
  emisiuni-ședințe.
  **Nepotrivirea:** bvb.ro dă tranzacțiile cu până la 15 minute întârziere (`deschidere.INTARZIERE_BVB`), deci dimineața
  refăcută poate avea tranzacții pe care descărcarea de atunci nu le vedea: între 10:20:31 și 10:35:31 sunt 9 rânduri,
  pe 5 emisiuni (R2804B, 4; R2810B, 2; R2706A, R2712D, R3610A, câte 1). Atinge
  numai partea „dimineață → închidere” a buclei (ce limită era deja atinsă dimineața); nu atinge B (referința din seara
  02.11, închiderea lui 09.11) și nici componentele (raportul din seara 02.11), nici „desch.” și „în zi” (din ziua întreagă).
- **9 noiembrie 2026, seara, după refacerea dimineții de 03.11 (commit `1bf231b`):** prima rulare a oprit-o R2711A
  (decontarea 05.11, în ultimele 30 de zile dinaintea cuponului din 19.11, fără data de referință în `emisiuni.json`):
  dobânda de la cantitate se calcula în afara `try`-ului care scoate deja emisiunea când calculatorul refuză din același
  motiv. Mutată înăuntru: scăpare a codului, nu schimbare a planului. O cohortă încheiată, ședința 03.11 (seara
  02.11 → 09.11): 76 de emisiuni, **68 intrate**, 8 scoase: 4 fără tranzacții în săptămână (R2808A, R2909A, R2912C,
  R3008A), 4 fără data de referință a cuponului din 19.11 (R2711A, R2711B, R2911A, R3111A). Pragul 2 / √68 = 0,243.
  Peste prag: `y` +0,308, `curba` +0,525, `saptamana` −0,273, `fata_de_100` −0,246; în zgomot: `lichiditate`,
  `bid_ask`, `dm`, `valoare`, `volum`. Ponderile: `y` 0,228, `curba` 0,389, `saptamana` 0,202, `fata_de_100` 0,182
  (rotunjite la 3 zecimale, însumează 1,001), scrise în `date/scor_ponderi.json`, „exercițiu, netestat”, 1 cohortă.
  B mediu: −0,251% pe 68; −0,208% pe cele 30 cu cumpărarea la referință atinsă în 03.11. ρ refăcut independent (ranguri
  medii scrise separat): aceleași cifre pe toate cele nouă. Gardianul `test_nicio_pondere_pusa_de_agent`, schimbat cu
  motiv: fișierul poate exista, dar trebuie să fie exact ce iese din date, refăcut în test.
  **Ce nu acoperă:** o singură cohortă (cea de 04.11 se încheie marți, 10.11); cele 4 fără data de referință lipsesc
  până se trece data în `emisiuni.json`; scorul nu e folosit încă nicăieri în pagină („Predicții” ordonează tot după
  randament, `forecast.py`).
- **9 noiembrie 2026, seara, refăcută după datele de referință.** Cele 4 scoase pentru data de referință lipsă o au acum,
  ca toate emisiunile nescadente: 84 de emisiuni, 320 de cupoane, din bvb.ro, tabul „Detalii instrument”, „Informatii
  cupoane” (`emisiuni.json`, `referinte`; fiecare rând verificat față de calendarul din cod, iar cele 3 cunoscute
  înainte, aceleași). Planul nu se schimbă; s-au completat datele, cu efect dincolo de cele 4: curba din 02.11 se
  potrivește pe 50 de emisiuni, nu pe 46 (coeficienții refăcuți independent, cu regula lui Cramer, aceiași ca ai
  programului), deci se mișcă și componenta `curba` a tuturor. Rularea: 76 de emisiuni, **72 intrate**, 4 scoase (fără
  tranzacții în săptămână: R2808A, R2909A, R2912C, R3008A); pragul 2 / √72 = 0,236. Peste prag: `y` +0,301, `bid_ask`
  −0,246, `curba` +0,544, `saptamana` −0,276, `fata_de_100` −0,260; în zgomot: `lichiditate`, `dm`, `valoare`, `volum`.
  Ponderile: `y` 0,185, `bid_ask` 0,151, `curba` 0,334, `saptamana` 0,170, `fata_de_100` 0,160 (Σ 1,000), „exercițiu,
  netestat”, 1 cohortă. B mediu: −0,261% pe 72; −0,179% pe cele 33 atinse. Față de rularea dinainte, `bid_ask` a
  trecut pragul (−0,209 → −0,246): pe o singură cohortă, 4 emisiuni în plus mută o componentă de la o parte la alta a
  pragului — de aceea ponderile rămân „exercițiu, netestat”. Buclele scrise (03.11–09.11), refăcute în memorie: aceleași.
- **11 noiembrie 2026, 08:00, după seara de marți: a doua cohortă.** Seara de 10.11 (`jurnal.txt`): la 18:19, 22 din
  API și 54 de erori (rândul zilei încă lipsă în `DailyValues`, ca în serile de dinainte); la 19:03, 53 din API și o
  eroare, **R3610A**: `Trades` dă 14 execuții și 595 de titluri, `DailyValues` 12 și 585; la 22:00, aceeași. Fără
  fișierele lui R3610A, bucla de 10.11 nu s-a scris. Reluat dimineața, în API: aceleași cifre; diferența e o singură
  linie, 15:28:29, 99,3702, 10 titluri, 2 execuții, care repetă execuția de la 15:25:16 (un dublet în `Trades`). Pagina
  bvb.ro (rezerva, sursa rândului zilei) dă 12 execuții, 585 de titluri, 58.739,61 lei — ca `DailyValues`; suma celor
  12 linii, exact valoarea. Istoricul (numai rândul zilei, cum scrie seara), tranzacțiile și registrul lui R3610A, de pe
  bvb.ro, descărcate la 07:58, înaintea ședinței, puse în `descarcari/2026-11-10/`, cu motivul în `sursa.json`, cheia
  `de_pe_bvb` (registrul e cel de dimineață, nu cel din seara de 10.11). Bucla de 10.11, scrisă (`bucla_zilei`); ședința
  față de seară, 77 identice; linia, în `jurnal.txt`.
  Rularea: **2 cohorte încheiate**, 02.11 → 09.11 (72) și 03.11 → 10.11 (**73 intrate**, 3 scoase, fără tranzacții în
  săptămână: R2808A, R2909A, R2912C); 145 de perechi, pragul 2 / √72,5 = 0,235. Peste prag: `y` +0,410, `bid_ask`
  −0,269, `curba` +0,589, `saptamana` −0,338, `fata_de_100` −0,348; în zgomot: `lichiditate` +0,063, `dm` −0,063,
  `valoare` +0,091, `volum` +0,087. Ponderile: `y` 0,210, `bid_ask` 0,138, `curba` 0,301, `saptamana` 0,173,
  `fata_de_100` 0,178 (Σ 1,000), „exercițiu, netestat”, 2 cohorte. Față de o cohortă: aceleași cinci componente peste
  prag, toate cinci mai departe de el; `curba` rămâne cea mai grea (0,334 → 0,301), `y` crește (0,185 → 0,210).
  B mediu pe 03.11: −0,275% pe 73; −0,333% pe cele 34 atinse. Testele: 510, toate trec (gardianul ponderilor inclus).
  „Predicții”, ședința 11.11 (datele până la 10.11): cu ponderile vechi, R3204A, R2805A, R2809A, R3201A, R2801A,
  R2804C, R2712A, R3110A, R2803C, R2808B; cu cele noi, R2805A, R3204A, apoi aceleași șapte, R3607A în locul lui R2808B.
  Probat și pe aplicația pornită (`/forecast`: „ponderile pe 2 cohorte (145 de emisiuni, ținta B)”, aceeași ordine).
  Copia ponderilor de dinainte: `tmp-scor_ponderi-inainte-de-cohorta-2.json`, în rădăcină.
  **Ce nu acoperă:** B ia vânzarea la ultima închidere până la `s5` din istoricul lipit; o seară nedescărcată pentru o
  emisiune (ca R3610A înaintea reluării) nu oprește rularea, ci mută vânzarea pe închiderea dinainte, fără niciun semn.
  Aici s-a prins din jurnal. **Gardianul, adăugat după rulare** (`ponderi_scor.seri_lipsa`): o seară de la `z0` la `s5`
  fără `sursa.json`, sau cu eroarea emisiunii în el, oprește rularea și nu scrie nimic; zilele dinaintea primei seri
  descărcate (xlsx) nu se cer. Nu schimbă planul: pe datele de azi, aceleași cifre și același fișier al ponderilor;
  512 teste (`tests/test_ponderi_scor.py`, `SeriLipsa`). Ce nu acoperă: o seară descărcată fără eroare, dar cu un rând
  greșit (o sursă care greșește la fel pe ambele cifre, ca dubletul din `Trades` dacă ar fi fost și în `DailyValues`).
