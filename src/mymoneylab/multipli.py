"""Multiplii într-un singur loc („cifrele firmei”, propunerea 5, validată de autor pe 22.11.2026;
un document de lucru privat): P/E, P/BV, EV/EBITDA și P/S, pe ultimele 12 luni și pe bugetul
anului, unde există buget.

**Ce înseamnă.** Un multiplu spune de câte ori plătești, la prețul de azi, o cifră a firmei: profitul (P/E), averea
netă (P/BV), profitul operațional al întregii firme, cu datoria ei (EV/EBITDA), vânzările (P/S). Mic înseamnă ieftin
față de cifra aceea; nu spune singur dacă e bine (o firmă poate fi ieftină pentru că merge prost).

**O singură cifră pe indicator** (decizia autorului, 16.11.2026): P/E, P/BV și P/E FWD sunt exact cifrele din linia de
sus a fișei (`pagina.cifre_firmei`, din capul primei pagini: raportul cel mai nou sau bvb.ro), EV/EBITDA e rândul 16
al scorului fundamental (aceeași cifră ca în linie). Nou e numai P/S.

**P/S** (prețul față de vânzări) = capitalizarea bvb.ro (aceeași ca la P/E) / veniturile pe ultimele 12 luni, din
perioadele cumulate ale fișei (`pe_trimestre`, ca propunerile 1, 2 și 4; aceeași bază ca P/E-ul): anul întreg, sau
anul trecut + perioada de anul acesta − aceeași perioadă de anul trecut.

**Pe buget** (`bugete-emitenti.csv`): P/E = capitalizarea / profitul net bugetat (P/E FWD, cel din linie); P/S =
capitalizarea / veniturile bugetate, pe rândul pe care îl dă bugetul (`venit_ce`). P/BV și EV/EBITDA n-au pereche pe
buget: bugetul nu dă averea netă de la sfârșitul anului, iar EBITDA bugetat nu e transcris. Capitalizarea e a firmei
listate; un buget pe altă bază (compania singură, când fișa e pe grup) se spune lângă cifră.

**Ce nu acoperă:** cifrele pe 12 luni și cele pe buget au date diferite (raportul cel mai nou, anul întreg bugetat),
iar bugetele firmelor de stat sunt prudente; un P/S pe „veniturile totale” ale bugetului (cu cele financiare) nu se
compară cu cel pe 12 luni, pe veniturile din tabelele fișei.
"""
from dataclasses import dataclass
from decimal import Decimal

from mymoneylab import trimestre as tr


@dataclass(frozen=True)
class Multiplu:
    nume: str
    ce: str                           # în cuvinte obișnuite
    pe_12: float | None
    cum_12: str                       # formula și sursa, sau de ce lipsește
    pe_buget: float | None
    cum_buget: str


def venit_12(cumulate: dict):
    """(veniturile pe ultimele 12 luni, cum s-au socotit, sursele ((text, adresa), …)) din perioadele cumulate
    (`trimestre.pe_12_luni`); None când nu se pot socoti."""
    x = tr.pe_12_luni(cumulate)
    if x is None:
        return None
    v, cum, surse = x
    if len(surse) == 1:
        return v["venit"], cum, surse
    per = {zi: c for zi, c in cumulate.items() if zi[:1].isdigit()}
    c = per[max(per)]
    an, p = int(max(per)[:4]), tr.LUNA[c["luni"]]
    an_t = next(x for z, x in per.items() if int(z[:4]) == an - 1 and x["luni"] == 12)
    acel = next(x for z, x in per.items() if int(z[:4]) == an - 1 and x["luni"] == c["luni"])
    return (v["venit"], f"anul {an - 1} ({_mil(an_t['venit'])}) + {p} {an} ({_mil(c['venit'])}) − {p} {an - 1} "
                        f"({_mil(acel['venit'])})", surse)


def _n(x, z=2) -> str:
    s = f"{float(x):,.{z}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def _mil(lei) -> str:
    return f"{_n(Decimal(lei) / 10**6, 1)} mil."


