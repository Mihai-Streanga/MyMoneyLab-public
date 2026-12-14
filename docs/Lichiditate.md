# MyMoneyLab — lichiditatea la suma autorului (zona 5)

*Pentru tine: cât de ușor cumperi sau vinzi pe bursă suma ta dintr-un titlu Fidelis, fără să aștepți zile
întregi și fără să plătești mult peste preț (lichiditatea). Rescris pe înțeles pe 9.11.2026: întâi ce
înseamnă, în cuvinte obișnuite, iar termenul tehnic în paranteză; tabelele sunt neschimbate, iar testul pe
analiza manuală și cifrele vechi pe 20 de fișiere sunt în anexe.*

*Cifrele de mai jos sunt măsurate la 5.000 de lei (~48 de titluri). Din 8 noiembrie 2026, suma autorului e 10.000 de lei (`lichiditate.SUMA`): raportul și scorul măsoară la ea; `py -m mymoneylab.lichiditate` dă tabelul la suma nouă.*

*Măsurată pe 2 noiembrie 2026, întâi pe cele 20 de fișiere xlsx din `date/piata/bvb/istoric/`, apoi pe
istoricul lipit, toate cele 76 de emisiuni (secțiunea „Pe istoricul lipit”); piața REGT, emisiunile din
2025 încoace, în lei. Codul: `src/mymoneylab/lichiditate.py`; rularea: `py -m mymoneylab.lichiditate [SUMA]`.
Testul: `tests/test_lichiditate.py`.*

## Pe scurt

- **Întrebarea:** în câte zile de bursă s-au schimbat pe un titlu cel puțin atâtea bucăți câte ai cumpăra
  tu (~48 la 5.000 de lei)? Acelea sunt zilele „acoperite”: zile în care suma ta încăpea în ce s-a
  tranzacționat.
- **Ce decide e câți ani are titlul de la emisiune la scadență (durata):** pe 76 de emisiuni, de la sfârșitul lui aprilie până pe
  2 noiembrie 2026, cele pe 2 ani acoperă suma în 24–92% din zile (la mijloc, mediana, 69%); cele pe 6 ani,
  31–89% (74%); cele pe 10 ani, 29–85% (58%); cele pe 4 ani, numai 6–34% (22%).
- **Cel mai ușor de cumpărat:** R3002A, 98% din zile; **cele mai greu:** R3007A (6%) și R3008A (9%).
- **Cât plătești peste preț ca să cumperi pe loc:** între cel mai mare preț oferit de cumpărători (bid) și
  cel mai mic cerut de vânzători (ask) e, la mijlocul pieței, 0,60%. A lua ~48 de titluri pe loc, de la
  vânzătorii care așteaptă, costă la mediană ~0,31% peste prețul din mijloc (14,80 lei), de trei ori
  comisionul de 0,1%. Diferența crește cu anii rămași: 0,50% sub 2,5 ani, 0,76% între 2,5 și 6, 1,21%
  peste 6.
- **Ce nu spune:** o zi „acoperită” nu înseamnă că ordinul tău s-ar fi executat întreg la prețul mediu.
  La Fidelis nu există prag de la care un titlu e „destul de lichid”: lichiditatea rămâne o coloană, judecata e a
  ta (datoria 11c, renunțare, 11.11.2026). La acțiuni și ETF-uri, în v2, lichiditatea contează.
- **Proba:** codul reface exact cifrele analizei tale manuale (anexa A).

## Formulele

Ce înseamnă fiecare coloană din tabele, întâi în cuvinte, apoi socoteala.

- **Fereastra** e perioada pe care se numără zilele. Pe cele 20: zilele de bursă (lista BVB,
  `zile_bursa.py`) de la 29.04.2026, cea mai veche zi din toate fișierele, sau de la listare, dacă e mai
  târziu, până la 30.10.2026, cea mai nouă zi. Presupune că fișierele au fost descărcate deodată: o
  emisiune fără tranzacții pe 29 și 30 octombrie (R2706A) are acolo două zile fără tranzacții, nu un
  fișier mai scurt.
