"""Raportul pe o emisiune sau pe „toate” (SPEC, „Cum se vede că merge”, pasul 3): fiecare cifră cu formula ei.

Nu are formule proprii: compune modulele, pe datele până la ziua raportului inclusiv (implicit, cea mai nouă
zi din istoricul lipit), numai emisiunile din 2025 încoace, în lei, piața REGT:
  - prețul: închiderea ultimei zile cu tranzacții până la ziua raportului, ca în `clasament.py` (scos, eticheta git `inainte-de-curatenie`);
    decontarea: T+2 din ziua raportului (`zile_bursa.py`);
  - dobânda acumulată și prețul brut: `dobanda.py`; randamentul până la scadență: `randament.py`;
  - durata Macaulay și cea modificată, cu fluxurile actualizate rând cu rând: `durata.py`;
  - lichiditatea la suma autorului (`lichiditate.SUMA`), cu mărimea emisiunii: `lichiditate.py`, pe fereastra până la ziua raportului; registrul de ordine, cel mai
    nou până la ziua raportului (`registru.py`): diferența bid-ask și costul cantității prin registru;
  - poziția față de curbă: `curba.py`, pe curba din ziua prețului, cu decontarea acelei zile (curba ia
    numai emisiunile tranzacționate în ziua ei; un preț vechi nu intră);
  - efectul edițiilor noi: `durata.py`, pe fiecare ediție începută până la ziua raportului.
Numai după închidere: varianta „după deschidere” (pe descărcarea de dimineață, oprită în etapa A) a ieșit la cererea
autorului, 18.11.2026 („scoatem”), cu coloana „momentul”; codul ei, în git, înainte de commitul care o scoate.
Calendarul: faptele zilei, din `calendar_studiu.py`. Raportul nu dă verdicte și nici recomandări; pragurile nu
sunt alese (datoria 11).

`py -m mymoneylab.raport SIMBOL [AAAA-LL-ZZ]`: raportul pe o emisiune.
`py -m mymoneylab.raport [toate] [AAAA-LL-ZZ]`: tabelul pe toate, după randament, cu formulele în legendă.
"""
import re
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from mymoneylab import (calendar_studiu, costuri, curba, dobanda, durata, emisiuni, istoric_bvb,
                        istoric_lipit, lichiditate, randament, registru, zile_bursa)
from mymoneylab.forma import cu_de, zi_ro
from mymoneylab.exercitiu_sub_piata import zile_bursa_reg

INCHIDERE = "inchidere"         # momentul raportului în jurnalul artefactelor (`artefacte.intrari_raport`): numai acesta
NOTA_CALENDAR = ("faptele zilei (luna, cuponul următor și data lui de referință, ediția, sărbătoarea) în raportul "
                 "fiecărei emisiuni; factorii candidați rămân o ipoteză, netestată")


@dataclass(frozen=True)
class PeEditie:
    editie: emisiuni.Editie
    grup: durata.Grup | None          # None: emisiunile ediției nu sunt încă în emisiuni.json
    precedent: durata.Grup | None
    efect: durata.Efect | None        # None: emisiunea n-are rând în ediția aceasta


@dataclass(frozen=True)
class Raport:
    simbol: str
    listare: emisiuni.Listare
    zi: date                          # ziua raportului
    decontare: date
    pret: istoric_bvb.Zi              # ultima zi cu tranzacții pe REGT până la ziua raportului
    sursa: str
    perioada: dobanda.Perioada | None
    dobanda: Decimal | None
    y: Decimal | None
    fluxuri: list                     # [(ziua, t_k, fluxul, VP_k)] la y
    macaulay: Decimal | None
    modificata: Decimal | None
    refuzat: str                      # motivul, când dobânda sau randamentul refuză
    lichiditate: lichiditate.Lichiditate
    cantitate: int                    # titlurile cumpărate cu suma în ziua prețului
    curba: tuple | None               # (ziua, Curba, Abatere, câte emisiuni) sau None
    fara_curba: str
    majorat: bool
    editii: list                      # [PeEditie]
    calendar: calendar_studiu.Fapte   # faptele zilei raportului
    registru: registru.Registru | None = None   # cel mai nou registru de ordine până la ziua raportului

    @property
    def brut(self) -> Decimal | None:
        return None if self.dobanda is None else self.pret.inchidere + self.dobanda


