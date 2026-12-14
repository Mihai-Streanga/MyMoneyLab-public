# Randamentul total al acțiunilor

> **Parțial istoric** (B63, auditul v2): `bet_direct` și `proba_bet_tr` au ieșit din aplicație pe 18.11.2026 (`0e29222f`, relansarea, etapa B). Codul lor e în git, la commitul de dinaintea scoaterii; restul documentului descrie codul de azi.

*Pasul 2 al planului v2, punctul 1 (un document de lucru privat). Început pe 12.11.2026.*

**Ce înseamnă, în cuvinte obișnuite.** Cât câștigi ținând o acțiune nu e numai cât a urcat prețul: primești și
dividende, iar unele companii (TLV) dau și acțiuni gratuite. „Randamentul total” pune la un loc toate trei, ca și cum
dividendul ar fi cumpărat imediat încă puțin din aceeași acțiune. Fără el, o acțiune care plătește dividende mari ar
părea mai slabă decât e, iar o predicție ar fi judecată pe o cifră greșită.

Seria există deja (`dividende_bvb.ajusteaza`): prețul ajustat din API (care cuprinde split-urile și acțiunile
gratuite, dar nu dividendele), înmulțit în fiecare zi ex cu (1 + dividendul net / închiderea din ziua dinainte).
Ce lipsește e **proba** că iese corect, pe o cifră publicată de altcineva: indicele BET-TR al BVB, care face același
lucru pe cele 20 de acțiuni ale BET-ului.

## Planul măsurătorii (comis înaintea rulării, 12.11.2026)

### A. BET-TR refăcut din componente

**Întrebarea.** Dacă iau cele 20 de acțiuni ale BET-ului cu ponderile oficiale și le urmăresc cu seriile noastre, ies
aceleași cifre ca indicii publicați de BVB? Întâi BET (numai prețurile), ca să se vadă dacă metoda și prețurile sunt
bune; apoi BET-TR (cu dividendele brute reinvestite), ca să se vadă dacă dividendele sunt bune. Diferența dintre cele
două erori e eroarea dividendelor.

**Datele, toate pe disc:** `bet-ajustari.json` (13 ajustări, 4.02.2025–11.09.2026: pe fiecare companie numărul de
acțiuni N, prețul de referință, factorii FF, FR, FC și ponderea în procente); `bet-indici.json` (BET și BET-TR zi cu
zi, din buletinele lunare, până la 30.09.2026); `date/piata/bvb/actiuni/` (închiderea neajustată și cea ajustată);
`dividende.json`.

**Metoda.**
1. *Gardianul citirii:* pe fiecare ajustare, ponderea refăcută = N × FF × FR × FC × prețul de referință, împărțit la
   suma pe cele 20, față de ponderea din tabel. Tabelul are 2 zecimale, deci abaterea ar trebui să fie sub 0,01
   puncte; peste, se arată și se caută cauza înaintea restului.
2. *Segmentele:* de la ziua „din” a fiecărei ajustări până în ziua de bursă dinaintea următoarei; ultimul, până la
   30.09.2026. Ponderea de pornire a fiecărei companii = N × FF × FR × FC × închiderea ei neajustată din ultima zi de
   bursă dinainte de „din”, împărțit la suma pe cele 20.
3. *Pe segment, coșul ținut neschimbat:* indicele_t / indicele_pornire = Σ pondere_i × S_i(t) / S_i(ziua dinainte de
   „din”), unde S_i e:
   - pentru BET: închiderea ajustată din API (cuprinde acțiunile gratuite și split-urile, nu dividendele);
   - pentru BET-TR: aceeași, cu dividendele **brute** reinvestite în acțiunea care le-a plătit (`ajusteaza` cu
     impozitul 0 și comisionul 0). BVB ține dividendul în acțiunea care l-a plătit până la ajustarea trimestrială
     (`bet_direct.py`, gardianul `PRAG_SCADERE`), deci aceeași formă.
   Segmentele se leagă unul de altul; indicele refăcut pornește de la valoarea publicată din ziua dinaintea primei
   ajustări (3.02.2025).
