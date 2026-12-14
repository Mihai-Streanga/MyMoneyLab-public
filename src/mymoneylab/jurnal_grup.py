"""Scrierea lunară a locurilor în grup: F1, F4, T4, F5 și F6, iar pe fondurile BET-FI, F5-fond (etapa F, pasul 4; F6, etapa G, pasul 5, „Planul F6”; `docs/Jurnal-forecast.md`, „Adaos: scrierea
lunară F1, F4, T4, F5”, comis înaintea codului).

**Ce înseamnă**, în cuvinte obișnuite: la sfârșitul fiecărei luni se notează, pe fiecare firmă, locul ei în grup după
fiecare din cele patru reguli și cifrele din care vine; peste 6 și 12 luni (3 la T4) se va vedea dacă firmele de sus au
câștigat mai mult decât cele de jos. Fără scrierea lunară dovada nu se adună niciodată.

**Grupurile**: BET-XT (titlurile cumpărabile ale jurnalului, `jurnal_forecast.cumparabile`), BET (cele 20, din
ultima ședință a lui decembrie 2026, ca pe pagina BET; planul F pe BET, aprobat pe 4.12.2026), amândouă fără fonduri
(autorul, 4.12.2026: „le scoatem de tot din BET și BET-XT, rămân doar în BET-FI”), BET-NG întreg (cele 13,
locurile ca pe pagina BET-NG) și BET-FI întreg (cele cinci fonduri, numai „F5-fond”, ca pe pagina BET-FI). F1, F4, T4 pe tot grupul; F5 numai pe firmele care se pot vinde (adaosul F5); cele greu
de vândut, cu cifrele lor și „fără loc”.

`py -m mymoneylab.pagina --locuri-grup` arată ce s-ar scrie; cu `--scrie`, adaugă în `date/jurnal/loc-grup.jsonl`.
Comanda pleacă din `pagina` fiindcă cifrele sunt cele de pe pagină (`pagina.cifre_jurnal`), iar pe `pagina` n-o importă
nimeni (contractul de module); serverul nu pornește și nu se atinge.

**Ce nu acoperă:** judecata (pasul 5) nu e scrisă; aici numai scrierea. Cifrele sunt cele de pe pagină în ziua scrierii
(prețul ultimei ședințe, rapoartele transcrise până atunci).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from mymoneylab import jurnal_forecast, loc_grup

FISIER = jurnal_forecast.FISIER.with_name("loc-grup.jsonl")
VERSIUNE = "1"
FORECASTURI = ("F1", "F4", "T4", "F5", "F6")
# fondurile BET-FI: o singură cheie, „F5-fond” (P/VUAN în grup și față de istorie; planul aprobat pe 2.12.2026,
# un document de lucru privat, secțiunea 3); proba pe istoric n-a trecut: se judecă numai înainte
FORECASTURI_FOND = ("F5-fond",)
GRUP_FOND = "BET-FI"
GRUPURI = ("BET-XT", "BET", "BET-NG", GRUP_FOND)


def _numar(x):
    return None if x is None else round(float(x), 6)


def _loc(l: loc_grup.Loc | None, motiv: str = "") -> dict:
    if l is None:
        return {"lipsa": motiv or "fără cifre"}
    if l.scor is None:
        return {"lipsa": l.cum}
    return {"scor": round(l.scor, 4), "treime": l.treime, "loc": l.loc, "din": l.din}


def f6(simboluri, zi: date, clasament=None) -> dict:
    """{simbol: loc_grup.Loc} după F6 (`docs/Jurnal-forecast.md`, „Planul F6”), pe firmele date; cele fără una din
    cele patru cifre, fără loc, cu motivul."""
    from mymoneylab import model_f6
    cl = (clasament or model_f6.clasament)(list(simboluri), zi)
    nota = {s: v[0] for s, v in cl.items()}
    cum = {s: "nota F6 " + loc_grup._n(v[0], 3) + "; locurile: " + " · ".join(
        f"{k} {loc_grup._n(x)}" for k, x in zip(model_f6.INTRARI, v[1])) for s, v in cl.items()}
    lipsa = {s: "fără una din cifrele F6 (profitul și averea din anul publicat, prețul de acum un an)"
             for s in simboluri if s not in cl}
    return loc_grup._cu_treimi(nota, cum, lipsa, {s: loc_grup._n(nota[s], 3) for s in nota})


def randuri(grup: str, cc: dict, greu: set, scris: date, date_pana_la: date, clasament=None) -> list[dict]:
    """Rândurile jurnalului pe un grup: `cc` = {simbol: cifrele `loc_grup.CHEI`}; `greu` = firmele greu de vândut;
    `clasament`: `model_f6.clasament` (altul, în probe)."""
    tot = loc_grup.calculeaza(cc)
    f5 = loc_grup.calculeaza({s: c for s, c in cc.items() if s not in greu})["F5"]
    l6 = f6([s for s in cc if s not in greu], date_pana_la, clasament)
    rez = []
    for s in sorted(cc):
        r = {"scris": scris.isoformat(), "date_pana_la": date_pana_la.isoformat(), "grup": grup, "simbol": s,
             "versiune": VERSIUNE, "greu_de_vandut": s in greu,
             "cifre": {k: _numar(cc[s].get(k)) if k != "t4_vecini" else cc[s].get(k) for k in loc_grup.CHEI}}
        for f in ("F1", "F4", "T4"):
            r[f] = _loc(tot[f].get(s))
        r["F5"] = _loc(None, "greu de vândut: fără loc") if s in greu else _loc(f5.get(s))
        r["F6"] = _loc(None, "greu de vândut: fără loc") if s in greu else _loc(l6.get(s))
        rez.append(r)
    return rez


def randuri_fond(cc: dict, greu: set, scris: date, date_pana_la: date) -> list[dict]:
    """Rândurile jurnalului pe BET-FI: `cc` = {fond: cifrele `loc_grup.CHEI_FOND`}; „F5-fond” numai pe fondurile care
    se pot vinde, cu cele două componente alături (rangul în grup, rangul față de istorie), ca să poată fi judecate și
    ele, înainte; cele greu de vândut, cu cifrele lor și „fără loc”."""
    ll = loc_grup.fond({s: c for s, c in cc.items() if s not in greu})
    rez = []
    for s in sorted(cc):
        r = {"scris": scris.isoformat(), "date_pana_la": date_pana_la.isoformat(), "grup": GRUP_FOND, "simbol": s,
             "versiune": VERSIUNE, "greu_de_vandut": s in greu,
             "cifre": {k: _numar(cc[s].get(k)) for k in loc_grup.CHEI_FOND}}
        if s in greu:
            r["F5-fond"] = _loc(None, "greu de vândut: fără loc")
        else:
            r["F5-fond"] = _loc(ll["F5-fond"].get(s))
            if "scor" in r["F5-fond"]:
                r["F5-fond"]["componente"] = {k: _numar(ll[k][s].scor) if ll[k].get(s) else None
                                              for k in ("grup", "istorie")}
        rez.append(r)
    return rez


def citeste(cale=FISIER) -> list[dict]:
    p = Path(cale)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def adauga(noi: list[dict], cale=FISIER) -> int:
    """La sfârșitul jurnalului; un rând cu aceeași (zi, grup, firmă) oprește tot (nimic nu se scrie)."""
    vechi = {(x["scris"], x["grup"], x["simbol"]) for x in citeste(cale)}
    for x in noi:
        k = (x["scris"], x["grup"], x["simbol"])
        if k in vechi:
            raise ValueError(f"rândul există deja: {k}")
        if x["grup"] not in GRUPURI or any(f not in x for f in (FORECASTURI_FOND if x["grup"] == GRUP_FOND
                                                                 else FORECASTURI)):
            raise ValueError(f"rând greșit: {k}")
        vechi.add(k)
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        for x in noi:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return len(noi)


def grupurile(d: dict, componenta: dict, fonduri: set | None = None) -> dict:
    """{grup: lista simbolurilor} la ultima zi cu date: BET-XT ∩ cumpărabile și BET, fără fonduri; BET-NG și BET-FI
    întregi. `d`: `incarca_tot()`; `componenta`: {indice: simboluri} (`indici_bvb.COMPONENTA`); `fonduri`: fără,
    `fundamental_scor.fonduri()`."""
    if fonduri is None:
        from mymoneylab import fundamental_scor
        fonduri = fundamental_scor.fonduri()
    piata = sorted({x.data for zz in d["brute"].values() for x in zz})
    cump = set(jurnal_forecast.cumparabile({s: zz for s, zz in d["brute"].items() if s != jurnal_forecast.FOND},
                                           d["comisioane"], piata, d["azi"]))
    return {"BET-XT": [s for s in componenta.get("BET-XT", []) if s in cump and s not in fonduri],
            "BET": [s for s in componenta.get("BET", []) if s not in fonduri],
            "BET-NG": list(componenta.get("BET-NG", [])), GRUP_FOND: list(componenta.get(GRUP_FOND, []))}


def necumparabile(simboluri, d: dict) -> dict:
    """{simbol: motivul} pe firmele din `simboluri` care nu intră în grupul BET-XT al jurnalului: nu sunt cumpărabile la
    ultima zi cu date (`jurnal_forecast.cumparabile`, aceeași socoteală ca `grupurile`), deci pe pagina BET-XT stau la
    sfârșit, fără loc, ca pagina să aibă aceleași locuri ca jurnalul (planul clasamentului pe BET-XT, aprobat de autor
    pe 5.12.2026, varianta a). Motivul: sub 2 ani de bursă sau partea din zile în care o zi a acoperit suma."""
    from mymoneylab.lichiditate_actiuni import _ani_inapoi, masoara
    jf = jurnal_forecast
    piata = sorted({x.data for zz in d["brute"].values() for x in zz})
    ss = [s for s in simboluri if s != jf.FOND]
    cump = set(jf.cumparabile({s: d["brute"][s] for s in ss if d["brute"].get(s)}, d["comisioane"], piata, d["azi"]))
    fer = [x for x in piata if _ani_inapoi(d["azi"], jf.ANI_LICHIDITATE) < x <= d["azi"]]
    suma = f"{int(jf.SUMA):,}".replace(",", ".")
    rez = {}
    for s in ss:
        if s in cump:
            continue
        zz = d["brute"].get(s) or []
        if not zz or not fer:
            rez[s] = "fără prețuri pe ultimii 2 ani"
        elif zz[0].data > fer[0]:
            rez[s] = f"la bursă din {zz[0].data.day}.{zz[0].data:%m.%Y}: sub {jf.ANI_LICHIDITATE} ani de prețuri"
        else:
            m = masoara(s, "", [x for x in zz if x.data <= d["azi"]], fer, d["comisioane"][s], (jf.SUMA,))
            p = m.acoperite[jf.SUMA] / m.zile_bursa if m.zile_bursa else 0
            rez[s] = (f"{suma} de lei s-au putut tranzacționa într-o zi numai în {p:.0%} din zilele ultimilor "
                      f"{jf.ANI_LICHIDITATE} ani (pragul: {jf.PRAG:.0%})")
    return rez


def de_scris(cifre, componenta: dict, d: dict | None = None, azi: date | None = None,
             fonduri: set | None = None) -> list[dict]:
    """Rândurile de azi pe amândouă grupurile. `cifre(simboluri)` → ({simbol: cifrele `loc_grup.CHEI`}, firmele greu
    de vândut): cifrele paginii, date de `pagina` (vârful, pe care nu-l importă nimeni)."""
    d = d if d is not None else jurnal_forecast.incarca_tot()
    rez = []
    for g, ss in grupurile(d, componenta, fonduri).items():
        if ss:
            cc, greu = cifre(ss)
            if g == GRUP_FOND:
                rez += randuri_fond(cc, set(greu), azi or date.today(), d["azi"])
            else:
                rez += randuri(g, cc, set(greu), azi or date.today(), d["azi"])
    return rez


def main(argv, cifre, componenta: dict) -> int:
    """Chemat de `py -m mymoneylab.pagina --locuri-grup [--scrie]`, care dă cifrele."""
    rr = de_scris(cifre, componenta)
    for g in GRUPURI:
        x = [r for r in rr if r["grup"] == g]
        k = "F5-fond" if g == GRUP_FOND else "F5"
        sus = sorted((r for r in x if "loc" in r[k]), key=lambda r: r[k]["loc"])
        print(f"{g}: {len(x)} {'fonduri' if g == GRUP_FOND else 'firme'}; {k}, de sus: {', '.join(r['simbol'] for r in sus[:4])}; greu de vândut: "
              f"{', '.join(r['simbol'] for r in x if r['greu_de_vandut']) or 'niciuna'}")
    if "--scrie" in argv:
        print(f"scrise: {adauga(rr)} rânduri în {FISIER.name}")
    return 0