def ziua_cea_mai_noua(istorice) -> date:
    return max(z.zi for i in istorice.values() for z in zile_bursa_reg(i))


def rapoarte(zi: date | None = None, numai=None, dosar=istoric_bvb.DOSAR) -> tuple:
    """(ziua raportului, [Raport] pe emisiunile cu cel puțin o zi pe REGT până atunci)."""
    lista, calendar = emisiuni.din_2025(emisiuni.incarca()), zile_bursa.incarca()
    toate = {s: istoric_lipit.incarca(s, dosar) for s in istoric_lipit.simboluri(dosar) if s in lista}
    zi = zi or ziua_cea_mai_noua(toate)
    pana = zi
    istorice = {s: i for s, i in ((s, istoric_lipit.pana_la(i, pana)) for s, i in toate.items())
                if zile_bursa_reg(i)}
    # seriile „+1 p.” (pentru donatori, la emisiune) ies din listă (autorul, 18.11.2026: „eu nu pot să cumpăr alea,
    # că nu sunt donator; scoatem titlurile respective de peste tot”); curba le folosește în continuare prețurile
    majorate = curba.cupon_majorat(lista)
    alese = ([s for s in sorted(istorice) if s not in majorate] if numai is None
             else [s for s in numai if s in istorice and s not in majorate])
    if numai is not None and len(alese) != len(numai):
        raise ValueError(f"fără istoric pe REGT până la {zi_ro(zi)}, sau nu e o emisiune din 2025 în lei, "
                         f"fără seriile „+1 p.” pentru donatori: "
                         f"{sorted(set(numai) - set(alese))}")
    decontare = calendar.decontare(zi)
    comision = costuri.incarca_profiluri()[lichiditate.PROFIL].comision
    lichide = {l.simbol: l for l in lichiditate.lichiditate(lichiditate.SUMA, dosar, pana_la=pana)}
    preturi = {s: zile_bursa_reg(istorice[s])[-1] for s in alese}
    surse = {s: sursa_istoric(istorice[s].sursa) for s in alese}
    pe_zi, _ = curba.puncte_pe_zile(dosar, numai_zilele={p.zi for p in preturi.values()})
    curbe_, fara = curba.curbe(pe_zi)
    pe_editii = _editii(zi, lista, istorice, calendar)
    editii_ = emisiuni.editii()
    rezultat = []
    for s in alese:
        e, z = lista[s].emisiune, preturi[s]
        try:
            per, dob = dobanda.perioada(e, decontare), dobanda.dobanda_acumulata(e, decontare)
            y = randament.randament(e, z.inchidere, decontare)
            flux = durata.valori_prezente(e, y, decontare)
            _, mac, dm = durata.durata_modificata(e, y, decontare)
            refuzat = ""
        except ValueError as ex:
            per = dob = y = mac = dm = None
            flux, refuzat = [], str(ex)
        poz, motiv = None, ""
        if z.zi in fara:
            motiv = f"fără curbă în {zi_ro(z.zi)}: {fara[z.zi]}"
        elif all(p.simbol != s for p in pe_zi.get(z.zi, [])):
            motiv = f"randamentul închiderii din {zi_ro(z.zi)} e refuzat, deci emisiunea nu e pe curba zilei"
        else:
            c = curbe_[z.zi]
            a, = [a for a in curba.abateri(pe_zi[z.zi], c, lista) if a.punct.simbol == s]
            poz = (z.zi, c, a, len(pe_zi[z.zi]))
        editii = [PeEditie(ed, g, prec, next((x for x in rez if x.simbol == s), None))
                  for ed, g, prec, rez in pe_editii]
        rezultat.append(Raport(s, lista[s], zi, decontare, z, surse[s], per, dob, y, flux, mac, dm,
                               refuzat, lichide[s], lichiditate.cantitate(z, lichiditate.SUMA, comision), poz,
                               motiv, s in majorate, editii, calendar_studiu.fapte(e, zi, calendar, editii_),
                               registru.ultimul(s, zi, dosar)))
    return zi, rezultat


