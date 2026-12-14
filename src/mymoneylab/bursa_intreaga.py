"""Bursa întreagă, acum: P/E-ul, P/BV-ul și randamentul dividendului pe toată piața BVB, lună de lună, față de istoria
lor și față de Fidelis-ul de referință (pasul 4 al planului analizei fundamentale, ideea 1, aprobată de autor pe
19.11.2026: „singura cifră fundamentală fără firme”; răspunde și la M2, acțiuni sau Fidelis).

**Sursa.** Buletinul lunar BVB (`numar_actiuni.ADRESA`; aceleași PDF-uri ca indicii, `indici_bvb`, păstrate în
`BULETINE`), tabelul „B. Indicatori bursieri pentru ultimii 2 ani”, rândurile „PER piata / Market P/E Ratio (PER)”,
„Pret piata / Valoare contabila / Price/Book value (P/BV)” și „Randamentul dividendului / Dividend yield (DIVY)”. Două
coloane: **sfârșitul anului trecut** și **luna buletinului**; se ia a doua. Cum le calculează BVB: pe sectoare, P/E pe
capitalizarea firmelor cu profit; P/BV și DIVY numai pe firmele din România (nota din buletin); pentru piață, metoda nu
e scrisă.

**Gardianul**: prima coloană a fiecărui buletin din anul A = a doua coloană a buletinului din decembrie A−1, unde
există amândouă; o diferență se arată, nu oprește (BVB poate reface o cifră). Un buletin fără rânduri ca text (8 și
9.2023, tabelele desenate) se sare, cu luna spusă.

**Ce se compară** (`acum`): ultima lună față de mediana tuturor lunilor și față de câte luni au fost mai ieftine;
randamentul profitului (E/P = 100 / P/E) și randamentul dividendului față de cuponul Fidelis-ului de referință
(`actiuni_fidelis.referinta`, ca la M2 și la scorul fundamental).

`py -m mymoneylab.bursa_intreaga`: citește buletinele de pe disc, verifică, scrie `FISIER` și tipărește comparația.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
BULETINE = RADACINA / "date" / "cache" / "buletine-lunare-bvb"
FISIER = RADACINA / "date" / "piata" / "bvb" / "bursa-intreaga.json"
ETICHETE = {"pe": "Market P/E Ratio", "pbv": "Price/Book value (P/BV)", "dy": "Dividend yield (DIVY)"}
NUME = {"pe": "P/E", "pbv": "P/BV", "dy": "randamentul dividendului, %"}
# Salturile din serie care nu vin din prețuri (văzute pe 19.11.2026, la întrebarea autorului „pe câte firme?”).
SALTURI = ("Hidroelectrica a intrat pe bursă în iulie 2023 (august și septembrie 2023 lipsesc din buletine): de atunci "
           "piața e alta, cu o firmă mare în plus",
           "P/E-ul din septembrie 2025, 6,11, stă singur între 11,06 (august) și 11,89 (octombrie): pare o greșeală "
           "a buletinului, nu o lună ieftină")
_NR = re.compile(r"-?\d{1,3}(?:\.\d{3})*,\d+")


def _numar(x: str) -> float:
    return float(x.replace(".", "").replace(",", "."))


def din_texte(texte: list[str]) -> dict:
    """{"pe" | "pbv" | "dy": (sfârșitul anului trecut, luna buletinului)}; cele două numere vin pe rândul etichetei sau
    pe rândurile de după ea. Lipsă: ValueError."""
    linii = [l.strip() for t in texte for l in t.splitlines()]
    rez = {}
    for k, et in ETICHETE.items():
        i = next((i for i, l in enumerate(linii) if et in l), None)
        if i is None:
            raise ValueError(f"lipsește „{et}”")
        nr = _NR.findall(linii[i].split(et, 1)[1])
        j = i + 1
        while len(nr) < 2 and j < min(i + 4, len(linii)):
            if not _NR.fullmatch(linii[j]):
                break
            nr.append(linii[j])
            j += 1
        if len(nr) < 2:
            raise ValueError(f"„{et}”: {nr}, nu două numere")
        rez[k] = (_numar(nr[0]), _numar(nr[1]))
    return rez


def firme(texte: list[str]) -> int | None:
    """Numărul de firme pe piața principală în luna buletinului (rândul „Number of companies”, a doua coloană); cifrele
    pieței se fac pe ele. None, dacă rândul lipsește."""
    linii = [l.strip() for t in texte for l in t.splitlines()]
    i = next((i for i, l in enumerate(linii) if "Number of companies" in l), None)
    if i is None:
        return None
    nr = [l for l in linii[i + 1:i + 3] if l.isdigit()]
    return int(nr[1]) if len(nr) == 2 else None


def citeste_tot(dosar=BULETINE) -> tuple[dict, list]:
    """({"AAAA-LL": {k: (anul trecut, luna)}}, sărite: ["AAAA-LL: motivul"]), pe toate PDF-urile din dosar."""
    import pymupdf
    luni, sarite = {}, []
    for pdf in sorted(Path(dosar).glob("????-??.pdf")):
        with pymupdf.open(pdf) as d:
            texte = [d[i].get_text() for i in range(min(10, len(d)))]
        try:
            luni[pdf.stem] = {**din_texte(texte), "firme": firme(texte)}
        except ValueError as ex:
            sarite.append(f"{pdf.stem}: {ex}")
    return luni, sarite


def verifica(luni: dict) -> list:
    """(luna, cifra, prima coloană, decembrie anul trecut) unde diferă."""
    rez = []
    for luna, v in sorted(luni.items()):
        dec = luni.get(f"{int(luna[:4]) - 1}-12")
        if dec is None:
            continue
        rez += [(luna, k, v[k][0], dec[k][1]) for k in ETICHETE if abs(v[k][0] - dec[k][1]) > 1e-9]
    return rez


def scrie(luni: dict, sarite: list, abateri: list, citit: str, cale=FISIER) -> dict:
    rez = {"sursa": "buletinul lunar BVB, „B. Indicatori bursieri pentru ultimii 2 ani”, coloana lunii",
           "citit": citit, "sarite": sarite,
           "abateri": [f"{l} {k}: {a} în prima coloană, {d} în decembrie" for l, k, a, d in abateri],
           "luni": {l: {**{k: v[k][1] for k in ETICHETE}, "firme": v.get("firme")} for l, v in sorted(luni.items())}}
    Path(cale).write_text(json.dumps(rez, ensure_ascii=False, indent=1), encoding="utf-8")
    return rez


def incarca(cale=FISIER) -> dict:
    p = Path(cale)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def acum(luni: dict, fidelis: float | None) -> dict:
    """Ultima lună față de istorie și de Fidelis. `luni`: {"AAAA-LL": {"pe", "pbv", "dy"}}."""
    ultima = max(luni)
    v = luni[ultima]
    rez = {"luna": ultima, "luni": len(luni), "de_la": min(luni), "fidelis": fidelis,
           "firme": v.get("firme"), "firme_la_inceput": luni[min(luni)].get("firme")}
    for k in ETICHETE:
        xs = [x[k] for x in luni.values() if x.get(k) is not None]
        mai_ieftin = sum((x < v[k]) if k != "dy" else (x > v[k]) for x in xs)   # ieftin: P/E, P/BV mici; DY mare
        rez[k] = {"acum": v[k], "mediana": statistics.median(xs), "min": min(xs), "max": max(xs),
                  "mai_ieftin": mai_ieftin}
    rez["ep"] = 100 / v["pe"] if v["pe"] else None
    if fidelis:
        rez["ep_fidelis"] = rez["ep"] / fidelis if rez["ep"] else None
        rez["dy_fidelis"] = v["dy"] / fidelis
    return rez


def pana_la(luna: str):
    """Ultima zi în care cifra lunii „AAAA-LL” e la zi: buletinul lunii următoare apare în a doua jumătate a lunii de
    după ea, deci sfârșitul lunii a doua după `luna` (octombrie: 31 decembrie)."""
    from datetime import date, timedelta
    a, l = int(luna[:4]), int(luna[5:7]) + 3
    a, l = a + (l - 1) // 12, (l - 1) % 12 + 1
    return date(a, l, 1) - timedelta(days=1)


def _n(x: float, z: int = 2) -> str:
    return f"{x:,.{z}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def main(argv) -> int:
    from datetime import date
    from mymoneylab import actiuni_fidelis
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    luni, sarite = citeste_tot()
    abateri = verifica(luni)
    scrie(luni, sarite, abateri, date.today().isoformat())
    print(f"buletine citite: {len(luni)} ({min(luni)} – {max(luni)}); sărite: {len(sarite)}")
    for s in sarite:
        print("  sărit:", s)
    print(f"gardianul (prima coloană = decembrie anul trecut): {len(abateri)} abateri")
    for a in abateri:
        print("  ", a)
    ref = actiuni_fidelis.referinta(date.today(), actiuni_fidelis.emisiuni())
    a = acum({l: {**{k: v[k][1] for k in ETICHETE}, "firme": v.get("firme")} for l, v in luni.items()},
             ref.cupon if ref else None)
    print(f"firmele pieței principale: {a['firme']} acum, {a['firme_la_inceput']} în {a['de_la']}")
    print(f"acum ({a['luna']}), față de {a['luni']} de luni din {a['de_la']}:")
    for k in ETICHETE:
        x = a[k]
        print(f"  {NUME[k]}: {_n(x['acum'])}; mediana {_n(x['mediana'])}, între {_n(x['min'])} și {_n(x['max'])}; "
              f"mai ieftin decât acum în {x['mai_ieftin']} de luni din {a['luni']}")
    if ref:
        print(f"  E/P {_n(a['ep'])}% / {_n(ref.cupon)}% ({ref.simbol}) = {_n(a['ep_fidelis'])}; "
              f"randamentul dividendului / Fidelis = {_n(a['dy_fidelis'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
