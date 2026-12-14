"""Jurnalul artefactelor (`SPEC.md`, „Artefactele finale”; principiul 9): de fiecare dată când pagina arată autorului
un artefact pe care el decide (raportul pe o emisiune sau pe „toate”, calculul unui ordin, rezultatul unui exercițiu),
codul scrie pe loc un rând într-un fișier care doar crește, `date/personal/jurnal/artefacte.jsonl` (ignorat de git;
codul îl scrie, agentul nu-l citește).

Un rând JSON pe artefact arătat:
  - `ora`, `fel` (`raport`, `calcul`, `exercitiu`), `cine` (`pagina`: cererea autorului), `cerere` (parametrii ei);
  - `intrari`: ce a intrat în calcul, pe fel (ziua și momentul raportului; cantitatea, prețurile, zilele, profilul de
    cost, cursul BNR al comisionului fix la calcul; exercițiul, emisiunile și titlurile);
  - `date_piata`: amprenta a tot ce e sub `date/piata/` (istoricul, emisiunile, cursurile BNR, calendarul,
    registrul): câte fișiere și un `sha256` peste (calea, `sha256` fișierului) ale tuturor; lista pe fișiere se scrie
    o dată pe amprentă, în `jurnal/amprente/«sha256».json`, ca o schimbare să se poată găsi pe fișier;
  - `commit`: commitul codului cu care a pornit pagina (formulele, profilurile de cost, grila), și `cod_necomis`
    când `src/` avea schimbări necomise la pornire;
  - `iesire_sha256`: amprenta textului arătat; textul, o dată pe amprentă, în `jurnal/iesiri/«sha256».txt`;
  - `acoperire`: ce a trecut și ce nu acoperă — la raport, pe fiecare emisiune, cifrele „calculat”, „refuzat: motivul”
    sau „fără date: motivul”; la calcul, refuzul profitului și variantele cursului; la exercițiu, căderea și dacă
    textul poartă marcajul „netestat”.

Cu commitul, amprenta datelor și cererea, artefactul se poate recalcula; cu amprenta ieșirii, se vede dacă iese la fel.
O eroare de scriere nu oprește pagina: `scrie` întoarce motivul, iar pagina îl arată sub artefact.

Nu acoperă: artefactele scoase din terminal (`py -m mymoneylab.…`), cele din „Seara”, „Forecast”, „Portofoliu” și
fișierele descărcate (xlsx, pdf) — nu sunt cele trei din SPEC, sau sunt aceleași cifre în alt format; verdictul cu
trei stări față de un recalcul independent, pe fiecare cifră (îl dau testele, pe zone, nu pagina la fiecare cerere);
diferența față de nota de confirmare (o dau `confirmari.py` și `jurnal.py`, pe ordinele reale).
"""
import hashlib
import json
import subprocess
import threading
from datetime import datetime
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
DATE = RADACINA / "date" / "piata"
DOSAR = RADACINA / "date" / "personal" / "jurnal"
FISIER = DOSAR / "artefacte.jsonl"
SCRIE = True   # testele îl opresc (`tests/__init__.py`): ar scrie în jurnalul autorului

RAPORT, CALCUL, EXERCITIU = "raport", "calcul", "exercitiu"
_lacat = threading.Lock()



def _git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=RADACINA, capture_output=True, text=True, timeout=20,
                          check=True).stdout.strip()


def _commit_la_pornire() -> tuple:
    """(commitul, dacă `src/` avea schimbări necomise); („necunoscut”, None) fără git."""
    try:
        return _git("rev-parse", "HEAD"), bool(_git("status", "--porcelain", "--", "src"))
    except (OSError, subprocess.SubprocessError):
        return "necunoscut", None


COMMIT, COD_NECOMIS = _commit_la_pornire()


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def amprenta(dosar: Path = DATE) -> tuple:
    """(câte fișiere, sha256 peste toate, {calea: sha256}), citite din nou la fiecare artefact (~0,16 s pe 2.239 de
    fișiere, 8.11.2026). Fără memorie: una după număr, mărime și oră a dat amprenta veche când un fișier s-a schimbat
    cu aceeași mărime în aceeași clipă (`test_artefacte`, o rulare din trei)."""
    dosar = Path(dosar)
    pe = {p.relative_to(dosar).as_posix(): _sha(p.read_bytes())
          for p in sorted(p for p in dosar.rglob("*") if p.is_file())}
    return len(pe), _sha("\n".join(f"{c} {h}" for c, h in pe.items()).encode("utf-8")), pe


