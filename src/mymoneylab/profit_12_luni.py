"""Profitul pe ultimele 12 luni „la data lui” și P/E-ul istoric (pasul 2 al planului v2; planul măsurătorii:
`docs/Cifre-la-data-lor.md`, „P/E-ul istoric”).

**Ce înseamnă.** P/E-ul = capitalizarea / profitul. Cu profitul anului încheiat, în noiembrie se folosește un
profit vechi de aproape un an. Raportul semestrial (rezultatele pe primele șase luni) îl împrospătează cu o jumătate
de an: profitul pe 12 luni la 30 iunie A = profitul anului A−1 + semestrul I din A − semestrul I din A−1.

**Sursa.** Formularul semestrial MF (S1045) de pe bvb.ro, `PDF_S`, citit cu `fundamentale_mf.citeste_pdf(…,
semestru=True)`: formularul 20, „PROFITUL SAU PIERDEREA NET(Ă) A PERIOADEI DE RAPORTARE”, coloanele „perioada de anul
trecut” și „perioada curentă” (cele două semestre I vin din același formular, deci pe aceeași bază).
**Ziua raportului semestrial** (`zile_semestru`), din tabelul „Documente” al aceleiași pagini: cel mai vechi rând al
cărui titlu (entitățile HTML decodate) conține „semestr…”, „S1”, „H1” sau „half-year” urmat de anul A, ori
„30.06.A”, fără „preliminar” și fără semestrul II, cu data după 30 iunie A. **Fără rând, semestrul nu se folosește**
(termenul legal n-a putut fi citit; profitul rămâne cel anual).

**Profitul pe 12 luni la ziua Z** (`la`): cel mai proaspăt dintre profitul anual (`exercitiu_valoare_actiuni.cifre_la`,
ziua din `publicare.ziua`) și cel semestrial al anului A (ziua raportului ≤ Z, iar anul A−1 publicat ≤ Z). Unde
formularul A n-are coloana anului trecut (RRC 2023–2025, formulare dinamice), semestrul I din A−1 vine din formularul
A−1, cum s-a publicat atunci; până pe 22.11.2026 semestrul se sărea și rămânea profitul anual, vechi de un an (RRC, la
30.12.2025: „—”, pe pierderea din 2024, în loc de 11,6 pe ultimele 12 luni; verificarea cifrelor firmei).

**Gardienii:** 0. formularul spune „30.06.«an»” (sau `an_r`) = anul fișierului, altfel nu se citește; 1. ziua
raportului semestrial după 31 decembrie A oprește; 2. an cu an: „anul trecut” din formularul A = „anul curent” din
A−1, diferențele se numără; 3. prima pagină față de formularul 20, diferențele se numără.

**Ce nu acoperă:** profitul companiei singure, nu al grupului; trimestrele I și III; băncile și companiile fără
formular MF rămân pe profitul anual; câștigurile o singură dată intră ca oricare altele.

`py -m mymoneylab.profit_12_luni`: citește formularele și zilele, scrie `FISIER`, arată numărătorile și comparația cu
P/E-ul pe profitul anual, pe sfârșiturile de lună 2017–2025.
"""
import html
import re
import sys
from datetime import date
from decimal import Decimal

from mymoneylab import fundamentale_mf as mf
from mymoneylab import publicare

PDF_S = "https://bvb.ro/Bilanturi/{simbol}/{simbol}_S_{an}.pdf"
FISIER = mf.FISIER.parent / "fundamentale-semestru.json"
_SEM = re.compile(r"(?i)(?:semestr\w*|\bsem\b\.?|\bS1\b|\bH1\b|half[- ]?year\w*)(?:\s*(?:I|1)\b)?\D{0,60}?"
                  r"(?<!\d)(20\d\d)(?!\d)|(?<!\d)30\.06\.(20\d\d)(?!\d)|(?<!\d)30\s+iunie\s+(20\d\d)(?!\d)")
_FARA = re.compile(r"(?i)preliminar|\bS2\b|\bH2\b|\bsem(?:estr\w*)?\.?\s*(?:II|2)\b")


def zile_semestru(randuri_: list) -> dict:
    """An → (ziua, titlul) raportului semestrial: regula din capul modulului."""
    rez = {}
    for zi, titlu in randuri_:
        t = html.unescape(titlu).replace("\xa0", " ")
        m = _SEM.search(t)
        if not m or _FARA.search(t):
            continue
        a = int(m.group(1) or m.group(2) or m.group(3))
        if zi <= date(a, 6, 30):
            continue
        if a not in rez or zi < rez[a][0]:
            rez[a] = (zi, titlu)
    for a, (zi, titlu) in rez.items():
        if zi > date(a, 12, 31):
            raise ValueError(f"„{titlu}” din {zi}: semestrul I {a} citit din titlu, după sfârșitul anului")
    return rez


