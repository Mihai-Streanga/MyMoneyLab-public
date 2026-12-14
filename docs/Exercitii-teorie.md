# MyMoneyLab — exercițiile care există pe titluri de stat

> **Parțial istoric** (B63, auditul v2): exercițiile pe Fidelis (`exercitiu_grila`, `exercitiu_prag_lunar`, `exercitiu_rotatie`, `exercitiu_tinta`) au ieșit din aplicație pe 18.11.2026 (`04627662`), iar `bucla` tot atunci (`e2b7e573`), la relansare, etapa B. Codul lor e în git, la commitul de dinaintea scoaterii; restul documentului descrie codul de azi. Pe Fidelis rămân studiile din `exercitiu_sub_piata`.

*Pentru tine: felurile cunoscute în care oamenii încearcă să câștige mai mult cu titluri de stat decât
ținându-le până la capăt, fiecare pus lângă Fidelis, cu greșelile pe care le-au făcut alții. Analiza
teoretică cerută de autor înainte de exercițiul propriu: „ca să nu redescopăr apa caldă pe banii mei, să
învăț de la alții, inclusiv greșelile lor”. Scrisă pe 2 noiembrie 2026; rescrisă pe înțeles pe 9.11.2026:
întâi ce înseamnă, în cuvinte obișnuite, iar termenul tehnic în paranteză. Ce a ieșit când exercițiile au
fost încercate pe prețurile reale de pe bursă e în anexa A, jurnalul măsurătorilor, neschimbat.*

## Pe scurt

- **Ce e aici:** zece feluri de a lucra cu titluri de stat, citite din studii și din paginile
  brokerilor (secțiunile 1–10). Fiecare e întrebat același lucru: ce e, pe ce se bazează, ce îl strică,
  ce greșeli au făcut alții, cum ar arăta la Fidelis, cum s-ar măsura pe prețurile de până acum.
- **Măsura cu care se compară orice:** cumperi și ții până la scadență (secțiunea 1). Un exercițiu care
  nu aduce mai mult decât ținerea aceleiași emisiuni nu merită.
- **Ce face Fidelis greu de bătut:** un drum dus-întors (cumperi, apoi vinzi) costă ~0,4% din preț; pe
  bursă se schimbă puține titluri pe zi; statul scoate o ediție nouă aproape lunar, iar ea mișcă prețul
  celor vechi; nu poți vinde ce nu ai.
- **Ce s-a închis din teorie, fără măsurători:** cumpărarea chiar înainte de cupon (secțiunea 9: dobânda
  e deja în preț); cumpărarea a ce a crescut (trendul, secțiunea 7: **Părere**, costurile o mănâncă);
  împărțirea banilor pe mai multe scadențe (scara, secțiunea 2: e o alegere a ta, nu un fel de câștig).
- **Ce a ieșit pe prețurile reale** (anexa A; toate „exercițiu, netestat”, pe o singură jumătate de an,
  cu dobânzile în urcare în septembrie–octombrie 2026):
  - *Ordinul de cumpărare pus zilnic sub prețul pieței* (secțiunea 6, ideea ta): pe 76 de emisiuni,
    de la 0,5% sub piață în sus trece de ținere (+0,61 puncte pe an la 0,5%, +3,48 la 1%), dar se
    execută rar. Varianta aleasă dinainte (1% sub piață, vândut după 28 de zile) a trecut verificarea
    cu +8,26 puncte pe an; pe emisiunile nevăzute înainte, numai cu +0,83.
  - *Vânzările dese pentru o țintă fixă, spre 20% pe an* (secțiunea 8): nu trec; varianta aleasă +3,54%,
    ținerea +4,59%.
  - *Schimbul unei emisiuni scumpe pe una ieftină* (rotația, secțiunea 5): nu trece la verificare
    (−0,177%).
  - *Exercițiul 1 din SPEC* (vinzi când câștigul din preț ajunge la 1% pe fiecare lună ținută): trece
    (+6,98 puncte pe an peste ținere), dar din felul regulii: vinde după ~2 zile cu +0,12%, mai puțin
    decât diferența obișnuită dintre prețul cerut și cel oferit (mediana 0,60%).
  - *Același ordin sub piață, pe Fidelis în euro* (63 de emisiuni, februarie 2025 – noiembrie 2026, ultima
    secțiune): trece de ținere tot de la 0,5% sub piață în sus, dar mai puțin (+0,30 și +3,06 puncte pe an);
    socotit în lei, câștigă în plus ~1,4–1,9 puncte pe an numai din urcarea euro față de leu.
- **Ce nu e aici:** nicio recomandare de cumpărare sau de vânzare. Ce variantă se pune în practică, dacă
  vreuna, e alegerea ta (datoria 11).

**Cum se citește.** Fiecare exercițiu are șase rânduri: ce e, pe ce se bazează, ce îl strică, greșelile
cunoscute, cum arată la Fidelis, cum s-ar măsura pe istoricul din `date/piata/bvb/istoric/`. Sursele sunt
citate cu adresa; toate au fost citite pe 2 noiembrie 2026, **din rezumate și pagini de catalog, nu din
articolele întregi**: cifrele lor se verifică în articol înainte de a fi folosite. Ce e judecata agentului
e marcat **Părere**. Nimic din teorie nu e testat: toate sunt „exercițiu, netestat”; ce s-a măsurat apoi
e în anexa A.

## Ce are Fidelis special

Faptele de mai jos schimbă socoteala fiecărui exercițiu. Sursele sunt documentele proiectului.

- **Un drum dus-întors costă ~0,4% din preț:** 0,1% comision la cumpărare, 0,1% la vânzare (Anexa 3A,
  zona 1), plus diferența dintre prețul cerut de vânzători și cel oferit de cumpărători (diferența
  bid-ask), ~0,2% la R3202A (98,00 / 98,20, ghidul ordinului). Un exercițiu care câștigă mai puțin de
  atât pe un drum pierde.
- **Se schimbă puține titluri pe zi** (lichiditatea e mică): la mijlocul zilelor (mediana), R2706A 505
  de titluri, R2706B 345, R3606A 80, R2906A 40 (analiza manuală, `SPEC.md`, zona 5). Tu cumperi ~48.
- **Statul scoate ediții noi aproape lunar, cu dobânda anunțată dinainte** (`docs/Investitii-trecere.md`).
  O ediție cu dobândă mai mare coboară prețul celor vechi care au cam tot atâția ani până la scadență:
  observat ≈1,8 puncte pe 30 septembrie 2026 la R3606A (`SPEC.md`, zona 4).
- **Dobânda strânsă de la ultima plată se plătește exact:** pe 364 de zile din istoric, prețul cu dobândă
  (brut) = prețul fără dobândă (net) + dobânda pe zile, la 0,005 lei (`src/mymoneylab/dobanda.py`,
  verificat azi).
