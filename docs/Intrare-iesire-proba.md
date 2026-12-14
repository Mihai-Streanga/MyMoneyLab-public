# MyMoneyLab — prețul de intrare și de ieșire: proba pe istoric

*17 noiembrie 2026 · regula validată de autor în aceeași zi (un document de lucru privat,
un document de lucru privat) · modulul `src/mymoneylab/intrare_iesire.py` · cifrele, refăcute de
`py -m mymoneylab.intrare_iesire --proba` și ținute de `tests/test_intrare_iesire.py` (istoricul până la 16.11.2026).*

## Pe scurt

**Regula n-a trecut proba.** Pe TGN și pe cele 22 de titluri lichide ale studiului zilei, din 2017 până azi, regula
ar fi intrat de 296 de ori. A ieșit la țintă în 46 de cazuri, la prag în 246. Câștigul net mediu pe intrare e **0,0%**
(mediana: o scădere de 1,7%), iar **73 din 296** de intrări au ieșit pe plus. O cumpărare într-o zi oarecare, ținută la
fel de mult și cu aceleași costuri, a adus în medie o creștere de **0,7%**. Pe TGN singur: 20 de intrări, 3 la țintă, 4
pe plus; câștigul net mediu, o scădere de 0,7%, față de o creștere de 0,4% a reperului.

**De ce, pe cifre.** Intrarea stă la suport, iar pragul, la fundul recent − 2 × ATR. Când prețul a coborât deja sub
fundul recent, cele două ajung aproape una de alta, iar regula le acceptă: riscul e mic pe hârtie, deci raportul câștig
/ risc trece ușor de 2. În practică, prețul care atinge suportul îl străpunge des și atinge și pragul: 81 din 296 de
intrări au ieșit chiar în ziua cumpărării.

| pragul sub intrare | intrări | la țintă | pe plus | câștigul net mediu |
|---|---:|---:|---:|---|
| sub 1% | 74 | 2 | 9 | scădere de 0,63% |
| 1% – 3% | 91 | 16 | 22 | scădere de 0,60% |
| 3% – 6% | 86 | 20 | 24 | scădere de 0,33% |
| peste 6% | 45 | 8 | 18 | creștere de 2,76% |

Numai intrările cu pragul departe de intrare (peste 6%) au ieșit în medie pe plus. Un prag mai departe e altă regulă:
s-ar propune și s-ar proba separat, nu se schimbă aici.

## Cum s-a făcut

- **Pe fiecare ședință**, de la al doilea an de istoric: nivelurile cu ce se știa la închiderea ei (suportul și
  rezistențele din închiderile ultimului an, pragul, trendul) și opririle regulii (trendul în coborâre, rezultatele în
  mai puțin de 5 ședințe, nicio țintă cu raportul de cel puțin 2, după costuri).
- **Cumpărarea**: ordin la limită, la suport, valabil 5 ședințe; executat când minimul zilei atinge suportul, la
  deschidere dacă deschide sub el.
- **Ieșirea**: la prag (care urcă odată cu funduri noi și nu coboară; la deschidere dacă deschide sub el) sau la țintă
  (un pas sub rezistență), cel mult 250 de ședințe. **În ziua cumpărării**, dacă minimul atinge și pragul, se socotește
  ieșirea la prag, iar ținta nu se ia în seamă: nu se știe ce s-a întâmplat întâi.
- **Costurile**: comisioanele, fixul și impozitul de pe prima pagină, pe 15.000 de lei, cu cotele de impozit din 2026
  pe toate tranzacțiile (3% sub un an, 6% peste).
- **Prețurile**: cu dividendele adunate (ziua ex nu atinge pragul din senin), deci fără rotunjirea la pasul de preț.
- **Câte o poziție deodată** pe titlu; după ieșire, regula se reia din ședința următoare.
- **Reperul**: o cumpărare la închiderea unei zile oarecare, ținută cât fiecare tranzacție, cu aceleași costuri; media
  pe tranzacții.

## Ce nu acoperă