- **Zile fără tranzacții** sunt zilele de bursă în care nimeni n-a cumpărat titlul = zilele de bursă din
  fereastră − zilele din fișier pe REGT (fișierele BVB au numai zilele cu tranzacții). **Pauza** e cel mai
  lung șir de zile de bursă la rând fără tranzacții.
- **Volumul median și tranzacțiile mediane** spun câte titluri și câte tranzacții are o zi obișnuită (cea
  de la mijloc, când zilele se pun în ordine), numărând numai zilele cu tranzacții, ca în analiza manuală.
  Pe toată fereastra, la emisiunile tranzacționate în mai puțin de jumătate din zile, mediana ar fi 0.
- **Cantitatea autorului într-o zi** e câte titluri ai lua cu suma ta la prețul zilei, cu dobânda strânsă
  (acumulată) și cu comisionul profilului „Fidelis emis din 2025”: ⌊suma / (Valoare / Volum × (1 + 0,1%))⌋.
  La 5.000 de lei: 45–52 de titluri.
- **Zile acoperite** = zilele în care s-au schimbat cel puțin atâtea titluri câte ai lua tu (volumul ≥
  cantitatea zilei), din zilele de bursă ale ferestrei.

## Ce nu acoperă

Volumul spune câte titluri s-au schimbat într-o zi, nu câte așteptau, la un preț dat, în lista ordinelor
(registrul de ordine). O zi „acoperită” e una în care s-a tranzacționat cel puțin cât ai cumpăra tu, nu una
în care ordinul tău s-ar fi executat întreg la prețul mediu. Diferența bid-ask și cât urcă prețul când
cumperi mult deodată (impactul în preț) cer registrul de ordine: descărcat de pe BVB din 2.11.2026, primele
5 niveluri (secțiunea „Registrul de ordine”, mai jos); istoricul lui, prin API-ul brokerului (datoriile 6 și
8). La Fidelis, fără prag de lichiditate (datoria 11c, renunțare a autorului, 11.11.2026).

## Pe istoricul lipit: 76 de emisiuni

*Refăcut pe 2 noiembrie 2026, după lipirea istoricului (`istoric_lipit.py`): fișierele xlsx ale autorului
și descărcarea din cod din 2.11.2026, zi cu zi; pe zilele comune cifrele sunt identice (1.558 de rânduri).
Toate cele 76 de emisiuni din 2025 încoace, în lei.*

**Ce s-a schimbat în formule:** fereastra nu mai pornește în aceeași zi la toate emisiunile, ci în prima zi
pentru care există date despre fiecare (`istoric_lipit.inceput`): la un xlsx, prima lui zi (29.04 sau
30.04; la R3112A și R2909A, primul rând e mai târziu, iar descărcarea acoperă de la 2.05); la descărcarea
din 2.11, 2.05 (ultimele 6 luni; primul rând e pe 4.05, după 1 mai și weekend). Capătul: 2.11.2026. O
emisiune fără xlsx are deci fereastra de la 4.05, nu de la 29.04: pentru ea, cele două zile de la sfârșitul
lui aprilie lipsesc din orice sursă și nu se numără ca zile fără tranzacții.

**Pe durate** (anii de la emisiune la scadență; în câte din zilele de bursă s-a schimbat cel puțin suma ta):
pe 2 ani (34), 24–92%, mediana 69%; pe 3 ani (4), 27–88%, mediana 67%; pe 4 ani (17), 6–34%, mediana 22%; pe 5 ani (4), 41–98%, mediana 83%; pe 6 ani (12), 31–89%, mediana 74%; pe 10 ani (5), 29–85%, mediana 58%.

**Față de cele 20:** cifrele celor 20 se mișcă puțin (o zi sau două la capete: 2.11 în plus, iar la cele
cu xlsx de la 30.04, 29.04 nu mai e numărată ca zi fără tranzacții); ultima coloană le dă pe cele vechi.
Cele 56 noi nu schimbă tabloul: pe 2 ani, jumătate (17 din 34) acoperă cantitatea în peste două treimi din
zile; pe 4 ani, toate sub 35%.

