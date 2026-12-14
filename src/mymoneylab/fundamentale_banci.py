"""Averea netă (capitalurile proprii) și profitul net pe ani ale băncilor TLV și BRD, din situațiile financiare anuale
(pentru v2: strategia valorii, `docs/Strategii-actiuni.md`, „Valoarea”). Băncile nu depun formularul Ministerului
Finanțelor (`fundamentale_mf.py`), deci cifrele lor vin din raportul anual, de pe site-ul băncii.

**Sursa** (`SURSE`, găsite pe 8.11.2026). TLV: pagina „Adunarea Generală a Acționarilor” (`AGA_TLV`, `?an=` anul
adunării, care aprobă situațiile anului dinainte), PDF-ul „Situațiile financiare (anuale) individuale și consolidate”.
BRD: arhiva AGA (`AGA_BRD`), PDF-ul „Situațiile financiare anuale individuale și consolidate (IFRS)”. Situațiile sunt
IFRS, în mii de lei, cu coloanele Grup (consolidat) și Banca (individual) alăturate; **se iau cele ale băncii**
(decizia autorului: situațiile individuale, nu ale grupului). Averea netă = „Total capitaluri proprii” (include și
instrumentele de capital AT1, unde există: TLV 2025, 2,53 miliarde de lei); profitul = profitul net al exercițiului.

**Ce se citește** (`citeste_pdf`). Paginile situațiilor se recunosc după titlu, în primele 30 de pagini, fără cuprins,
raportul auditorului și note:
  - bilanțul („poziția financiară”): rândul „Total capitaluri proprii”; 4 cifre (Grup an, an−1; Banca an, an−1) sau 6,
    când anul trecut e retratat (Grup an, an−1, 1 ianuarie an−1; Banca la fel): Banca = prima cifră din a doua jumătate;
  - contul de profit („profitului sau pierderii”): rândul „Profitul (net al) exercițiului / perioadei financiare”,
    4 cifre, la fel;
  - unde bilanțul e o imagine, fără text (BRD 2016 și 2025), averea netă vine din situația modificărilor
    capitalurilor proprii, secțiunea „Banca”: ultima cifră (totalul) a rândului „31 decembrie «an»”.
Pagina se spune ca număr de pagină în fișierul PDF (nu numărul tipărit pe ea).

**Gardianul:**
  0. primul an din capul coloanelor (bilanț, cont de profit) = anul raportului; altfel nu se citește;
  1. raportul anului A, coloana „anul trecut” = raportul anului A−1: o diferență se numără și se arată (o retratare);
     se ia cifra publicată atunci. 8.11.2026: 36 egale din 36;
  2. pe 2023–2025, cifrele = tabelul de text al paginii bvb.ro („Total capitaluri proprii”, „Rezultat net ”, în lei,
     față de mii de lei: diferența sub 1.000 de lei); o diferență oprește, fără fișier scris. 8.11.2026: 12 din 12.

`py -m mymoneylab.fundamentale_banci`: descarcă rapoartele, le citește, verifică și scrie `FISIER`.
"""
import re
from decimal import Decimal

from mymoneylab.fundamentale_mf import AGENT, Cifre, _cu_reincercari, pagina_financiara

