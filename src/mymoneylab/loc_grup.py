"""Locul în grup (etapa F, pasul 1, aprobat de autor pe 23.11.2026, „de acord la tot”; un document de lucru privat):
pe fiecare firmă a unui grup (azi, cele 13 din BET-NG), treimea ei (de sus, de mijloc, de jos) la F1, F4 și T4, cu
regulile scrise și aprobate în `docs/Jurnal-forecast.md` înaintea oricărei cifre. Nimic nu e ales după istoric.

**Ce înseamnă**, în cuvinte obișnuite:
  - F1, cât de ieftină e firma față de celelalte: față de profitul ei (E/P = 100 / P/E) și de averea ei netă
    (B/P = 1 / P/BV); scorul = media celor două ranguri procentuale în grup (0, cea mai scumpă; 1, cea mai ieftină);
    pierderea (P/E negativ) sau averea netă negativă (P/BV negativ) dau rangul cel mai mic;
  - F4, scorul fundamental întreg, ca parte din maximul firmei (scorul / maximul): firmele au maxime diferite (±33 până
    la ±49, după câte rânduri se pot citi), iar punctele brute ar urca firma cu mai multe rânduri citite;
  - T4, puterea la bursă pe 6 luni: media a două ranguri procentuale, (a) câștigul pe 6 luni cu dividende și (b) același
    câștig minus media sectorului (lista `vecini` a firmei, ca la fișă); fără vecini, numai (a).

**Treimea**, ca la „ponderi egale” (`jurnal_forecast.treimi`): după scor, cele mai mici n // 3 jos, cele mai mari n // 3
sus, restul (cu împărțirea neegală) la mijloc; la 13 firme, 4 · 5 · 4.

**Ce nu acoperă:** e descriere, nu semnal: ordinea nu e dovedită (exercițiu, netestat; se judecă numai înainte, în
jurnal, după 24 de date). La 13 firme o treime are 4–5 titluri, deci locul se mută ușor. P/E și P/BV sunt cele din
linie (raportul transcris sau bvb.ro), cu bazele lor; o firmă fără cifră nu intră în rang și se spune de ce.
"""
from dataclasses import dataclass

from mymoneylab.jurnal_forecast import rang_procentual, treimi

CHEI = ("pe", "pbv", "scor_f", "max_f", "t4", "t4_sector", "t4_vecini", "mediana_pbv")   # din `pagina.cifre_firmei`;
# `mediana_pbv`, din `fund` (rândul 15)
TREIMI = {2: "de sus", 1: "de mijloc", 0: "de jos"}
CEL_MAI_MIC = float("-inf")


@dataclass(frozen=True)
class Loc:
    scor: float | None          # 0–1 (F1, T4) sau scorul / maximul (F4); None, fără cifre
    treime: int | None          # 2 de sus, 1 de mijloc, 0 de jos
    cum: str                    # cifrele din care vine, sau de ce lipsește
    loc: int | None = None      # locul în grup, 1 = scorul cel mai mare; la egalitate, același loc
    din: int | None = None      # câte firme au intrat în rang
    cifra: str = ""             # cifrele pe scurt, la vedere în celulă (autorul, 23.11.2026: „nu văd cifrele”)


def _pc(x: float) -> str:
    return f"{x * 100:+.1f}%".replace(".", ",").replace("-", "−")


def _n(x: float, z: int = 2) -> str:
    return f"{x:.{z}f}".replace(".", ",").replace("-", "−")


def _cu_treimi(scor: dict, cum: dict, lipsa: dict, cifra: dict) -> dict:
    tt = treimi({s: (v,) for s, v in scor.items()}) if scor else {}
    loc = {s: 1 + sum(1 for x in scor.values() if x > v) for s, v in scor.items()}
    rez = {s: Loc(scor[s], tt[s], cum[s], loc[s], len(scor), cifra[s]) for s in scor}
    rez.update({s: Loc(None, None, m) for s, m in lipsa.items()})
    return rez


