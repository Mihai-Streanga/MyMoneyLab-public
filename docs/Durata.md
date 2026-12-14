# MyMoneyLab — durata și efectul unei ediții noi (zona 4)

*Pentru tine: cât scade prețul titlurilor pe care le ai când statul scoate o ediție nouă cu dobândă mai
mare, și dacă se poate ști dinainte. Rescris pe înțeles pe 9.11.2026: întâi ce înseamnă, în cuvinte
obișnuite, iar termenul tehnic în paranteză; cifrele și tabelele sunt neschimbate, iar recalculul de control
e în anexa A.*

*Măsurată pe 2 noiembrie 2026, pe istoricul lipit (`istoric_lipit.py`): emisiunile din 2025 încoace, în lei,
piața REGT, 29.04 – 2.11.2026. Codul: `src/mymoneylab/durata.py`; rularea, cu `src/` pe cale:
`py -m mymoneylab.durata` (fiecare ediție, cu fiecare emisiune), `py -m mymoneylab.durata SIMBOL` (numai
emisiunea). Testul: `tests/test_durata.py`.*

Calculul e mecanic. **Cât de bine prezice judecă autorul**; nimic de aici nu e verdict.

## Pe scurt

- **De ce scade prețul:** dacă statul dă acum o dobândă mai mare pe titlurile noi, nimeni nu mai plătește
  cât înainte pe un titlu vechi cu dobândă mai mică; prețul lui coboară până când câștigul pe an se
  apropie de cel nou.
- **Cât scade ține de durată:** cu cât mai mulți ani are titlul până la scadență, cu atât scade mai mult.
  Cifra care spune asta e durata modificată (Dm): la o dobândă mai mare cu 1 punct, prețul scade cu
  aproximativ Dm procente. La R3606A, în septembrie 2026, Dm era 6,61: ediția din octombrie, cu
  +0,25 puncte, dădea o scădere estimată de 1,65%; observat, −1,82 lei la începutul subscrierii.
- **Pe cele 5 ediții din iunie până în octombrie 2026, numai octombrie a urcat vizibil dobânda** (+0,25 …
  +0,30 puncte). Acolo socoteala a nimerit sensul în 60 din 65 de emisiuni, iar scăderea a crescut cu anii
  rămași, cum spune formula: −0,40 / −0,81 / −1,70 lei estimat, față de −0,51 / −1,25 / −1,48 observat.
  Până la sfârșitul subscrierii, prețurile au revenit cea mai mare parte din drum.
- **La celelalte patru ediții** dobânda s-a mișcat cu cel mult 0,10 puncte, iar efectul e cât mișcarea
  întâmplătoare a unei zile.
- **Al doilea fel de a socoti saltul** (dobânda nouă față de câștigul pe an al titlurilor de pe piață,
  Δ y) nu se potrivește cu ce s-a văzut: cere creșteri de 1–3 lei care nu apar.
- **În zilele edițiilor nu se tranzacționează mai mult:** suma ta (~48 de titluri) a încăput în 59% din
  zile, cât și în restul; în octombrie, 52%.
- **Cât de bine prezice judeci tu** (datoria 22). Verdictul tău, 11.11.2026: **deschis până la mai multe ediții cu
  salt de dobândă vizibil** (până acum, numai octombrie); la fiecare ediție nouă cu salt se reface
  `py -m mymoneylab.durata` și verdictul se reia.

## Formulele

- **Edițiile** sunt perioadele în care statul vinde titluri noi (subscrierea), din
  `date/piata/editii_fidelis.json`. Dobânzile unei ediții sunt cupoanele emisiunilor emise în cel mult 20
  de zile după sfârșitul subscrierii, pe termenul fiecăreia, în ani întregi. Pe un termen se ia cuponul cel
  mai mic, pentru că seriile „+1 p.” (`docs/Curba.md`) nu sunt dobânda ediției. **Ediția precedentă** e
  grupul de emisiuni cu ziua emisiunii imediat dinainte.
- **Dobânda ediției la t ani:** între două termene ale ediției, pe linia dreaptă dintre ele (interpolată
  liniar); în afara lor, cea a celui mai apropiat termen (constantă).
- **Referința** e prețul de dinainte de ediție, cu care se compară: ultima zi cu tranzacții a emisiunii
  până la 10 zile înaintea subscrierii (teoria, secțiunea 4: „cu 10 zile înainte”), cel mult 7 zile mai
  veche. Prețul e cel mediu al zilei, cu banii schimbați la două zile de bursă după (decontarea T+2).
  Câștigul pe an la prețul acela (randamentul y) vine din zona 3 (`randament.py`).
