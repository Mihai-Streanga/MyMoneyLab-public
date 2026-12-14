# date/piata

Datele publice de piață: fișierele de istoric descărcate de pe bvb.ro și cursurile BNR. Sunt urmărite
de git, fiindcă sunt corpusul testelor, iar după 6 luni BVB nu le mai dă gratuit. Nu se pun aici date
din contul autorului: acelea stau în `date/personal/`, ignorat de git.

## bnr/

Cursurile BNR, câte un fișier pe an, `nbrfxratesAAAA.xml`, exact cum le dă BNR pe
`https://curs.bnr.ro/files/xml/years/nbrfxratesAAAA.xml` (pe www.bnr.ro, adresele vechi trimit la prima
pagină). Se aduc și se reîmprospătează cu `py src/mymoneylab/curs_bnr.py descarca 2026`: fișierul se
rescrie numai dacă toate cursurile de pe disc se regăsesc neschimbate în descărcare. Cursul pe o zi:
`py src/mymoneylab/curs_bnr.py EUR 2026-11-02`.

## bvb/

`zile_nelucratoare.json`: zilele în care BVB nu tranzacționează, pe an, cu adresa paginii
(`https://m.bvb.ro/tradingandstatistics/tradingsessionschedule`, „Orar de tranzactionare”), ziua citirii
și textul ei. Pagina dă numai anul curent; anul următor se adaugă când BVB îl publică, iar un an lipsă
oprește calculul decontării (`src/mymoneylab/zile_bursa.py`). BVB scrie că „pot fi adaugate noi zile”:
lista se recitește la începutul fiecărui an și în decembrie.

## bvb/istoric/

Istoricul de tranzacționare al fiecărei emisiuni, `«simbol».xlsx`, exact cum îl dă bvb.ro („Istoric
tranzactionare «simbol».xlsx”, redenumit numai). Acum: R2706A, R2706B, R2906A, R3606A, 29 aprilie –
29 octombrie 2026, fișierele analizei manuale. Le citește `src/mymoneylab/istoric_bvb.py`.

## bvb/emisiuni.json, editii_fidelis.json

`bvb/emisiuni.json`: cele 84 de emisiuni Fidelis în lei listate la 2 noiembrie 2026, cu cuponul, scadența,
ziua listării și titlurile emise, din blocul „Informatii emisiune” al paginii fiecăreia pe bvb.ro;
plus datele de referință cunoscute, cu sursa. `editii_fidelis.json`: perioadele de subscriere din 2026,
din presă, cu adresa fiecăreia. Le citește `src/mymoneylab/emisiuni.py`.

`bvb/emisiuni_eur.json`: emisiunile Fidelis în euro de pe aceeași pagină „Bonds”, în aceeași formă, citite pe
11.11.2026: 75, din care 63 emise din 2025 (numai acelea au datele de referință; celelalte stau ca listă a paginii,
`emisiuni.incarca` nu le dă). Simbolul: al perechii în lei cu „E” la capăt (R2706AE). Verificate în aceeași zi față de
`Symbol` din API-ul brokerului: moneda, cuponul și scadența, 63 din 63 la fel. Se reîmprospătează la cerere,
`py -m mymoneylab.descarca_bvb --emisiuni EUR`; nu intră în descărcarea de seară.

## bvb/istoric_eur/

Istoricul celor 63 de emisiuni în euro din 2025, de la listare până pe 10.11.2026, din API-ul brokerului
(`DailyValues` și `Trades`), în forma descărcărilor în lei: `descarcari/2026-11-10/«simbol».html`, cu `sursa.json`
(formulele, zilele sărite cu motivul, gardianul valorii pe fiecare emisiune). Se citește cu
`istoric_lipit.incarca(simbol, istoric_bvb.DOSAR_EUR)`. Pe 11.11.2026: 8.918 zile, 18 sărite (`Trades` nu se
potrivește cu `DailyValues`), valoarea refăcută exact cu dobânda calculată în 8.912 zile din 8.918. Se reface cu
`py -m mymoneylab.descarca_bvb --istoric-eur 2026-11-10`; nu intră în descărcarea de seară.

`bvb/zile_nelucratoare.json` are, de la aceeași dată, și 2025 (copia arhivei web a paginii BVB din 10.12.2025,
verificată pe API) și cheia `euro`: zilele în care TARGET2 e închis, cu sursele (pagina BVB pe 2025; BCE și API-ul pe
2026).

## broker/

`symbol-«zi».json`: răspunsul comenzii `Symbol` din API-ul brokerului pe fiecare emisiune Fidelis în lei
nescadentă, în ziua aceea (prețurile cerute și oferite, `YTM`, `Dirty`, cuponul): date publice de piață, nimic din
cont. Le scrie și le judecă `src/mymoneylab/verifica_randament.py` (randamentul și dobânda, față de calcul).