def _editii(zi, lista, istorice, calendar) -> list:
    """[(ediția, grupul, precedentul, [Efect])] pe edițiile a căror zi de referință e până la ziua raportului."""
    grupuri_, rezultat = durata.grupuri(lista), []
    for ed in emisiuni.editii():
        if ed.inceput - timedelta(days=durata.ZILE_INAINTE) > zi:
            continue
        i = durata.grupul_editiei(ed, grupuri_)
        if i is None:
            rezultat.append((ed, None, None, []))
            continue
        g, prec = grupuri_[i], (grupuri_[i - 1] if i else None)
        rezultat.append((ed, g, prec, durata.efecte(ed, g, prec, lista, istorice, calendar)[0]))
    return rezultat


def _n(x, z=2, semn=False) -> str:
    if x is None:
        return "—"
    x = round(x, z) or abs(x) * 0       # fără „−0,00”
    # punct la mii, virgulă la zecimale, ca BVB și restul paginii (B26, auditul din 11.11.2026: „8000,00 lei” lângă
    # „8.292,71” pe același rând)
    t = f"{x:+,.{z}f}" if semn else f"{x:,.{z}f}"
    return t.replace(",", " ").replace(".", ",").replace(" ", ".").replace("-", "−")


def _p(x) -> str:
    """Un factor într-o înmulțire: negativul, în paranteză."""
    return f"({_n(x, 4)})" if x < 0 else _n(x, 4)


def _plus(x) -> str:
    """Un termen într-o sumă: „+ 0,3549”, „− 1,4003”."""
    return ("− " if x < 0 else "+ ") + _n(abs(x), 4)


def sursa_istoric(sursa: str) -> str:
    """Sursa istoricului, în cuvinte (B25: pe ecran fără căi de fișier): fișierul xlsx descărcat de autor de pe bvb.ro
    și descărcările zilnice ale aplicației, câte au intrat; altă formă rămâne cum e."""
    if not re.search(r"\.(xlsx|html)\b", sursa):
        return sursa
    m = re.search(r"\((\d+) fișiere\)$", sursa)
    n = int(m.group(1)) if m else len(sursa.split(" + "))
    xlsx = ".xlsx" in sursa
    parti = (["fișierul descărcat de tine"] if xlsx else []) + ([_de(n - xlsx, "descărcări zilnice")] if n - xlsx else [])
    return f"istoricul de pe bvb.ro ({' și '.join(parti)})"


def _de(n: int, cuvant: str) -> str:
    """„46 de emisiuni”, „9 emisiuni”: `forma.cu_de`."""
    return cu_de(n, cuvant)


def _de_mii(n: int, cuvant: str) -> str:
    """Ca `_de`, cu punctul miilor: „3.178.072 de titluri”."""
    return _de(n, cuvant).replace(str(n), _n(n, 0), 1)


