# MyMoneyLab — curba de randament Fidelis în lei (zona 7)

*Pentru tine: cât câștigi pe an la titlurile Fidelis în lei, după câți ani mai sunt până la scadență, și
care titluri ies deasupra sau dedesubtul celorlalte. Rescris pe înțeles pe 9.11.2026: întâi ce înseamnă,
în cuvinte obișnuite, iar termenul tehnic în paranteză; cifrele sunt neschimbate, iar recalculul de
control e în anexa A.*

*Măsurată pe 2 noiembrie 2026, pe istoricul lipit (`istoric_lipit.py`): toate cele 76 de emisiuni din 2025
încoace, în lei, piața REGT, 29.04 – 2.11.2026. Codul: `src/mymoneylab/curba.py`; rularea, cu `src/` pe cale:
`py -m mymoneylab.curba [AAAA-LL-ZZ]` (ziua, cu fiecare emisiune), `--zile` (curba pe fiecare zi),
`--emisiuni` (abaterea pe fiecare emisiune). Testul: `tests/test_curba.py`.*

Calculul e mecanic. **Dacă o abatere e moment sau capcană de lichiditate judecă autorul**; nimic de aici
nu e verdict.

## Pe scurt

- **Curba e o linie:** pe orizontală, anii rămași până la scadență; pe verticală, cât câștigi pe an dacă
  cumperi la prețul zilei și ții până la capăt (randamentul). Linia se trage în fiecare zi prin titlurile
  tranzacționate atunci.
- **Pe 2 noiembrie 2026 urca odată cu anii:** 6,98% la 1 an, 7,26% la 2, 7,43% la 3, 7,60% la 5, 7,74%
  la 9,5 ani.
- **Abaterea e cât stă un titlu deasupra sau dedesubtul liniei.** Deasupra înseamnă că aduce mai mult
  decât ar fi obișnuit pentru anii lui, adică prețul lui e mai mic („ieftin”). Se dă și în lei pe titlu,
  ca să se poată pune lângă costul unui drum dus-întors, ~0,4 lei.
- **Ce s-a văzut:** R3002A și R3003A stau deasupra în 94% din zile; 8 din cele 9 emisiuni fără „+1 p.”
  listate din august 2026 încoace stau dedesubt; seriile „+1 p.” (dobânda cu 1 punct mai mare, la
  aceeași scadență) nu stau deasupra.
- **Diferența de ~1 punct din SPEC** (R2805A față de R2805B) apare în unele zile; la mijlocul zilelor
  (mediana), nu.
- **Ce nu spune:** dacă o abatere se întoarce (rotația pe curbă, care a încercat asta, nu trece
  verificarea: `docs/Exercitii-teorie.md`) și dacă e o ocazie sau o capcană — asta judeci tu (datoria 22).
- **Verdictul tău, 11.11.2026 (22b): abaterea de durată e capcană sau preț corect** — ceva ce piața știe
  (lichiditatea, mărimea emisiunii); R3002A și R3003A, deasupra curbei în 94% din zile, nu sunt ocazii. Curba
  rămâne informativă, nu semnal de cumpărare.
  Pe titlurile cu puține tranzacții, o parte din abatere e doar ultima tranzacție a zilei.

## Formulele

- **Punctele zilei** sunt titlurile cumpărate și vândute în ziua aceea: fiecare emisiune tranzacționată
  atunci. Un preț vechi nu intră.
- **Randamentul** e câștigul pe an la prețul ultimei tranzacții a zilei (de închidere), cu banii
  schimbați la două zile de bursă după (decontarea T+2), ca în zona 3 (`randament.py`, verificat pe
  R3202A față de broker și bvb.ro). Unde dobânda nu se poate socoti (perioada fără cupon fără data de
  referință, datoria 18), emisiunea lipsește din ziua aceea. Sunt 332 de închideri din 23 de emisiuni,
  numărate la fiecare rulare.
- **Durata** e câți ani mai sunt până la scadență: t = (scadența − decontarea) / 365 de zile.
- **Curba** e linia cea mai potrivită printre punctele zilei, de o formă anume, cunoscută în literatură
  (Nelson-Siegel, cu λ fixat). Are trei părți: un nivel pentru titlurile lungi (b0), cât de jos pornește
  linia la titlurile scurte (b1) și o cocoașă la mijloc (b2):

  y(t) = b0 + b1 · f1(t) + b2 · f2(t), unde f1 = (1 − e^(−λt)) / (λt) și f2 = f1 − e^(−λt).

  λ hotărăște unde stă cocoașa: λ = 0,0609 pe lună = 0,7308 pe an, ca la Diebold și Li (2006), deci cel
  mai sus la 30 de luni. Linia se alege astfel încât suma pătratelor depărtărilor de puncte să fie cea mai
  mică (cele mai mici pătrate), fiecare titlu cu aceeași greutate (nemponderat), pe randamente. b0 e
  nivelul lung, iar b0 + b1 e capătul scurt. Cu λ fixat, socoteala se reduce la trei ecuații obișnuite
  (potrivirea e liniară), deci are un singur răspuns exact, iar cifrele b0, b1, b2 se pot compara de la o
  zi la alta. O zi cu mai puțin de 4 emisiuni sau 3 durate diferite nu are curbă: cu trei cifre de ales,
  altfel linia trece prin toate punctele și nu rămâne nimic de măsurat.
- **Abaterea** e cât stă emisiunea deasupra liniei: randamentul emisiunii − y(t), în puncte procentuale;
  pozitivă înseamnă peste curbă. Aceeași abatere, în lei pe titlu: prețul fără dobândă (net) la care
  titlul ar câștiga cât spune curba − prețul de închidere; pozitivă înseamnă că titlul costă mai puțin
  decât l-ar pune curba („ieftin”). În lei, abaterile se compară între durate și cu costul unui
  dus-întors (~0,4 lei pe titlu, `docs/Exercitii-teorie.md`).
