# Stilul întunecat — regulile, validate pe „Portofoliu” și pe BET-NG

**Validat de autor: 24 noiembrie 2026** („e bine așa”), pe pagina „Portofoliu” (`/pozitii`); apoi culorile, pe BET-NG
(„da, rămâne cum e acum BET-NG”), și **întins pe toate paginile** („fă peste tot în stilul ăsta”). Codul:
`src/mymoneylab/pagina.py`, regulile `body.neon …` din `CSS`; `pagina()` pune clasa `neon` pe `<body>` la orice pagină
(parametrul `tema`, implicit `"neon"`).

## Paginile cu stilul

- **Toate paginile care trec prin `pagina()`**: Portofoliu, BVB (acțiunile, indicii, fișa acțiunii cu graficul tehnic),
  ETF, Fidelis (cu graficul emisiunii și sub-paginile), Ponderi, Analize, Forecast, Manualul (cu exemplul pe cifrele
  contului), Istoricul, Calculatorul, Rapoartele.
- Proba (24.11.2026): pe 23 de feluri de pagini, cu secțiunile pliate deschise, o căutare în browser a fondurilor
  deschise la culoare și a scrisului închis rămas pe fond închis; la sfârșit, nimic găsit de plasa asta. Nu acoperă:
  ferestrele care se deschid la clic (lista filtrului, calendarul, meniurile graficului) au fost văzute numai pe captură,
  câte una; contrastul dintre două culori închise care nu sunt nici fond deschis, nici scris închis.
- Culorile au trecut prin două probe pe BET-NG: întâi turcoaz și cărămiziu (ale hologramei), apoi turcoazul cu roșul
  „Portofoliului”; a rămas a doua pereche.
- Pagina de start („/”) **nu** are stilul acesta: are paleta punții din Jasmine (chihlimbariul `#F0A342`, roșul
  irisului `#C0563A`, fondul `#06080C`), cerută de autor după prima probă în albastrul stins („culoarea lor stinsă”;
  „ia mai mult din Jasmine”). Verdele și roșul neon de mai jos „nu se potrivesc deloc cu portocaliul”: holograma
folosește turcoazul `rgb(62,226,196)` la creștere și cărămiziul `rgb(232,86,62)` la scădere. Codul, `pagina_start.py`.
  Pe 25.11.2026 (autorul): sferele au ieșit, în locul lor 8 proiecții mici ca holograma din centru, a căror rază
  scrie o serie nouă (lumânările își schimbă culorile când trece ea); numele „MyMoneyLab”, în turcoazul hologramei, cu
  strălucire (era cărămiziu cu majuscule chihlimbarii: „nu se potrivește stilul”); data, jos.
  Tot pe 25.11.2026, a doua formă (autorul: „în loc de grafic e numele de ex. BVB și nu mai facem zig-zag”): în
  panoul fiecărei proiecții, numele secțiunii, în litere pline, citețe, fără relief și fără liniile de hologramă peste ele, toate opt la aceeași mărime, după cel mai lung nume („scrie-le citeț”; „p de la portofoliu pare să aibă altă mărime decât b de la bvb”), pe care raza îl rescrie în cealaltă culoare (turcoaz, apoi
  chihlimbariu); două coloane drepte (13% și 87% din lățime); eticheta de sub proiecție, numai pentru cititorul de
  ecran și fără JavaScript. Numele „MyMoneyLab”, 15 px (era 22), cu data și ora sub el. Cifrele din geamurile de sus,
  7–9 px (erau 10–12, apoi 5–6; autorul: „ai exagerat […], fă-le la jumătate între ce e acum și ce era înainte”), se întind, se subțiază și grăbesc în ultimul sfert de drum până la marginea pe unde ies („trase
  într-o gaură neagră”). Probat cu capturi la 1400×900 și 1280×720 pe serverul autorului; nu acoperă mișcarea, văzută
  numai în cadre oprite.

## Ce rămâne neatins

- **Exportul PDF rămâne deschis la culoare** (autorul: „dacă exportăm așa închis nu se vede nimic”). PDF-ul se face din
  HTML fără clasa `neon`; Excel-ul nu are culori de pagină.
- **Graficul tehnic salvat ca imagine** („Captură”) își păstrează culorile deschise (`CSS_SVG` din `grafic_tehnic.py`);
  pe pagină, desenul ia culorile întunecate din `body.neon .gt …`.
- **Cuvintele „verde” și „roșu” din note rămân**: același text intră și în PDF, unde culorile sunt verdele și roșul
  deschise.

## Culorile