def _lei(x: Decimal) -> str:
    """Valoarea zilei, cum o scrie BVB: punct la mii, virgulă la bani."""
    return f"{x:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def text(r: Raport) -> list:
    e, z, l = r.listare.emisiune, r.pret, r.lichiditate
    rez = [f"Raportul pe {r.simbol}, {_pe_datele(r)}. Fără verdicte și fără recomandări.",
           f"Emisiunea: cuponul {_n(e.cupon)}% din nominalul de {_n(e.nominal, 0)} lei, emisă {zi_ro(e.emisa)}, scadența "
           f"{zi_ro(e.scadenta)}, listată {zi_ro(r.listare.listare)} (lista emisiunilor de pe bvb.ro)"
           + ("; „+1 p.”: cuponul cu 1 punct peste o emisiune cu aceeași scadență." if r.majorat else "."),
           f"Decontarea: {zi_ro(r.decontare)} = {zi_ro(r.zi)} + {zile_bursa.ZILE_DECONTARE} zile de bursă (T+2, calendarul BVB).",
           "",
           f"1. Prețul: {_n(z.inchidere, 4)} lei pe titlu = "
           + f"închiderea din {zi_ro(z.zi)} pe REGT ({_de(z.volum, 'titluri')}, {_de(z.tranzactii, 'tranzacții')})"
           + f". Sursa: {r.sursa}."]
    if z.zi != r.zi:
        rez.append(f"   Emisiunea nu s-a tranzacționat în {zi_ro(r.zi)}: prețul e cel din ultima ei zi.")
    if r.refuzat:
        rez += [f"2–4. Dobânda, randamentul, durata: refuzate — {r.refuzat}."]
    else:
        p = r.perioada
        if p.fara_cupon:
            zile = (p.cupon - r.decontare).days
            rez.append(f"2. Dobânda acumulată: {_n(r.dobanda, 4)} lei = −{_n(e.cupon_lei, 4)} × {zile} / "
                       f"{p.zile} (după data de referință: −cuponul în lei × zilele de la decontare până "
                       f"la plata din {zi_ro(p.cupon)} / {p.zile}); nerotunjită.")
        else:
            zile = (r.decontare - p.inceput).days
            rez.append(f"2. Dobânda acumulată: {_n(r.dobanda, 4)} lei = {_n(e.cupon_lei, 4)} × {zile} / "
                       f"{p.zile} (cuponul în lei × zilele de la {zi_ro(p.inceput)} până la decontare / "
                       f"{p.zile}); nerotunjită.")
        # proba fără agent (8.11.2026): autorul a citit-o ca dobânda lui
        rez.append("   E dobânda titlului, nu a ta: " + (
            "după data de referință cuponul îl primește cine ținea titlul atunci, deci cumpărătorul de acum plătește "
            "mai puțin" if p.fara_cupon else
            f"de la {'emisiune' if p.inceput == e.emisa else 'ultimul cupon'} ({zi_ro(p.inceput)}), oricine l-ar fi "
            "ținut; cumpărătorul i-o plătește "
            "vânzătorului în prețul brut și o primește înapoi la cupon")
            + ". Cât ai câștigat tu din cupon de când deții: în Portofoliu, „dobânda ta”.")
        rez += [f"   Prețul brut: {_n(r.brut, 4)} = {_n(z.inchidere, 4)} {_plus(r.dobanda)}.",
                f"3. Randamentul până la scadență: y = {_n(r.y, 4)}% = rata la care Σ flux_k / (1 + y)^t_k = "
                f"prețul brut, t_k = zilele de la decontare / {dobanda.ZILE_AN} (ani compuși).",
                f"4. Durata Macaulay: D = Σ t_k × VP_k / Σ VP_k = {_n(sum(t * v for _, t, _, v in r.fluxuri), 4)}"
                f" / {_n(sum(v for *_, v in r.fluxuri), 4)} = {_n(r.macaulay, 4)} ani.",
                f"   Durata modificată: Dm = D / (1 + y) = {_n(r.macaulay, 4)} / {_n(1 + r.y / 100, 6)} = "
                f"{_n(r.modificata, 4)}.",
                f"   Fluxurile, la y: VP_k = flux_k / (1 + y)^t_k.",
                f"     {'ziua':10s} {'t_k':>7s} {'flux_k':>9s} {'VP_k':>9s} {'t_k × VP_k':>11s}"]
        for zi_, t, flux, v in r.fluxuri:
            rez.append(f"     {zi_ro(zi_)} {_n(t, 4):>7s} {_n(flux, 2):>9s} {_n(v, 4):>9s} {_n(t * v, 4):>11s}")
        rez.append(f"     {'Σ':10s} {'':>7s} {'':>9s} {_n(sum(v for *_, v in r.fluxuri), 4):>9s} "
                   f"{_n(sum(t * v for _, t, _, v in r.fluxuri), 4):>11s}")
    acopera = "acoperă" if z.volum >= r.cantitate else "nu acoperă"
    rez += [f"5. Lichiditatea la {lichiditate.SUMA_TEXT} de lei: cantitatea din {zi_ro(z.zi)} = ⌊suma / (Valoare / Volum × "
            f"(1 + comisionul))⌋ = ⌊{lichiditate.SUMA_TEXT} / ({_lei(z.valoare)} / {_n(z.volum, 0)} × 1,001)⌋ = "
            f"{_de(r.cantitate, 'titluri')}; volumul zilei, {_n(z.volum, 0)}, {acopera} cantitatea.",
            f"   Fereastra {zi_ro(l.inceput)} – {zi_ro(l.sfarsit)}, {_de(l.zile_bursa, 'zile de bursă')}: cu tranzacții "
            f"{l.zile_cu_tranzactii}; volumul median {_n(l.volum_median, 1)} titluri (mediana pe zilele cu "
            f"tranzacții); zilele cu volumul ≥ cantitatea zilei {l.zile_acoperite} din {l.zile_bursa} "
            f"({_n(Decimal(100) * l.zile_acoperite / l.zile_bursa, 0)}%); cea mai lungă pauză "
            f"{_de(l.pauza_maxima, 'zile de bursă')}.",
            f"   Mărimea emisiunii: {_de_mii(l.emise, 'titluri')} emise × {_de_mii(int(l.nominal), 'lei')} = {_de_mii(int(l.marime), 'lei')} "
            f"(pagina BVB a emisiunii); în fereastră s-a schimbat {_n(l.schimbat_din_emisiune, 1)}% din ea "
            f"(volumul total, {_n(l.volum_total, 0)}, din titlurile emise).",
            "   Volumul spune cât s-a schimbat, nu cât stătea în registrul de ordine. Pragul nu e ales încă: îl alegi tu, din cifre."]
    rez += _text_registru(r)
    if r.curba is None:
        rez.append(f"6. Poziția față de curbă: {r.fara_curba}.")
    else:
        zi_c, c, a, n = r.curba
        f1, f2 = curba.incarcari(a.punct.durata)
        rez += [f"6. Poziția față de curba din {zi_ro(zi_c)} (Nelson-Siegel, λ = {_n(curba.LAMBDA, 4)} pe an, pe "
                f"{_de(n, 'emisiuni')} la închidere, t între {_n(c.t_min)} și {_n(c.t_max)} ani; decontarea {zi_ro(a.punct.decontare)}):",
                f"   y(t) = b0 + b1 × f1(t) + b2 × f2(t), f1 = (1 − e^(−λt)) / (λt), f2 = f1 − e^(−λt); la t = "
                f"{_n(a.punct.durata, 4)} ani: {_n(c.b0, 4)} {_plus(c.b1)} × {_n(f1, 4)} {_plus(c.b2)}"
                f" × {_n(f2, 4)} = {_n(a.pe_curba, 4)}%.",
                f"   Abaterea: randamentul închiderii − y(t) = {_n(a.punct.randament, 4)} − {_n(a.pe_curba, 4)} = "
                f"{_n(a.puncte, 4, True)} puncte (pozitivă: peste curbă).",
                f"   În lei pe titlu: prețul la y(t) − închiderea = {_n(a.punct.pret + a.lei, 4)} − {_n(a.punct.pret, 4)} = "
                f"{_n(a.lei, 4, True)} (pozitivă: costă mai puțin decât l-ar pune curba)."]
        if a.punct.randament != r.y and r.y is not None:
            rez.append(f"   Randamentul de aici diferă de cel de la 3 ({_n(r.y, 4)}%) numai prin decontare.")
    rez.append(f"7. Efectul edițiilor noi, la prima ordine: estimat = −Dm × Δ / 100 × prețul brut, în lei pe titlu; "
               f"observat = prețul mediu − prețul mediu de referință (ultima zi cu tranzacții până la "
               f"{_de(durata.ZILE_INAINTE, 'zile')} înaintea subscrierii).")
    inainte = [pe for pe in r.editii if r.listare.listare > pe.editie.inceput - timedelta(days=durata.ZILE_INAINTE)]
    if inainte:
        rez.append(f"   Edițiile {zi_ro(inainte[0].editie.inceput)} … {zi_ro(inainte[-1].editie.sfarsit)}: ziua lor de referință e "
                   f"înainte de listarea din {zi_ro(r.listare.listare)}.")
    for pe in r.editii[len(inainte):]:
        rez += _text_editie(pe, r.simbol)
    rez += ["8. Calendarul (fapte; factorii candidați rămân o ipoteză, netestată):",
            *calendar_studiu.text_fapte(r.calendar),
            "",
            "Nu acoperă: costul ordinului și break-even-ul (le dă Calculatorul); jurnalul rapoartelor arătate se scrie "
            "numai pentru raportul deschis în pagină."]
    return rez