def f1(cc: dict) -> dict:
    """Simbol → Loc pe F1; `cc`: {simbol: cifrele firmei (`CHEI`)}."""
    ep, bp, lipsa = {}, {}, {}
    for s, c in cc.items():
        pe, pbv = c.get("pe"), c.get("pbv")
        if pe is None or pbv is None:
            lipsa[s] = "fără P/E sau P/BV în linie: nu intră în rang"
            continue
        ep[s] = 100 / float(pe) if pe > 0 else CEL_MAI_MIC
        bp[s] = 1 / float(pbv) if pbv > 0 else CEL_MAI_MIC
    r_ep, r_bp = rang_procentual(ep) if ep else {}, rang_procentual(bp) if bp else {}
    scor = {s: (r_ep[s] + r_bp[s]) / 2 for s in ep}
    fel = lambda v, x, nume: f"{nume} {_n(v)}" + ("" if x != CEL_MAI_MIC else " (pierdere: rangul cel mai mic)")
    cum = {s: (f"{fel(float(cc[s]['pe']), ep[s], 'P/E')}, rangul lui E/P {_n(r_ep[s])}; "
               f"{fel(float(cc[s]['pbv']), bp[s], 'P/BV')}, rangul lui B/P {_n(r_bp[s])}; "
               f"scorul = media lor = {_n(scor[s])} (1, cea mai ieftină din grup)") for s in scor}
    scurt = lambda v, x, nume: f"{nume} {_n(v)}" + (" pierdere" if x == CEL_MAI_MIC and nume == "P/E" else
                                                    " negativ" if x == CEL_MAI_MIC else "")
    cifra = {s: f"{scurt(float(cc[s]['pe']), ep[s], 'P/E')} · {scurt(float(cc[s]['pbv']), bp[s], 'P/BV')}"
             for s in scor}
    return _cu_treimi(scor, cum, lipsa, cifra)


def f4(cc: dict) -> dict:
    """Simbol → Loc pe F4: scorul fundamental / maximul firmei."""
    scor, cum, lipsa, cifra = {}, {}, {}, {}
    for s, c in cc.items():
        sf, mx = c.get("scor_f"), c.get("max_f")
        if sf is None or not mx:
            lipsa[s] = "fără scorul fundamental întreg: nu intră în rang"
            continue
        scor[s] = sf / mx
        cum[s] = f"scorul fundamental {sf:+d} din ±{mx} = {_pc(scor[s])} din maxim".replace("-", "−")
        cifra[s] = f"{sf:+d} din ±{mx}".replace("-", "−") if sf else f"0 din ±{mx}"
    return _cu_treimi(scor, cum, lipsa, cifra)


def t4(cc: dict) -> dict:
    """Simbol → Loc pe T4: media rangurilor câștigului pe 6 luni și al aceluiași minus media vecinilor."""
    a = {s: c["t4"] for s, c in cc.items() if c.get("t4") is not None}
    b = {s: cc[s]["t4_sector"] for s in a if cc[s].get("t4_sector") is not None}
    lipsa = {s: "fără 6 luni de prețuri: nu intră în rang" for s in cc if s not in a}
    r_a, r_b = rang_procentual(a) if a else {}, rang_procentual(b) if b else {}
    scor, cum, cifra = {}, {}, {}
    for s in a:
        if s in r_b:
            scor[s] = (r_a[s] + r_b[s]) / 2
            vec = ", ".join(cc[s].get("t4_vecini") or ())
            cum[s] = (f"6 luni {_pc(a[s])}, rangul {_n(r_a[s])}; minus media vecinilor ({vec}) "
                      f"{_pc(b[s])}, rangul {_n(r_b[s])}; scorul = media lor = {_n(scor[s])}")
            cifra[s] = f"{_pc(a[s])} · față de vecini {_pc(b[s])[:-1]} p."
        else:
            scor[s] = r_a[s]
            cum[s] = f"6 luni {_pc(a[s])}, rangul {_n(r_a[s])}; fără vecini, numai acesta"
            cifra[s] = _pc(a[s])
    return _cu_treimi(scor, cum, lipsa, cifra)


def istorie(cc: dict) -> dict:
    """Simbol → Loc pe P/BV față de istoria firmei (F5, componenta 2; `docs/Jurnal-forecast.md`, „Planul F5”): P/BV-ul de
    azi / mediana pe 10 ani (rândul 15); mai mic, mai ieftin față de cum se vindea de obicei; scorul = rangul procentual
    al raportului întors (1, cel mai mic raport); P/BV negativ, rangul cel mai mic."""
    r, lipsa = {}, {}
    for s, c in cc.items():
        pbv, med = c.get("pbv"), c.get("mediana_pbv")
        if pbv is None or not med:
            lipsa[s] = "fără mediana P/BV pe 10 ani (rândul 15: fără fișă fundamentală, sau prea puțini ani la bursă): nu intră în rang"
            continue
        r[s] = -float(pbv) / float(med) if pbv > 0 else CEL_MAI_MIC
    rr = rang_procentual(r) if r else {}
    cum = {s: (f"P/BV {_n(float(cc[s]['pbv']))} / mediana pe 10 ani {_n(float(cc[s]['mediana_pbv']))} = "
               f"{_n(float(cc[s]['pbv']) / float(cc[s]['mediana_pbv']))} (sub 1, mai ieftină decât de obicei); "
               f"rangul {_n(rr[s])} (1, cel mai mic raport din grup)") for s in r}
    cifra = {s: f"de {_n(float(cc[s]['pbv']) / float(cc[s]['mediana_pbv']))} ori mediana" for s in r}
    return _cu_treimi(rr, cum, lipsa, cifra)