- **Durata (Macaulay)** e, în ani, momentul mediu în care primești banii titlului, fiecare plată cântărită
  cu cât valorează azi: D = Σ t_k · VP_k / Σ VP_k, cu VP_k = flux_k / (1 + y)^t_k și t_k = zilele de la
  decontare / 365, pe plățile rămase (cupoanele și cei 100 de la scadență, nominalul). Σ VP_k e prețul cu
  dobândă (brut).
- **Durata modificată** spune cu câte procente se mișcă prețul la 1 punct de dobândă: Dm = D / (1 + y),
  ani compuși.
- **Saltul dobânzii, în două feluri, puse alături:**
  - **Δ ediție** = dobânda ediției la t − dobânda ediției precedente la t: cât a urcat dobânda statului
    de la o lună la alta. Ăsta e felul din SPEC (R3606A, 7,50% → 7,75%).
  - **Δ y** = dobânda ediției la t − randamentul emisiunii la referință (dobânda anunțată față de câștigul
    pe an al emisiunilor de durată apropiată, de pe piață).
- **Efectul estimat**, în lei pe titlu: −Dm × Δ / 100 × prețul brut. E socoteala de bază, pe linie dreaptă
  (aproximarea de prima ordine); nu ține cont că, la salturi mari, prețul nu se mișcă chiar proporțional
  (convexitatea).
- **Observatul** e cât s-a mișcat de fapt prețul: prețul mediu al ultimei zile cu tranzacții minus prețul de
  referință, în trei momente: până la începutul subscrierii, până la sfârșitul ei și până la 20 de zile după
  (teoria: „20 de zile după”). Fiecare zi poate fi cu cel mult 7 zile mai veche decât momentul ei. Se
  compară prețul fără dobândă (net), deci fără dobânda care curge între timp.
- **Același semn:** la câte emisiuni estimatul și observatul merg în același sens (amândouă în sus sau
  amândouă în jos), numărate fără zerouri.

**Alese de agent, nevariate:** prețul mediu (nu închiderea), referința la 10 zile, cele trei momente,
vechimea de 7 zile, interpolarea liniară. Nicio altă fereastră nu a fost încercată, deci cifrele de mai jos
nu sunt alese dintre variante.

**SPEC, zona 4:** Dm ≈6,7, scădere estimată ≈1,7%, observat ≈1,8 puncte. Aici ies Dm 6,61 și −1,65%, iar
observat −1,82 lei la începutul subscrierii (22.09 → 2.10, prețul mediu).

## Ce nu acoperă

- **Ziua anunțului nu e în date.** Fișierul edițiilor are numai subscrierea; comunicatele ministerului nu
  au fost citite. Referința la 10 zile înainte poate prinde anunțul sau nu.
- **Observatul cuprinde tot ce s-a întâmplat pe piață în acele zile, nu numai ediția.** Edițiile sunt
  lunare, deci cele 20 de zile de după una se suprapun cu cele 10 dinaintea următoarei.
- **Prețul unei zile cu câteva titluri e în mare parte întâmplare (zgomot).** Câteva rânduri sunt
  tranzacții izolate, departe de prețul obișnuit, păstrate așa cum sunt: R3007A la 112,70 pe 23.07
  (y 3,37%) și R3006A la 105,00 pe 25.08 (y 5,41%). Ele mută mult estimatul din Δ y.
- **Aprilie și mai nu au referință:** istoricul începe pe 29.04, iar referința ar fi pe 4.04, respectiv
  28.04. **Noiembrie** (6–13.11, dobânzi neschimbate, după presă) nu are încă emisiunile în `emisiuni.json`.
- **În iunie, termenul de 6 ani a fost înlocuit cu 10 ani.** Δ ediție peste 4 ani compară 10 ani cu 6
  ani ținut constant.
- **Lipsesc emisiunile al căror randament nu s-a putut socoti** în ziua de referință (datoria 18), 1–4 pe
  ediție.
- **Volumul nu e filtrat:** nu e un exercițiu, deci nu se cere cantitatea autorului. Cât acoperea volumul
  cantitatea autorului e măsurat separat, mai jos, la „Volumul în zilele edițiilor”.

## Rezultatele

**Pe ediții** (medianele pe emisiuni, în lei pe titlu; n = emisiunile cu referință). Cum se citește:
„est.” = cât ar fi trebuit să se miște prețul, după socoteală; „obs.” = cât s-a mișcat, la începutul
subscrierii, la sfârșitul ei și la 20 de zile după; „același semn” dă trei fracții, pentru aceleași trei
momente.