def citeste_tot(simboluri=mf.SIMBOLURI, ani=mf.ANI):
    """(sem: (simbol, an) → Cifre semestriale, surse, necitite: (simbol, an) → motiv, zile: simbol → {an: (zi, titlu)})."""
    import tempfile
    import urllib.request
    sem, surse, necitite, zile = {}, {}, {}, {}
    with tempfile.TemporaryDirectory(prefix="tmp-mfs-") as dosar:
        for s in simboluri:
            pagina = mf._cu_reincercari(mf.pagina_financiara, s)
            zile[s] = zile_semestru(publicare.randuri(pagina)) if 'id="gvRepDoc"' in pagina else {}
            are = {a: s for a in mf.anii_pdf(pagina, s, "S")}
            if s in mf.VECHI:
                v = mf.VECHI[s]
                pv = mf._cu_reincercari(mf.pagina_financiara, v)
                for a in mf.anii_pdf(pv, v, "S"):
                    are.setdefault(a, v)
                if 'id="gvRepDoc"' in pv:
                    for a, x in zile_semestru(publicare.randuri(pv)).items():
                        if a not in zile[s] or x[0] < zile[s][a][0]:
                            zile[s][a] = x
            for a in ani:
                if a not in are:
                    continue
                adresa = PDF_S.format(simbol=are[a], an=a)
                cale = f"{dosar}/{are[a]}_S_{a}.pdf"
                try:
                    b = mf._cu_reincercari(lambda: urllib.request.urlopen(
                        urllib.request.Request(adresa, headers={"User-Agent": mf.AGENT}), timeout=120).read())
                except OSError as e:
                    necitite[(s, a)] = f"negăsit pe bvb.ro ({e})"
                    continue
                with open(cale, "wb") as fo:
                    fo.write(b)
                try:
                    sem[(s, a)], surse[(s, a)] = mf.citeste_pdf(cale, s, a, semestru=True), adresa
                except Exception as e:                   # orice formă necunoscută: formularul nu se citește
                    necitite[(s, a)] = str(e)
    return sem, surse, necitite, zile


def an_cu_an(sem: dict) -> tuple[int, list]:
    """(câte egale, diferențele (simbol, an, publicat, un an mai târziu)) la profitul semestrului I (gardianul 2)."""
    egale, dif = 0, []
    for (s, a), c in sorted(sem.items()):
        p = sem.get((s, a - 1))
        if p is None or c.profit_inainte is None:
            continue
        if c.profit_inainte == p.profit:
            egale += 1
        else:
            dif.append((s, a, p.profit, c.profit_inainte))
    return egale, dif


def scrie(sem: dict, surse: dict, necitite: dict, zile: dict, citit, cale=FISIER):
    import json
    from pathlib import Path
    egale, dif = an_cu_an(sem)
    d = {"sursa": [mf.ADRESA, PDF_S], "citit": citit.isoformat(),
         "nota": "Lei; situațiile individuale; profitul net pe semestrul I, cu semn, și cel din anul trecut, din același "
                 "formular. Ziua = cel mai vechi rând „semestrial «an»” din „Documente”. Regula: profit_12_luni.py.",
         "semestre": [{"simbol": s, "an": a, "profit_s1": str(c.profit),
                       "profit_s1_anul_trecut": None if c.profit_inainte is None else str(c.profit_inainte),
                       "pdf": surse[(s, a)]} for (s, a), c in sorted(sem.items())],
         "zile": {s: {str(a): {"zi": z.isoformat(), "titlu": t} for a, (z, t) in sorted(v.items())}
                  for s, v in sorted(zile.items()) if v},
         "necitite": [{"simbol": s, "an": a, "motiv": m} for (s, a), m in sorted(necitite.items())],
         "an_cu_an": {"egale": egale, "diferite": [{"simbol": s, "an": a, "publicat": str(x), "un_an_mai_tarziu": str(y)}
                                                   for s, a, x, y in dif]}}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return egale, dif