def _o_data(cale: Path, continut: str) -> None:
    """Scrie fișierul numai dacă nu există: numele e amprenta conținutului."""
    if not cale.is_file():
        cale.parent.mkdir(parents=True, exist_ok=True)
        cale.write_text(continut, encoding="utf-8")


def rand(fel: str, cerere: dict, intrari: dict, iesire: str, acoperire, *, date_piata: Path = DATE,
         acum: datetime | None = None, amprenta_=None) -> dict:
    """Rândul jurnalului, fără să scrie nimic (pentru teste și pentru `scrie`)."""
    n, total, _ = amprenta_ or amprenta(date_piata)
    return {"ora": (acum or datetime.now()).isoformat(timespec="seconds"), "fel": fel, "cine": "pagina",
            "cerere": cerere, "intrari": intrari, "date_piata": {"fisiere": n, "sha256": total},
            "commit": COMMIT, "cod_necomis": COD_NECOMIS, "iesire_sha256": _sha(iesire.encode("utf-8")),
            "acoperire": acoperire}


def scrie(fel: str, cerere: dict, intrari: dict, iesire: str, acoperire, *, fisier: Path | None = None,
          date_piata: Path = DATE, acum: datetime | None = None) -> str:
    """Adaugă rândul la jurnal; întoarce "" sau motivul pentru care n-a putut (pagina îl arată)."""
    if not SCRIE and fisier is None:
        return ""
    fisier = Path(fisier or FISIER)
    try:
        a = amprenta(date_piata)
        _, total, pe = a
        r = rand(fel, cerere, intrari, iesire, acoperire, date_piata=date_piata, acum=acum, amprenta_=a)
        with _lacat:
            _o_data(fisier.parent / "amprente" / f"{total}.json", json.dumps(pe, ensure_ascii=False, indent=0))
            _o_data(fisier.parent / "iesiri" / f"{r['iesire_sha256']}.txt", iesire)
            fisier.parent.mkdir(parents=True, exist_ok=True)
            with fisier.open("a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
        return ""
    except (OSError, ValueError, TypeError) as ex:
        return f"jurnalul artefactelor n-a scris rândul: {type(ex).__name__}: {ex}"


# --- Ce se scrie, pe fel ---

def _stare(valoare, motiv: str, fara_date: bool = False) -> str:
    if valoare is not None:
        return "calculat"
    return f"{'fără date' if fara_date else 'refuzat'}: {motiv or 'fără motiv scris'}"


def acoperire_raport(r) -> dict:
    """Pe o emisiune (`raport.Raport`): fiecare cifră, „calculat”, „refuzat: …” sau „fără date: …”."""
    return {"pret": f"calculat, din ziua {r.pret.zi}",
            "dobanda": _stare(r.dobanda, r.refuzat),
            "randament": _stare(r.y, r.refuzat),
            "durata": _stare(r.modificata, r.refuzat),
            "curba": _stare(r.curba, r.fara_curba, fara_date=True),
            "registru": _stare(r.registru, "niciun registru de ordine descărcat până la ziua raportului",
                               fara_date=True),
            "editii": f"{len(r.editii)} ediții"}


def intrari_raport(zi, moment, rez, simbol: str) -> dict:
    return {"zi": str(zi), "moment": moment, "simbol": simbol, "emisiuni": len(rez),
            "sursa_pretului": sorted({r.sursa for r in rez})}


def acoperire_calcul(c) -> dict:
    return {"refuz_profit": c.refuz_profit or "", "variante": len(c.variante),
            "profit": "calculat" if any(v.rezultat is not None for v in c.variante) else
            ("refuzat: " + c.refuz_profit if c.refuz_profit else "fără preț de vânzare")}


def _curs(v) -> list:
    return [{"valoare": str(x.valoare), "publicat": str(x.publicat), "regula": x.regula} if hasattr(x, "valoare")
            else {"valoare": str(x), "regula": "dat de autor"} for x in v.curs]


def intrari_calcul(c) -> dict:
    return {"profil": c.profil.cheie, "comision": str(c.profil.comision), "fix_eur": str(c.profil.fix_eur),
            "cantitate": c.cantitate, "pret": str(c.pret),
            "pret_vanzare": None if c.pret_vanzare is None else str(c.pret_vanzare),
            "simbol": None if c.emisiune is None else c.emisiune.simbol,
            "zi": None if c.zi is None else str(c.zi), "zi_vanzare": None if c.zi_vanzare is None else str(c.zi_vanzare),
            "decontare": None if c.decontare is None else str(c.decontare), "dobanda": str(c.dobanda),
            "tinta": None if c.tinta is None else str(c.tinta), "baza": c.baza,
            "curs_bnr": [_curs(v) for v in c.variante]}