Cum se citește un rând: „Cu tranzacții” 126/132 = zile cu tranzacții din zilele de bursă ale ferestrei;
„Cantitate” = câte titluri ai fi luat, de la ziua cea mai scumpă la cea mai ieftină; „Acoperite” = zilele
în care ai fi încăput, și procentul lor. Ordinea: volumul median, descrescător.

| Simbol | Ani | Fereastra | Cu tranzacții | Fără | Pauză | Volum median | Mediu | Total | Tranz. median | Cantitate | Acoperite | Pe 20 de xlsx |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R3002A | 5 | 04.05 – 02.11 | 130/130 | 0 | 0 | 1165,5 | 1574,7 | 204.708 | 20 | 46–49 | 128/130, 98% | — |
| R2804B | 2 | 04.05 – 02.11 | 128/130 | 2 | 1 | 635 | 767,5 | 98.236 | 8 | 47–49 | 120/130, 92% | — |
| R2707C | 2 | 30.04 – 02.11 | 122/131 | 9 | 3 | 552 | 944,5 | 115.234 | 8,5 | 46–50 | 113/131, 86% | 112/131, 85% |
| R2710A | 2 | 30.04 – 02.11 | 127/131 | 4 | 1 | 508 | 1050,3 | 133.391 | 7 | 46–50 | 121/131, 92% | 120/131, 92% |
| R2706A | 2 | 29.04 – 02.11 | 126/132 | 6 | 2 | 505,5 | 1346 | 169.602 | 7 | 46–50 | 117/132, 89% | 116/131, 89% |
| R3204A | 6 | 30.04 – 02.11 | 123/131 | 8 | 1 | 501 | 778,7 | 95.782 | 7 | 47–50 | 113/131, 86% | 112/131, 85% |
| R3201A | 6 | 04.05 – 02.11 | 124/130 | 6 | 1 | 420,5 | 882,4 | 109.420 | 8 | 47–50 | 116/130, 89% | 115/131, 88% |
| R2808B | 2 | 20.08 – 02.11 | 43/53 | 10 | 4 | 395 | 548,7 | 23.596 | 6 | 49–50 | 37/53, 70% | — |
| R2802A | 3 | 04.05 – 02.11 | 124/130 | 6 | 1 | 391 | 929,2 | 115.215 | 6 | 47–49 | 115/130, 88% | — |
| R2709A | 2 | 30.04 – 02.11 | 117/131 | 14 | 2 | 391 | 843,8 | 98.720 | 6 | 46–50 | 108/131, 82% | 108/131, 82% |
| R3010A | 4 | 15.10 – 02.11 | 5/13 | 8 | 8 | 363 | 313 | 1.565 | 10 | 50–52 | 3/13, 23% | 2/12, 17% |
| R2801B | 2 | 04.05 – 02.11 | 113/130 | 17 | 3 | 353 | 621,2 | 70.196 | 5 | 47–49 | 100/130, 77% | — |
| R2706B | 2 | 29.04 – 02.11 | 128/132 | 4 | 1 | 351,5 | 605,1 | 77.454 | 8 | 45–49 | 114/132, 86% | 112/131, 85% |
| R2708A | 2 | 04.05 – 02.11 | 123/130 | 7 | 1 | 350 | 844 | 103.811 | 5 | 46–49 | 107/130, 82% | — |
| R3608A | 10 | 20.08 – 02.11 | 46/53 | 7 | 1 | 341,5 | 488,1 | 22.452 | 5 | 49–50 | 41/53, 77% | 40/52, 77% |
| R2709B | 2 | 04.05 – 02.11 | 121/130 | 9 | 1 | 322 | 530,1 | 64.138 | 6 | 45–49 | 109/130, 84% | — |
| R3107A | 6 | 04.05 – 02.11 | 120/130 | 10 | 2 | 320,5 | 837,9 | 100.553 | 7 | 45–49 | 106/130, 82% | — |
| R2710B | 2 | 04.05 – 02.11 | 125/130 | 5 | 1 | 316 | 613,4 | 76.669 | 6 | 45–49 | 109/130, 84% | — |
| R2804C | 2 | 30.04 – 02.11 | 118/131 | 13 | 2 | 314 | 1123,4 | 132.557 | 4,5 | 48–50 | 104/131, 79% | 103/131, 79% |
| R3003A | 5 | 04.05 – 02.11 | 124/130 | 6 | 1 | 308 | 547,7 | 67.912 | 7 | 47–49 | 108/130, 83% | — |
| R2708B | 2 | 04.05 – 02.11 | 114/130 | 16 | 1 | 303,5 | 470,2 | 53.602 | 5 | 45–49 | 97/130, 75% | — |
| R3610A | 10 | 15.10 – 02.11 | 13/13 | 0 | 0 | 300 | 471 | 6.123 | 8 | 49 | 11/13, 85% | 10/12, 83% |
| R2707B | 2 | 04.05 – 02.11 | 126/130 | 4 | 2 | 283 | 473,8 | 59.701 | 6 | 45–49 | 111/130, 85% | — |
| R2810B | 2 | 15.10 – 02.11 | 13/13 | 0 | 0 | 277 | 440,8 | 5.731 | 7 | 49 | 12/13, 92% | — |
| R2711B | 2 | 04.05 – 02.11 | 106/130 | 24 | 3 | 272,5 | 519 | 55.012 | 5 | 46–48 | 90/130, 69% | — |
| R2711A | 2 | 04.05 – 02.11 | 100/130 | 30 | 5 | 272 | 762,6 | 76.261 | 5 | 46–49 | 90/130, 69% | — |
| R3203A | 6 | 04.05 – 02.11 | 121/130 | 9 | 2 | 251 | 809,1 | 97.906 | 7 | 48–51 | 103/130, 79% | — |
| R3004A | 5 | 04.05 – 02.11 | 113/130 | 17 | 3 | 250 | 547,3 | 61.850 | 5 | 47–50 | 97/130, 75% | — |
| R3110A | 6 | 04.05 – 02.11 | 115/130 | 15 | 4 | 237 | 394,4 | 45.358 | 5 | 45–49 | 95/130, 73% | — |
| R2803A | 3 | 04.05 – 02.11 | 101/130 | 29 | 6 | 237 | 501,6 | 50.658 | 5 | 47–49 | 87/130, 67% | — |
| R3106A | 6 | 04.05 – 02.11 | 119/130 | 11 | 2 | 220 | 463,1 | 55.105 | 6 | 46–49 | 98/130, 75% | — |
| R2809B | 2 | 17.09 – 02.11 | 30/33 | 3 | 1 | 210,5 | 412,7 | 12.382 | 4 | 49–50 | 21/33, 64% | — |
| R2802B | 2 | 04.05 – 02.11 | 91/130 | 39 | 5 | 189 | 352,3 | 32.056 | 3 | 47–49 | 68/130, 52% | — |
| R2803C | 2 | 04.05 – 02.11 | 91/130 | 39 | 3 | 185 | 405,4 | 36.888 | 3 | 48–51 | 72/130, 55% | — |
| R3112A | 6 | 04.05 – 02.11 | 105/130 | 25 | 3 | 177 | 443,5 | 46.572 | 5 | 46–49 | 83/130, 64% | 82/131, 63% |
| R2712D | 2 | 04.05 – 02.11 | 103/130 | 27 | 3 | 168 | 345,9 | 35.630 | 4 | 46–49 | 72/130, 55% | — |
| R2803B | 2 | 04.05 – 02.11 | 98/130 | 32 | 4 | 166,5 | 443,5 | 43.465 | 3,5 | 48–50 | 82/130, 63% | — |
| R2712A | 2 | 04.05 – 02.11 | 87/130 | 43 | 4 | 155 | 398,7 | 34.684 | 3 | 47–49 | 70/130, 54% | — |
| R3109A | 6 | 04.05 – 02.11 | 117/130 | 13 | 3 | 151 | 322,1 | 37.685 | 4 | 45–49 | 96/130, 74% | — |
| R3108A | 6 | 04.05 – 02.11 | 116/130 | 14 | 2 | 150 | 316 | 36.660 | 4 | 45–49 | 89/130, 68% | — |
| R2801A | 2 | 04.05 – 02.11 | 94/130 | 36 | 4 | 148,5 | 487,9 | 45.859 | 3 | 47–50 | 81/130, 62% | — |
| R3202A | 6 | 30.04 – 02.11 | 116/131 | 15 | 2 | 141,5 | 396,4 | 45.982 | 5 | 48–50 | 97/131, 74% | 96/131, 73% |
| R2806B | 2 | 26.06 – 02.11 | 61/92 | 31 | 5 | 140 | 276,1 | 16.845 | 3 | 48–49 | 50/92, 54% | — |
| R2805C | 2 | 21.05 – 02.11 | 81/117 | 36 | 3 | 130 | 653,3 | 52.921 | 3 | 48–51 | 65/117, 56% | — |
| R2802C | 2 | 04.05 – 02.11 | 75/130 | 55 | 4 | 130 | 482 | 36.147 | 3 | 48–50 | 61/130, 47% | — |
| R2804A | 3 | 04.05 – 02.11 | 95/130 | 35 | 3 | 128 | 522 | 49.590 | 3 | 47–50 | 77/130, 59% | — |
| R3111A | 6 | 04.05 – 02.11 | 108/130 | 22 | 3 | 123 | 388,5 | 41.962 | 4 | 46–49 | 80/130, 62% | — |
| R2806A | 2 | 26.06 – 02.11 | 54/92 | 38 | 6 | 112,5 | 239,3 | 12.924 | 2 | 49–51 | 35/92, 38% | — |
| R3609A | 10 | 17.09 – 02.11 | 26/33 | 7 | 2 | 112,5 | 351,6 | 9.142 | 3 | 49–50 | 19/33, 58% | 18/32, 56% |
| R2805B | 2 | 21.05 – 02.11 | 90/117 | 27 | 3 | 112 | 291,4 | 26.230 | 3 | 48–50 | 60/117, 51% | — |
| R2807B | 2 | 16.07 – 02.11 | 66/78 | 12 | 2 | 100,5 | 235,3 | 15.531 | 3 | 48–50 | 43/78, 55% | — |
| R2908C | 4 | 04.05 – 02.11 | 56/130 | 74 | 12 | 100 | 247,1 | 13.839 | 3 | 46–50 | 44/130, 34% | — |
| R2907A | 4 | 30.04 – 02.11 | 63/131 | 68 | 6 | 100 | 194,5 | 12.254 | 2 | 46–50 | 40/131, 31% | 40/131, 31% |
| R2807A | 2 | 16.07 – 02.11 | 51/78 | 27 | 5 | 93 | 157,3 | 8.021 | 2 | 48–51 | 37/78, 47% | — |
| R3205A | 6 | 21.05 – 02.11 | 54/117 | 63 | 7 | 83 | 143,2 | 7.735 | 2 | 47–50 | 36/117, 31% | — |
| R3606A | 10 | 26.06 – 02.11 | 69/92 | 23 | 2 | 80 | 303,9 | 20.972 | 3 | 48–51 | 42/92, 46% | 40/91, 44% |
| R3001A | 4 | 04.05 – 02.11 | 72/130 | 58 | 6 | 77,5 | 212,2 | 15.275 | 2 | 47–50 | 44/130, 34% | — |
| R2805A | 3 | 04.05 – 02.11 | 55/130 | 75 | 10 | 75 | 457,7 | 25.176 | 2 | 45–50 | 35/130, 27% | — |
| R3005A | 5 | 04.05 – 02.11 | 87/130 | 43 | 3 | 74 | 152,9 | 13.298 | 3 | 46–50 | 53/130, 41% | — |
| R2910C | 4 | 04.05 – 02.11 | 70/130 | 60 | 11 | 73,5 | 240,8 | 16.854 | 2 | 45–50 | 43/130, 33% | — |
| R3003C | 4 | 04.05 – 02.11 | 45/130 | 85 | 11 | 70 | 138,1 | 6.213 | 2 | 48–51 | 28/130, 22% | — |
| R2912C | 4 | 04.05 – 02.11 | 42/130 | 88 | 9 | 69 | 153,2 | 6.434 | 2 | 46–49 | 25/130, 19% | — |
| R3004C | 4 | 04.05 – 02.11 | 51/130 | 79 | 18 | 68 | 118 | 6.018 | 2 | 48–52 | 34/130, 26% | — |
| R2909A | 4 | 04.05 – 02.11 | 49/130 | 81 | 8 | 67 | 218,3 | 10.699 | 2 | 45–50 | 33/130, 25% | 33/131, 25% |
| R2911A | 4 | 04.05 – 02.11 | 60/130 | 70 | 6 | 60 | 144,6 | 8.674 | 2 | 45–50 | 37/130, 28% | — |
| R2810A | 2 | 15.10 – 02.11 | 11/13 | 2 | 1 | 57 | 80,5 | 885 | 3 | 49–52 | 7/13, 54% | — |
| R3005C | 4 | 21.05 – 02.11 | 16/117 | 101 | 52 | 53,5 | 222,2 | 3.555 | 2 | 49–51 | 9/117, 8% | — |
| R3607A | 10 | 16.07 – 02.11 | 42/78 | 36 | 4 | 50 | 129,7 | 5.449 | 2 | 48–50 | 23/78, 29% | 23/77, 30% |
| R3002C | 4 | 04.05 – 02.11 | 37/130 | 93 | 10 | 50 | 149,1 | 5.515 | 2 | 48–51 | 18/130, 14% | — |
| R2808A | 2 | 20.08 – 02.11 | 29/53 | 24 | 4 | 50 | 165,1 | 4.787 | 2 | 48–50 | 16/53, 30% | — |
| R3009A | 4 | 17.09 – 02.11 | 11/33 | 22 | 5 | 50 | 78,5 | 864 | 2 | 49–51 | 6/33, 18% | — |
| R2809A | 2 | 17.09 – 02.11 | 19/33 | 14 | 6 | 45 | 134,1 | 2.548 | 2 | 49–52 | 8/33, 24% | — |
| R2906A | 4 | 30.04 – 02.11 | 46/131 | 85 | 9 | 39,5 | 101,6 | 4.675 | 2 | 45–50 | 22/131, 17% | 22/131, 17% |
| R3006A | 4 | 26.06 – 02.11 | 28/92 | 64 | 7 | 32 | 267,6 | 7.493 | 1 | 44–51 | 11/92, 12% | — |
| R3007A | 4 | 16.07 – 02.11 | 20/78 | 58 | 11 | 10,5 | 28,6 | 573 | 1,5 | 44–50 | 5/78, 6% | — |
| R3008A | 4 | 20.08 – 02.11 | 16/53 | 37 | 8 | 10,5 | 34,2 | 547 | 1 | 48–51 | 5/53, 9% | 5/52, 10% |

