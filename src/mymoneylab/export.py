"""Exportul rapoartelor ca fișier (ideea autorului): raportul pe o emisiune, tabelul pe „toate” și
portofoliul (cererea autorului, 4.11.2026), în Excel (.xlsx) sau PDF. Pornit din pagină, la „/rapoarte” (`pagina.py`).

- **Excel**: scris din biblioteca standard (`zipfile` și SpreadsheetML: o foaie, celule cu text în ele, fără tabel
  partajat de șiruri). Celulele sunt textul din `raport.text`, `raport.randuri_tabel`, neschimbat;
  un număr în forma românească („98,2050”, „+0,780”, „−0,27”, „82%”) devine număr, cu formatul care dă înapoi
  aceleași zecimale, semnul și procentul; zilele („29.10”, „17.09.2027”) rămân text. Un număr încadrat („(206,48 lei)”,
  „2 titluri”, „× 100,1003”) e tot număr, cu paranteza, unitatea sau semnul în format, ca celula să arate același text.
  Rândurile fluxurilor din raportul unei emisiuni se despart pe coloane. Portofoliul (macheta 4, cererea autorului
  din 4.11.2026): capul pe două rânduri, grupurile unite peste coloanele lor, și o cifră pe celulă — „A (B)” devine
  două coloane, A și „(B)” (`tabele_grupate`).
- **PDF**: HTML-ul paginii (aceleași funcții), tipărit de Chrome sau Edge fără fereastră (`--headless
  --print-to-pdf`), cu un profil temporar, șters după, ca să nu atingă browserul deschis al autorului.

Nu are cifre și nici formule proprii: le pune în alt fel de fișier.
"""
import re
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from mymoneylab import raport

_NUMAR = re.compile(r"([+−-]?)(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(%?)")
_FLUX = re.compile(r" {5}(ziua |\d\d\.\d\d\.\d{4} |Σ )")
_SECTIUNE = re.compile(r"\d(?:–\d)?\. [^:]*:.*")
# semnele bid-ului („*”: fără bid, ultimul preț; „‹”: bid-ul cere mai puțin decât ai) intră în format, ca text,
# altfel celula ar fi text, aliniată la stânga (autorul, 18.11.2026)
_INCADRAT = re.compile(r"(\(|· |× )?(.+?)( lei| titluri|\*|‹)?(\))?")
_DESPARTIRI = (re.compile(r"(.+?) (\(.+\).*)"), re.compile(r"(.+?) (· .+)"), re.compile(r"(.+?) (× .+)"))


@dataclass(frozen=True)
class Rand:
    celule: tuple
    fel: str = ""          # "titlu", "cap" (antetul tabelului), "grup" (capul de deasupra lui), "sec" (secțiunea
    indent: int = 0        # numerotată), "fisa" (eticheta, cifra, explicația, deasupra tabelului), "" (text sau date)
    uneste: tuple = ()     # (prima, ultima) coloană a fiecărei celule unite


def numar(text: str):
    """(valoarea, formatul Excel) pentru un număr scris ca în raport, și încadrat: „(206,48 lei)”, „2 titluri”,
    „× 100,1003”, „· 45%”; încadrarea intră în format, ca text. Altfel None."""
    m = _INCADRAT.fullmatch(text.strip())
    if not m:
        return None
    inainte, miez, unitate, inchis = m.groups()
    if (inainte == "(") != bool(inchis):
        return None
    n = _numar(miez)
    if n is None or not (inainte or unitate or inchis):
        return n
    lit = lambda x: f'"{x}"' if x else ""
    sectiuni = n[1].split(";")
    if len(sectiuni) == 1 and inainte and n[0] < 0:      # minusul în paranteză, nu în fața ei: „(−9,99 lei)”
        sectiuni.append("-" + sectiuni[0])
    return n[0], ";".join(lit(inainte or "") + s + lit((unitate or "") + (inchis or "")) for s in sectiuni)


