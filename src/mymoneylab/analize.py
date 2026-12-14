"""Analizele fundamentale scrise ca documente, arătate în aplicație (alegerea autorului, 16.11.2026: „b”, un clic pe
simbol pe prima pagină duce direct la analiză; un document de lucru privat).

Textul e unul singur: `docs/«SIMBOL»-analiza-fundamentala.md`; analiza tehnică, la fel, în
`docs/«SIMBOL»-analiza-tehnica.md` (propunerea validată de autor, 17.11.2026). Pagina se face din el la fiecare cerere, deci ce se
schimbă în document se vede pe pagină, fără copii. Azi există numai TGN; o firmă primește analiza când apare
documentul ei.

Convertorul acoperă numai ce folosesc documentele: titlurile `#` și `##`, paragrafele (rândurile rupte se lipesc), listele
cu `- ` și rândurile lor de continuare, listele numerotate `1. ` (numai la început de bloc, ca un rând rupt „2026. …”
să rămână în paragraf), tabelele `|`, linia `---`, `**îngroșat**`, `*cursiv*`, `` `cod` ``, `[text](adresă)` și
`<adresă>`. Altceva (`###`, imagini) iese ca text simplu; testul cere ca fiecare secțiune a
documentului să apară pe pagină.
"""
import html
import re
from pathlib import Path

DOSAR = Path(__file__).resolve().parents[2] / "docs"
FUNDAMENTALA, TEHNICA = "fundamentala", "tehnica"   # `docs/«SIMBOL»-analiza-«fel».md` (tehnica: autorul, 17.11.2026)
NUMAR = re.compile(r"^[−+-]?[\d.,]+%?$")
NUMEROTAT = re.compile(r"^(\d+)\. ")        # „1. ” la început de rând, fără spațiu înainte


def cale(simbol: str, dosar: Path = DOSAR, fel: str = FUNDAMENTALA) -> Path | None:
    """Documentul analizei simbolului (`fel`: FUNDAMENTALA sau TEHNICA), dacă există."""
    if fel not in (FUNDAMENTALA, TEHNICA):
        raise ValueError(f"analiza „{fel}” nu există")
    p = dosar / f"{simbol.upper()}-analiza-{fel}.md"
    return p if re.fullmatch(r"[A-Z0-9]{1,12}", simbol.upper()) and p.is_file() else None


def simboluri(dosar: Path = DOSAR) -> list:
    """Titlurile care au analiza fundamentală gata (documentul lor), în ordinea alfabetică."""
    sufix = "-analiza-fundamentala.md"
    return sorted(s for p in dosar.glob("*" + sufix) if cale(s := p.name[:-len(sufix)], dosar))


def in_linie(t: str) -> str:
    """Textul unui rând, scăpat de HTML, cu îngroșatul, cursivul, codul și adresele."""
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"&lt;(https?://[^\s&]+)&gt;", r'<a href="\1">\1</a>', t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)   # [text](adresă)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)


def _tabel(linii: list) -> str:
    celule = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
    cap, *rest = [celule(r) for r in linii if not re.fullmatch(r"\|?[\s:|-]+\|?", r.strip())]
    td = lambda c: f'<td{" class=nr" if NUMAR.match(c.strip("*")) else ""}>{in_linie(c)}</td>'
    return ("<table class=analiza><thead><tr>" + "".join(f"<th>{in_linie(c)}</th>" for c in cap) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(td(c) for c in r) + "</tr>" for r in rest) + "</tbody></table>")


def in_html(text: str) -> tuple:
    """(titlul, [(ancora, titlul secțiunii)], HTML-ul corpului, fără titlul `#`)."""
    titlu, cuprins, iesire = "", [], []
    para, lista, tabel = [], [], []
    fel = {"eticheta": "ul", "start": 1}    # „ul” pentru `- `, „ol” pentru `1. ` (captura autorului, 8.12.2026)

    def goleste():
        if para:
            iesire.append(f"<p>{in_linie(' '.join(para))}</p>")
            para.clear()
        if lista:
            e = fel["eticheta"]
            start = f' start="{fel["start"]}"' if e == "ol" and fel["start"] != 1 else ""
            iesire.append(f"<{e}{start}>" + "".join(f"<li>{in_linie(' '.join(x))}</li>" for x in lista) + f"</{e}>")
            lista.clear()
        if tabel:
            iesire.append(_tabel(tabel))
            tabel.clear()

    for rand in text.splitlines():
        s = rand.strip()
        if not s:
            goleste()
        elif rand.startswith("# "):
            goleste()
            titlu = s[2:]
        elif rand.startswith("## "):
            goleste()
            ancora = f"s{len(cuprins) + 1}"
            cuprins.append((ancora, s[3:]))
            iesire.append(f'<h2 id="{ancora}">{in_linie(s[3:])}</h2>')
        elif rand.startswith("### "):           # subtitlul, fără loc în cuprins (ieșea text cu „###”, 9.12.2026)
            goleste()
            iesire.append(f"<h3>{in_linie(s[4:])}</h3>")
        elif s == "---":
            goleste()
            iesire.append("<hr>")
        elif s.startswith("|"):
            if para or lista:
                goleste()
            tabel.append(s)
        elif rand.startswith("- "):
            if para or tabel or (lista and fel["eticheta"] != "ul"):
                goleste()
            fel["eticheta"] = "ul"
            lista.append([s[2:]])
        elif (m := NUMEROTAT.match(rand)) and not para:
            if tabel or (lista and fel["eticheta"] != "ol"):
                goleste()
            if not lista:
                fel["eticheta"], fel["start"] = "ol", int(m.group(1))
            lista.append([rand[m.end():].strip()])
        elif lista and rand.startswith("  "):
            lista[-1].append(s)
        else:
            if lista or tabel:
                goleste()
            para.append(s)
    goleste()
    return titlu, cuprins, "".join(iesire)


PE_SCURT = "**Pe scurt, pentru decizie.**"


def parti(text: str) -> tuple:
    """(titlul, HTML-ul „Pe scurt”, HTML-ul introducerii fără „Pe scurt”, [(titlul secțiunii, HTML-ul ei)]), pentru
    pagina companiei (autorul, 16.11.2026): „Pe scurt” sus, secțiunile închise, fiecare la clic."""
    bucati = [[]]
    for rand in text.splitlines():
        if rand.startswith("## "):
            bucati.append([rand])
        else:
            bucati[-1].append(rand)
    intro = "\n".join(bucati[0])
    blocuri = intro.split("\n\n")
    scurt = [b for b in blocuri if b.strip().startswith(PE_SCURT)]
    restul = [b for b in blocuri if not b.strip().startswith(PE_SCURT) and b.strip() not in ("---",)]
    titlu, _, intro_html = in_html("\n\n".join(restul))
    pe_scurt = in_html(scurt[0])[2] if scurt else ""
    sectiuni = []
    for b in bucati[1:]:
        _, cuprins, h = in_html("\n".join(b))
        sectiuni.append((cuprins[0][1], h.split("</h2>", 1)[1]))
    return titlu, pe_scurt, intro_html, sectiuni