def calculeaza(c: dict, cumulate: dict, baza_fisei: str, buget=None, fara_buget: str = "") -> tuple:
    """Cele patru rânduri, din cifrele fișei (`c`, `pagina.cifre_firmei`), perioadele cumulate și bugetul anului
    (`bugete.Buget` sau None; `fara_buget`: de ce lipsește, când firma nu publică buget)."""
    cap = c.get("capitalizare")                         # mil. lei, bvb.ro
    cap_t = f"capitalizarea bvb.ro, {_n(cap, 1)} mil. lei ({c.get('bvb_zi', '?')})" if cap else ""
    din = lambda k: (f"din raportul la {c['zi_raport']:%d.%m.%Y}" if c.get(k) == "raport" and c.get("zi_raport")
                     else f"de pe bvb.ro, „Indicatori”, {c.get('bvb_zi', '?')}")
    an = buget.an if buget is not None else None
    if buget is None:
        lipsa_b = fara_buget or "niciun buget aprobat pe anul acesta în date"
    else:
        lipsa_b = ""
    alta_baza = (f"; atenție: bugetul e al {'companiei singure' if buget.baza == 'compania singură' else 'grupului'}, "
                 f"capitalizarea e a firmei listate, iar cifrele pe 12 luni ale fișei sunt ale "
                 f"{'grupului' if baza_fisei == 'grupul' else 'companiei singure'}: nu se compară la virgulă"
                 if buget is not None and buget.baza and buget.baza != baza_fisei else "")

    # P/E
    pe, fwd = c.get("pe"), c.get("pe_fwd")
    pe_12 = (f"capitalizarea / profitul net pe 12 luni al grupului, partea acționarilor companiei listate; {din('pe_din')}"
             if pe is not None else "fără P/E: pierdere pe 12 luni sau capitalizarea lipsește")
    if buget is None:
        pe_b = lipsa_b
    elif buget.profit_net <= 0:
        pe_b = f"bugetul pe {an} prevede pierdere ({_mil(buget.profit_net)} lei): P/E n-are sens"
    elif fwd is None:
        pe_b = "capitalizarea lipsește"
    else:
        pe_b = (f"P/E FWD = {cap_t} / profitul net bugetat pe {an}, {_mil(buget.profit_net)} lei ({buget.baza or 'baza nespusă'})"
                + alta_baza)
    # P/BV
    pbv = c.get("pbv")
    pbv_12 = (f"capitalizarea / averea netă (capitalurile proprii) a acționarilor companiei listate; {din('pbv_din')}"
              if pbv is not None else "fără P/BV: averea netă e negativă sau capitalizarea lipsește")
    pbv_b = lipsa_b or "bugetul nu dă averea netă de la sfârșitul anului"
    # EV/EBITDA
    ev = c.get("fund", {}).get("ev_ebitda")
    r16 = c.get("randuri_f", {}).get(16)
    ev_12 = ((f"(capitalizarea + datoria netă + interesele fără control) / EBITDA pe 12 luni: {r16.cifra}; "
              f"rândul 16 al scorului fundamental ({r16.sursa})") if ev is not None and r16
             else "rândul 16 al scorului fundamental" if ev is not None
             else "fără EBITDA pe 12 luni în fișa firmei" if "fund" in c else "la fișa firmei (scorul fundamental)")
    ev_b = lipsa_b or "EBITDA bugetat nu e transcris în bugete (`bugete-emitenti.csv`)"
    # P/S
    v12 = venit_12(cumulate)
    if not cap:
        ps, ps_12 = None, "capitalizarea lipsește"
    elif v12 is None:
        ps, ps_12 = None, "veniturile pe 12 luni nu se pot socoti din perioadele fișei"
    elif v12[0] <= 0:
        ps, ps_12 = None, "fără venituri pe 12 luni"
    else:
        ps = float(Decimal(str(cap)) * 10**6 / v12[0])
        ps_12 = (f"{cap_t} / veniturile pe 12 luni ({baza_fisei}), {_mil(v12[0])} lei = {v12[1]}; "
                 + "; ".join(s for s, _ in v12[2]))
    if buget is None:
        psb, ps_b = None, lipsa_b
    elif not buget.cifra_afaceri or buget.cifra_afaceri <= 0:
        psb, ps_b = None, "bugetul nu dă veniturile"
    elif not cap:
        psb, ps_b = None, "capitalizarea lipsește"
    else:
        psb = float(Decimal(str(cap)) * 10**6 / buget.cifra_afaceri)
        ps_b = (f"{cap_t} / {buget.venit_ce} bugetate pe {an}, {_mil(buget.cifra_afaceri)} lei "
                f"({buget.baza or 'baza nespusă'})" + alta_baza
                + ("" if buget.venit_ca_pe_fisa else
                   f"; „{buget.venit_ce}” nu e același rând cu veniturile pe 12 luni: P/S pe buget nu se compară cu "
                   "cel pe 12 luni"))
    return (
        Multiplu("P/E", "de câte ori plătești profitul pe un an", pe, pe_12, fwd if buget is not None else None, pe_b),
        Multiplu("P/BV", "de câte ori plătești averea netă a firmei", pbv, pbv_12, None, pbv_b),
        Multiplu("EV/EBITDA", "de câte ori plătești profitul operațional al întregii firme, cu datoria ei", ev, ev_12,
                 None, ev_b),
        Multiplu("P/S", "de câte ori plătești vânzările pe un an", ps, ps_12, psb, ps_b),
    )