AGA_TLV = "https://www.bancatransilvania.ro/relatii-investitori/aga?an={an}"
AGA_BRD = "https://www.brd.ro/despre-brd/investitori-si-actionari/aga-brd/aga-arhiva"
_T = "https://www.bancatransilvania.ro/files/app/media/relatii-investitori/aga/"
_B = "https://www.brd.ro/_files/pdf/"
SURSE = {
    ("TLV", 2016): _T + "2017/Situatii%20Consolidate%20si%20Individuale%20la%2031%20decembrie%202016/"
                        "bt_ifrs_individual_si_consolidat_ro_31.12.2016_final.pdf",
    ("TLV", 2017): _T + "2018/Situatii%20financiare%20Consolidate%20si%20Individuale%20la%2031%20decembrie%202017/"
                        "bt_ifrs_individual_si_consolidat_decembrie_2017.pdf",
    ("TLV", 2018): _T + "2019/Situatii%20financiare%20Consolidate%20si%20Individuale%20la%2031%20decembrie%202018/"
                        "situatiile_financiare_individuale_si_consolidate_la_31_decembrie_2018.pdf",
    ("TLV", 2019): _T + "2020/Situatii%20financiare%20Consolidate%20si%20Individuale%20la%2031%20decembrie%202019/"
                        "5.situatiile_financiare_individuale_si_consolidate_la_31_decembrie_2019.pdf",
    ("TLV", 2020): _T + "2021/Situatii-financiare-Consolidate-si-Individuale-la-31-decembrie-2020/"
                        "Situatiile-financiare-individuale-si-consolidate-la-31-decembrie-2020.pdf",
    ("TLV", 2021): _T + "2022/Situatii-Financiare-Consolidate-si-Individuale-31.12.2021/"
                        "Situatii-financiare-anuale-consolidate-si-individuale-31.12.2021.pdf",
    ("TLV", 2022): _T + "2023/Situatii-Financiare-Consolidate-si-Individuale-31.12.2022/"
                        "Situatii-financiare-anuale-consolidate-si-individuale.pdf",
    ("TLV", 2023): _T + "2024/Situatii-Financiare-Consolidate-si-Individuale-la-31-decembrie-2023/"
                        "Situatii-financiare-anuale-consolidate-si-individuale.pdf",
    ("TLV", 2024): _T + "2025/Situatii-Financiare-Consolidate-si-Individuale-la-31-decembrie-2024/"
                        "Situatii-financiare-anuale-consolidate-si-individuale.pdf",
    ("TLV", 2025): "https://www.bancatransilvania.ro/files/app/media/Relatii-Investitori/Adunare-Generala-Actionari/"
                   "2026/Situatii-Financiare-Consolidate-Individuale-31-decembrie-2025/"
                   "Situatii-financiare-anuale-consolidate-si-individuale.pdf",
    ("BRD", 2016): _B + "2.1%20BRD_IFRS_CONSO_INDIV_2016%20RO%20semnate-2.pdf",
    ("BRD", 2017): _B + "2.1%20BRD_IFRS_CONSO_INDIV_2017%20RO.PDF",
    ("BRD", 2018): _B + "2.1%20Situatii%20financiare%2031.12.2018%20romana%20site.pdf",
    ("BRD", 2019): _B + "170320/BRD_IFRS_Situatii_fin_dec._2019_RO.pdf",
    ("BRD", 2020): _B + "BRD_IFRS_Decembrie_2020_RO.pdf",
    ("BRD", 2021): _B + "BRD_IFRS_Decembrie_31.12.2021_RO.pdf",
    ("BRD", 2022): _B + "2.1%20BRD_IFRS_Decembrie%202022%20RO.pdf",
    ("BRD", 2023): _B + "BRD_IFRS_Decembrie%202023%20RO.pdf",
    ("BRD", 2024): "https://www.brd.ro/sites/default/files/_files/pdf/2.1%20BRD_IFRS_December%202024%20RO.pdf",
    ("BRD", 2025): "https://www.brd.ro/sites/default/files/_files/pdf/pachet%20BRD_IFRS_December%202025%20RO_semnat.pdf",
}
FISIER = __import__("pathlib").Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "fundamentale-banci.json"

_NR = re.compile(r"\(?-?\d{1,3}(?:[.,]\d{3})*\)?|-")
_AN = re.compile(r"20\d\d")
_SARI = re.compile(r"CUPRINS|NOTE LA|AUDITOR")
_BILANT = re.compile(r"POZI[TȚŢ]IEI FINANCIARE")
_CONT = re.compile(r"PROFITULUI SAU PIERDERII")
_MODIFICARI = re.compile(r"MODIFIC[AĂ]RILOR CAPITALURILOR")
_CAPITALURI = re.compile(r"total capitaluri proprii", re.I)
_PROFIT = re.compile(r"profitul? (net )?(al )?(exerci[țţt]iului|perioadei) financiar[ae]?", re.I)


def _mii(x: str) -> Decimal:
    """„1.277.013”, „1,380,384”, „(4,650)” → lei (cifra e în mii)."""
    if x == "-":
        return Decimal(0)
    v = Decimal(re.sub(r"[.,()]", "", x)) * 1000
    return -v if x.startswith("(") or x.startswith("-") else v


def _linii(text: str) -> list:
    return [x for x in (" ".join(y.split()) for y in text.split("\n")) if x]


def _numere(linii: list, j: int) -> list:
    """Cifrele de după eticheta de la `j`, până la primul rând care nu e cifră."""
    nr = []
    for x in linii[j + 1:]:
        if not _NR.fullmatch(x):
            break
        nr.append(x)
    return nr