## Registrul de ordine: diferența bid-ask și costul a ~48 de titluri

*Măsurat pe 3 noiembrie 2026, pe registrul descărcat seara de 2.11.2026 (`descarcari/2026-11-02/registru/`, 76 de
emisiuni, primele 5 niveluri). Codul: `src/mymoneylab/registru.py`; în raportul unei emisiuni, secțiunea 5; în
tabelul pe toate, coloanele „b-a %” și „reg. lei”. Testul: `tests/test_registru.py`.*

**Ce se măsoară, în cuvinte:** în lista ordinelor care așteaptă (registrul), cât de departe e cel mai mic
preț cerut de cel mai mare preț oferit, și cât te-ar costa peste prețul din mijloc să cumperi pe loc ~48 de
titluri, luându-le de la vânzătorii care cer cel mai puțin, apoi de la următorii.

**Formulele.** bid = cel mai mare preț de cumpărare, ask = cel mai mic de vânzare, mijlocul = (bid + ask) / 2.
Diferența = (ask − bid) / mijloc × 100. Cumpărarea cantității zilei (~48 de titluri, ca mai sus) prin registru ia
nivelurile ask de sus în jos; costul față de mijloc = |Σ preț × titluri − titlurile × mijlocul|, în lei și în % din
titlurile × mijlocul. Refăcut de mână pe R3202A: bid 98,0000 × 116, ask 98,2099 × 15 și 98,2100 × 100; 48 de
titluri = 15 × 98,2099 + 33 × 98,21 = 4.714,0785 lei, față de 48 × 98,10495 = 4.709,0376: 5,04 lei (0,107%).

