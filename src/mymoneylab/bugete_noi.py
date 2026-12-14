"""Bugetele noi ale companiilor din univers, căutate în știrile de pe bvb.ro („Rapoarte și informări”).

De ce (decizia autorului, 15.11.2026, un document de lucru privat): P/E FWD ia bugetele din raportul
brokerul anual, iar un buget aprobat sau rectificat în timpul anului se semnalează de aici, în seara în care apare;
cifra o citește agentul, cu sursa și data. Codul nu citește cifra: numai semnalează.

Sursa: `PAGINA` dă, fără niciun parametru, știrile ultimelor ~6 zile de bursă (probat 15.11.2026: 257 de rânduri,
6–13.11.2026); cererea unei zile anume prin formularul paginii (data, săgețile) a întors aceeași listă de două ori,
deci nu se folosește. O seară pierdută se recuperează la următoarea rulare, cât încape în cele ~6 zile.

Două căi, pe știrile titlurilor din univers:
- titlul pomenește bugetul (`BUGET`): semnalat fără PDF;
- titlul e al unei adunări a acționarilor (`AGA`: hotărâri, convocări, completări de ordine de zi), unde bugetul
  companiilor de stat se aprobă sub un titlu general: se citește textul PDF-ului (primul link, de obicei varianta
  română) și se semnalează dacă îl pomenește.
Ce s-a verificat stă în `CAUTATE`, cu rezultatul; o știre verificată nu se mai descarcă.

Nu acoperă: bugetele publicate sub alt titlu decât cele două căi (de pildă „Raport curent” fără alt cuvânt) și
PDF-urile scanate, fără text; „buget” din textul unei hotărâri poate fi și altceva (o limită de cheltuieli), deci un
semnal se citește, nu se ia drept buget.
"""
import csv
import html
import re
from dataclasses import dataclass
from pathlib import Path

from mymoneylab import istoric_actiuni

PAGINA = "https://www.bvb.ro/FinancialInstruments/SelectedData/CurrentReports"
GAZDA = "https://bvb.ro"
CAUTATE = istoric_actiuni.DOSAR.parent / "bugete_cautate.csv"   # nu lângă prețuri: testele citesc acolo toate `.csv`-urile ca istorice
COLOANE = ("data_ora", "simbol", "titlu", "link", "gasit")    # gasit: „titlu”, „text”, „nu”, „fara text”
BUGET = re.compile(r"buget|\bBVC\b|venituri(lor)?\s+[sșş]i\s+(a\s+)?cheltuieli", re.I)
AGA = re.compile(r"\bAG[AEO]{1,2}[AE]?\b|adun[aă]r|hot[aă]r[aâ]r|convoc|ordin(ea|ii)?\s+de\s+zi", re.I)


@dataclass(frozen=True)
class Stire:
    data_ora: str          # „13.11.2026 18:05”, ca pe pagină
    simbol: str
    titlu: str
    linkuri: tuple[str, ...]


def stiri(pagina: str) -> list[Stire]:
    rez = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S):
        t = re.search(r'<td data-search="([^"]*)"', r)
        d = re.search(r'<td class="text-right">\s*(\d\d\.\d\d\.\d{4} \d{1,2}:\d\d)\s*</td>', r)   # dimineața, ora cu o cifră: „8:30”
        if not (t and d):
            continue
        s = re.search(r'FinancialInstrumentsDetails\.aspx\?s=([A-Z0-9]+)"', r)
        ll = tuple(GAZDA + x if x.startswith("/") else x for x in re.findall(r"class='aLinks'[^>]*href='([^']+)'", r))
        rez.append(Stire(d.group(1), s.group(1) if s else "", html.unescape(t.group(1)).strip(), ll))
    return rez


def citeste_cautate(cale=CAUTATE) -> dict:
    p = Path(cale)
    if not p.exists():
        return {}
    with open(p, newline="", encoding="utf-8") as f:
        return {r["link"]: r for r in csv.DictReader(f)}


def _adauga(randuri: list[dict], cale=CAUTATE) -> None:
    p = Path(cale)
    p.parent.mkdir(parents=True, exist_ok=True)
    nou = not p.exists()
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLOANE, lineterminator="\n")
        if nou:
            w.writeheader()
        w.writerows(randuri)


def text_pdf(continut: bytes) -> str:
    import pymupdf
    with pymupdf.open(stream=continut, filetype="pdf") as d:
        return "\n".join(p.get_text() for p in d)


def cauta(pagina: str, simboluri: set, descarca_pdf, cale=CAUTATE, text=text_pdf) -> tuple[list[dict], list[str]]:
    """Știrile noi ale titlurilor din `simboluri`, pe cele două căi; le adaugă în `cale`. Întoarce (semnalate, erori)."""
    vechi = citeste_cautate(cale)
    noi, erori = [], []
    for s in stiri(pagina):
        if s.simbol not in simboluri or not s.linkuri or s.linkuri[0] in vechi:
            continue
        if BUGET.search(s.titlu):
            gasit = "titlu"
        elif AGA.search(s.titlu):
            try:
                t = text(descarca_pdf(s.linkuri[0]))
            except Exception as ex:          # noqa: BLE001 — un PDF stricat nu oprește celelalte; se reia data viitoare
                erori.append(f"{s.simbol} {s.linkuri[0]}: {type(ex).__name__}: {ex}")
                continue
            gasit = "fara text" if not t.strip() else ("text" if BUGET.search(t) else "nu")
        else:
            continue
        rand = {"data_ora": s.data_ora, "simbol": s.simbol, "titlu": s.titlu, "link": s.linkuri[0], "gasit": gasit}
        noi.append(rand)
        vechi[s.linkuri[0]] = rand
    _adauga(noi, cale)
    return [r for r in noi if r["gasit"] in ("titlu", "text", "fara text")], erori


def ruleaza(simboluri: set, deschizator=None, cale=CAUTATE) -> str:
    """Un rând pentru jurnalul serii: câte știri citite, câte semnalate (cu simbolul) și erorile."""
    from mymoneylab import descarca_bvb
    deschide, brut = (deschizator or descarca_bvb._deschizator)()
    pagina = deschide(PAGINA, None)
    semnalate, erori = cauta(pagina, simboluri, lambda u: brut(u, PAGINA), cale)
    ce = "; ".join(f"{r['simbol']} {r['data_ora']} ({r['gasit']}): {r['titlu']}" for r in semnalate) or "niciunul"
    return (f"bugete: {len(stiri(pagina))} știri citite; semnalate: {ce}"
            + "".join(f" | eroare {e}" for e in erori))
