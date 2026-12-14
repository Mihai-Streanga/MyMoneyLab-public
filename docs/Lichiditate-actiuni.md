# MyMoneyLab — lichiditatea acțiunilor și ETF-urilor (v2)

*Măsurată pe 8 noiembrie 2026, pe ramura `v2`, pe istoricul descărcat din API (`date/piata/bvb/actiuni/`, până la
6.11.2026), pentru cele 99 de titluri din univers (REGS: 88 de acțiuni, 11 ETF-uri). Codul:
`src/mymoneylab/lichiditate_actiuni.py`; rularea: `py -m mymoneylab.lichiditate_actiuni [ANI]`. Testul:
`tests/test_lichiditate_actiuni.py` (zile sintetice refăcute de mână; TLV pe 2 ani, refăcut din CSV, fără cod).*

## Formulele

- **Zilele de bursă** = zilele în care a tranzacționat cel puțin un titlu din univers (calendarul BVB din depozit are
  numai 2026). O zi de bursă fără rândul titlului e o zi fără tranzacții.
- **Fereastra** = ultimii 2 ani (sau 1 an) până la 6.11.2026, ori de la prima zi a titlului, dacă e mai târziu
  (coloana „de la”: BTBETRETF din 23.04.2026, ICWIGETF din 12.10.2026, listat atunci; API-ul nu are nimic înainte).
- **O zi acoperă suma S** dacă valoarea tranzacționată ≥ S / (1 + c), cu c comisionul profilului titlului (0,38%
  acțiunile și ETF-urile, 0,35% TVBETETF). E inegalitatea de la Fidelis (volumul ≥ cantitatea autorului), scrisă pe
  valoare. **Acoperă S** = zilele acoperite / zilele de bursă din fereastră.
- **Valoarea mediană**: pe zilele cu tranzacții, în lei. **Pauza**: cele mai multe zile de bursă consecutive fără
  tranzacții.

## Ce nu acoperă

Valoarea spune cât s-a schimbat într-o zi, nu cât stătea în registrul de ordine la un preț: o zi acoperită nu
înseamnă că ordinul s-ar fi executat întreg la prețul mediu (diferența bid-ask și impactul cer registrul). Suma
autorului pentru acțiuni e 15.000 de lei (decizia lui, 8.11.2026, „și ulterior poate mai cresc”); pragul de
lichiditate nu e fixat: îl alege autorul din cifrele de mai jos.

## Rezumatul

Pe 2 ani:

- la 2.000 lei, în ≥90% din zile: 43 acțiuni, 8 ETF-uri
- la 2.000 lei, în ≥50% din zile: 62 acțiuni, 10 ETF-uri
- la 5.000 lei, în ≥90% din zile: 35 acțiuni, 6 ETF-uri
- la 5.000 lei, în ≥50% din zile: 58 acțiuni, 10 ETF-uri
- la 10.000 lei, în ≥90% din zile: 34 acțiuni, 5 ETF-uri
- la 10.000 lei, în ≥50% din zile: 47 acțiuni, 8 ETF-uri
- la 15.000 lei, în ≥90% din zile: 31 acțiuni, 5 ETF-uri
- la 15.000 lei, în ≥50% din zile: 43 acțiuni, 7 ETF-uri
- la 20.000 lei, în ≥90% din zile: 31 acțiuni, 5 ETF-uri
- la 20.000 lei, în ≥50% din zile: 42 acțiuni, 7 ETF-uri

Pe 1 an:

- la 2.000 lei, în ≥90% din zile: 46 acțiuni, 8 ETF-uri
- la 2.000 lei, în ≥50% din zile: 62 acțiuni, 10 ETF-uri
- la 5.000 lei, în ≥90% din zile: 42 acțiuni, 7 ETF-uri
- la 5.000 lei, în ≥50% din zile: 57 acțiuni, 10 ETF-uri
- la 10.000 lei, în ≥90% din zile: 36 acțiuni, 5 ETF-uri
- la 10.000 lei, în ≥50% din zile: 51 acțiuni, 8 ETF-uri
- la 15.000 lei, în ≥90% din zile: 32 acțiuni, 5 ETF-uri
- la 15.000 lei, în ≥50% din zile: 46 acțiuni, 7 ETF-uri
- la 20.000 lei, în ≥90% din zile: 31 acțiuni, 5 ETF-uri
- la 20.000 lei, în ≥50% din zile: 43 acțiuni, 7 ETF-uri

## Tabelul, pe 2 ani, de la cel mai lichid titlu la cel mai subțire