def _pasi(x: registru.Executie) -> str:
    return " + ".join(f"{v} × {_n(p, 4)}" for p, v in x.pasi)


def _text_registru(r: Raport) -> list:
    """Secțiunea 5, registrul de ordine: diferența bid-ask și ordinul de `r.cantitate` titluri prin registru."""
    g = r.registru
    if g is None:
        return [f"   Registrul de ordine: nedescărcat pentru {r.simbol} până la {zi_ro(r.zi)} (se descarcă din 02.11.2026)."]
    rez = [f"   Registrul de ordine din {zi_ro(g.zi)}, seara, după închidere (pagina emisiunii de pe bvb.ro, primele {len(g.niveluri)} niveluri)"]
    if g.mijloc is None:
        return [rez[0] + ": fără " + ("bid (niciun cumpărător)" if g.bid is None else "ask (niciun vânzător)")
                + "; diferența și costul nu se calculează."]
    n0 = next(n for n in g.niveluri if n.bid is not None), next(n for n in g.niveluri if n.ask is not None)
    rez[0] += (f": bid (cel mai bun preț de cumpărare) {_n(g.bid, 4)} ({_de(n0[0].bid_vol, 'titluri')}), "
               f"ask (cel mai bun preț de vânzare) {_n(g.ask, 4)} "
               f"({_de(n0[1].ask_vol, 'titluri')}); diferența = ask − bid = {_n(g.diferenta, 4)} lei, "
               f"{_n(g.diferenta_pc, 3)}% din mijloc, (bid + ask) / 2 = {_n(g.mijloc, 5)}.")
    for parte, pe in ((registru.CUMPARARE, "ask"), (registru.VANZARE, "bid")):
        x = registru.prin_registru(g, r.cantitate, parte)
        if not x.executat:
            rez.append(f"   {_de(r.cantitate, 'titluri')} la {parte}: niciun titlu pe {pe}.")
            continue
        partial = "" if x.complet else (f"; cele {len(g.niveluri)} niveluri au numai {x.executat} din "
                                        f"{r.cantitate} titluri, restul nu e în registrul descărcat")
        rez.append(f"   {_de(r.cantitate, 'titluri')} la {parte}, pe {pe}: {_pasi(x)} = {_n(x.valoare, 4)} lei, prețul mediu "
                   f"{_n(x.pret_mediu, 4)}; costul față de mijloc = |valoarea − titlurile × mijlocul| = "
                   f"|{_n(x.valoare, 4)} − {x.executat} × {_n(g.mijloc, 5)}| = {_n(x.cost, 4)} lei, "
                   f"{_n(x.cost_pc, 3)}% din titlurile × mijlocul{partial}.")
    rez.append("   Registrul arată ce stătea la un moment, nu ce va sta la ședința ordinului; sub nivelul "
               f"{len(g.niveluri)} și ordinele ascunse nu se văd.")
    return rez