- **Fără impozit, după Ministerul Finanțelor, citat în presă:** nici pe dobânzi, nici pe câștigul din
  preț (câștigul de capital), și la vânzarea înainte de scadență ([economica.net](https://www.economica.net/ministerul-finantelor-pune-in-vanzare-ultima-editie-de-titluri-de-stat-fidelis-din-2025-castigurile-sunt-neimpozitabile-iar-donatorii-de-sange-beneficiaza-de-o-dobanda-speciala_892666.html/amp),
  [agerpres.ro](https://agerpres.ro/economic/2026/04/06/fidelis-de-aprilie-are-dobanzi-neimpozabile-de-pana-la-7-60--1544695)).
  Sursă secundară: textul ministerului, pe mfinante.gov.ro, încă necitit.
- **Nu poți vinde ce nu ai** (fără vânzare în lipsă): orice exercițiu de felul „cumpără una, vinde alta”
  se reduce la „cumpără pe cea ieftină”.

## 1. Ținerea până la scadență — reperul

- **Ce e:** cumperi și ții. Câștigi cât era câștigul pe an socotit în ziua cumpărării (randamentul,
  zona 3), cu dobânzile anuale (cupoanele) puse iar la lucru.
- **Pe ce se bazează:** pe nimic de ghicit: ce face prețul pe drum nu contează dacă nu vinzi.
- **Ce îl strică:** nevoia de bani înainte de scadență (vinzi la prețul zilei) și dobânzile care urcă
  după ce ai cumpărat (pierzi numai ocazia unei dobânzi mai mari, nu bani).
- **Greșeli cunoscute:** a socoti câștigul la prețul de 100 (randamentul „la par”), nu la prețul plătit.
- **La Fidelis:** un singur cost, comisionul la cumpărare; la scadență, fără comision (neverificat,
  analiza manuală). Analiza manuală: R2706A ținut 6 luni, ~7,3% pe an; cumpărat pe 28 octombrie și
  ținut până la scadență, ~6,3% pe an.
- **Cum se măsoară:** nu e nevoie: e o socoteală (zona 3). E măsura cerută de `SPEC.md`, zona 6: fiecare
  exercițiu se compară cu ținerea aceleiași emisiuni.

## 2. Scara de scadențe (și variantele „bullet” și „barbell”)

- **Ce e:** banii împărțiți pe mai multe scadențe, una după alta, ca treptele unei scări (scara); sau
  toți spre o singură dată („bullet”, glonțul); sau la cele două capete, unele scurte și unele lungi
  („barbell”, haltera).
- **Pe ce se bazează:** pe împărțirea în timp a riscului că, la scadență, banii se pun iar la o dobândă
  mai mică (riscul de reinvestire), nu pe câștig din vânzări
  ([Fidelity](https://www.fidelity.com/learning-center/investment-products/fixed-income-bonds/bond-ladder-strategy),
  [Schwab](https://www.schwab.com/learn/story/which-bond-strategy-is-right-you)).
- **Ce îl strică:** nimic, ca formă; o scară poate ajunge să pună banii iar la dobânzi mai mici (Schwab).
- **Greșeli cunoscute:** a o lua drept un fel de a câștiga mai mult: ea alege cât risc iei, nu bate piața.
- **La Fidelis:** edițiile dau 2, 4 și 10 ani; scara se poate face și din titlurile vândute pe bursă
  (piața secundară).
- **Cum se măsoară:** nu pe istoric: e o alegere a ta, despre cum împarți banii (portofoliul). Intră la
  Etapa 2 (portofoliul).

## 3. Rostogolirea pe curbă („riding the yield curve”)

- **Ce e:** cumperi un titlu cu scadența mai departe decât ai nevoie și îl vinzi înainte de scadență.
  Dacă titlurile cu mai mulți ani până la capăt câștigă mai mult pe an decât cele scurte (curba
  randamentelor urcă), un titlu care îmbătrânește ajunge printre cele scurte, unde câștigul cerut e mai
  mic, deci prețul lui crește.
- **Pe ce se bazează:** pe o curbă care urcă și nu se mișcă. Dovezi: Mars, pe datele SUA din 1949–1988,
  la titluri pe termen scurt, găsește câștig peste costuri, fără risc vizibil în plus
  ([NBER w3511](https://nber.org/system/files/working_papers/w3511/w3511.pdf)). Dyl și Joehnk propun
  un filtru: numai când diferența dintre lungi și scurte (panta) trece de un prag (citat în același
  rezumat).
- **Ce îl strică:** dobânzile care urcă; o curbă plată sau întoarsă (inversată, scurtele câștigă mai
  mult); costurile, la investitorul mic
  ([Nuveen](https://www.nuveen.com/en-us/insights/municipal-bond-investing/riding-the-yield-curve-in-up-and-down-markets)).
  Rezultatele bune sunt mai ales pe date de dinainte de 2000; un studiu pe curbă spune că marja a
  scăzut după anii '80.
- **Greșeli cunoscute:** a lua „rostogolirea” drept câștig sigur: e un pariu că dobânzile nu urcă.
- **La Fidelis:** curba e cea din zona 7. Fiecare ediție nouă poate muta curba lunar, deci premisa
  „curba stă pe loc” e mai slabă decât la titlurile cu care fac comerț băncile.
  **Părere:** la ~0,4% cost dus-întors, câștigul din rostogolire pe câteva luni e probabil mai mic decât
  costul, în afară de bucățile de curbă cu pantă mare.
- **Cum se măsoară:** curba pe zile, din emisiunile cu istoric (zona 7). Pentru fiecare emisiune:
  câștigul din alunecarea pe curbă, la panta zilei, față de mișcarea reală a prețului pe 1, 2 și 4 luni.
- **Ce a ieșit:** nemăsurat separat. La rotația între emisiuni (anexa A, „Rotația între emisiuni:
  rularea”), câștigul din perioada de construcție venea mai ales din schimburile spre emisiuni mai lungi.

## 4. Pariul pe dobânzi și pe ediția următoare

- **Ce e:** cumperi titluri lungi când crezi că dobânzile scad (atunci prețul lor urcă) și aștepți când
  crezi că urcă.
- **Pe ce se bazează:** pe ceva ce știi și piața n-a pus încă în preț. La titlurile de stat din SUA
  există un tipar cunoscut chiar dacă vânzările statului (licitațiile) sunt anunțate dinainte: prețurile
  scad în zilele dinaintea licitației și revin după (Lou, Yan și Zhang, 2013,
  [LSE DP684](https://www.fmg.ac.uk/sites/default/files/publications/DP684.pdf)). Explicația lor:
  băncile care cumpără de la stat ca să revândă (dealerii) nu pot lua deodată decât o cantitate limitată.
- **Ce îl strică:** a crede că știi mai bine decât piața. Cine pariază pe dobânzi concurează cu bănci.
- **Greșeli cunoscute:** încrederea prea mare. Ea explică de ce investitorii individuali vând și cumpără
  prea des (Barber și Odean, rândul 8).
- **La Fidelis:** ediția nouă e anunțată cu dobânda ei, înainte de subscriere, aproape lunar. E cel mai
  apropiat lucru de tiparul din SUA. Mișcarea din 30 septembrie 2026 (≈1,8 puncte la R3606A) e un
  caz, nu un tipar.
- **Cum se măsoară:** zilele de anunț ale edițiilor din 2026 (din comunicatele ministerului), apoi
  prețul fiecărei emisiuni cu 10 zile înainte și 20 de zile după: scade înainte, revine după? Din cele
  patru fișiere ies ~6 ediții, puține pentru un tipar.
- **Ce a ieșit:** măsurat împreună cu secțiunea 6 (anexa A, „Prima măsurătoare”): cumpărările din zilele
  edițiilor ies mai prost, dar și ale reperului; două ediții cu dobânzi schimbate vizibil nu fac un tipar.

## 5. Valoarea relativă pe curbă („ieftin” față de „scump”)

- **Ce e:** tragi o linie potrivită prin câștigul pe an al tuturor emisiunilor, după anii rămași (curba).
  Emisiunea care câștigă mai mult decât linia e „ieftină” (prețul ei e sub cel așteptat); cea care câștigă
  mai puțin, „scumpă”. Cumperi ieftina și aștepți să revină pe linie.
- **Pe ce se bazează:** pe faptul că abaterea de la linie se întoarce. Practicienii verifică întâi că
  abaterea chiar se întoarce, nu doar crește sau scade la întâmplare (staționaritate), și numai atunci
  fac tranzacția ([BSIC](https://bsic.it/?p=20093)); manualul de referință e Huggins și Schaller, *Fixed
  Income Relative Value Analysis*.
- **Ce îl strică:** o abatere cu motiv. Exemple: se tranzacționează puțin (lichiditate mică), sau e un
  tip de emisiune pe care nu-l poate cumpăra oricine (seriile pentru donatori).
- **Greșeli cunoscute:** a lua o abatere permanentă drept ocazie, adică exact „capcana de lichiditate”
  din `SPEC.md`, zona 7.
- **La Fidelis:** R2805A 6,16% față de R2805B 7,18% (`SPEC.md`, zona 7). Diferența poate fi chiar tipul
  emisiunii, nu o ocazie. Fără vânzare în lipsă, se poate juca numai pe partea ieftină.
- **Cum se măsoară:** abaterea fiecărei emisiuni de la curbă, zi cu zi, apoi dacă revine și în cât timp.
  Cere istoric pe mai multe emisiuni decât cele patru.
- **Ce a ieșit:** rotația între emisiuni (anexa A, „Rotația între emisiuni: rularea”) nu trece la
  verificare.

## 6. Ordinele limită sub piață — ideea autorului

- **Ce e:** pui zilnic un ordin de cumpărare la un preț mai mic decât al pieței (ordin cu limită) și
  aștepți pe cineva care vrea să vândă repede. Practic, ești acolo când cineva are nevoie de un
  cumpărător (oferi lichiditate) și ești plătit cu reducerea.
- **Pe ce se bazează:** pe vânzătorii care au nevoie de bani acum. Kaniel, Saar și Titman (2008): la
  acțiunile din SUA, investitorii individuali cumpără după scăderi și câștigă în luna următoare; autorii
  o citesc ca plată pentru cumpărătorul găsit de instituții (lichiditatea oferită lor)
  ([EconPapers](https://econpapers.repec.org/RePEc:bla:jfinan:v:63:y:2008:i:1:p:273-310)).
- **Ce îl strică:** **cine îți vinde știe ceva** (selecția adversă). Ordinul tău se execută mai ales
  când vânzătorul știe ceva ce tu nu știi. Handa și Schwartz (1996) numesc cele două riscuri ale ordinului
  cu limită: se execută când vine o veste proastă și nu se execută când vine una bună
  ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v51y1996i5p1835-61.html)). La fel, Hollifield și
  coautorii: cât te costă că ordinul tău, rămas la vedere în lista ordinelor, e „cules” de cine știe mai
  mult ([PDF](https://www.cis.upenn.edu/~mkearns/finread/hollifield-liquid2.pdf)).
- **Greșeli cunoscute:** Linnainmaa (2010), pe toți investitorii individuali din Finlanda: o bună parte
  din rezultatele slabe puse pe seama lor vine din ordinele lor cu limită, culese de cei care știau
  mai mult ([IDEAS](https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html)). Același lucru la
  clienții brokerilor ieftini (de discount) din Australia
  ([UTS](https://www.uts.edu.au/globalassets/sites/default/files/PaperGallagherDavid.pdf)).
- **La Fidelis:** „ce știe vânzătorul” e de obicei ediția următoare: dacă vine cu dobândă mai mare,
  prețul scade, iar ordinul tău s-a executat exact înainte. Vânzătorul grăbit care nu știe nimic în plus
  există (oameni care au nevoie de bani), dar e amestecat cu cel de mai sus.
  **Părere:** se poate să meargă în afara săptămânilor cu anunț de ediție și să piardă în ele;
  măsurătoarea trebuie să le despartă.
- **Cum se măsoară:** pe fișierele zilnice, cel mai bun caz posibil (o limită de sus). Întâi, cât de des
  cel mai mic preț al zilei (minimul) a coborât cu x% sub media zilei precedente, cu cel puțin 10 titluri
  schimbate. Apoi, ce a făcut prețul mediu la 5 și la 20 de zile după, separat pentru zilele de lângă
  anunțuri și pentru celelalte. Fișierele zilnice nu spun al câtelea ai fi fost la coadă. Cu API-ul
  (`Trades`, `Agres`, bid și ask la fiecare tranzacție), măsurătoarea se face pe execuțiile reale
  (datoria 17).
- **Ce a ieșit:** anexa A, de la „Prima măsurătoare” la „Grila, verificarea pe 76”; pe scurt, mai sus.

## 7. Trendul („momentum”)

- **Ce e:** cumperi ce a crescut și vinzi ce a scăzut, pe un orizont de luni.
- **Pe ce se bazează:** Moskowitz, Ooi și Pedersen (2012) îl găsesc și la contractele pe obligațiuni de
  stat cu livrare la o dată viitoare (futures), pe piețele mari
  ([Alpha Architect](https://alphaarchitect.com/?p=58168),
  [AQR](https://www.aqr.com/insights/datasets/time-series-momentum-factors-monthly)).
- **Ce îl strică:** costurile; rezultatele sunt înainte de costuri (brute), pe contracte care se
  tranzacționează foarte mult, nu pe titluri cumpărate pe loc (la vedere).
- **Greșeli cunoscute:** a muta un rezultat de pe contracte ieftin de tranzacționat pe titluri cu costuri
  mari.
- **La Fidelis:** **Părere:** cu ~0,4% dus-întors și zeci de titluri schimbate pe zi, trendul n-are de
  unde să-și plătească costurile. Trecut aici ca să fie închis cu motiv, nu ca să fie măsurat întâi.
- **Cum se măsoară:** dacă vrei: câștigul pe 1–3 luni după o lună de creștere, față de ținere.

## 8. Vânzările dese pentru o țintă fixă — exercițiul din analiza manuală

- **Ce e:** cumperi, vinzi la +1% (sau +2%, +4%), cumperi iar.
- **Pe ce se bazează:** pe faptul că prețul urcă și coboară destul cât să atingă des ținta.
- **Ce îl strică:** costurile, la fiecare drum dus-întors. Barber și Odean (2000), pe familiile cu cont la un
  broker ieftin (de discount): cei care vând și cumpără cel mai des câștigă cel mai puțin. Nu alegerea
  titlurilor face diferența, ci costul și cât de des tranzacționezi (frecvența)
  ([pagina autorilor](https://faculty.haas.berkeley.edu/odean/papers/returns/Returns.html)).
- **Greșeli cunoscute:** ținta fixă aleasă dinainte, nu din cât se mișcă de fapt prețul titlului.
- **La Fidelis:** analiza manuală a arătat deja asta: la R2706A, 103 ferestre de o lună, ținta de 10 lei
  atinsă în 2; „cu cât se vinde mai des, cu atât se câștigă mai puțin” (`docs/Investitii-trecere.md`).
  Decizia închisă spune că ținta nu se fixează dinainte, ci din studiu.
- **Cum se măsoară:** zona 6, pe aceleași fișiere; cât se mișcă de fapt fiecare emisiune dă ținta posibilă.
- **Ce a ieșit:** anexa A, „Ținta de 20% pe an: rularea” și „Ținta de 20% pe an, verificarea pe 76”: nu
  trece.

## 9. Cumpărarea cuponului

- **Ce e:** cumperi chiar înainte de ziua care decide cine primește dobânda anuală (data de referință),
  ca s-o încasezi, și vinzi după.
- **Pe ce se bazează:** pe nimic. Dobânda strânsă până în ziua cumpărării o plătești vânzătorului, iar
  după data de referință ea devine negativă (cumpărătorul următor plătește mai puțin), deci cuponul e deja
  în preț.
- **Ce îl strică:** socoteala însăși. Verificat pe 364 de zile din istoric, și pe zilele fără cupon din
  iunie, la 0,005 lei (`src/mymoneylab/dobanda.py`).
- **Greșeli cunoscute:** a număra cuponul ca venit în plus, uitând dobânda plătită la cumpărare.
- **La Fidelis:** închis; trecut aici ca greșeală de evitat, nu ca exercițiu.
- **Cum se măsoară:** nu mai e nevoie.

## 10. Capcanele de comportament, oricare ar fi exercițiul

- **Vânzarea câștigătorilor și ținerea pierzătorilor** (efectul de dispoziție): dovezile sunt puternice
  la acțiuni ([Wikipedia, cu sursele](https://en.wikipedia.org/wiki/Disposition_effect)). La obligațiuni,
  un singur articol găsit, pe o piață emergentă, citit numai ca titlu
  ([IDEAS](https://ideas.repec.org:443/a/eee/glofin/v46y2020ics1044028319301632.html)).
- **Încrederea prea mare**, care duce la vânzări și cumpărări prea dese (rândul 8).
- **Măsurătoarea prea fericită:** cu prea multe variante încercate pe aceleași prețuri, una iese bine din
  întâmplare. De aceea `SPEC.md` cere numărul variantelor încercate și o perioadă de verificare separată,
  pe care regula aleasă n-a văzut-o.

## Ce iese pentru MyMoneyLab

| Exercițiul | De ce merită sau nu | Ce date cere |
|---|---|---|
| 1. Ținerea | măsura cu care se compară toate | există |
| 6. Ordinele sub piață | singurul pentru care cineva chiar plătește (cine are nevoie de un cumpărător), cu un risc cunoscut, măsurabil | există (limită de sus); API-ul, pentru execuții |
| 4. Ediția următoare | Fidelis are anunțul lunar, ca tiparul din SUA | zilele de anunț ale edițiilor; mai mult istoric |
| 5. Valoarea relativă | cere curba (zona 7), deja în plan | istoric pe toate emisiunile |
| 3. Rostogolirea | probabil sub cost; se vede din curbă, fără efort în plus | curba (zona 7) |
| 8. Ținta fixă | deja măsurat: pierde față de ținere | există |
| 7. Trendul | **Părere:** închis din costuri | — |
| 9. Cuponul | închis de socoteală | — |
| 2. Scara | alegere despre cum împarți banii, nu exercițiu | — |

**Părere, ca ordine de lucru:** 6 și 4 se măsoară împreună: amândouă cer zilele de anunț ale edițiilor,
iar riscul exercițiului 6 e chiar tiparul exercițiului 4. Apoi 5 și 3, odată cu curba. Alegerea e a
autorului.

---

# Anexa A. Jurnalul măsurătorilor, neschimbat

*Secțiunile de mai jos sunt măsurătorile, în ordinea în care s-au făcut, cu planurile comise înaintea
rulărilor. Titlurile lor rămân aceleași: codul și alte documente trimit la ele. Ce a ieșit, pe scurt: la
începutul documentului.*

## Prima măsurătoare: 6 și 4, pe patru emisiuni

*Alegerea autorului, 2 noiembrie 2026: întâi exercițiile 6 și 4, împreună; numai emisiunile din 2025
încoace, fără comisionul fix de 0,3 euro („la cele cu 0,3 euro devin nerentabile”).* Comanda care reface
tabelul: `py -m mymoneylab.exercitiu_sub_piata` (cu `src/` pe cale); regula, în docstring-ul ei.
Exercițiu, netestat.

**Ce se măsoară.** În fiecare zi cu tranzacții, un ordin de cumpărare cu 0,25%, 0,5% sau 1% sub prețul
mediu din ziua precedentă cu tranzacții. Se socotește executat dacă minimul zilei l-a atins și ziua a
avut cel puțin 10 titluri. Vânzarea se face după 7 sau 28 de zile, la prețul mediu; dobânda, cuponul și
comisionul de 0,1% intră pe ambele capete. Reperul e cumpărarea la prețul de ieri, în orice zi. Asta
înseamnă 6 variante, toate raportate, fiecare despărțită în zilele edițiilor (de la 10 zile înaintea
subscrierii până la sfârșitul ei) și restul zilelor.

**Ce a ieșit** (mediana rezultatului pe titlu, după comisioane; n = câte execuții):

| Emisiunea | Reper, 28 de zile | 0,5% sub piață, 28 de zile | 0,25% sub piață, 7 zile: în ediții / în afara lor |
|---|---|---|---|
| R2706A (2 ani, ~500 titluri/zi) | +0,435% (n 102) | +0,857% (n 4) | −0,100% (n 12) / +0,123% (n 11) |
| R2706B (2 ani, donatori) | +0,355% (n 104) | +0,708% (n 15) | +0,005% (n 21) / +0,160% (n 12) |
| R2906A (4 ani, ~40 titluri/zi) | +0,583% (n 31) | −0,192% (n 6) | −0,144% (n 7) / +0,224% (n 4) |
| R3606A (10 ani) | +0,281% (n 38) | +0,317% (n 11) | −0,174% (n 15) / +0,613% (n 6) |

**Cum se citește.**
- La emisiunile pe 2 ani, cele lichide, execuția sub piață câștigă cam cât reducerea peste reper.
  Selecția adversă nu se vede.
- Execuțiile din zilele edițiilor ies mai prost decât cele din afara lor în 19 din 21 de comparații
  (din raportul întreg, nu numai din tabel). Asta e direcția prezisă de teorie: ordinul se execută
  tocmai înaintea scăderii. Dar și reperul iese mai prost în zilele edițiilor, în 7 din 8 cazuri, deci
  o parte e scăderea generală din acele zile, nu selecția. Eșantioanele sunt de 4–21 de execuții.
- La R2906A, prețul mediu al unei zile cu 1–2 tranzacții e zgomot. Referința însăși e nesigură, iar
  „sub piață” nu mai înseamnă nimic.
- În perioadă sunt numai două ediții cu dobânzi schimbate vizibil, după cupoanele de pe paginile BVB:
  mai (−0,20 puncte la 2 ani, −0,10 la 4 și 6 ani, față de aprilie) și octombrie (+0,30 la 2 ani,
  +0,25 la 4 și 10 ani, față de septembrie). Iunie, iulie, august și septembrie se mișcă cu cel mult
  0,10 puncte.

**Ce nu acoperă.** Execuția e o limită de sus: nu se știe câte titluri s-au tranzacționat la minim,
nici al câtelea ar fi fost ordinul la coadă. Vânzarea la prețul mediu e optimistă. Zilele edițiilor
cuprind ~60% din zile. Cu 6 variante × 4 emisiuni × 2 grupuri, câteva cifre bune ies din întâmplare.
Pe ediții, două evenimente nu fac un tipar.

**Ce ar întări măsurătoarea:** mai multe emisiuni pe aceleași șase luni (aceleași ediții, văzute pe
mai multe titluri) și, după semnarea API-ului, execuțiile reale (`Trades`, `Agres`).

### Pe 20 de emisiuni

Aceeași regulă, aceleași 6 variante, pe toate fișierele din `date/piata/bvb/istoric/`: cele patru de mai
sus plus 16 aduse de autor pe 2 noiembrie 2026 (R3202A și R2707C, ultimele). Dobânda din fiecare
fișier se potrivește cu calculul în toate zilele care se pot calcula (`tests/test_istoric_bvb.py`). 286
de cumpărări au fost refuzate (168 pe 28 de zile, 118 pe 7), toate pe R2707C, R2709A, R2710A, R2907A și
R2909A: cad în luna dinaintea unui cupon, iar data de referință a acelor emisiuni nu e cunoscută.
Rezultatele sunt adunate de pe toate emisiunile, deci o ediție contează pe fiecare titlu pe care l-a
mișcat. Durata e cea de la emisiune (R2707C intră la 2 ani, R3202A la 6).

Mediana rezultatului pe titlu, 28 de zile, după comisioane (n = execuții):

| Durata | Reper | 0,25% sub piață | 0,5% sub piață | 1% sub piață |
|---|---|---|---|---|
| toate | +0,389% (1056) | +0,485% (357) | +0,718% (192) | +1,172% (68) |
| 2 ani | +0,415% (494) | +0,511% (145) | +0,735% (64) | +1,209% (16) |
| 6 ani | +0,398% (381) | +0,547% (140) | +0,765% (79) | +1,252% (25) |
| 10 ani | −0,238% (100) | −0,136% (44) | +0,057% (30) | +0,075% (14) |
| 10 ani, în ediții / în afara lor | −0,330% / −0,141% | −0,137% / +1,006% | −0,066% / +1,942% | +0,399% / −1,332% |

Pe cele 18 de dinainte, rândul „toate” era +0,387% (897) · +0,470% (306) · +0,712% (168) · +1,181%
(64); cele două emisiuni noi nu schimbă concluziile. Rândul de 4 ani lipsește din tabel: e zgomot (mai
jos).

**Cum se citește.**
- **Reperul e mai ales dobânda:** pe 28 de zile, la ~7% pe an, dobânda acumulată e ~0,54%; din ea
  se scad ~0,2% comisioane și mișcarea prețului. Un rezultat pozitiv nu e un câștig peste ținere.
- **Selecția adversă se vede, dar e mică:** execuțiile câștigă reducerea peste reper minus 0,15–0,22
  puncte, la toate cele trei reduceri (28 de zile: 0,10 din 0,25; 0,33 din 0,5; 0,78 din 1; adică
  mediana variantei minus mediana reperului). Pe 7 zile, partea pierdută e 0,16–0,37 puncte (reperul
  −0,046%; 0,25%: +0,048%, 0,5%: +0,210%, 1%: +0,580%).
- **Cât de des s-ar executa** (limită de sus, execuțiile împărțite la zilele reperului, cele cu cel
  puțin 10 titluri): 0,25% sub piață în ~34% din zile (357 / 1056), 0,5% în ~18% (192), 1% în ~6% (68).
- **La 10 ani, edițiile chiar contează:** în perioadă dobânzile la 10 ani au urcat în octombrie, iar
  reperul e negativ. În zilele edițiilor, execuțiile pierd sau câștigă puțin; în afara lor câștigă mult,
  dar pe 2–9 execuții.
- **La 4 ani**, emisiunile au puține tranzacții, iar cifrele sar de la o variantă la alta: zgomot, ca
  la R2906A.

**Ce nu acoperă:** aceleași limite ca mai sus. În plus, execuțiile de pe emisiuni diferite din aceeași
zi nu sunt independente. Comparația cu ținerea aceleiași emisiuni: secțiunea următoare.

### Față de ținerea aceleiași emisiuni

Exercițiu, netestat. Reperul cerut de `SPEC.md`, zona 6, pe aceleași cumpărări ca mai sus (aceleași n,
aceleași 286 refuzate): ce ar fi adus ținerea până la scadență de la același preț, față de ce a adus
vânzarea. Comanda: `py -m mymoneylab.exercitiu_sub_piata --tinere`, cu `src/` pe cale.

**Formulele**, pe fiecare cumpărare (`exercitiu_sub_piata.py`, `pe_an` și `tinere`):
- **vânzarea, pe an:** ((1 + r) ^ (365 / z) − 1), r = rezultatul pe titlu de mai sus (după comisioanele
  de la ambele capete, cu dobânda și cuponul), z = zilele dintre decontarea cumpărării și a vânzării
  (ACT/365, compus, ca randamentul);
- **ținerea:** randamentul până la scadență (zona 3, `randament.py`) la prețul net plătit plus
  comisionul de cumpărare, de la aceeași decontare; la scadență, fără comision (neverificat). Proba: la
  R3202A, 98,00, decontare 4.11.2026, 7,6823% față de 7,7070% fără comision
  (`tests/test_exercitiu_sub_piata.py`);
- **diferența:** vânzarea pe an minus ținerea, pe fiecare cumpărare; în tabel, mediana diferențelor
  (nu diferența medianelor) și cât din cumpărări trec de ținere.

28 de zile, mediana diferenței, în puncte pe an (cât din cumpărări trec de ținere):

| Durata | Reper | 0,25% sub piață | 0,5% sub piață | 1% sub piață |
|---|---|---|---|---|
| toate | −2,09 (37%) | −0,99 (45%) | +1,92 (59%) | +7,72 (62%) |
| 2 ani | −1,58 (37%) | −0,47 (48%) | +2,49 (63%) | +8,68 (88%) |
| 6 ani | −2,48 (39%) | −0,44 (49%) | +2,43 (63%) | +9,63 (68%) |
| 10 ani | −10,58 (24%) | −9,24 (30%) | −6,71 (40%) | −6,66 (36%) |

Pe rândul „toate”, medianele de unde vine diferența: vânzarea pe an +5,16% · +6,47% · +9,69% · +15,47%;
ținerea +7,43% · +7,52% · +7,65% · +7,74% (ținerea urcă odată cu reducerea: același titlu, mai ieftin).
Pe 7 zile, rândul „toate”: −9,66 (32%) · −4,97 (42%) · +2,88 (54%) · +24,82 (70%), n = 1282 · 427 · 227
· 87. Rândul de 4 ani lipsește, ca mai sus: zgomot.

**Cum se citește.**
- **Cumpărat la piață și vândut după o lună, pierzi față de ținere ~2 puncte pe an.** Comisioanele
  dus-întors, ~0,2% pe 28–32 de zile, fac singure ~2,3–2,6 puncte pe an; mișcarea prețului nu le acoperă.
- **Ordinul sub piață trece de ținere de la 0,5% în sus** (+1,9 puncte, în 59% din cumpărări), nu la
  0,25% (−1,0). La 1%, +7,7, dar s-ar executa în ~6% din zile.
- **La 10 ani, nicio variantă nu trece de ținere:** dobânzile au urcat în octombrie, iar prețurile au
  scăzut după cumpărare (secțiunea de mai sus).
- **Pe 7 zile, cifrele pe an nu sunt de folosit:** exponentul e ~40, iar 10 bani pe titlu mută
  rezultatul cu ~4 puncte; medianele arată direcția, nu mărimea.

**Ce nu acoperă.**
- **Cifra pe an e a unei cumpărări, nu a unei strategii.** Ducerea pe an presupune că banii se pun iar,
  la fel, după fiecare vânzare. Ordinul sub piață se execută în 6–34% din zile; între execuții banii
  așteaptă, iar dacă așteaptă fără dobândă, strategia pe un an aduce mai puțin decât tabelul.
- Ținerea presupune cupoanele puse iar la același randament (convenția zonei 3) și comisionul zero la
  scadență (neverificat).
- Restul limitelor de mai sus rămân: vânzarea la prețul mediu e optimistă, execuția e o limită de sus,
  cumpărările de pe emisiuni diferite din aceeași zi nu sunt independente, iar perioada e de 6 luni.

### Pragul în randament (ideea autorului, de măsurat)

Exercițiu, netestat. Întrebarea: cu cât sub randamentul pieței să cumperi și cu cât peste să vinzi, ca
vânzarea să treacă de ținere după comisioane.

**Logica, aproximativă:** pe z zile, ținerea aduce ~Y × z / 365; vânzarea aduce același lucru plus
D × (Yc − Yv) − 0,2%, unde Yc și Yv sunt randamentele la cumpărare și la vânzare, D = cât se mișcă
prețul, în %, la un punct de randament, iar 0,2% sunt comisioanele dus-întors. Vânzarea trece de
ținere când Yc − Yv > 0,2% / D. Aproximația lasă deoparte curbura prețului și alunecarea pe curbă
(un titlu mai aproape de scadență are alt randament de piață).

D și pragul, la prețul 100, decontare 4.11.2026; D = (100 − `pret_net`(Y + 0,1)) / 0,1, cu `pret_net`
și Y din `randament.py`:

| Emisiunea | Scadența | Y la 100 | D (% pe punct) | Pragul 0,2% / D | +1 punct de randament, în preț |
|---|---|---|---|---|---|
| R2707C | 16.07.2027 | 7,169% | 0,66 | 0,30 puncte | −0,66% |
| R2802A | 19.02.2028 | 7,601% | 1,20 | 0,17 puncte | −1,18% |
| R3202A | 18.02.2032 | 7,234% | 4,27 | 0,05 puncte | −4,16% |

**Cum se citește.** Pragul scade cu durata: la 6 ani, 0,05 puncte de randament acoperă comisioanele;
la 8 luni, trebuie 0,30. Același „1% sub piață” e 1,5 puncte de randament la R2707C și 0,23 la
R3202A.

**Pe istoric.** Ordinul pus la randamentul referinței plus 0,1 · 0,25 · 0,5 · 1 punct, la prețul net
dat de `pret_net` (`exercitiu_sub_piata.py`, `pret_prag`); restul ca la ordinul sub piață: execuția,
vânzarea după 7 sau 28 de zile, comisioanele la ambele capete, ținerea cu comisionul de cumpărare.
Comanda: `py -m mymoneylab.exercitiu_sub_piata --tinere`, cu `src/` pe cale.

28 de zile, mediana diferenței față de ținere, în puncte pe an (cât din cumpărări trec de ținere; n):

| Varianta | toate | 2 ani | 6 ani |
|---|---|---|---|
| randament +0,10 p. | −1,28 (45%; 383) | −1,81 (40%; 243) | +1,51 (60%; 93) |
| randament +0,25 p. | −0,20 (49%; 191) | −0,48 (46%; 142) | +10,54 (67%; 24) |
| randament +0,50 p. | +2,71 (61%; 67) | +2,17 (61%; 51) | +23,25 (100%; 5) |
| randament +1,00 p. | +7,04 (80%; 15) | +8,19 (91%; 11) | — (0) |

Lângă ele, reducerile în preț cu tot atâtea execuții (tabelul de mai sus): 0,25% sub piață, −0,99
(357); 0,5%, +1,92 (192); 1%, +7,72 (68). La 10 ani, pragurile au 19, 7, 1 și 0 execuții; la 4 ani,
zgomot. Zilele refuzate sunt mai multe decât la reduceri (63–90 pe variantă, față de 2–27): prețul la
prag se calculează în fiecare zi, înainte de execuție, deci se refuză și zilele fără execuție din
lunile fără dată de referință.

**Cum se citește.**
- **Cu tot atâtea execuții, pragul în randament nu bate reducerea în preț:** −0,20 față de +1,92 la
  ~190 de execuții, +2,71 față de +7,72 la ~67. Pragul dă reduceri mici la titlurile scurte, unde se
  execută cel mai des, și mari la cele lungi, unde aproape nu se execută.
- **La 2 ani, cele două reguli coincid:** +0,25 p. dă −0,48, 0,25% sub piață −0,47; acolo un punct de
  randament e ~1% din preț.
- **La 6 ani, pragul mic ajunge:** +0,10 p. (~0,4% din preț) trece de ținere cu 1,5 puncte, în 60% din
  93 de cumpărări. Peste el, execuțiile sunt prea puține ca să conteze.
- **Ce decide e reducerea de preț față de comisioane;** randamentul doar o traduce pe durată.

**Ce nu acoperă:** vânzarea e tot la orizont fix, la prețul mediu; pragul de vânzare (Yc − Yv > 0,2% / D)
nu e măsurat. Pe 7 zile, cifrele pe an nu sunt de folosit (secțiunea de mai sus). Restul limitelor de
mai sus rămân.

### Pragul de vânzare în randament

Exercițiu, netestat. Partea a doua a ideii autorului: vânzarea pusă la randamentul cumpărării minus
0,1 · 0,25 · 0,5 puncte, cu prețul din `pret_net` (`exercitiu_sub_piata.py`, `vanzare_la_prag`).
Ordinul de vânzare stă din ziua decontării cumpărării; se socotește executat la prețul lui în prima zi
cu cel puțin 10 titluri al cărei maxim ajunge la el. Neexecutat până la 28 de zile, vânzarea e cea de
mai sus (prețul mediu al primei zile de după termen). Pe an, rezultatul se duce pe toată fereastra de
28 de zile: banii vânduți devreme așteaptă, fără dobândă. Comisioanele, la ambele capete, ca mai sus.

28 de zile, mediana diferenței față de ținere, în puncte pe an (cât din cumpărări trec de ținere), pe
rândul „toate”; în paranteză, câte vânzări s-au făcut la prag din câte cumpărări:

| Cumpărarea | Vânzarea la 28 de zile | −0,10 p. | −0,25 p. | −0,50 p. |
|---|---|---|---|---|
| la referință | −2,09 (37%) | −6,85 (5%; 846 / 1102) | −4,97 (22%; 589 / 1089) | −2,30 (34%; 292 / 1070) |
| 0,25% sub piață | −0,99 (45%) | −6,64 (7%; 286 / 371) | −4,52 (30%; 227 / 370) | −1,80 (37%; 106 / 362) |
| 0,5% sub piață | +1,92 (59%) | −4,77 (10%; 164 / 197) | −3,37 (38%; 113 / 197) | −0,73 (47%; 68 / 194) |
| 1% sub piață | +7,72 (62%) | −4,46 (10%; 56 / 68) | −0,59 (47%; 45 / 68) | +1,56 (53%; 29 / 68) |

La 6 ani, −0,25 p.: 0,25% sub piață +1,65 (față de −0,44 fără prag), 0,5% +4,00 (față de +2,43),
1% +4,74 (față de +9,63). Cumpărările diferă puțin de la o coloană la alta (n): ziua vânzării mută
refuzurile din lunile fără dată de referință; cumpărări plus refuzuri dau tot 1182 la referință.

**Cum se citește.**
- **Vânzarea la prag nu bate vânzarea la 28 de zile**, la nicio cumpărare, pe rândul „toate”. Un prag
  mic se atinge repede, încasează un câștig mic, iar banii așteaptă restul ferestrei.
- **La 2 ani, −0,10 p. nu trece niciodată de ținere** (0% din cumpărări, la toate cele patru
  cumpărări): acolo 0,1 puncte sunt ~0,1% din preț, sub cele 0,2% comisioane. E pragul 0,2% / D din
  secțiunea de mai sus, văzut pe istoric.
- **La 6 ani, −0,25 p. ajută la reducerile mici** și strică la 1%: tot zgomot până la verificare.

**Ce nu acoperă.** Banii vânduți devreme sunt socotiți fără dobândă până la capătul ferestrei; dacă ar
intra imediat în altă cumpărare, cifrele ar ieși mai bune, dar nu se știe dacă următorul ordin s-ar
executa. Execuția la prag e o limită de sus (coada la prețul ordinului nu se vede). Variante încercate
până aici, în tot exercițiul: 2 orizonturi × 8 cumpărări (reperul, 3 reduceri, 4 praguri în randament)
plus 4 cumpărări × 3 praguri de vânzare = 28; nicio perioadă nefolosită pentru verificare
(deciziile închise (private)): toate cele 6 luni au intrat în construcție.

### Grila: regula aleasă pe 4 luni, verificată pe 2

Exercițiu, netestat. Cerut de autor pe 2 noiembrie 2026: toate pragurile de cumpărare și de vânzare,
pe ferestre de una și două luni, ca să se vadă unde a fost cel mai bun randament net pe an. Planul de
mai jos e comis înaintea rulării (`Principii.md`, 8; deciziile închise (private): variantele numărate,
verificarea pe o perioadă nefolosită).

**Planul.**
- **Datele:** cele 20 de emisiuni din `date/piata/bvb/istoric/` (29.04 – 30.10.2026), numai cele din
  2025 încoace, în lei.
- **Variantele: 8 cumpărări × 4 vânzări × 2 ferestre = 64.** Cumpărările: la referință; 0,25 · 0,5 · 1%
  sub piață; randamentul referinței plus 0,1 · 0,25 · 0,5 · 1 punct. Vânzările: la capătul ferestrei,
  la prețul mediu; la prag, randamentul cumpărării minus 0,1 · 0,25 · 0,5 puncte, cu capătul ferestrei
  ca plasă. Ferestrele: 28 și 56 de zile. Regulile sunt cele din secțiunile de mai sus
  (`exercitiu_sub_piata.py`, `cazuri`), neschimbate.
- **Măsura:** pe fiecare cumpărare, randamentul net pe an (după comisioanele de la ambele capete, dus pe
  toată fereastra) minus ținerea până la scadență de la același preț; pe variantă, mediana acestor
  diferențe, pe toate duratele adunate.
- **Construcția:** cumpărările vândute, cu fereastra încheiată, înainte de 1.09.2026.
- **Alegerea:** varianta cu cea mai mare mediană în construcție, dintre cele cu cel puțin 30 de
  cumpărări acolo. Una singură.
- **Verificarea:** cumpărările din 1.09.2026 încolo, numai pentru varianta aleasă și pentru reper (la
  referință, vânzarea la capătul ferestrei, aceeași fereastră). O singură rulare. Trece dacă mediana
  ei în verificare e peste zero și peste a reperului. Sub 30 de cumpărări în verificare: neverificabilă,
  nu „trecută”. Celelalte variante nu se rulează pe verificare.

**Ce se știe dinainte că strică verificarea.**
- **Lunile de verificare nu sunt neatinse:** secțiunile de mai sus au rulat 28 de variante pe toate cele
  6 luni, deci lista variantelor a fost aleasă după ce s-au văzut. Lista le cuprinde pe toate cele
  încercate, ca să nu fie aleasă după rezultat.
- **Fereastra de 56 de zile abia intră în verificare:** cumpărările din septembrie trebuie vândute până
  la 30.10, deci rămân câteva zile. Dacă e aleasă, va ieși probabil neverificabilă.
- Două luni de verificare, pe o singură perioadă de dobânzi: o trecere spune puțin, o cădere spune mai
  mult.

**Rularea** (o singură dată, după commit-ul planului; `py -m mymoneylab.exercitiu_grila`, cu `src/` pe
cale). Construcția, primele cinci, puncte pe an față de ținere (n; cât din cumpărări trec de ținere):

| Fereastra | Cumpărarea | Vânzarea | Mediana | n | Peste ținere |
|---|---|---|---|---|---|
| 28 de zile | randament +1 p. | la capăt | +8,63 | 8, neeligibilă | 88% |
| **28 de zile** | **1% sub piață** | **la capăt** | **+7,72** | **40, aleasă** | 65% |
| 56 de zile | 1% sub piață | la capăt | +3,50 | 32 | 75% |
| 28 de zile | 0,5% sub piață | la capăt | +3,21 | 118 | 69% |
| 28 de zile | randament +0,5 p. | la capăt | +3,07 | 41 | 68% |

Reperul în construcție: 28 de zile +0,93 (596), 56 de zile +1,26 (376). Toate vânzările la prag stau
sub vânzarea la capăt cu aceeași cumpărare și fereastră; pragul −0,10 p. e ultimul la fiecare cumpărare.

Verificarea, cumpărări din 1.09.2026: varianta aleasă +9,76 (20 de cumpărări, 80% peste ținere);
reperul −6,66 (257, 20%). **Verdictul, după plan: neverificabilă** — 20 de cumpărări, sub pragul de
30. Cifra de +9,76 nu e o trecere.

**Cum se citește.**
- **În ambele perioade, ordinul cu 1% sub piață a stat peste ținere, iar reperul a căzut** în
  septembrie–octombrie (dobânzile au urcat). Același semn în ambele, dar pe 40 și 20 de cumpărări.
- **Vânzarea la prag n-a câștigat nicăieri** față de vânzarea la capătul ferestrei.
- **Fereastra de 56 de zile n-a bătut-o pe cea de 28** la nicio cumpărare din primele cinci.
- Verificarea se reface pe cumpărările de după 30.10.2026, când istoricul se prelungește (datoria 20):
  aceeași variantă, fără altă alegere. Refăcută pe 76 de emisiuni: secțiunea „Pe istoricul lipit” (trece; pe cele 56
  nevăzute, la limită).

### Ordinul pus seara pentru licitația de deschidere (ideea autorului)

Exercițiu, netestat. Cerut de autor pe 2 noiembrie 2026: un ordin de cumpărare pus seara, cu o reducere
față de prețul văzut atunci, care să prindă licitația de deschidere de a doua zi; cât de des trece, câte
titluri, și dacă ~0,25% reducere acoperă comisioanele. Comanda: `py -m mymoneylab.exercitiu_sub_piata
--tinere`, rândurile „la deschidere”.

**Regula** (`exercitiu_sub_piata.py`, `cazuri`, `la_deschidere`): referința e închiderea zilei
precedente cu tranzacții („Pret referinta” de la broker, cea văzută seara); limita = referința ×
(1 − reducere); executat dacă prețul de deschidere al zilei a coborât până la limită, la prețul limitei.
Restul, ca la ordinul sub piață: zilele cu cel puțin 10 titluri, vânzarea la prețul mediu după 7 sau 28
de zile, comisioanele la ambele capete, comparația cu ținerea. Variantele noi: 5 reduceri (0 · 0,1 ·
0,25 · 0,5 · 1%) × 2 orizonturi = 10; plus o probă optimistă (4 reduceri, prin heredoc). Toate pe cele
6 luni, fără perioadă de verificare.

**Cât de des** (probă prin heredoc, pe toate zilele de bursă de după prima tranzacție a fiecărei
emisiuni, 1.981 de ordine-zi; ziua fără tranzacții = ordin neexecutat):

| Reducerea | Deschiderea ≤ limita | și volumul zilei ≥ 48 | Minimul zilei ≤ limita |
|---|---|---|---|
| 0 | 51,7% | 879 | 60,9% |
| 0,1% | 26,4% | 448 | 40,8% |
| 0,25% | 19,0% | 315 | 30,5% |
| 0,5% | 10,3% | 166 | 17,4% |
| 1% | 3,6% | 56 | 6,2% |

Deschiderea față de închiderea precedentă, pe zilele cu tranzacții (1.543): mediana 0; un sfert din zile
deschid cu 0,22% sau mai jos, o zecime cu 0,65% sau mai jos.

**Față de ținere**, 28 de zile, rândul „toate”, mediana diferenței în puncte pe an (cât din cumpărări
trec de ținere; n):

| Reducerea | La prețul limitei | La prețul deschiderii (optimist) | Ordinul sub piață, toată ziua |
|---|---|---|---|
| 0 | −4,43 (26%; 701) | −1,51 (42%) | reperul: −2,09 (37%; 1.056) |
| 0,1% | −4,16 (27%; 356) | — | — |
| 0,25% | −2,40 (36%; 254) | +1,91 (59%) | −0,99 (45%; 357) |
| 0,5% | −1,13 (46%; 143) | +4,19 (65%) | +1,92 (59%; 192) |
| 1% | −0,20 (50%; 46) | +6,97 (72%) | +7,72 (62%; 68) |

**Cum se citește.**
- **La prețul limitei, 0,25% nu acoperă nimic:** −2,40, sub reperul cumpărării la piață (−2,09). O
  deschidere sub închiderea de aseară e o zi în care prețul coboară; reducerea se pierde în coborârea de
  după (selecția adversă). Și fără reducere, la deschidere, −4,43: cumpărătorul de dimineață ia zilele
  care scad.
- **La prețul deschiderii, aceeași regulă dă +1,91.** La licitație toate ordinele se execută la un singur
  preț, cel mult limita; dacă prima tranzacție a zilei a fost licitația, ordinul ar fi plătit prețul
  deschiderii, nu limita. Diferența dintre cele două coloane, ~4 puncte pe an, e cât valorează să știi
  ce s-a întâmplat la 10:00.
- **Adevărul e între cele două, și fișierul zilnic nu-l spune:** nu arată dacă deschiderea a fost
  licitația, câte titluri s-au schimbat la ea, nici cât ar fi urcat prețul licitației cu ordinul
  autorului în plus. Optimistul e o limită de sus: ordinul cu limita mai jos decât ceilalți cumpărători
  se execută ultimul.
- **Câte titluri:** fișierul zilnic nu desparte volumul licitației. Pe 2.11.2026, la R3610A, licitația
  de deschidere a avut 46 de titluri (ghidul ordinului): cât cantitatea autorului, dintr-o zi.

**Ce trebuie ca să se închidă:** tranzacțiile una câte una (`Trades`, execuțiile „FIX” la 10:00, prețul
și cantitatea; datoria 6) și răspunsul experimentului de diseară (dacă un ordin „DAY” pus seara intră în
predeschidere; ghidul, „Ce se întâmplă cu un ordin până la execuție”). Până atunci, alegerea reducerii
nu se face: ar fi aleasă pe o limită de sus.

### Ținta de 20% pe an, cu cuponul: plan

Exercițiu, netestat. Cerut de autor pe 2 noiembrie 2026: o strategie de cicluri scurte cumpărare–vânzare
care să aducă 20% pe an pe toată suma, cu tot cu dobânda. Socoteala dinainte: +0,5 lei pe titlu la 98
dă +0,31% net după comisioane; cu dobânda pe zilele ținute, 20% pe an cere un ciclu la cel mult 10 zile,
30% la cel mult 6. O probă prin heredoc, pe toate cele 6 luni, a găsit +0,5 atins în 10 zile după 38%
din cumpărări (în 6 zile, 30%). Planul de mai jos e comis înaintea rulării.

**Regula, pe o emisiune, cu 5.000 de lei dedicați ei** (`exercitiu_tinta.py`):
- **Banii merg pe rând, nu pe cazuri independente:** o singură poziție odată; după o vânzare, banii
  sunt din nou disponibili în ziua decontării ei (T+2); până atunci și între cicluri stau fără dobândă.
- **Cumpărarea:** în fiecare zi cu tranzacții, cât banii sunt liberi, ordin la referință × (1 − d),
  referința fiind prețul mediu al zilei precedente cu tranzacții. Executat dacă minimul zilei ajunge la
  el și volumul zilei e cel puțin cantitatea; cantitatea = ⌊banii / ((limita + dobânda la decontare) ×
  1,001)⌋.
- **Vânzarea la țintă:** din ziua următoare cumpărării, la prețul de cumpărare + t lei; executată în
  prima zi al cărei maxim ajunge la ea, cu volumul cel puțin cantitatea, la prețul țintei.
- **Termenul:** dacă ținta nu s-a atins în T zile calendaristice, vânzarea la prețul mediu al primei zile
  cu tranzacții de la termen încolo. „Fără termen”: ordinul la țintă rămâne până se execută.
- **Costurile și dobânda:** comisionul profilului „Fidelis emis din 2025” la ambele capete, pe valoarea
  cu dobânda; dobânda acumulată plătită și încasată la decontări; cuponul, dacă poziția a fost ținută
  peste data de referință.
- **Măsura:** valoarea la capătul perioadei (banii, plus poziția deschisă la prețul mediu al ultimei
  zile, cu dobânda, minus comisionul de vânzare), dusă pe an compus: (valoare / 5.000) ^ (365 / zile) − 1.
  **Reperul:** cumpărat în prima zi a perioadei la prețul mediu și ținut, evaluat la fel.

**Variantele: 3 × 3 × 3 = 27.** d = 0 · 0,25 · 0,5%; t = +0,3 · +0,5 · +0,75 lei; T = 6 · 10 zile sau
fără termen.

**Construcția și verificarea.** Construcția: 29.04 – 31.08.2026, fiecare emisiune pornită cu bani în
prima ei zi cu tranzacții din perioadă, poziția deschisă evaluată pe 31.08. Verificarea: 1.09 –
30.10.2026, pornită din nou cu bani. În fiecare perioadă intră emisiunile cu cel puțin 40 de zile de
bursă în ea (de la listare). Pe variantă: mediana pe emisiuni a randamentului pe an.
- **Alegerea:** cea mai mare mediană în construcție, dintre variantele cu cel puțin 30 de cicluri
  încheiate pe toate emisiunile. Una singură.
- **Verificarea:** o singură rulare, numai varianta aleasă și reperul. **Trece** dacă mediana în
  verificare e cel puțin 20% pe an și peste a reperului. Sub 30 de cicluri încheiate în verificare:
  neverificabilă, nu „trecută”.

**Ce se știe dinainte că strică verificarea.**
- Septembrie–octombrie nu sunt neatinse: exercițiile de mai sus și proba de 38% le-au văzut. Lista
  variantelor e fixată aici, înainte de rulare.
- Vânzarea la țintă e o limită de sus: maximul zilei nu spune câte titluri s-au schimbat la el.
  Cumpărarea la limită, la fel, cu minimul.
- O singură perioadă de dobânzi, care au urcat în octombrie. 2 luni de verificare: o trecere spune
  puțin, o cădere spune mai mult.
- Ducerea pe an a unei perioade de 2–4 luni mărește orice abatere.

### Ținta de 20% pe an: rularea

Rulat pe 2 noiembrie 2026, după commit-ul planului (`d191936`) și al codului (`db1c37d`):
`py -m mymoneylab.exercitiu_tinta`, cu `src/` pe cale. **Două abateri de la plan, ambele înaintea
oricărui rezultat sau fără efect asupra lui:** prima rulare s-a oprit la R2709A, unde dobânda nu se poate
calcula în cele 30 de zile dinaintea cuponului fără data de referință; zilele acestea se sar și se
numără, ca în exercițiul ordinului sub piață (`6acdc44`). A doua: contorul „la țintă” număra și vânzările
refuzate; reparat după rulare, medianele, alegerea și verdictul au ieșit identice.

**Construcția, 29.04 – 31.08.2026**, 14 emisiuni. Mediana pe emisiuni, % pe an cu dobânda (cicluri
încheiate, din care la țintă; poziții deschise la capăt, din 14):

| Varianta | Mediana | Cicluri | Deschise |
|---|---|---|---|
| reperul: cumpărat în prima zi și ținut | **+7,91%** | — | 14 |
| 0,25% sub, +0,75 lei, fără termen | +7,57% | 19 (19), neeligibilă | 11 |
| 0% sub, +0,75 lei, fără termen | +7,43% | 18 (18), neeligibilă | 12 |
| **0,25% sub, +0,5 lei, fără termen** | **+7,11%** | **36 (36), aleasă** | 9 |
| 0,5% sub, +0,5 lei, fără termen | +5,50% | 51 (51) | 5 |
| 0,5% sub, +0,5 lei, termen 6 zile | +3,95% | 84 (56) | 2 |
| 0,25% sub, +0,5 lei, termen 10 zile | +1,74% | 103 (48) | 4 |
| 0,25% sub, +0,5 lei, termen 6 zile | +0,08% | 120 (50) | 4 |
| 0% sub, +0,3 lei, termen 6 zile (ultima) | −5,16% | 161 (79) | 9 |

Toate cele 27 de variante stau sub reper. **Nicio emisiune n-a ajuns la 20% pe an în nicio variantă**;
reperul, într-una.

**Verificarea, 1.09 – 30.10.2026**, 17 emisiuni: varianta aleasă +4,10% (9 cicluri, toate la țintă;
14 poziții deschise la capăt), reperul +4,89%. **Verdictul, după plan: neverificabilă** — 9 cicluri, sub 30.
Chiar ca cifră, e sub reper și departe de 20%.

**Cum se citește.**
- **Fără termen, banii se blochează:** ținta vine, dar rar. 36 de cicluri pe 14 emisiuni în 4 luni
  înseamnă ~2,6 pe emisiune; pentru 20% pe an trebuiau ~12 (unul la 10 zile). Între timp poziția aduce
  doar cuponul, ca ținerea, și uneori pierde din preț.
- **Cu termen, ciclurile sunt dese, dar vânzările forțate pierd:** la 0,25% sub, +0,5 lei, termen 10 zile,
  48 din 103 cicluri au atins ținta (47%, peste cei 4 din 10), iar rezultatul e +1,74% pe an. Celelalte
  55 s-au vândut la prețul zilei, adesea sub cumpărare, plus 0,2% comisioane de fiecare dată.
- **„Prima de risc”** (numele autorului): riscul asumat de a fi unul din cei 4 din 10 la care ținta vine
  la timp. Pe istoric, chiar cu ~5 din 10 la țintă și cu regulile aplicate fără abatere, câștigul celor
  la țintă nu acoperă ce pierd ceilalți: o vânzare la țintă aduce +0,31%, o vânzare forțată pierde
  comisioanele și mișcarea prețului.
- **Ce strică cifrele, în ambele sensuri:** execuțiile la minimul și la maximul zilei sunt limite de sus
  (rezultatele reale ar fi mai slabe); zilele refuzate (până la 44 la variantele fără reducere) țin pozițiile
  deschise mai mult decât ar fi în realitate; o singură perioadă, cu dobânzile în urcare în
  septembrie–octombrie; ducerea pe an a 2–4 luni mărește abaterile.

**Concluzia, pe datele de acum:** ciclurile scurte la +0,3 … +0,75 lei pe titlu nu se apropie de 20% pe
an pe emisiunile Fidelis în lei; nicio variantă n-a trecut nici de ținere. Variantele încercate în tot
exercițiul: 28 + 64 (grila) + 10 (deschiderea) + 27 (ținta) = 129.

## Pe istoricul lipit: 76 de emisiuni

Exercițiu, netestat. Refăcut pe 2 noiembrie 2026, după lipirea istoricului (`istoric_lipit.py`): cele 20
de fișiere xlsx și descărcarea din cod din 2.11.2026, zi cu zi (1.558 de rânduri comune, identice); toate
cele 76 de emisiuni din 2025 încoace, în lei, 29.04 – 2.11.2026. Regulile, variantele și pragurile sunt
cele de mai sus, neschimbate; nicio variantă nouă (tot 129). Comenzile: `py -m mymoneylab.exercitiu_sub_piata
[--tinere]`, `py -m mymoneylab.exercitiu_grila`, `py -m mymoneylab.exercitiu_tinta`, cu `src/` pe cale.
Cifrele vechi, pe 20, sunt cele din secțiunile de mai sus; rularea pe xlsx le reproduce
(`tests/numai_xlsx.py` dă dosarul numai cu ele).

**Grila și ținta nu aleg din nou.** Varianta aleasă e fixată în cod (`ALEASA`, din rularea pe 20); pe
istoricul prelungit se verifică tot ea. Ce ar alege construcția pe 76 se tipărește, dar nu se verifică.

### Ordinul zilnic sub piață, pe 76

Mediana rezultatului pe titlu, 28 de zile, după comisioane (n), rândul „toate”; refuzate: 797 pe 28 de
zile (toate variantele), 550 pe 7:

| | Reper | 0,25% sub piață | 0,5% sub piață | 1% sub piață |
|---|---|---|---|---|
| pe 76 | +0,421% (4033) | +0,469% (1315) | +0,615% (702) | +0,847% (241) |
| pe 20 (mai sus) | +0,389% (1056) | +0,485% (357) | +0,718% (192) | +1,172% (68) |

**Selecția adversă e mai mare pe 76:** din reducere, execuțiile păstrează peste reper 0,05 din 0,25,
0,19 din 0,5 și 0,43 din 1 punct (pe 20: 0,10; 0,33; 0,78). Pierdute: 0,20 · 0,31 · 0,57 puncte.

Față de ținere, 28 de zile, mediana diferenței în puncte pe an (cât din cumpărări trec de ținere):

| Durata | Reper | 0,25% sub piață | 0,5% sub piață | 1% sub piață |
|---|---|---|---|---|
| toate, pe 76 | −1,81 (41%) | −1,32 (45%) | +0,61 (52%) | +3,48 (56%) |
| toate, pe 20 | −2,09 (37%) | −0,99 (45%) | +1,92 (59%) | +7,72 (62%) |
| 2 ani (34 de emisiuni) | −1,90 (38%) | −0,94 (45%) | +0,85 (54%) | +4,63 (61%) |
| 6 ani (12) | −1,71 (44%) | −0,05 (50%) | +2,75 (60%) | +10,39 (65%) |
| 10 ani (5) | −8,52 (26%) | −6,64 (34%) | −4,73 (44%) | −3,84 (40%) |
| 4 ani (17) | −0,19 (50%) | −5,54 (42%) | −2,77 (45%) | −2,05 (48%) |

Duratele de 3 și 5 ani (câte 4 emisiuni) au 289 și 354 de cumpărări la reper și 8 și 14 la 1%: zgomot. Ordinul
pus în randament, pe 76: +0,1 p. −1,57 (1471), +0,25 p. −0,64 (705), +0,5 p. +2,11 (253), +1 p. +8,98
(63). Pus seara pentru deschidere, la prețul limitei: 0 −3,90 (2486), 0,1% −4,11 (1237), 0,25% −3,20 (906),
0,5% −2,06 (504), 1% −2,01 (163); pe 20 erau −4,43 · −4,16 · −2,40 · −1,13 · −0,20.

**Cum se citește.**
- **Concluziile de pe 20 rămân în direcție, dar se micșorează:** ordinul sub piață trece de ținere de la
  0,5% în sus (+0,61, nu +1,92), iar 1% sub piață aduce +3,5 puncte, nu +7,7. Pierderea vine de pe cele 56
  noi: acolo execuțiile păstrează peste reper 0,02 · 0,12 · 0,26 puncte (2.957 de cumpărări la reper);
  pe cele 20, pe istoricul lipit, 0,09 · 0,33 · 0,79 (1.076).
- **La 10 ani, tot nicio variantă nu trece de ținere.** La 4 ani, reperul e aproape de ținere (−0,19),
  dar reducerile pierd: pe emisiuni subțiri, o execuție sub piață e mai des o zi în care prețul coboară.
- **Ordinul de deschidere, la prețul limitei, stă sub reper la orice reducere** (−2,01 … −4,11 față de
  −1,81). Rămâne nealeasă: așteaptă `Trades` (datoria 6).

### Grila, verificarea pe 76

Varianta aleasă pe 20: **1% sub piață, vânzarea la capăt, 28 de zile.** Pe 76, construcția (cumpărări
vândute înainte de 1.09.2026): ea +6,79 (126 de cumpărări, 66% peste ținere), reperul +1,27 (2.247). Pe
76, construcția ar alege „randament +1 p., la capăt, 28 de zile”: +13,91 (33); nu se verifică.

**Verificarea, cumpărări din 1.09.2026 încolo:** varianta aleasă **+8,26 (73 de cumpărări, 64% peste
ținere)**, reperul −5,92 (980, 25%). **Verdictul, după plan: trece** — 73 de cumpărări, peste pragul de
30; mediana peste zero și peste a reperului.

**Ce slăbește trecerea, spus dinainte și văzut acum:**
- **Pe 20 din cele 76, septembrie–octombrie fuseseră deja văzute** (rularea din plan). Despărțite, numai
  pentru varianta aleasă și reper: pe cele 56 nevăzute, **+0,83 (48 de cumpărări, 54%)**, reperul −5,76
  (703); pe cele 20, +10,56 (25), reperul −6,17 (277). Pe datele nevăzute trece, dar la limită: +0,83
  puncte pe an peste ținere, cu ~1% reducere care s-ar executa rar.
- O singură perioadă de dobânzi, în urcare în septembrie–octombrie: reperul cade, ordinul sub piață
  câștigă din căderea prețurilor. Execuția la minimul zilei e o limită de sus.
- Cumpărările din aceeași zi, pe emisiuni diferite, nu sunt independente: 73 nu înseamnă 73 de probe.

### Ținta de 20% pe an, verificarea pe 76

Varianta aleasă pe 20: **0,25% sub, +0,5 lei, fără termen.** Construcția, 29.04 – 31.08.2026, 60 de
emisiuni: reperul +9,07%; toate cele 27 de variante sub el (cea mai bună, 0,25% sub, +0,75 lei, fără
termen, +7,73%, 97 de cicluri, pe care ar alege-o acum; nu se verifică); varianta aleasă +6,73% (160 de
cicluri). Nicio emisiune la 20% în nicio variantă; reperul, într-una.

**Verificarea, 1.09 – 30.10.2026, 68 de emisiuni:** varianta aleasă **+3,54% (33 de cicluri, toate la
țintă; 62 de poziții deschise la capăt)**, reperul +4,59%. **Verdictul, după plan: nu trece** — mediana
sub 20% și sub reper.

Despărțite: pe cele 51 noi, +3,52% (24 de cicluri), reperul +4,70%; pe cele 17 vechi, +4,10% (9), reperul
+3,64%. Pe cele 17, reperul era +4,89% pe xlsx: istoricul lipit adaugă 30.10 la R2706B și R3606A (xlsx-ul
lor se oprea pe 29.10), iar evaluarea de la capăt se mută pe ziua aceea (R3606A: +9,22% → +2,99%).
Pe xlsx, rularea dă iar +4,10% și +4,89%.

**Concluzia rămâne:** ciclurile scurte nu se apropie de 20% pe an și nu bat ținerea.

## Rotația între emisiuni, pe curbă: plan

Exercițiu, netestat. Ideea autorului: „cheia e să nu te blochezi pe o emisiune”. Pe teorie, e exercițiul
5 (valoarea relativă pe curbă): o emisiune scumpă față de curbă se schimbă pe una ieftină, în așteptarea
revenirii. Fără vânzare în lipsă, se joacă numai așa: vinzi ce ai și cumperi ieftina. Curba e cea din zona
7 (`docs/Curba.md`, `curba.py`). Planul de mai jos e comis înaintea rulării (`exercitiu_rotatie.py`).

**Întrebarea: dacă ții emisiunea A și curba spune că B e mai ieftină, merită schimbul?** Se măsoară pe
fiecare zi și pe fiecare emisiune ținută, nu pe un singur drum: un drum ar da o cifră pe perioadă.

**Regula, pe o zi D și o emisiune ținută A:**
- **Semnalul** vine din curba zilei de bursă precedente, D−1, adică după închiderea ei, cu abaterea în
  lei pe titlu (`curba.abateri`). Numai în D−1 se compară A și B: amândouă trebuie să aibă punct pe curba
  din D−1.
- **B** e emisiunea cu cea mai mare abatere în lei (cea mai „ieftină”) dintre cele eligibile. Eligibile
  sunt emisiunile tranzacționate în D−1 și în D, cu volumul din D cel puțin cât cantitatea. A e și ea
  eligibilă, cu aceeași condiție de volum, ca să poată fi vândută. Schimbul are loc dacă abaterea lui B
  minus abaterea lui A e cel puțin pragul.
- **Execuția, în ziua D, la prețul mediu al zilei:** vânzarea lui A și cumpărarea lui B. Cantitatea e
  cea pe care 5.000 de lei o cumpără din A în ziua D: ⌊5.000 / ((preț + dobândă) × 1,001)⌋.
- **Ieșirea:** la prețul mediu al primei zile cu tranzacții de după 28 de zile, cel mult 10 zile mai
  târziu, ca în `exercitiu_sub_piata.iesire`. Separat pentru A și pentru B. Fără o asemenea zi,
  evenimentul nu intră și se numără.
- **Comparația, pe titlul de A ținut în D:**
  - *rămânerea:* încasarea din vânzarea lui A la ieșire, cu cuponul dacă a fost încasat pe drum;
  - *schimbul:* încasarea din vânzarea lui A în D, după comision, înmulțită cu (1 + rezultatul lui B).
    Rezultatul lui B se calculează ca în `exercitiu_sub_piata.rezultat`: cumpărat în D, vândut la
    ieșire, comisionul la ambele capete, cuponul.
  - *diferența:* (schimbul − rămânerea) / (prețul lui A + dobânda în D), în % pe fereastră. Se raportează
    și în lei la 5.000 (× 50).
  - Comisionul e cel al profilului „Fidelis emis din 2025”, pe valoarea cu dobânda.
  - Fracțiunea de titlu din B e o simplificare. Restul rămas la un număr întreg de titluri ar sta
    fără dobândă, ~1% din sumă.
- O zi în care dobânda nu se poate calcula (datoria 18) e sărită și numărată.

**Reperul, schimbul fără semnal:** în aceeași zi D, A schimbată pe fiecare altă emisiune eligibilă din
același univers, oricare ar fi abaterea ei. Fiecare pereche (A, B') e un caz. Reperul spune cât costă un
schimb oarecare: comisionul și o altă emisiune.

**Variantele: 3 × 2 = 6.**
- **Pragul** (abaterea lui B − abaterea lui A): 0,25, 0,5 sau 1 leu pe titlu. Un dus-întors costă ~0,4
  lei, cu diferența bid-ask.
- **Universul lui B:** toate duratele, sau numai cele la cel mult 1 an de durata rămasă a lui A. Cu
  toate duratele, schimbul poate fi un pariu pe durată, nu pe abatere.

**Construcția și verificarea.**
- **Datele:** istoricul lipit, toate cele 76 de emisiuni din 2025 încoace, în lei, 29.04 – 2.11.2026.
- **Construcția:** evenimentele cu ambele ieșiri înainte de 1.09.2026.
- **Alegerea:** varianta cu cea mai mare mediană a diferenței în construcție, dintre cele cu cel puțin
  30 de evenimente. Una singură.
- **Verificarea:** evenimentele cu D din 1.09.2026 încolo, numai pentru varianta aleasă și reperul ei
  (același univers). O singură rulare.
- **Verdictul.** Trece dacă mediana diferenței e peste zero și peste a reperului. Sub 30 de evenimente
  în verificare: neverificabilă, nu „trecută”. Celelalte variante nu se rulează pe verificare.
- Ce ar alege construcția pe istoricul prelungit se va arăta, dar nu se verifică. Varianta aleasă se
  fixează în cod (`ALEASA`), ca la grilă.

**Ce se știe dinainte că strică verificarea.**
- **Septembrie–octombrie nu sunt neatinse.** Curba din aceeași zi (`docs/Curba.md`) a arătat abaterile
  pe toate lunile: emisiunile fără „+1 p.” listate din august încoace stau sub curbă, iar R3002A și
  R3003A stau peste curbă aproape în fiecare zi. Lista variantelor e fixată aici, înainte de rulare.
- **Prețul mediu e o limită de sus.** Schimbul vinde și cumpără o dată în plus, iar un vânzător grăbit ar
  lua bid-ul, un cumpărător grăbit ask-ul. Diferența bid-ask nu intră; la R3202A e ~0,2%.
- **Evenimentele nu sunt independente.** În aceeași zi, multe A trec pe aceeași B, iar ferestrele de 28
  de zile se suprapun. 30 de evenimente nu înseamnă 30 de probe.
- **Închiderea din D−1 e o singură tranzacție.** Pe emisiunile subțiri, „ieftina” e des o ultimă
  tranzacție mică.
- O singură perioadă de dobânzi, în urcare în septembrie–octombrie. O trecere spune puțin, o cădere
  spune mai mult.

## Rotația între emisiuni: rularea

Exercițiu, netestat. Rularea s-a făcut o singură dată, după commit-ul planului (`353f4cd`):
`py -m mymoneylab.exercitiu_rotatie`, cu `src/` pe cale, pe 29.04 – 2.11.2026. Varianta aleasă e fixată în
`ALEASA`. Diferența e schimb − rămânere pe 28 de zile, pe titlul de A, după comisioane: mediana, în % și
în lei la 5.000, și cât din evenimente sunt peste zero.

**Construcția** (ambele ieșiri înainte de 1.09.2026):

| Varianta | n | Mediana | În lei la 5.000 | Peste zero |
|---|---|---|---|---|
| **prag 1 leu, toate duratele** | **598, aleasă** | **+0,555%** | **+27,76** | 72% |
| prag 1 leu, durata ±1 an | 235 | +0,381% | +19,05 | 66% |
| prag 0,5 lei, toate duratele | 1.218 | +0,294% | +14,68 | 63% |
| prag 0,25 lei, toate duratele | 1.473 | +0,218% | +10,89 | 61% |
| prag 0,5 lei, durata ±1 an | 785 | +0,082% | +4,08 | 53% |
| prag 0,25 lei, durata ±1 an | 1.168 | +0,008% | +0,42 | 51% |
| reper, toate duratele | 43.053 | −0,202% | −10,09 | 39% |
| reper, durata ±1 an | 18.109 | −0,201% | −10,07 | 35% |

Reperul, −0,20%, e cât cele două comisioane în plus (0,1% + 0,1%): un schimb oarecare nu câștigă nimic
peste ele. Au rămas pe dinafară 1.056 de zile fără ieșire la 28 de zile și 578 de zile cu dobânda
necalculabilă (datoria 18).

**Verificarea**, cu D din 1.09.2026 încolo: varianta aleasă **−0,177% (252 de evenimente, 40% peste
zero), −8,87 lei la 5.000**. Reperul a dat −0,201% (18.984). **Verdictul, după plan: nu trece**, fiindcă
mediana e sub zero. E puțin peste reper, cu 0,02 puncte.

**Despărțite**, pe evenimentele aceleiași rulări, fără altă variantă:

| | Construcția | Verificarea |
|---|---|---|
| B mai lungă decât A | +0,694% (404) | −0,239% (177) |
| B mai scurtă sau la fel | +0,310% (194) | −0,010% (75) |
| B = R3002A | +0,161% (47) | −0,110% (104) |
| B altele | +0,595% (551) | −0,263% (148) |

Construcția are 63 de zile distincte, 59 de A și 29 de B. Verificarea are 25 de zile, 58 de A și numai
10 B.

**Cum se citește.**
- **Câștigul din construcție vine mai ales din pariul pe durată.** Două treimi din schimburi duc spre o
  emisiune mai lungă, iar ele au câștigat cel mai mult în mai–august. În septembrie–octombrie,
  dobânzile au urcat și tot ele au pierdut cel mai mult. Universul „durata ±1 an”, care scoate
  pariul pe durată, a stat sub „toate duratele” la fiecare prag din construcție.
- **În verificare, B e de cele mai multe ori R3002A** (104 din 252). R3002A stă peste curbă în 94% din
  zile (`docs/Curba.md`). O abatere care nu revine e exact „capcana” din teorie (5). Dacă e capcană
  sau moment judecă autorul; aici, schimbul pe ea a pierdut și el (−0,11%).
- **Cele 252 de evenimente nu sunt 252 de probe.** Vin din 25 de zile, iar o zi mută zeci de A pe
  aceeași B.
- **Prețul mediu e o limită de sus.** Cu diferența bid-ask, fiecare schimb ar mai pierde ~0,2%.
- Verificarea se reface pe evenimentele de după 2.11.2026, când istoricul se prelungește (datoria 20):
  aceeași variantă, fără altă alegere.

## Exercițiul 1 din SPEC și tabelul R2706A din analiza manuală

### Ce s-a găsit înainte

`SPEC.md` („Etapa 1”) cere exerciții „începând cu refacerea exactă a tabelelor din analiza manuală” și
Exercițiul 1: „vinzi când câștigul din preț, după comisioanele de cumpărare și vânzare, ajunge la 1%
înmulțit cu lunile de deținere; dobânda se raportează separat”. Până pe 3 noiembrie 2026 nu s-au făcut:
`git log` n-are niciun commit pe ele, testele refac din analiza manuală numai lichiditatea
(`tests/test_lichiditate.py`), iar secțiunea 8 de mai sus le pomenește fără măsură. Ținta de 20% pe an
(`exercitiu_tinta.py`) e altă regulă: ținta fixă în lei, nu crescătoare cu lunile; grila vinde la capătul
ferestrei. Nu le-au înlocuit.

### Refacerea tabelului R2706A (probă prin heredoc, înaintea planului)

Pe dosarul numai cu xlsx-urile autorului (`tests/numai_xlsx.py`), R2706A, 29.04 – 28.10.2026 (125 de zile cu
tranzacții, ca în analiza manuală). Regulile din `docs/Investitii-trecere.md`, „Strategia testată”: 1.000 de
lei, cantitatea ⌊1.000 / ((preț + dobândă) × 1,001)⌋, prețul mediu la ambele capete, comisionul 0,1% pe
valoarea cu dobânda, cuponul dacă titlul e ținut la data de referință. Ce nu scria acolo și s-a încercat:

| Încercat | Rezultatul |
|---|---|
| luna calendaristică, dobânda observată (Valoare / Volum − mediu), filtrul de 10 titluri | 101 ferestre, mediana 4,59 — nu |
| același, cu dobânda din cupon (`dobanda.py`) | minimul −5,44 iese, restul nu |
| termenul în zile: 28, 29, 30; vânzarea în ziua cu ≥ 10 titluri sau în orice zi cu tranzacții | 30 de zile, orice zi: toate cifrele, mai puțin numărul ferestrelor (101) |
| cumpărarea în orice zi cu tranzacții (și cele 3 zile sub 10 titluri) | **o lună: refăcut exact** |
| 2 luni = 59 · 60 · 61 · 62 de zile; 4 luni = 119 … 123 | vezi tabelul de mai jos |
| anualizarea: simplă (× 365 / zile) sau compusă, pe zilele tranzacțiilor sau ale decontărilor | niciuna nu dă 5,8 / 6,7 / 7,0 |

| R2706A | ferestre | mediana | minim | maxim | ținta atinsă | ideal | pierdere | anualizat |
|---|---|---|---|---|---|---|---|---|
| 1 lună, analiza manuală | 103 | 4,36 | −5,44 | 12,45 | 2 | 9 | 10 | 5,8% |
| 1 lună = 30 de zile, aici | **103** | **4,36** | **−5,44** | **12,45** | **2** | **9** | **10** | 5,71% simplu, 5,86% compus |
| 2 luni, analiza manuală | 82 | 10,22 | 2,38 | 16,61 | 0 | 0 (cel mai bun 18,92) | 0 | 6,7% |
| 2 luni = 61 de zile, aici | **82** | 10,18 | **2,38** | 16,43 | **0** | **0 (18,92)** | **0** | 6,58% / 6,76% |
| 4 luni, analiza manuală | 37 | 21,44 | 12,83 | 28,56 | 0 | 0 (cel mai bun 33,62) | 0 | 7,0% |
| 4 luni = 122 de zile, aici | **37** | **21,44** | **12,83** | **28,56** | **0** | 0 (33,08) | **0** | 6,93% / 7,09% |

**Ce se vede:** luna din analiza manuală e de 30 de zile, cu dobânda din cupon; filtrul de 10 titluri
nu s-a aplicat zilelor de cumpărare (de aceea 103, nu 101). Pe o lună, tabelul e refăcut exact, mai puțin
anualizarea. Pe 2 și 4 luni, termenul exact nu e găsit; 61 și 122 de zile (30,5 pe lună) refac cele mai
multe cifre. Rămân nerefăcute: anualizarea, mediana și maximul pe 2 luni, cazul ideal pe 4 luni. Două
încercări pe anualizare au eșuat; nu se mai caută pe calea asta: se întreabă autorul cum a socotit-o,
dacă mai contează.

**Închis fără răspuns (autorul, 11.11.2026, datoria 22c):** analiza manuală și-a făcut treaba (R2706A pe o lună,
refăcut exact). Rămân notate, nelămurite: R3606A cu 52 de ferestre de o lună aici față de 37 în analiza manuală
(fără filtrul de 10 titluri, tot 52) și anualizarea (5,8 / 6,7 / 7,0%). Nu se mai caută.

### Exercițiul 1: plan

Exercițiu, netestat. Planul e comis înaintea primei rulări a regulii (`exercitiu_prag_lunar.py`). Proba
de mai sus a rulat numai reperul (fereastra de 30 de zile), nu regula.

- **Datele:** istoricul lipit, emisiunile din 2025 încoace, în lei, REGT (76).
- **Cumpărarea:** în fiecare zi cu tranzacții cu volumul cel puțin `volum_minim(cantitate)` (10 la 1 titlu),
  la prețul mediu al zilei, ca în analiza manuală.
- **Vânzarea, regula SPEC:** din ziua următoare cumpărării, în fiecare zi cu volumul cel puțin același
  minim, ordinul la prețul la care câștigul din preț după comisioanele de la ambele capete e r × luni %
  din totalul cumpărării, luni = zilele de la cumpărare / 30 (luna analizei manuale); dobânda nu intră în
  țintă (`costuri.pret_tinta`, ca ținta calculatorului). Executat la prețul lui, dacă maximul zilei ajunge
  la el.
- **Fără vânzare până la capătul datelor:** poziția e evaluată în ultima zi, la prețul mediu, cu
  comisionul de vânzare; numărată separat, ca „deschisă”.
- **Rezultatul pe cumpărare:** ca în celelalte exerciții (`exercitiu_sub_piata.rezultat`): încasat −
  plătit, cu dobânda la decontări și cuponul dacă titlul e ținut la data de referință; dus pe an compus
  între decontări (`pe_an`), minus ținerea până la scadență de la același preț (`tinere`). Pe variantă:
  mediana diferențelor. Zilele în care dobânda se refuză (datoria 18 și cele 30 de zile fără data de
  referință) sunt sărite și numărate.
- **Reperul:** fereastra analizei manuale: vânzarea la prețul mediu al primei zile cu tranzacții de la 30
  de zile încolo, cel mult 10 zile mai târziu (`exercitiu_sub_piata.iesire`), aceleași cumpărări.
- **Variantele: 4.** r = 0,5 · 1 · 1,5 · 2% pe lună. „Ținta de 1% e exemplu, nu prag” (SPEC).
- **Construcția:** cele 20 de emisiuni cu xlsx, pe care s-au construit exercițiile de până acum.
  **Alegerea:** cea mai mare mediană, dintre variantele cu cel puțin 30 de cumpărări. Una singură.
- **Verificarea:** celelalte 56 de emisiuni, o singură rulare, numai varianta aleasă și reperul. **Trece**
  dacă mediana e peste zero și peste a reperului. Sub 30 de cumpărări: neverificabilă.

**Ce se știe dinainte că strică verificarea.**
- Verificarea e pe alte emisiuni, nu pe altă perioadă: aceleași luni, aceleași mișcări ale dobânzilor.
- Cele 56 sunt mai noi, cu istoric mai scurt: mai multe poziții rămân deschise la capăt.
- Vânzarea la maximul zilei e o limită de sus: maximul nu spune câte titluri s-au schimbat la el.
- Ținta crește cu timpul, deci o poziție care nu prinde un salt devreme rămâne mult; pe 6 luni de date,
  pozițiile deschise trag rezultatul spre prețul ultimei zile.

### Exercițiul 1: rularea

Rulat pe 3 noiembrie 2026, o singură dată, după plan: `py -m mymoneylab.exercitiu_prag_lunar` (fără simboluri:
construcția și verificarea). 1 titlu, zilele cu cel puțin 10 titluri. Diferența față de ținere, în puncte pe an.

| Construcția, 20 de emisiuni | n | mediana | peste ținere | vândute | deschise la capăt |
|---|---|---|---|---|---|
| **1% pe lună (aleasă)** | 1.393 | **+8,06** | 67,6% | 857 | 536 |
| 1,5% pe lună | 1.393 | +6,82 | 61,7% | 742 | 651 |
| 0,5% pe lună | 1.393 | +6,40 | 76,3% | 1.034 | 359 |
| 2% pe lună | 1.393 | +1,48 | 56,7% | 632 | 761 |
| reper, fereastra de 30 de zile | 1.072 | −1,96 | 37,6% | 1.072 | 0 |

**Verificarea**, pe celelalte 56 de emisiuni: 1% pe lună **+6,98** (3.836 de cumpărări, 68,5% peste ținere;
2.248 vândute, 1.588 deschise); reperul −1,42 (2.936). **Verdictul, după plan: trece**, fiindcă mediana e peste
zero și peste a reperului. Sărite pe dobânda refuzată: 74 în construcție, 241 în verificare.

**Despărțite**, pe cumpărările aceleiași rulări, fără altă variantă (1% pe lună):

| | vândute: mediana | deschise: mediana | vânzarea, mediana zilelor | rezultatul vândutelor, mediana |
|---|---|---|---|---|
| construcția | +13,76 (857) | −1,93 (536) | 2 zile (0,07 luni) | +0,12% |
| verificarea | +13,80 (2.248) | −1,72 (1.588) | 2 zile | +0,12% |

**Cum se citește.**
- **Trecerea vine din forma regulii, nu dintr-un moment găsit.** Ținta e r × luni, deci în primele zile e
  aproape zero: regula vinde la primul maxim al zilei care trece de costuri. Vândutele se vând după o mediană
  de 2 zile, cu +0,12%; duse pe an, dau +13,8 puncte peste ținere. Ducerea pe an presupune că banii se pun
  iar, la fel, a doua zi, ceea ce nu e arătat aici.
- **Vânzarea la maximul zilei e o limită de sus.** Maximul nu spune câte titluri s-au schimbat la el. Cu
  diferența bid-ask de pe registru (mediana 0,60%, `docs/Lichiditate.md`), un câștig de 0,12% nu acoperă
  intrarea la ask.
- **Deschisele stau sub ținere** (−1,7 … −1,9 puncte): cele care nu prind un maxim devreme rămân, iar ținta
  crește mai repede decât prețul.
- **Reperul analizei manuale** (fereastra de 30 de zile) e sub ținere în ambele: ce arăta tabelul R2706A,
  „cu cât se vinde mai des, cu atât se câștigă mai puțin”, se vede și pe 76 de emisiuni.
- Ce variantă se pune în practică, dacă vreuna, e alegerea autorului (datoria 11). O regulă care să ceară
  câștigul minim din prima zi ar fi altă variantă: ar cere alt plan, comis înainte.

## Bucla seară → dimineață: prima ședință, 3.11.2026

Descriptiv, nu verdict (`py -m mymoneylab.bucla 2026-11-03`, pe tranzacțiile zilei întregi, din descărcarea de
seară; emisiunile: cele 2 descărcate de mână dimineața, R3010A și R3201A). Limitele, din analiza de seară pe datele
până la 2.11.2026; „prezis” = cât de des a fost atinsă limita pe istoric.

| Varianta | la deschidere: atinse (prezis) | în zi: atinse (prezis) |
|---|---|---|
| la referință | 0 din 2 (72%) | 1 din 2 (79%) |
| −0,1% | 0 din 2 (49%) | 1 din 2 (71%) |
| −0,25% | 0 din 2 (41%) | 1 din 2 (65%) |
| −0,5% | 0 din 2 (35%) | 0 din 2 (43%) |
| −1% | 0 din 2 (3%) | 0 din 2 (19%) |

R3010A: referința 98,50, prima tranzacție abia la 15:28:12, la 98,70, 3 titluri: nicio limită atinsă. R3201A:
referința 99,43, licitația de deschidere la 99,55, peste toate limitele; minimul zilei 99,00 a atins limitele până la
−0,25% (99,1814), nu și −0,5% (98,9328). Două emisiuni într-o zi nu spun nimic despre procente; pe toate emisiunile,
după prima descărcare automată de dimineață (10:15). Atinsă nu înseamnă executată.

## Bucla seară → dimineață: prima ședință pe toate emisiunile, 4.11.2026

Descriptiv, nu verdict (`descarcari/2026-11-04/bucla.txt`, scrisă de descărcarea de dimineață). Sarcina de la 10:15 n-a
pornit (laptopul pe baterie, iar sarcina avea „nu porni pe baterie”); descărcarea s-a rulat de mână la 10:50:55, deci
„în zi” înseamnă aici ședința până la 10:50, nu ziua întreagă. Limitele, din analiza de seară pe datele până la
3.11.2026. Din 76 de emisiuni, 32 au avut tranzacții până la 10:50, 22 dintre ele în licitația de deschidere (10:00:00);
celelalte 44 n-au atins nicio limită, fiindcă n-au avut tranzacții.

| Varianta | la deschidere, pe 32 cu tranzacții (prezis) | până la 10:50, pe 32 (prezis) | pe toate 76: desch. / în zi (prezis) |
|---|---|---|---|
| la referință | 15 — 47% (51%) | 16 — 50% (61%) | 15 / 16 (44% / 53%) |
| −0,1% | 9 — 28% (24%) | 9 — 28% (39%) | 9 / 9 (22% / 33%) |
| −0,25% | 6 — 19% (16%) | 6 — 19% (28%) | 6 / 6 (16% / 25%) |
| −0,5% | 4 — 12% (8%) | 4 — 12% (15%) | 4 / 4 (9% / 15%) |
| −1% | 1 — 3% (2%) | 1 — 3% (4%) | 1 / 1 (3% / 5%) |

Prezis = media, pe aceleași emisiuni, a procentului de zile din istoric în care limita a fost atinsă (din analiza de
seară). Coloanele pe 32 sunt refăcute din `bucla.txt` (numărate pe emisiunile cu „prima tranzacție”); cea pe 76 e
rezumatul din fișier. La deschidere, proporțiile pe 32 ies la 1–4 puncte de prezis; „în zi” rămâne sub prezis, cum e
de așteptat pe o ședință tăiată la 10:50. Prezisul pe 76 numără și emisiunile fără tranzacții, deci nu se compară
direct cu atinsele. Singura atinsă la −1%: R3609A (licitația la 98,2101, față de referința 99,8889, 20 de titluri).
O ședință nu face o regulă (datoria 11); scorul buclei se calculează după descărcarea de vineri seara.

## Ținta de 0,3% pe pozițiile autorului: de câte ori a atins-o istoricul (exercițiu, netestat)

Întrebarea autorului, 3.11.2026, „ca idee”: dacă fiecare zi în care maximul a atins prețul țintei ar fi adus 0,3%, cât
ar da pe an. Prețul țintei, din portofoliu (`portofoliu.py`, vânzarea pe 4.11.2026): cel mai mic preț la care profitul
din preț, după ambele comisioane, e 0,3% din totalul cumpărării. Istoricul lipit, zilele cu tranzacții pe REGT.

| Emisiunea | Cumpărat | Ținta | Zilele (calendar) | Maximul ≥ ținta | Pe an, simplu / compus | Cicluri vinde → răscumpără |
|---|---|---|---|---|---|---|
| R2709A | 99,955 | 100,4587 | 118 (188) | 18 | 10,5% / 11,0% | 4 |
| R3610A | 100,1003 | 100,6067 | 14 (20) | 14 | 76,6% / 115,0% | 3 |
| R3202A | 98,00 | 98,5108 | 117 (188) | 36 | 21,0% / 23,3% | 4 |

Pe an = atingerile × 365 / zilele calendaristice × 0,3% (simplu) sau 1,003 la puterea lor − 1 (compus). Ponderat cu
suma investită (2.223,41 lei): 41,4% simplu, 59,2% compus. Cifra nu se poate realiza: o zi cu maximul peste țintă
nu e o vânzare dacă titlul nu e în cont, iar după vânzare trebuie răscumpărat. Ciclurile numără exact asta: ținut →
vândut în prima zi cu maximul ≥ ținta → răscumpărat în prima zi următoare cu minimul ≤ prețul cumpărării → …; 4 cicluri
în 188 de zile la R2709A și R3202A înseamnă 1,2% din preț în jumătate de an (~2,3% pe an), peste cupon. R3610A are
numai 20 de zile de la listare, toate peste țintă până la 3.11: atingerile ei spun cât de sus a fost prețul, nu cât de
des se întoarce. Atinsă nu înseamnă executată (`deschidere.py`). Exercițiul construit cu plan comis înainte pe aceeași
idee, ținta (`exercitiu_tinta.py`), nu trece verificarea (mai sus, „Ținta de 20% pe an”).

Citirea autorului: dacă o treime din 41% e fezabilă, ~13% din preț plus ~7% cupon dau ~20% pe an. Cifrele de până acum
nu o susțin: ciclurile reale de mai sus dau ~2,3% pe an din preț; cuponul nu se adună întreg, fiindcă între vânzare și
răscumpărare banii stau fără dobândă; exercițiul cu plan comis (`exercitiu_tinta.py`) are toate cele 27 de variante sub
ținere în construcție (+7,91% reperul; +0,3 lei cu termen 6 zile, −5,16%) și nicio emisiune la 20% pe an în nicio
variantă. Nu e o dovadă că 20% e imposibil: e o singură jumătate de an, cu un singur regim de dobânzi.

## Fidelis în euro: ordinul sub piață, pe 63 de emisiuni (datoria 21)

Exercițiu, netestat; studiu descriptiv: toate variantele, pe tot istoricul, fără plan comis înainte și fără
perioadă de verificare. Rulat pe 11.11.2026.

**Ce s-a făcut, pe scurt.** Aceeași regulă ca la lei (secțiunea 6 și „Pe 20 de emisiuni”): în fiecare zi, un ordin de
cumpărare puțin sub prețul mediu din ziua dinainte; dacă prețul zilei coboară până la el, se socotește cumpărat, iar
după 7 sau 28 de zile se vinde la prețul mediu. Rezultatul, după comisioane, e pus lângă ce ar fi adus ținerea
aceleiași emisiuni până la scadență, cumpărată la același preț. Totul e în euro; alături, același rezultat în lei.

**Pe ce date.** Cele 63 de emisiuni Fidelis în euro emise din 2025 (`date/piata/bvb/emisiuni_eur.json`), cu istoricul
de la listare din API-ul brokerului (`date/piata/bvb/istoric_eur/`): 8.918 zile, de la 25.02.2025 la 10.11.2026,
adică de trei ori mai lung decât istoricul în lei. Comisionul: 0,1% pe valoarea cu dobânda, la ambele capete, fără
comision fix (Anexa 3A, citită pe 11.11.2026, `profiluri_cost.json`, secțiunea „eur”). Zero cumpărări refuzate.

**Două lucruri noi, găsite pe drum.**
- **Euro are alt calendar.** Bursa nu tranzacționează emisiunile în euro în zilele în care sistemul european de plăți
  (TARGET2) e închis — pe 3 și 6 aprilie 2026, lei s-au tranzacționat, euro nu. Iar banii în euro se decontează și în
  sărbătorile românești, când bursa e închisă: cu decontarea pe zilele bursei, dobânda refăcută ieșea greșit exact
  înaintea sărbătorilor; cu decontarea pe zilele TARGET2, valoarea tranzacțiilor iese la ban în 8.912 zile din 8.918
  (`zile_bursa.py`, `incarca(moneda="EUR")`).
- **Edițiile cunoscute încep în aprilie 2026.** Zilele dinainte nu intră nici „în ediție”, nici „în afara edițiilor”
  (`in_editie` dă „necunoscut”); la lei nu schimbă nimic (raportul, identic octet cu octet).

**Față de ținere**, 28 de zile, mediana diferenței în puncte pe an (cât din cumpărări trec de ținere); comanda
`py -m mymoneylab.exercitiu_sub_piata --eur --tinere`. Formulele, ca la lei („Față de ținerea aceleiași emisiuni”).

| Durata | Reper | 0,25% sub piață | 0,5% sub piață | 1% sub piață |
|---|---|---|---|---|
| toate, în euro, pe 63 | −2,66 (40%) | −2,39 (39%) | +0,30 (51%) | +3,06 (58%) |
| toate, în lei, pe 76 (mai sus) | −1,81 (41%) | −1,32 (45%) | +0,61 (52%) | +3,48 (56%) |
| 2 ani (n la reper 1.759) | −1,32 (44%) | −1,45 (42%) | +0,84 (54%) | +7,25 (75%) |
| 3 ani (537) | −3,56 (37%) | −5,30 (28%) | −5,06 (36%) | −4,06 (39%) |
| 5 ani (797) | −1,67 (44%) | −3,72 (38%) | −1,59 (46%) | +0,06 (50%) |
| 7 ani (1.975) | −2,35 (42%) | −1,30 (42%) | +2,03 (56%) | +2,59 (65%) |
| 10 ani (2.021) | −4,70 (36%) | −3,15 (38%) | +1,42 (54%) | +7,64 (61%) |

Câte cumpărări, pe „toate”: reperul 7.089, 0,25% → 2.251, 0,5% → 1.223, 1% → 491. Ținerea, mediana: +5,98% pe an la
reper (în lei, pe 20: +7,43%).

**În lei, la cursul BNR.** Rezultatul în lei = (1 + rezultatul în euro) × cursul BNR EUR/RON din ziua vânzării /
cursul din ziua cumpărării − 1, dus pe an la fel (`exercitiu_sub_piata.in_lei`; cursul publicat în ziua tranzacției,
`curs_bnr.IN_ZIUA`). Medianele pe an, 28 de zile, „toate”: reperul +2,56% în euro, +6,28% în lei; 0,25% +2,96 / +6,62;
0,5% +5,37 / +9,88; 1% +8,14 / +14,84. Mediana diferenței (lei − euro): +1,36 · +1,63 · +1,77 · +1,89 puncte pe an.
Euro a urcat de la 4,9773 lei (25.02.2025) la 5,3443 (10.11.2026), cursurile BNR din `date/piata/bnr/`.

**Cum se citește.**
- **Pe euro, ordinul sub piață trece de ținere tot de la 0,5% în sus, dar cu mai puțin decât la lei**: +0,30 și
  +3,06 puncte pe an, față de +0,61 și +3,48. Ținerea în euro aduce mai puțin (~6% pe an față de +7,43% pe cele 20 în lei), dar și
  vânzarea; comisioanele dus-întors (~0,2%) cântăresc la fel.
- **La 3 ani nicio variantă nu trece de ținere; la 2 și 10 ani, 1% sub piață trece cu ~7 puncte**, pe 126 și 77 de
  cumpărări. Spre deosebire de lei, la 10 ani reducerile trec; de ce, nu s-a măsurat (perioada e alta și mai lungă).
- **Câștigul în lei vine mai ales din curs, nu din exercițiu**: ~1,4–1,9 puncte pe an, cât a urcat euro față de leu în
  perioadă. Același câștig îl aducea și ținerea în euro, socotită în lei; de aceea în lei nu e pusă lângă ținere.

**Ce nu acoperă.**
- Schimbul valutar real: Brokerul nu ia comision propriu, dar cursul e al băncii partenere (nepublicat), nu cel
  BNR, și se face când alegi tu; aici, la cursul BNR din ziua fiecărei tranzacții (alegere a studiului).
- Baza comisionului pe valoarea cu dobânda e măsurată numai pe ordine în lei (datoria 15); în euro e presupusă la fel.
- Aceleași limite ca la lei: execuția e o limită de sus (fișierul zilnic nu spune cât s-a schimbat la minim), vânzarea
  la prețul mediu e optimistă, cumpărările din aceeași zi pe emisiuni diferite nu sunt independente; 18 zile lipsesc
  din istoric (`Trades` nu se potrivește cu `DailyValues`, motivul în `sursa.json`).
- Celelalte exerciții (grila, ținta de 20%, rotația, Exercițiul 1) n-au rulat pe euro.
