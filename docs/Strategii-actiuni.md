# MyMoneyLab — strategiile pe acțiuni și ETF-uri, explicate și măsurate (v2)

> **Parțial istoric** (B63, auditul v2): `bet_direct`, `cupoane_fidelis`, `dividende_fidelis`, `dividende_inflatie` și `partea_sigura` au ieșit din aplicație pe 18.11.2026 (`0e29222f`, relansarea, etapa B). Codul lor e în git, la commitul de dinaintea scoaterii; restul documentului descrie codul de azi.

*Scris pe 8 noiembrie 2026, pe ramura `v2`; rescris în aceeași zi, seara, într-un limbaj mai simplu (cererea
autorului): întâi ce înseamnă, în cuvinte obișnuite; termenii tehnici, formulele și căile din cod rămân, în paranteză
sau în rândurile „Pentru verificare”. Nicio strategie nu e recomandată: cifrele arată ce s-ar fi întâmplat în trecut, iar
fiecare exercițiu rămâne „exercițiu, netestat” până trece verificarea pe anii pe care nu s-a ales.*

## Refăcut pe 30.11.2026, cu dividendele socotite corect (datoria 29)

**Ce s-a schimbat.** Cifrele de mai jos, din 8–9.11.2026, au fost calculate cu formula veche a dividendelor, care
reinvestea fiecare dividend la un preț greșit și îl număra mai mic decât era (în mediană, cu 0,18 puncte pe an mai
puțin; la FP, cu 12,5 puncte; corectat pe 12.11.2026, `dividende_bvb.ajusteaza`, `docs/Randament-total.md`). Pe
30.11.2026 s-au rulat din nou programele care încă există, cu aceeași regulă de alegere și aceleași variante, nimic
căutat din nou. Pe lângă formulă, s-a schimbat puțin și fereastra datelor (ultima zi, 27.11.2026, deci perioadele
încep cu o lună mai devreme). Fondul TVBETETF nu e atins de formulă (prețul lui are dividendele în el), dar se
mișcă și el din cauza ferestrei: pe anii de verificare, +28,5% acum, față de +26,7% înainte.

**Tabelele de mai jos, din secțiunile vechi, rămân cu formula veche**: se citesc ca „vechi”. Valabile sunt cifrele
din tabelul acesta. Trei secțiuni nu se pot reface fără programele scoase la curățenie (etapa A; în istoricul git,
commitul `0e29222f`): „Cele 20 din BET ținute direct”, „Partea sigură” și „Dividendele celor 20 față de inflație”.
Prima și a doua țin cont de dividende, deci au cifrele vechi; a treia măsoară dividendul pe an, fără reinvestire.

Pe anii de verificare (perioadele de 12 luni care încep din 2022, 47 la număr), varianta aleasă pe anii vechi
(2019–2021, după regula de alegere), față de fond și de coșul celor 20, ținute:

| strategia, varianta aleasă pe anii vechi | pe pierdere | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|
| TVBETETF ținut (fondul, piața) | 2% | 62% | 49% | +28,5% | −0,3% |
| coșul celor 20, ținut | 9% | 60% | 43% | +29,2% | −6,1% |
| momentum: 5 acțiuni după câștigul din ultimele 6 luni, schimbate la 2 luni | 4% | 66% | 60% | **+36,8%** | −7,6% |
| fond plus parte activă: 30% fond + 5 acțiuni (momentum, 12 luni, la 4 luni) | 13% | 62% | 53% | +30,4% | −17,3% |
| dividende mari: 5 acțiuni, ținute tot anul | 11% | 60% | 47% | +28,3% | −7,0% |
| valoarea: 5 acțiuni după P/E, schimbate trimestrial | 23% | 51% | 43% | +22,0% | −17,7% |
| trendul pe fond: media pe 8 luni, cu Fidelis cât stă afară | 23% | 55% | 40% | +23,8% | −9,2% |

Pe toate perioadele din 11.2017 (97), ținute un an: coșul celor mai tranzacționate 5 acțiuni, **+21,9%** (înainte
+19,4%), peste 20% în 53% din perioade (înainte 47%); fără FP, +24,1%; fondul, +16,6%, neschimbat.

**Ce s-a schimbat în concluzii:**
- **Momentum s-a schimbat.** Cu dividendele corecte, pe anii vechi se alege altă variantă: chiar cea despre care
  secțiunea veche spunea că „arată cel mai bine pe anii noi, dar n-a fost aleasă”. Pe anii de verificare a câștigat
  de obicei +36,8% față de +28,5% la fond și a trecut de 30% mai des (60% față de 49%). În schimb, a pierdut mai des
  (4% față de 2%) și a avut cel mai rău an mai adânc (−7,6% față de −0,3%). Are ~6 schimbări pe an, cu costurile
  lor deja scăzute. Rezervele rămân: 30 de variante pe ~3 ani vechi lasă loc norocului; anii 2022–2026 au fost buni
  pentru aproape orice; acțiunile dispărute lipsesc. Fraza „nicio strategie n-a bătut clar fondul” nu mai e adevărată
  la momentum în forma ei veche: e peste fond la câștig și mai rea la pierderi.
- **Redeschis numai înainte** (autorul, 4.12.2026, „a”): varianta aceasta se scrie lunar în jurnal și se judecă după 24
  de cohorte încheiate (`docs/Jurnal-forecast.md`, „Planul S6”; `py -m mymoneylab.jurnal_momentum`). Până atunci,
  nicio cumpărare după ea.
- **Restul, neschimbat:** fondul plus parte activă și dividendele mari ies lângă fond, cu ani răi mai adânci;
  valoarea și trendul, sub fond.
- **Coșul celor 5 bate fondul mai clar** decât arăta secțiunea veche.

*(Pentru verificare: `PYTHONPATH=src py -m mymoneylab.«program»`, pentru `tinta_actiuni`, `exercitiu_momentum_actiuni`
(~4 minute), `exercitiu_nucleu_actiuni`, `exercitiu_dividende_actiuni`, `exercitiu_valoare_actiuni`,
`exercitiu_trend_actiuni`; pe fiecare, secțiunea „Judecata”.)*

## Pe scurt: ce am aflat până acum

- **Ținta ta: cel puțin 20% câștig pe an, după toate costurile; dezirabil 30%** (din 9.11.2026; înainte, 20–50%). Fondul care urmărește bursa (TVBETETF) a adus de obicei
  ~17% pe an (mediana pe 10 ani, +16,6%) și a trecut de 20% în aproximativ 4 ani din 10.
- **Dividendele contează mult.** Cu ele incluse, câștigul tipic al acțiunilor ținute un an crește cu câteva procente;
  cele mai tranzacționate 5 acțiuni, cumpărate în părți egale și ținute un an, au adus ceva mai mult decât fondul
  (+19,4% față de +16,6%).
- *(Vechi, cu formula veche a dividendelor: la momentum, nu mai e adevărat; secțiunea „Refăcut pe 30.11.2026”.)*
  **Nicio strategie activă încercată n-a bătut clar „cumpăr și țin piața”** pe anii de verificare (2022–2026):
  urmărirea trendului, „câștigătorii recenți” (momentum), amestecul fond + parte activă, acțiunile cu dividende mari,
  valoarea.
  Unele au ieșit lângă fond, dar cu mai multe tranzacții și cu ani răi mai adânci.
- **Perioada contează mai mult decât strategia.** 2019–2021 au fost ani slabi, 2022–2026 ani buni pentru aproape
  orice: o strategie care arată bine pe anii buni nu dovedește mare lucru.
- **Dividendele singure nu bat Fidelis, în afară de câteva acțiuni** (ideea ta): din 2022, de când Fidelis dă
  ~7%, numai 2–5 din cele 20 au dat pe an din dividende cât el; în toți anii 2020–2025, numai SNP și FP.
- **Cele 20 din BET ținute direct, față de fond** (ideea ta): pe hârtie (indicele BET cu dividendele nete), ținerea
  directă cu ponderile BET a bătut fondul cu ~1–1,5 puncte pe an, cât rămâne fondul în urma indicelui; cumpărate
  de-adevăratelea pe 15.000 de lei (proba pe 2025–2026), rotunjirea la acțiuni întregi, ponderile care se schimbă și
  cele 40 de ordine au luat cam tot atât. În părți egale, sub fond.
- **Partea sigură: Fidelis sau 5 acțiuni cu dividende constante** (ideea ta, exercițiu, netestat): cele 5 alese pe
  anii de dinainte, ținute un an cu tot cu prețul, au dat cel puțin cât Fidelis în 54 din 63 de perioade (de obicei
  +21,9% față de +5,9%), dar au pierdut bani în 3 (cel mult −8,6%); Fidelis, în niciuna. Din 2023, numai SNP a mai
  bătut inflația în toți cei 3 ani dinainte.
- **Valoarea** (acțiunile ieftine față de profit sau de averea netă), măsurată pe 15–19 din cele 20 pe an, cu băncile,
  DIGI și PE: varianta aleasă pe anii vechi (5 acțiuni după profit, ținute tot anul) a ieșit pe 2022–2026 lângă fond
  la anii peste 20%, dar sub el la câștigul obișnuit și cu ani răi mai adânci (exercițiu, netestat).
- **Când vine următorul dividend și cât** (ideea ta): sigur abia după ce l-a votat adunarea acționarilor, pe pagina
  bvb.ro „Info dividend”; calendarul financiar al companiilor nu are datele dividendelor. Pe 9.11.2026, niciunul din
  cele 20 nu are unul aprobat; după obiceiul anilor trecuți, cele mai multe vin în mai–iulie 2027. În ziua ex, prețul
  a scăzut de obicei cu mai puțin decât dividendul brut (17 din 19). Secțiunea „Când vine următorul dividend și cât”.
- **Toate cele 11 strategii, explicate pe larg**, cu ce ar aduce fiecare unui scor de predicție și cum s-ar pune
  împreună (schiță, nemăsurată): secțiunea „Strategiile care există, explicate”.

## Cum se citesc tabelele (dicționar)

- **Perioadă de 12 luni** (în cod, „fereastră”): un an de ținere care începe la începutul unei luni. Luăm toate
  astfel de perioade din istoric, câte una pe lună, deci ele se suprapun (108 perioade lunare înseamnă ~9 ani
  diferiți, nu 108).
- **pe pierdere**: în câte din perioade (în procente) ai fi pierdut bani.
- **sub Fidelis**: în câte ai fi câștigat mai puțin decât cu titlurile de stat Fidelis (~7,7% pe an, fără riscul
  acțiunilor).
- **peste 20%** / **peste 30%**: în câte ai fi atins minimul, respectiv dezirabilul țintei.
- **între 20% și 30%**: în câte ai fi atins minimul, dar nu și dezirabilul.
- **câștigul obișnuit** (mediana): jumătate din perioade au adus mai mult, jumătate mai puțin.
- **cel mai rău an** / **cel mai bun an**: perioada de 12 luni cu cel mai mic, respectiv cel mai mare câștig.
- **cumpărări și vânzări pe an** (ordine): câte ordine dă strategia într-un an; fiecare costă.
- **ținut** (coșurile, TVBETETF): cumpărat la început și vândut după 12 luni, fără nimic între; e reperul.
- **coșul celor 5 / al celor 20**: cele mai tranzacționate 5, respectiv 20 de acțiuni din anul de dinainte, câte o
  parte egală din bani. Cele 20 seamănă cu indicele BET (19 din 20 coincid), dar BET dă părți foarte inegale, iar
  coșul, egale.
- **Cum se citește numele unei variante.** Două numere de luni înseamnă două lucruri diferite. „5 acțiuni alese după
  câștigul din ultimele 12 luni, schimbate la 4 luni” înseamnă: ții 5 acțiuni; le alegi pe cele care au urcat cel mai
  mult în ultimele 12 luni (cât de departe privești înapoi); la fiecare 4 luni refaci alegerea, vinzi ce a ieșit din
  listă și cumperi ce a intrat (cât de des schimbi). „Schimbate la 3 luni” înseamnă de patru ori pe an.
- **alegerea și judecata**: varianta unei strategii se alege numai pe anii vechi (perioadele care încep înainte de
  2022) și apoi se verifică pe anii noi (din 2022). Altfel ai alege, după ce ai văzut rezultatele, varianta care a
  avut noroc.
- **regula de alegere** (decizia ta; în cod, „criteriul (c)”): dintre variantele care n-au pierdut bani mai des decât
  piața ținută, se alege cea care a trecut de 20% cel mai des; la egalitate, cea cu câștigul obișnuit mai mare, apoi
  cea cu mai puține pierderi.

## Întrebarea și ținta

Tu, 8.11.2026: programul nu-ți cere să alegi dinainte cum investești (ții, tranzacționezi des sau un amestec), ci
**arată pe cifre care fel ajunge la țintă**, iar decizia vine după.

**Ținta: câștig net pe an de cel puțin 20% (minimul), dezirabil 30%.** Sub Fidelis (~7,7% pe an) o strategie pe
acțiuni n-are rost: „dacă vreau 8%, cumpăr Fidelis”. Pe 8.11.2026 ținta era 20–50% (maximul venea de la TVBETETF, +53%
în ultimele 12 luni, înainte de costuri); pe 9.11.2026 ai coborât-o la 30% („50% nu mă aștept”), ca scorul de
predicție să fie fezabil. Regula de alegere folosește numai minimul de 20%, deci variantele alese au rămas aceleași; în
tabele s-a schimbat doar coloana „peste 50%”, devenită „peste 30%” (toate refăcute pe 9.11.2026). „Net” am
interpretat eu ca: după comisioane, taxa ASF și impozit, pe 15.000 de lei.

## Cum comparăm strategiile (regulile)

Fiecare strategie, oricât de simplă, trece prin aceleași reguli, ca rezultatele să se poată pune una lângă alta.

1. **Aceeași măsură:** cât câștigi net într-un an, pornind cu 15.000 de lei, după comisioanele reale (procentul plus
   0,3 euro pe ordin), taxa ASF și impozitul pe câștig (6% dacă ai ținut sub un an, 3% peste), pe toate perioadele de
   12 luni din ultimii 10 ani. O strategie care tranzacționează des plătește costul și impozitul la fiecare ordin.
   *(Formula: `tinta_actiuni.castig_net`.)*
2. **Toate perioadele, nu una:** un singur an bun nu spune nimic. TVBETETF a făcut +53% în ultimul an, dar câștigul
   obișnuit pe 10 ani e +16,6%.
3. **Trei repere:** Fidelis (~7,7%), fondul TVBETETF ținut (piața) și coșul egal de acțiuni ținut. O strategie se
   judecă față de ele, nu față de zero.
4. **Se alege pe anii vechi, se verifică pe cei noi** (vezi dicționarul). Câte variante s-au încercat se spune lângă
   cifră: cu destule încercări, una iese bine din întâmplare.
5. **Numai ce se putea face atunci:** acțiunea trebuia să se poată cumpăra la suma ordinului în ziua aceea, iar
   cumpărarea se face la prețul zilei următoare, nu la cel din care s-a luat decizia. *(Diferența dintre prețul de
   cumpărare și cel de vânzare din piață, „bid-ask”, încă nu e măsurată pe acțiuni.)*
6. **Limitele datelor:** lucrăm cu acțiunile care se tranzacționează azi; cele care au dispărut între timp (delistate,
   falimentare) lipsesc, deci rezultatele ies puțin prea bune. Returnările de capital ale FP (2014–2019) nu sunt
   dividende și lipsesc. Salturile de preț ale CRC din 2017–2018 nu se pot verifica.
7. **Fără verdict:** cifrele descriu trecutul; alegerea e a ta.

## Dividendele: ce sunt și cum ajung în contul tău

**Ce e un dividend.** O parte din profitul companiei, împărțită acționarilor în bani, de obicei o dată pe an. Se
anunță pe acțiune: TLV a dat în 2026 1,284024 lei brut pe fiecare acțiune, SNP 0,0578 lei.

**Cine îl primește.** Cine are acțiunea înainte de **data ex** (data ex-dividend): trebuie s-o fi cumpărat cel târziu
în ziua de bursă dinaintea ei. Cine cumpără în data ex sau după nu mai primește dividendul de anul acela.

**Cum ajunge la tine: ca bani, nu ca acțiuni.** La data plății, de obicei la câteva săptămâni după data ex, în contul
brokerul apare suma: dividendul brut × câte acțiuni ai, minus impozitul pe dividende (16% din 2026, reținut la
plată), minus comisionul brokerului de încasare (1%, cel puțin 0,2 și cel mult 1 euro). **Numărul tău de acțiuni nu
se schimbă.** Exemplu socotit (nu încasat): 1.000 de acțiuni TLV în 2026 dau 1.284,02 lei brut; impozitul de 16% ia
205,44 lei, rămân 1.078,58; comisionul de 1% ar fi 10,79 lei, dar plafonul e 1 euro (~5,34 lei), deci în cont intră
cam 1.073 de lei. *(Comisionul: SPEC, „Profilurile de cost”.)*

**De ce scade prețul în data ex.** Din ziua aceea, cine cumpără acțiunea nu mai primește dividendul, deci acțiunea
valorează cam cu atât mai puțin. Exemplu real: H2O, 3.06.2026, dividend 7,35 lei brut; prețul a coborât de la 177 la
171. Deci dividendul nu e un câștig peste preț: o parte din valoarea acțiunii iese din ea și intră în contul tău ca
bani, minus impozitul. Câștigul vine din faptul că firma îl reface în anii următori, din profit.

**Când îți crește totuși numărul de acțiuni.** Numai la **acțiunile gratuite** și la **split-uri**: compania îți dă
acțiuni noi, iar prețul scade în aceeași proporție, deci valoarea ta nu se schimbă în ziua aceea. În istoricul
prețurilor se văd: la TLV, acțiuni gratuite aproape în fiecare an (2017–2026) și o comasare (10 acțiuni → 1) în
2022; split-uri la TGN (1 → 16, 2023) și SNG (1 → 10, 2024).

