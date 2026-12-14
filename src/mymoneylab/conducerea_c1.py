"""C1, conducerea cumpără: proba pe trecut, o singură rulare (etapa G, pasul 2).

**Planul**, comis înaintea codului (`b257ea6`): `docs/Jurnal-forecast.md`, „Planul C1”. Pe fiecare firmă din cele 33 și
pe fiecare lună calendaristică (după ziua publicării notificării pe bvb.ro): net = cumpărările − vânzările conducerii, în
lei. Semnal = o lună cu net peste zero; ziua de pornire, ultima ședință a firmei din luna aceea; după un caz, următorul pe
aceeași firmă intră numai la cel puțin 60 de ședințe. Măsura: partea cazurilor în care titlul (cu dividendele brute
reinvestite) a mers peste BET-TR la 60 de ședințe, pe toate firmele la un loc; reperul, o zi oarecare a firmei fiecărui
caz; norocul, 1.000 de rulări cu o ședință a aceleiași firme luată la întâmplare (sămânța 2026). Trece cu cel puțin 30 de
cazuri, +20 de puncte peste reper și cel mult 5% din rulări la diferența aceea.

Măsurile sunt ale pasului 1 (`istoria_firmei`: `piata`, `miscare`, `INCEPUT`). Datele: `conducerea.NOTIFICARI` (numai
notificările cu tranzacții și fără „inlocuita”; celelalte se numără, cu motivul).

  py -m mymoneylab.conducerea_c1 --proba      rulează proba și o scrie în `REZULTAT`; refuză a doua rulare
  py -m mymoneylab.conducerea_c1              arată rezultatul scris
  py -m mymoneylab.conducerea_c1 --scrie [AAAA-LL]   notificările noi de pe bvb.ro, apoi C1 pe luna încheiată, în jurnal
  py -m mymoneylab.conducerea_c1 --stare      câte scrise, câte judecate, verdictul (de la 24 de cazuri)

**Ce nu acoperă**: notificările scanate și cele necitite (numărate în rezultat); la IMP și TLV, numai ultimele 60 de
notificări; tranzacțiile sub pragul de raportare; firmele ieșite de pe bursă; cazurile din aceeași lună pe firme diferite
nu sunt independente, iar simularea le tratează ca și cum ar fi.
"""
from __future__ import annotations

import bisect
import collections
import json
import random
import statistics
import sys
from datetime import date, datetime
from pathlib import Path

from mymoneylab import conducerea, dividende_bvb, istoria_firmei, istoric_actiuni, tehnic

REZULTAT = conducerea.NOTIFICARI.parent / "conducerea-c1.json"
PLANUL = "docs/Jurnal-forecast.md, „Planul C1” (b257ea6)"
ORIZONT = 60                    # ședințe ale titlului
MIN_CAZURI = 30
DIFERENTA = 0.20                # puncte procentuale peste reper
PRAG_NOROC = 0.05
RULARI, SAMANTA = istoria_firmei.RULARI, istoria_firmei.SAMANTA


def _zi_publicarii(n: dict) -> date:
    return datetime.strptime(n["zi"], "%d.%m.%Y %H:%M:%S").date()


def valoare_lei(t: dict, cursuri=None) -> float:
    """preț × acțiuni; în euro (sau altă monedă), la cursul BNR al zilei tranzacției."""
    v = t["pret"] * t["volum"]
    if t.get("moneda", "RON") in ("RON", "LEI"):
        return v
    from mymoneylab import curs_bnr
    cursuri = cursuri or curs_bnr.incarca()
    return v * float(cursuri.curs(t["moneda"], date.fromisoformat(t["zi"]), "ziua tranzacției").valoare)


def folosite(firme: dict) -> tuple[dict, collections.Counter]:
    """({simbol: [notificările folosite]}, {motivul: câte} pe cele lăsate deoparte)."""
    rez, lasate = {}, collections.Counter()
    for s, x in firme.items():
        for n in x["notificari"]:
            if "inlocuita" in n:
                lasate["înlocuită de o erată"] += 1
            elif not n.get("tranzactii"):
                lasate[n.get("motiv") or "fără tranzacții"] += 1
            else:
                rez.setdefault(s, []).append(n)
    return rez, lasate