def _text_editie(pe: PeEditie, simbol: str) -> list:
    ed = f"   Ediția {zi_ro(pe.editie.inceput)} … {zi_ro(pe.editie.sfarsit)}"
    if pe.grup is None:
        return [f"{ed}: dobânzile ei nu sunt în date (nicio emisiune emisă în {_de(durata.ZILE_EMITERE, 'zile')} după "
                f"subscriere în lista emisiunilor)."]
    x = pe.efect
    if x is None:
        return [f"{ed}: {simbol} n-are rând (fără tranzacții în cele {_de(durata.VECHIME, 'zile')} până la "
                f"referință, sau randament refuzat)."]
    nou = durata.interpoleaza(pe.grup.dobanzi, x.durata)
    rez = [f"{ed}, referința {zi_ro(x.zi_ref)}, prețul mediu {_n(x.pret, 4)}, y {_n(x.y, 4)}%, Dm {_n(x.modificata, 4)}, "
           f"prețul brut {_n(x.brut, 4)}:"]
    if x.delta_editie is None:
        rez.append("     Δ ediție: ediția precedentă nu e în date.")
    else:
        vechi = durata.interpoleaza(pe.precedent.dobanzi, x.durata)
        rez.append(f"     Δ ediție = dobânda ediției la t − a celei precedente = {_n(nou, 4)} − {_n(vechi, 4)} = "
                   f"{_n(x.delta_editie, 4, True)} p.; estimat −{_n(x.modificata, 4)} × {_p(x.delta_editie)} / 100 "
                   f"× {_n(x.brut, 4)} = {_n(x.estimat(x.delta_editie), 4, True)} lei.")
    rez.append(f"     Δ y = dobânda ediției la t − y = {_n(nou, 4)} − {_n(x.y, 4)} = {_n(x.delta_randament, 4, True)} p.; "
               f"estimat {_n(x.estimat(x.delta_randament), 4, True)} lei.")
    lipsa = f" (—: fără tranzacții în cele {_de(durata.VECHIME, 'zile')} până atunci, sau încă nu)" if None in x.observat else ""
    rez.append("     Observat: la începutul subscrierii " + ", la sfârșit ".join(
        _n(o, 4, True) for o in x.observat[:2]) + f", la {_de(durata.ZILE_DUPA, 'zile')} după "
        f"{_n(x.observat[2], 4, True)} lei{lipsa}.")
    return rez


