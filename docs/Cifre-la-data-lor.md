# Cifrele companiilor „la data lor”

*Pasul 2 al planului v2, punctul 2 (un document de lucru privat). Început pe 12.11.2026.*

**Ce înseamnă, în cuvinte obișnuite.** O predicție făcută într-o zi trecută poate folosi numai ce se știa în ziua
aceea. Cifrele unei companii pe anul A (averea netă, profitul, datoriile) se află abia când compania își publică
raportul, de obicei în aprilie anul următor. Până atunci, în calcul intră cifrele anului de dinainte. Ziua publicării o
dă deja `publicare.py`, pentru averea netă și profit. Aici se adaugă **datoriile**, pentru gradul de îndatorare
(notița autorului, 12.11.2026), apoi P/E-ul istoric.

## Planul măsurătorii: gradul de îndatorare (comis înaintea rulării, 12.11.2026)

**Ce se măsoară.** Gradul de îndatorare = (datoriile pe cel mult un an + datoriile pe mai mult de un an) / averea
netă, toate din formularul 10 al Ministerului Finanțelor (bilanțul), pe sfârșitul anului. Cu cuvinte: câți lei
datorează compania pentru fiecare leu al acționarilor. Sursa și anii sunt cei din `fundamentale_mf` (40 de acțiuni,
2016–2025).

**Ce se citește** (extinderea lui `fundamentale_mf.din_texte`):
- D = rândul „TOTAL (rd. …)” care urmează primul după titlul „D. DATORII: SUMELE CARE TREBUIE PLĂTITE ÎNTR-O PERIOADĂ
  DE PÂNĂ LA UN AN”; G = rândul „TOTAL (rd. …)” care urmează primul după „G. DATORII: … MAI MARE DE UN AN”; amândouă
  cu cele două coloane (începutul și sfârșitul anului). Probat pe ALT 2025: D 35.337.201, G 12.683.686.
- Formularele dinamice (XFA): rândurile F10 ale celor două totaluri, identificate pe un formular dinamic care are și
  tabelul de text (gardianul 1); dacă nu se pot identifica sigur, datoriile acelui formular rămân goale și se numără,
  fără să oprească averea netă și profitul.
- Băncile (TLV, BRD, din `fundamentale_banci`) nu au formularul 10: datoriile lor sunt depozitele clienților, iar
  îndatorarea se măsoară altfel (capitalul față de riscuri). Rămân fără grad de îndatorare, scris ca atare.

**Gardienii:**
1. Pe 2023–2025, D și G = tabelul de text al paginii bvb.ro („Datorii ce trebuie platite intr-o perioada de un an -
   Total”, „… mai mare de un an - Total”), unde există. O diferență oprește, fără fișier scris (ca la averea netă).
2. Anul cu anul: coloana „începutul anului” a formularului A = coloana „sfârșitul anului” a formularului A−1. O
   diferență se numără și se arată (o retratare), nu oprește.
3. Un formular cu averea netă citită și datoriile necitite se numără, cu motivul.

**Ce se arată după rulare:** câte formulare au datoriile citite, din câte; câte potrivite cu tabelul de text și an cu
an; gradul de îndatorare pe ultimul an al fiecărei companii, ordonat, cu averea netă negativă arătată separat (acolo
raportul nu are sens). Nicio companie nu iese din univers pe baza lui (decizie a autorului, la pasul 3).

**„La data lor”:** datoriile anului A intră în calcul din aceeași zi ca averea netă și profitul anului A
(`publicare.ziua`). Se verifică pe un test: în ziua dinaintea publicării se folosește anul A−1.

**Ce nu acoperă:** cifrele sunt ale companiei singure, nu ale grupului (la holdinguri, datoriile filialelor lipsesc);
leasingul și garanțiile din afara bilanțului; băncile și cele 8 companii fără formular MF (`docs/Actiuni-ETF.md`,
„Ce nu se știe încă”, 8).