- **Rezultatele pe trimestru** lipsesc: oprirea dinaintea rezultatelor folosește numai zilele rapoartelor anuale și
  semestriale (cele „R” de pe grafic). Pe pagină, pentru azi, se folosește calendarul bvb.ro, cu trimestrele.
- **Coada ordinelor**: un ordin la limită atins de minimul zilei se socotește executat, deși în realitate pot fi alții
  înaintea lui la același preț. Proba e, pe partea asta, prea optimistă.
- **Volumul**: nu se verifică dacă ziua avea destui bani pentru 15.000 de lei (titlurile sunt însă cele lichide ale
  studiului zilei).
- **Mărirea poziției** și **ieșirea celui care deține** (ordinul sub rezistența cea mai apropiată de PREȚ VÂNZARE) nu
  sunt probate separat: depind de prețul fiecăruia și de ținta lui.
- 296 de intrări, multe pe aceleași perioade de piață: nu sunt independente.

## Toate titlurile

| titlul | intrări | țintă / prag / deschisă | câștigul net mediu | mediana | pe plus | reperul |
|---|---:|---|---|---|---|---|
| TGN | 20 | 3 / 16 / 1 | −0,7% | −1,4% | 4 din 20 | +0,4% |
| PE | 2 | 0 / 2 / 0 | −2,1% | −2,1% | 0 din 2 | −0,6% |
| BRD | 19 | 2 / 17 / 0 | +1,2% | −2,1% | 6 din 19 | +1,2% |
| CFH | 0 | — | — | — | — | — |
| EL | 17 | 4 / 13 / 0 | +0,7% | −3,3% | 4 din 17 | +0,8% |
| DIGI | 15 | 2 / 13 / 0 | −0,8% | −2,2% | 3 din 15 | +1,1% |
| M | 20 | 4 / 15 / 1 | −1,3% | −3,4% | 5 din 20 | +0,0% |
| SNG | 24 | 3 / 21 / 0 | −1,2% | −2,0% | 4 din 24 | +0,6% |
| ONE | 14 | 1 / 13 / 0 | +0,8% | −1,2% | 2 din 14 | −0,6% |
| TTS | 6 | 1 / 5 / 0 | −0,8% | −3,0% | 2 din 6 | +2,9% |
| AQ | 11 | 4 / 7 / 0 | +3,6% | −1,3% | 5 din 11 | +1,5% |
| SNN | 11 | 3 / 8 / 0 | +1,4% | −1,7% | 4 din 11 | +1,1% |
| TEL | 16 | 2 / 14 / 0 | −1,4% | −3,1% | 2 din 16 | +0,7% |
| FP | 13 | 1 / 11 / 1 | −0,7% | −1,5% | 5 din 13 | +0,6% |
| H2O | 3 | 0 / 3 / 0 | −1,6% | −1,5% | 0 din 3 | −0,5% |
| EBS | 20 | 2 / 18 / 0 | +1,0% | −1,6% | 6 din 20 | +1,3% |
| PTENGETF | 3 | 0 / 3 / 0 | −2,0% | −2,0% | 0 din 3 | −0,1% |
| EVER | 13 | 0 / 13 / 0 | −1,2% | −1,2% | 2 din 13 | +0,8% |
| TRP | 26 | 2 / 23 / 1 | −2,5% | −2,8% | 3 din 26 | +0,3% |
| TVBETETF | 13 | 1 / 12 / 0 | −0,9% | −1,6% | 3 din 13 | +0,3% |
| TLV | 19 | 7 / 12 / 0 | +1,9% | −0,9% | 8 din 19 | +0,2% |
| SNP | 11 | 4 / 7 / 0 | +5,6% | −0,5% | 5 din 11 | +1,3% |
| **toate** | **296** | **46 / 246 / 4** | **0,0%** | **−1,7%** | **73 din 296** | **+0,7%** |

„Câștigul net mediu” și „mediana” sunt randamente nete pe intrare (cu semn: + creștere, − scădere). „Pe plus” spune în
câte intrări. „Deschisă” = poziția încă ținută la sfârșitul istoricului, socotită la ultima închidere. Nicio
intrare n-a atins limita de 250 de ședințe. Mediana ținerii: 5 ședințe.