def luni(notificari: list[dict], cursuri=None) -> dict:
    """{„aaaa-ll”: {"cumparari", "vanzari" (lei), "n_cumparari", "n_vanzari", "net", "notificari": [zi, pdf]}} pe o
    firmă, după ziua publicării; tranzacțiile „nu intră” nu se numără."""
    rez = {}
    for n in notificari:
        z = _zi_publicarii(n)
        l = rez.setdefault(f"{z:%Y-%m}", {"cumparari": 0.0, "vanzari": 0.0, "n_cumparari": 0, "n_vanzari": 0,
                                          "notificari": []})
        l["notificari"].append({"zi": n["zi"], "pdf": n["pdf"][:1]})
        for t in n["tranzactii"]:
            if t["fel"] == conducerea.CUMPARARE:
                l["cumparari"] += valoare_lei(t, cursuri)
                l["n_cumparari"] += 1
            elif t["fel"] == conducerea.VANZARE:
                l["vanzari"] += valoare_lei(t, cursuri)
                l["n_vanzari"] += 1
    for l in rez.values():
        l["net"] = l["cumparari"] - l["vanzari"]
    return rez


def pornire(zile: list, luna: str) -> int | None:
    """Indicele ultimei ședințe a firmei din luna „aaaa-ll”; None dacă n-a avut nicio ședință în luna aceea."""
    an, ll = map(int, luna.split("-"))
    urm = date(an + (ll == 12), ll % 12 + 1, 1)
    i = bisect.bisect_left(zile, urm) - 1
    return i if i >= 0 and (zile[i].year, zile[i].month) == (an, ll) else None


def cazuri(zile: list, tr: list, ll: dict, pz: tuple, semn: int = 1) -> tuple[list[dict], collections.Counter]:
    """Cazurile unei firme (semn 1: net peste zero; −1: sub zero, informație), fără suprapunere; și de ce au ieșit altele."""
    rez, iesite, ultim = [], collections.Counter(), None
    for luna in sorted(ll):
        if (ll[luna]["net"] > 0) - (ll[luna]["net"] < 0) != semn:
            continue
        ref = pornire(zile, luna)
        if ref is None:
            iesite["nicio ședință în lună"] += 1
            continue
        if ultim is not None and ref - ultim < ORIZONT:
            iesite["la mai puțin de 60 de ședințe de cazul dinainte"] += 1
            continue
        m = istoria_firmei.miscare(zile, tr, ref, ref + 1, ORIZONT, pz)
        if m is None or m[1] is None:
            iesite["fără 60 de ședințe sau fără BET-TR după"] += 1
            continue
        ultim = ref
        rez.append({"luna": luna, "pornire": zile[ref].isoformat(), "net": round(ll[luna]["net"], 2),
                    "randament": m[0], "fata_de_bet": m[1]})
    return rez, iesite


def zile_oarecare(zile: list, tr: list, pz: tuple) -> list[bool]:
    """Pe fiecare ședință a firmei de la `INCEPUT`, cu 60 de ședințe și BET-TR după ea: a mers peste BET-TR?"""
    rez = []
    for i in range(bisect.bisect_left(zile, istoria_firmei.INCEPUT), len(zile)):
        m = istoria_firmei.miscare(zile, tr, i, i + 1, ORIZONT, pz)
        if m is not None and m[1] is not None:
            rez.append(m[1] > 0)
    return rez


def masura(cc: list[dict], oarecare: dict) -> dict | None:
    """Câte cazuri, partea peste BET-TR, mediana diferenței, reperul (media pe cazuri a zilei oarecare a firmei lor)."""
    if not cc:
        return None
    peste = sum(c["fata_de_bet"] > 0 for c in cc) / len(cc)
    reper = statistics.fmean(sum(oarecare[c["simbol"]]) / len(oarecare[c["simbol"]]) for c in cc)
    return {"n": len(cc), "peste_bet": peste, "mediana_fata_de_bet": statistics.median(c["fata_de_bet"] for c in cc),
            "reper": reper, "diferenta": peste - reper}


