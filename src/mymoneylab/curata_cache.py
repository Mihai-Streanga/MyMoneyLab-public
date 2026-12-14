"""Ce se descarcă se ține numai cât e folosit (regula autorului, 8.12.2026: „pe viitor, dacă se descarcă ceva, se ia
din el ce e nevoie; dacă nu se mai refolosește, trebuie șters automat”).

De ce: `date/cache/` ajunsese la 7,2 GB (un document de lucru privat), aproape tot documentele firmelor
descărcate pentru fișe (PDF-uri, paginile lor făcute imagini, textul scos), pe care codul nu le citește: cifrele luate
din ele stau deja în fișierele urmărite, cu sursa lângă ele.

Regula, în cod:
- în `date/cache/` rămâne numai ce e în `PASTRATE`: ce citește codul (fără dată de expirare; testul cere ca numele să
  apară în `src/`, în afara modulului acesta) și ce e încă în lucru, cu motiv și dată de expirare;
- orice altă intrare de pe primul nivel se șterge când cel mai nou fișier din ea e mai vechi de `GRATIE_ZILE` zile:
  timp pentru o fișă lucrată în două sesiuni; după aceea, ce trebuia luat din document a fost luat;
- o intrare din `PASTRATE` cu data trecută se tratează ca una nelistată (deci se șterge, după grație);
- la fel, temporarele `tmp-*` din rădăcina depozitului (`CLAUDE.md`: „Orice temporar se numește `tmp-*`”), afară de cele
  pe care le folosește codul (`PASTRATE_RADACINA`).

Rulează singur seara, la începutul descărcării programate (`descarca_bvb --seara`), și scrie în jurnalul descărcărilor
numai când a șters ceva. De mână: `py -m mymoneylab.curata_cache` (șterge), `--proba` (spune ce ar șterge),
`--fara-gratie` (șterge și ce e mai nou de `GRATIE_ZILE`; folosit o dată, la curățenia din 8.12.2026).

Nu acoperă: ce se descarcă în afara lui `date/cache/` (de pildă `date/piata/`, citite de cod); ștergerea e definitivă,
nu în Coș (documentele sunt publice, se iau din nou de la sursă: adresa e scrisă lângă cifre).
"""
import shutil
import sys
import time
from datetime import date
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
CACHE = RADACINA / "date" / "cache"
GRATIE_ZILE = 14

# nume de pe primul nivel din `date/cache/` → (de ce rămâne, până când; None = cât timp îl citește codul)
PASTRATE = {
    "buletine-lunare-bvb": ("buletinele lunare BVB, citite de `indici_bvb` și `bursa_intreaga`", None),
    "calendar_bvb.json": ("calendarul financiar bvb.ro, rescris la fiecare citire (`rezultate_la_zi`)", None),
    "indicatori_bvb.json": ("indicatorii bvb.ro, rescriși la fiecare citire (`indicatori_bvb`)", None),
    "tranzactii": ("copia locală a tranzacțiilor din API, citită de studiul zilei și de conducere", None),
}

# temporarele `tmp-*` din rădăcină pe care le folosește codul: rămân (aceeași formă ca `PASTRATE`)
PASTRATE_RADACINA = {
    "tmp-conducerea-pdf": ("PDF-urile notificărilor conducerii, citite lunar de `conducerea` (C1); fără ele, se iau din nou", None),
    "tmp-sintetic": ("datele sintetice ale instanțelor de probă (`sintetic`)", None),
    "tmp-audit-stare.json": ("starea auditului, pentru bara lui (o unealtă de lucru privată)", None),
}


def _marime(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def _ultima_schimbare(p: Path) -> float:
    if p.is_file():
        return p.stat().st_mtime
    return max((f.stat().st_mtime for f in p.rglob("*") if f.is_file()), default=p.stat().st_mtime)


def de_sters(cache: Path = CACHE, azi: date | None = None, gratie: int = GRATIE_ZILE, acum: float | None = None,
             radacina: Path | None = RADACINA) -> list:
    """[(intrarea, mărimea în octeți)] care se șterg: nelistate sau expirate, neatinse de `gratie` zile; în `cache`,
    orice intrare; în `radacina`, numai `tmp-*`."""
    azi, acum = azi or date.today(), acum if acum is not None else time.time()
    zone = [(sorted(cache.iterdir()) if cache.is_dir() else [], PASTRATE)]
    if radacina is not None and radacina.is_dir():
        zone.append((sorted(radacina.glob("tmp-*")), PASTRATE_RADACINA))
    iesire = []
    for p, pastrate in ((p, z) for intrari, z in zone for p in intrari):
        motiv = pastrate.get(p.name)
        if motiv and (motiv[1] is None or motiv[1] >= azi):
            continue
        if acum - _ultima_schimbare(p) < gratie * 86400:
            continue
        iesire.append((p, _marime(p)))
    return iesire


def sterge(intrari: list) -> int:
    """Șterge intrările; întoarce câți octeți s-au eliberat."""
    total = 0
    for p, n in intrari:
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
        total += n
    return total


def linie(intrari: list, eliberat: int) -> str:
    nume = ", ".join(p.name for p, _ in intrari[:5]) + (f" și încă {len(intrari) - 5}" if len(intrari) > 5 else "")
    return f"date/cache: șterse {len(intrari)} intrări nefolosite, {eliberat / 2**30:.2f} GB ({nume})"


def seara() -> str:
    """Pentru descărcarea de seară: o linie de jurnal când s-a șters ceva, altfel „”; o eroare devine text."""
    try:
        intrari = de_sters()
        return linie(intrari, sterge(intrari)) if intrari else ""
    except OSError as e:
        return f"date/cache: curățenia n-a mers: {e}"


def main(argv: list) -> int:
    gratie = 0 if "--fara-gratie" in argv else GRATIE_ZILE
    intrari = de_sters(gratie=gratie)
    for p, n in intrari:
        print(f"  {n / 2**20:9.1f} MB  {p.name}")
    if "--proba" in argv:
        print(f"de șters: {len(intrari)} intrări, {sum(n for _, n in intrari) / 2**30:.2f} GB (probă, nimic șters)")
        return 0
    print(linie(intrari, sterge(intrari)) if intrari else "date/cache: nimic de șters")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
