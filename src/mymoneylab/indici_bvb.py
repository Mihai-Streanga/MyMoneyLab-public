"""Indicii BVB pentru comparațiile graficului (cererea autorului, 17.11.2026: „comparația cu indicele de pe BVB din
care face parte și comparația cu celelalte din sectorul lui de activitate”).

Două fișiere, amândouă citite de pe bvb.ro, cu data citirii:

- **Componența** fiecărui indice de preț (`DE_PRET`), din pagina lui („Indices Profiles”, fila „Compoziție indice”,
  `PROFIL`), în `date/piata/bvb/indici-componenta.json`. Din ea: indicii din care face parte un titlu (`ai_lui`) și
  sectorul lui. Pe BVB, singurul indice de sector cu titluri din univers e BET-NG (energie și utilități), deci sectorul
  e dat numai pentru titlurile din BET-NG (`sectorul`); pentru celelalte, bvb.ro nu dă sectorul pe pagina titlului.
- **Valorile zilnice** (în lei) ale tuturor indicilor din buletinul lunar BVB, tabelul „D.2.1. Indici bursieri”
  (`numar_actiuni.ADRESA`, aceeași sursă ca BET, `bet_direct` (scos, eticheta git `inainte-de-curatenie`)), în `date/piata/bvb/indici-zilnic.json`. Coloanele se
  iau după numele din capul tabelului: fiecare indice are o coloană în lei și, de obicei, una în euro; perechea se
  citește din rândul monedelor („RON”, apoi „EUR” dacă urmează). O lună cu alt număr de valori pe rând decât monedele
  din cap (8–9.2023: numai o parte a tabelului e text, `bet_direct` (scos, eticheta git `inainte-de-curatenie`)) se sare, cu luna spusă în fișier (`sarite`).
  Indicii ajung până la ultimul buletin publicat (o dată pe lună, în a doua jumătate a lunii următoare).

`py -m mymoneylab.indici_bvb [--componenta] [--zilnic «dosar tmp-*»]`: recitește (fără argumente, amândouă).
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

DOSAR = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb"
COMPONENTA, ZILNIC = DOSAR / "indici-componenta.json", DOSAR / "indici-zilnic.json"
PROFIL = "https://bvb.ro/FinancialInstruments/Indices/IndicesProfiles.aspx?i={indice}"
DE_PRET = ("BET", "BET-XT", "BET-NG", "BET-FI", "BET-BK", "BETPlus", "BET-EF")   # TR / TRN: aceeași componență; ROTX (Viena): fără compoziție pe bvb.ro
SECTOR = "BET-NG"

_SIMBOL = re.compile(r"^[A-Z0-9]{1,6}$")
_DATA = re.compile(r"^(\d\d)\.(\d\d)\.(\d{4})?$")     # până în 6.2017, anul vine pe rândul următor
_VAL = re.compile(r"^(-?\d{1,3}(?:\.\d{3})*,\d{2}|-|N/A)$")
_NUME = re.compile(r"^(BET[A-Za-z-]*|ROTX)$")


def componenta(pagina: str) -> list[str]:
    """Simbolurile din tabelul de compoziție al paginii unui indice: rândurile al căror prim câmp e un simbol."""
    rez = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 3 and _SIMBOL.match(c[0]) and c[0] not in rez:
            rez.append(c[0])
    return rez


def citeste_componente(indici=DE_PRET, cale=COMPONENTA, aduce=None, azi: date | None = None) -> dict:
    if aduce is None:
        from mymoneylab.fundamentale_mf import _deschizator
        op = _deschizator()
        aduce = lambda i: op.open(PROFIL.format(indice=i), timeout=60).read().decode("utf-8", "replace")
    d = {i: componenta(aduce(i)) for i in indici}
    gol = [i for i, v in d.items() if not v]
    if gol:
        raise ValueError(f"compoziția goală la {', '.join(gol)}: pagina bvb.ro s-a schimbat")
    rez = {"sursa": PROFIL.format(indice="«INDICE»") + ", fila „Compoziție indice”",
           "citit": (azi or date.today()).isoformat(), "indici": d}
    Path(cale).write_text(json.dumps(rez, ensure_ascii=False, indent=1), encoding="utf-8")
    return rez


def _incarca(cale) -> dict:
    try:
        return json.loads(Path(cale).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def ai_lui(simbol: str, cale=COMPONENTA) -> list[str]:
    """Indicii de preț din care face parte titlul, în ordinea `DE_PRET`."""
    d = _incarca(cale).get("indici", {})
    return [i for i in DE_PRET if simbol in d.get(i, ())]


def sectorul(simbol: str, cale=COMPONENTA) -> list[str]:
    """Celelalte titluri din indicele de sector al titlului (BET-NG), sau listă goală."""
    d = _incarca(cale).get("indici", {})
    return [s for s in d.get(SECTOR, ()) if s != simbol] if simbol in d.get(SECTOR, ()) else []


def _numar(x: str) -> float | None:
    return None if x in ("-", "N/A") else float(x.replace(".", "").replace(",", "."))


def valori_tabel(texte: list[str]) -> dict[str, dict[date, float]]:
    """{indice: {zi: valoarea în lei}} din textul paginilor buletinului; ValueError fără tabel sau când un rând are
    alt număr de valori decât monedele din cap."""
    linii = [x.strip() for t in texte for x in t.splitlines()]
    i = next((k for k, x in enumerate(linii) if x.startswith("D.2.1.") and "Indici" in x
              and not re.search(r"\.{5,}", x)), None)
    if i is None:
        raise ValueError("tabelul „D.2.1. Indici bursieri” lipsește")
    i += 1
    nume, monede = [], []
    while i < len(linii) and linii[i] not in ("RON", "EUR"):
        if _NUME.match(linii[i]):
            nume.append(linii[i])
        i += 1
    while i < len(linii) and linii[i] in ("RON", "EUR", ""):
        if linii[i]:
            monede.append(linii[i])
        i += 1
    if len(monede) == 2 * len(nume) - (nume[-1:] == ["ROTX"]) and monede.count("RON") == len(nume):
        # așezarea obișnuită: lei și euro la fiecare indice, ROTX (ultimul) numai în lei; așa e capul în toate
        # buletinele 11.2016–10.2026, iar în 1.2017–6.2018 rândul monedelor iese amestecat din PDF, cu numărul bun
        # (proba pe BET față de `bet-indici.json`, test_indici_bvb)
        pozitie = {n: 2 * i for i, n in enumerate(nume)}
    else:                                    # alt cap: fiecare indice ia „RON”, apoi „EUR” dacă urmează
        pozitie, k = {}, 0
        for n in nume:
            if k >= len(monede) or monede[k] != "RON":
                raise ValueError(f"capul tabelului: {nume}, {monede}")
            pozitie[n] = k
            k += 2 if k + 1 < len(monede) and monede[k + 1] == "EUR" else 1
        if k != len(monede):
            raise ValueError(f"capul tabelului: {len(nume)} indici, {len(monede)} monede")
    rez = {n: {} for n in nume}
    while i < len(linii):
        m = _DATA.match(linii[i])
        if not m:
            if linii[i] == "":
                i += 1
                continue
            break
        i += 1
        an = m.group(3)
        if an is None:
            if i < len(linii) and re.match(r"^\d{4}$", linii[i]):
                an, i = linii[i], i + 1
            else:
                raise ValueError(f"data {linii[i - 1]} fără an")
        zi = date(int(an), int(m.group(2)), int(m.group(1)))
        vals = []
        while i < len(linii) and _VAL.match(linii[i]):
            vals.append(linii[i])
            i += 1
        if len(vals) != len(monede):
            raise ValueError(f"{zi}: {len(vals)} valori, capul are {len(monede)}")
        for n, p in pozitie.items():
            v = _numar(vals[p])
            if v is not None:
                rez[n][zi] = v
    return rez


def descarca_zilnic(pastrat: str | None = None, cale=ZILNIC, azi: date | None = None) -> dict:
    """Toate buletinele de la `numar_actiuni.PRIMA` până la ultimul publicat (luna dinaintea celei curente, dacă
    există); `pastrat`: un dosar `tmp-*` în care PDF-urile rămân între rulări."""
    import contextlib
    import os
    import tempfile
    import urllib.error
    import urllib.request
    import pymupdf
    from mymoneylab.fundamentale_mf import AGENT, _cu_reincercari
    from mymoneylab.numar_actiuni import ADRESA, LUNI, PRIMA, luni
    azi = azi or date.today()
    ultima = (azi.year, azi.month - 1) if azi.month > 1 else (azi.year - 1, 12)
    zile: dict = {}
    sarite, citite = [], []
    with (contextlib.nullcontext(pastrat) if pastrat else tempfile.TemporaryDirectory(prefix="tmp-buletin-")) as dosar:
        for a, l in luni(PRIMA, ultima):
            pdf = f"{dosar}/{a}-{l:02d}.pdf"
            if not os.path.exists(pdf):
                try:
                    b = _cu_reincercari(lambda: urllib.request.urlopen(urllib.request.Request(
                        ADRESA.format(luna=LUNI[l - 1], an=a), headers={"User-Agent": AGENT}), timeout=180).read())
                except urllib.error.HTTPError as ex:
                    if (a, l) == ultima and ex.code == 404:      # buletinul lunii trecute n-a apărut încă
                        break
                    raise
                Path(pdf).write_bytes(b)
            with pymupdf.open(pdf) as d:
                texte = [p.get_text() for p in d]
            try:
                for n, v in valori_tabel(texte).items():
                    zile.setdefault(n, {}).update(v)
                citite.append(f"{a}-{l:02d}")
            except ValueError as ex:
                sarite.append(f"{a}-{l:02d}: {ex}")
    rez = {"sursa": ADRESA.format(luna="«LUNA»", an="«an»") + ", tabelul D.2.1. Indici bursieri (lei)",
           "citit": azi.isoformat(), "luni": [citite[0], citite[-1]] if citite else [], "sarite": sarite,
           "indici": {n: {z.isoformat(): v for z, v in sorted(d.items())} for n, d in sorted(zile.items())}}
    Path(cale).write_text(json.dumps(rez, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return rez


def zilnic(indice: str, cale=ZILNIC) -> tuple[list[date], list[float]] | None:
    """(zilele, valorile) indicelui, sau None dacă fișierul nu-l are."""
    d = _incarca(cale).get("indici", {}).get(indice)
    if not d:
        return None
    z = sorted(d)
    return [date.fromisoformat(x) for x in z], [d[x] for x in z]


def main(argv) -> int:
    if not argv or "--componenta" in argv:
        r = citeste_componente()
        print("componența:", ", ".join(f"{i} {len(v)}" for i, v in r["indici"].items()))
    if not argv or "--zilnic" in argv:
        k = argv.index("--zilnic") + 1 if "--zilnic" in argv else None
        r = descarca_zilnic(argv[k] if k is not None and k < len(argv) else None)
        print("zilnic:", r["luni"], "; indici:", ", ".join(f"{n} {len(v)}" for n, v in r["indici"].items()))
        for s in r["sarite"]:
            print("  sărită:", s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
