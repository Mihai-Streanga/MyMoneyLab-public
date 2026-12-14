# MyMoneyLab — cât de împreună se mișcă acțiunile și ETF-urile (v2)

*Măsurată pe 8 noiembrie 2026, pe ramura `v2`, pe istoricul ajustat din API (`date/piata/bvb/actiuni/`, ultimii 2
ani până la 6.11.2026). Codul: `src/mymoneylab/corelatie_actiuni.py` (formulele, în capul lui); rularea:
`py -m mymoneylab.corelatie_actiuni [ANI]`. Testul: `tests/test_corelatie_actiuni.py` (Pearson și grupurile refăcute
de mână; SNP–SNG recalculată independent cu numpy, din CSV, egală la a noua zecimală). Prima dimensiune strategică
din `docs/Actiuni-ETF.md`: varietatea portofoliului, văzută din prețuri, nu din eticheta de industrie.*

## Formulele, pe scurt

Titlurile cu tranzacții în cel puțin 90% din zilele de bursă ale celor 2 ani (74 din 99); prețul săptămânii =
închiderea ajustată din ultima zi cu tranzacții a săptămânii; randamentul săptămânal = preț_k / preț_(k−1) − 1;
corelația Pearson pe săptămânile în care ambele au randament (cel puțin 40); grupurile prin legare medie, la
corelația medie ≥ 0,50 (alegerea agentului). „Cu piața” = corelația cu TVBETETF, ETF-ul pe BET.

## Ce arată (descriptiv, fără verdict)

- Titlurile mari ale BVB se mișcă mult cu piața: corelația cu TVBETETF e 0,74 la TLV, 0,73 la SNG, 0,65 la BRD,
  0,59 la SNP, 0,58 la M, 0,56 la TEL, 0,54 la H2O, 0,48 la FP, 0,43 la PE. Un portofoliu numai din titlurile mari
  e, în mare parte, un pariu pe BET.
- Cel mai mare grup (corelația medie 0,65) adună TLV, energia (SNG, SNN, TGN, EL), DIGI și cinci ETF-uri pe indici
  BVB; ETF-urile urmăresc indicii în care titlurile acestea au pondere mare, deci un ETF pe BET plus aceleași acțiuni
  nu adaugă varietate.
- Grupurile depind de metodă: BRD a intrat cu H2O și M, deși are 0,65 cu piața; coloana „cu piața” e mai stabilă
  decât grupurile.
- Titlurile „fără grup” sunt mai ales cele mici: corelația lor mai mică vine și din varietate reală, și din
  tranzacții rare (un preț vechi într-o săptămână taie legătura), fără să se poată despărți aici.
- BTBETRETF n-are corelații: e listat din 23.04.2026, sub 40 de săptămâni.

## Ce nu acoperă

Ajustarea API-ului e fără dividende: săptămâna ex-dividend are o scădere care nu e pierdere. Corelația trecută nu
garantează cea viitoare; în crize, corelațiile cresc. Varietatea în afara BVB (ETF-urile pe Polonia, Croația,
Slovenia: ICWIGETF, ICCROETF, ICSLOETF) apare aici numai cât au istoric și tranzacții.

## Ieșirea, întreagă

74 titluri, 104 săptămâni de randamente; grupuri la corelația medie ≥ 0,50:

- BKBETETF, DIGI, EL, GIBEFETF, ICBETNETF, PTENGETF, SNG, SNN, TGN, TLV, TVBETETF (corelația medie în grup 0,65)
- AROBS, TRP, TTS (corelația medie în grup 0,54)
- BRD, H2O, M (corelația medie în grup 0,54)
- AQ, CFH (corelația medie în grup 0,52)
- FP, SMTL (corelația medie în grup 0,50)
- INFINITY, TRANSI (corelația medie în grup 0,53)
- LION, LONG (corelația medie în grup 0,61)

