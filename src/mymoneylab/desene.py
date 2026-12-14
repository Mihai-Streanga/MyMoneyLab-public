"""Desenele de mână ale autorului pe graficul paginii companiei și șabloanele graficului (tranșa a doua; propunerea
validată de autor pe 17.11.2026: un document de lucru privat).

Un fișier pe titlu, `date/desene/«SIMBOL».json`: `{"desene": [desen, …]}`. Un desen: `id`, `fel` (`FELURI`),
`puncte` = [[momentul, prețul], …], `culoare` (una din `CULORI`), `facut` (ziua) și, după fel, `prelungita` (linia)
sau `text`. Momentul: ziua (`2026-07-06`) sau, pe 1 zi și 5 zile, ziua și minutul (`2026-11-16T10:35`).

Prețul se ține neajustat, cum era în ziua lui; la citire se înmulțește cu factorul de ajustare al zilei (închiderea
ajustată / închiderea, din `istoric_actiuni`), ca barele graficului: o linie trasă azi rămâne pe aceleași bare după o
împărțire sau după acțiuni gratuite viitoare. Cu pagina se vorbește numai în prețuri de pe ecran (ajustate).

Înainte de „Șterge toate”, fișierul titlului se copiază în `date/desene/copii/«SIMBOL»-inainte-de-stergere-«zi»_«oră».json`
(regula „nimic șters fără copie”).

Șabloanele, în `date/desene/sabloane.json`: `{"implicit": nume sau null, "sabloane": {nume: {cheie: valoare}}}`, cu
cheile cererii graficului din `CHEI_SABLON` (felul, intervalul, scara, indicatorii, panourile, butoanele „Generează”).
Desenele nu intră în șablon: țin prețuri ale unui singur titlu (decizia autorului, 17.11.2026).
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
from datetime import date, datetime
from pathlib import Path

from mymoneylab import istoric_actiuni

DOSAR = Path(__file__).resolve().parents[2] / "date" / "desene"
FELURI = {"linie": 2, "orizontala": 1, "fib": 2, "dreptunghi": 2, "text": 1}     # felul → câte puncte
CULORI = ("#1f5fbf", "#8a3ab0", "#c07a00", "#2a7a3a", "#b0402c", "#1d2733")
IMPLICITE = {"linie": "#1f5fbf", "orizontala": "#8a3ab0", "fib": "#c07a00", "dreptunghi": "#2a7a3a", "text": "#1f5fbf"}
MAX_TEXT, MAX_DESENE, MAX_SABLOANE = 200, 500, 30
CHEI_SABLON = ("felul", "interval", "log", "s", "p", "g")
ID = re.compile(r"[a-z0-9-]{1,40}")
SIMBOL = re.compile(r"[A-Z0-9]{1,12}")


def _simbol(simbol: str) -> str:
    s = (simbol or "").strip().upper()
    if not SIMBOL.fullmatch(s):
        raise ValueError("simbolul nu e simbol")
    return s


def moment(text: str) -> date | datetime:
    """Ziua (`AAAA-LL-ZZ`) sau ziua și minutul (`AAAA-LL-ZZTHH:MM`); altceva dă ValueError."""
    if not isinstance(text, str):
        raise ValueError("momentul lipsește")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return date.fromisoformat(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text):
        return datetime.fromisoformat(text)
    raise ValueError(f"momentul „{text[:30]}” nu e o zi")


def _ziua(m: date | datetime) -> date:
    return m.date() if isinstance(m, datetime) else m


def factori(simbol: str, dosar=istoric_actiuni.DOSAR) -> dict:
    """Ziua → factorul de ajustare (închiderea ajustată / închiderea), pe istoricul titlului; gol fără istoric."""
    try:
        zile = istoric_actiuni.citeste(simbol, dosar)
    except FileNotFoundError:
        return {}
    return {z.data: float(z.inchidere_ajustata / z.inchidere) for z in zile if z.inchidere and z.inchidere_ajustata}


def factor(f: dict, zi: date) -> float:
    """Factorul zilei; o zi fără ședință ia factorul ultimei ședințe de dinainte; înaintea istoricului sau fără el, 1."""
    if zi in f:
        return f[zi]
    inainte = [d for d in f if d <= zi]
    return f[max(inainte)] if inainte else 1.0


def verifica(d: dict) -> dict:
    """Desenul curățat (numai cheile știute), sau ValueError cu motivul. Prețurile rămân cum au venit."""
    if not isinstance(d, dict):
        raise ValueError("desenul nu e un obiect")
    fel = d.get("fel")
    if fel not in FELURI:
        raise ValueError(f"felul „{fel}” nu există")
    puncte = d.get("puncte")
    if not isinstance(puncte, list) or len(puncte) != FELURI[fel]:
        raise ValueError(f"{fel} cere {FELURI[fel]} puncte")
    curat = []
    for p in puncte:
        if not isinstance(p, list) or len(p) != 2:
            raise ValueError("un punct e [momentul, prețul]")
        m, pret = moment(p[0]), p[1]
        if isinstance(pret, bool) or not isinstance(pret, (int, float)) or not math.isfinite(pret) or pret <= 0:
            raise ValueError("prețul unui punct nu e un număr pozitiv")
        curat.append([m.isoformat(timespec="minutes") if isinstance(m, datetime) else m.isoformat(), float(pret)])
    culoare = d.get("culoare") or IMPLICITE[fel]
    if culoare not in CULORI:
        raise ValueError(f"culoarea „{str(culoare)[:20]}” nu e în paletă")
    id_ = d.get("id")
    if not isinstance(id_, str) or not ID.fullmatch(id_):
        raise ValueError("id-ul desenului lipsește sau nu e bun")
    facut = d.get("facut") or date.today().isoformat()
    date.fromisoformat(facut)
    rez = {"id": id_, "fel": fel, "puncte": curat, "culoare": culoare, "facut": facut}
    if fel == "linie":
        rez["prelungita"] = bool(d.get("prelungita"))
    if fel == "text":
        text = d.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("textul e gol")
        rez["text"] = text.strip()[:MAX_TEXT]
    return rez


def _dosar(dosar: Path | None) -> Path:
    """Dosarul dat sau `DOSAR`, citit la fiecare apel (testele îl înlocuiesc)."""
    return Path(dosar) if dosar is not None else DOSAR


def _cale(simbol: str, dosar: Path | None) -> Path:
    return _dosar(dosar) / f"{_simbol(simbol)}.json"


def citeste(simbol: str, dosar: Path | None = None) -> list:
    """Desenele titlului, cu prețurile neajustate, cum sunt în fișier; gol fără fișier."""
    try:
        return json.loads(_cale(simbol, dosar).read_text(encoding="utf-8"))["desene"]
    except FileNotFoundError:
        return []


def _scrie_json(cale: Path, obiect) -> None:
    cale.parent.mkdir(parents=True, exist_ok=True)
    tmp = cale.with_name(f"tmp-{cale.name}")
    tmp.write_text(json.dumps(obiect, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, cale)


def _ajustat(d: dict, f: dict, sens: int) -> dict:
    """Desenul cu prețurile înmulțite (sens 1: din fișier spre ecran) sau împărțite (sens −1) la factorul zilei."""
    return {**d, "puncte": [[m, round(p * factor(f, _ziua(moment(m))) ** sens, 6)] for m, p in d["puncte"]]}


def pentru_grafic(simbol: str, dosar: Path | None = None, f: dict | None = None) -> tuple:
    """Desenele titlului cu prețurile de pe ecran (ajustate ca barele); cele stricate în fișier se lasă deoparte."""
    lista = citeste(simbol, dosar)
    if not lista:
        return ()
    f = factori(_simbol(simbol)) if f is None else f
    rez = []
    for d in lista:
        try:
            rez.append(_ajustat(verifica(d), f, 1))
        except (ValueError, KeyError, TypeError):
            continue
    return tuple(rez)


def schimba(simbol: str, actiune: str, desen: str = "", id_: str = "", dosar: Path | None = None,
            f: dict | None = None, acum: datetime | None = None) -> int:
    """O schimbare cerută de pagină; întoarce câte desene are titlul după ea. `pune`: desenul (JSON, prețuri de pe
    ecran) se adaugă sau îl înlocuiește pe cel cu același id; `sterge`: desenul cu id-ul dat; `sterge_tot`: copia
    fișierului în `copii/`, apoi lista goală."""
    simbol = _simbol(simbol)
    lista = citeste(simbol, dosar)
    if actiune == "pune":
        try:
            d = json.loads(desen)
        except ValueError:
            raise ValueError("desenul nu e JSON") from None
        d = verifica(d)
        f = factori(simbol) if f is None else f
        d = _ajustat(d, f, -1)
        vechi = [i for i, x in enumerate(lista) if x.get("id") == d["id"]]
        if vechi:
            lista[vechi[0]] = d
        elif len(lista) >= MAX_DESENE:
            raise ValueError(f"titlul are deja {MAX_DESENE} de desene")
        else:
            lista.append(d)
    elif actiune == "sterge":
        if not ID.fullmatch(id_ or ""):
            raise ValueError("id-ul desenului lipsește")
        lista = [x for x in lista if x.get("id") != id_]
    elif actiune == "sterge_tot":
        cale = _cale(simbol, dosar)
        if cale.exists():
            acum = acum or datetime.now()
            copie = _dosar(dosar) / "copii" / f"{simbol}-inainte-de-stergere-{acum:%Y-%m-%d_%H.%M.%S}.json"
            copie.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cale, copie)
        lista = []
    else:
        raise ValueError(f"acțiunea „{actiune[:20]}” nu există")
    _scrie_json(_cale(simbol, dosar), {"desene": lista})
    return len(lista)


# --- Șabloanele ---

def _cale_sabloane(dosar: Path | None) -> Path:
    return _dosar(dosar) / "sabloane.json"


def sabloane(dosar: Path | None = None) -> dict:
    """`{"implicit": nume sau None, "sabloane": {nume: {cheie: valoare}}}`; gol fără fișier."""
    try:
        d = json.loads(_cale_sabloane(dosar).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"implicit": None, "sabloane": {}}
    return {"implicit": d.get("implicit"), "sabloane": dict(d.get("sabloane", {}))}


def _nume(nume: str) -> str:
    n = " ".join((nume or "").split())
    if not n or len(n) > 40:
        raise ValueError("numele șablonului lipsește sau are peste 40 de semne")
    return n


def schimba_sablon(actiune: str, nume: str, cerere: str = "", dosar: Path | None = None) -> dict:
    """`salveaza`: cheile din `CHEI_SABLON` ale cererii date (interogarea graficului) sub nume; `sterge`;
    `implicit`: șablonul cu care se deschide orice titlu (nume gol: niciunul). Întoarce șabloanele după schimbare."""
    from urllib.parse import parse_qs
    s = sabloane(dosar)
    if actiune == "implicit" and not (nume or "").strip():
        s["implicit"] = None
    else:
        nume = _nume(nume)
        if actiune == "salveaza":
            q = {k: v[-1] for k, v in parse_qs(cerere, keep_blank_values=True).items() if k in CHEI_SABLON}
            if nume not in s["sabloane"] and len(s["sabloane"]) >= MAX_SABLOANE:
                raise ValueError(f"sunt deja {MAX_SABLOANE} de șabloane")
            s["sabloane"][nume] = q
        elif actiune == "sterge":
            s["sabloane"].pop(nume, None)
            if s["implicit"] == nume:
                s["implicit"] = None
        elif actiune == "implicit":
            if nume not in s["sabloane"]:
                raise ValueError(f"șablonul „{nume}” nu există")
            s["implicit"] = nume
        else:
            raise ValueError(f"acțiunea „{actiune[:20]}” nu există")
    _scrie_json(_cale_sabloane(dosar), s)
    return s


def sablon_implicit(dosar: Path | None = None) -> dict:
    """Cheile șablonului implicit (gol fără el)."""
    s = sabloane(dosar)
    return dict(s["sabloane"].get(s["implicit"], {})) if s["implicit"] else {}