4. *Ce se măsoară:*
   - pe fiecare segment, câștigul refăcut față de cel publicat, la BET și la BET-TR, diferența în puncte procentuale;
   - pe tot intervalul, la fel;
   - zi cu zi, diferența dintre câștigul zilei refăcut și cel publicat; cele mai mari 10, cu ziua;
   - **plată cu plată**: în ziua ex a fiecărei componente, partea dividendului în ziua aceea (câștigul BET-TR minus
     câștigul BET), refăcută față de publicată. O plată e „potrivită” dacă diferența e sub 0,01 puncte procentuale sau
     sub 10% din partea ei publicată.
5. *Pragurile, fixate acum:*
   - **metoda și prețurile trec** dacă BET refăcut se abate de cel publicat cu cel mult 0,1 puncte pe fiecare segment
     și cu cel mult 0,3 puncte pe tot intervalul;
   - **dividendele trec** dacă eroarea BET-TR minus eroarea BET e de cel mult 0,1 puncte pe tot intervalul și fiecare
     plată e potrivită.
   Ce iese peste prag se arată cu ziua, iar cauza se caută. Pragurile nu se mută după rulare; o cauză găsită se
   scrie ca atare, nu ca trecere.

**Un loc de urmărit, știut dinainte.** La acțiunile gratuite TLV (iulie 2025 și iulie 2026), BVB nu schimbă numărul de
acțiuni în ziua lor, ci abia la ajustarea trimestrială următoare (septembrie): 916.879.846 → 1.090.322.225, raportul
1,18917, exact saltul factorului din prețul ajustat al API-ului pe 17.07.2025. Între timp ține ponderea printr-o
„ajustare operațională” (2025-07-16, 2026-07-15). Dacă diferențele zilnice se strâng în zilele acelea, se compară cu
factorii FC ai ajustării operaționale; nu se schimbă metoda ca să treacă.

### B. Acțiunile gratuite (notița autorului, 12.11.2026: TLV le dă odată cu dividendele)

Pe fiecare, ce face acțiunilor gratuite partea respectivă a aplicației:

1. **Prețul ajustat din API:** saltul factorului (închiderea ajustată / cea neajustată) în ziua ex a acțiunilor
   gratuite, față de raportul numărului de acțiuni de dinainte și de după, din `bet-ajustari.json` și din
   `numar-actiuni.json`. Potrivit dacă diferă cu cel mult 0,01%. Pe TLV toate cele 10 din 2017–2026, pe celelalte
   componente BET cu salturi cât se poate compara.
2. **Randamentul total:** dacă factorul e raportul acțiunilor, acțiunile gratuite intră în randament prin prețul
   ajustat, fără nimic adăugat. Rămâne de numărat: câte plăți de dividend au data ex în aceeași zi cu un salt al
   factorului (acolo câștigul dividendului se socotește pe închiderea dinainte, adică pe acțiunea veche; corect numai
   dacă dividendul e pe acțiunea veche).
3. **Numărul de acțiuni:** `numar_actiuni` corectează deja întârzierea buletinului (`corectii`); se arată câte
   corecții sunt acțiuni gratuite TLV. În portofoliu cantitatea vine din API; se notează, fără date personale, ce
   înseamnă pentru cost.
4. **Costul fiscal mediu pe simbol:** din textul Codului fiscal (citit, cu articolul): ce valoare fiscală au acțiunile
   primite gratuit și dacă primirea lor se impozitează (definiția dividendului). Consecința, socotită pe un exemplu
   sintetic: costul total rămâne, numărul crește, deci costul mediu pe acțiune scade, iar impozitul pe câștig la
   vânzare se ia pe diferența față de costul mediu nou.

### Ce nu acoperă proba

