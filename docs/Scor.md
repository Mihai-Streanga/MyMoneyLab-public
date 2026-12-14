# MyMoneyLab — scorul pe emisiuni: componentele

> **Scos din aplicație pe 18.11.2026** (relansarea, etapa B), odată cu bucla seară → dimineață: „Predicții” alege din nou după randament. Codul e în git, la commitul de dinaintea scoaterii; documentul rămâne ca istoric.

*3 noiembrie 2026. Ideea (4) a autorului: un scor pe fiecare emisiune, după preferințele lui. Codul:
`src/mymoneylab/scor.py`; rularea: `py -m mymoneylab.scor [AAAA-LL-ZZ]`. Testul: `tests/test_scor.py`.
Rescris pe înțeles pe 9.11.2026: întâi ce înseamnă, în cuvinte obișnuite, iar termenul tehnic în paranteză;
cifrele sunt neschimbate.*

## Pe scurt

- **Ce e scorul:** o singură notă pe fiecare titlu Fidelis, făcută din nouă măsuri (câștigul
  pe an, cât de des se tranzacționează, cât costă să cumperi pe loc, cât de departe stă de ceilalți și
  altele). Fiecare măsură e întâi transformată în „locul” titlului între toate, apoi locurile se adună cu
  greutăți (ponderi).
- **Greutățile nu le alegi după gust, ci le dau cifrele** (decizia ta din 3.11.2026): cât de bine a ghicit
  fiecare măsură, în bucla seară → dimineață, ce a câștigat un titlu într-o săptămână (ținta B, aleasă de
  tine pe 7.11.2026). Excepția e durata: preferi titlurile scurte.
- **La cinci din nouă măsuri nici sensul nu e știut dinainte** („o arată bucla”): de pildă, un titlu sub
  curbă poate fi o ocazie sau o capcană. Tot bucla spune dacă mai mult e mai bine sau mai rău.
- **Până există fișierul greutăților** (`date/scor_ponderi.json`), scorul nu se calculează: tabelul arată
  numai măsurile.
- **Ce nu e:** nicio recomandare de cumpărare; greutățile vor ieși „exercițiu, netestat”.

Aici sunt numai componentele, fiecare cu formula ei. **Ponderile și direcțiile care nu sunt evidente se scot din
cifre, nu din preferințe** (decizia autorului din 3.11.2026, deciziile închise (private)): din bucla seară → dimineață →
seara următoare, predicțiile serii față de ce s-a întâmplat. Excepția e durata, preferința autorului: emisiunile
scurte. Fără `date/scor_ponderi.json`, scorul nu se calculează: tabelul arată numai componentele.

## Componentele

Pe raportul pe „toate”, aceeași zi și același moment. Numerele sunt pe datele până la 02.11.2026. „Direcția” spune
dacă mai mult e mai bine; „Pe câte” = la câte emisiuni se poate calcula; ultima coloană = cea mai mică, cea de la
mijloc și cea mai mare valoare.

| Cheia | Ce e | Formula | Direcția | Pe câte | min / mediana / max |
|---|---|---|---|---|---|
| `y` | cât câștigi pe an dacă cumperi la prețul zilei și ții până la capăt (randamentul până la scadență) | y la preț (`raport.py`, 3) | mai mare e mai bine | 72 | 6,31 / 7,43 / 7,90 % |
| `lichiditate` | în câte zile s-au schimbat destule titluri cât să încapă suma ta | zilele cu volumul ≥ cantitatea de la 5.000 lei / zilele de bursă × 100 | mai mare e mai bine | 76 | 6,4 / 60,4 / 98,5 % |
| `bid_ask` | cât de departe e prețul cerut de vânzători de cel oferit de cumpărători (diferența din registru) | (ask − bid) / mijloc × 100 (`registru.py`) | mai mic e mai bine | 76 | 0,00 / 0,60 / 9,86 % |
| `curba` | cât câștigă titlul peste sau sub ce ar fi obișnuit pentru anii lui (abaterea de la curbă) | randamentul − y(t), puncte (`curba.py`) | **o arată bucla** | 72 | −0,83 / +0,02 / +0,78 |
| `saptamana` | cât a urcat sau a coborât prețul într-o săptămână | prețul / închiderea ultimei zile cu tranzacții de acum ≥ 7 zile − 1, % | **o arată bucla** | 75 | −2,00 / −0,10 / +3,91 % |
| `dm` | cât de tare se mișcă prețul când se schimbă dobânzile; crește cu anii rămași (durata modificată) | D / (1 + y) (`durata.py`) | mai mic e mai bine (preferința autorului) | 72 | 0,58 / 2,01 / 6,75 |
| `fata_de_100` | cât e prețul peste sau sub cei 100 de lei primiți la scadență (nominalul) | prețul − 100, lei pe titlu | **o arată bucla** | 76 | −3,00 / 0,00 / +1,90 |
| `valoare` | câți lei se tranzacționează pe zi (valoarea tranzacționată) | Σ valoarea (cu dobânda) / zilele de bursă ale ferestrei lichidității, lei pe zi | **o arată bucla** | 76 | 740 / 32.080 / 163.970 |
| `volum` | câte titluri se schimbă pe zi (volumul) | Σ volumul / zilele de bursă ale ferestrei, titluri pe zi | **o arată bucla** | 76 | 7,35 / 306,33 / 1.574,68 |