def noroc(cc: list[dict], oarecare: dict, prag: float, rulari: int = RULARI, samanta: int = SAMANTA) -> float:
    """Partea rulărilor în care, cu o ședință a aceleiași firme luată la întâmplare pe fiecare caz, partea peste BET-TR
    ajunge la `prag` (partea cazurilor reale)."""
    rng = random.Random(samanta)
    ajung = 0
    for _ in range(rulari):
        p = sum(rng.choice(oarecare[c["simbol"]]) for c in cc) / len(cc)
        ajung += p >= prag - 1e-12
    return ajung / rulari


def verdict(m: dict | None, p: float | None) -> str:
    if not m or m["n"] < MIN_CAZURI:
        return "prea puține"
    return "trece" if m["diferenta"] >= DIFERENTA - 1e-12 and p is not None and p <= PRAG_NOROC else "nu trece"


def calculeaza(cale=conducerea.NOTIFICARI, dosar=istoric_actiuni.DOSAR, rulari: int = RULARI) -> dict:
    firme = json.loads(Path(cale).read_text(encoding="utf-8"))["firme"]
    nn, lasate = folosite(firme)
    pz = istoria_firmei.piata()
    plati = dividende_bvb.incarca()
    toate, sub, oarecare, iesite, fara_pret = [], [], {}, collections.Counter(), []
    for s in sorted(nn):
        if not (Path(dosar) / f"{s}.csv").exists():
            fara_pret.append(s)
            continue
        ser = tehnic.serie(s, dosar, plati)
        ll = luni(nn[s])
        oarecare[s] = zile_oarecare(ser.zile, ser.tr, pz)
        for semn, lista in ((1, toate), (-1, sub)):
            cc, ies = cazuri(ser.zile, ser.tr, ll, pz, semn)
            lista += [dict(c, simbol=s) for c in cc]
            if semn == 1:
                iesite.update(ies)
    m = masura(toate, oarecare)
    p = noroc(toate, oarecare, m["peste_bet"], rulari) if m else None
    return {"planul": PLANUL, "piata_pana_la": pz[0][-1].isoformat(), "rulari": rulari, "samanta": SAMANTA,
            "notificari": sum(len(x["notificari"]) for x in firme.values()),
            "folosite": sum(len(v) for v in nn.values()), "lasate": dict(lasate.most_common()),
            "firme_cu_notificari_folosite": sorted(nn), "fara_preturi": fara_pret,
            "luni_cu_net_peste_zero_iesite": dict(iesite.most_common()),
            "masura": m, "noroc": p, "verdict": verdict(m, p), "cazuri": toate,
            "sub_zero": masura(sub, oarecare), "cazuri_sub_zero": sub}


_CITITE: dict = {}      # (calea, mtime_ns, mărimea) → firmele: fișierul neschimbat nu se recitește (scorul îl cere des)


def _firme(cale=conducerea.NOTIFICARI) -> dict:
    p = Path(cale)
    if not p.exists():
        return {}
    st = p.stat()
    cheie = (str(p.resolve()), st.st_mtime_ns, st.st_size)
    if cheie not in _CITITE:
        _CITITE.clear()
        _CITITE[cheie] = json.loads(p.read_text(encoding="utf-8"))["firme"]
    return _CITITE[cheie]