- Anii 2016–2024: ponderile oficiale publicate încep la 4.02.2025; înainte, seria se verifică numai prin TVBETETF
  (`bet_direct`), nu prin indice.
- Acțiunile din afara BET-ului: dividendele lor vin din aceeași sursă, dar proba nu le atinge.
- Dividendele nete (impozitul, comisionul): proba e pe brut; netul îl verifică `bet_direct.proba_trn` pe BET-TRN.
- Returnările de capital (FP) nu sunt dividende și nu sunt în tabelul BVB.

## Rezultatul (12.11.2026, `py -m mymoneylab.proba_bet_tr`)

**Pe scurt.** Proba a găsit două lucruri pe care planul nu le știa: o greșeală în seria noastră (fiecare dividend era
socotit puțin mai mic decât e, iar distribuția mare FP din 2023 apărea ca pierdere) și ziua de la care lucrează o
ajustare BET. Amândouă sunt corectate. După corectare, **sumele și datele dividendelor sunt bune**: 33 de zile cu
plăți din 33 se potrivesc, iar pe 20 de luni BET-TR refăcut pe forma BVB se abate cu 0,002 puncte. **Prețurile și
metoda trec pe 12 segmente din 13**; pe unul (septembrie 2026) BET refăcut se abate cu 0,118 puncte, peste pragul de
0,1, din cauze negăsite. Pragurile au rămas cele din plan; verdictul de mai jos e față de ele.

### Rularea după plan, neschimbată

Gardianul ponderilor: **0 abateri** peste 0,01 puncte din 260 de rânduri (13 ajustări × 20). Apoi, cu baza în ziua
dinainte de „din” și formula de atunci a seriei:

| Ce | Rezultat | Pragul | Verdict |
|---|---|---|---|
| BET, tot intervalul (4.02.2025–30.09.2026) | +83,273% publicat, +83,045% refăcut: 0,227 puncte | ≤ 0,3 | trece |
| BET, cel mai abătut segment | 0,281 puncte (6.04–11.06.2026) | ≤ 0,1 pe fiecare | **nu trece** (4 segmente peste) |
| eroarea dividendelor | 1,228 puncte | ≤ 0,1 | **nu trece** |
| plăți potrivite | 30 de zile din 33 | toate | **nu trece** |

### Ce a arătat, și ce s-a corectat

1. **Ziua „din” e ziua bazei, nu prima zi cu ponderile noi.** Prețul de referință din tabel este închiderea din ziua
   „din” la 20 de titluri din 20, pe toate cele 7 ajustări periodice; la cele 6 operaționale, la 19 din 20, iar al
   20-lea e titlul ajustat, la închiderea împărțită la factor (DIGI, 6.04.2026: 144,40 / 2,912152 = 49,60). Cu ziua
   dinainte, potrivirile sunt 0–5 din 20. Deci BVB pune ponderile noi la închiderea zilei „din”, iar ele lucrează din
   ziua următoare. Planul presupusese greșit; `proba_bet_tr.reface` are acum `conventia="din"`, iar cea din plan
   rămâne, ca `"inainte"`.
2. **Seria noastră subnumăra fiecare dividend.** `dividende_bvb.ajusteaza` înmulțea prețul din ziua ex cu
   (1 + dividendul / prețul din ziua *dinainte*). În ziua ex însă acțiunea a scăzut deja, deci valoarea ieșea „prețul ex
   + dividendul × prețul ex / prețul dinainte”, nu „prețul ex + dividendul”. Lipsa e cât a scăzut acțiunea în ziua ex:
   ~5% din dividend la SNP pe 14.05.2026. Corect: dividendul se împarte la prețul din ziua ex (reinvestit la închiderea
   ei); dacă tot atunci vin acțiuni gratuite, la prețul ex înmulțit cu acțiunile noi pe una veche. Testele:
   `test_dividende_bvb.Ajustare`.
   **Cât schimbă:** pe 62 de titluri cu dividende și cel puțin 500 de zile de istoric, randamentul total pe an crește
   cu o mediană de 0,18 puncte; cel mai mult la FP, **+12,5 puncte pe an** (8,65% → 21,13%, 10 ani), fiindcă
   distribuția de 1,7225 lei din 7.09.2023 era cât cea mai mare parte din preț: cu formula veche, ziua aceea ieșea o
   pierdere de peste jumătate. Apoi SNN +1,1, PTR +1,0, COTE +0,9, ALU +0,9, SNG +0,8, BRD +0,6, SNP +0,6 puncte pe an.
