# MyMoneyLab — cât de des și în cât timp se execută un ordin cu limită (datoria 17)

*Pentru tine: dacă pui seara un ordin de cumpărare puțin sub prețul de închidere, cât de des se execută
cu adevărat, și în câte zile de bursă? Până acum, analiza de seară putea spune numai dacă prețul a **atins**
limita, nu și dacă ordinul tău s-ar fi executat (cine era înaintea ta la coadă, câte titluri s-au schimbat).
Acum se vede pe fiecare tranzacție reală, din API-ul brokerului. Studiu, descriptiv: nicio variantă nu e
aleasă aici; reducerea o alegi tu, seară de seară, din treptele analizei de seară (datoria 11d, fără reducere
fixă, 11.11.2026).*

*Măsurat pe 11.11.2026, pe instantaneul `date/piata/broker/trades-2026-11-10.json.gz`: toate cele 76 de
emisiuni Fidelis din 2025, de la listare până pe 10.11.2026, 72.425 de tranzacții în 431 de ședințe
(20.02.2025 – 10.11.2026). Codul: `src/mymoneylab/executie.py`; rularea: `py -m mymoneylab.executie`
(tabelele întregi, și la 96 de titluri); testul: `tests/test_executie.py`.*

## Pe scurt

- **Ordinul pus la prețul de închidere** (fără reducere) se execută sigur a doua zi în **51%** din seri, în
  5 zile de bursă în 81%, în 20 în 92%.
- **Cu fiecare treaptă de reducere, execuția se rărește:** a doua zi, 39% la 0,10% sub închidere, 29% la
  0,25%, 15% la 0,50%, 5% la 1%. Dacă lași ordinul 20 de zile de bursă: 87%, 81%, 64%, 39%.
- **Coada contează aproape numai la limita egală cu închiderea.** Acolo, „atins” (măsura de până acum) dă 62%
  a doua zi, iar „sigur” 51%: o parte din zilele „atinse” au avut la preț numai câteva titluri, sau alții
  înaintea ta. De la 0,10% sub închidere în jos, „atins” și „sigur” diferă, pe toate emisiunile, cu cel mult 0,3 puncte: când prețul
  coboară până la limita ta, coboară de obicei și sub ea.
- **Ordinul pus la bid** (cel mai mare preț oferit de cumpărători, rămas în registru la închidere) se
  execută sigur a doua zi în **26%** din seri: bid-ul de la închidere e de obicei sub prețul de închidere.
- **Titlurile cu mai mulți ani până la scadență** se execută mai des la aceeași reducere (prețul lor se
  mișcă mai mult): la 0,50% sub închidere, în 20 de zile, 59% sub 2,5 ani, 70% la 2,5–6 ani, 82% peste 6 ani
  (numai 230 de seri).
- **Vânzarea, în oglindă** (limita peste închidere), se execută ceva mai rar: a doua zi 50% la închidere,
  25% la 0,25% peste, 4% la 1% peste.
- **Licitațiile:** 30% din zilele cu tranzacții pe o emisiune au licitația de deschidere (la 10:00), 4,5% pe
  cea de închidere. Din ordinele de cumpărare executate sigur chiar a doua zi, 11–20% s-au executat în
  licitația de deschidere.

## Cumpărarea, 48 de titluri (~5.000 de lei)

Procente din ordine, după 1 / 5 / 20 de ședințe. „Ședințe” = mediana zilelor de bursă până la execuția sigură,
între ordinele executate în 20.

| Limita | Seri | Sigur | Posibil | Atins | Ședințe | Din licitația de deschidere |
|---|---|---|---|---|---|---|
| la închidere | 11.565 | 51,4 / 81,2 / 91,7 | 56,2 / 83,9 / 92,9 | 62,3 / 85,9 / 93,5 | 1 | 20,1% |
| 0,10% sub | 11.565 | 38,9 / 72,3 / 87,4 | 39,0 / 72,5 / 87,4 | 39,1 / 72,6 / 87,5 | 2 | 17,3% |
| 0,25% sub | 11.565 | 28,9 / 61,2 / 80,7 | 28,9 / 61,3 / 80,8 | 28,9 / 61,3 / 80,8 | 2 | 16,2% |
| 0,50% sub | 11.565 | 15,3 / 40,1 / 64,4 | 15,4 / 40,3 / 64,6 | 15,4 / 40,4 / 64,7 | 4 | 14,6% |
| 1% sub | 11.565 | 4,9 / 17,0 / 38,7 | 4,9 / 17,1 / 38,9 | 4,9 / 17,2 / 39,0 | 7 | 12,8% |
| la bid | 11.564 | 25,8 / 59,0 / 79,0 | 31,7 / 63,2 / 81,1 | 36,4 / 66,0 / 82,3 | 2 | 11,2% |

La 96 de titluri (~10.000 de lei), „sigur” și „atins” sunt aceleași (nu depind de cantitate); „posibil” scade
cu cel mult 2,1 puncte (la închidere: 54,6 / 83,1 / 92,7; la bid: 29,6 / 61,9 / 80,6).

### Pe ani rămași până la scadență, „sigur”