| titlu | fel | de la | zile bursă | cu tranzacții | valoarea mediană | pauza | acoperă 2.000 | acoperă 5.000 | acoperă 10.000 | acoperă 15.000 | acoperă 20.000 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TLV | actiune | 07.11.2024 | 495 | 495 | 16.481.590 | 0 | 100% | 100% | 100% | 100% | 100% |
| SNP | actiune | 07.11.2024 | 495 | 495 | 7.121.477 | 0 | 100% | 100% | 100% | 100% | 100% |
| H2O | actiune | 07.11.2024 | 495 | 495 | 4.855.096 | 0 | 100% | 100% | 100% | 100% | 100% |
| SNG | actiune | 07.11.2024 | 495 | 495 | 3.827.623 | 0 | 100% | 100% | 100% | 100% | 100% |
| BTBETRETF | etf | 23.04.2026 | 140 | 140 | 2.892.499 | 0 | 100% | 100% | 100% | 100% | 100% |
| TVBETETF | etf | 07.11.2024 | 495 | 495 | 1.895.874 | 0 | 100% | 100% | 100% | 100% | 100% |
| SNN | actiune | 07.11.2024 | 495 | 495 | 1.765.046 | 0 | 100% | 100% | 100% | 100% | 100% |
| TGN | actiune | 07.11.2024 | 495 | 495 | 1.577.334 | 0 | 100% | 100% | 100% | 100% | 100% |
| DIGI | actiune | 07.11.2024 | 495 | 495 | 1.560.229 | 0 | 100% | 100% | 100% | 100% | 100% |
| EL | actiune | 07.11.2024 | 495 | 495 | 1.556.963 | 0 | 100% | 100% | 100% | 100% | 100% |
| BRD | actiune | 07.11.2024 | 495 | 495 | 1.495.803 | 0 | 100% | 100% | 100% | 100% | 100% |
| FP | actiune | 07.11.2024 | 495 | 495 | 1.425.227 | 0 | 100% | 100% | 100% | 100% | 100% |
| M | actiune | 07.11.2024 | 495 | 495 | 989.408 | 0 | 100% | 100% | 100% | 100% | 100% |
| PE | actiune | 07.11.2024 | 495 | 495 | 892.829 | 0 | 100% | 100% | 100% | 99% | 99% |
| TEL | actiune | 07.11.2024 | 495 | 495 | 753.330 | 0 | 100% | 100% | 100% | 100% | 100% |
| CFH | actiune | 26.11.2025 | 235 | 235 | 720.483 | 0 | 100% | 100% | 100% | 100% | 100% |
| ONE | actiune | 07.11.2024 | 495 | 493 | 631.706 | 2 | 100% | 100% | 100% | 100% | 100% |
| EAI | actiune | 03.03.2026 | 175 | 175 | 471.565 | 0 | 100% | 100% | 100% | 100% | 100% |
| AQ | actiune | 07.11.2024 | 495 | 495 | 435.836 | 0 | 100% | 100% | 100% | 99% | 98% |
| ICWIGETF | etf | 12.10.2026 | 20 | 20 | 413.433 | 0 | 100% | 100% | 100% | 100% | 100% |
| TTS | actiune | 07.11.2024 | 495 | 495 | 354.544 | 0 | 100% | 100% | 100% | 99% | 99% |
| TRP | actiune | 07.11.2024 | 495 | 495 | 347.823 | 0 | 100% | 100% | 100% | 100% | 100% |
| ATB | actiune | 07.11.2024 | 495 | 495 | 310.454 | 0 | 100% | 100% | 100% | 100% | 100% |
| EVER | actiune | 07.11.2024 | 495 | 495 | 309.578 | 0 | 100% | 100% | 99% | 98% | 96% |
| EBS | actiune | 07.11.2024 | 495 | 495 | 236.698 | 0 | 100% | 100% | 99% | 99% | 97% |
| PTENGETF | etf | 07.11.2024 | 495 | 495 | 194.358 | 0 | 100% | 100% | 100% | 99% | 97% |
| SFG | actiune | 07.11.2024 | 495 | 495 | 192.685 | 0 | 100% | 100% | 100% | 99% | 99% |
| AROBS | actiune | 07.11.2024 | 495 | 495 | 178.916 | 0 | 100% | 100% | 100% | 98% | 96% |
| INFINITY | actiune | 07.11.2024 | 495 | 495 | 178.436 | 0 | 100% | 99% | 98% | 97% | 95% |
| SMTL | actiune | 07.11.2024 | 495 | 495 | 137.817 | 0 | 100% | 100% | 99% | 97% | 97% |
| BVB | actiune | 07.11.2024 | 495 | 495 | 129.289 | 0 | 100% | 100% | 99% | 96% | 93% |
| ICBETNETF | etf | 07.11.2024 | 495 | 495 | 118.234 | 0 | 100% | 100% | 97% | 95% | 91% |
| TRANSI | actiune | 07.11.2024 | 495 | 495 | 114.429 | 0 | 100% | 99% | 98% | 95% | 93% |
| TRIP | actiune | 22.06.2026 | 100 | 100 | 112.969 | 0 | 100% | 100% | 98% | 94% | 93% |
| COTE | actiune | 07.11.2024 | 495 | 495 | 108.415 | 0 | 100% | 100% | 99% | 98% | 95% |
| WINE | actiune | 07.11.2024 | 495 | 495 | 89.929 | 0 | 100% | 100% | 98% | 95% | 91% |
| LION | actiune | 07.11.2024 | 495 | 495 | 62.929 | 0 | 98% | 94% | 90% | 85% | 81% |
| IMP | actiune | 07.11.2024 | 495 | 482 | 57.720 | 12 | 94% | 89% | 81% | 74% | 69% |
| TBM | actiune | 07.11.2024 | 495 | 495 | 45.263 | 0 | 99% | 99% | 95% | 86% | 80% |
| BRK | actiune | 07.11.2024 | 495 | 495 | 43.342 | 0 | 95% | 87% | 79% | 73% | 68% |
| GIBXTETF | etf | 18.08.2026 | 59 | 59 | 40.974 | 0 | 100% | 95% | 83% | 69% | 61% |
| SAFE | actiune | 07.11.2024 | 495 | 495 | 36.780 | 0 | 100% | 98% | 91% | 83% | 75% |
| IARV | actiune | 07.11.2024 | 495 | 493 | 33.111 | 1 | 93% | 86% | 76% | 68% | 60% |
| LONG | actiune | 07.11.2024 | 495 | 495 | 28.755 | 0 | 97% | 89% | 79% | 72% | 63% |
| ALR | actiune | 07.11.2024 | 495 | 495 | 25.670 | 0 | 95% | 87% | 76% | 65% | 56% |
| GIBEFETF | etf | 28.04.2025 | 384 | 384 | 25.153 | 0 | 95% | 86% | 73% | 62% | 56% |
| BNET | actiune | 07.11.2024 | 495 | 495 | 24.961 | 0 | 96% | 90% | 77% | 65% | 57% |
| PBK | actiune | 07.11.2024 | 495 | 491 | 23.215 | 1 | 83% | 73% | 63% | 57% | 52% |
| ARS | actiune | 07.11.2024 | 495 | 495 | 20.957 | 0 | 96% | 87% | 72% | 61% | 53% |
| ALU | actiune | 07.11.2024 | 495 | 495 | 19.745 | 0 | 96% | 86% | 70% | 58% | 50% |
| CMP | actiune | 07.11.2024 | 495 | 476 | 15.441 | 2 | 80% | 69% | 57% | 49% | 41% |
| BTF | actiune | 07.11.2024 | 495 | 44 | 15.425 | 325 | 8% | 6% | 5% | 5% | 4% |
| ICSLOETF | etf | 18.03.2025 | 411 | 407 | 13.747 | 1 | 91% | 79% | 62% | 46% | 40% |
| RMAH | actiune | 07.11.2024 | 495 | 493 | 11.925 | 2 | 90% | 73% | 56% | 44% | 34% |
| TBK | actiune | 07.11.2024 | 495 | 488 | 11.827 | 1 | 87% | 73% | 56% | 42% | 30% |
| NC | actiune | 07.11.2024 | 495 | 476 | 10.412 | 2 | 82% | 69% | 49% | 34% | 26% |
| OIL | actiune | 07.11.2024 | 495 | 495 | 10.191 | 0 | 91% | 73% | 51% | 37% | 30% |
| AAG | actiune | 07.11.2024 | 495 | 485 | 9.981 | 2 | 87% | 74% | 49% | 34% | 25% |
| ROC1 | actiune | 07.11.2024 | 495 | 456 | 9.849 | 14 | 72% | 59% | 46% | 36% | 31% |
| PTR | actiune | 07.11.2024 | 495 | 493 | 9.412 | 1 | 88% | 69% | 48% | 36% | 27% |
| ROCE | actiune | 07.11.2024 | 495 | 487 | 9.144 | 1 | 77% | 62% | 48% | 40% | 35% |
| PREB | actiune | 07.11.2024 | 495 | 457 | 9.003 | 2 | 72% | 56% | 43% | 35% | 31% |
| ELMA | actiune | 07.11.2024 | 495 | 466 | 8.946 | 1 | 74% | 60% | 45% | 38% | 32% |
| STZ | actiune | 07.11.2024 | 495 | 489 | 7.173 | 2 | 77% | 56% | 44% | 33% | 28% |
| ICCROETF | etf | 11.11.2025 | 246 | 233 | 6.122 | 1 | 76% | 56% | 36% | 23% | 16% |
| SOCP | actiune | 07.11.2024 | 495 | 475 | 5.726 | 2 | 70% | 51% | 34% | 25% | 20% |
| RPH | actiune | 07.11.2024 | 495 | 484 | 5.540 | 2 | 69% | 51% | 36% | 26% | 20% |
| CRC | actiune | 07.11.2024 | 495 | 486 | 5.467 | 2 | 71% | 52% | 33% | 25% | 18% |
| BKBETETF | etf | 16.05.2025 | 371 | 363 | 5.382 | 2 | 76% | 50% | 35% | 26% | 20% |
| STK | actiune | 07.11.2024 | 495 | 140 | 4.678 | 17 | 18% | 14% | 11% | 9% | 8% |
| RRC | actiune | 07.11.2024 | 495 | 490 | 4.638 | 1 | 70% | 48% | 35% | 27% | 23% |
| BUCV | actiune | 07.11.2024 | 495 | 340 | 4.582 | 6 | 48% | 33% | 20% | 14% | 11% |
| EFO | actiune | 07.11.2024 | 495 | 459 | 3.975 | 2 | 57% | 43% | 29% | 24% | 21% |
| SNO | actiune | 07.11.2024 | 495 | 453 | 3.195 | 3 | 56% | 37% | 25% | 20% | 15% |
| VNC | actiune | 07.11.2024 | 495 | 479 | 2.148 | 3 | 51% | 29% | 15% | 9% | 6% |
| CBC | actiune | 07.11.2024 | 495 | 425 | 1.993 | 5 | 43% | 24% | 11% | 6% | 4% |
| GREEN | actiune | 07.02.2025 | 438 | 305 | 1.531 | 6 | 32% | 21% | 15% | 9% | 8% |
| PPL | actiune | 07.11.2024 | 495 | 285 | 1.288 | 10 | 22% | 9% | 3% | 2% | 1% |
| COMI | actiune | 07.11.2024 | 495 | 461 | 1.257 | 3 | 38% | 23% | 12% | 8% | 6% |
| ICGROETF | etf | 11.11.2025 | 246 | 142 | 1.229 | 6 | 23% | 11% | 5% | 3% | 1% |
| ELGS | actiune | 07.11.2024 | 495 | 358 | 1.063 | 8 | 25% | 13% | 8% | 6% | 4% |
| MFC | actiune | 07.11.2024 | 495 | 217 | 1.012 | 18 | 14% | 8% | 3% | 2% | 1% |
| CMF | actiune | 07.11.2024 | 495 | 311 | 804 | 6 | 17% | 8% | 3% | 1% | 1% |
| ARM | actiune | 07.11.2024 | 495 | 312 | 795 | 51 | 20% | 10% | 7% | 5% | 3% |
| PREH | actiune | 07.11.2024 | 495 | 290 | 756 | 7 | 16% | 10% | 4% | 2% | 1% |
| BCM | actiune | 07.11.2024 | 495 | 252 | 743 | 7 | 18% | 11% | 7% | 7% | 5% |
| BRM | actiune | 07.11.2024 | 495 | 392 | 698 | 6 | 22% | 9% | 4% | 2% | 1% |
| ARTE | actiune | 07.11.2024 | 495 | 322 | 633 | 5 | 12% | 5% | 1% | 0% | 0% |
| ALT | actiune | 07.11.2024 | 495 | 480 | 513 | 3 | 24% | 12% | 6% | 3% | 1% |
| CNTE | actiune | 07.11.2024 | 495 | 32 | 437 | 92 | 1% | 0% | 0% | 0% | 0% |
| UAM | actiune | 07.11.2024 | 495 | 204 | 401 | 23 | 7% | 4% | 1% | 0% | 0% |
| CAOR | actiune | 07.11.2024 | 495 | 263 | 390 | 12 | 12% | 4% | 1% | 0% | 0% |
| MECF | actiune | 07.11.2024 | 495 | 178 | 302 | 11 | 6% | 2% | 1% | 1% | 0% |
| ENP | actiune | 07.11.2024 | 495 | 217 | 246 | 26 | 8% | 3% | 2% | 1% | 0% |
| NAPO | actiune | 07.11.2024 | 495 | 164 | 226 | 15 | 1% | 0% | 0% | 0% | 0% |
| CMCM | actiune | 07.11.2024 | 495 | 292 | 196 | 9 | 10% | 3% | 1% | 1% | 1% |
| ECT | actiune | 07.11.2024 | 495 | 201 | 101 | 18 | 5% | 2% | 1% | 1% | 0% |
| UZT | actiune | 07.11.2024 | 495 | 44 | 75 | 299 | 0% | 0% | 0% | 0% | 0% |
| ELJ | actiune | 07.11.2024 | 495 | 176 | 62 | 26 | 2% | 1% | 0% | 0% | 0% |