3. **BVB reinvestește la un preț teoretic.** După 1 și 2, la plățile mari dividendul refăcut stă încă cu 1–3% sub cel
   publicat. Se potrivește exact dacă dividendul se reinvestește la „prețul ex teoretic” (închiderea dinainte minus
   dividendul): SNP + BRD pe 12.05.2025 și SNP pe 14.05.2026 dau raportul 1,0000. Aceasta e forma indicelui, nu
   valoarea unui investitor. Seria aplicației rămâne pe valoarea reală (prețul ex + dividendul); forma BVB e în
   `ajusteaza(..., la="teoretic")`, folosită numai aici, ca proba să verifice datele dividendelor separat de felul
   reinvestirii.

### Rularea cu ziua bazei corectă și seria corectată

| Ce | Seria aplicației (reinvestit la prețul ex) | Forma BVB (preț ex teoretic) | Pragul |
|---|---|---|---|
| BET, tot intervalul | 0,288 puncte (+83,279% / +83,567%) | la fel | ≤ 0,3: trece |
| BET, segmente | 12 din 13 sub 0,05; **2026-09-11 – 30.09: 0,118** | la fel | ≤ 0,1: **nu trece pe unul** |
| BET-TR, tot intervalul | 0,065 puncte (+100,587% / +100,521%) | 0,286 | — |
| eroarea dividendelor | **0,353 puncte** | **0,002 puncte** | ≤ 0,1 |
| plăți potrivite | 33 de zile din 33 | 33 din 33 | toate |

Ce se citește de aici:
- **Datele dividendelor trec** (forma BVB: 0,002 puncte, 33 din 33 de zile, 39 de plăți): sumele și datele ex din
  `dividende.json` sunt cele folosite de BVB, pe 2025–2026.
- **Seria aplicației față de BET-TR** rămâne cu 0,35 puncte sub, pe 20 de luni: e diferența dintre cele două feluri de
  reinvestire (BVB pune dividendul la un preț puțin mai mic decât cel real), nu o eroare de date. Pe forma planului,
  pragul de 0,1 nu e atins; e scris ca atare.
- **Septembrie 2026, neexplicat:** abaterea vine numai din 14–18.09.2026 (pe zi: −0,014, +0,023, −0,023, −0,056,
  −0,056 puncte), apoi e 0,000 pe fiecare zi până la 30.09, deci o treaptă, nu o deriva. Căutat și negăsit: niciun
  salt al factorului de ajustare din API pe componente (nici sub 1%: numai zgomot de rotunjire, sub 0,01%), niciun rând
  lipsă în istoric. Rămâne deschis; o cale de verificare: valorile zilnice BET de pe bvb.ro pentru zilele acelea,
  față de buletinul lunar. **Încercat 16.11.2026, fără rezultat:** (1) pagina BET, tabul „Valori inchidere” (`lb3`,
  tabelul `gvCV`): o cerere simplă dă numai ultimele 30 de zile (15.10–13.11.2026); nici butonul „<” (`lbleft`), nici
  data din calendar (`__doPostBack('txtDateI')`, cu 30.09 și 10.09) nu mută perioada. (2) Serviciul graficului
  (`https://wapi.bvb.ro/api`, UDF): `symbols?symbol=BET` răspunde (indice, rezoluțiile 1…60, D, 1W, 1M), dar
  `history` dă 404 cu `resolution=1D`, `resolution=D` și cu parametrii din codul paginii (`rs=D&ajust=0`). Oprit
  după a treia; următoarea cale ar fi alt mecanism (cererea exactă a graficului, prinsă din browser), nu o nouă
  formulare a aceleiași cereri.