## Rezultatul: gradul de îndatorare (12.11.2026, `py -m mymoneylab.fundamentale_mf`)

**Pe scurt.** Datoriile sunt citite în **237 de formulare din 275** (34 de companii; fără băncile TLV și BRD și fără
DIGI, EBS, WINE, PE, care n-au formular MF). Toate cele **26 de cifre** care se pot compara cu tabelul de text bvb.ro
(2023–2025) sunt egale la leu. Averea netă și profitul au rămas neschimbate pe toate cele 275 de formulare.

- **Gardianul 1** (tabelul de text): 26 de cifre de datorii egale, nicio diferență (o diferență ar fi oprit scrierea).
- **Gardianul 2** (an cu an): pe toate cifrele, 812 egale și 31 diferite; dintre cele diferite, 12 sunt datorii
  (BRK 2025, EL 2025, IMP 2022, SNG 2024, SNN 2017, TGN 2018 și 2024, TRP 2019), adică retratări ale anului trecut în
  formularul următor; se folosește cifra publicată atunci.
- **Necitite: 38 de formulare**, fără să oprească averea netă și profitul: forme dinamice cu altă numărătoare de
  rânduri F10 decât cea probată (112, 114 sau 105 rânduri: ALR, COTE, EL, IMP pe 2016–2018, EVER pe 2017–2024 și
  altele) și câteva forme cu text unde totalul G e rupt altfel (BRK 2021–2023, EL 2019). Lista completă: câmpul
  `datorii_lipsa` din `date/piata/bvb/fundamentale.json`. Se pot citi după o probă pe fiecare formă, ca la R56/R69.

**Gradul de îndatorare pe 2025** (ROCE și INFINITY, pe 2024), (D + G) / averea netă: cel mai mare la BRK 3,32, M 2,96,
ALR 2,49, ELGS 2,23, EAI 2,16, AQ 1,72, TGN 1,00; cel mai mic la fondurile închise și holdinguri (LION, SFG, LONG
0,06; TRANSI, INFINITY 0,07), cum era de așteptat la firme fără împrumuturi. Lista întreagă: ieșirea comenzii.
Niciun număr nu e verdict; o companie nu iese din univers pe baza lui (decizia autorului, la pasul 3).

**„La data lor”:** datoriile merg cu `Cifre`, deci `exercitiu_valoare_actiuni.cifre_la` le dă din ziua publicării
(`test_datoriile_la_data_lor`: cu o zi înainte de publicare, anul de dinainte).

**Rămâne:** cele 38 de formulare necitite; P/E-ul istoric (profitul pe 12 luni, din formularele semestriale) și cel
anticipat (sursa neprobată), cu planul lor, înainte de rulare.

## Planul măsurătorii: P/E-ul istoric (comis înaintea rulării, 12.11.2026)

**Ce înseamnă, în cuvinte obișnuite.** P/E-ul (prețul pe profit, P/E) spune câți ani de profit plătești când cumperi
compania la prețul zilei. Până acum, profitul din calcul era al ultimului an încheiat, deci în noiembrie se folosea un
profit vechi de aproape un an. Companiile își publică și rezultatele pe primele șase luni (raportul semestrial, în
iulie–august); cu ele, profitul se poate socoti pe ultimele 12 luni, mai proaspăt cu o jumătate de an.

**Formula.** P/E istoric la ziua Z = capitalizarea la Z (`exercitiu_valoare_actiuni.capitalizare`) / profitul pe 12
luni cunoscut la Z. Profitul pe 12 luni e cel mai proaspăt dintre:
- **după raportul anual al anului A** (ziua din `publicare.ziua`): profitul anului A;
- **după raportul semestrial al anului A** (ziua de mai jos): profitul anului A−1 + profitul pe semestrul I al anului
  A − profitul pe semestrul I al anului A−1. Ultimele două vin din același formular semestrial (coloanele „perioada
  de anul trecut” și „perioada curentă”), deci pe aceeași bază; anul A−1 trebuie să fie și el publicat până la Z.