LEGENDA = (
    "Emisă: ziua în care statul a scos titlul (ziua emiterii), aniversarea scadenței cel mult egală cu ziua listării "
    "(lista emisiunilor de pe bvb.ro); ani = pe câți ani a fost emis, anul scadenței − anul emiterii.",
    "Preț: prețul fără dobândă al ultimei tranzacții (închiderea) din ultima zi cu tranzacții pe REGT până la ziua "
    "raportului (ziua ei alături).",
    "Dobânda: dobânda strânsă de la ultima plată anuală, pe care o plătești peste preț (dobânda acumulată), pe titlu: "
    "cuponul în lei × zilele de la ultima plată până la decontare / zilele perioadei de cupon, 365 sau 366 când "
    "cuprinde 29 februarie (după data de referință, −cuponul × zilele până la plată / aceleași zile).",
    "y: cât câștigi pe an dacă cumperi la prețul acesta și ții titlul până la capăt (randamentul până la scadență): "
    "rata la care Σ flux_k / (1 + y)^t_k = prețul + dobânda, t_k = zile / 365.",
    "Dm: cu câte procente se mișcă prețul dacă dobânzile din piață se schimbă cu 1 punct (durata modificată): "
    "D / (1 + y), cu D = Σ t_k × VP_k / Σ VP_k.",
    f"Vol. med.: câte titluri se schimbă într-o zi obișnuită cu tranzacții (volumul median); acoperă: în câte zile s-a "
    f"schimbat cel puțin cât ai cumpăra tu, zilele cu volumul ≥ ⌊{lichiditate.SUMA_TEXT} / (Valoare / Volum × "
    "1,001)⌋, din zilele de bursă ale ferestrei.",
    "B-a %: cât de departe e cel mai mic preț cerut de vânzători de cel mai mare oferit de cumpărători (diferența din "
    "registrul de ordine): (ask − bid) / mijloc × 100, bid = cel mai bun preț de cumpărare, ask = cel mai bun preț de "
    "vânzare, mijlocul = (bid + ask) / 2; registrul cel mai nou până la ziua "
    "raportului (seara, după închidere). „—”: registrul n-are cumpărători sau n-are vânzători, deci nu e o diferență.",
    f"Reg. lei: cât plătești peste prețul din mijloc dacă iei suma ta pe loc, de la vânzătorii care așteaptă: costul "
    f"cumpărării cantității de la {lichiditate.SUMA_TEXT} de lei prin registru, pe nivelurile ask: "
    "|Σ preț × titluri − titlurile × mijlocul|, în lei; „parțial”: cele 5 niveluri n-au toată cantitatea.",
    "Curba: cât câștigă titlul pe an peste (+) sau sub (−) ce e obișnuit pentru anii lui: abaterea = randamentul "
    "închiderii − y(t) pe curba Nelson-Siegel din ziua prețului, în puncte; în lei, prețul la y(t) − închiderea "
    "(+: titlul costă mai puțin decât l-ar pune curba).",
    "Ediția: cât ar fi trebuit să se miște prețul la ultima ediție nouă (estimat) și cât s-a mișcat (observat); "
    "ultima ediție cu rând pentru emisiune; estimat = −Dm × Δ ediție / 100 × prețul brut de referință; "
    "observat = prețul mediu la începutul subscrierii − cel de referință, lei pe titlu.",
)