Cum se citește tabelul: un sfert din emisiuni au cifra sub cuartila 1, jumătate sub mediană, trei sferturi
sub cuartila 3.

| | cuartila 1 | mediana | cuartila 3 | min – max |
|---|---|---|---|---|
| diferența bid-ask, % din mijloc (76) | 0,30 | 0,60 | 1,14 | 0,00 – 9,86 |
| costul a ~48 de titluri, lei (74) | 6,94 | 14,80 | 26,57 | 0,00 – 131,88 |
| costul a ~48 de titluri, % (74) | 0,15 | 0,31 | 0,55 | |

Diferența, mediana pe durata rămasă (72 cu randament): sub 2,5 ani 0,50%, 2,5–6 ani 0,76%, peste 6 ani 1,21% (5).
Sub 0,2%, cât comisioanele dus-întors: 9 din 76; peste 1%: 24. Cele 5 niveluri n-au toată cantitatea la 2 emisiuni:
R2708B (47 din 48), R3007A (30 din 49).

**Ce se vede, fără verdict:** la mijlocul pieței (mediana), a cumpăra pe loc ~48 de titluri costă ~0,31% peste
prețul din mijloc, de trei ori comisionul de 0,1%; diferența crește cu anii rămași, așa cum volumul scade cu ei.