Profitul ≤ 0: P/E-ul nu are sens și lipsește, ca la `masura`.

**Ce se citește.** Formularul semestrial MF de pe bvb.ro, `/Bilanturi/«S»/«S»_S_«an».pdf` (formularul S1045),
2016–2025, pentru aceleași companii ca `fundamentale_mf`. Are aceeași formă ca cel anual: formularul 20, rândul
„PROFITUL SAU PIERDEREA NET(Ă) A PERIOADEI DE RAPORTARE”, cu „- Profit” și „- Pierdere”; probat pe SNP și ALT 2025
cu `fundamentale_mf.din_texte` neschimbat (SNP: 3.092.202.507 pe S1 2024, 2.132.007.210 pe S1 2025). Formularele
dinamice (XFA) se citesc cu `din_xfa`, unde blocul „Indc” există; altfel se numără ca necitite, cu motivul.

**Ziua raportului semestrial**, din tabelul „Documente” al aceleiași pagini (ca la `publicare`): cel mai vechi rând
al cărui titlu (cu entitățile HTML decodate: „S1&#160;2022”) conține „semestr…”, „S1” sau „H1” urmat de anul A, ori
„30.06.A”, fără „preliminar”, și numai dacă data e după 30 iunie A. Probat pe SNP: S1 2018–2026, între 28 iulie și 10
august. **Fără rând, semestrul nu se folosește**: profitul rămâne cel anual. Nu se pune o zi din oficiu, fiindcă
termenul legal nu l-am putut citi în textul Legii 24/2017 (pagina ASF a refuzat cererea, iar copia de pe
euroavocatura.ro avea doar începutul legii).

**Gardienii:**
0. Formularul spune perioada „30.06.«an»” (textul) sau anul (`an_r`, la cele dinamice) = anul din numele fișierului;
   altfel nu se citește.
1. Ziua raportului semestrial după 31 decembrie al aceluiași an oprește (un an citit greșit din titlu).
2. An cu an: coloana „anul trecut” din formularul semestrial A = coloana „anul curent” din formularul A−1. O
   diferență se numără și se arată (o retratare), nu oprește.
3. Prima pagină față de formularul 20: o diferență se numără și se arată, ca la cele anuale.

**Proba din API (`Earnings`) nu se poate face acum la leu**: formularele semestriale pe 2026 nu sunt încă pe bvb.ro
(404 pe SNP, ALT, TGN, TLV, AQ, 12.11.2026), iar `Earnings` pare să fie al grupului, pe ultimul trimestru raportat.
Se face când apar formularele pe 2026, pe companiile fără filiale; până atunci, „Ce nu se știe încă”, 1 rămâne deschis.

**Ce se arată după rulare:** câte formulare semestriale citite, din câte găsite; câte zile semestriale găsite și câte
lipsesc; an cu an, egale și diferite; pe sfârșiturile de lună 2017–2025, de câte ori profitul pe 12 luni înlocuiește
profitul anual, mediana diferenței dintre cele două P/E-uri și în câte luni-companie P/E-ul apare sau dispare (profitul
trece de zero).

**Ce nu acoperă:** profitul companiei singure, nu al grupului; trimestrele I și III (MF are numai anul și semestrul,
deci profitul pe 12 luni se mută de două ori pe an); băncile și companiile fără formular MF (TLV, BRD, DIGI, PE, EBS,
WINE) rămân pe profitul anual, scris ca atare; câștigurile o singură dată (o vânzare de active) intră în profit ca
oricare altele.

## Rezultatul: P/E-ul istoric (12.11.2026, `py -m mymoneylab.profit_12_luni`)

**Pe scurt.** Din **256 de formulare semestriale** găsite pe bvb.ro (2016–2025), **251 citite**. Profitul pe 12 luni
schimbă des P/E-ul mult: pe sfârșiturile de lună 2017–2025, în jumătate din cazuri cu peste un sfert (mediana
diferenței, în valoare absolută, 27,0%). Deci împrospătarea la jumătatea anului contează pentru o decizie.

**Corectat după prima rulare** (o lipsă de date, nu o variantă): regula zilei semestriale nu recunoștea titluri ca
„Raport Sem I 2022” (ATB), „Raport sem 1 2021” (IMP), „Rezultate financiare semestrul 1/2020” (TRP), „… semestriale
la 30 iunie 2018” (BVB). Tiparul a primit abrevierea „sem”, cifra semestrului înaintea anului și „30 iunie A”, cu
testul pe titlurile acestea. Zile găsite: 268 → **307**; formulare fără zi: 40 → **12**.

- **Necitite: 5**: AROBS 2022, BNET 2018, SAFE 2023 (formulare dinamice cu blocul „Indc” gol, ca la cele anuale), EL
  2016 (formularul nu spune anul), LION 2017 (formularul spune 2018).
- **Gardianul 3** (prima pagină față de formularul 20): nicio diferență la profit.
- **Gardianul 2** (an cu an, profitul semestrului I): 185 egale, 11 diferite: retratări (SNG S1 2017 și 2018, SNN S1
  2017, TGN S1 2018 și 2024, EL S1 2017, BNET S1 2020, ROCE S1 2024), un leu (TRP S1 2016 și 2019), 1.000 de lei (CMP
  S1 2024). Profitul pe 12 luni folosește coloana „anul trecut” din formularul nou, deci retratarea.
- **Gardianul 1** (ziua după 31 decembrie): n-a oprit. Zilele: cea mai devreme BRD 2016 (3.08.2016), cea mai târzie
  LION 2025 (30.09.2025); 6 după 31 august.
- **Fără ziua raportului: 12 formulare**, nefolosite: 11 pe 2016 (ALR, ATB, BRK, CMP, COTE, ELGS, IMP, OIL, ROCE, TBM,
  TRP) și BNET 2019.

**Proba la leu, de mână** (SNP, la 31.08.2025): profitul pe 2024, 4.143.914.310 + semestrul I 2025, 2.132.007.210 −
semestrul I 2024, 3.092.202.507 = **3.183.719.013** de lei, cifra din cod; folosită din 31.07.2025 (ziua raportului
semestrial), iar la 30.07.2025 codul dă încă profitul pe 2024.

**Comparația cu P/E-ul pe profitul anual**, pe sfârșiturile de lună 2017–2025, la acțiunile din univers (fără FP):
- **1.654 de luni-companie** în care profitul pe 12 luni vine din raportul semestrial; în 1.475 există amândouă
  P/E-urile;
- diferența relativă (semestrial față de anual): **mediana −8,9%** (P/E-ul mai mic: profiturile au crescut mai des
  decât au scăzut), mediana în valoare absolută **27,0%**, peste 25% în **768** din 1.475;
- P/E-ul **apare** (profitul pe 12 luni trece peste zero) în 22 de luni-companie și **dispare** în 66.
- Cele mai mari abateri la 30.09.2025 (profitul pe 12 luni / profitul anual): BNET 0,03, M 0,42, TTS 0,43; TGN 1,70,
  EL 1,84, ONE 1,96.

**Ce nu s-a schimbat:** exercițiul valorii (`exercitiu_valoare_actiuni`) folosește încă profitul anual; trecerea la
profitul pe 12 luni se face odată cu refacerea cifrelor v2 (datoria 29), ca o variantă numită înainte de rulare.

**Rămâne:** proba cu `Earnings` din API, când apar formularele semestriale pe 2026 (404 pe 12.11.2026); cele 5
formulare necitite; P/E FWD (sursa: `docs/Actiuni-ETF.md`, „Ce nu se știe încă”, 9).
