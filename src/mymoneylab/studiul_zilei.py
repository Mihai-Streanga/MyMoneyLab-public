"""Studiul zilei pe acțiuni: cât loc lasă costurile unei cumpărări la una din cele cinci ore, cu vânzarea în aceeași
zi sau a doua zi. Planul, comis înaintea codului: `docs/Studiul-zilei.md` (definițiile de acolo; aici, numai ele).

Studiu, nu exercițiu: arată tot tabelul, fără alegerea unei variante (decizia din 11.11.2026).

Tranzacțiile vin din API (`Trades`) și stau într-o copie locală, în afara git, `date/cache/tranzactii/SIMBOL-AN.csv.gz`:
API-ul le dă oricând, iar volumul nu încape în depozit. Ora din API poartă „Z”, dar e ora României (`verifica_ora`).

`py -m mymoneylab.studiul_zilei --aduce [AN]`: copia locală (numai anii lipsă; anul curent se reface), de la `DE_LA` sau
de la AN (2018, pentru `predictii_scurte` (scos, eticheta git `inainte-de-curatenie`));
`py -m mymoneylab.studiul_zilei`: tabelul.
"""
import bisect
import csv
import gzip
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from mymoneylab import costuri, curs_bnr, broker, univers

RADACINA = Path(__file__).resolve().parents[2]
CACHE = RADACINA / "date" / "cache" / "tranzactii"
TITLURI = ("PE", "BRD", "CFH", "EL", "DIGI", "M", "SNG", "TGN", "ONE", "TTS", "AQ", "SNN", "TEL", "FP", "H2O", "EBS",
           "PTENGETF", "EVER", "TRP", "TVBETETF", "TLV", "SNP")
DE_LA, PANA_LA = date(2022, 1, 3), date(2026, 11, 13)
JUMATATI = (("2022–2023", date(2022, 1, 1), date(2023, 12, 31)), ("2024–2026", date(2024, 1, 1), date(2026, 12, 31)))
MOMENTE = (time(10, 30), time(12, 0), time(13, 30), time(15, 0), time(16, 30))
SUMA = Decimal(15000)
UN_LA_SUTA = Decimal(1)
JOS = Decimal("0.99")
ORIZONTURI = ("închidere", "a doua zi")
_P = Decimal("0.0001")


@dataclass(frozen=True)
class Executie:
    ora: time
    pret: Decimal
    ask: Decimal | None


def _d(x) -> Decimal | None:
    return None if x in (None, "", 0) else Decimal(str(x)).quantize(_P)


def _cale(simbol: str, an: int) -> Path:
    return CACHE / f"{simbol}-{an}.csv.gz"