def _numar(text: str):
    m = _NUMAR.fullmatch(text)
    if not m:
        return None
    semn, intreg, zec, procent = m.groups()
    v = Decimal(intreg.replace(".", "") + ("." + zec if zec else ""))
    if semn in ("−", "-"):
        v = -v
    # cu punct la mii pe pagină, și în Excel (B26): „#,##0”; Excel îl arată după setările regionale ale lui
    baza = ("#,##0" if "." in intreg else "0") + ("." + "0" * len(zec) if zec else "") + ("%" if procent else "")
    if procent:
        v = v / 100
    if semn == "+":
        return v, f"+{baza};-{baza};+{baza}"
    if semn and v == 0:          # „−0,00”: zero, scris cu minus
        return v, f"{baza};-{baza};-{baza}"
    return v, baza


# --- Ce intră în fiecare fișier ---

def randuri_text(linii) -> list:
    """Liniile unui raport text: secțiunile, indentarea, fluxurile pe coloane (de la B)."""
    rez = []
    for x in linii:
        if _FLUX.match(x):
            rez.append(Rand(("", *re.split(r"\s{2,}", x.strip()))))
        elif _SECTIUNE.fullmatch(x):
            rez.append(Rand((x,), "sec"))
        else:
            n = len(x) - len(x.lstrip(" "))
            rez.append(Rand((x.strip(),), indent=2 if n >= 5 else 1 if n >= 3 else 0))
    return rez


def emisiune(r) -> tuple:
    """(numele foii, rândurile) pentru raportul pe o emisiune."""
    return r.simbol, randuri_text(raport.text(r))


def _legenda(titlu, linii) -> list:
    return [Rand(()), Rand((titlu,), "sec")] + [Rand((x,), indent=1) for x in linii]


def toate(zi, rez) -> tuple:
    randuri, refuzate = raport.randuri_tabel(rez)
    foaie = [Rand((raport.titlu_tabel(zi, rez),), "titlu"), Rand(("", *raport.COLOANE), "cap")]
    foaie += [Rand((str(i), *c)) for i, (r, c) in enumerate(randuri, 1)]
    if refuzate:
        foaie += _legenda("Refuzate", [f"{r.simbol} refuzat — {r.refuzat}" for r in refuzate])
    return "toate", foaie + _legenda("Formulele:", [*raport.LEGENDA, f"Calendarul: {raport.NOTA_CALENDAR}."])


def tabele(nume: str, titlu: str, sectiuni, legenda, inainte=()) -> tuple:
    """(numele foii, rândurile) pentru o pagină de tabele: titlul, rândurile de „înainte” (eticheta, valoarea,
    explicația: o fișă, rândurile „fisa”, a căror explicație curge peste celulele goale), apoi fiecare secțiune
    (titlul ei sau "", capul, rândurile de celule), apoi formulele."""
    foaie = [Rand((titlu,), "titlu")] + [Rand(tuple(x), "fisa") for x in inainte]
    for sec, cap, randuri in sectiuni:
        foaie += [Rand(())] + ([Rand((sec,), "sec")] if sec else [])
        foaie += [Rand(tuple(cap), "cap")] + [Rand(tuple(r)) for r in randuri]
    return nume, foaie + _legenda("Formulele:", legenda)


def _desparte(text: str):
    """(A, completarea) pentru „A (B)”, „A · B”, „A × B”; altfel None. Mai multe ordine („…; …”) rămân întregi."""
    if "; " in text:
        return None
    for r in _DESPARTIRI:
        m = r.fullmatch(text)
        if m:
            return m.groups()
    return None