**Cum le-am socotit în analiză (presupunerea mea).** În calcule, banii din dividend sunt cumpărați înapoi în aceeași
acțiune chiar în data ex (reinvestiți), ca și cum ți-ar crește numărul de acțiuni. Așa face și TVBETETF cu dividendele
lui, deci comparația cu fondul e corectă. În realitate, banii stau în cont până îi folosești. *(Formula: dividendul
net = brut × (1 − impozitul anului) × (1 − 1%); prețurile se înmulțesc din data ex cu 1 + net / prețul din ziua
dinainte. Impozitul pe dividende, după anul datei ex: 5% în 2016–2022, 8% în 2023–2024, 10% în 2025, 16% din 2026
([fiscalitatea.ro](https://www.fiscalitatea.ro/incepand-cu-1-ianuarie-2025-impozitul-pe-dividende-creste-la-10-oug-1562024-23881/),
[contabilul.manager.ro](https://contabilul.manager.ro/a/26970/incepand-din-2023-guvernul-majoreaza-impozitul-pe-dividende-de-la-5-la-8.html),
citite 8.11.2026). Pe H2O: 7,348365 brut, 6,11 net; seria cu dividende trece de la 205,98 la 205,87.)*

**Ce nu prinde socoteala:** banii vin la câteva săptămâni după data ex, nu în ziua ei; reinvestirea nu plătește
comisionul de cumpărare; comisionul pe dividend e luat 1%, fără minimul și maximul lui; impozitul pe câștig de la
vânzare se aplică apoi și pe partea venită din dividende (cel mult 6% din dividend în plus, deci socoteala e prudentă).

**De unde vin datele.** Pagina bvb.ro „Info dividend” arată numai ultimii ~3 ani; anii vechi vin din copiile aceleiași
pagini păstrate de Internet Archive, câte una pe an: **668 de plăți, din 2012 până în 2026**. Fiecare an apare în 2–3
copii, iar programul cere aceeași sumă în toate. *(Pentru verificare: `src/mymoneylab/dividende_bvb.py`,
`tests/test_dividende_bvb.py`, 9 teste; `py -m mymoneylab.dividende_bvb`; datele în `date/piata/bvb/dividende.json`.
Gardianul s-a oprit de două ori numai pe numărul de zecimale (TLV 0,0601 / 0,060065; STIB 0,9411 / 0,941050), niciodată
pe o sumă diferită. Probe: SNP 0,0578 și TLV 1,284024 = câmpul `Dividend` din API; FP, 7.09.2023, 1,7225 lei, explică
scăderea 1,984 → 0,381 care apărea ca pierdere. Căi fără rezultat: API-ul, tabul financiar al titlului, example.com.)*

### Când vine următorul dividend și cât (ideea ta)

**La ce folosește.** Dacă ai o acțiune și te gândești s-o vinzi, ajută să știi dacă urmează curând un dividend: cât e,
când trebuie s-o mai ai ca să-l primești și cu cât a scăzut de obicei prețul în ziua în care dividendul „iese” din
acțiune (data ex). Aici sunt numai data și suma, cu sursa; decizia rămâne a ta.

**De unde știm, de la sigur la nesigur.**
1. **Sigur: dividendul aprobat.** După ce adunarea acționarilor (AGA) votează dividendul, el apare pe pagina bvb.ro
   „Info dividend” cu data ex, data înregistrării și data plății, încă dinainte de data ex. Exemplu, citit azi: SFG,
   0,932 lei pe acțiune, data ex 12.11.2026, plata 7.12.2026.
2. **Ziua votului: adunarea anunțată.** Pagina fiecărei acțiuni pe bvb.ro are un calendar financiar și un calendar al
   adunărilor. Am verificat pe toate cele 20: **calendarul financiar nu are datele dividendelor**, are rezultatele
   trimestriale și, la unele, ziua adunării anuale (SNP: 22.04.2027). Arată deci numai când se hotărăște dividendul.
3. **Nesigur: obiceiul anilor trecuți.** Plățile din ultimele 12 luni, mutate cu un an înainte, cu suma de anul
   trecut — **o estimare, nu o prognoză: data poate aluneca, iar suma se schimbă de la an la an**. Lângă fiecare, în
   câți din ultimii 3 ani a existat o plată pe atunci (la cel mult 30 de zile); „3 din 3” e un obicei, „1 din 3” e o
   plată de o singură dată (TLV și SNP au dat în noiembrie 2025 un dividend în plus, pe care în 2026 nu l-au repetat
   până azi).

**Ultima zi în care cumperi ca să primești** e ziua de bursă dinaintea datei ex. **Cât intră în cont:** suma brută ×
câte acțiuni ai, minus impozitul pe dividende (16%), minus comisionul brokerului (1%, între 0,2 și 1 euro); pentru
acțiunile din contul tău, programul o socotește pe numărul tău de acțiuni.

**Cele 20 din BET, citite pe 9.11.2026.** Niciunul nu are azi un dividend aprobat cu data ex de acum încolo, deci
toate datele de mai jos sunt **după obiceiul anilor trecuți, poate aluneca**. Suma e brută, pe o acțiune; „din preț”
e față de închiderea din 6.11.2026. Ultimele două coloane: în prima zi de bursă de la data ex, cu cât s-a mișcat
prețul și cât era dividendul brut din prețul din ziua dinainte (mijlocul, adică mediana, pe ultimele cel mult 5 date
ex; între paranteze, câte au fost).

| Titlu | Următorul, după obicei | Brut, lei | Din preț | Pe atunci, ani | Apoi | Adunarea anunțată | Prețul în ziua ex | Dividendul din preț |
|---|---|---:|---:|---|---|---|---:|---:|
| TLV | ~24.11.2026 | 0,642 | 1,8% | 1 din 3 | ~15.06.2027, 1,284 (3 din 3) | — | −4,0% (5) | 3,8% |
| SNP | ~10.11.2026 | 0,02 | 1,5% | 1 din 3 | ~14.05.2027, 0,0578 (3 din 3) | 22.04.2027, anuală | −2,6% (5) | 5,5% |
| SNG | ~06.07.2027 | 0,1572 | 0,9% | 3 din 3 | — | — | −1,5% (5) | 2,4% |
| H2O | ~03.06.2027 | 7,3484 | 3,9% | 3 din 3 | ~08.09.2027, 2,2232 (1 din 3) | — | −3,8% (4) | 5,7% |
| BRD | ~18.05.2027 | 1,0752 | 3,5% | 3 din 3 | — | 10.12.2026, extraordinară | −4,4% (5) | 5,6% |
| EL | ~02.06.2027 | 0,2945 | 0,6% | 3 din 3 | — | 10.12.2026, extraordinară | −1,5% (5) | 1,2% |
| TGN | ~01.07.2027 | 2,13 | 2,5% | 3 din 3 | — | — | −1,5% (5) | 3,1% |
| DIGI | ~07.07.2027 | 0,5 | 0,9% | 3 din 3 | — | — | −0,9% (5) | 1,9% |
| M | nicio plată în ultimele 12 luni | | | | | 16.11.2026, ordinară și extraordinară | — | — |
| SNN | ~22.06.2027 | 3,9107 | 6,5% | 3 din 3 | — | — | −4,8% (5) | 6,1% |
| TEL | ~09.07.2027 | 0,48 | 0,5% | 2 din 3 | — | 9.11.2026 și 13.11.2026 | −0,8% (5) | 2,8% |
| PE | nicio plată în ultimele 12 luni | | | | | — | −2,0% (1) | 2,9% |
| FP | ~15.10.2027 | 0,046 | 8,5% | 2 din 3 | — | — | −7,8% (5) | 10,6% |
| ONE | ~19.05.2027 | 0,44 | 1,3% | 2 din 3 | — | 9.11.2026, ordinară și extraordinară | −0,4% (5) | 1,5% |
| CFH | ~05.06.2027 | 0,9626 | 2,2% | 1 din 1 | — | 7.12.2026, ordinară și extraordinară | −1,1% (1) | 3,6% |
| AQ | ~12.10.2027 | 0,0145 | 0,9% | 1 din 3 | — | — | −2,8% (5) | 4,6% |
| TTS | ~22.05.2027 | 0,075 | 1,0% | 3 din 3 | — | — | −1,8% (5) | 3,7% |
| EAI | ~29.06.2027 | 0,21 | 1,3% | 1 din 1 | — | — | −0,7% (1) | 1,8% |
| ATB | ~15.10.2027 | 0,0358 | 1,9% | 3 din 3 | — | — | −0,3% (5) | 0,9% |
| TRP | ~15.05.2027 | 0,0017 | 0,4% | 1 din 3 | — | — | −2,3% (5) | 3,0% |

**Ce se vede.** La 17 din cele 19 măsurate, scăderea obișnuită din ziua ex a fost mai mică decât dividendul brut
(excepții: TLV și EL); dar dividendul ajunge la tine cu 16% impozit mai puțin, iar mișcarea zilei cuprinde și piața,
nu numai dividendul. Adunările din noiembrie–decembrie (M, TEL, ONE, BRD, EL, CFH) pot hotărî un dividend; dacă îl
votează, el apare pe „Info dividend” și trece în rândul „aprobat”.

**Ce nu prinde.** Un dividend votat, dar încă neapărut pe „Info dividend” (câteva zile după adunare); returnările de
capital (FP) și acțiunile gratuite; „1 din 1” înseamnă că titlul are istoric de prețuri de numai un an sau doi. O
estimare din zilele următoare care nu e aprobată (SNP, ~10.11.2026) e puțin probabilă la data aceea: dividendul se
aprobă cu săptămâni înainte de data ex (SNP: adunarea pe 28.04.2026, data ex pe 14.05.2026). *(Pentru verificare: `src/mymoneylab/dividend_urmator.py`,
`tests/test_dividend_urmator.py`, 21 de teste; `py -m mymoneylab.dividend_urmator [--portofoliu CALE]`, care citește
la fiecare rulare „Info dividend” și paginile titlurilor; istoricul din `date/piata/bvb/dividende.json`, prețurile din
`date/piata/bvb/actiuni/`. Lăsat deoparte la TLV: 3.08.2017, acțiuni gratuite chiar în ziua ex. Acțiunile din contul
tău: aceeași rulare, cu portofoliul; neprobată de agent, care nu citește datele personale.)*

## Ținerea unei singure acțiuni un an, față de țintă

Ce s-ar fi întâmplat dacă cumpărai **o singură acțiune** cu 15.000 de lei și o țineai 12 luni, pentru fiecare acțiune
tranzacționată des (în cel puțin 90% din zilele ultimilor 2 ani: 74 de acțiuni), cu dividendele incluse (în
paranteză, fără ele). Rândurile de mai jos spun cum arată acțiunea „cea mai slabă”, „cea obișnuită” și „cea mai bună”
dintre cele 52 cu cel puțin 5 ani de istoric.

| din cele 52 de acțiuni | cea mai slabă | cea obișnuită (mediana) | cea mai bună |
|---|---|---|---|
| perioade pe pierdere | 9% (14%) | 37% (43%) | 76% (76%) |
| perioade sub Fidelis (7,7%) | 18% (26%) | 47% (54%) | 85% (88%) |
| perioade între 20% și 30% | 1% (1%) | 8,5% (8%) | 20% (20%) |
| perioade peste 30% | 6% (0%) | 29,5% (24%) | 57% (46%) |
| perioade peste 20% | 11% (5%) | 37% (33%) | 63% (57%) |

*(Coloanele sunt luate separat: acțiunea cu cele mai puține pierderi nu e neapărat cea cu cele mai multe perioade peste
20%. Refăcut pe 9.11.2026 cu pragul de 30%: celelalte rânduri au ieșit la fel, în afară de mediana „sub Fidelis” fără
dividende, 54% în loc de 55%; cauza n-am căutat-o.)*

- **Fondul TVBETETF (piața, cu dividendele reinvestite de fond), 108 perioade:** pierdere în 14%, sub Fidelis în 31%,
  între 20% și 30% în 10%, peste 30% în 31%, deci peste 20% în 41% din ani; câștigul obișnuit +16,6%; cel mai rău an
  −9,5%, cel mai bun +84,7%.
- **Coșurile egale (cele mai tranzacționate 5 sau 10 acțiuni din anul de dinainte, câte o parte egală, ținute un an),
  96 de perioade, care încep din decembrie 2017:**

  | coșul, cu dividende | pe pierdere | sub Fidelis | între 20% și 30% | peste 30% | peste 20% | câștigul obișnuit | cel mai rău an | cel mai bun an |
  |---|---|---|---|---|---|---|---|---|
  | cele mai tranzacționate 5 | 16% | 33% | 18% | 29% | 47% | +19,4% | −10,5% | +79,4% |
  | cele mai tranzacționate 10 | 22% | 38% | 14% | 28% | 42% | +13,9% | −18,9% | +95,5% |
  | cele mai tranzacționate 5, fără FP | 18% | 31% | 18% | 35% | 53% | +21,2% | −16,6% | +85,7% |
  | cele mai tranzacționate 10, fără FP | 23% | 32% | 16% | 27% | 43% | +16,7% | −20,3% | +92,6% |

  Fără dividende, câștigul obișnuit era +9,0%, +7,5%, +14,6% și +11,0%, iar perioadele peste 20%, 32%, 31%, 39% și
  32%. **Cu dividende, cele mai tranzacționate 5 trec de fond** (+19,4% față de +16,6%; peste 20% în 47% din perioade
  față de 41%), cu ceva mai multe pierderi (16% față de 14%). Diferența de dinainte venea chiar din dividende: fondul le
  reinvestește (fișa fondului, martie 2022,
  [bvb.ro](https://bvb.ro/infocont/infocont22/TVBETETF_20220304162139_KII-ETF-martie-2022.pdf), citită 8.11.2026:
  „dividendele incasate de Fond de la societatile aflate in portofoliu sunt reinvestite in Fond”), iar prețurile
  acțiunilor nu le conțin. FP nu mai strică coșul: plata din 7.09.2023 e acum dividend, nu pierdere.
- Cu dividende, șase acțiuni au trecut de 20% în cel puțin jumătate din perioade: EFO, SNN și SNP (63%), SNG (57%),
  EBS și WINE (51%); fără dividende erau trei (EFO 57%, SNN 54%, EBS 51%). E o listă a trecutului.
- La 22 din cele 52 de acțiuni, câștigul obișnuit e sub Fidelis (fără dividende, la 31): o acțiune luată la
  întâmplare și ținută un an a adus de multe ori mai puțin decât titlurile de stat.
- **Ce înseamnă pentru țintă:** minimul tău de 20% e peste câștigul obișnuit al pieței (+16,6%); piața ținută l-a
  atins în 4 ani din 10. O strategie care să-l atingă mai des trebuie să bată piața constant, după costuri. Asta
  verifică secțiunile următoare.

Ce nu prinde: perioadele se suprapun (vezi dicționarul); 10 ani de BVB sunt mai ales ani de creștere, cu ani slabi
pentru piață în 2018, 2020 și 2022 (TVBETETF, înainte de costuri, pe an calendaristic: +4%, +1%, −3%).
*(Pentru verificare: `src/mymoneylab/tinta_actiuni.py`, `tests/test_tinta_actiuni.py`, 8 teste;
`py -m mymoneylab.tinta_actiuni`, cu tabelul pe fiecare acțiune.)*

## Urmărirea trendului pe fond (exercițiu, netestat)

**Ideea:** stai în fond cât timp prețul lui e peste media ultimelor luni (adică urcă) și ieși când coboară sub ea,
ca să eviți căderile lungi. Cât ești afară, banii stau fie fără dobândă (0%), fie la dobânda Fidelis de azi (7,7%,
prea mare pentru 2017–2021, deci o limită de sus). *(Strategia 7 din lista „Strategiile care există, explicate”. Decizia se ia pe prețul de la sfârșitul lunii și
se execută a doua zi; fiecare ieșire costă 0,2%. Încercate: media pe 6, 8, 10 sau 12 luni × cele două dobânzi.)*

| cu 7,7% cât ești afară | perioade | pe pierdere | peste 20% | câștigul obișnuit | cel mai rău an | cumpărări și vânzări, adunate pe toate perioadele |
|---|---|---|---|---|---|---|
| mereu în fond (ținerea) | 97 | 15% | 45% | +17,7% | −9,5% | 194 |
| ieși sub media ultimelor 6 luni | 97 | 24% | 46% | +17,9% | −20,8% | 366 |
| ieși sub media ultimelor 8 luni | 97 | 21% | 41% | +12,3% | −10,8% | 298 |
| ieși sub media ultimelor 10 luni | 97 | 18% | 42% | +12,9% | −11,4% | 278 |
| ieși sub media ultimelor 12 luni | 97 | 29% | 39% | +10,8% | −26,4% | 306 |

**Aleasă pe anii vechi:** ieși când prețul coboară sub media ultimelor 10 luni, cu 7,7% cât ești afară. *(Pe cele 50
de perioade care încep înainte de 2022, ținerea a pierdut în 24%; trec de prag mediile pe 8 și 10 luni (16–22%), ambele
cu 30% peste 20%; la egalitate, câștigul obișnuit, +10,3% amândouă; apoi mai puține pierderi: 10 luni, 16% față de 18%. Ținerea, pe aceleași perioade: +12,9%.)*

Verificarea pe cele 47 de perioade de 12 luni care încep din 2022 (primele patru coloane: în câte din ele, în procente):

| din 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| ieși sub media ultimelor 10 luni; afară, 7,7% | 19% | 32% | 55% | 40% | +22,6% | −11,4% |
| ținerea | 6% | 21% | 62% | 45% | +26,7% | −2,5% |

**Ce arată:** urmărirea trendului a câștigat mai puțin decât simpla ținere, și pe anii vechi, și pe cei noi. Pe anii
vechi a pierdut mai rar (16% față de 24%), pe cei noi mai des (19% față de 6%): a ieșit din fond în septembrie–decembrie 2022 și în
noiembrie 2024–aprilie 2025, chiar înaintea anilor +34% (2023) și +52% (2025). Media pe 10 și cea pe 12 luni dau aceleași semnale
din 2021 încoace, deci verificarea nu le deosebește.

Ce nu prinde: 9 ani au puține căderi lungi, iar regula ajută tocmai la ele (câștigul ei e o cădere mai mică, nu un
câștig mai mare); un singur titlu; dobânda Fidelis din trecut nu e în date. *(Pentru verificare:
`src/mymoneylab/exercitiu_trend_actiuni.py`, `tests/test_exercitiu_trend_actiuni.py`, 5 teste;
`py -m mymoneylab.exercitiu_trend_actiuni`.)*

## BET și jumătatea lui de sus (ideea ta)

**TVBETETF urmărește indicele BET**, adică cele 20 de companii mari de la bursă. Dar **nu în părți egale**: fiecare
cântărește după cât valorează acțiunile ei aflate la liber pe bursă. La 6.11.2026, TLV (20,68%), SNP (16,96%), SNG
(14,16%) și H2O (11,74%) fac împreună 63,54% din indice, iar ultimele 10 doar 9,04%. Cele mai tranzacționate 20 de
acțiuni din analiză sunt aproape aceleași cu BET (19 din 20: ATB e în BET, EVER e în locul ei), dar în părți egale.
*(Datele: `date/piata/bvb/bet.json`.)*

Privind înapoi pe ultimele 12 luni (cu dividende), jumătatea care a urcat mai mult e PE, EL, SNG, DIGI, H2O, TLV, TTS,
BRD, SNP, TGN: **87,87% din BET**. Cea de jos: SNN, ONE, FP, TEL, AQ, M, TRP, ATB, plus CFH și EAI, care n-au încă un
an pe bursă (12,12%). Ce arată:

- Fondul e deja, aproape în întregime, jumătatea de sus a ultimului an: scoaterea celor de jos ar schimba ~12% din
  bani.
- Ordinea nu se păstrează: SNN e în jumătatea de jos acum, dar, cu SNP, e acțiunea din BET care a trecut cel mai des de
  20% ținută un an (63% din 108 perioade, cu dividende); EL e a doua pe ultimele 12 luni (+104,0%), dar ținută un an a
  adus de obicei doar +8,6%.
- Dacă jumătatea de sus de ieri rămâne sus și mâine: asta măsoară secțiunea următoare (10 din cele 20).

*(Pentru verificare: `src/mymoneylab/bet.py`, `tests/test_bet.py`; `py -m mymoneylab.bet`.)*

## Cele 20 din BET ținute direct, față de fond (ideea ta)

**Întrebarea ta:** dacă în loc de fondul TVBETETF cumperi singur cele 20 de acțiuni din BET, scapi de costul de
administrare al fondului, dar plătești 20 de ordine la cumpărare și 20 la vânzare. Ce iese mai bine, pe 15.000 de lei
ținuți un an?

**Ce înseamnă „ținute direct”.** Se poate în două feluri, și le-am măsurat pe amândouă (nu e o strategie din care se
alege o variantă, ci o comparație):

- **(A) în părți egale:** câte 750 de lei în fiecare din cele 20 (coșul celor 20 din celelalte secțiuni: cele mai
  tranzacționate 20 din anul de dinainte, fără FP);
- **(B) cu ponderile BET, ca fondul:** fiecare companie cu partea ei din indice (după valoarea acțiunilor aflate la
  liber pe bursă, cu plafoanele bursei; azi TLV ~20%, SNP ~17%, …, TRP 0,4%).

**De unde vin cifrele, fără să folosesc ce nu se știa atunci.** Ponderile de azi pe anii vechi ar fi greșite (în 2017
indicele avea altă componență; CFH și EAI nici nu erau listate), iar bvb.ro dă ponderile vechi numai de la începutul lui
2025. Dar bursa publica zi de zi, în buletinul ei lunar, un indice care face exact (B): **BET-TR** (cele 20 cu ponderile
oficiale ale fiecărei zile, cu dividendele reinvestite). L-am citit din 119 buletine: 2.470 de zile, noiembrie 2016 –
septembrie 2026. Dividendele din BET-TR sunt întregi (brute); le-am scăzut impozitul pe dividende al fiecărui an (5%
până în 2022, 8% în 2023–2024, 10% în 2025, 16% în 2026) și 1% comisionul de încasare, ca la celelalte acțiuni.

**Proba acestei socoteli:** din octombrie 2021 bursa publică și varianta cu dividendele nete (BET-TRN). Socoteala
mea o reface zi cu zi la mai puțin de 0,02% (pe 1.194 de zile), iar pe perioadele de un an la cel mult 0,04 puncte.
Excepția: august–septembrie 2023, când buletinul are BET-TR numai ca desen, nu ca text; perioadele care încep sau se
termină atunci (4) sunt lăsate afară, iar la cele care trec prin ele (10) bursa însăși dă cifre care nu se potrivesc
între ele, cu până la ~2 puncte (cauza n-am găsit-o).

**Costurile, pe 15.000 de lei, la cumpărare și vânzare** (comisionul, taxa ASF și cei 0,3 euro pe ordin, din anexa
brokerul): cele 20 de acțiuni, în 40 de ordine, **186,34 lei**; fondul, în 2 ordine, **114,17 lei**. Ținerea directă
costă cu **72 de lei mai mult** (~0,5 puncte). *(20 × (750 × 0,44% + 1,58) + 20 × (750 × 0,38% + 1,58), față de
15.000 × 0,39% + 1,58 + 15.000 × 0,35% + 1,58; euro la 5,2785 lei.)*

**Rezultatul, pe 91 de perioade de 12 luni** (câte una pe lună, din noiembrie 2017 până la 30 septembrie 2026;
primele patru coloane: în câte din ele, în procente):

| ținut 12 luni, net | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| (B) cele 20 cu ponderile BET (din indice) | 14% | 32% | 47% | 37% | +18,4% | −9,3% |
| (A) cele 20 în părți egale | 25% | 43% | 41% | 33% | +12,0% | −19,9% |
| TVBETETF | 16% | 34% | 46% | 35% | +16,1% | −9,8% |

Numai cele 41 care încep din 2022:

| din 2022, net | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| (B) cele 20 cu ponderile BET (din indice) | 2% | 22% | 59% | 51% | +31,9% | −0,7% |
| (A) cele 20 în părți egale | 10% | 24% | 59% | 41% | +28,1% | −6,9% |
| TVBETETF | 5% | 24% | 59% | 49% | +29,3% | −0,9% |

Pe hârtie, (B) a ieșit peste fond în 81 din 91 de perioade, de obicei cu **+1,5 puncte** (mediana diferențelor; din
2022: 34 din 41, +1,0 puncte). (A) a ieșit peste fond numai în 28 din 91, de obicei cu −3,1 puncte. *(Cifrele (A) și
ale fondului diferă puțin de cele din alte secțiuni: perioadele se termină aici la 30 septembrie, ultima zi din
buletine, nu la 6 noiembrie.)*

**De ce iese (B) peste fond pe hârtie:** unitatea fondului a rămas în urma indicelui cu dividendele nete cu ~1,8
puncte pe an (mediana pe perioade), pe ani calendaristici între 0,1 (2018) și 4,1 puncte (2023), mai mult în anii
cu creșteri mari (2019: −3,4; 2023: −4,1). Asta cuprinde costul de administrare, banii pe care fondul îi ține
neinvestiți și abaterea de la ponderile indicelui; din cifre nu se pot despărți. *(Unitatea nu are distribuții
pierdute: prețul ajustat e egal cu cel real în toți anii.)*

**Proba: le-am și „cumpărat”.** Indicele nu e același lucru cu ce ai în cont dacă le cumperi: el își schimbă ponderile
la fiecare 3 luni, iar tu cumperi acțiuni întregi. Pe 2025–2026, singurii ani cu ponderile oficiale publice (tabul
„Istoric ajustari” al paginii BET, 13 ajustări), am cumpărat cele 20 cu ponderile fiecărei ajustări, în acțiuni
întregi, cu 15.000 de lei, le-am ținut un an fără nicio schimbare, cu dividendele nete, **înainte de costuri**:

| cumpărate | vândute | acțiuni întregi | fără rotunjire | indicele (B) | TVBETETF | față de indice | față de fond |
|---|---|---|---|---|---|---|---|
| 03.02.2025 | 03.02.2026 | +68,5% | +69,5% | +70,7% | +74,5% | −2,2 | −6,0 |
| 06.03.2025 | 06.03.2026 | +63,3% | +64,5% | +65,9% | +67,0% | −2,6 | −3,7 |
| 12.06.2025 | 12.06.2026 | +69,4% | +70,3% | +70,8% | +70,8% | −1,5 | −1,4 |
| 15.07.2025 | 15.07.2026 | +82,2% | +83,6% | +84,2% | +82,9% | −2,0 | −0,7 |
| 11.09.2025 | 11.09.2026 | +63,2% | +64,5% | +65,2% | +64,0% | −2,1 | −0,8 |
| 22.09.2025 | 22.09.2026 | +58,2% | +59,0% | +59,9% | +56,8% | −1,6 | +1,4 |

**Ce arată:**

- **Pe hârtie, ținerea directă cu ponderile BET bate fondul cu ~1–1,5 puncte pe an**, cât rămâne fondul în urma
  indicelui, minus cele ~0,5 puncte de ordine în plus (deja scăzute în tabel).
- **Cumpărate de-adevăratelea, pe 15.000 de lei, cele ~1,5 puncte se pierd:** pe 2025–2026, coșul real a rămas în urma
  indicelui cu 1,5–2,6 puncte: 0,5–1,4 din ponderile care se schimbă pe parcursul anului (coloanele „fără rotunjire” și
  „indicele”), ~1 punct din rotunjirea la acțiuni întregi (din fiecare poziție rămâne neinvestit până la prețul unei
  acțiuni; la H2O, ~180 de lei). Față de fond, pe aceleași zile, sub el în 5 din 6 perioade (de la −6,0 la −0,7
  puncte), peste în una (+1,4), și asta înainte de cele ~0,5 puncte de ordine în plus.
- **Proba e scurtă:** 6 perioade, toate în același an de bursă, unul cu +60–80%. Ambele abateri (a fondului și a
  coșului real față de indice) cresc cu câștigul anului, deci în anii slabi sunt mai mici. Prețul fondului pe bursă
  se abate și el de la indice de la o zi la alta (în perioada din februarie 2025 a ieșit cu 3,8 puncte peste indice).
- **Rotunjirea depinde de sumă:** cu cât suma e mai mare, cu atât restul neinvestit contează mai puțin; costul celor
  40 de ordine scade și el ca parte din sumă (fixul de 0,3 euro e același la orice sumă).
- **În părți egale (A)**, cele 20 au rămas sub fond pe toată perioada; din 2022 au trecut de 20% la fel de des (59%),
  cu câștigul obișnuit mai mic (+28,1% față de +29,3%) și cu ani răi mai adânci (−6,9% față de −0,9%).

Ce nu prinde: la (B), impozitul de 3% pe câștig e socotit pe tot coșul (pe fiecare acțiune cu câștig ar fi ceva mai
mare); cine urmează ajustările trimestriale ale indicelui ar da încă ordine; diferența dintre prețul de cumpărare și cel
de vânzare din piață (bid-ask); dividendele reinvestite în ziua ex, nu la plată; returnările de capital ale FP;
lunile august–septembrie 2023 de mai sus. *(Pentru verificare: `src/mymoneylab/bet_direct.py`, cu formulele în capul
lui; `tests/test_bet_direct.py`, 17 teste; datele în `date/piata/bvb/bet-indici.json` și `bet-ajustari.json`;
`py -m mymoneylab.bet_direct`.)*

## „Câștigătorii recenți” (momentum) (exercițiu, netestat)

**Ideea:** din cele 20 de acțiuni mari, ții pe cele care au urcat cel mai mult în ultimele luni, și le schimbi
periodic. Pe bursele mari, câștigătorii recenți au continuat de multe ori să câștige încă o vreme. *(Strategia 6 din lista „Strategiile care există, explicate”.)*

Variantele încercate, **30 în total**, din trei alegeri:

- **câte acțiuni ții:** 5 (~3.000 de lei fiecare) sau 10 (jumătatea de sus a BET-ului, ideea ta);
- **după câștigul din câte luni le alegi** (cât de departe privești înapoi): ultimele 3, 6 sau 12 luni;
- **cât de des refaci alegerea** (vinzi ce a ieșit din listă, cumperi ce a intrat): în fiecare lună, la 2, 3, 4 sau
  6 luni (la 2, 4 și 6 luni au fost ideea ta).

Cumpărarea se face a doua zi după decizie; dividendele sunt incluse, FP nu. 83 de perioade de 12 luni, care încep din
ianuarie 2019. Reperele: coșul celor 5 și coșul celor 20, ținute un an; al doilea e „piața ținută” din regula de
alegere (dicționarul). Tabelul complet, pe toate cele 30: anexa, la sfârșit.

**Aleasă pe anii vechi** (36 de perioade din 2019–2021; coșul celor 20 a pierdut în 39% din ele, iar toate cele 30 de
variante au pierdut mai rar, cel mult în 36%):

- **dintre toate:** 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni (peste 20% în 58% din
  perioade; câștigul obișnuit +26,9%);
- **numai cu 10 acțiuni:** alese după câștigul din ultimele 6 luni, schimbate la 6 luni (peste 20% în 47%; câștigul
  obișnuit +12,5%).

Verificarea pe cele 47 de perioade de 12 luni care încep din 2022 (primele patru coloane: în câte din ele, în procente):

| din 2022, cu dividende | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni (aleasă dintre toate) | 21% | 30% | 55% | 49% | +29,0% | −29,1% |
| 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni (aleasă dintre cele cu 10) | 6% | 15% | 62% | 51% | +30,6% | −13,6% |
| coșul celor 20, ținut | 9% | 19% | 57% | 43% | +25,9% | −9,6% |
| coșul celor 5, ținut | 11% | 21% | 64% | 47% | +28,9% | −8,3% |
| TVBETETF ținut (aceleași 47 de perioade) | 6% | 21% | 62% | 45% | +26,7% | −2,5% |

**Ce arată:**

- **Cu dividende, coșul celor 20 ținut ajunge lângă fond** (+25,9% față de +26,7%; fără dividende era +21,3%). Restul
  diferenței vine din părțile inegale ale fondului și din faptul că fondul a scăzut mai puțin în anii răi (cel mai rău
  an: −2,5% față de −9,6%).
- **Varianta aleasă dintre toate a câștigat de obicei mai mult decât coșurile, dar a pierdut mai des** (21% din
  perioade, față de 9% și 11%), iar cel mai rău an a fost −29,1%, de trei ori mai adânc.
- **Cea cu 10 acțiuni a ieșit lângă fond:** la fel de des peste 20% (62%) și pe pierdere (6%), cu câștigul obișnuit
  mai mare (+30,6% față de +26,7%), dar cu cel mai rău an mai adânc (−13,6% față de −2,5%) și cu ~29 de ordine pe an
  față de 2.
- **Rezultatul ține mai mult de perioadă decât de variantă:** pe anii noi, 29 din cele 30 de variante au câștigat de
  obicei mai mult decât coșul celor 20 (+26,2% … +37,5%; a 30-a, 5 acțiuni alese după câștigul din ultimele 3 luni,
  schimbate în fiecare lună, +24,5%); pe anii vechi, cele 15 cu 10 acțiuni au avut câștigul obișnuit între +7,7% și
  +14,6%. Schimbarea la 2, 4 sau 6 luni nu iese în evidență pe ambele intervale.
- Varianta care arată cel mai bine pe anii noi (5 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 2 luni,
  +37,5%) n-a fost aleasă; s-o iei acum, după ce ai văzut cifrele, e exact greșeala pe care o oprește regula 4 (se
  alege pe anii vechi, se verifică pe cei noi).

Ce nu prinde: 2019–2021 e un interval scurt pentru alegere; 30 de variante pe ~3 ani diferiți lasă loc norocului;
numai acțiunile de azi, fără cele dispărute (regula 6); diferența bid-ask; BET-ul real are părți inegale și altă
componență în fiecare an.
*(Pentru verificare: `src/mymoneylab/exercitiu_momentum_actiuni.py`, cu formulele în capul lui;
`tests/test_exercitiu_momentum_actiuni.py`, 2 teste; `py -m mymoneylab.exercitiu_momentum_actiuni`, ~15 minute. Lista
celor 20 la fiecare decizie: cele cu cea mai mare valoare tranzacționată în anul dinainte și cu o tranzacție în
ultimele 10 zile.)*

## Fond plus parte activă (exercițiu, netestat)

**Ideea:** o parte din bani stă liniștită în fond (TVBETETF, „nucleul”), iar restul merge în strategia de câștigători
recenți („partea activă”), ca să păstrezi o parte din câștigul ei cu ani răi mai blânzi. *(Strategia 11 din lista „Strategiile care există, explicate”.)*

Variantele, **6**: 30%, 50% sau 70% în fond × una din cele două variante de momentum alese mai sus. Aleasă pe anii
vechi, cu reperul fondul ținut; verificată pe cei noi. Impozitul se plătește pe fiecare parte separat.

**Aleasă pe anii vechi:** 30% în fond + 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni (peste 20% în 53% din perioade; toate cele 6 au
pierdut cel mult cât fondul, 25%).

Verificarea pe cele 47 de perioade de 12 luni care încep din 2022 (primele patru coloane: în câte din ele, în procente; toate cele 6 variante, în anexă):

| din 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| TVBETETF ținut | 6% | 21% | 62% | 45% | +26,9% | −2,5% |
| coșul celor 20, ținut | 9% | 19% | 57% | 43% | +25,9% | −9,6% |
| 30% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni (aleasă) | 13% | 30% | 60% | 47% | +28,8% | −20,2% |
| 70% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 6% | 19% | 62% | 47% | +27,7% | −4,4% |

**Ce arată:**

- **Varianta aleasă n-a trecut de fondul ținut**: peste 20% în 60% din perioade față de 62%, pierdere mai des (13% față
  de 6%), cel mai rău an mult mai adânc (−20,2% față de −2,5%); câștigul obișnuit, puțin mai mare (+28,8% față de
  +26,9%).
- **Față de momentum singur** (pe pierdere în 21% din perioade, cel mai rău an −29,1%, câștigul obișnuit +29,0%), cei 30% în fond au tăiat pierderile
  la 13% și cel mai rău an la −20,2%, cu același câștig obișnuit.
- **Nicio variantă n-a trecut de fond** la cât de des depășește 20% (cel mult 62%, egal). Cu partea de 10 acțiuni, cu
  cât e mai mult în fond, cu atât cel mai rău an se apropie de al fondului (−9,1%, −6,8%, −4,4%).
- Pe anii vechi, varianta aleasă arăta mult peste fond (53% față de 39% peste 20%); pe anii noi avantajul a dispărut.
  Același tipar ca la momentum.
- Fondul ținut iese aici +26,9% (la trend, +26,7%): aici intră și banii rămași necheltuiți, sub prețul unei unități.

Ce nu prinde: cele 6 variante pornesc de la două părți active alese pe aceiași ani vechi; fără readucerea la
proporțiile de la început în timpul anului. *(Pentru verificare: `src/mymoneylab/exercitiu_nucleu_actiuni.py`;
`tests/test_exercitiu_nucleu_actiuni.py`, 1 test; `py -m mymoneylab.exercitiu_nucleu_actiuni`, ~3 minute.)*

## Dividendele celor 20 față de inflație (ideea ta)

**Întrebarea ta:** dacă dividendele unei acțiuni bat inflația an de an, acțiunea e mai puțin riscantă: pierzi numai
dacă vinzi la disperare. Cu cât le bat sau nu?

Pentru fiecare an întreg din 2017 până în 2025: cât au adus dividendele, după impozit și comision, față de prețul
acțiunii de dinaintea fiecărei plăți, minus inflația anului, în puncte procentuale. *(Inflația: Eurostat, indicele
armonizat al prețurilor de consum, HICP, România, media anului; `date/piata/macro/inflatie.json`, citită 8.11.2026:
1,1% (2017), 4,1%, 3,9%, 2,3%, 4,1%, 12,0% (2022), 9,7%, 5,8%, 6,8% (2025). Cifra oficială românească, IPC-ul INS,
diferă cu până la ~2 puncte.)*

| acțiunea | ani | a bătut inflația | în medie, față de inflație | anul cel mai slab | anul cel mai bun |
|---|---|---|---|---|---|
| SNP | 9 | 9 din 9 | +3,0 | +0,8 | +5,7 |
| FP | 9 | 7 din 9 | +10,1 | −3,3 | +73,3 |
| SNN | 9 | 6 din 9 | +3,9 | −7,9 | +23,9 |
| SNG | 9 | 5 din 9 | +3,0 | −5,0 | +16,9 |
| BRD | 9 | 5 din 9 | +1,4 | −9,7 | +8,5 |
| EL | 9 | 5 din 9 | −1,5 | −8,5 | +3,7 |
| H2O | 2 | 1 din 2 | +1,6 | −0,3 | +3,5 |
| TGN | 9 | 4 din 9 | +0,2 | −6,2 | +12,4 |
| TLV | 9 | 4 din 9 | −1,0 | −7,3 | +3,0 |
| TRP | 9 | 3 din 9 | −2,6 | −9,9 | +8,6 |
| ATB | 9 | 3 din 9 | −3,0 | −11,4 | +5,1 |
| TEL | 9 | 2 din 9 | −1,9 | −12,0 | +13,4 |
| AQ | 4 | 0 din 4 | −2,7 | −4,6 | −0,5 |
| PE | 1 | 0 din 1 | −4,2 | −4,2 | −4,2 |
| DIGI | 8 | 0 din 8 | −4,2 | −9,8 | −0,5 |
| TTS | 4 | 0 din 4 | −4,9 | −8,9 | −1,5 |
| M | 9 | 0 din 9 | −5,5 | −12,0 | −1,1 |
| ONE | 4 | 0 din 4 | −6,1 | −9,8 | −2,0 |
| CFH, EAI | 0 | — | — | — | — |

**Ce arată:**

- **Numai SNP a bătut inflația în toți cei 9 ani**, și în 2022 (inflație 12,0%) și în 2023 (9,7%), cu cel puțin 0,8
  puncte.
- **Anii cu inflație mare, 2022–2023, despart acțiunile:** din cele 12 cu 9 ani, în 2022 au bătut inflația numai SNP
  (+3,4) și BRD (+8,5), iar în 2023 numai SNP (+4,5) și FP (+73,3, plata din 7.09.2023). Cu inflația de 1–4%
  (2017–2021), aceleași 12 au bătut-o în 43 din 60 de ani.
- M nu plătește dividende (deci rândul ei e chiar inflația, cu minus); DIGI, ONE, TTS, AQ plătesc sub inflație.
- FP e un caz aparte: media de +10,1 vine dintr-un singur an (2023); pe ceilalți 8, +2,2.

Ce nu prinde: prețul (dividendul poate bate inflația în anul în care prețul scade mult, iar „nu pierzi” presupune că
prețul revine); 9 ani, cu un singur episod de inflație mare; acțiunile de azi. *(Pentru verificare:
`src/mymoneylab/dividende_inflatie.py`; `tests/test_dividende_inflatie.py`, 3 teste;
`py -m mymoneylab.dividende_inflatie`, cu cifrele pe fiecare an.)*

## Acțiunile cu dividende mari (exercițiu, netestat)

**Ideea:** din cele 20 de acțiuni mari, cumperi pe cele care au plătit cele mai mari dividende în ultimele 12 luni,
raportat la preț (randamentul dividendului). Pe bursa americană, varianta ei cunoscută se numește „Dogs of the Dow”.
*(Strategia 4 din lista „Strategiile care există, explicate”.)* Alegerea se face pe ce se știa la sfârșitul lunii (numai plățile a căror dată ex trecuse), iar
cumpărarea a doua zi; dividendele sunt incluse, FP nu; aceleași 83 de perioade ca la momentum.

**O capcană evitată: split-urile și acțiunile gratuite.** Dividendul se anunță pe acțiune, iar după un split o
acțiune veche devine mai multe noi. Fără corecție, socoteala ar fi împărțit dividendul pe acțiunea veche la prețul
acțiunii noi: la TGN, la 31.05.2023, ar fi ieșit 96,2% în loc de 6,0% (o acțiune → 16); la SNG, la 31.05.2024,
63,0% în loc de 6,3% (1 → 10); la TLV, la 28.04.2023, 0,7% în loc de 5,9% (după comasarea din 2022). Unde n-a fost
split, cele două socoteli dau aceeași cifră (SNP la 31.05.2024: 12,3%; BRD: 11,0%). *(Formula: dividendele brute cu
data ex în ultimele 12 luni, fiecare împărțit la raportul preț neajustat / preț ajustat din ziua dinaintea datei ex,
totul împărțit la prețul ajustat de la alegere.)*

Variantele, **6**, numite înainte de rulare: 5 sau 10 acțiuni, alese de fiecare dată după dividendele din ultimele 12
luni, × schimbate la 3 luni, la 6 luni sau deloc (cumpărate la început și ținute tot anul). Lunar nu: randamentul dividendului se schimbă mai ales când se plătesc dividendele
(la BVB, mai–iulie). Tabelul complet: anexa.

**Aleasă pe anii vechi** (toate cele 6 au pierdut cel mult cât coșul celor 20, în 39% din perioade):

- **dintre toate:** 5 acțiuni, schimbate la 6 luni (peste 20% în 42% din perioade);
- **numai cu 10 acțiuni:** toate trei au avut 33%, iar la egalitate a decis câștigul obișnuit: 10 acțiuni, ținute
  tot anul (+7,2%).

Verificarea pe cele 47 de perioade de 12 luni care încep din 2022 (primele patru coloane: în câte din ele, în procente):

| din 2022, cu dividende | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| 5 acțiuni, schimbate la 6 luni (aleasă dintre toate) | 15% | 23% | 55% | 40% | +22,4% | −16,6% |
| 10 acțiuni, ținute tot anul (aleasă dintre cele cu 10) | 4% | 13% | 64% | 47% | +28,5% | −4,1% |
| coșul celor 20, ținut | 9% | 19% | 57% | 43% | +25,9% | −9,6% |
| coșul celor 5, ținut | 11% | 21% | 64% | 47% | +28,9% | −8,3% |
| TVBETETF ținut | 6% | 21% | 62% | 45% | +26,9% | −2,5% |

**Ce arată:**

- **Pe toate cele 83 de perioade, nicio variantă n-a trecut de coșul celor 5 ținut** (peste 20% în 58%, câștigul
  obișnuit +24,5%); cea mai bună, 5 acțiuni ținute tot anul, are 51% și +20,5%.
- **Varianta aleasă dintre toate a ieșit pe anii noi sub ambele repere** (peste 20% în 55% față de 57% și 62%;
  câștigul obișnuit +22,4% față de +25,9% și +26,9%), cu mai multe pierderi (15%) și cel mai rău an −16,6%.
- **Cea cu 10 acțiuni ținute tot anul a ieșit lângă fond:** peste 20% în 64% față de 62%, pierdere în 4% față de 6%,
  câștigul obișnuit +28,5% față de +26,9%, cel mai rău an −4,1% față de −2,5%, cu ~20 de ordine pe an față de 2.
  Diferențele înseamnă o singură perioadă din 47, iar perioadele se suprapun 11 luni din 12.
- **Mai rar peste 30%:** 31–40% din perioade la aceste variante, față de 37–41% la repere pe tot istoricul și 43–47%
  pe anii noi (cu pragul vechi de 50%: 4–11%, față de 13–19% și 21–30%). Dividendele mari aduc ani mai liniștiți, nu
  ani spectaculoși.
- **Ce acțiuni se aleg:** la cele 8 sfârșituri de an (2018–2025), între cele 10, SNP de 8 ori; SNN, SNG, TGN, TLV de 6
  ori; BRD, COTE, EL, TEL, EVER, WINE de 5 ori.
- Ținerea tot anului a ieșit mai bine decât schimbarea la 3 sau 6 luni, la ambele mărimi (peste 20% în 51% față de
  46–49%): mai puține ordine și impozitul de 3% în loc de 6%.

Ce nu prinde: dividendul pe 12 luni depinde de calendar (BRD la 31.05.2023: 0%, fiindcă plata din 13.05.2022 ieșise
din cele 12 luni, iar următoarea a avut data ex abia pe 5.01.2024), deci o acțiune poate lipsi din cauza datei, nu a
dividendului; randamentul e socotit înainte de impozit; acțiunile de azi; diferența bid-ask; 6 variante pe ~3 ani
vechi. *(Pentru verificare: `src/mymoneylab/exercitiu_dividende_actiuni.py`, cu formulele în capul lui;
`tests/test_exercitiu_dividende_actiuni.py`, 2 teste; `py -m mymoneylab.exercitiu_dividende_actiuni`.)*

## Dividendele față de Fidelis (ideea ta)

**Întrebarea ta:** dacă dividendele acțiunilor mari aduc, după impozit, cât sau mai mult decât dobânda Fidelis,
atunci Fidelis e mai puțin atrăgător decât părea, fiindcă acțiunea îți mai poate da și creșterea prețului.

**Cum am măsurat.** Pentru fiecare an din 2020 (primul an cu Fidelis) până în 2025: cât au adus dividendele fiecărei
acțiuni, după impozit și comision, față de prețul ei din preajma plății (exact ca la comparația cu inflația), pus lângă
**dobânda Fidelis a aceluiași an**: cupoanele emisiunilor în lei scoase în anul acela, cea din mijloc (mediana), fără
seriile pentru donatorii de sânge, pe care nu le poate cumpăra oricine. Dobânda Fidelis nu se impozitează, deci se
compară cu dividendul după impozit. 2026 apare separat, „până azi”, și nu intră în numărători. Regulile au fost scrise
în capul modulului înainte de prima rulare.

**Dobânda Fidelis pe ani** (emisiunile în lei, fără donatori):

| anul | emisiuni | cuponul din mijloc (mediana) | cel mai mic | cel mai mare |
|---|---|---|---|---|
| 2020 | 4 | 4,00% | 3,50% | 4,50% |
| 2021 | 8 | 3,25% | 2,85% | 4,60% |
| 2022 | 7 | 7,65% | 4,75% | 8,00% |
| 2023 | 8 | 6,90% | 6,10% | 7,35% |
| 2024 | 13 | 6,75% | 5,80% | 7,90% |
| 2025 | 33 | 7,50% | 6,55% | 7,95% |
| 2026 (până în octombrie) | 30 | 6,90% | 5,90% | 7,75% |

*(De unde: 134 de emisiuni Fidelis în lei, din august 2020 până în octombrie 2026, inclusiv cele ajunse la scadență.
Lista, din pagina bvb.ro a obligațiunilor și din copiile ei păstrate de Internet Archive; cuponul, din API-ul
brokerul, care îl păstrează și după scadență; data listării, din pagina bvb.ro a fiecărei emisiuni. Verificat:
scadența din API = cea de pe bvb.ro la toate 134; cuponul din API = cel de pe bvb.ro la toate 84 la care pagina îl
mai arată; presa, pe două ediții: august 2020, 4% la 2 ani și 4,5% la 4 ani; decembrie 2022, 7,65% la 1 an și 8% la
3 ani ([comunicatul BVB](https://bvb.ro/press/2022/Comunicat%20de%20presa_MF%20lanseaza%20a%20zecea%20IPO%20pentru%20titluri%20de%20stat%20Fidelis_02122022.pdf),
citit 8.11.2026). Donatorii: în aceeași ediție, emisiunea cu exact un punct mai mult decât cea cu aceeași scadență;
31 de emisiuni.)*

**Fiecare acțiune: dividendele minus Fidelis, în puncte procentuale** (plus: dividendele au dat mai mult):

| acțiunea | a dat cel puțin cât Fidelis | și peste cel mai mare cupon | în medie | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026, până azi |
|---|---|---|---|---|---|---|---|---|---|---|
| FP | 6 din 6 | 6 din 6 | +15,1 | +0,9 | +4,2 | +1,0 | +76,1 | +3,8 | +4,5 | −0,7 |
| SNP | 6 din 6 | 5 din 6 | +4,1 | +4,0 | +2,9 | +7,7 | +7,3 | +2,3 | +0,1 | −2,4 |
| SNN | 4 din 6 | 3 din 6 | +0,3 | +4,4 | +2,0 | −3,5 | +0,7 | +0,1 | −2,0 | −2,6 |
| H2O | 1 din 2 | 1 din 2 | +0,8 | | | | | +2,6 | −1,0 | −2,4 |
| SNG | 3 din 6 | 2 din 6 | −1,3 | +0,8 | +1,9 | −0,6 | +0,1 | −4,6 | −5,5 | −6,1 |
| BRD | 2 din 6 | 2 din 6 | +0,0 | −4,0 | −2,8 | +12,8 | −6,9 | +3,3 | −2,3 | −4,0 |
| TRP | 2 din 6 | 2 din 6 | −2,6 | +1,6 | +9,5 | −5,5 | −6,9 | −6,8 | −7,5 | −6,6 |
| EL | 2 din 6 | 2 din 6 | −2,8 | +2,0 | +2,1 | −2,8 | −5,7 | −6,0 | −6,4 | −6,2 |
| AQ | 1 din 4 | 1 din 4 | −1,3 | | | +2,5 | −1,8 | −1,4 | −4,4 | −6,1 |
| TLV | 1 din 6 | 1 din 6 | −1,5 | +0,5 | −0,5 | −2,9 | −2,3 | −3,3 | −0,7 | −4,2 |
| TGN | 1 din 6 | 1 din 6 | −2,5 | +0,8 | −0,6 | −1,9 | −3,2 | −5,4 | −4,7 | −5,0 |
| ATB | 1 din 6 | 1 din 6 | −4,3 | +1,1 | −2,7 | −7,1 | −6,1 | −4,3 | −6,8 | −5,4 |
| TTS | 0 din 4 | 0 din 4 | −3,5 | | | −4,5 | −3,0 | −2,4 | −4,2 | −5,8 |
| TEL | 0 din 6 | 0 din 6 | −3,7 | −1,8 | −0,1 | −7,6 | −4,4 | −6,0 | −2,1 | −6,5 |
| DIGI | 0 din 6 | 0 din 6 | −4,0 | −2,2 | −1,3 | −5,5 | −4,3 | −5,0 | −5,9 | −6,2 |
| ONE | 0 din 4 | 0 din 4 | −4,7 | | | −5,4 | −5,8 | −3,0 | −4,6 | −5,7 |
| PE | 0 din 1 | 0 din 1 | −4,9 | | | | | | −4,9 | −6,9 |
| M | 0 din 6 | 0 din 6 | −6,0 | −4,0 | −3,2 | −7,6 | −6,9 | −6,8 | −7,5 | −6,9 |
| CFH, EAI | — | — | — | | | | | | | −3,9, −5,4 |

Gol: anul nu e întreg în istoricul acțiunii (listată mai târziu).

**Toate cele 20 la un loc** (media lor, ca un coș cu părți egale):

| anul | câte au dat cel puțin cât Fidelis | media dividendelor | Fidelis | diferența |
|---|---|---|---|---|
| 2020 | 9 din 13 | 4,32% | 4,00% | +0,3 |
| 2021 | 6 din 13 | 4,13% | 3,25% | +0,9 |
| 2022 | 4 din 16 | 5,71% | 7,65% | −1,9 |
| 2023 | 4 din 16 | 8,59% | 6,90% | +1,7 |
| 2024 | 5 din 17 | 4,23% | 6,75% | −2,5 |
| 2025 | 2 din 18 | 3,84% | 7,50% | −3,7 |
| 2026, până azi | 0 din 20 | 1,95% | 6,90% | −5,0 |

**Ce arată:**

- **Numai două acțiuni au dat din dividende cel puțin cât Fidelis în toți cei 6 ani: SNP și FP.** SNP, în medie cu 4,1
  puncte peste. FP are media de +15,1 dintr-un singur an (plata din 2023); în ceilalți 5 ani, +2,9. SNN, în 4 ani din
  6.
- **Cât Fidelis dădea 3–4% (2020–2021), dividendele îl băteau des**: în jumătate din cazuri sau mai mult, iar media
  celor 20 era puțin peste el.
- **Din 2022, de când Fidelis dă 6,75–7,65%, dividendele rămân de obicei sub el**: 2–5 acțiuni pe an îl bat, iar
  media celor 20 e sub el cu 1,9–3,7 puncte. Excepția, 2023, vine din plata FP: fără FP, media celor 15 e 3,6%, față de
  6,9%. În 2026, până azi, niciuna din cele 20 nu l-a ajuns (media 1,95% față de 6,90%; mai pot veni plăți până la
  sfârșitul anului).
- **Acțiunea obișnuită din BET a dat 3–5% pe an din dividende** (mediana celor 20: între 3,0% și 4,8%, pe 2020–2025).
- Pe lângă dobânda Fidelis mai mare, a urcat și impozitul pe dividende: de la 5% (până în 2022) la 16% (2026), iar
  dobânda Fidelis a rămas neimpozabilă. Prețurile mult mai mari ale acțiunilor în 2025–2026 scad și ele procentul
  pe care îl reprezintă același dividend (explicație probabilă, nemăsurată separat).

**Ce înseamnă pentru Fidelis.** Pe dividende singure, ideea că „dividendele bat Fidelis” se adeverește numai la
puține acțiuni (SNP, FP, în unii ani SNN, BRD), nu la bursă în general, și din 2022 tot mai rar. Deci, pe cifrele
acestea, Fidelis nu devine mai puțin atrăgător prin dividende. Ce poate aduce acțiunea în plus vine din creșterea
prețului, cu riscul ei: asta e întrebarea strategiilor din documentul acesta, nu a dividendelor. Fidelis ținut până la
scadență îți dă înapoi 100 de lei pe titlu; acțiunea nu-ți promite niciun preț.

Ce nu prinde: prețul acțiunii (dividendul poate bate Fidelis în anul în care prețul scade mai mult decât diferența);
Fidelis cumpărat pe bursă, la alt preț decât 100 (atunci câștigul e altul decât cuponul); dividendul raportat la prețul
din preajma plății, nu la cel de la începutul anului; acțiunile de azi; 2020 are Fidelis numai din august. *(Pentru
verificare: `src/mymoneylab/cupoane_fidelis.py`, cu sursele și gardianul în capul lui, `tests/test_cupoane_fidelis.py`,
6 teste, `py -m mymoneylab.cupoane_fidelis` (cere parola API-ului), datele în `date/piata/bvb/fidelis-cupoane.json`;
`src/mymoneylab/dividende_fidelis.py`, `tests/test_dividende_fidelis.py`, 2 teste, `py -m mymoneylab.dividende_fidelis`.)*

## Partea sigură: Fidelis sau 5 acțiuni cu dividende constante (ideea ta) (exercițiu, netestat)

**Întrebarea ta:** pentru partea din bani pe care nu vrei s-o riști, ce e mai bine: Fidelis, sau cele 5 acțiuni
lichide cu dividendele cele mai bune și mai constante, care bat inflația? Comparate **cu tot cu prețul** (nu numai
dividendul, ci și cât a urcat sau a scăzut acțiunea), pe 15.000 de lei ținuți un an, după toate costurile.

**Cum am ales cele 5, numai cu ce se știa atunci.** Regula a fost scrisă și comisă înainte de prima rulare (`d9a6c5e`),
una singură, fără variante din care să aleg după rezultat:

- la începutul fiecărei perioade de un an, iau cele 20 de acțiuni cele mai tranzacționate în anul dinainte (fără FP);
- pentru fiecare, privesc **ultimii 3 ani întregi deja încheiați** și compar, an cu an, dividendele primite (după
  impozit și comision, față de prețul din preajma plății) cu inflația anului. Pentru o perioadă care începe în ianuarie,
  anul abia încheiat nu intră, fiindcă inflația lui se publică abia la jumătatea lui ianuarie;
- **constante** = au bătut inflația în cât mai mulți din cei 3 ani; **cele mai bune** = cu cât au bătut-o în medie.
  Se ordonează întâi după constanță, apoi după medie, și se iau primele 5, în părți egale, ținute un an fără nicio
  schimbare (10 ordine).

**Fidelis, în aceeași perioadă:** dobânda ultimei ediții Fidelis apărute înainte de începutul perioadei (fără seriile
pentru donatorii de sânge), în două feluri: **(a)** emisiunea cu scadența cea mai apropiată (1 an până în mai 2025,
apoi 2 ani), cea mai sigură; **(b)** cuponul cel mai mare al ediției (de obicei la 3–6 ani). Din fiecare scad 0,2%,
costul cumpărării și vânzării, ca în celelalte secțiuni. Fidelis nu se impozitează. *(Formula: cuponul − 0,2%; sursa:
`date/piata/bvb/fidelis-cupoane.json`, la fel ca în secțiunea de mai sus.)*

**Rezultatul, pe cele 63 de perioade de un an care au Fidelis** (câte una pe lună, de la 6.09.2020 până la 6.11.2026;
primele patru coloane: în câte din ele, în procente):

| ținut 12 luni, net | pe pierdere | sub Fidelis-ul perioadei (a) | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an | cel mai bun an |
|---|---|---|---|---|---|---|---|
| cele 5 cu dividende constante | 5% | 14% | 56% | 29% | +21,9% | −8,6% | +70,2% |
| TVBETETF | 8% | 16% | 56% | 41% | +26,6% | −9,5% | +84,9% |
| coșul celor 5 cele mai tranzacționate | 13% | 22% | 65% | 44% | +28,7% | −16,6% | +85,7% |
| coșul celor 20 | 17% | 25% | 52% | 40% | +23,6% | −20,7% | +84,6% |
| Fidelis (a), scadența cea mai apropiată | 0% | — | 0% | 0% | +5,9% | +2,6% | +7,8% |
| Fidelis (b), cuponul cel mai mare | 0% | — | 0% | 0% | +6,9% | +2,9% | +7,8% |

*(„Sub Fidelis-ul perioadei” = în câte perioade acțiunile au dat mai puțin decât Fidelis (a) din aceeași perioadă:
cele 5, 9 din 63; TVBETETF, 10; coșul celor 5, 14; coșul celor 20, 16. Pe toate cele 70 de perioade, de la
6.02.2020, cele 5: pe pierdere 4%, câștigul obișnuit +22,4%, cel mai rău an −8,6%.)*

**Cele 5 față de Fidelis (a), perioadă cu perioadă:** au dat cel puțin cât el în **54 din 63**, de obicei cu **+16,2
puncte** mai mult (mediana diferențelor); cel mai rău, cu 14,4 puncte mai puțin (aprilie 2024 – aprilie 2025: −8,6%
față de +5,8%). Din 2022, 40 din 47, +15,6 puncte. Față de Fidelis (b): 52 din 63, +15,3 puncte.

**Ce arată:**

- **Pe acești ani, cele 5 au adus de obicei de aproape 4 ori cât Fidelis** (+21,9% față de +5,9%), dar nu „sigur”: au
  pierdut bani în 3 din 63 de perioade (cel mai mult −8,6%) și au rămas sub Fidelis în 9. Fidelis n-a pierdut în
  niciuna, iar ținut până la scadență îți dă înapoi 100 de lei pe titlu.
- **Față de piață, au fost mai liniștite, nu mai câștigătoare:** pe pierdere mai rar decât fondul și decât coșurile
  (5% față de 8–17%), cu cel mai rău an mai puțin adânc (−8,6% față de −9,5% la fond și −16,6% / −20,7% la coșuri),
  dar cu câștigul obișnuit mai mic decât fondul (+21,9% față de +26,6%) și mai rar peste 30% (29% față de 41%).
- **„Constante” a existat cu adevărat numai până în 2022.** La alegerile din 2020–2022, toate cele 5 bătuseră
  inflația în toți cei 3 ani. De la alegerea din ianuarie 2023 încolo, după anii cu inflație mare, numai **SNP** a mai
  bătut-o în toți cei 3 ani; celelalte 4 au intrat cu 0–2 ani din 3, pentru că regula ia mereu 5. Deci, din 2023,
  „cele 5 constante” sunt de fapt SNP plus cele mai puțin rele.
- **Anii au fost buni pentru acțiunile românești** (vezi „Perioada contează mai mult decât strategia”, sus): în
  2020–2026, fondul a pierdut într-un an cel mult 9,5%. Într-o criză adevărată, diferența față de Fidelis ar fi alta;
  istoricul nostru nu are o criză cu Fidelis alături.

**Cele 5 alese la sfârșitul fiecărui ianuarie** (în câți din cei 3 ani au bătut inflația; cu cât, în medie, în puncte):

| alegerea | anii priviți | cele 5 |
|---|---|---|
| 31.01.2020 | 2017–2019 | SNG 3/3 +13,0, SNN 3/3 +12,7, COTE 3/3 +9,9, TGN 3/3 +7,1, BRD 3/3 +5,8 |
| 31.01.2021 | 2018–2020 | SNN 3/3 +12,0, SNG 3/3 +8,2, COTE 3/3 +4,6, TGN 3/3 +3,8, SNP 3/3 +3,3 |
| 31.01.2022 | 2019–2021 | SNN 3/3 +4,4, COTE 3/3 +4,3, SNG 3/3 +3,6, SNP 3/3 +3,5, EL 3/3 +2,4 |
| 31.01.2023 | 2020–2022 | SNP 3/3 +3,7, COTE 2/3 +1,8, TRP 2/3 +0,7, SNN 2/3 −0,2, SNG 2/3 −0,5 |
| 31.01.2024 | 2021–2023 | SNP 3/3 +3,3, BRD 1/3 −1,6, SNG 1/3 −2,2, SNN 1/3 −2,9, TRP 1/3 −3,7 |
| 31.01.2025 | 2022–2024 | SNP 3/3 +3,7, BRD 2/3 +1,0, SNN 1/3 −3,0, EVER 1/3 −3,4, AQ 0/3 −2,3 |
| 31.01.2026 | 2023–2025 | SNP 3/3 +2,8, SNN 1/3 −0,8, EVER 1/3 −1,2, BRD 1/3 −2,3, SFG 0/3 −1,4 |

**Proba:** cifrele pe ani sunt aceleași cu tabelul „Dividendele celor 20 față de inflație” de mai sus (SNP pe
2022–2024: (3,4 + 4,5 + 3,2) / 3 = +3,7; SNN −3,0; BRD +1,0; SNG pe 2017–2019 +13,0; TGN +7,1; AQ −2,3). O perioadă
refăcută separat: 6.02.2025 – 6.02.2026, SNP, BRD, SNN, EVER, AQ au urcat, cu dividendele, în medie +74,2% înainte de
costuri; net, +70,2% (comisioanele dus-întors, ~0,8%, impozitul de 3% pe câștig și restul de bani rămas necumpărat
la acțiuni întregi).

Ce nu prinde: Fidelis cu scadența peste un an, ținut numai 12 luni, e socotit cu cuponul, ca și cum s-ar vinde la
100 (pe bursă, prețul de după un an e altul: în sus când dobânzile scad, în jos când urcă); banii pentru Fidelis se
dau la subscriere, cu câteva zile sau săptămâni înaintea listării; dividendele reinvestite în ziua ex; regula e una din
multe posibile (alt număr de ani, alt prag), încercată singură, deci nu se știe cât de mult ține de ea; acțiunile de
azi; diferența bid-ask; inflația după Eurostat (HICP), nu după INS. *(Pentru verificare:
`src/mymoneylab/partea_sigura.py`, cu regula în capul lui; `tests/test_partea_sigura.py`, 6 teste;
`py -m mymoneylab.partea_sigura`.)*

## Acțiunile ieftine: valoarea (exercițiu, netestat)

**Ideea:** din cele 20 de acțiuni mari, cumperi pe cele mai ieftine față de ce are sau ce câștigă compania. Două
măsuri: prețul față de **averea netă** (ce rămâne companiei după ce și-ar plăti toate datoriile; „prețul față de
valoarea contabilă”, P/BV) și prețul față de **profitul pe un an** (P/E). P/BV 0,5 înseamnă că plătești 50 de bani
pentru fiecare leu de avere netă; P/E 8 înseamnă că, la profitul de acum, compania își câștigă prețul de pe bursă în 8
ani. *(Strategia 5 din lista „Strategiile care există, explicate”; de unde vin cifrele: secțiunea următoare.)*

**Cum se socotește, fără să știe ce nu se știa atunci.** La sfârșitul lunii de alegere se ia cât valora compania pe
bursă (prețul real al zilei × numărul de acțiuni din buletinul BVB al lunii; capitalizarea) și se împarte la averea
netă sau la profitul **ultimului an publicat până în ziua aceea** (după ziua raportului anual: până în aprilie se
folosesc de obicei cifrele de acum doi ani). Cifre mai vechi de doi ani nu se folosesc. Cumpărarea se face a doua zi;
dividendele sunt incluse, FP nu; aceleași 83 de perioade ca la momentum și la dividende.

**Ce nu intră la alegere:** compania cu pierdere, la P/E (un P/E negativ nu înseamnă „ieftin”; DIGI 2025); compania
cu averea netă negativă, la P/BV (n-a fost niciuna); compania fără cifre (EBS, WINE, SFG până în 2019, câteva în anul
de dinaintea listării). Dacă rămân mai puține de 5 sau 10, se cumpără numai ele. Câte din cele 20 au avut măsura la
sfârșitul fiecărui an, 2018–2025: 18, 16, 17, 15, 17, 17, 19, 19 (la P/E, 17 în 2018: o companie cu pierdere).

**O lipsă găsită la prima rulare și reparată.** La cele cinci fonduri (fostele SIF-uri, azi LION, EVER, TRANSI, LONG,
INFINITY), istoricul din API are, pentru anii de dinainte de schimbarea numelui, numai prețul ajustat, nu și pe cel
real al zilei. Prima rulare le-a lăsat de aceea afară în 2018–2020 și 2022 (11–13 acțiuni cu măsură în loc de
16–18). Acum, acolo, prețul real vine din buletinul BVB al lunii. Regula e aceeași, doar datele sunt complete; dar
alegerea s-a schimbat: fără fonduri ieșea „5 acțiuni după P/BV, ținute tot anul”, cu fonduri iese P/E (mai jos).

Variantele, **12**, numite și comise înainte de rulare (`ce8eef6`): măsura P/BV sau P/E × 5 sau 10 acțiuni × schimbate
la 3 luni, la 6 luni sau deloc (cumpărate la început și ținute tot anul). Lunar nu: cifrele companiei se schimbă o
dată pe an, deci o schimbare lunară ar tranzacționa mai ales pe preț. Tabelul complet: anexa.

**Aleasă pe anii vechi** (toate cele 12 au pierdut cel mult cât coșul celor 20, în 39% din perioade):

- **dintre toate** (și dintre cele cu 5 acțiuni): **5 acțiuni după P/E, ținute tot anul**. Peste 20% în 39% din
  perioade, la egalitate cu aceleași 5 schimbate la 3 luni; a decis câștigul obișnuit, +11,3% față de +8,7%;
- **numai cu 10 acțiuni:** **10 acțiuni după P/E, schimbate la 6 luni**. Peste 20% în 33%, la egalitate cu cele
  ținute tot anul; a decis câștigul obișnuit, +6,64% față de +6,57%, o diferență de o zecime de punct.

Verificarea pe cele 47 de perioade de 12 luni care încep din 2022 (primele patru coloane: în câte din ele, în procente):

| din 2022, cu dividende | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| 5 acțiuni după P/E, ținute tot anul (aleasă dintre toate) | 13% | 23% | 62% | 45% | +24,5% | −17,5% |
| 10 acțiuni după P/E, schimbate la 6 luni (aleasă dintre cele cu 10) | 11% | 23% | 60% | 49% | +29,8% | −8,7% |
| coșul celor 20, ținut | 9% | 19% | 57% | 43% | +25,9% | −9,6% |
| coșul celor 5, ținut | 11% | 21% | 64% | 47% | +28,9% | −8,3% |
| TVBETETF ținut | 6% | 21% | 62% | 45% | +26,9% | −2,5% |

**Ce arată:**

- **Varianta aleasă dintre toate a ieșit pe anii noi lângă fond, dar cu ani răi mai adânci:** peste 20% în 62%, cât
  TVBETETF și sub coșul celor 5 (64%); câștigul obișnuit +24,5%, sub toate trei reperele; pierdere în 13% din
  perioade față de 6% la fond, cel mai rău an −17,5% față de −2,5%.
- **Cea cu 10 acțiuni a avut câștigul obișnuit cel mai mare** (+29,8%, peste toate reperele), dar a trecut de 20% mai
  rar decât fondul (60% față de 62%), a pierdut aproape de două ori mai des (11% față de 6%) și dă ~24 de ordine pe
  an față de 2.
- **Prețul față de averea netă (P/BV) a ieșit invers față de anii vechi.** Pe anii vechi a rămas sub P/E (peste 20% în
  28–33% față de 28–39%); pe anii noi a ieșit peste: de exemplu 5 acțiuni ținute tot anul, pe pierdere în 0% din
  perioade, cel mai rău an +1,4%, câștigul obișnuit +31,3%. Asta nu se poate lua acum ca alegere: ar fi alegerea
  după rezultatul pe care îl verificăm (regula 4). Spune doar că diferența dintre cele două măsuri pe anii vechi a
  fost mică și s-a întors.
- **Pe toate cele 83 de perioade, nicio variantă n-a trecut de coșul celor 5 ținut** (peste 20% în 58%, câștigul
  obișnuit +24,5%); cele mai bune, 10 acțiuni ținute tot anul, au 53–54% și +22%.
- **Ținerea tot anului** a dat câștigul obișnuit cel mai mare în toate cele patru grupe (P/BV sau P/E, 5 sau 10), ca la
  dividende: mai puține ordine și impozitul de 3% în loc de 6%.
- **Ce acțiuni se aleg.** După averea netă (P/BV): fondurile (fostele SIF-uri, de obicei la 40–90 de bani pe leu de
  avere netă; EVER și după 2022) și companiile de energie ale statului (SNN, TEL, SNP, TGN, EL), aproape în fiecare an între primele.
  După profit (P/E): băncile (BRD, TLV), SNP, SNG, TGN, SNN, și în câțiva ani un profit ieșit din comun (DIGI la
  sfârșitul lui 2023, P/E 2,4, pe profitul din 2022, de 4–6 ori mai mare decât în anii din jur).

Ce nu prinde: P/E se uită la un singur an, deci un profit de o dată face o acțiune să pară ieftină (DIGI 2023);
cifrele sunt ale companiei singure (la DIGI și PE, ale grupului); la fonduri, averea netă din bilanț nu e activul net
pe care îl raportează lunar, iar „reducerea” față de el ar fi altă măsură; averea netă a TLV din 2025 cuprinde și
obligațiunile AT1 (2,53 miliarde de lei); unde lipsește ziua raportului, cifrele se folosesc de la 1 mai; acțiunile
de azi (cele delistate lipsesc); diferența bid-ask; 12 variante pe ~3 ani vechi. *(Pentru verificare:
`src/mymoneylab/exercitiu_valoare_actiuni.py`, cu formulele și variantele în capul lui;
`tests/test_exercitiu_valoare_actiuni.py`, 5 teste; `py -m mymoneylab.exercitiu_valoare_actiuni`.)*

## Valoarea: de unde vin cifrele companiilor (citite)

**Ideea strategiei:** cumperi acțiunile care par ieftine față de cât câștigă compania (prețul față de profit, P/E)
sau față de cât valorează averea ei netă (prețul față de capitalurile proprii, P/BV). Ca s-o măsurăm cinstit, ne
trebuie profitul și averea netă a fiecărei companii **așa cum erau publicate în momentul alegerii**, nu cum le știm
azi. Căutate pe 8.11.2026, pentru cele 35 de acțiuni care au fost între cele mai tranzacționate 20 la vreun sfârșit
de an (2017–2025):

- **API-ul brokerului:** numai cifrele de azi (câmpurile `Earnings`, `SharesNr` din `Symbol`), fără istoric.
- **Pagina bvb.ro a acțiunii, tabul „Informatii financiare”:** bilanțul și profitul, dar numai pe ultimii 3 ani (la
  SNP: 2023–2025; profitul net 2025, 3,07 miliarde de lei). Anii vechi au câte o pagină, dar cifrele din ea sunt
  desenate ca imagini (`ImgHandler.ashx`), nu scrise ca text, deci programul nu le poate citi.
- **Situațiile financiare depuse la Ministerul Finanțelor, ca PDF pe bvb.ro** (coloana „Format MF” din același tab,
  de forma `/Bilanturi/SNP/SNP_A_2017.pdf`): bilanțul și contul de profit oficiale (formularul S1040), cu text care se
  poate citi (probat pe SNP 2017, 24 de pagini). **Singura sursă cu istoric găsită.** Există pentru 29 din cele 35 de
  acțiuni, pe toți anii de la listare.

Câte din cele 20 cele mai tranzacționate au, la sfârșitul fiecărui an, cifrele anului dinainte:

| sfârșitul anului | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| acțiuni cu cifre, din 20 | 14 | 15 | 14 | 15 | 13 | 15 | 14 | 16 | 16 |

**Lipsesc mereu:** băncile TLV și BRD (băncile raportează la BNR, nu la Ministerul Finanțelor) și companiile
înregistrate în afara României, care nu depun formularul: DIGI, EBS, WINE, PE. Mai lipsesc anii de dinainte de
listare (H2O pentru 2022, SFG pentru 2016–2018, ONE și TTS pentru 2020) și două PDF-uri care dau „negăsit” (BVB 2024,
INFINITY 2025).

**Decizia ta (8.11.2026): băncile intră, și ne-ar trebui toate cele 20 din BET.** Cifrele TLV și BRD (2 bănci × 9 ani,
profitul și averea netă) se iau din rapoartele lor anuale; la fel, unde se poate, pentru DIGI și PE.

Ce mai trebuie, înainte de orice cifră:

- ~~**Ziua de la care cifrele unui an se pot folosi.**~~ **Făcut**, mai jos („Ziua publicării și numărul de
  acțiuni”). Regula prudentă: cifrele anului A se folosesc abia din ziua publicării raportului anual, iar unde data
  lipsește, de la 1 mai al anului următor.
- ~~**Numărul de acțiuni din fiecare an**~~, ca să se știe cât valora compania pe bursă (capitalizarea): **făcut**,
  mai jos, din buletinul lunar al BVB (prinde și emisiunile de acțiuni noi și răscumpărările, pe care istoricul
  prețurilor nu le-ar arăta).
- **Cifrele sunt ale companiei singure** (situațiile individuale), nu ale grupului (consolidate); la companiile cu
  multe filiale, profitul grupului poate fi altul.
- ~~Formularul și-a schimbat forma de câteva ori, deci cititorul PDF-urilor are nevoie de o probă pe fiecare formă~~:
  **făcut**, mai jos.

### Cifrele companiilor din formularele Ministerului Finanțelor (citite)

Programul citește acum, din formularele de pe bvb.ro, **averea netă** (capitalurile proprii) la sfârșitul fiecărui an
și **profitul net** al anului, pentru cele 40 de acțiuni care au fost vreodată între cele mai tranzacționate 20
(2016–2025). Pe scurt:

- **275 de formulare citite, 12 nu.** Formularul a avut mai multe forme: unele cu textul pe pagină (cu una sau două
  numerotări ale rândurilor, cu rânduri rupte între pagini), altele „dinamice”, cu cifrele ascunse într-un fișier
  din interiorul PDF-ului (59 de formulare: ALR, EL, IMP, COTE, ROCE și altele). Nu se citesc: 9 formulare dinamice
  goale (AROBS 2022, BNET 2016–2019, ROCE 2025, SAFE 2020–2022), 2 care lipsesc de pe bvb.ro (BVB 2024, INFINITY
  2025) și SFG 2020, care e de fapt formularul pe 2019 (anul scris în el).
- **Fondurile care și-au schimbat numele** (LION, EVER, TRANSI, LONG, INFINITY) au anii vechi sub simbolurile SIF1…SIF5;
  programul le leagă.
- **Probele:** pe 2023–2025, cifrele sunt aceleași ca în tabelul de text de pe pagina acțiunii (29 din 29). Pe anii
  vechi, fiecare formular are și coloana „anul trecut”: 436 de cifre din 455 sunt aceleași cu formularul anului
  trecut. Celelalte 19 sunt cifre refăcute de companie un an mai târziu (SNG, SNN, TGN în 2018 și 2024, IMP, TRP,
  LION; câțiva lei la ATB, M, TRANSI; BNET 2023); programul ia cifra publicată atunci, ca să nu folosească ce nu se
  știa.

*(Pentru verificare: `src/mymoneylab/fundamentale_mf.py`, cu sursele și gardianul în capul lui;
`tests/test_fundamentale_mf.py`, 11 teste; `py -m mymoneylab.fundamentale_mf`; datele în
`date/piata/bvb/fundamentale.json`, cu formularele necitite și diferențele an cu an.)*

### Băncile TLV și BRD, din rapoartele lor anuale (citite)

Băncile nu depun formularul Ministerului Finanțelor, așa că cifrele lor vin din **situațiile financiare anuale**
publicate pe site-ul fiecărei bănci, la adunarea acționarilor care le aprobă (citite pe 8.11.2026). În raport,
fiecare tabel are două perechi de coloane: grupul (banca împreună cu firmele ei) și **banca singură**; se iau cele
ale băncii, ca la celelalte companii (decizia ta). Cifrele, în milioane de lei, cu pagina din fișierul PDF:

| anul | TLV: averea netă | TLV: profitul net | BRD: averea netă | BRD: profitul net |
|---|---|---|---|---|
| 2016 | 5.984 (p. 5) | 1.228 (p. 3) | 6.367 (p. 5) | 728 (p. 3) |
| 2017 | 6.970 (p. 5) | 1.186 (p. 3) | 7.028 (p. 2) | 1.380 (p. 3) |
| 2018 | 7.411 (p. 7) | 1.219 (p. 4) | 7.327 (p. 2) | 1.546 (p. 3) |
| 2019 | 8.496 (p. 6) | 1.621 (p. 3) | 7.895 (p. 2) | 1.529 (p. 3) |
| 2020 | 9.523 (p. 6) | 1.197 (p. 3) | 9.472 (p. 2) | 952 (p. 3) |
| 2021 | 9.353 (p. 6) | 1.783 (p. 3) | 9.539 (p. 2) | 1.279 (p. 3) |
| 2022 | 7.958 (p. 6) | 2.178 (p. 3) | 6.577 (p. 2) | 1.286 (p. 3) |
| 2023 | 11.829 (p. 6) | 2.491 (p. 3) | 8.465 (p. 2) | 1.634 (p. 3) |
| 2024 | 14.219 (p. 6) | 3.532 (p. 3) | 9.024 (p. 3) | 1.475 (p. 4) |
| 2025 | 20.092 (p. 6) | 4.095 (p. 3) | 10.152 (p. 18) | 1.499 (p. 15) |

- **Probele:** fiecare raport are și coloana „anul trecut”: 36 de cifre din 36 sunt aceleași cu raportul anului
  dinainte (nicio cifră refăcută). Pe 2023–2025, cele 12 cifre sunt aceleași cu tabelul de text de pe pagina bvb.ro a
  băncii (la mia de lei; raportul dă cifrele în mii).
- **La BRD 2016 și 2025, bilanțul din PDF e o imagine**, fără text pe care programul să-l poată citi. Averea netă
  vine atunci din tabelul care arată cum s-a schimbat ea peste an (situația modificărilor capitalurilor proprii),
  rândul „31 decembrie”, partea băncii.
- **Scăderea din 2022** la ambele bănci (TLV −15%, BRD −31%) e în rapoarte, nu o greșeală de citire. La BRD vine
  mai ales din scăderea prețului obligațiunilor ținute de bancă, când au urcat dobânzile (−1,68 miliarde de lei în
  2022, situația modificărilor capitalurilor, p. 6), plus dividendele plătite; la TLV, cauza nu e citită separat.
- **Averea netă a TLV din 2025 include și 2,53 miliarde de lei din obligațiuni speciale** (instrumente de capital
  AT1), pe care raportul le trece la capitaluri proprii. Fără ele, averea netă a acționarilor ar fi ~17,6 miliarde.

*(Pentru verificare: `src/mymoneylab/fundamentale_banci.py`, cu sursele și gardianul în capul lui;
`tests/test_fundamentale_banci.py`, 7 teste; `py -m mymoneylab.fundamentale_banci` (descarcă 20 de rapoarte, ~54 MB);
datele în `date/piata/bvb/fundamentale-banci.json`, cu pagina lângă fiecare cifră.)*

### DIGI și PE, din rapoartele grupului (citite)

DIGI (DIGI Communications N.V., înregistrată în Olanda) și PE (Premier Energy PLC, în Cipru) sunt **companii-mamă care
doar țin firmele care lucrează** (în România, Spania, Portugalia; respectiv Moldova și România). Situațiile companiei
singure ar arăta mai ales dividendele primite de la aceste firme, nu cât câștigă afacerea. De aceea, **aici se iau
cifrele grupului** (situațiile consolidate), partea care revine acționarilor companiei-mamă (fără partea
acționarilor minoritari din filiale). E o **excepție** de la regula „compania singură” de la celelalte; o poți
întoarce.

Sursa: rapoartele anuale în engleză (versiunea oficială), din lista rapoartelor de pe pagina bvb.ro a acțiunii,
citite pe 8.11.2026. Sunt în euro; le-am trecut în lei la cursul BNR din ultima zi a anului (de exemplu 5,0985 lei
pentru un euro la 31.12.2025). Cifrele, în milioane de lei (în paranteză, milioane de euro), cu pagina din PDF:

| anul | DIGI: averea netă | DIGI: profitul net | PE: averea netă | PE: profitul net | publicat |
|---|---|---|---|---|---|
| 2016 | 187 (41,2; p. 120*) | 58 (12,8; p. 122*) | | | DIGI: 16.05.2017 (listarea) |
| 2017 | 636 (136,5; p. 120) | 272 (58,3; p. 122) | | | 02.05.2018 |
| 2018 | 681 (146,0; p. 97) | 77 (16,6; p. 99) | | | 30.04.2019 |
| 2019 | 782 (163,6; p. 112) | 182 (38,1; p. 114) | | | 30.04.2020 |
| 2020 | 2.069 (424,8; p. 110) | 36 (7,4; p. 111) | | | 06.04.2021 |
| 2021 | 1.075 (217,3; p. 115) | 286 (57,8; p. 116) | | | 28.12.2022 |
| 2022 | 2.864 (578,8; p. 237) | 1.820 (367,9; p. 238) | | | 05.07.2023 |
| 2023 | 3.284 (660,2; p. 241) | 421 (84,5; p. 242) | 1.819 (365,7; p. 40*) | 328 (65,9; p. 41*) | DIGI: 02.05.2024; PE: 28.05.2024 (listarea) |
| 2024 | 5.253 (1.056,0; p. 175) | 1.936 (389,2; p. 176) | 2.377 (477,9; p. 40) | 112 (22,5; p. 41) | 30.04.2025 |
| 2025 | 4.953 (971,5; p. 349) | −417 (−81,7; p. 351) | 2.809 (551; p. 36) | 500 (98; p. 37) | 30.04.2026 |

\* Anul dinaintea listării nu are raport anual propriu pe bvb.ro: cifrele vin din coloana „anul trecut” a primului
raport (DIGI 2017, PE 2024) și se folosesc de la prima zi de tranzacționare, fiindcă erau în prospectul de listare
(pe care nu l-am citit).

- **Probele:** (1) fiecare raport are și coloana „anul trecut”: 13 cifre din 18 sunt aceleași cu raportul anului
  dinainte; (2) din 2022, rapoartele vin și cu un fișier în care cifrele sunt etichetate pentru calculator (ESEF):
  24 de cifre din 24 sunt aceleași cu cele din PDF.
- **Cele 5 diferite sunt cifre refăcute de companie**, iar programul ia cifra publicată atunci, ca la celelalte:
  - **DIGI 2020:** în raportul pe 2020, DIGI și-a trecut clădirile și rețeaua la valoarea de piață (reevaluare),
    iar averea netă a sărit la 424,8 milioane de euro; în raportul pe 2021 a renunțat la asta și a refăcut 2020 la
    164,7 milioane. Între aprilie 2021 și decembrie 2022, cine se uita la DIGI vedea cifra mare; strategia o vede la fel.
  - **DIGI 2024:** refăcute puțin în raportul pe 2025 (averea netă 1.041,0 în loc de 1.056,0 milioane de euro).
  - **PE 2024, profitul:** 22,453 milioane de euro în raportul pe 2024, 23 în cel pe 2025 (rotunjit la milion,
    tot e mai mult decât rotunjirea).
- **DIGI 2021 a întârziat:** raportul auditat a apărut abia la sfârșitul lui 2022 (un raport preliminar, neauditat,
  cu alte cifre, în mai 2022). Se ia data fișierului citit, 28.12.2022; până atunci, strategia folosește cifrele pe 2020.
- **PE 2025 e dat numai în milioane de euro** (rotunjit), deci cifrele lui sunt mai puțin precise (±0,5 milioane).
- **DIGI 2025 are pierdere** (−81,7 milioane de euro, scrisă cu minus și în fișierul ESEF), deci prețul față de profit
  (P/E) nu are sens pentru acel an; regula pentru pierderi se scrie la variante.

Câte din cele 20 au, la sfârșitul fiecărui an, cifrele anului dinainte (cele 20: cele mai tranzacționate pe ultimele
12 luni, cu un an de prețuri, ca la câștigătorii recenți; refăcut după citire):

| sfârșitul anului | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| câte sunt (cu un an de prețuri) | 18 | 19 | 20 | 20 | 17 | 20 | 19 | 19 | 20 |
| din formularele MF | 15 | 15 | 13 | 14 | 11 | 15 | 13 | 15 | 15 |
| cu băncile | 17 | 17 | 15 | 16 | 13 | 17 | 15 | 17 | 17 |
| cu DIGI și PE | 17 | 18 | 16 | 17 | 14 | 18 | 16 | 18 | 19 |

Lipsesc: EBS (în 7 din 9 ani), WINE (6), SFG (3), BNET (2), AROBS (1) — companii înregistrate în străinătate sau
ani de dinainte de listare, pe care formularele MF nu le au.

*(Pentru verificare: `src/mymoneylab/fundamentale_grupuri.py`, cu sursele, excepția și gardianul în capul lui;
`tests/test_fundamentale_grupuri.py`, 10 teste; `py -m mymoneylab.fundamentale_grupuri` (descarcă 11 rapoarte și 6
fișiere ESEF, ~250 MB); datele în `date/piata/bvb/fundamentale-grupuri.json`, cu euro, cursul, lei, pagina și data
publicării lângă fiecare cifră.)*

### Ziua publicării și numărul de acțiuni (citite)

Ca strategia să nu „știe” ce nu se știa, îi mai trebuiau două lucruri: **din ce zi** se puteau folosi cifrele unui an
și **câte acțiuni** avea compania atunci (ca să se știe cât valora pe bursă: prețul × numărul de acțiuni, adică
capitalizarea).

**Ziua publicării.** Pagina bvb.ro a fiecărei acțiuni are lista rapoartelor, cu data fiecăruia. Regula: cifrele anului
A se folosesc din prima zi de după sfârșitul anului în care apare un rând „raport anual A” (fără rapoartele
preliminare, neauditate). Pe cele 40 de acțiuni s-au găsit 328 de zile; aproape toate în martie–aprilie anul următor.
Mai târziu: TEL (iunie, în 2018, 2021, 2025), ELGS 2019 (august 2020), BRK 2017 (octombrie 2018), DIGI (mai–iulie,
iar 2021 în noiembrie 2022) și câteva la începutul lui mai. Unde nu e rândul, ziua e 1 mai (termenul legal al
raportului e 30 aprilie); DIGI 2016 și PE 2023, de la listare.

- **Lista bvb.ro nu e completă.** La TEL, rezultatele anuale auditate apar cu alt titlu, cu o lună-două înainte (2020:
  28 aprilie față de 23 iunie); la BRK lipsește raportul pe 2017. Greșeala merge însă numai spre o zi **mai târzie**
  decât cea reală: strategia folosește cifrele puțin mai târziu decât ar fi putut, niciodată mai devreme.

**Numărul de acțiuni.** Buletinul lunar al BVB (un PDF pe lună, 119 luni, noiembrie 2016–septembrie 2026) are, pe
fiecare companie, prețul și capitalizarea la sfârșitul lunii; numărul de acțiuni = capitalizarea / prețul. Așa se văd
și răscumpărările anulate (fondurile EVER, INFINITY, LION, LONG, TRANSI își scad numărul de acțiuni aproape în fiecare
an) și emisiunile noi (ONE, BNET, ELGS, OIL), pe care istoricul prețurilor nu le-ar arăta.

- **Probele:** (1) numărul × prețul dă capitalizarea la ban, pe toate cele 3.888 de cifre citite; (2) pe 10 titluri,
  numărul din septembrie 2026 e același cu cel de azi de pe pagina bvb.ro (10 din 10; TLV, și cu API-ul brokerului);
  (3) de la o lună la alta, numărul se schimbă cât arată split-urile din istoricul prețurilor, cu 72 de excepții, toate
  arătate de program: răscumpărări, majorări de capital, plus diferențe sub 0,2% la ROCE (rotunjirea prețului).
- **O capcană găsită:** BVB trece acțiunile gratuite și split-urile în buletin cu întârziere. La M, prețul s-a
  împărțit la 6 în decembrie 2020, dar numărul de acțiuni s-a schimbat abia în februarie 2021; la SNP, 4 luni în
  2022; la ONE, 3 luni în 2024; la OIL, un an (aprilie 2022–martie 2023). În lunile acelea, capitalizarea din buletin
  e de câteva ori prea mică. Programul corectează cele 21 de luni cu saltul din istoricul prețurilor.
- **Lipsesc:** august și septembrie 2023 (tabelul e desenat, fără text: se ia luna dinainte) și lunile de dinainte ca
  o companie să intre pe piața principală (AROBS până în octombrie 2023).

Câte din cele 20 au, la sfârșitul fiecărui an, cifrele anului dinainte **publicate până atunci** și numărul de
acțiuni: 17, 18, 16, 17, 14, 17, 16, 18, 19 (2017–2025; AROBS 2022 are cifre, dar nu și numărul de acțiuni).

Strategia, cu aceste cifre: secțiunea „Acțiunile ieftine: valoarea”, mai sus. *(Pentru verificare: `src/mymoneylab/publicare.py`
și `src/mymoneylab/numar_actiuni.py`, cu regula, corecția și gardianul în capul lor; `tests/test_publicare.py`, 5
teste, `tests/test_numar_actiuni.py`, 8 teste; `py -m mymoneylab.publicare` (40 de pagini bvb.ro),
`py -m mymoneylab.numar_actiuni` (119 buletine, ~180 MB); datele în `date/piata/bvb/publicare.json` și
`date/piata/bvb/numar-actiuni.json`.)*

## Strategiile care există, explicate

Pentru fiecare: întâi ce este, pe larg, cu un exemplu; apoi de ce ar merge, ce o strică, ce a ieșit aici (cifrele, din
secțiunile măsurate de mai sus) și ce ar aduce unui scor de predicție (rezumatul de la sfârșit le pune împreună).
Studiile citate sunt ale altor burse; cifrele lor nu sunt ale BVB. Explicațiile despre „de ce” sunt cele obișnuite în
literatură, nu ceva măsurat aici.

### 1. Cumpăr și țin (un indice sau un coș)

Cumperi o dată și nu mai faci nimic: nu încerci să ghicești când urcă sau coboară bursa. Câștigul vine din două
surse: prețul, care urcă pe măsură ce companiile câștigă mai mult, și dividendele. Se poate face în trei feluri, toate
măsurate aici: **fondul TVBETETF** (o singură cumpărare îți dă cele 20 de acțiuni din BET, în proporțiile indicelui;
un fond tranzacționat la bursă, ETF), **un coș de acțiuni în părți egale** (de exemplu cele mai tranzacționate 5, câte
3.000 de lei fiecare) sau **cele 20 din BET cumpărate direct**, fiecare cu partea ei din indice.

E reperul tuturor celorlalte: o strategie activă are rost numai dacă, după costurile ei în plus, aduce mai mult decât
ținerea. Ținerea e și cea mai ieftină: pe 15.000 de lei, fondul costă 114 lei la cumpărare și vânzare (2 ordine), iar
impozitul pe câștig e 3%, fiindcă ții cel puțin un an (sub un an, 6%).

- **De ce ar merge:** majoritatea fondurilor care aleg activ acțiuni rămân în urma indicelui pe 10–15 ani
  (rapoartele SPIVA, S&P); costul se plătește o singură dată, iar impozitul e 3%.
- **Ce o strică:** prea puține companii cântăresc mult (BET e dominat de energie și bănci, care se mișcă împreună:
  corelația lor cu TVBETETF e 0,56–0,74, `docs/Corelatie-actiuni.md`); anii lungi pe minus (TEL în 2017–2019 și
  2021–2022).
- **Greșeala tipică:** cumperi după un an foarte bun și vinzi la prima scădere (cine tranzacționează des rămâne în urma
  celui care ține: Barber și Odean, 2000).
- **Ce a ieșit aici:** fondul, pe 108 perioade de 12 luni, a adus de obicei +16,6% și a trecut de 20% în 41% din ele,
  cu pierdere în 14% și cel mai rău an −9,5%; coșul celor mai tranzacționate 5, cu dividende, +19,4% și 47%. Pe anii
  noi (din 2022), fondul a trecut de 20% în 62% din perioade, cu cel mai rău an −2,5%, și nicio strategie activă
  încercată nu l-a depășit clar. Cele 20 cumpărate direct, cu ponderile BET: pe hârtie cu ~1–1,5 puncte pe an peste
  fond; cumpărate de-adevăratelea pe 15.000 de lei, cam tot atât sub.
- **În scor:** nu e un semnal, ci linia de comparație. Scorul trece numai dacă face mai bine decât ea, pe anii pe care
  nu s-a ales, după ordinele lui în plus.

### 2. Investiția în rate (aceeași sumă lunar)

În loc să pui 15.000 de lei deodată, pui, de exemplu, câte 1.500 în fiecare lună, zece luni, indiferent de preț
(„dollar-cost averaging”). Când prețul e jos, aceeași sumă cumpără mai multe unități; când e sus, mai puține; prețul
plătit în medie iese astfel aproape de media perioadei. Câștigul principal e liniștea: nu mai ai de ales ziua intrării
și nu regreți că ai cumpărat tot chiar înaintea unei căderi.

Ce pierzi: cât timp așteaptă, banii încă nepuși câștigă cel mult cât Fidelis, iar bursa urcă mai des decât coboară;
de aceea, banii puși toți de la început ies de cele mai multe ori înainte. Nu e o regulă despre ce cumperi, ci despre
cum intri; are sens mai ales când banii chiar vin lunar, din salariu.

- **De ce ar merge:** nu mai ai de ghicit momentul intrării; potrivită când banii vin lunar.
- **Ce o strică:** pe o piață care crește, banii puși toți de la început câștigă de cele mai multe ori (Vanguard,
  2012: în aproximativ două treimi din perioade); fiecare rată plătește 0,3 euro, ~0,1% la 1.500 de lei.
- **Ce a ieșit aici:** nemăsurată; se măsoară dacă adaugi bani lunar.
- **În scor:** nu e un semnal. Dacă banii vin lunar, rata e chiar momentul în care s-ar folosi scorul: la fiecare
  rată, cumperi ce arată el atunci.

### 3. Reechilibrarea (acțiuni ↔ Fidelis, sau între acțiuni)

Hotărăști o împărțire, de exemplu 70% acțiuni și 30% Fidelis, și o readuci la fel o dată pe an. Exemplu: din 10.000
de lei, 7.000 în acțiuni și 3.000 în Fidelis. După un an, acțiunile au urcat cu 30% (9.100 de lei), iar Fidelis a dat
7,7% (3.231): totalul e 12.331, iar acțiunile au ajuns ~74% din el. Ca să revii la 70%, vinzi acțiuni de ~468 de lei
și cumperi Fidelis. *(70% × 12.331 = 8.632; 9.100 − 8.632 = 468.)* Într-un an cu acțiunile în jos faci invers: vinzi
din Fidelis și cumperi acțiunile scăzute.

Câștigul nu vine dintr-o predicție, ci dintr-o disciplină: vinzi automat ce a urcat, cumperi ce a scăzut, iar riscul
(cât din bani poate cădea odată cu bursa) rămâne cel ales de tine. Merge cel mai bine când piața urcă și coboară pe
rând; pe o creștere lungă, fără întoarceri, rămâi în urma celui care a lăsat acțiunile să crească.

- **De ce ar merge:** vinzi ce a urcat, cumperi ce a scăzut; riscul rămâne constant.
- **Ce o strică:** pe un trend lung vinzi câștigătorii prea devreme; fiecare mutare costă ~0,9% la acțiuni și
  impozit pe câștig.
- **Ce a ieșit aici:** partea Fidelis e deja măsurată în v1; amestecul acțiuni–Fidelis, nemăsurat. Înrudită, partea
  sigură (la 4, mai jos) compară cele două, fără amestec.
- **În scor:** nu e un semnal, ci regula care hotărăște cât din bani ascultă de scor (partea pe acțiuni) și cât stă
  în Fidelis.

### 4. Acțiunile cu dividende mari

Randamentul dividendului (dividend yield) e dividendul plătit în ultimele 12 luni împărțit la prețul acțiunii: o
acțiune de 10 lei care a dat 1 leu are 10%. Strategia cumpără, dintre cele 20 de acțiuni mari, pe cele cu randamentul
cel mai mare, pe ideea că o companie care împarte mult din profit e de obicei matură, stabilă și ieftină față de ce
câștigă. La BVB, companiile de stat (SNP, SNG, TGN, SNN, TEL) și băncile au plătit mult; plățile se adună în mai–iulie.

Două lucruri de știut. Dividendul nu e un câștig peste preț: în ziua ex (prima zi în care cine cumpără nu mai primește
dividendul) prețul scade cu cam cât dividendul, deci câștigul se judecă numai cu tot cu prețul. Iar un randament foarte
mare poate fi un semn rău: prețul a căzut fiindcă piața se așteaptă ca dividendul să fie tăiat. O variantă e partea
sigură: nu randamentul cel mai mare, ci cel mai constant, adică acțiunile care au bătut inflația cu dividendele în cei
mai mulți din ultimii 3 ani.

- **De ce ar merge:** la BVB, companiile de stat și cele mari au plătit dividende mari; venitul vine fără să vinzi.
- **Ce o strică:** dividendul se poate tăia (la companiile de stat, decizie politică); prețul scade în data ex cu cam
  cât dividendul; impozitul (16%) și comisionul (1%) iau din el. „Dogs of the Dow” și-a pierdut avantajul după risc,
  costuri și impozit (McQueen, Shields și Thorley, 1997).
- **Ce a ieșit aici:** varianta aleasă pe anii vechi (5 acțiuni, schimbate la 6 luni) a ieșit pe anii noi sub fond și
  sub coșuri (peste 20% în 55% din perioade față de 62% la fond; câștigul obișnuit +22,4% față de +26,9%); cea cu 10
  acțiuni ținute tot anul, lângă fond (+28,5%, cel mai rău an −4,1%). Partea sigură: de obicei +21,9%, pe pierdere în
  3 din 63 de perioade, mai liniștită decât fondul, dar sub el la câștigul obișnuit (+26,6%). Dividendele singure au
  dat cât Fidelis, din 2022, la numai 2–5 din cele 20 pe an.
- **În scor:** două semnale: randamentul dividendului pe 12 luni (cu corecția pentru split-uri) și constanța lui
  (în câți din ultimii 3 ani a bătut inflația, de la 0 la 3).

### 5. Valoarea (acțiuni ieftine față de profit sau de averea netă)

Compari prețul unei companii cu ce câștigă sau cu ce are. **P/E** (prețul față de profit): cât plătești pentru un leu
de profit pe an; P/E 8 înseamnă că, la profitul de azi, compania își câștigă prețul de pe bursă în 8 ani. **P/BV**
(prețul față de averea netă, adică valoarea contabilă): cât plătești pentru un leu din ce i-ar rămâne companiei după
ce și-ar plăti toate datoriile; P/BV 0,5 înseamnă 50 de bani pe leu. Strategia cumpără acțiunile cu P/E sau P/BV cel mai
mic, pe ideea că prețul revine, cu timpul, spre ce valorează compania.

Explicațiile obișnuite sunt două: fie acțiunile ieftine sunt mai riscante și câștigul în plus e plata riscului, fie
investitorii fug de companiile cu vești proaste mai mult decât merită. Capcana: unele sunt ieftine pe drept (afacerea
decade, sau profitul de anul trecut a fost o întâmplare). Cifrele trebuie să fie cele publicate până în ziua deciziei;
aici, profitul unui an se folosește numai după ziua raportului anual.

- **De ce ar merge:** acțiunile ieftine au adus în trecut ceva mai mult (Fama și French, 1992); la BVB, fondurile
  închise (FP, fostele SIF-uri) s-au vândut sub valoarea averii lor.
- **Ce o strică:** „capcana valorii”: e ieftină pentru că afacerea merge prost; pe bursa americană, valoarea a rămas
  în urmă ani la rând (2007–2020); cifrele trebuie să fie cele publicate atunci, nu cele corectate după.
- **Ce a ieșit aici:** 12 variante. Aleasă pe anii vechi, 5 acțiuni după P/E, ținute tot anul: pe anii noi peste 20% în
  62% din perioade, cât fondul, dar câștigul obișnuit +24,5%, sub toate reperele, și cel mai rău an −17,5% față de
  −2,5%. P/BV, sub P/E pe anii vechi, a ieșit peste el pe cei noi (nu se poate alege acum: regula 4). Se aleg mai ales
  fondurile (fostele SIF-uri), energia statului și băncile.
- **În scor:** inversele, profitul față de preț (E/P) și averea netă față de preț (B/P): mai mare înseamnă mai ieftin,
  iar o companie cu pierdere iese cu E/P negativ, nu cu un P/E care ar părea mic.

### 6. Câștigătorii recenți (momentum)

Cumperi acțiunile care au urcat cel mai mult în ultimele luni și le ții până când altele le iau locul. Exemplu: la
sfârșitul lunii ordonezi cele 20 după câștigul din ultimele 12 luni, cumperi primele 5 în părți egale, iar peste 4
luni refaci lista: ce a ieșit din primele 5 vinzi, ce a intrat cumperi.

Explicația obișnuită: veștile bune intră în preț treptat, nu dintr-odată, iar cei care cumpără după ce văd creșterea
o prelungesc. Merge cât piața ține o direcție și se strică brusc la întoarceri, când câștigătorii de ieri cad cel mai
tare. Costul e dușmanul ei: fiecare schimbare înseamnă o vânzare și o cumpărare (~0,9%), plus 6% impozit pe câștigul
ținut sub un an.

- **De ce ar merge:** pe bursa americană, câștigătorii pe 3–12 luni au continuat să câștige în lunile următoare
  (Jegadeesh și Titman, 1993); la fel în Europa (Rouwenhorst, 1998), mai slab pe piețele mici (Rouwenhorst, 1999).
- **Ce o strică:** prăbușiri bruște când piața se întoarce (Daniel și Moskowitz, 2016); costurile: la ~0,9% pe o
  cumpărare plus o vânzare și 6% impozit sub un an, o schimbare lunară costă mai mult decât dă Fidelis (12 × 0,9% ≈
  10,8% pe an din suma mutată).
- **Ce a ieșit aici:** 30 de variante. Aleasă pe anii vechi (5 acțiuni, după ultimele 12 luni, schimbate la 4 luni):
  pe anii noi câștigul obișnuit +29,0%, dar pe pierdere în 21% din perioade și cel mai rău an −29,1%; cea cu 10
  acțiuni, lângă fond (+30,6%, cel mai rău an −13,6%, ~29 de ordine pe an). Pe anii noi aproape orice variantă a ieșit
  bine, pe cei vechi cele cu 10 acțiuni au avut +7,7% … +14,6%: rezultatul ține mai mult de perioadă decât de regulă.
- **În scor:** câștigul cu dividende din ultimele 6 și 12 luni.

### 7. Urmărirea trendului (media mobilă)

Media mobilă pe 10 luni e media prețurilor de la sfârșitul ultimelor 10 luni; în fiecare lună se mută cu o lună. La
sfârșitul fiecărei luni te uiți dacă prețul e peste medie (bursa urcă) sau sub ea (coboară). Peste: rămâi în fond.
Sub: vinzi și ții banii în Fidelis sau în cont, până când prețul trece înapoi peste medie.

Nu încearcă să prezică cât câștigi, ci să te scoată din căderile lungi, când bursa coboară luni la rând. Prețul
plătit: pe o piață care urcă și coboară fără direcție, regula iese după o scădere și intră după o creștere, adică
vinde jos și cumpără sus, cu cost de fiecare dată.

- **De ce ar merge:** Faber (2007); Moskowitz, Ooi și Pedersen (2012). Câștigul ei principal e o cădere mai mică, nu
  un câștig mai mare.
- **Ce o strică:** pe o piață fără direcție intri sus și ieși jos, și plătești de fiecare dată; într-un an ca
  ultimul rămâi în urma ținerii.
- **Ce a ieșit aici:** pe TVBETETF, aleasă media pe 10 luni: a câștigat mai puțin decât ținerea și pe anii vechi, și
  pe cei noi; pe cei noi a pierdut mai des (19% din perioade față de 6%), pentru că a ieșit din fond chiar înaintea
  anilor +34% (2023) și +52% (2025).
- **În scor:** cât e prețul peste sau sub media lui (prețul / media pe 10 luni − 1); pe fond, ca semn al „vremii” pe
  toată bursa, nu ca alegere între acțiuni.

### 8. Cumpăr ce a scăzut mult (întoarcerea la medie)

Opusul momentumului, pe alt orizont. Pe termen scurt (o săptămână, o lună), acțiunile care au căzut cel mai mult tind
să revină puțin, fiindcă vânzătorii grăbiți împing prețul prea jos; pe termen lung (3–5 ani), cei mai mari perdanți au
ieșit uneori mai bine decât câștigătorii, fiindcă piața exagerase pesimismul. Exemplu: la sfârșitul lunii cumperi cele
3 din cele 20 care au scăzut cel mai mult în luna aceea și le vinzi peste o lună.

La BVB, capcana e diferența dintre prețul de cumpărare și cel de vânzare din piață (bid-ask): la o acțiune
tranzacționată rar, ultimul preț poate fi o vânzare la prețul oferit de cumpărători (bid), iar „revenirea” de a doua
zi o cumpărare la prețul cerut de vânzători (ask), mai sus, fără ca valoarea să se fi schimbat. Pe hârtie arată
câștig; în cont, diferența ai plăti-o tu.

- **De ce ar merge:** piața exagerează pe termen scurt (Jegadeesh, 1990; Lehmann, 1990); pe termen lung, De Bondt și
  Thaler (1985).
- **Ce o strică:** la acțiunile puțin tranzacționate, o parte din „revenire” e doar saltul bid-ask; câștigul pe
  tranzacție e mic față de ~0,9% costuri; pe termen lung, „perdantul” poate fi o firmă care chiar decade.
- **Ce a ieșit aici:** nemăsurată; vine numai după ce diferența bid-ask e măsurată pe acțiuni (ca la Fidelis,
  `registru.py`).
- **În scor:** câștigul din ultima lună, cu semnul întors (mai mult a scăzut, mai sus în clasament), tot numai după
  bid-ask.

### 9. Analiza tehnică clasică (formațiuni, RSI, MACD, suport și rezistență)

Citește graficul prețului, în căutarea unor forme care s-ar repeta. Câteva unelte: **RSI** (indicele forței relative)
compară, pe ultimele ~14 zile, creșterile medii cu scăderile medii, pe o scară de la 0 la 100; peste 70 se zice că
acțiunea e „supracumpărată”, sub 30 „supravândută”. **MACD** e diferența dintre două medii ale prețului, una scurtă (12
zile) și una lungă (26), cu semnal când ea trece peste sau sub propria medie pe 9 zile. **Suportul și rezistența** sunt
prețuri la care acțiunea s-a oprit înainte din coborâre, respectiv din urcare; **formațiunile** („cap și umeri”,
„triunghi”) sunt forme ale graficului.

Problema nu e că n-ar merge niciodată, ci că sunt sute de reguli, fiecare cu numerele ei (14 zile sau 10? pragul 70
sau 80?): pe orice trecut, una iese bine întâmplător. Formele cu temei, trendul și momentumul, sunt deja măsurate la 6
și 7.

- **De ce ar merge:** câteva reguli simple au mers pe indicele Dow Jones între 1897 și 1986 (Brock, Lakonishok și
  LeBaron, 1992).
- **Ce o strică:** după ce se ține seama de câte reguli s-au încercat, avantajul celei mai bune dispare, iar după 1987
  nu mai există (Sullivan, Timmermann și White, 1999). Cu sute de indicatori, unul iese mereu bine pe trecut.
- **Ce a ieșit aici:** netestată; nu se testează fără o ipoteză scrisă înainte.
- **În scor:** nimic, din același motiv.

### 10. Economia, dobânda BNR, politica și sectoarele

Nu alege acțiuni după grafic sau după bilanț, ci după ce se întâmplă în jur. Când dobânda BNR e mare, băncile câștigă
mai mult din diferența dintre dobânda la credite și cea la depozite, iar companiile cu datorii multe și imobiliarele
plătesc mai mult; tot atunci și Fidelis dă mai mult, deci concurează mai tare cu acțiunile. Energia depinde de prețul
petrolului, al gazului și al curentului, dar și de taxele și plafoanele statului. La BVB, statul e acționar majoritar
la o mare parte din BET, deci o decizie politică (o taxă, o politică de dividende) mișcă direct prețul.

Greutatea: evenimentele sunt puține, deci o legătură găsită pe ele poate fi întâmplătoare, iar piața se mișcă de
obicei înaintea anunțului, după ce se așteaptă, nu după ce se anunță.

- **La BVB:** statul e acționar majoritar la o mare parte din BET (energia, utilitățile). Riscul politic e direct:
  supraimpozitarea și plafonarea prețurilor la energie din 2022, politica de dividende, numirile (de verificat pe
  surse înainte de folosire). Evenimente: listarea Hidroelectrica (iulie 2023), promovarea României la FTSE Russell
  (de verificat data și efectul).
- **Ce o strică:** prea puține evenimente: dobânda BNR s-a schimbat de 20 de ori din 2016 (`docs/Actiuni-ETF.md`),
  deci nicio legătură sigură; piața anticipează anunțul.
- **Ce a ieșit aici:** descriptiv, fără regulă de tranzacționare.
- **În scor:** cel mult ca „vreme”, la fel pentru toate acțiunile (de exemplu dobânda Fidelis de azi, pragul sub care
  o acțiune n-are rost); nu ca alegere între ele.

### 11. Fond plus parte activă

Împarți banii în două: o parte stă în fond, ținută (nucleul), iar restul urmează o strategie activă (aici, momentumul
ales la 6). Exemplu: din 15.000 de lei, 4.500 (30%) în TVBETETF și 10.500 în 5 acțiuni alese după câștigul din
ultimele 12 luni, schimbate la 4 luni. Dacă partea activă merge, iei o parte din câștigul ei; dacă nu, nucleul face
pierderea mai mică decât la momentum singur.

E un compromis, nu o strategie nouă: câștigul și anii răi stau între ale celor două părți, aproape în proporția
banilor. Folosește cu adevărat numai dacă cele două părți greșesc în ani diferiți.

- **Ce a ieșit aici:** 6 variante; aleasă 30% în fond + 5 acțiuni după momentum. Pe anii noi, peste 20% în 60% din
  perioade față de 62% la fond, pe pierdere în 13% față de 6%, cel mai rău an −20,2% față de −2,5%; față de momentum
  singur, pierderile au scăzut de la 21% la 13% din perioade, cu același câștig obișnuit.
- **În scor:** forma în care s-ar folosi: o parte în fond, restul după scor; cât merge în partea activă e o alegere
  de risc, a ta.

### Cum s-ar combina strategiile într-un scor de predicție (schiță, nemăsurată)

Scopul proiectului e un algoritm care, la o dată anume, spune pentru fiecare acțiune cât de probabil e să aducă ținta
în următoarele 12 luni. Strategiile de mai sus nu sunt concurente între ele, ci surse de semnale: fiecare privește
acțiunea din altă parte (prețul trecut, dividendul, profitul, bursa din jur). Ce urmează descrie cum s-ar pune
împreună; nimic din el nu e măsurat, iar nicio cifră de aici nu e un rezultat.

**Ce se prezice.** Pentru fiecare din cele 20 (cele mai tranzacționate în anul dinainte), la sfârșitul fiecărei luni:
ținută 12 luni, va aduce peste 20% net, minimul țintei? Răspunsul poate fi o probabilitate (de la 0 la 1) sau numai
o ordine (care e mai aproape de țintă), din care se cumpără primele.

**Semnalele, din strategiile care se pot măsura:**

| semnalul | din strategia | cum se socotește | ce a arătat strategia singură |
|---|---|---|---|
| câștigul recent | 6, momentum | câștigul cu dividende din ultimele 6 și 12 luni | pe anii noi lângă fond, cu ani răi mai adânci |
| trendul | 7, media mobilă | prețul / media pe 10 luni − 1 | pe fond, sub ținere |
| randamentul dividendului | 4, dividende | dividendele din ultimele 12 luni / prețul | sub fond sau lângă el |
| constanța dividendului | 4, partea sigură | în câți din ultimii 3 ani a bătut inflația (0–3) | mai liniștită decât fondul, sub el la câștig |
| ieftinătatea | 5, valoarea | profitul / prețul (E/P), averea netă / prețul (B/P) | lângă fond, cu ani răi mai adânci |
| scăderea recentă | 8, întoarcerea | câștigul din ultima lună, cu semnul întors | nemăsurată (după bid-ask) |
| vremea pe bursă | 7 și 10 | trendul fondului, dobânda Fidelis | la fel pentru toate acțiunile |

Lichiditatea nu e un semnal, ci o condiție: în scor intră numai ce se poate cumpăra la suma ta în ziua aceea.
Strategiile 1, 2, 3 și 11 nu dau semnale; ele spun cum se folosește scorul (reperul, ritmul, partea din bani).
Strategia 9 nu intră fără o ipoteză scrisă înainte.

**Cum se pun împreună.** Semnalele au unități diferite (un procent de câștig, un raport profit/preț), deci întâi
fiecare devine un loc în clasament: printre cele 20, cea mai bună primește 1, cea mai slabă 0 (rangul). Scorul unei
acțiuni = suma rangurilor ei, fiecare înmulțit cu ponderea semnalului. Ponderile se scot din cifre, nu din preferințe,
ca la scorul Fidelis (deciziile închise (private), 3.11.2026), și cu aceeași regulă ca strategiile: se aleg pe perioadele
care încep înainte de 2022, după criteriul (c) (cele mai bune 5 după scor trec de 20% cel mai des, fără să piardă mai
des decât piața ținută), apoi se verifică, neschimbate, pe cele din 2022. Varianta statistică a aceluiași lucru e o
regresie logistică: o formulă care transformă suma ponderată într-o probabilitate, potrivită pe întrebarea „a trecut
de 20%, da sau nu?”.

**Ce spun deja măsurătorile, înainte de orice scor:**

- **Niciun semnal singur n-a bătut clar fondul ținut pe anii noi.** Un scor poate ajuta numai dacă semnalele greșesc
  în ani diferiți, astfel încât unul acoperă golul altuia; asta se măsoară, nu se presupune.
- **Semnalele se suprapun.** Dividendele mari și profitul mare față de preț aleg aceleași companii (SNP, SNG, TGN,
  SNN, BRD, TLV, în listele de la 4 și 5), deci adunate nu aduc de două ori informație, ci o numără de două ori.
- **Datele sunt puține.** 83 de perioade lunare din 2019 înseamnă ~7 ani diferiți (perioadele se suprapun 11 luni din
  12), iar alegerea se face numai pe 3 (2019–2021). Cu cât sunt mai multe semnale și ponderi, cu atât ele învață mai
  mult întâmplarea acelor 3 ani; câte semnale intră e deci o alegere de făcut înainte de rulare.
- **Reperul rămâne ținerea.** Scorul se judecă la fel ca strategiile: pe anii noi, de câte ori trece de 20% și de câte
  ori pierde, după ordinele lui, față de fondul ținut (62% și 6% din perioade).
- **Variantele scorului (ce semnale, ce ponderi) se scriu și se comit înainte de rulare** (regula 4), cu numărul lor
  lângă cifră.

## Greșelile comune, valabile pentru toate

- **Prea multe încercări pe același trecut:** cu destule variante, una iese bine din întâmplare (Bailey, Borwein,
  López de Prado și Zhu, 2014). Regula 4.
- **Numai supraviețuitorii:** acțiunile de azi (regula 6).
- **Privirea în viitor:** decizia luată pe prețul de închidere și executată la același preț; cifrele companiilor
  corectate după publicare. Regula 5.
- **Costurile uitate:** pe BVB, ~0,9% pe o cumpărare plus o vânzare, și acțiuni care nu se pot cumpăra la suma dorită.
- **Un singur ciclu:** 10 ani de BVB, mai ales de creștere; o strategie care merge numai la creștere arată ca ținerea,
  cu mai multe costuri.
- **Ultimul an:** +53% pe TVBETETF e exact momentul în care strategiile „care au mers” atrag bani.

## Ordinea măsurătorilor

1. Reperele: fondul ținut, coșurile egale, Fidelis: **făcute**.
2. Urmărirea trendului pe fond (7): **făcută**.
3. Câștigătorii recenți (6): **făcută**, cu dividende și cu schimbarea la 1–6 luni.
4. Fond plus parte activă (11): **făcută**.
5. Dividendele (4): **făcută** (strategia, 6 variante, și comparația cu inflația).
6. Dividendele față de Fidelis (ideea ta, 8.11.2026): **făcută** (SNP și FP în toți anii, restul rar din 2022).
7. Valoarea (5), cu toate cele 20 din BET: **făcută** (12 variante; cifrele din formularele MF, ale băncilor și ale
   DIGI și PE, cu ziua publicării și numărul de acțiuni pe luni).
8. Cele 20 din BET ținute direct, față de fond (ideea ta, (4)): **făcută** (părți egale și ponderile BET, din indicele
   BET-TR al buletinului BVB; proba pe ponderile oficiale din 2025–2026).
9. Partea sigură: Fidelis sau 5 acțiuni cu dividende constante (ideea ta, (3)): **făcută** (o regulă, comisă
   înainte de rulare; cele 5 cel puțin cât Fidelis în 54 din 63 de perioade, pe pierdere în 3).
10. Cumpăr ce a scăzut mult (8), după diferența bid-ask pe acțiuni.
11. Economia și dobânda BNR (10), descriptiv.

Fiecare intră în aceleași tabele, cu aceleași reguli, marcată „exercițiu, netestat” până trece verificarea pe anii pe
care nu s-a ales.

## Anexa: tabelele complete

### Câștigătorii recenți, toate cele 30 de variante, pe toate cele 83 de perioade

Fiecare rând: câte acțiuni ții, după câștigul din câte luni le alegi și cât de des refaci alegerea.

| câte acțiuni | alese după câștigul din | schimbate | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an | cumpărări și vânzări pe an |
|---|---|---|---|---|---|---|---|---|---|
| coșul celor 20, părți egale | — | deloc, ținute 12 luni | 22% | 35% | 48% | 37% | +18,5% | −20,7% | 40 |
| coșul celor 5, părți egale | — | deloc, ținute 12 luni | 20% | 30% | 58% | 41% | +24,5% | −16,6% | 10 |
| 5 | ultimele 3 luni | în fiecare lună | 22% | 35% | 47% | 37% | +17,6% | −20,8% | ~58 |
| 5 | ultimele 3 luni | la 2 luni | 14% | 23% | 59% | 45% | +28,1% | −13,5% | ~36 |
| 5 | ultimele 3 luni | la 3 luni | 14% | 28% | 55% | 46% | +27,2% | −19,6% | ~30 |
| 5 | ultimele 3 luni | la 4 luni | 13% | 30% | 59% | 47% | +26,9% | −14,2% | ~23 |
| 5 | ultimele 3 luni | la 6 luni | 17% | 25% | 64% | 45% | +26,5% | −18,4% | ~17 |
| 5 | ultimele 6 luni | în fiecare lună | 10% | 24% | 57% | 45% | +28,1% | −14,0% | ~39 |
| 5 | ultimele 6 luni | la 2 luni | 7% | 18% | 61% | 51% | +30,4% | −14,6% | ~29 |
| 5 | ultimele 6 luni | la 3 luni | 7% | 20% | 63% | 52% | +30,3% | −24,0% | ~24 |
| 5 | ultimele 6 luni | la 4 luni | 10% | 22% | 59% | 52% | +30,9% | −16,7% | ~21 |
| 5 | ultimele 6 luni | la 6 luni | 7% | 25% | 59% | 48% | +29,3% | −27,2% | ~17 |
| 5 | ultimele 12 luni | în fiecare lună | 16% | 27% | 55% | 41% | +25,8% | −21,0% | ~28 |
| 5 | ultimele 12 luni | la 2 luni | 16% | 31% | 54% | 43% | +26,8% | −30,5% | ~23 |
| 5 | ultimele 12 luni | la 3 luni | 13% | 25% | 58% | 47% | +26,6% | −28,1% | ~20 |
| 5 | ultimele 12 luni | la 4 luni | 17% | 25% | 57% | 47% | +27,5% | −34,9% | ~18 |
| 5 | ultimele 12 luni | la 6 luni | 18% | 28% | 54% | 48% | +26,2% | −36,0% | ~15 |
| 10 | ultimele 3 luni | în fiecare lună | 20% | 30% | 49% | 42% | +19,3% | −19,3% | ~78 |
| 10 | ultimele 3 luni | la 2 luni | 14% | 28% | 51% | 45% | +21,1% | −19,0% | ~57 |
| 10 | ultimele 3 luni | la 3 luni | 16% | 30% | 52% | 45% | +24,9% | −17,1% | ~47 |
| 10 | ultimele 3 luni | la 4 luni | 14% | 31% | 52% | 43% | +22,6% | −22,4% | ~38 |
| 10 | ultimele 3 luni | la 6 luni | 13% | 33% | 53% | 45% | +23,8% | −19,8% | ~30 |
| 10 | ultimele 6 luni | în fiecare lună | 8% | 28% | 54% | 41% | +25,2% | −16,3% | ~57 |
| 10 | ultimele 6 luni | la 2 luni | 8% | 28% | 54% | 46% | +26,4% | −15,9% | ~43 |
| 10 | ultimele 6 luni | la 3 luni | 13% | 28% | 55% | 45% | +25,7% | −15,3% | ~38 |
| 10 | ultimele 6 luni | la 4 luni | 12% | 28% | 55% | 47% | +24,9% | −16,4% | ~35 |
| 10 | ultimele 6 luni | la 6 luni | 12% | 27% | 55% | 45% | +21,5% | −17,1% | ~29 |
| 10 | ultimele 12 luni | în fiecare lună | 20% | 31% | 51% | 42% | +21,1% | −22,3% | ~47 |
| 10 | ultimele 12 luni | la 2 luni | 14% | 30% | 53% | 42% | +24,2% | −23,4% | ~39 |
| 10 | ultimele 12 luni | la 3 luni | 13% | 30% | 53% | 45% | +23,7% | −24,2% | ~34 |
| 10 | ultimele 12 luni | la 4 luni | 12% | 31% | 54% | 45% | +24,5% | −23,8% | ~31 |
| 10 | ultimele 12 luni | la 6 luni | 17% | 28% | 55% | 42% | +26,0% | −25,3% | ~27 |

### Fond plus parte activă, toate cele 6 variante

Pe anii vechi (36 de perioade din 2019–2021):

| înainte de 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| TVBETETF ținut | 25% | 42% | 39% | 33% | +11,0% | −9,5% |
| coșul celor 20, ținut | 39% | 56% | 36% | 31% | +3,6% | −20,7% |
| 30% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 11% | 28% | 53% | 36% | +21,5% | −27,4% |
| 50% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 11% | 36% | 47% | 36% | +17,9% | −22,3% |
| 70% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 17% | 36% | 42% | 36% | +14,4% | −17,2% |
| 30% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 22% | 44% | 42% | 36% | +11,4% | −15,0% |
| 50% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 25% | 44% | 39% | 36% | +11,7% | −13,3% |
| 70% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 22% | 47% | 39% | 36% | +11,8% | −12,0% |

Pe anii noi (47 de perioade din 2022):

| din 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| TVBETETF ținut | 6% | 21% | 62% | 45% | +26,9% | −2,5% |
| coșul celor 20, ținut | 9% | 19% | 57% | 43% | +25,9% | −9,6% |
| 30% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 13% | 30% | 60% | 47% | +28,8% | −20,2% |
| 50% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 11% | 28% | 60% | 49% | +28,7% | −14,7% |
| 70% în fond, restul în 5 acțiuni alese după câștigul din ultimele 12 luni, schimbate la 4 luni | 11% | 28% | 57% | 49% | +28,5% | −8,9% |
| 30% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 4% | 19% | 62% | 49% | +29,6% | −9,1% |
| 50% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 6% | 19% | 62% | 49% | +28,5% | −6,8% |
| 70% în fond, restul în 10 acțiuni alese după câștigul din ultimele 6 luni, schimbate la 6 luni | 6% | 19% | 62% | 47% | +27,7% | −4,4% |

### Acțiunile cu dividende mari, toate cele 6 variante

Pe toate cele 83 de perioade:

| acțiunile cu cele mai mari dividende din ultimele 12 luni | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an | cumpărări și vânzări pe an |
|---|---|---|---|---|---|---|---|
| coșul celor 20, ținut | 22% | 35% | 48% | 37% | +18,5% | −20,7% | 40 |
| coșul celor 5, ținut | 20% | 30% | 58% | 41% | +24,5% | −16,6% | 10 |
| TVBETETF ținut | 14% | 30% | 52% | 40% | +21,5% | −9,5% | 2 |
| 5 acțiuni, schimbate la 3 luni | 24% | 39% | 48% | 34% | +18,4% | −29,0% | ~17 |
| 5 acțiuni, schimbate la 6 luni | 23% | 35% | 49% | 36% | +20,0% | −25,4% | ~13 |
| 5 acțiuni, ținute tot anul | 18% | 30% | 51% | 40% | +20,5% | −23,4% | 10 |
| 10 acțiuni, schimbate la 3 luni | 23% | 37% | 47% | 31% | +16,6% | −18,9% | ~28 |
| 10 acțiuni, schimbate la 6 luni | 23% | 36% | 46% | 35% | +17,4% | −21,1% | ~24 |
| 10 acțiuni, ținute tot anul | 14% | 29% | 51% | 33% | +20,3% | −19,2% | ~20 |

Pe anii vechi (36 de perioade din 2019–2021):

| înainte de 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| coșul celor 20, ținut | 39% | 56% | 36% | 31% | +3,6% | −20,7% |
| TVBETETF ținut | 25% | 42% | 39% | 33% | +11,0% | −9,5% |
| 5 acțiuni, schimbate la 3 luni | 33% | 53% | 39% | 28% | +7,3% | −29,0% |
| 5 acțiuni, schimbate la 6 luni | 33% | 50% | 42% | 31% | +7,8% | −25,4% |
| 5 acțiuni, ținute tot anul | 28% | 44% | 39% | 28% | +9,1% | −23,4% |
| 10 acțiuni, schimbate la 3 luni | 36% | 58% | 33% | 14% | +3,9% | −18,9% |
| 10 acțiuni, schimbate la 6 luni | 39% | 58% | 33% | 19% | +4,5% | −21,1% |
| 10 acțiuni, ținute tot anul | 28% | 50% | 33% | 14% | +7,2% | −19,2% |

### Acțiunile ieftine (valoarea), toate cele 12 variante

Pe toate cele 83 de perioade:

| acțiunile cele mai ieftine față de averea netă (P/BV) sau de profit (P/E) | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an | cumpărări și vânzări pe an |
|---|---|---|---|---|---|---|---|
| coșul celor 20, ținut | 22% | 35% | 48% | 37% | +18,5% | −20,7% | 40 |
| coșul celor 5, ținut | 20% | 30% | 58% | 41% | +24,5% | −16,6% | 10 |
| TVBETETF ținut | 14% | 30% | 52% | 40% | +21,5% | −9,5% | 2 |
| 5 acțiuni după P/BV, schimbate la 3 luni | 20% | 27% | 49% | 30% | +19,9% | −20,6% | ~16 |
| 5 acțiuni după P/BV, schimbate la 6 luni | 16% | 24% | 53% | 33% | +21,2% | −10,8% | ~13 |
| 5 acțiuni după P/BV, ținute tot anul | 11% | 20% | 51% | 37% | +21,6% | −10,7% | ~10 |
| 10 acțiuni după P/BV, schimbate la 3 luni | 16% | 33% | 52% | 35% | +21,6% | −19,8% | ~27 |
| 10 acțiuni după P/BV, schimbate la 6 luni | 16% | 31% | 52% | 36% | +20,5% | −18,2% | ~23 |
| 10 acțiuni după P/BV, ținute tot anul | 16% | 30% | 54% | 35% | +21,9% | −16,0% | ~20 |
| 5 acțiuni după P/E, schimbate la 3 luni | 28% | 45% | 45% | 33% | +13,3% | −23,8% | ~19 |
| 5 acțiuni după P/E, schimbate la 6 luni | 25% | 35% | 46% | 36% | +14,4% | −22,9% | ~14 |
| 5 acțiuni după P/E, ținute tot anul | 20% | 30% | 52% | 36% | +22,5% | −20,8% | ~10 |
| 10 acțiuni după P/E, schimbate la 3 luni | 23% | 35% | 45% | 33% | +16,1% | −19,0% | ~29 |
| 10 acțiuni după P/E, schimbate la 6 luni | 18% | 36% | 48% | 37% | +16,6% | −18,2% | ~24 |
| 10 acțiuni după P/E, ținute tot anul | 13% | 33% | 53% | 40% | +22,1% | −14,9% | ~20 |

Pe anii vechi (36 de perioade din 2019–2021):

| înainte de 2022 | pe pierdere | sub Fidelis | peste 20% | peste 30% | câștigul obișnuit | cel mai rău an |
|---|---|---|---|---|---|---|
| coșul celor 20, ținut | 39% | 56% | 36% | 31% | +3,6% | −20,7% |
| coșul celor 5, ținut | 33% | 42% | 50% | 33% | +20,7% | −16,6% |
| TVBETETF ținut | 25% | 42% | 39% | 33% | +11,0% | −9,5% |
| 5 acțiuni după P/BV, schimbate la 3 luni | 39% | 44% | 28% | 8% | +12,3% | −20,6% |
| 5 acțiuni după P/BV, schimbate la 6 luni | 28% | 42% | 31% | 11% | +14,2% | −10,8% |
| 5 acțiuni după P/BV, ținute tot anul | 25% | 33% | 33% | 19% | +15,3% | −10,7% |
| 10 acțiuni după P/BV, schimbate la 3 luni | 31% | 53% | 28% | 17% | +5,0% | −19,8% |
| 10 acțiuni după P/BV, schimbate la 6 luni | 28% | 56% | 31% | 17% | +6,9% | −18,2% |
| 10 acțiuni după P/BV, ținute tot anul | 28% | 56% | 31% | 19% | +7,4% | −16,0% |
| 5 acțiuni după P/E, schimbate la 3 luni | 28% | 50% | 39% | 25% | +8,7% | −23,8% |
| 5 acțiuni după P/E, schimbate la 6 luni | 31% | 44% | 36% | 31% | +10,8% | −22,9% |
| 5 acțiuni după P/E, ținute tot anul | 31% | 39% | 39% | 25% | +11,3% | −20,8% |
| 10 acțiuni după P/E, schimbate la 3 luni | 33% | 53% | 28% | 14% | +3,5% | −19,0% |
| 10 acțiuni după P/E, schimbate la 6 luni | 28% | 53% | 33% | 22% | +6,6% | −18,2% |
| 10 acțiuni după P/E, ținute tot anul | 25% | 50% | 33% | 25% | +6,6% | −14,9% |
