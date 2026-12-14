"""Zona 11, istoricul lipit: fișierele xlsx ale autorului și descărcările din cod, zi cu zi (datoria 20).

Pe fiecare emisiune, sursele sunt `«simbol».xlsx` din `date/piata/bvb/istoric/` (dacă există) și fiecare
`descarcari/«zi»/«simbol».html`, în ordinea zilelor. Nicio sursă nu se modifică și niciuna nu o
suprascrie pe alta: un rând (zi, piață) care apare în mai multe surse trebuie să aibă aceleași cifre în
toate, altfel lipirea se oprește, cu ziua și cele două surse. Ce dă o singură sursă intră așa cum e.

`py -m mymoneylab.istoric_lipit [SIMBOL ...]`: pe fiecare emisiune, zilele, intervalul, sursele și zilele
comune verificate.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

from mymoneylab import descarca_bvb, istoric_bvb
from mymoneylab.istoric_bvb import DOSAR, Istoric


def surse(simbol: str, dosar=DOSAR) -> list:
    dosar = Path(dosar)
    rezultat = [istoric_bvb.incarca(simbol, dosar)] if (dosar / f"{simbol}.xlsx").exists() else []
    descarcari = dosar / "descarcari"
    for cale in sorted(descarcari.glob(f"*/{simbol}.html")):
        rezultat.append(descarca_bvb.citeste_html(cale.read_text(encoding="utf-8"), simbol,
                                                  f"{cale.parent.name}/{cale.name}"))
    return rezultat


def lipeste(istorice, simbol: str) -> tuple:
    """(Istoric lipit, cea mai nouă zi întâi; câte rânduri au venit din mai multe surse, identice)."""
    if not istorice:
        raise ValueError(f"{simbol}: nicio sursă de istoric")
    rand, de_unde, comune = {}, {}, 0
    for ist in istorice:
        for z in ist.zile:
            k = (z.zi, z.piata)
            if k in rand:
                if rand[k] != z:
                    raise ValueError(f"{simbol}: {z.zi} {z.piata}: {de_unde[k]} și {ist.sursa} diferă")
                comune += 1
            else:
                rand[k], de_unde[k] = z, ist.sursa
    numele = [i.sursa for i in istorice]
    sursa = " + ".join(numele) if len(numele) <= 3 else f"{numele[0]} + … + {numele[-1]} ({len(numele)} fișiere)"
    zile = sorted(rand.values(), key=lambda z: z.zi, reverse=True)
    return Istoric(simbol, tuple(zile), sursa), comune


def incarca(simbol: str, dosar=DOSAR) -> Istoric:
    return lipeste(surse(simbol, dosar), simbol)[0]


def pana_la(ist: Istoric, zi: date) -> Istoric:
    """Același istoric, numai cu zilele până la `zi` inclusiv: un raport pe o zi trecută nu vede ce a urmat."""
    return Istoric(ist.simbol, tuple(z for z in ist.zile if z.zi <= zi), ist.sursa)


def _cu_6_luni_inainte(zi: date) -> date:
    luna = zi.month - 6 + (12 if zi.month <= 6 else 0)
    an = zi.year - (1 if zi.month <= 6 else 0)
    while True:
        try:
            return zi.replace(year=an, month=luna)
        except ValueError:                  # 31 august − 6 luni: ultima zi din februarie
            zi -= timedelta(days=1)


def inceput(simbol: str, dosar=DOSAR) -> date:
    """Prima zi acoperită: la xlsx, prima lui zi; la o descărcare, ziua ei minus 6 luni („Istoric
    tranzactionare” pe ultimele 6 luni: pe 2.11.2026, primul rând e pe 4.05, după 1 mai și weekend).
    O descărcare cu numai rândul zilei acoperă doar ziua ei; tabelul întreg e prima din lună."""
    dosar, prime = Path(dosar), []
    if (dosar / f"{simbol}.xlsx").exists():
        prime.append(min(z.zi for z in istoric_bvb.incarca(simbol, dosar).zile))
    descarcari = sorted(dosar.glob(f"descarcari/*/{simbol}.html"))
    if descarcari:
        prime.append(_cu_6_luni_inainte(date.fromisoformat(descarcari[0].parent.name)))
    if not prime:
        raise ValueError(f"{simbol}: nicio sursă de istoric")
    return min(prime)


def simboluri(dosar=DOSAR) -> list:
    dosar = Path(dosar)
    return sorted({p.stem for p in dosar.glob("*.xlsx")} | {p.stem for p in dosar.glob("descarcari/*/*.html")})


def main(argv) -> int:
    total = 0
    for s in argv or simboluri():
        ist, comune = lipeste(surse(s), s)
        total += comune
        z = [x.zi for x in ist.zile]
        print(f"{s}: {len(z)} zile, {min(z)} … {max(z)}, comune identice {comune}; {ist.sursa}")
    print(f"rânduri comune identice, pe toate: {total}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main(sys.argv[1:]))