def _banca(nr: list, simbol: str, ce: str) -> tuple:
    """(anul, anul trecut) din coloanele Banca: a doua jumătate a rândului (4 sau 6 cifre)."""
    if len(nr) not in (4, 6):
        raise ValueError(f"{simbol}: „{ce}”: {len(nr)} cifre {nr}, nu 4 sau 6 (Grup și Banca)")
    h = len(nr) // 2
    return _mii(nr[h]), _mii(nr[h + 1])


def _primul_an(linii: list) -> int | None:
    for x in linii[:60]:
        if _AN.fullmatch(x):
            return int(x)
    return None


def din_pagini(pagini: list, simbol: str, an: int) -> tuple:
    """(Cifre, pagini: {"capitaluri": nr, "profit": nr}) din textele paginilor (1 = prima pagină a PDF-ului)."""
    cap = pr = None
    unde = {}
    modificari = []
    for i, text in enumerate(pagini[:30], start=1):
        L = _linii(text)
        titlu = " ".join(L[:7]).upper()
        if _SARI.search(titlu):
            continue
        if _MODIFICARI.search(titlu):
            modificari.append((i, L))
        for fel, tip_titlu, eticheta in (("capitaluri", _BILANT, _CAPITALURI), ("profit", _CONT, _PROFIT)):
            if fel in unde or not tip_titlu.search(titlu):
                continue
            for j, x in enumerate(L):
                if eticheta.fullmatch(x) if fel == "capitaluri" else eticheta.match(x):
                    if _primul_an(L) != an:
                        raise ValueError(f"{simbol} {an}: pagina {i} are în cap anul {_primul_an(L)}")
                    v, unde[fel] = _banca(_numere(L, j), simbol, x), i
                    if fel == "capitaluri":
                        cap = v
                    else:
                        pr = v
                    break
    if cap is None:                                       # bilanțul e imagine: situația modificărilor capitalurilor
        cap, unde["capitaluri"] = _din_modificari(modificari, simbol, an)
    if pr is None:
        raise ValueError(f"{simbol} {an}: contul de profit nu s-a găsit")
    return Cifre(cap[0], pr[0], cap[1], pr[1]), unde


def _din_modificari(modificari: list, simbol: str, an: int) -> tuple:
    linii, prima, in_banca = [], None, False
    for i, L in modificari:
        for x in L:
            if x == "Banca":
                in_banca = True
            if in_banca:
                if prima is None:
                    prima = i
                linii.append((i, x))
    def rand(a):
        gasite = [k for k, (_, x) in enumerate(linii) if x == f"31 decembrie {a}"]
        if not gasite:
            raise ValueError(f"{simbol} {an}: nici bilanțul, nici rândul „31 decembrie {a}” al băncii")
        k = gasite[-1] if a == an else gasite[0]
        nr = _numere([x for _, x in linii], k)
        if not nr:
            raise ValueError(f"{simbol} {an}: rândul „31 decembrie {a}” fără cifre")
        return _mii(nr[-1]), linii[k][0]
    (v, pagina), (v_inainte, _) = rand(an), rand(an - 1)
    return (v, v_inainte), pagina


def citeste_pdf(cale, simbol: str, an: int) -> tuple:
    import pymupdf
    with pymupdf.open(cale) as d:
        return din_pagini([p.get_text() for p in d], simbol, an)


def tabel_text(pagina: str) -> dict:
    """An → {"capitaluri", "profit"} din tabelul de text al băncii pe bvb.ro (tabul „Informatii financiare”), în lei."""
    from mymoneylab.emisiuni_bvb import _text
    k = pagina.find('id="gvRapFinAnuale"')
    if k < 0:
        return {}
    e = pagina.find("</table>", k)
    randuri = [[_text(x).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
               for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina[k:e], re.S)]
    ani = [int(a) for a in randuri[0][1:]]
    rez = {a: {} for a in ani}
    for r in randuri[1:]:
        cheie = {"Total capitaluri proprii": "capitaluri", "Rezultat net": "profit"}.get(r[0])
        if cheie:
            for a, v in zip(ani, r[1:]):
                if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})*", v):
                    rez[a][cheie] = Decimal(v.replace(".", ""))
    return rez