- Al doilea segment cu abatere vizibilă: 12–24.06.2026, 0,048 puncte (sub prag).

### B. Acțiunile gratuite

**1. Prețul ajustat din API față de numărul de acțiuni** (salturile factorului peste 1%, pe toate componentele BET din
2025–2026; „potrivit” sub 0,01%):

| TLV, ziua saltului | Factorul API | Buletinul lunar | Ajustarea BET |
|---|---|---|---|
| 3.08.2017 | 1,19190 | 1,19072 (−0,10%) | — |
| 2.08.2018, 1.08.2019, 14.10.2020, 12.07.2022 | 1,10849 / 1,08324 / 1,1 / 1,12122 | potrivit | — |
| 9.09.2021 | 1,09910 | 1,1 (+0,08%) | — |
| 18.08.2022 (consolidare 10:1) | 0,1 | potrivit | — |
| 20.07.2023 | 1,14757 → **1,12859, corectat** | 1,12859 (potrivit după corecție) | — |
| 18.07.2024 | 1,14757 | 1,14803 (+0,04%) | — |
| 17.07.2025, 16.07.2026 | 1,18917 / 1,14424 | potrivit | potrivit (9.2025, 9.2026) |

- **TLV 2023, corectat (datoria 28, 16.11.2026):** API-ul dădea același factor ca în 2024 (1,14757); buletinul,
  707.658.233 → 798.658.233 de acțiuni (+91.000.000), adică 1,12859. **Documentul emitentului dă dreptate buletinului:**
  raportul curent TLV din 24.07.2023 (bvb.ro, `TLV_20230724073112`): „au fost finalizate operatiunile de majorare a
  capitalului social cu suma de 910.000.000 lei”, „Capital soc. subscris si varsat: 7.986.582.330 lei”, la 10 lei pe
  acțiune. Corecția se face la citire (`istoric_actiuni.CORECTII`, `corecteaza`): prețurile ajustate TLV de dinainte de
  20.07.2023 se înmulțesc cu 1,14757 / 1,12859 (+1,68%), deci câștigurile TLV socotite peste ziua aceea scad cu ~1,7%.
  Gardianul: corecția se aplică numai cât API-ul dă încă 1,14757; dacă îl repară, nimic; alt salt oprește citirea.
  Proba: `py -m mymoneylab.proba_bet_tr`, partea B, „TLV 2023-07-20: factor 1.12859; buletin 1.12859 (potrivit)”;
  proba BET pe 2025–2026 nu se schimbă (TLV 2023 e înaintea ei). Cifrele v2 calculate înainte de corecție intră la
  refacerea din datoria 29.
- Celelalte componente: potrivite la AQ, M, ONE (consolidarea din 2025), SNG, TGN, TTS, WINE; DIGI 2026 diferă cu
  +0,03% (buletinul și ajustarea BET dau amândouă 2,91215, API-ul 2,91129); ONE 2024, SNP 2022, TRP 2017 diferă cu
  1,8–9,8%, unde buletinul prinde și alte schimbări de capital sau întârzie (SNP 7–10.2022, deja în `numar_actiuni`).
- În 2025 și 2026, BVB nu schimbă numărul TLV în ziua acțiunilor gratuite, ci la ajustarea din septembrie; între
  timp îl ține printr-o ajustare operațională (16.07.2025, 15.07.2026). Proba BET trece prin ambele fără abatere
  (segmentele 16.07–12.09.2025 și 15.07–11.09.2026: 0,001 și 0,004 puncte).