- **„+1 p.”** marchează emisiunea care are dobânda anuală (cuponul) cu exact 1 punct peste o altă emisiune
  cu aceeași scadență. E un semn din date. Teoria (`docs/Exercitii-teorie.md`, 5) o leagă de seriile pe
  care nu le poate cumpăra oricine la subscriere.

**Alese de agent, nevariate:** λ fixat, potrivirea nemponderată, randamentul la închidere. Nicio altă
formă de curbă nu a fost încercată, deci cifrele de mai jos nu sunt alese dintre variante.

## Ce nu acoperă

- **Prețul de închidere e o singură tranzacție, uneori de câteva titluri.** Pe emisiunile cu puține
  tranzacții (subțiri), abaterea e și întâmplarea ultimei tranzacții (zgomot). Pe toate cele 5.697 de
  abateri: în zilele cu sub ~48 de titluri schimbate (cantitatea autorului, folosită aici numai ca să
  despartă), abaterea obișnuită, fără semn (abaterea absolută mediană), e 0,155 puncte (0,35 lei); de la 48
  în sus, 0,125 puncte (0,25 lei). Lista ordinelor care așteaptă (registrul, bid și ask) ar da un preț mai
  bun decât închiderea. Descărcarea de seară o păstrează din 2.11.2026; pe zilele mai vechi nu există.
- **Curba se citește numai între cea mai scurtă și cea mai lungă durată a zilei.** Înainte de 26.06.2026
  (listarea R3606A) nu există emisiuni de 10 ani, iar `--zile` arată „—” la y(9,5).
- **Comisionul nu intră:** e același pe toate emisiunile.
- **Nu spune dacă o abatere revine.** Asta e întrebarea exercițiului rotației (secțiunea 5 din teorie).

## Rezultatele

**Curba pe zile:** 132 de zile, cu curbă 131. Pe 29.04.2026 au fost numai 2 emisiuni, cu aceeași durată.
Ziua obișnuită (mediana) are 43 de emisiuni. Cât de departe stau, în medie, punctele de linie într-o zi
(abaterea pătratică medie) e între 0,135 și 0,822 puncte, cu mediana 0,261.

**2 noiembrie 2026** (46 de emisiuni), câștigul pe an după anii rămași, y(ani):

| | y(1) | y(2) | y(3) | y(5) | y(9,5) |
|---|---|---|---|---|---|
| curba | 6,98% | 7,26% | 7,43% | 7,60% | 7,74% |

Cele mai mari abateri, în lei pe titlu (cu minus: sub curbă, adică titlul e mai scump decât l-ar pune ea):

| Emisiunea | Abaterea | Volumul zilei |
|---|---|---|
| R2810A | −1,45 lei (−0,83 p.) | 78 |
| R3001A | −1,23 lei | 15 |
| R3003A | +0,96 lei | 1.250 |
| R3005A | +0,84 lei | 50 |
| R3609A | −0,82 lei | 68 |

**Pe emisiuni, pe toate zilele lor** (`--emisiuni`): abaterea din ziua de la mijloc (mediana) și în câte
din zile emisiunea a stat peste curbă.

- **Peste curbă aproape în fiecare zi:** R3002A (+0,18 p., +0,55 lei, 94% din 130 de zile), R3003A
  (+0,15 p., +0,47 lei, 94% din 124), R3004A (81% din 113). La fel, emisiunile de 6 ani din 2025, de la
  R3106A la R3111A: +0,06 … +0,09 p., 81–88% din zile.
- **Sub curbă, la emisiunile fără „+1 p.” listate din august 2026 încoace: 8 din 9.** R2808A −0,89 p.
  (−1,49 lei; peste curbă în 10% din 29 de zile), R2809A −1,04 p. (0% din 19), R2810A −0,96 p. (0% din
  11), R3008A −0,47 p., R3009A −0,55 p., R3608A −0,10 p., R3609A −0,17 p. (0% din 26), R3610A −0,09 p.
  Excepția e R3010A: +0,07 p., dar numai pe 5 zile. Seriile „+1 p.” din aceleași ediții stau aproape de
  curbă: R2808B −0,01, R2809B −0,09, R2810B −0,01.
- **„+1 p.” nu înseamnă peste curbă:** pe cele 17 serii „+1 p.”, mediana abaterii e între −0,13
  (R2706B) și +0,12 (R2709B).

**Exemplul din SPEC** (Brokerul, data paginii necunoscută): R2805A 6,16% față de R2805B 7,18%, iar R2807A
6,01% față de R2807B 7,11%, deci diferențe de ~1 punct. Pe închiderile din zilele în care s-au
tranzacționat amândouă:

- R2805B − R2805A: mediana +0,02 puncte, pe 37 de zile, între −0,57 și +4,93; B peste A în 19 zile;
- R2807B − R2807A: mediana +0,36 puncte, pe 45 de zile, între −0,88 și +2,18; B peste A în 30 de zile.

O diferență de ~1 punct apare în unele zile. Pe mediană nu apare.

---

# Anexa A

## Recalculul independent

Pe 30.10, 14.08 și 2.11.2026, curba a fost refăcută separat, pe altă cale (în float, cu regula lui Cramer
în loc de eliminarea Gauss pe Decimal). Coeficienții coincid la a șasea zecimală (2.11: 7,890000, −1,400281,
+0,354936). Abaterea R2810A pe 2.11 a fost refăcută de mână, din plățile titlului (fluxuri): −1,45 lei pe
titlu.