| Ediția | n | Δ ediție | est. din Δ ediție | Δ y | est. din Δ y | obs. început | obs. sfârșit | obs. după | același semn, Δ ediție | același semn, Δ y |
|---|---|---|---|---|---|---|---|---|---|---|
| iunie (15–22.06) | 53 | −0,05 | +0,09 | −1,01 | +1,86 | +0,02 | +0,13 | +0,05 | 28/51, 30/52, 32/50 | 30/51, 32/52, 32/50 |
| iulie (3–10.07) | 50 | −0,05 | +0,11 | −1,03 | +2,21 | −0,01 | −0,00 | +0,35 | 24/50, 24/49, 40/50 | 24/50, 24/49, 40/50 |
| august (7–14.08) | 59 | +0,00 | −0,00 | −0,81 | +1,76 | +0,42 | +0,65 | +0,30 | 4/27, 3/24, 4/28 | 51/57, 51/54, 51/58 |
| septembrie (4–11.09) | 61 | +0,00 | −0,00 | −0,55 | +1,28 | −0,10 | −0,22 | −0,98 | — (Δ = 0) | 31/61, 23/58, 9/61 |
| octombrie (2–9.10) | 67 | +0,30 | −0,54 | −0,45 | +0,92 | −0,86 | −0,31 | −0,10 | 60/65, 41/63, 39/66 | 14/65, 29/63, 32/66 |

Dobânzile edițiilor, pe termenele de bază (2, 4, 6 sau 10 ani): iunie 6,35 / 6,90 / 10 ani 7,60 (mai: 6,40 /
7,00 / 6 ani 7,50); iulie 6,30 / 6,85 / 7,55; august 6,30 / 6,90 / 7,50; septembrie, la fel; octombrie
6,60 / 7,15 / 7,75.

**Pe durate** (medianele; Dm = durata modificată mediană a grupei):

| Ediția | Grupa | n | Dm | est. din Δ ediție | est. din Δ y | obs. început | obs. sfârșit | obs. după |
|---|---|---|---|---|---|---|---|---|
| iunie | sub 2,5 ani | 28 | 1,41 | +0,07 | +1,41 | −0,01 | −0,02 | +0,02 |
| iunie | 2,5–6 ani | 25 | 3,29 | +0,33 | +3,34 | +0,11 | +0,32 | +0,12 |
| iulie | sub 2,5 ani | 25 | 1,42 | +0,07 | +1,57 | −0,02 | −0,05 | +0,16 |
| iulie | 2,5–6 ani | 25 | 3,20 | +0,16 | +3,26 | +0,00 | +0,17 | +0,99 |
| august | sub 2,5 ani | 30 | 1,39 | −0,00 | +1,30 | +0,39 | +0,36 | +0,18 |
| august | 2,5–6 ani | 27 | 3,16 | −0,12 | +2,28 | +0,51 | +1,12 | +0,55 |
| august | peste 6 | 2 | 6,78 | +0,33 | +0,69 | +1,50 | +0,71 | +0,27 |
| septembrie | sub 2,5 ani | 31 | 1,32 | −0,00 | +1,08 | −0,03 | −0,01 | −0,66 |
| septembrie | 2,5–6 ani | 27 | 3,27 | −0,00 | +1,70 | −0,08 | −0,49 | −1,41 |
| septembrie | peste 6 | 3 | 6,78 | −0,00 | −0,75 | −1,10 | −1,20 | −2,50 |
| octombrie | sub 2,5 ani | 34 | 1,29 | −0,40 | +0,85 | −0,51 | −0,04 | +0,09 |
| octombrie | 2,5–6 ani | 29 | 3,15 | −0,81 | +1,23 | −1,25 | −0,36 | −0,48 |
| octombrie | peste 6 | 4 | 6,72 | −1,70 | −1,34 | −1,48 | −0,74 | −0,17 |

**Ce se vede, fără verdict:**
- **Octombrie** e singura ediție cu un salt vizibil (+0,25 … +0,30 puncte). Estimatul din Δ ediție are
  semnul observatului la începutul subscrierii în 60 din 65 de emisiuni. Mărimea crește cu durata, cum
  cere formula: −0,40 / −0,81 / −1,70 estimat, față de −0,51 / −1,25 / −1,48 observat. Până la sfârșitul
  subscrierii și după, prețurile revin cea mai mare parte din drum.
- **Iunie, iulie, august și septembrie** au salturi de cel mult 0,10 puncte pe termenele păstrate.
  Medianele estimatului din Δ ediție pe grupe sunt sub 0,35 lei, adică cât mișcarea întâmplătoare a unei
  zile, iar sensul observatului e aproape cât al unei monede aruncate. Excepția e iunie peste 4 ani: acolo
  estimatul ajunge la +1,68 lei (R3205A), din schimbarea termenului de 6 ani cu 10 ani, iar observatul la
  5–6 ani e amestecat, între −0,71 și +0,85 la început. Septembrie a scăzut fără salt de dobândă (−0,98
  mediana la 20 de zile după), iar fereastra lui de „după” cuprinde anunțul din octombrie.