def rand_32(simbol: str, azi: date, cale=conducerea.NOTIFICARI) -> dict | None:
    """Rândul 32 al scorului fundamental, din date (planul C1, „Pe fișă”; regula rândului neschimbată: net peste zero
    +1, sub zero −1, nimic 0): {"cifra", "net", "sursa"}; None când firma nu e în lista citită."""
    from mymoneylab import raport
    d = ultimele_12(simbol, azi, cale)
    if d is None:
        return None
    z = f"{date.fromisoformat(d['de_la']):%d.%m.%Y} – {azi:%d.%m.%Y}"
    if not d["notificari"]:
        cifra = f"nicio notificare citită, {z}" if d["necitite"] else f"nicio notificare, {z}"
    else:
        cifra = (f"{d['cumparari']} {'cumpărare' if d['cumparari'] == 1 else 'cumpărări'}, {d['vanzari']} "
                 f"{'vânzare' if d['vanzari'] == 1 else 'vânzări'}, net {raport._n(d['net'], 0, True)} lei, {z}")
    if d["necitite"]:
        cifra += f"; {len(d['necitite'])} necitite (nu intră)"
    return {"cifra": cifra, "net": d["net"], "sursa": "notificările „art. 19”, bvb.ro (conducerea.json)"}


def ultimele_12(simbol: str, azi: date | None = None, cale=conducerea.NOTIFICARI) -> dict | None:
    """Pe fișă și la rândul 32 al scorului fundamental (planul C1, „Pe fișă”): notificările publicate în ultimele 12 luni
    (de la aceeași zi de anul trecut, exclusiv, până azi). {"cumparari", "vanzari" (câte tranzacții), "valoare_cumparari",
    "valoare_vanzari", "net" (lei), "notificari": [{"zi", "pdf", "cumparari", "vanzari", "net", "nu_intra"}], "necitite": [{"zi",
    "pdf", "motiv"}], "de_la", "pana_la", "plin"}; None când firma nu e în lista citită."""
    azi = azi or date.today()
    x = _firme(cale).get(simbol.upper())
    if x is None:
        return None
    try:
        de_la = azi.replace(year=azi.year - 1)
    except ValueError:                                  # 29 februarie
        de_la = azi.replace(year=azi.year - 1, day=28)
    rez = {"cumparari": 0, "vanzari": 0, "valoare_cumparari": 0.0, "valoare_vanzari": 0.0, "net": 0.0,
           "notificari": [], "necitite": [], "de_la": de_la.isoformat(), "pana_la": azi.isoformat(),
           "plin": len(x["notificari"]) >= conducerea.PLIN}
    for n in sorted(x["notificari"], key=_zi_publicarii, reverse=True):
        if not de_la < _zi_publicarii(n) <= azi or "inlocuita" in n:
            continue
        if not n.get("tranzactii"):
            rez["necitite"].append({"zi": n["zi"], "pdf": n["pdf"], "motiv": n.get("motiv") or "fără tranzacții"})
            continue
        l = luni([n])[f"{_zi_publicarii(n):%Y-%m}"]
        rez["notificari"].append({"zi": n["zi"], "pdf": n["pdf"], "cumparari": l["n_cumparari"],
                                  "vanzari": l["n_vanzari"], "net": l["net"],
                                  "nu_intra": sum(t["fel"] == conducerea.NU_INTRA for t in n["tranzactii"])})
        rez["cumparari"] += l["n_cumparari"]
        rez["vanzari"] += l["n_vanzari"]
        rez["valoare_cumparari"] += l["cumparari"]
        rez["valoare_vanzari"] += l["vanzari"]
    rez["net"] = rez["valoare_cumparari"] - rez["valoare_vanzari"]
    return rez


def citeste(cale=REZULTAT) -> dict | None:
    p = Path(cale)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _pc(x: float) -> str:
    return f"{100 * x:.1f}%".replace(".", ",")