**2. Randamentul total:** acțiunile gratuite intră prin factorul API, fără nimic adăugat; corect acolo unde factorul e
raportul real (vezi 1). Notița autorului, „TLV dă acțiuni gratuite odată cu dividendele”: aceeași adunare generală,
dar alte zile ex: dividendul în iunie (13.06.2025, 15.06.2026), acțiunile gratuite în iulie. **Aceeași zi ex numai o
dată, pe toate componentele BET: TLV, 3.08.2017** (dividendul 0,060065 și acțiunile gratuite 1,1919). Formula
corectată ia dividendul pe acțiunea veche și prețul ex înmulțit cu acțiunile noi pe una veche
(`test_split_in_aceeasi_zi`).

**3. Numărul de acțiuni:** la TLV buletinul a prins acțiunile gratuite chiar în luna lor, în toți anii; nicio corecție
TLV în `numar-actiuni.json` (corecțiile sunt M, SNP, ONE, OIL). În portofoliu cantitatea vine din API, deci crește
singură când acțiunile gratuite intră în cont.

**4. Costul fiscal mediu pe simbol.** Din Codul fiscal (textul consolidat cu normele, pagina ANAF
`static.anaf.ro/static/10/Anaf/legislatie/Cod_fiscal_norme_2023.htm`, citită 12.11.2026):
- **Primirea nu se impozitează.** Art. 7 pct. 11 lit. a): nu e dividend „o distribuire de titluri de participare noi
  sau majorarea valorii nominale a titlurilor de participare existente, ca urmare a unei operațiuni de majorare a
  capitalului social, potrivit legii”. Art. 93 alin. (2) lit. f): nu generează venit impozabil „distribuirea de titluri
  de participare noi […] înregistrate ca urmare a încorporării rezervelor, beneficiilor sau primelor de emisiune”.
- **Costul:** art. 97 alin. (8^2): „valoarea fiscală se determină prin aplicarea metodei preţului mediu ponderat,
  cuprinzând şi costurile aferente transferului/operaţiunii, pe fiecare simbol”. Pentru acțiunile din încorporarea
  rezervelor, legea și normele **nu dau o valoare fiscală anume** (o dau numai pentru privatizarea în masă: valoarea
  nominală; pentru stock options gratuite și donații: zero; art. 94 și normele lui). **Concluzia agentului, nu text de
  lege:** acțiunile gratuite intră în media ponderată fără cost, deci costul total rămâne, numărul crește, iar costul
  mediu scade. Exemplu sintetic: 100 de acțiuni TLV cumpărate cu 3.000 de lei cu tot cu comisioane (30 de lei pe
  acțiune), plus acțiunile gratuite din 2025 (raportul 1,18917: 18 noi, rotunjit în jos): 3.000 / 118 = 25,42 lei pe
  acțiune. La o vânzare cu 32 de lei, câștigul impozabil e 32 − 25,42 = 6,58 lei pe acțiune, nu 32 − 30 = 2. Dovada la
  ban: costul mediu din platformă (`avgPrice`) după o zi de acțiuni gratuite, și nota de vânzare.
- **Ce se schimbă în aplicație:** nimic încă; costul mediu pe simbol, cu acțiunile gratuite la cost zero, intră la
  netul fiscal (pasul 2, punctul 3).

### Ce rămâne deschis

- Abaterea BET din 14–18.09.2026 (0,118 puncte pe segment, peste prag).
- Rezultatele calculate cu formula veche a dividendelor (până la acest commit), în modulele care folosesc seria:
  `tinta_actiuni`, `bet`, `bet_direct`, `partea_sigura`, `dividende_inflatie` și exercițiile pe acțiuni (dividende,
  momentum, nucleu, valoare); cifrele lor scrise în `docs/Strategii-actiuni.md` și în celelalte documente v2. Cu FP, unde schimbarea e de +12,5 puncte pe an,
  regula „fără FP” din reperele coșului egal (venită tocmai din distribuția din 2023, care apărea ca pierdere) trebuie
  reluată. Nu se rescriu acum; se refac la exercițiile pasului 3–4.