- **Δ y** e negativ aproape peste tot: câștigul pe an al emisiunilor de pe piață stă cu 0,4 … 1 punct peste
  dobânda edițiilor la aceeași durată. Estimatul din el cere creșteri de 1–3 lei care nu apar, iar în
  octombrie are semnul opus observatului în 51 din 65 de emisiuni la început.

## Volumul în zilele edițiilor (ipoteza portantă, a doua jumătate)

*Măsurat pe 3 noiembrie 2026, pe istoricul lipit până la 2.11.2026. Cererea din SPEC („Ipoteza portantă”,
prima verificare): „și dacă volumul din acele zile acoperea 48 de titluri”. Coloana „acop.” și liniile
„volumul acoperă” din `py -m mymoneylab.durata`; testul: `tests/test_durata.py`, `VolumInEditie`.*

**Întrebarea, în cuvinte:** în zilele în care iese o ediție nouă, se schimbă pe bursă destule titluri cât
să încapă suma ta?

**Formula.** Pe fiecare emisiune cu rând într-o ediție: zilele de bursă din fereastra ediției, de la începutul
subscrierii până la 20 de zile după sfârșit (aceeași fereastră ca observatul), și câte din ele au volumul
cel puțin cât cantitatea autorului în ziua aceea: ⌊5.000 / (Valoare / Volum × (1 + 0,1%))⌋, ~48–51 de titluri
(`lichiditate.cantitate`, `docs/Lichiditate.md`). O zi de bursă fără tranzacții nu acoperă. Alături, pe aceleași
emisiuni: zilele de bursă din fereastra lor de lichiditate care nu cad în fereastra niciunei ediții.

| Ediția | n | zilele ediției acoperite | sub 2,5 ani | 2,5–6 ani | peste 6 ani | în afara edițiilor |
|---|---|---|---|---|---|---|
| iunie (15–22.06) | 53 | 671/1.060 (63%) | 71% | 55% | — | 412/689 (60%) |
| iulie (3–10.07) | 50 | 671/1.000 (67%) | 76% | 59% | — | 386/650 (59%) |
| august (7–14.08) | 59 | 689/1.180 (58%) | 68% | 50% | 28% (2) | 416/719 (58%) |
| septembrie (4–11.09) | 61 | 714/1.220 (59%) | 66% | 51% | 53% (3) | 425/701 (61%) |
| octombrie (2–9.10) | 67 | 699/1.340 (52%) | 60% | 43% | 46% (4) | 425/735 (58%) |
| toate | | 3.444/5.800 (59%) | | | | 2.064/3.494 (59%) |

Emisiunile cu cel puțin o zi acoperită în fereastră, pe ediții: 53/53, 50/50, 58/59, 61/61, 64/67.

**Ce se vede, fără verdict:**
- În zilele edițiilor, volumul a acoperit ~48 de titluri în 59% din zilele-emisiune, cât în restul zilelor
  (59%). Edițiile nu aduc mai mult volum la suma autorului, pe medie.
- Octombrie, singura ediție cu saltul vizibil, are cea mai mică acoperire: 52% (2,5–6 ani: 43%), sub cele
  58% din afara edițiilor. Emisiunile cu efectul cel mai mare (durata lungă) sunt și cele cu cele mai puține
  tranzacții.
- Acoperirea scade cu durata în fiecare ediție: sub 2,5 ani 60–76%, la 2,5–6 ani 43–59%.

**Ce nu acoperă:**
- **„În afara edițiilor” e puțin:** ferestrele de ~4 săptămâni ale edițiilor lunare acoperă aproape tot
  istoricul, deci rămân 11–13 zile de bursă pe emisiune. Comparația e slabă.
- **Volumul zilei nu e cât stătea în registru la un preț** (`docs/Lichiditate.md`); registrul de ordine e
  descărcat abia din 2.11 (ideea 2 din tablou).
- **Acoperirea nu spune la ce preț:** o zi acoperită poate fi una în care prețul nu era cel mișcat de
  ediție. Execuția la prețul momentului e treaba exercițiilor.

---

# Anexa A

## Recalculul independent

R3606A, pe 22.09.2026, la prețul mediu 99,8833, cu decontarea pe 24.09: refăcut separat, în float, din
plățile titlului (fluxuri), fără codul proiectului (dobânda 7,6 × 91 / 365, randamentul prin bisecție,
durata din definiție). Rezultat: prețul brut 101,7781, y 7,6032%, D 7,1077, Dm 6,6055, efectul estimat
−1,6807 lei (−1,6514%). Codul dă aceleași cifre la a patra zecimală. R3006A, în aceeași zi, la 99,00:
Dm 3,1534 în amândouă.