def f5(cc: dict, l1: dict | None = None, l2: dict | None = None) -> dict:
    """Simbol → Loc pe F5, clasamentul după ce a mers (`docs/Jurnal-forecast.md`, „Planul F5”): ½ × F1 + ½ × rangul
    P/BV față de istoria firmei; fără mediană, numai F1."""
    l1, l2 = l1 if l1 is not None else f1(cc), l2 if l2 is not None else istorie(cc)
    scor, cum, lipsa, cifra = {}, {}, {}, {}
    for s in cc:
        a, b = l1.get(s), l2.get(s)
        if a is None or a.scor is None:
            lipsa[s] = "fără F1: nu intră în clasament"
            continue
        if b is not None and b.scor is not None:
            scor[s] = (a.scor + b.scor) / 2
            cum[s] = f"½ × F1 {_n(a.scor)} + ½ × P/BV față de istorie {_n(b.scor)} = {_n(scor[s])}"
        else:
            scor[s] = a.scor
            cum[s] = f"numai F1 {_n(a.scor)}: fără mediana P/BV pe 10 ani"
        cifra[s] = f"scorul {_n(scor[s])}"
    return _cu_treimi(scor, cum, lipsa, cifra)


# Fondurile BET-FI (planul aprobat de autor pe 2.12.2026, un document de lucru privat, secțiunile
# 2 și 3): P/VUAN ține locul lui E/P și B/P. Proba pe istoric (secțiunea 6) n-a trecut: descriere, nu semnal.
CHEI_FOND = ("pvuan", "mediana_pvuan")   # P/VUAN de azi (coloana P/VUAN) și mediana lui pe 10 ani (rândul 36)


def fond(cc: dict) -> dict:
    """{"grup": …, "istorie": …, "F5-fond": …}, fiecare {simbol: Loc}, pe fondurile din `cc` ({simbol: `CHEI_FOND`}):
    rangul P/VUAN în grup (1, cel mai mic), rangul P/VUAN / mediana proprie pe 10 ani (1, cel mai mic raport) și
    scorul = ½ + ½, ca `proba_loc_fonduri.scoruri_la`; fără mediană, numai rangul în grup."""
    pv = {s: float(c["pvuan"]) for s, c in cc.items() if c.get("pvuan")}
    lipsa = {s: "fără P/VUAN (prețul sau VUAN-ul lipsește): nu intră în rang" for s in cc if s not in pv}
    rg = rang_procentual({s: -v for s, v in pv.items()}) if pv else {}
    med = {s: float(cc[s]["mediana_pvuan"]) for s in pv if cc[s].get("mediana_pvuan")}
    rel = {s: pv[s] / med[s] for s in med}
    ri = rang_procentual({s: -v for s, v in rel.items()}) if rel else {}
    grup = _cu_treimi(rg, {s: f"P/VUAN {_n(pv[s])}; rangul în grup {_n(rg[s])} (1, cel mai mic P/VUAN: cel mai ieftin)"
                           for s in rg}, lipsa, {s: f"P/VUAN {_n(pv[s])}" for s in rg})
    ist = _cu_treimi(ri, {s: (f"P/VUAN {_n(pv[s])} / mediana pe 10 ani {_n(med[s])} = {_n(rel[s])} (sub 1, mai ieftin "
                              f"decât de obicei); rangul {_n(ri[s])} (1, cel mai mic raport din grup)") for s in ri},
                     {**lipsa, **{s: "fără mediana P/VUAN pe 10 ani (rândul 36): nu intră în rang"
                                  for s in pv if s not in ri}},
                     {s: f"de {_n(rel[s])} ori mediana" for s in ri})
    scor, cum = {}, {}
    for s in rg:
        if s in ri:
            scor[s] = (rg[s] + ri[s]) / 2
            cum[s] = f"½ × P/VUAN în grup {_n(rg[s])} + ½ × P/VUAN față de istorie {_n(ri[s])} = {_n(scor[s])}"
        else:
            scor[s] = rg[s]
            cum[s] = f"numai P/VUAN în grup {_n(rg[s])}: fără mediana pe 10 ani"
    f5 = _cu_treimi(scor, cum, lipsa, {s: f"scorul {_n(scor[s])}" for s in scor})
    return {"grup": grup, "istorie": ist, "F5-fond": f5}


def calculeaza(cc: dict) -> dict:
    """{"F1": {simbol: Loc}, "F4": …, "T4": …, "istorie": …, "F5": …} pe grupul `cc`."""
    l1, l2 = f1(cc), istorie(cc)
    return {"F1": l1, "F4": f4(cc), "T4": t4(cc), "istorie": l2, "F5": f5(cc, l1, l2)}