def tabele_grupate(nume: str, titlu: str, banda, sectiuni, legenda, completari=None) -> tuple:
    """(numele foii, rândurile) pentru o pagină cu capul grupat (macheta 4): titlul, banda [(eticheta, valoarea,
    completarea)] pe trei rânduri, apoi fiecare secțiune (titlul, grupurile [(grupul, coloanele)], rândurile), apoi
    formulele. O coloană în care vreo celulă are completare („A (B)”, „A · B”, „A × B”) devine două: A, apoi
    completarea; capul completării e paranteza din capul coloanei, sau `completari[coloana]`."""
    completari = completari or {}
    foaie = [Rand((titlu,), "titlu"), Rand(()), Rand(tuple(b[0] for b in banda), "cap"),
             Rand(tuple(b[1] for b in banda)), Rand(tuple(b[2] for b in banda))]
    for sec, grupuri, randuri in sectiuni:
        coloane = [c for _, cc in grupuri for c in cc]
        cel = lambda r, j: r[j] if j < len(r) else ""
        despart = [any(_desparte(cel(r, j)) for r in randuri) for j in range(len(coloane))]
        sus, jos, uneste, rr = [], [], [], [[] for _ in randuri]
        j = 0
        for g, cc in grupuri:
            inceput = len(jos)
            for c in cc:
                if despart[j]:
                    jos += list(_desparte(c) or (c, completari.get(c, "")))
                    for k, r in enumerate(randuri):
                        rr[k] += list(_desparte(cel(r, j)) or (cel(r, j), ""))
                else:
                    jos.append(c)
                    for k, r in enumerate(randuri):
                        rr[k].append(cel(r, j))
                j += 1
            sus += [g] + [""] * (len(jos) - inceput - 1)
            if g and len(jos) - inceput > 1:
                uneste.append((inceput, len(jos) - 1))
        foaie += [Rand(()), Rand((sec,), "sec"), Rand(tuple(sus), "grup", uneste=tuple(uneste)),
                  Rand(tuple(jos), "cap")] + [Rand(tuple(r)) for r in rr]
    return nume, foaie + _legenda("Formulele:", legenda)


# --- Excel ---

_NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
_NS_R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _coloana(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


class _Stiluri:
    def __init__(self):
        self.formate, self.xf = {}, [(0, 0, 0, 0, 0)]     # xf: (numFmtId, aldin, indent, alinierea, margini)

    def id(self, format_=None, aldin=False, indent=0, centru=False, margini=False, dreapta=False) -> int:
        """`centru`: capul grupului; `dreapta`: „—” din tabel, în dreptul cifrelor."""
        nf = 0 if format_ is None else self.formate.setdefault(format_, 164 + len(self.formate))
        k = (nf, int(aldin), indent, 1 if centru else 2 if dreapta else 0, int(margini))
        if k not in self.xf:
            self.xf.append(k)
        return self.xf.index(k)

    def xml(self) -> str:
        nf = "".join(f'<numFmt numFmtId="{i}" formatCode="{escape(f, {chr(34): "&quot;"})}"/>'
                     for f, i in self.formate.items())
        xf = []
        for n, a, i, c, m in self.xf:
            x = f'<xf numFmtId="{n}" fontId="{a}" fillId="0" borderId="{m}" xfId="0"'
            x += ' applyNumberFormat="1"' if n else ""
            x += ' applyFont="1"' if a else ""
            x += ' applyBorder="1"' if m else ""
            al = (f' indent="{i}"' if i else "") + {0: "", 1: ' horizontal="center"', 2: ' horizontal="right"'}[c]
            xf.append(x + (f' applyAlignment="1"><alignment{al}/></xf>' if al else "/>"))
        xf = "".join(xf)
        return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet {_NS}>'
                f'<numFmts count="{len(self.formate)}">{nf}</numFmts>'
                '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
                '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
                '<fills count="2"><fill><patternFill patternType="none"/></fill>'
                '<fill><patternFill patternType="gray125"/></fill></fills>'
                '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
                + "<border>" + "".join(f'<{l} style="thin"><color rgb="FF9FB0C6"/></{l}>'
                                       for l in ("left", "right", "top", "bottom")) + "<diagonal/></border></borders>"
                '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                f'<cellXfs count="{len(self.xf)}">{xf}</cellXfs></styleSheet>')


def _foaie(randuri, stiluri) -> str:
    latimi = {}
    linii, unite = [], []
    # tabelele primesc margini subțiri pe fiecare celulă, și pe cele goale, ca grila să n-aibă goluri (autorul,
    # 18.11.2026: „la exporturile în Excel unde e tabel pune margini, așa arată mai îngrijit”): un tabel începe la
    # capul lui („grup” sau „cap”) și ține cât rândurile de date de sub el, până la primul rând gol sau de alt fel
    tabel = 0
    for nr, rd in enumerate(randuri, 1):
        unite += [f"{_coloana(a)}{nr}:{_coloana(b)}{nr}" for a, b in rd.uneste]
        if rd.fel in ("grup", "cap"):
            tabel = max(len(rd.celule), tabel if rd.fel == "cap" else 0)
        elif rd.fel != "" or not rd.celule:
            tabel = 0
        margini = bool(tabel)
        celule = []
        for j in range(max(len(rd.celule), tabel)):
            text = rd.celule[j] if j < len(rd.celule) else ""
            ref = f"{_coloana(j)}{nr}"
            if text == "":
                if margini:
                    celule.append(f'<c r="{ref}" s="{stiluri.id(margini=True, centru=rd.fel == "grup")}"/>')
                continue
            aldin = rd.fel in ("titlu", "cap", "grup", "sec") or (rd.fel == "fisa" and j == 0)
            # „fisa”: rândurile de deasupra tabelului, eticheta (aldin), cifra, explicația
            eticheta = rd.fel == "fisa" and j == 0
            n = numar(text) if rd.fel in ("", "fisa") and len(rd.celule) > 1 and not eticheta else None
            if n:
                celule.append(f'<c r="{ref}" s="{stiluri.id(n[1], aldin, margini=margini)}"><v>{format(n[0], "f")}</v></c>')
            else:
                s = stiluri.id(None, aldin, rd.indent, rd.fel == "grup", margini, margini and rd.fel == "" and text == "—")
                celule.append(f'<c r="{ref}" t="inlineStr" s="{s}"><is><t xml:space="preserve">{escape(text)}'
                              f'</t></is></c>')
            # fișa de deasupra tabelului: explicațiile curg spre dreapta, peste celulele goale, fără să lățească
            # coloanele tabelului (autorul, 18.11.2026: banda le lățea, iar coloanele din dreapta ieșeau din ecran)
            if len(rd.celule) > 1 and rd.fel != "grup" and not (rd.fel == "fisa" and j > 0 and not n):
                latimi[j] = max(latimi.get(j, 0), len(text))
        linii.append(f'<row r="{nr}">{"".join(celule)}</row>')
    cols = "".join(f'<col min="{j + 1}" max="{j + 1}" width="{min(w, 40) + 2}" customWidth="1"/>'
                   for j, w in sorted(latimi.items()))
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet {_NS} {_NS_R}>'
            + (f"<cols>{cols}</cols>" if cols else "") + f'<sheetData>{"".join(linii)}</sheetData>'
            + (f'<mergeCells count="{len(unite)}">' + "".join(f'<mergeCell ref="{u}"/>' for u in unite)
               + "</mergeCells>" if unite else "") + "</worksheet>")


def xlsx(nume: str, randuri) -> bytes:
    """Un fișier .xlsx cu o foaie."""
    nume = re.sub(r"[\[\]:*?/\\]", "-", nume)[:31]
    stiluri = _Stiluri()
    foaie = _foaie(randuri, stiluri)
    b = BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-'
                   'officedocument.spreadsheetml.worksheet+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.styles+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook {_NS} {_NS_R}><sheets>'
                   f'<sheet name="{escape(nume)}" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'worksheet" Target="worksheets/sheet1.xml"/>'
                   '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", foaie)
        z.writestr("xl/styles.xml", stiluri.xml())
    return b.getvalue()


# --- PDF ---

