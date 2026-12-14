# MyMoneyLab — trendul acțiunilor și ETF-urilor și costul dus-întors (v2)

*Măsurat pe 8 noiembrie 2026, pe ramura `v2`, pe istoricul ajustat din API (până la 6.11.2026). Codul:
`src/mymoneylab/trend_actiuni.py` (formulele, în capul lui); rularea: `py -m mymoneylab.trend_actiuni`. Testul:
`tests/test_trend_actiuni.py` (calendarul, scăderea maximă și costul refăcute de mână; TLV pe 12 luni refăcut din CSV).
Dimensiunile 2 și 3 din `docs/Actiuni-ETF.md`: trendul și costul ordinelor mici. Descriptiv: nicio regulă de trend nu
e testată aici (aceea vine după analiza teoretică); cifrele nu sunt recomandări.*

## Ce arată

- **Costul dus-întors** e pragul pe care trebuie să-l treacă orice câștig: ~1% la un ordin de 1.500 de lei, ~0,8% la
  15.000. Cu 15.000 de lei împărțiți pe 5–10 titluri, fiecare intrare și ieșire costă ~0,9–1%; la Fidelis, 0,2%.
- **Reperul Fidelis**: titlurile de stat au dat ~7,7% pe an la cumpărare (R3005A 7,73%, R3202A 7,71%, YTM-ul din
  fereastra ordinului, `docs/API-broker.md`), fără risc de acțiune și fără impozit. Un randament de acțiune se
  compară cu el după costul dus-întors, impozitul de 3% sau 6% pe câștig și riscul (coloanele de volatilitate și
  scădere maximă).
- **Ultimul an a fost unul de creștere puternică pe BVB** (TVBETETF +53,1% pe 12 luni, fără dividende); scăderile
  maxime din același an, între −12% și −30% la titlurile mari, arată cât de mult s-a coborât pe drum. Un an bun nu
  spune nimic despre următorul: e exact capcana pe care analiza teoretică trebuie s-o trateze.

## Ce nu acoperă

Randamentele sunt **fără dividende** (ajustarea API-ului nu le include): la SNP, SNG, BRD, TEL, H2O, care plătesc
dividende mari, randamentul total e mai mare. Volatilitatea și scăderea maximă cer cel puțin un an de istoric (altfel
„—”). Costul dus-întors e la același preț, fără impozit și fără diferența bid-ask.

## Ieșirea, întreagă

Costul dus-întors (cumpărare + vânzare la același preț), cu fixul de 0,3 euro la 5.3408 lei (BNR, publicat 06.11.2026):

| profil | 1.500 lei | 3.000 lei | 15.000 lei |
|---|---|---|---|
| Acțiuni BVB (categoria Standard) | 1,03% | 0,93% | 0,84% |
| ETF-uri BVB (categoria Standard) | 1,01% | 0,91% | 0,82% |
| ETF BET Patria-Tradeville (TVBETETF) | 0,95% | 0,85% | 0,76% |

Trendul la 06.11.2026, 74 titluri (randamentele fără dividende):