**Ce nu acoperă:** e o singură seară, după închidere: registrul de atunci e ce rămăsese pentru ședința următoare, nu
ce stă în timpul ședinței. Ce e sub nivelul 5 și ordinele ascunse nu se văd. Seriile zilnice vin din descărcarea de
seară, de acum încolo; istoricul în urmă, numai prin API (datoria 6).

---

# Anexe

## Testul: cifrele analizei manuale

Anexa A. Din `docs/Investitii-trecere.md`, refăcute din fișiere; „=” înseamnă aceeași cifră, iar în
paranteză e cifra din analiza manuală, când diferă de rotunjire:

| | R2706A | R2706B | R3606A | R2906A |
|---|---|---|---|---|
| Zile cu tranzacții | 125 = 125 | 126 = 126 | 67 = 67 | 46 = 46 |
| Volum median (manual) | 505 = 505 | 344,5 (345) | 80 = 80 | 39,5 (40) |
| Volum mediu | 1.347,2 (1.347) | 600,4 (600) | 310,6 (311) | 101,6 (102) |
| Volum total | 168.406 = | 75.651 = | 20.811 = | 4.675 = |
| Tranzacții median | 7 = 7 | 8 = 8 | 3 = 3 | 2 = 2 |

Toate trec; analiza manuală rotunjise medianele cu două valori la mijloc (344,5 și 39,5).