| Ce | Culoarea | De ce |
|---|---|---|
| fondul | `#070b10`, cu o pată albăstruie sus-stânga (`radial-gradient`) | întunecat, nu negru plat |
| panourile (casete, tabel) | `#0e151d`; rândurile pare `#0b1219`; la mouse `#16222f` | |
| textul | `#d6e2ee`; textul stins (explicații, etichete) `#7f93a8` | |
| „verdele” (câștig, peste prag) | turcoazul `rgb(62,226,196)`, strălucire mică (`text-shadow` 4 px, 45%) | al hologramei de pe pagina de start; verdele neon `#39ff88` a ieșit (autorul, după proba pe BET-NG) |
| roșul (pierdere, sub prag) | `#ff3b6b`, aceeași strălucire | ales de autor dintre 8 variante; cel din Iris (`#c0563a`) „nu arată bine aici” |
| albastrul deschis (chenare, butoane, legături) | `#5ab8cc`, **stins** | `#3de8ff` era „prea săritor în ochi” |
| simbolurile (legăturile din tabel) | `#86c3d1`, grosime 500 | mai stinse decât restul albastrului |
| capul tabelului | fond `#0a1219`, text `#9fc4e6` | |
| cifra din căsuțele de completat | `#bff5d8` pe `#0b1a22` | „o culoare frumoasă” |

## Grosimile

- **Cifrele colorate** (verde, roșu): scris normal (400), nu îngroșat: pe negru, cu strălucirea, ieșeau „prea groase”.
- Cifrele din casetele de sus și rândul TOTAL: 600 (semi-îngroșat), nu 700.
- **Liniile din tabel**: 1,5 px, albastrul stins la 40% („nu prea le văd” la 1 px și 22%); **pe toate tabelele**, ca pe
  BET-NG (autorul, 25.11.2026: „liniile din interiorul tabelului trebuie să fie peste tot cum am decis la BET-NG”),
  din regulile generale `body.neon td` și `th` (capul, 1 px la 30%; marginea tabelului, 1 px la 45%); tabelul puterii
  din graficul tehnic, din linii numai orizontale, grilă ca acolo. Proba (25.11.2026): pe 27 de pagini, cu secțiunile
  deschise, fiecare celulă are linia celulelor din tabelul BET-NG (stilul, grosimea și culoarea calculate de browser);
  nu acoperă capul tabelului și liniile din stânga și dreapta celulelor, nici ferestrele care se deschid la clic.
- **Capul tabelului**: încadrat cu 1,5 px de albastru stins, sus, jos și pe margini; la fel deasupra lui TOTAL
  (3 px era prea gros: „fă-le la jumătate”).

## Chenarele și butoanele

- **Casetele de sus** (CASH, INVESTIT, P/L CONT…): chenar albastru stins, 1 px, cu strălucire mică. Chenarul e al
  casetelor, **nu** al legăturilor din bara de sus: bara rămâne cu sublinierea paginii active.
- **Butoanele** (Actualizează API, Excel, PDF…): transparente, text și chenar albastru stins; la mouse, fond albastru
  la 12% și strălucire.
- **Căsuțele de completat** (ținta): fond închis, chenar albastru stins, la clic chenarul aprins; `autocomplete="off"`
  și regula `:-webkit-autofill`, altfel browserul le face albe când propune valori vechi.
- Culoarea scrisă direct în element (`style="color:…"`, P/L CONT) se suprascrie cu `!important` pe culoarea neon.

## Tabelul

- **Titlurile coloanelor**, centrate pe înălțime (`vertical-align: middle`), și cu butoanele de filtrare sub ele.
- **Filtrul ca la BET-NG** (`FILTRU_JS`): ▾ pe simbol (cu felurile „Acțiuni”, „ETF-uri”, „Fidelis” în listă), ⇅ pe
  coloanele cu cifre comparabile între rânduri; nu pe prețuri și nu pe căsuțele de completat. Rândul TOTAL stă în
  `<tfoot>`: nu se filtrează și nu se mută la ordonare (și rămâne pe toate rândurile).
- Lista filtrului: fond `#121c27`, chenar albastru stins.
- O cifră din altă zi decât azi (AZI %), gri: `opacity: .45`.

## Ce nu acoperă

Graficele (fișa acțiunii, Fidelis) au culori scrise în desen (`grafic.py`, `grafic_tehnic.py`); pe pagină le întorc
regulile `body.neon svg.grafic …` și `body.neon .gt …`. O culoare nouă pusă în desen trebuie întoarsă și acolo: proba pe
fonduri și pe scris prinde un text închis, dar nu o linie închisă pe fond închis.