| titlu | fel | 1 lună | 3 luni | 6 luni | 12 luni | volatilitatea pe un an | față de media pe 200 | scăderea maximă pe un an |
|---|---|---|---|---|---|---|---|---|
| AAG | actiune | -1,2% | -1,5% | -2,4% | -19,0% | +16,4% | -6,3% | -21,4% |
| ALR | actiune | +1,8% | -1,4% | -0,4% | -8,7% | +13,0% | -1,2% | -15,6% |
| ALT | actiune | -2,3% | -5,8% | +7,4% | -4,4% | +26,5% | -0,1% | -16,7% |
| ALU | actiune | +3,9% | -0,7% | +5,1% | +9,8% | +15,2% | +2,0% | -14,6% |
| AQ | actiune | -3,4% | -16,4% | +23,9% | +18,3% | +38,6% | +0,2% | -29,3% |
| AROBS | actiune | +0,0% | +0,8% | +15,4% | +9,5% | +21,9% | +4,7% | -16,4% |
| ARS | actiune | +12,5% | +4,6% | +94,4% | +114,6% | +43,1% | +39,0% | -14,6% |
| ATB | actiune | -6,0% | -13,4% | +3,7% | -26,4% | +24,3% | -8,5% | -31,1% |
| BKBETETF | etf | +1,4% | -4,9% | +20,3% | +52,0% | +19,2% | +8,7% | -17,2% |
| BNET | actiune | -2,1% | -7,5% | +24,7% | -13,7% | +45,6% | +3,3% | -33,7% |
| BRD | actiune | -0,6% | -15,1% | +4,4% | +41,4% | +32,0% | -3,8% | -27,7% |
| BRK | actiune | -3,2% | -4,1% | +50,5% | +92,0% | +46,4% | +19,9% | -20,0% |
| BTBETRETF | etf | +1,1% | -5,0% | +20,2% | — | — | — | — |
| BVB | actiune | +8,0% | -5,2% | +69,4% | +122,2% | +45,0% | +37,4% | -29,1% |
| CFH | actiune | -13,0% | -8,4% | +90,4% | — | — | +23,5% | — |
| CMP | actiune | -2,1% | -9,7% | -0,6% | +14,4% | +24,4% | -6,7% | -18,2% |
| COMI | actiune | +56,2% | +44,2% | +25,0% | +7,1% | +59,8% | +25,9% | -41,9% |
| COTE | actiune | -0,3% | -4,3% | -8,8% | -4,6% | +13,2% | -4,4% | -15,7% |
| CRC | actiune | -7,5% | -14,0% | -22,0% | -37,2% | +36,1% | -17,6% | -39,3% |
| DIGI | actiune | -0,2% | -13,3% | +31,7% | +71,0% | +27,9% | +6,6% | -24,3% |
| EAI | actiune | -4,7% | +4,5% | +39,8% | — | — | — | — |
| EBS | actiune | -3,6% | -5,9% | +14,2% | +32,5% | +27,8% | +5,5% | -18,8% |
| EFO | actiune | +4,6% | +2,2% | +36,8% | +80,2% | +34,6% | +25,0% | -20,6% |
| EL | actiune | -6,1% | -3,5% | +64,5% | +102,5% | +34,6% | +22,3% | -21,3% |
| ELMA | actiune | +0,0% | +8,6% | +11,5% | +20,0% | +25,2% | +2,3% | -18,7% |
| EVER | actiune | +0,0% | +0,9% | +9,3% | +28,8% | +15,8% | +4,3% | -10,9% |
| FP | actiune | -12,3% | -13,3% | -3,4% | +15,4% | +34,8% | -9,9% | -27,1% |
| GIBEFETF | etf | +1,0% | -4,1% | +22,9% | +55,6% | +19,6% | +10,0% | -17,9% |
| GIBXTETF | etf | -1,0% | — | — | — | — | — | — |
| H2O | actiune | +3,9% | +0,6% | +16,9% | +54,7% | +32,0% | +8,7% | -23,1% |
| IARV | actiune | -12,3% | -28,7% | +15,8% | +90,8% | +52,7% | -3,6% | -31,3% |
| ICBETNETF | etf | +1,9% | -3,5% | +22,4% | +54,1% | +18,6% | +9,9% | -16,5% |
| ICCROETF | etf | -4,2% | +0,7% | +13,9% | — | — | +7,9% | — |
| ICSLOETF | etf | -5,1% | -7,5% | +4,2% | +31,8% | +13,1% | +2,5% | -9,1% |
| ICWIGETF | etf | — | — | — | — | — | — | — |
| IMP | actiune | -2,9% | -11,8% | -14,6% | -8,0% | +22,2% | -11,1% | -24,4% |
| INFINITY | actiune | +4,7% | +24,4% | +23,2% | +49,6% | +26,9% | +17,1% | -14,1% |
| LION | actiune | +1,0% | +5,2% | +7,3% | +36,1% | +29,1% | +4,2% | -21,3% |
| LONG | actiune | -0,4% | +6,7% | +18,6% | +32,1% | +34,6% | +10,8% | -24,0% |
| M | actiune | -8,2% | -14,6% | -15,8% | +18,3% | +38,2% | -14,2% | -30,4% |
| NC | actiune | +0,8% | -0,8% | +1,6% | -6,7% | +29,7% | -0,0% | -24,3% |
| OIL | actiune | +30,4% | +27,1% | +27,1% | +36,4% | +23,0% | +27,1% | -12,1% |
| ONE | actiune | -0,4% | -3,5% | +11,6% | +26,6% | +31,0% | +3,4% | -19,3% |
| PBK | actiune | +2,7% | -1,6% | +8,7% | +32,7% | +23,9% | +7,8% | -14,4% |
| PE | actiune | -2,5% | -12,1% | +5,5% | +143,6% | +45,2% | +4,4% | -25,1% |
| PREB | actiune | -10,2% | -1,0% | +0,0% | -2,0% | +33,7% | -1,0% | -20,7% |
| PTENGETF | etf | +1,5% | -2,6% | +30,3% | +57,2% | +24,0% | +12,8% | -18,1% |
| PTR | actiune | -18,0% | -21,3% | -14,1% | -7,7% | +29,4% | -15,4% | -39,0% |
| RMAH | actiune | +8,8% | -7,3% | -8,6% | +14,7% | +22,6% | -3,5% | -24,1% |
| ROC1 | actiune | +14,2% | -4,9% | -3,3% | -9,7% | +27,9% | -9,5% | -31,4% |
| ROCE | actiune | +0,0% | +3,8% | +24,6% | +57,4% | +35,3% | +13,5% | -16,3% |
| RPH | actiune | +22,3% | +14,5% | +26,0% | +57,5% | +43,3% | +19,8% | -16,4% |
| RRC | actiune | +61,9% | +407,6% | +382,2% | +545,8% | +157,7% | +148,9% | -67,4% |
| SAFE | actiune | -0,8% | -5,0% | +12,4% | -1,8% | +22,2% | +4,5% | -16,8% |
| SFG | actiune | -4,1% | -17,5% | -12,2% | -18,8% | +34,6% | -14,3% | -36,6% |
| SMTL | actiune | -1,3% | -7,3% | -4,6% | -37,4% | +33,2% | -11,3% | -39,2% |
| SNG | actiune | -2,6% | -3,6% | +35,8% | +80,8% | +37,3% | +17,8% | -23,8% |
| SNN | actiune | -3,1% | -10,1% | -14,6% | +24,7% | +32,3% | -9,7% | -35,5% |
| SNO | actiune | -11,5% | -19,6% | +76,9% | +180,5% | +72,9% | +27,4% | -38,2% |
| SNP | actiune | +6,1% | +2,3% | +29,7% | +35,8% | +22,2% | +15,7% | -13,4% |
| SOCP | actiune | +3,3% | +8,6% | +16,6% | +15,9% | +31,1% | +7,4% | -17,7% |
| STZ | actiune | +11,1% | -28,8% | -48,7% | -53,7% | +58,6% | -34,2% | -73,3% |
| TBK | actiune | +0,3% | -3,3% | -2,4% | +10,6% | +19,7% | -2,0% | -16,5% |
| TBM | actiune | +4,7% | +17,3% | +8,3% | -25,5% | +36,3% | +5,2% | -38,3% |
| TEL | actiune | -6,0% | -14,3% | +5,7% | +20,7% | +34,4% | -2,1% | -27,5% |
| TGN | actiune | +0,0% | -9,5% | -1,2% | +39,9% | +34,1% | -1,7% | -29,3% |
| TLV | actiune | +2,4% | -2,0% | +12,3% | +45,6% | +19,5% | +8,3% | -12,1% |
| TRANSI | actiune | +0,6% | +1,5% | +10,3% | +32,6% | +20,2% | +5,7% | -11,1% |
| TRIP | actiune | -0,4% | -16,5% | — | — | — | — | — |
| TRP | actiune | -3,9% | -12,3% | -16,7% | -11,2% | +23,4% | -14,5% | -34,5% |
| TTS | actiune | +2,7% | +10,0% | +33,9% | +49,7% | +30,4% | +20,1% | -20,8% |
| TVBETETF | etf | +0,7% | -4,6% | +20,8% | +53,1% | +20,6% | +9,0% | -17,5% |
| VNC | actiune | -5,3% | -6,3% | -2,7% | -8,2% | +17,3% | -5,7% | -13,6% |
| WINE | actiune | -0,5% | +4,5% | +10,7% | +14,5% | +16,1% | +5,5% | -7,7% |