def potrivire_an_cu_an(cifre: dict) -> tuple:
    """(câte egale, diferențele) între coloana „anul trecut” a anului A și raportul anului A−1 (gardianul 1)."""
    egale, dif = 0, []
    for (s, a), c in sorted(cifre.items()):
        p = cifre.get((s, a - 1))
        if p is None:
            continue
        for ce, acum, atunci in (("capitaluri", c.capitaluri_inainte, p.capitaluri), ("profit", c.profit_inainte,
                                                                                         p.profit)):
            if acum == atunci:
                egale += 1
            else:
                dif.append((s, a - 1, ce, atunci, acum))
    return egale, dif


def verifica_tabel(cifre: dict, tabele: dict) -> int:
    """Gardianul 2: câte cifre egale (sub 1.000 de lei diferență); o diferență oprește."""
    n = 0
    for s, t in tabele.items():
        for a, d in t.items():
            c = cifre.get((s, a))
            for ce, v in d.items():
                if c is None:
                    continue
                if abs(v - getattr(c, ce)) >= 1000:
                    raise ValueError(f"{s} {a}: {ce} {getattr(c, ce)} în raport, {v} în tabelul de text bvb.ro")
                n += 1
    return n


def citeste_tot(surse=SURSE):
    """(cifre, pagini, tabele) — descarcă fiecare PDF într-un dosar temporar al lui."""
    import tempfile
    import urllib.request
    cifre, pagini = {}, {}
    with tempfile.TemporaryDirectory(prefix="tmp-banci-") as dosar:
        for (s, a), adresa in sorted(surse.items()):
            b = _cu_reincercari(lambda: urllib.request.urlopen(
                urllib.request.Request(adresa, headers={"User-Agent": AGENT}), timeout=180).read())
            cale = f"{dosar}/{s}_{a}.pdf"
            with open(cale, "wb") as fo:
                fo.write(b)
            cifre[(s, a)], pagini[(s, a)] = citeste_pdf(cale, s, a)
    tabele = {s: tabel_text(_cu_reincercari(pagina_financiara, s)) for s in sorted({s for s, _ in surse})}
    return cifre, pagini, tabele


def scrie(cifre: dict, pagini: dict, tabele: dict, citit, cale=FISIER) -> tuple:
    import json
    from pathlib import Path
    egale, dif = potrivire_an_cu_an(cifre)
    n = verifica_tabel(cifre, tabele)
    d = {"sursa": [AGA_TLV, AGA_BRD], "citit": citit.isoformat(),
         "nota": "Lei (rapoartele: mii de lei); situațiile individuale ale băncii; profitul net cu semn; pagina = "
                 "pagina din fișierul PDF. Formula și gardianul: fundamentale_banci.py.",
         "cifre": [{"simbol": s, "an": a, "capitaluri": str(c.capitaluri), "profit": str(c.profit),
                    "pagina_capitaluri": pagini[(s, a)]["capitaluri"], "pagina_profit": pagini[(s, a)]["profit"],
                    "pdf": SURSE[(s, a)]} for (s, a), c in sorted(cifre.items())],
         "an_cu_an": {"egale": egale, "diferite": [{"simbol": s, "an": a, "ce": ce, "publicat": str(x),
                                                    "un_an_mai_tarziu": str(y)} for s, a, ce, x, y in dif]},
         "tabel_bvb": {"egale": n}}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return egale, dif, n


def incarca(cale=FISIER) -> dict:
    """(simbol, an) → Cifre (fără anul trecut)."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("cifre"):
        raise ValueError(f"{cale}: lipsesc sursa sau cifrele")
    return {(x["simbol"], x["an"]): Cifre(Decimal(x["capitaluri"]), Decimal(x["profit"])) for x in d["cifre"]}


def main(argv) -> int:
    from datetime import date
    cifre, pagini, tabele = citeste_tot()
    egale, dif, n = scrie(cifre, pagini, tabele, date.today())
    print(f"{len(cifre)} rapoarte citite; an cu an: {egale} egale, {len(dif)} diferite; tabelul bvb.ro: {n} egale")
    for (s, a), c in sorted(cifre.items()):
        p = pagini[(s, a)]
        print(f"  {s} {a}: averea netă {c.capitaluri / 10**6:,.0f} mil. lei (p. {p['capitaluri']}), "
              f"profitul {c.profit / 10**6:,.0f} mil. lei (p. {p['profit']})")
    for s, a, ce, x, y in dif:
        print(f"  diferit {s} {a} {ce}: publicat {x}, un an mai târziu {y}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