| Limita | sub 2,5 ani (6.033 de seri) | 2,5–6 ani (5.302) | peste 6 ani (230) |
|---|---|---|---|
| la închidere | 52,3 / 82,8 / 92,4 | 50,3 / 79,3 / 90,8 | 52,6 / 84,3 / 92,2 |
| 0,10% sub | 38,0 / 72,2 / 87,2 | 39,6 / 72,2 / 87,4 | 43,5 / 79,1 / 90,9 |
| 0,25% sub | 26,5 / 58,4 / 79,1 | 31,2 / 64,0 / 82,2 | 36,5 / 70,9 / 87,8 |
| 0,50% sub | 12,0 / 33,5 / 58,8 | 18,7 / 46,9 / 70,0 | 23,5 / 57,0 / 81,7 |
| 1% sub | 3,1 / 11,1 / 29,9 | 6,7 / 22,9 / 47,5 | 10,0 / 34,3 / 67,4 |
| la bid | 27,4 / 62,0 / 81,4 | 24,3 / 56,0 / 76,5 | 19,6 / 49,6 / 77,0 |

## Vânzarea, 48 de titluri, „sigur”

| Limita | Seri | Sigur | Atins | Ședințe |
|---|---|---|---|---|
| la închidere | 11.565 | 49,5 / 77,5 / 88,1 | 61,4 / 83,9 / 91,0 | 1 |
| 0,10% peste | 11.565 | 35,3 / 65,4 / 81,2 | 35,5 / 65,6 / 81,3 | 2 |
| 0,25% peste | 11.565 | 24,5 / 52,1 / 72,3 | 24,6 / 52,2 / 72,4 | 3 |
| 0,50% peste | 11.565 | 12,6 / 31,5 / 53,6 | 12,6 / 31,6 / 53,8 | 4 |
| 1% peste | 11.565 | 3,6 / 10,9 / 27,7 | 3,7 / 11,0 / 27,9 | 7 |
| la ask | 11.564 | 24,9 / 54,5 / 72,6 | 39,9 / 64,6 / 77,9 | 2 |

## Formulele

- **Ordinul:** pus seara, după o zi d în care emisiunea a avut tranzacții, pentru ședințele următoare;
  valabil 1, 5 sau 20 de ședințe. **Referința** = prețul ultimei tranzacții din ziua d (prețul de închidere,
  ca „Pret referinta”).
- **Limita la cumpărare** = referința × (1 − reducerea), tăiată în jos la 4 zecimale (cum primește platforma);
  **la bid** = bid-ul rămas în registru după ultima tranzacție a zilei d. La vânzare, în oglindă: × (1 + r),
  tăiată în sus; **la ask**.
- **Sigur:** o tranzacție la un preț **sub** limită (la vânzare, peste). Bursa execută întâi ofertele de
  cumpărare cu prețul cel mai mare, deci un preț sub limita ta înseamnă că tot ce stătea la limita ta,
  ordinul tău inclus, s-a executat întâi, oricare îți era locul la coadă și oricâte titluri cereai. La fel
  în licitație: prețul unic sub limită execută toate ofertele de peste el.
- **Posibil:** în plus, la exact limita s-au vândut (vânzătorul a lovit bid-ul, sau licitația) cel puțin
  48 de titluri, adunate pe ședințe. Ordinul s-ar fi executat numai dacă era primul la coadă: margine de sus.
- **Atins:** o tranzacție la limită sau mai bună, oricât de mică; măsura analizei de seară.
- **Ședințele:** zilele cu cel puțin o tranzacție pe oricare emisiune Fidelis. O ședință fără tranzacții pe
  emisiunea ta e o zi în care ordinul nu se execută.
- **Câmpurile API-ului** (măsurate): `Agres` 1 = a inițiat cumpărătorul, 2 = vânzătorul, 4 = licitația (la
  10:00:00 și după 17:45); 9 și gol, câteva, nu se socotesc. `Bid` și `Ask` sunt registrul **după**
  tranzacție.

## Ce nu acoperă

- **Ordinele altora puse și retrase în aceeași zi:** `Trades` dă numai tranzacțiile, nu registrul întreg.
  „Sigur” nu depinde de ele; „posibil” da.
- **Bid-ul de seara ca bid al dimineții:** ordinele de o zi expiră peste noapte, deci bid-ul de dimineață
  poate fi altul.
- **Ordinul tău n-ar fi mișcat piața:** un ordin în plus la bid poate schimba ce fac ceilalți.
- **Cât valorează reducerea:** prețul mai mic e câștigul, iar seara fără execuție e costul (rămâi fără titlu
  sau cumperi mai târziu, poate mai scump). Comparația cu ținerea e în studiul ordinului sub piață
  (`docs/Exercitii-teorie.md`), pe fișierele zilnice; refăcută pe execuțiile reale, nu încă.
- **Zilele edițiilor** nu sunt despărțite de restul; în studiul pe fișierele zilnice, reducerea pierdea la 10
  ani în zilele edițiilor.
- Comisionul, randamentul la limită (le dă analiza de seară) și emisiunile de dinainte de 2025 (scoase).