def aduce(client, simbol: str, an: int, pana: date = PANA_LA) -> int:
    rr = client.trades(simbol, date(an, 1, 1), min(date(an, 12, 31), pana))
    CACHE.mkdir(parents=True, exist_ok=True)
    with gzip.open(_cale(simbol, an), "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("data_ora", "pret", "volum", "bid", "ask"))
        for r in sorted(rr, key=lambda r: r["Date"]):
            w.writerow((r["Date"][:23], r["Price"], r["Volume"], r.get("Bid") or "", r.get("Ask") or ""))
    return len(rr)


def citeste(simbol: str, ani=range(DE_LA.year, PANA_LA.year + 1)) -> dict[date, list[Executie]]:
    zile = defaultdict(list)
    for an in ani:
        with gzip.open(_cale(simbol, an), "rt", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                t = datetime.fromisoformat(r["data_ora"])
                if DE_LA <= t.date() <= PANA_LA and _d(r["pret"]):
                    zile[t.date()].append(Executie(t.time(), _d(r["pret"]), _d(r["ask"])))
    return dict(zile)


def verifica_ora(zile: dict) -> dict:
    """Prima și ultima execuție a zilei, mediane, iarna și vara: cu ora României, amândouă ~10:00 și ~17:45."""
    rez = {}
    for nume, luni in (("iarna", (1, 2, 12)), ("vara", (6, 7, 8))):
        prime = sorted(zz[0].ora for z, zz in zile.items() if z.month in luni)
        ultime = sorted(zz[-1].ora for z, zz in zile.items() if z.month in luni)
        if prime:
            rez[nume] = (prime[len(prime) // 2], ultime[len(ultime) // 2], len(prime))
    return rez


@dataclass
class Caz:
    zi: date
    moment: time
    orizont: str
    prag: bool          # pragul de cost atins
    plus1: bool         # +1% net atins
    minus1: bool        # −1% atins
    inchidere: bool     # închiderea orizontului peste prag
    oglinda: bool       # abaterea de la plan (`docs/Studiul-zilei.md`, „Rezultatele”): coborârea cât urcarea cerută de +1% net


def cazuri(zile: dict, profil, curs) -> tuple[list[Caz], int]:
    """Cazurile titlului, pe definițiile planului; al doilea număr: momentele fără preț (fără execuție înainte)."""
    ordine = sorted(zile)
    rez, fara = [], 0
    for i, z in enumerate(ordine):
        zz = zile[z]
        ore = [e.ora for e in zz]
        urm = zile[ordine[i + 1]] if i + 1 < len(ordine) else None
        c = curs(z)
        for m in MOMENTE:
            k = bisect.bisect_right(ore, m)
            if k == 0 or zz[k - 1].ask is None:
                fara += 1
                continue
            pret = zz[k - 1].ask
            q = int(SUMA / pret)
            dupa = zz[k:]
            for orizont in ORIZONTURI:
                if orizont == "a doua zi":
                    if urm is None:
                        continue
                    fereastra = dupa + urm
                else:
                    fereastra = dupa
                if not fereastra:
                    rez.append(Caz(z, m, orizont, False, False, False, False, False))
                    continue
                aceeasi = orizont == "închidere"
                prag = costuri.break_even(profil, q, pret, curs=c, aceeasi_zi=aceeasi)
                tinta = costuri.pret_tinta(profil, q, pret, UN_LA_SUTA, curs=c, aceeasi_zi=aceeasi)
                sus = max(e.pret for e in fereastra)
                jos = min(e.pret for e in fereastra)
                rez.append(Caz(z, m, orizont, sus >= prag, sus >= tinta, jos <= pret * JOS, fereastra[-1].pret >= prag,
                               jos <= pret - (tinta - pret)))
    return rez, fara


def frecvente(cc: list[Caz]) -> tuple:
    n = len(cc)
    if not n:
        return (0, None, None, None, None, None)
    return (n,) + tuple(sum(getattr(c, a) for c in cc) / n for a in ("prag", "plus1", "minus1", "inchidere", "oglinda"))


def _procent(x) -> str:
    return "—" if x is None else f"{x:.1%}".replace(".", ",")


def tabel(toate: dict) -> list[str]:
    """Rândurile tabelului: titlu, orizont, moment, perioada → n și cele patru frecvențe."""
    rr = ["titlu | orizont | moment | perioada | cazuri | prag atins | +1% net atins | −1% atins | închiderea peste prag"
          " | oglinda lui +1% net atinsă"]
    def rand(nume, cc, orizont, m):
        for per, a, b in (("toată",) + (DE_LA, PANA_LA),) + JUMATATI:
            f = frecvente([c for c in cc if c.orizont == orizont and (m is None or c.moment == m) and a <= c.zi <= b])
            rr.append(" | ".join([nume, orizont, m.strftime("%H:%M") if m else "toate", per, str(f[0])]
                                 + [_procent(x) for x in f[1:]]))
    toate_cc = [c for cc in toate.values() for c in cc]
    for orizont in ORIZONTURI:
        for m in MOMENTE + (None,):
            rand("toate", toate_cc, orizont, m)
    for s, cc in toate.items():
        for orizont in ORIZONTURI:
            rand(s, cc, orizont, None)
    return rr


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--aduce"]:
        de_la = int(argv[1]) if len(argv) > 1 else DE_LA.year     # `--aduce 2018`: și anii predicțiilor scurte
        coduser, p = broker.citeste_parola()
        with broker.Client() as c:
            c.login(coduser, p, False)
            for s in TITLURI:
                for an in range(de_la, PANA_LA.year + 1):
                    if _cale(s, an).exists() and an < PANA_LA.year:
                        continue
                    print(f"{s} {an}: {aduce(c, s, an)} execuții")
        return 0
    titluri = {t.simbol: t for t in univers.incarca()}
    prof = costuri.incarca_profiluri()
    bnr = curs_bnr.incarca()
    curs = lambda z: bnr.curs("EUR", z, curs_bnr.IN_ZIUA).valoare
    toate, fara = {}, {}
    for s in TITLURI:
        zile = citeste(s)
        if s == "TLV":
            print(f"ora (TLV, mediana primei și ultimei execuții, zile): {verifica_ora(zile)}")
        toate[s], fara[s] = cazuri(zile, prof[univers.profil(titluri[s])], curs)
    print(f"momente fără preț (fără execuție înainte, în aceeași zi): {sum(fara.values())}; "
          + ", ".join(f"{s} {n}" for s, n in fara.items() if n))
    for r in tabel(toate):
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