Fără grup (49): AAG, ALR, ALT, ALU, ARS, ATB, BNET, BRK, BTBETRETF, BVB, CMP, COMI, COTE, CRC, EAI, EBS, EFO, ELMA, EVER, GIBXTETF, IARV, ICCROETF, ICSLOETF, ICWIGETF, IMP, NC, OIL, ONE, PBK, PE, PREB, PTR, RMAH, ROC1, ROCE, RPH, RRC, SAFE, SFG, SNO, SNP, SOCP, STZ, TBK, TBM, TEL, TRIP, VNC, WINE

| titlu | cu piața (TVBETETF) | cei mai apropiați 3 |
|---|---|---|
| AAG | 0,26 | ALU 0,32, ATB 0,31, SAFE 0,27 |
| ALR | 0,25 | TRP 0,34, GIBEFETF 0,28, SMTL 0,27 |
| ALT | 0,08 | EL 0,27, TBK 0,24, DIGI 0,24 |
| ALU | 0,40 | ATB 0,48, AROBS 0,43, ICBETNETF 0,40 |
| AQ | 0,53 | TLV 0,53, TVBETETF 0,53, ICBETNETF 0,52 |
| AROBS | 0,52 | TTS 0,61, ICBETNETF 0,55, TVBETETF 0,52 |
| ARS | 0,35 | SAFE 0,48, CFH 0,46, IARV 0,39 |
| ATB | 0,56 | TVBETETF 0,56, ICBETNETF 0,55, GIBEFETF 0,50 |
| BKBETETF | 0,96 | TVBETETF 0,96, ICBETNETF 0,96, GIBEFETF 0,91 |
| BNET | 0,05 | BRK 0,26, EFO 0,20, CRC 0,19 |
| BRD | 0,65 | BKBETETF 0,71, ICBETNETF 0,68, TVBETETF 0,65 |
| BRK | 0,24 | CFH 0,39, ARS 0,38, TTS 0,32 |
| BTBETRETF | — |  |
| BVB | 0,39 | SNO 0,45, ICBETNETF 0,40, TVBETETF 0,39 |
| CFH | 0,62 | TVBETETF 0,62, PTENGETF 0,59, BKBETETF 0,57 |
| CMP | 0,23 | ROC1 0,44, DIGI 0,39, IARV 0,35 |
| COMI | -0,04 | VNC 0,26, RRC 0,24, RPH 0,21 |
| COTE | 0,29 | TRP 0,35, TLV 0,34, FP 0,34 |
| CRC | 0,34 | H2O 0,43, CFH 0,42, M 0,38 |
| DIGI | 0,61 | ICBETNETF 0,64, TVBETETF 0,61, BKBETETF 0,58 |
| EAI | — |  |
| EBS | 0,16 | ICSLOETF 0,48, SNN 0,28, CMP 0,21 |
| EFO | 0,04 | ONE 0,23, BNET 0,20, BRK 0,19 |
| EL | 0,64 | TVBETETF 0,64, ICBETNETF 0,63, GIBEFETF 0,61 |
| ELMA | 0,02 | TBM 0,31, TRP 0,17, RPH 0,16 |
| EVER | 0,24 | INFINITY 0,46, LION 0,34, NC 0,26 |
| FP | 0,48 | ICBETNETF 0,51, SMTL 0,50, TVBETETF 0,48 |
| GIBEFETF | 0,91 | BKBETETF 0,91, TVBETETF 0,91, ICBETNETF 0,90 |
| GIBXTETF | — |  |
| H2O | 0,54 | BRD 0,60, GIBEFETF 0,57, BKBETETF 0,55 |
| IARV | 0,26 | ARS 0,39, DIGI 0,37, SAFE 0,35 |
| ICBETNETF | 0,96 | TVBETETF 0,96, BKBETETF 0,96, GIBEFETF 0,90 |
| ICCROETF | 0,31 | PTR 0,49, ICSLOETF 0,46, ATB 0,42 |
| ICSLOETF | 0,38 | EBS 0,48, ICCROETF 0,46, BKBETETF 0,43 |
| ICWIGETF | — |  |
| IMP | 0,30 | AROBS 0,47, BKBETETF 0,37, VNC 0,37 |
| INFINITY | 0,36 | LION 0,54, TRANSI 0,53, LONG 0,48 |
| LION | 0,37 | LONG 0,61, INFINITY 0,54, BKBETETF 0,48 |
| LONG | 0,43 | LION 0,61, BKBETETF 0,51, GIBEFETF 0,50 |
| M | 0,58 | ICBETNETF 0,58, TVBETETF 0,58, BKBETETF 0,57 |
| NC | 0,16 | AROBS 0,30, TTS 0,29, EVER 0,26 |
| OIL | 0,17 | SAFE 0,23, TLV 0,22, RMAH 0,22 |
| ONE | 0,44 | ICBETNETF 0,46, TTS 0,45, FP 0,45 |
| PBK | 0,36 | SNG 0,40, TGN 0,39, PTENGETF 0,37 |
| PE | 0,43 | BKBETETF 0,46, GIBEFETF 0,46, ICBETNETF 0,45 |
| PREB | -0,18 | COMI 0,17, EFO 0,17, STZ 0,14 |
| PTENGETF | 0,89 | TVBETETF 0,89, ICBETNETF 0,88, BKBETETF 0,88 |
| PTR | 0,24 | ICCROETF 0,49, ALU 0,38, SNG 0,36 |
| RMAH | 0,35 | ICBETNETF 0,40, TTS 0,40, PTENGETF 0,36 |
| ROC1 | 0,28 | CMP 0,44, TLV 0,36, GIBEFETF 0,34 |
| ROCE | 0,14 | INFINITY 0,31, SOCP 0,28, GIBEFETF 0,24 |
| RPH | 0,11 | RRC 0,41, ARS 0,26, BVB 0,23 |
| RRC | 0,00 | RPH 0,41, INFINITY 0,28, COMI 0,24 |
| SAFE | 0,38 | ARS 0,48, EL 0,42, ONE 0,41 |
| SFG | 0,42 | ICBETNETF 0,44, BKBETETF 0,44, BRD 0,44 |
| SMTL | 0,46 | FP 0,50, ICBETNETF 0,47, GIBEFETF 0,47 |
| SNG | 0,73 | TVBETETF 0,73, PTENGETF 0,73, BKBETETF 0,73 |
| SNN | 0,60 | TVBETETF 0,60, ICBETNETF 0,60, TGN 0,54 |
| SNO | 0,27 | BVB 0,45, BKBETETF 0,33, PE 0,32 |
| SNP | 0,59 | PTENGETF 0,65, ICBETNETF 0,61, BKBETETF 0,59 |
| SOCP | 0,33 | SAFE 0,35, GIBEFETF 0,33, TVBETETF 0,33 |
| STZ | -0,19 | COMI 0,18, PREB 0,14, ROC1 0,13 |
| TBK | 0,13 | IARV 0,26, ALU 0,25, EL 0,25 |
| TBM | 0,21 | AROBS 0,38, TRANSI 0,31, ELMA 0,31 |
| TEL | 0,56 | ICBETNETF 0,57, TVBETETF 0,56, GIBEFETF 0,54 |
| TGN | 0,72 | TVBETETF 0,72, ICBETNETF 0,70, BKBETETF 0,69 |
| TLV | 0,74 | TVBETETF 0,74, ICBETNETF 0,72, BKBETETF 0,67 |
| TRANSI | 0,41 | INFINITY 0,53, BKBETETF 0,50, GIBEFETF 0,50 |
| TRIP | — |  |
| TRP | 0,55 | TTS 0,57, ICBETNETF 0,56, TVBETETF 0,55 |
| TTS | 0,48 | AROBS 0,61, BKBETETF 0,59, GIBEFETF 0,58 |
| TVBETETF | — | BKBETETF 0,96, ICBETNETF 0,96, GIBEFETF 0,91 |
| VNC | 0,31 | IMP 0,37, GIBEFETF 0,36, TVBETETF 0,31 |
| WINE | 0,25 | ATB 0,40, TRP 0,38, CFH 0,29 |