De ce direcțiile rămân deschise: la **curbă**, „peste curbă” poate fi un moment sau o capcană (`docs/Curba.md`);
la **evoluție**, o scădere recentă poate fi o ocazie (revine) sau un semn (continuă). La „valori”, prețul
sub 100 poate fi un câștig spre scadență sau o ofertă slabă, iar volumul mare, ușurința sau un vânzător grăbit. Pe
toate răspunde bucla, zi cu zi. La **durată**, autorul preferă emisiunile scurte.

Aritmetica de știut: prețul se mișcă cu ≈ −Dm × saltul randamentului, deci un câștig de 3% din preț cere o scădere
de ~1,5 puncte a câștigului pe an la Dm 2,01 (mediana) și de ~0,44 puncte la Dm 6,75. Altfel spus: pe emisiunile
scurte, câștigul din preț vine mai greu, iar dobânda anuală (cuponul) cântărește mai mult.

## Cum se combină

- **Locul**, pe fiecare componentă cu direcție, e poziția titlului în clasament, pusă între 0 și 1:
  (rangul − 1) / (n − 1), pe emisiunile care o au, cu 1 = cea mai bună după direcție; la egalitate, rangul
  mediu. Locul pune pe aceeași scară componente cu unități diferite (procente, lei, ani).
- **Scorul** e media locurilor, fiecare cu greutatea lui: Σ ponderea × locul / Σ ponderile componentelor pe care
  emisiunea le are. O componentă lipsă (fără randament, fără curbă) nu trage emisiunea în jos: iese din numărător
  și din numitor.

## Ponderile: ținta B

Ținta aleasă de autor (7.11.2026): **B**, câștigul net pe o săptămână — cumpărarea în ședința de după seară, la
referință, vânzarea după 5 ședințe, cu dobânda și comisioanele dus-întors. Planul, comis înaintea primei rulări:
`docs/Scor-ponderi-B.md`; codul: `src/mymoneylab/ponderi_scor.py` (`py -m mymoneylab.ponderi_scor`). Greutatea
fiecărei componente vine din cât de bine pune titlurile în aceeași ordine ca B (corelația de rang cu B), pe
grupurile de zile din buclă care s-au încheiat (cohortele); la componentele fără direcție, de acolo vine și
direcția. Fișierul ponderilor le ține pe amândouă; ies „exercițiu, netestat”, cu numărul cohortelor alături.

## Ce nu acoperă

- „Valorile” din ideea autorului („randament, valori, lichiditate, evoluția în ultima săptămână”, 3.11.2026): autorul
  nu-și mai amintea ce măsurau, deci au intrat toate trei citirile — prețul față de 100, valoarea tranzacționată,
  volumul — fără direcție, ca să le judece bucla (decizia autorului). Valoarea și volumul spun aproape același lucru
  (valoarea ≈ volumul × prețul cu dobânda); lichiditatea, mai sus, numără zilele, nu cantitatea.
- Locul pierde mărimea diferențelor: 7,90% și 7,89% stau pe locuri vecine ca 7,43% și 6,31%.
- Componentele sunt pe o singură zi. Pragurile rămân deschise (datoria 11).