TIPAR = """
@page { size: A4 landscape; margin: 10mm; }
body { background: #fff; font-size: 11px; }
main { padding: 0; max-width: none; }
th { position: static; }
th, td { padding: 1px 4px; }
a { color: inherit; text-decoration: none; }
th a, td a { border: 0; color: inherit; }
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
table, .foaie { box-shadow: none; }
table.poz { table-layout: auto; }   /* pe A4 culcat, coloanele egale ar ieși de ~52 px: pozițiile, după conținut */
/* Prima pagină pe A4 culcat (autorul, 16.11.2026: „nu arată bine la total, sus și jos”): coloanele după conținut,
   cifrele întregi, fără „…”; casetele de sus, cu literele mai mici, ca textul să rămână în ele. */
table.pp { table-layout: auto; font-size: 10px; }
table.pp th { font-size: 9px; letter-spacing: 0; padding: 4px 3px; }
table.pp td { padding: 3px 4px; overflow: visible; white-space: nowrap; }
.banda.sus.pp, .banda.sus.pp.acasa { padding: 8px 10px; } .banda.sus.pp .casete, .banda.sus.pp.acasa .casete { gap: 8px; }
.banda.sus.pp .caseta, .banda.sus.pp.acasa .caseta { padding: 7px 8px 8px; }
.banda.sus.pp .caseta .et { font-size: 9.5px; } .banda.sus.pp .caseta b, .banda.sus.pp.acasa .caseta b { font-size: 15px; }
.banda.sus.pp .caseta .c, .banda.sus.pp.acasa .caseta .c { font-size: 9.5px; }
.banda.sus.pp .caseta b .pc, .banda.sus.pp.acasa .caseta b .pc { font-size: 12px; white-space: nowrap; }
/* procentul lui P/L CONT, sub sumă: lângă ea, caseta ieșea din bandă (autorul, 18.11.2026, captura PDF-ului) */
.banda.sus.pp.acasa .caseta b .pc { display: block; }
/* Linia de pe fișă (autorul, 21.11.2026): fără bara de derulare; ce nu încape iese pe rândul de text de dedesubt
   (`pagina.IN_TEXT_TIPAR`) */
.linia-standard { overflow: visible; } .linia-standard table { font-size: 10px; } .linia-standard td { padding: 1px 2px; }
table.ponderi { font-size: 11px; } table.ponderi th, table.ponderi td { padding: 3px 6px; }
/* Pagina companiei în PDF (autorul, 17.11.2026: „graficul se strică și sunt capitole care au doar titlul jos pe o
   pagină”): un titlu nu rămâne singur la capătul paginii; graficul stă întreg pe o pagină, fără butoanele lui (în PDF
   nu se apasă nimic); un rând de tabel nu se rupe. */
h1, h2, h3, h4, summary { break-after: avoid; break-inside: avoid; }
tr, .caseta { break-inside: avoid; }
.gt { break-inside: avoid; }
.gt .rand2, .gt .rand3, .gt-unelte, .gt-jos, .gt-gasite, .gt input, button, select, form.fisier,
.dreapta .buton { display: none !important; }
"""


def pdf(html_: str, browser: Path, asteapta: float = 60) -> bytes:
    """HTML-ul, tipărit de Chrome sau Edge fără fereastră; profilul și fișierele temporare se șterg după."""
    d = Path(tempfile.mkdtemp(prefix="tmp-mymoneylab-pdf-"))
    try:
        (d / "raport.html").write_text(html_, encoding="utf-8")
        iesire = d / "raport.pdf"
        r = subprocess.run([str(browser), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={d / 'profil'}", f"--print-to-pdf={iesire}",
                            (d / "raport.html").as_uri()], capture_output=True, timeout=asteapta,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not iesire.is_file() or not iesire.read_bytes().startswith(b"%PDF"):
            raise RuntimeError(f"{browser.name} n-a scris PDF-ul (codul {r.returncode})")
        return iesire.read_bytes()
    finally:
        shutil.rmtree(d, ignore_errors=True)