def incarca(cale=FISIER) -> tuple[dict, dict]:
    """(sem: (simbol, an) → (profit S1, profit S1 anul trecut | None), zile: simbol → {an: ziua})."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("semestre"):
        raise ValueError(f"{cale}: lipsesc sursa sau semestrele")
    sem = {(x["simbol"], x["an"]): (Decimal(x["profit_s1"]), None if x["profit_s1_anul_trecut"] is None
                                    else Decimal(x["profit_s1_anul_trecut"])) for x in d["semestre"]}
    zile = {s: {int(a): date.fromisoformat(x["zi"]) for a, x in v.items()} for s, v in d["zile"].items()}
    return sem, zile


def la(cifre: dict, zile_pub: dict, fisiere: dict, sem: dict, zile_sem: dict, simbol: str, me: date):
    """(sfârșitul perioadei, profitul pe 12 luni, „anual «A»” sau „semestrial «A»”) cunoscut la `me`; None."""
    from mymoneylab.exercitiu_valoare_actiuni import cifre_la
    rez = None
    c = cifre_la(cifre, zile_pub, fisiere, simbol, me)
    if c is not None:
        rez = (date(c[0], 12, 31), c[1].profit, f"anual {c[0]}")
    for a in (me.year, me.year - 1):
        z, s, p = zile_sem.get(simbol, {}).get(a), sem.get((simbol, a)), cifre.get((simbol, a - 1))
        if s is not None and s[1] is None:          # formularul n-are coloana anului trecut: din formularul A−1
            z_ = zile_sem.get(simbol, {}).get(a - 1)
            v = sem.get((simbol, a - 1))
            s = (s[0], v[0]) if v is not None and z_ is not None and z_ <= me else s
        if z is None or z > me or s is None or s[1] is None or p is None:
            continue
        if publicare.ziua(zile_pub, simbol, a - 1, fisiere) > me:
            continue
        if rez is None or date(a, 6, 30) > rez[0]:
            rez = (date(a, 6, 30), p.profit + s[0] - s[1], f"semestrial {a}")
        break
    return rez


def per(cap: Decimal | None, profit: Decimal | None) -> Decimal | None:
    """Capitalizarea / profitul pe 12 luni; None fără capitalizare sau cu profitul ≤ 0 (P/E-ul n-are sens)."""
    return None if cap is None or profit is None or profit <= 0 else cap / profit


def compara(ani=range(2017, 2026)):
    """Pe sfârșiturile de lună: (luni-companie cu ambele, cu profitul pe 12 luni semestrial, diferențele relative ale
    P/E-ului semestrial față de cel anual, câte apar, câte dispar)."""
    import calendar
    from mymoneylab import istoric_actiuni, numar_actiuni, tinta_actiuni, univers
    from mymoneylab import exercitiu_valoare_actiuni as ev
    titluri = [t.simbol for t in univers.incarca() if t.fel == univers.ACTIUNE and t.simbol not in tinta_actiuni.FARA]
    brute = {s: istoric_actiuni.citeste(s) for s in titluri}
    cifre, zile_pub, fisiere = ev.incarca_cifre(), publicare.incarca(), publicare.fisiere_citite()
    numere, preturi = numar_actiuni.incarca(), numar_actiuni.preturi()
    sem, zile_sem = incarca()
    total = semestriale = apar = dispar = 0
    dif = []
    for an in ani:
        for luna in range(1, 13):
            me = date(an, luna, calendar.monthrange(an, luna)[1])
            for s in titluri:
                t = la(cifre, zile_pub, fisiere, sem, zile_sem, s, me)
                if t is None or not t[2].startswith("semestrial"):
                    continue
                semestriale += 1
                cap = ev.capitalizare(brute[s], numere, s, me, preturi)
                c = ev.cifre_la(cifre, zile_pub, fisiere, s, me)
                a, b = per(cap, c and c[1].profit), per(cap, t[1])
                if a is not None and b is not None:
                    total += 1
                    dif.append((b - a) / a)
                elif b is not None:
                    apar += 1
                elif a is not None:
                    dispar += 1
    return total, semestriale, sorted(dif), apar, dispar


def main(argv) -> int:
    sem, surse, necitite, zile = citeste_tot(mf.simboluri_citite())
    egale, dif = scrie(sem, surse, necitite, zile, date.today())
    gasite = len(sem) + len(necitite)
    print(f"formulare semestriale: {len(sem)} citite din {gasite} găsite pe bvb.ro; necitite {len(necitite)}")
    for (s, a), m in sorted(necitite.items()):
        print(f"  necitit {s} {a}: {m}")
    prima = [f"{s} {a}" for (s, a), c in sorted(sem.items()) if c.prima_pagina and c.prima_pagina[1] != c.profit]
    print(f"prima pagină diferită de formularul 20, la profit: {len(prima)}: {', '.join(prima)}")
    print(f"an cu an, profitul semestrului I: {egale} egale, {len(dif)} diferite")
    for s, a, x, y in dif:
        print(f"  {s} S1 {a - 1}: publicat {x}, în formularul {a} {y}")
    lipsa = sorted((s, a) for s, a in sem if a not in zile.get(s, {}))
    print(f"zile semestriale găsite: {sum(len([a for a in v if a in mf.ANI]) for v in zile.values())}; "
          f"formulare fără ziua raportului (nefolosite): {len(lipsa)}: " + ", ".join(f"{s} {a}" for s, a in lipsa))
    zz = sorted((z, s, a) for s, v in zile.items() for a, (z, _) in v.items() if a in mf.ANI)
    if zz:
        print("cea mai devreme / târzie zi semestrială: "
              f"{zz[0][1]} {zz[0][2]} {zz[0][0]}; {zz[-1][1]} {zz[-1][2]} {zz[-1][0]}; "
              f"după 31 august: {sum(1 for z, _, a in zz if z > date(a, 8, 31))}")
    total, semestriale, d, apar, dispar = compara()
    if d:
        med = d[len(d) // 2]
        absd = sorted(abs(x) for x in d)
        print(f"sfârșiturile de lună 2017–2025: {semestriale} luni-companie pe profitul semestrial; cu ambele P/E-uri: "
              f"{total}; diferența relativă a P/E-ului (semestrial față de anual): mediana {float(med):+.1%}, mediana "
              f"în valoare absolută {float(absd[len(absd) // 2]):.1%}, peste 25%: {sum(1 for x in absd if x > Decimal('0.25'))}; "
              f"P/E-ul apare (profitul trece peste zero): {apar}; dispare: {dispar}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
