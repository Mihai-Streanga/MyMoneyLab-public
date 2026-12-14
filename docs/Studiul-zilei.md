# MyMoneyLab — studiul zilei pe acțiuni

*Planul, scris și comis pe 15 noiembrie 2026, înaintea codului. Pasul 2 din un document de lucru privat,
„Revizia — orizonturile scurte”. Rezultatele se adaugă sub „Rezultatele”, fără să schimbe planul; o abatere de la
plan se scrie acolo, cu motivul.*

## Întrebarea, în cuvinte obișnuite

Dacă cumperi o acțiune lichidă la una din cele cinci ore ale zilei și vrei s-o vinzi cu câștig în aceeași zi sau a
doua zi, cât de des ar fi existat măcar un preț care să-ți acopere toate costurile? Și cât de des, în aceeași
fereastră, prețul a coborât la fel de mult?

E un **studiu**, nu un exercițiu (decizia din 11.11.2026: un studiu arată tot, fără alegerea unei variante și fără
perioadă de verificare). Nu spune când să cumperi: spune cât loc lasă costurile. Dacă loc nu există nici cu ieșirea
perfectă, predicțiile de 5 ori pe zi n-au ce câștiga; dacă există, pasul 4 judecă dacă se poate prezice.

## Datele

- **Titlurile**: cele 22 cu mediana valorii zilnice de cel puțin 300.000 de lei pe 14.11.2025–13.11.2026 (măsurătoarea
  reviziei): PE, BRD, CFH, EL, DIGI, M, SNG, TGN, ONE, TTS, AQ, SNN, TEL, FP, H2O, EBS, PTENGETF, EVER, TRP, TVBETETF,
  TLV, SNP. Limită: lista e a lichidității de azi, aplicată și anilor trecuți.
- **Perioada**: 3.01.2022 – 13.11.2026, ca anii de judecată ai pasului 4, cu cele două jumătăți (2022–2023,
  2024–2026).
- **Tranzacțiile**: `Trades` din API, fiecare execuție cu ora, prețul, volumul, bid și ask din clipa ei. Copie locală,
  în afara git (`date/cache/tranzactii/`): API-ul le dă oricând, din 2005, iar volumul (TLV: 216.796 de execuții într-un
  an) nu are loc în depozit. Ora din API poartă „Z”, dar e ora României (prima execuție pe 13.11.2026: 10:00:09, la
  deschiderea de la 10:00); se verifică pe câteva zile înainte de calcul.
- **Costurile**: `costuri.break_even` și `costuri.pret_tinta`, pe profilul titlului (`univers.profil`), cu 15.000 de lei,
  cantitatea = partea întreagă din 15.000 / preț, fixul de 0,3 euro la cursul BNR al zilei; în aceeași zi, comisionul
  „aceeași zi” (0,35%), a doua zi cel obișnuit (0,38%). Fără impozit: la pragul de cost profitul e zero.

## Definițiile, fixate

- **Momentele**: 10:30, 12:00, 13:30, 15:00, 16:30, orele instantaneului din sarcina programată.
- **Prețul de cumpărare la moment**: ask-ul ultimei execuții de dinainte de moment, în aceeași zi. Fără execuție
  înainte de moment, cazul nu intră și se numără („fără preț”).
- **Orizonturile**: „până la închidere” (execuțiile de după moment, în aceeași zi) și „până a doua zi” (aceleași, plus
  toată ziua de bursă următoare).
- **Pe fiecare caz, patru lucruri**:
  1. *pragul de cost atins*: o execuție la un preț cel puțin egal cu break-even-ul orizontului;
  2. *+1% net atins*: o execuție la cel puțin `pret_tinta` cu 1%;
  3. *−1% atins*: o execuție la cel mult prețul de cumpărare × 0,99, oglinda lui 2;
  4. *închiderea peste prag*: închiderea orizontului (ultima execuție) cel puțin egală cu break-even-ul — câștigul
     fără nicio alegere a momentului de ieșire.
- „Atins” nu înseamnă „executat”: un ordin la acel preț ar fi stat la coadă (aceeași limită ca la Fidelis).

## Ce se arată

Pe fiecare titlu × moment × orizont: numărul de cazuri și cele patru frecvențe, pe toată perioada și pe fiecare
jumătate; apoi aceleași pe toate titlurile la un loc. Variante încercate: niciuna aleasă — tabelul e întreg.

**Cum se citește**: dacă 2 (+1% net) e cam cât 3 (−1%), prețul se mișcă la fel în ambele direcții după moment, iar
câștigul ar veni numai din predicție; dacă 4 e sub 50%, ținerea până la închidere pierde mai des decât câștigă,
din cauza costului. Studiul nu spune nimic despre ce s-ar fi putut prezice: asta e pasul 4.

## Ce nu acoperă

Coada ordinelor și impactul unui ordin de 15.000 de lei asupra prețului (registrul istoric nu există; instantaneele
din ședință încep pe 16.11.2026); licitațiile de deschidere și de închidere, tratate ca execuții obișnuite; titlurile
care erau lichide în trecut și nu mai sunt.

## Rezultatele

**Rulat pe 15.11.2026** (`py -m mymoneylab.studiul_zilei`, după `--aduce`: 22 de titluri × 2022–2026, 40 MB în copia
locală, 134 s; calculul, 77 s). Tabelul întreg (titlu × orizont × moment × perioadă) îl dă comanda; aici, ce se
citește din el.