**Unde codul diferă de analiza manuală:** zilele de bursă. Manual: 131, 132, 92, 128; codul: 131, 131,
91, 131. Analiza manuală nu era consecventă cu ea însăși (R2706A și R2706B, aceeași perioadă, 131 și 132);
codul numără pe lista BVB (1 mai și 1 iunie libere). R3606A, de la listare, 26.06.2026. Pauza de
„14 zile la începutul lui iunie” la R2906A e în zile calendaristice (21.05 – 04.06), adică 8 zile de
bursă; cea mai lungă e în august, 9 zile de bursă (03.08 – 17.08).

## Pe cele 20 de fișiere xlsx, înainte de lipire (cifrele vechi, la 5.000 de lei)

Anexa B. Ordinea: volumul median, descrescător. „Acoperite”: din zilele de bursă.

| Simbol | Fereastra | Cu tranzacții | Fără | Pauză | Volum median | Mediu | Total | Tranz. median | Cantitate | Acoperite |
|---|---|---|---|---|---|---|---|---|---|---|
| R2707C | 29.04 – 30.10 | 121/131 | 10 | 3 | 549 | 939,4 | 113.663 | 9 | 46–50 | 112/131, 85% |
| R2710A | 29.04 – 30.10 | 126/131 | 5 | 1 | 505,5 | 1.043,6 | 131.490 | 6,5 | 46–50 | 120/131, 92% |
| R2706A | 29.04 – 30.10 | 125/131 | 6 | 2 | 505 | 1.347,2 | 168.406 | 7 | 46–50 | 116/131, 89% |
| R3204A | 29.04 – 30.10 | 122/131 | 9 | 1 | 497,5 | 779 | 95.044 | 7 | 48–50 | 112/131, 85% |
| R3201A | 29.04 – 30.10 | 123/131 | 8 | 2 | 428 | 887 | 109.097 | 8 | 47–50 | 115/131, 88% |
| R2709A | 29.04 – 30.10 | 117/131 | 14 | 2 | 391 | 843,8 | 98.720 | 6 | 46–50 | 108/131, 82% |
| R3610A | 15.10 – 30.10 | 12/12 | 0 | 0 | 361 | 496 | 5.952 | 8,5 | 49 | 10/12, 83% |
| R2706B | 29.04 – 30.10 | 126/131 | 5 | 1 | 344,5 | 600,4 | 75.651 | 8 | 45–49 | 112/131, 85% |
| R3608A | 20.08 – 30.10 | 45/52 | 7 | 1 | 337 | 471 | 21.197 | 5 | 49–50 | 40/52, 77% |
| R2804C | 29.04 – 30.10 | 117/131 | 14 | 2 | 308 | 1.117,2 | 130.708 | 4 | 48–50 | 103/131, 79% |
| R3010A | 15.10 – 30.10 | 4/12 | 8 | 8 | 255 | 300,5 | 1.202 | 6 | 50–52 | 2/12, 17% |
| R3112A | 29.04 – 30.10 | 104/131 | 27 | 3 | 176 | 444,6 | 46.241 | 5 | 46–49 | 82/131, 63% |
| R3202A | 29.04 – 30.10 | 115/131 | 16 | 2 | 147 | 398,8 | 45.866 | 5 | 48–50 | 96/131, 73% |
| R3609A | 17.09 – 30.10 | 25/32 | 7 | 2 | 114 | 363 | 9.074 | 3 | 49–50 | 18/32, 56% |
| R2907A | 29.04 – 30.10 | 62/131 | 69 | 6 | 101,5 | 197,5 | 12.247 | 2 | 46–50 | 40/131, 31% |
| R3606A | 26.06 – 30.10 | 67/91 | 24 | 2 | 80 | 310,6 | 20.811 | 3 | 48–51 | 40/91, 44% |
| R2909A | 29.04 – 30.10 | 49/131 | 82 | 8 | 67 | 218,3 | 10.699 | 2 | 45–50 | 33/131, 25% |
| R3607A | 16.07 – 30.10 | 41/77 | 36 | 4 | 50 | 132,7 | 5.442 | 2 | 48–50 | 23/77, 30% |
| R2906A | 29.04 – 30.10 | 46/131 | 85 | 9 | 39,5 | 101,6 | 4.675 | 2 | 45–50 | 22/131, 17% |
| R3008A | 20.08 – 30.10 | 16/52 | 36 | 8 | 10,5 | 34,2 | 547 | 1 | 48–51 | 5/52, 10% |

**Ce se vede:** toate cele pe 2 ani (R2706A, R2706B, R2707C, R2709A, R2710A, R2804C) acoperă cantitatea
autorului în 79–92% din zile; cele pe 6 ani, 63–88%; cele pe 10 ani, 30–83%. Cele pe 4 ani (R2906A,
R2907A, R2909A, R3008A, R3010A), în 10–31%. Edițiile din octombrie (R3010A, R3610A) au numai 12 zile; R3010A,
4 zile cu tranzacții.