COLOANE = ("simbol", "emisă", "ani", "scadența", "preț", "ziua", "dobânda", "y %", "Dm", "vol.med.", "acoperă",
           "b-a %", "reg. lei", "curba p.", "lei", "ediția", "est.", "obs.")
STANGA = ("simbol", "emisă", "scadența")     # coloanele aliniate la stânga; restul, cifre, la dreapta


def _pe_datele(r: Raport) -> str:
    return f"pe datele până la {zi_ro(r.zi)} inclusiv"


def titlu_tabel(zi: date, rapoarte_) -> str:
    return (f"Raportul pe toate, {_pe_datele(rapoarte_[0])}, decontare {zi_ro(rapoarte_[0].decontare)}; după "
            f"randament. Fără verdicte și fără recomandări; raportul pe fiecare emisiune arată fiecare cifră cu calculul ei.")


def randuri_tabel(rapoarte_) -> tuple:
    """([(Raport, celulele pe COLOANE)] după randament, [Raport refuzat]): aceleași cifre în terminal și în pagină."""
    cu_y = sorted((r for r in rapoarte_ if r.y is not None), key=lambda r: r.y, reverse=True)
    randuri = []
    for r in cu_y:
        l = r.lichiditate
        ab = r.curba[2] if r.curba else None
        ultima = next((pe for pe in reversed(r.editii) if pe.efect is not None), None)
        ed = (f"{ultima.editie.inceput:%m.%y}", _n(ultima.efect.estimat(ultima.efect.delta_editie), 2, True),
              _n(ultima.efect.observat[0], 2, True)) if ultima else ("—", "—", "—")
        e = r.listare.emisiune
        randuri.append((r, (r.simbol, zi_ro(e.emisa), str(emisiuni.ani(e)), zi_ro(e.scadenta), _n(r.pret.inchidere, 4),
                            f"{r.pret.zi:%d.%m}", _n(r.dobanda, 4), _n(r.y, 3), _n(r.modificata), _n(l.volum_median, 1),
                            _n(Decimal(100) * l.zile_acoperite / l.zile_bursa, 0) + "%", *_registru_celule(r),
                            _n(ab.puncte if ab else None, 3, True), _n(ab.lei if ab else None, 2, True)) + ed))
    return randuri, [r for r in rapoarte_ if r.y is None]


def _registru_celule(r: Raport) -> tuple:
    g = r.registru
    if g is None or g.mijloc is None:
        return "—", "—"
    x = registru.prin_registru(g, r.cantitate)
    return _n(g.diferenta_pc, 2), _n(x.cost, 2) if x.complet else "parțial"


def tabel(zi: date, rapoarte_) -> list:
    latimi = (7, 10, 3, 10, 9, 5, 8, 6, 5, 8, 7, 6, 8, 8, 6, 6, 6, 6)
    al = ["" if c in STANGA else ">" for c in COLOANE]
    cap = " ".join(f"{c:{a}{w}s}" for c, a, w in zip(COLOANE, al, latimi))
    rez = [titlu_tabel(zi, rapoarte_), f"{'':3s}{cap}"]
    randuri, refuzate = randuri_tabel(rapoarte_)
    for i, (r, c) in enumerate(randuri, 1):
        rez.append(f"{i:2d} " + " ".join(f"{x:{a}{w}s}" for x, a, w in zip(c, al, latimi))
                   + ("  +1 p." if r.majorat else ""))
    for r in refuzate:
        rez.append(f"   {r.simbol:7s} refuzat — {r.refuzat}")
    rez += ["", "Formulele:"] + [f"  {f}" for f in LEGENDA] + [f"  Calendarul: {NOTA_CALENDAR}."]
    return rez


def main(argv) -> int:
    zi = next((date.fromisoformat(a) for a in argv if a[:1].isdigit()), None)
    simboluri = [a for a in argv if not a[:1].isdigit() and a != "toate"]
    zi, rez = rapoarte(zi, simboluri or None)
    linii = tabel(zi, rez) if not simboluri else [x for r in rez for x in text(r) + [""]][:-1]
    print("\n".join(linii))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