**Verificările de dinainte de cifre.**
- Ora: TLV, mediana primei execuții 10:00:16 iarna (271 de zile) și 10:00:17 vara (315), a ultimei 17:57 și 17:58:
  ora României, nu UTC, pe tot anul.
- Golurile copiei sunt listări, nu tăieri: PE din 16.05.2024, CFH din 31.10.2025, H2O din 6.07.2023, PTENGETF din
  22.02.2023; niciun an cu un număr de execuții repetat (plafon).
- Un caz refăcut de mână: TLV, 13.11.2026, 12:00: ask 37, 405 acțiuni, cursul 5,3498; pragul de cost 37,2901 de mână
  și din `costuri.break_even` (cu 0,78% peste prețul plătit); după 12:00, maximul 37, minimul 36,94, închiderea 37:
  niciun prag atins, ca în cod.
- Momente fără preț (nicio execuție înainte, în aceeași zi): 528 din ~122.000, cele mai multe la EVER (180) și EBS (167).

**Abaterea de la plan.** Punctul 3 („−1% atins”) trebuia să fie oglinda lui 2, dar nu e: +1% net cere o urcare de
~1,8% peste prețul plătit (1% plus costurile), iar 3 măsoară o coborâre de 1%. Comparația din „Cum se citește” ar fi
fost strâmbă. S-a adăugat o coloană, **oglinda lui +1% net**: o execuție la cel mult prețul plătit − (ținta − prețul
plătit), aceeași distanță în jos. Coloanele planului au rămas neschimbate.

**Pe toate titlurile la un loc** (cazuri; procente din cazuri):

| orizont | perioada | cazuri | prag atins | +1% net atins | −1% atins | închiderea peste prag | oglinda lui +1% net |
|---|---|---|---|---|---|---|---|
| până la închidere | toată | 121.802 | 17,7% | 5,3% | 29,2% | 10,7% | 9,6% |
| | 2022–2023 | 46.229 | 15,7% | 4,3% | 31,5% | 9,0% | 10,5% |
| | 2024–2026 | 75.573 | 19,0% | 5,9% | 27,7% | 11,7% | 9,1% |
| până a doua zi | toată | 121.692 | 41,2% | 19,1% | 51,0% | 23,2% | 24,4% |
| | 2022–2023 | 46.229 | 39,1% | 17,1% | 53,7% | 20,8% | 26,0% |
| | 2024–2026 | 75.463 | 42,5% | 20,3% | 49,4% | 24,7% | 23,4% |

Pe momente, până la închidere, prag atins / +1% net: 10:30 27,0% / 9,8%; 12:00 22,4% / 7,0%; 13:30 18,2% / 4,9%;
15:00 12,9% / 3,0%; 16:30 8,4% / 1,7%. Până a doua zi, momentul contează puțin: 42,3% / 21,4% la 10:30, 39,8% / 16,8%
la 16:30.

Pe titluri, până la închidere, prag atins / +1% net: cel mai mult EL 23,5% / 8,6%, BRD 22,5% / 6,8%, M 21,2% / 7,8%
(CFH 30,3% / 14,2%, dar numai 1.200 de cazuri, din octombrie 2025); cel mai puțin TVBETETF 10,0% / 2,0%, PTENGETF
11,1% / 2,9%, EVER 12,2% / 3,5%.

**Ce înseamnă, în cuvinte obișnuite.**
1. **Cumpărat la întâmplare la una din cele cinci ore și ținut până la închidere, acoperă costurile în 1 caz din 9**
   (10,7%); ținut până a doua zi seara, în 1 din 4 (23,2%). Fără o predicție, tranzacția în aceeași zi pierde aproape
   mereu: costul (~0,8%, cu cumpărarea la ask) e mai mare decât mișcarea obișnuită de după moment.
2. **Chiar cu ieșirea perfectă** (vânzarea la cel mai bun preț de după moment), costul se acoperă în 17,7% din cazuri în
   aceeași zi și în 41,2% până a doua zi. Asta e plafonul, nu ce se poate obține: ieșirea perfectă nu se știe dinainte.
3. **+1% net față de oglinda lui**: 5,3% față de 9,6% în aceeași zi, 19,1% față de 24,4% până a doua zi. Coborârea de
   aceeași mărime vine mai des decât urcarea, deși 2022–2026 a fost o perioadă de creștere a bursei: diferența o face
   cumpărarea la ask (execuțiile de după moment cad și la bid).
4. **Cu cât mai devreme, cu atât mai mult loc**: în aceeași zi, 10:30 are de trei ori mai mult loc decât 16:30.
5. Cele două jumătăți spun același lucru (2024–2026 cu 2–4 puncte mai bine), deci nu e o singură perioadă norocoasă
   sau ghinionistă.

**Pentru pasul 4**: reperul unei predicții pe orizont scurt sunt frecvențele de aici (de exemplu, „+1% net până la
închidere, cumpărat la 10:30” se întâmplă în 9,8% din cazuri; o predicție care nu bate 9,8% nu adaugă nimic).
Tranzacția în aceeași zi cere o predicție care alege cazurile bune de câteva ori mai des decât întâmplarea; orizontul
„până a doua zi” lasă de peste două ori mai mult loc. Studiul nu spune dacă o astfel de predicție există.