def text(d: dict) -> str:
    m, s = d["masura"], d["sub_zero"]
    rr = [f"C1, proba pe trecut ({d['scris']}; BET-TR până la {d['piata_pana_la']}; planul: {d['planul']})",
          f"notificări: {d['notificari']}; folosite: {d['folosite']}; lăsate deoparte: "
          + "; ".join(f"{k}: {v}" for k, v in d["lasate"].items()),
          "luni cu net peste zero care n-au intrat: "
          + ("; ".join(f"{k}: {v}" for k, v in d["luni_cu_net_peste_zero_iesite"].items()) or "niciuna")]
    if m:
        rr.append(f"cazuri: {m['n']} pe {len({c['simbol'] for c in d['cazuri']})} firme; peste BET-TR la 60 de ședințe: "
                  f"{_pc(m['peste_bet'])}; reperul (o zi oarecare a acelorași firme): {_pc(m['reper'])}; diferența "
                  f"{100 * m['diferenta']:+.1f} puncte; mediana față de BET-TR {100 * m['mediana_fata_de_bet']:+.1f} puncte"
                  .replace(".", ","))
        rr.append(f"noroc: {_pc(d['noroc'])} din {d['rulari']} de rulări ajung la {_pc(m['peste_bet'])}")
    if s:
        rr.append(f"informație, luni cu net sub zero: {s['n']} cazuri, peste BET-TR {_pc(s['peste_bet'])}, reperul "
                  f"{_pc(s['reper'])}, mediana {100 * s['mediana_fata_de_bet']:+.1f} puncte".replace(".", ","))
    rr.append(f"verdict: {d['verdict']} (cel puțin {MIN_CAZURI} de cazuri, +{100 * DIFERENTA:.0f} de puncte peste "
              f"reper, noroc cel mult {100 * PRAG_NOROC:.0f}%)")
    return "\n".join(rr)


# --- Înainte, în jurnal (planul C1, „Înainte, în jurnal”) ---

EVENIMENT, REGULA, VERSIUNE = "C1", "c1_conducerea", "1"
AFIRMATIA = "peste BET-TR la 60 de ședințe"
VERDICT_DUPA = 24                   # cazuri judecate


def luna_incheiata(azi: date, cal=None) -> str:
    """„aaaa-ll”: luna lui `azi` dacă nu mai are nicio zi de bursă după `azi` (scrierea din ultima ședință, odată cu F1,
    F4, T4, F5), altfel luna dinainte."""
    from datetime import timedelta
    from mymoneylab import zile_bursa
    cal = cal or zile_bursa.incarca()
    d = azi + timedelta(days=1)
    while d.month == azi.month:
        if cal.lucratoare(d):
            prec = azi.replace(day=1) - timedelta(days=1)
            return f"{prec:%Y-%m}"
        d += timedelta(days=1)
    return f"{azi:%Y-%m}"


def de_scris(luna: str, cale=conducerea.NOTIFICARI) -> list[tuple[str, dict]]:
    """[(simbol, luna lui din `luni`)] pe firmele cu net peste zero în `luna` (după ziua publicării)."""
    nn, _ = folosite(json.loads(Path(cale).read_text(encoding="utf-8"))["firme"])
    rez = []
    for s in sorted(nn):
        l = luni(nn[s]).get(luna)
        if l and l["net"] > 0:
            rez.append((s, l))
    return rez


def scrie(luna: str, azi: date, cale=conducerea.NOTIFICARI, jurnal=None, detalii=None) -> int:
    """Adaugă în jurnalul forecasturilor câte un rând „C1, «SIMBOL»: peste BET-TR la 60 de ședințe” pe fiecare firmă cu
    net peste zero în `luna` (p = 1: afirmația, fără probabilitate; se judecă pe partea cazurilor față de reper), și
    netul cu notificările în detalii. O lună scrisă o dată nu se mai scrie."""
    from datetime import timedelta
    from mymoneylab import jurnal_forecast as jf
    jurnal, detalii = jurnal or jf.FISIER, detalii or jf.DETALII
    an, ll = map(int, luna.split("-"))
    sfarsit = (date(an + (ll == 12), ll % 12 + 1, 1) - timedelta(days=1)).isoformat()
    if any(x.eveniment == EVENIMENT and x.date_pana_la == sfarsit for x in jf.citeste(jurnal)):
        raise ValueError(f"C1 pe {luna} e deja scris în jurnal")
    rr = de_scris(luna, cale)
    ff = [jf.Forecast(azi.isoformat(), sfarsit, s, EVENIMENT, "1", REGULA, VERSIUNE) for s, _ in rr]
    dd = [{"scris": azi.isoformat(), "simbol": s, "regula": REGULA, "versiune": VERSIUNE, "luna": luna,
           "afirmatia": AFIRMATIA, "net": round(l["net"], 2), "cumparari": round(l["cumparari"], 2),
           "vanzari": round(l["vanzari"], 2), "notificari": l["notificari"]} for s, l in rr]
    jf.adauga(ff, jurnal)
    jf.adauga_detalii(dd, detalii)
    return len(ff)


def judeca(jurnal=None, dosar=istoric_actiuni.DOSAR) -> dict:
    """Pe rândurile C1 din jurnal, cu aceeași măsură ca proba pe trecut: ziua de pornire, ultima ședință a firmei din
    lună; fără suprapunere (60 de ședințe); peste BET-TR la 60 de ședințe; reperul, o zi oarecare a firmei. Verdictul,
    cu pragurile probei (+20 de puncte peste reper, noroc cel mult 5%), numai de la `VERDICT_DUPA` cazuri judecate."""
    from mymoneylab import jurnal_forecast as jf
    scrise = [x for x in jf.citeste(jurnal or jf.FISIER) if x.eveniment == EVENIMENT]
    if not scrise:
        return {"scrise": 0, "judecate": 0, "asteapta": 0, "cazuri": [], "masura": None, "noroc": None,
                "verdict": "nimic scris încă"}
    pz = istoria_firmei.piata()
    plati = dividende_bvb.incarca()
    toate, oarecare, asteapta = [], {}, 0
    for s in sorted({x.simbol for x in scrise}):
        ser = tehnic.serie(s, dosar, plati)
        oarecare[s] = zile_oarecare(ser.zile, ser.tr, pz)
        ll = {x.date_pana_la[:7]: {"net": 1.0} for x in scrise if x.simbol == s}
        cc, ies = cazuri(ser.zile, ser.tr, ll, pz)
        asteapta += ies["fără 60 de ședințe sau fără BET-TR după"] + ies["nicio ședință în lună"]
        toate += [dict(c, simbol=s) for c in cc]
    m = masura(toate, oarecare)
    destule = bool(m) and m["n"] >= VERDICT_DUPA
    p = noroc(toate, oarecare, m["peste_bet"]) if destule else None
    v = (("trece" if m["diferenta"] >= DIFERENTA - 1e-12 and p <= PRAG_NOROC else "nu trece") if destule else
         f"verdictul după {VERDICT_DUPA} de cazuri judecate")
    return {"scrise": len(scrise), "judecate": len(toate), "asteapta": asteapta, "cazuri": toate, "masura": m,
            "noroc": p, "verdict": v}


def stare(j: dict | None = None) -> str:
    j = judeca() if j is None else j
    if not j["scrise"]:
        return "nimic scris încă (prima scriere la sfârșitul lui noiembrie 2026)"
    m = j["masura"]
    t = f"{j['scrise']} scrise înainte; {j['judecate']} judecate"
    if m:
        t += f", peste BET-TR {_pc(m['peste_bet'])}, reperul {_pc(m['reper'])}"
    return t + f"; {j['verdict']}"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--scrie"]:
        # întâi notificările noi de pe bvb.ro: lista, PDF-urile, citirea (o firmă necitită ar pierde un semnal)
        for pas in (["--lista"], ["--descarca"], ["--citeste"]):
            if conducerea.main(pas) != 0:
                print(f"C1: oprit la {pas[0]}; nimic scris în jurnal")
                return 1
        luna = argv[1] if len(argv) > 1 else luna_incheiata(date.today())
        print(f"C1 pe {luna}: {scrie(luna, date.today())} scrise în jurnal")
        return 0
    if argv[:1] == ["--stare"]:
        print(f"C1: {stare()}")
        return 0
    if argv[:1] == ["--proba"]:
        if REZULTAT.exists():
            print(f"proba s-a rulat deja ({REZULTAT.name}); planul C1: o singură rulare pe trecut")
            return 1
        d = calculeaza()
        d["scris"] = date.today().isoformat()
        REZULTAT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    elif not REZULTAT.exists():
        print("proba nu s-a rulat: py -m mymoneylab.conducerea_c1 --proba")
        return 2
    print(text(json.loads(REZULTAT.read_text(encoding="utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
