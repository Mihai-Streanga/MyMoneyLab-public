"""Indicatorii bursieri de pe bvb.ro (decizia autorului, 15.11.2026: „etalonul e ce e pe BVB, toată lumea se uită la
aceleași cifre”): P/E, P/BV și DIVY pe toate acțiunile, dintr-o singură pagină, „Indicatori”.

**Ce înseamnă.** Bursa publică ea însăși, pentru fiecare acțiune, de câți ani de profit e prețul (P/E), prețul față de
averea netă (P/BV) și randamentul dividendului (DIVY). Le luăm de acolo, neschimbate, ca să vezi aceleași cifre ca toată
lumea; nu le mai socotim noi.

**Metoda bvb.ro** (nota de sub tabel, citită pe 15.11.2026): „Tip” C = pe situațiile consolidate (grupul), I = pe cele
individuale; PER = capitalizarea / rezultatul net pe ultimele 12 luni dinaintea „Datei PER”, din rapoartele
semestriale și anuale (nu trimestriale), la prețul de închidere; P/BV = capitalizarea / capitalurile proprii de la
„Data capitaluri proprii”; DIVY = dividendul pe „An dividend” / preț.

**Ce nu acoperă:** gradul de îndatorare (D/E) nu e în tabel; trimestrele I și III nu intră în P/E-ul bvb.ro; tabelul
are numai acțiunile segmentului principal (nu AeRO, nu ETF-urile). O celulă goală pe bvb.ro rămâne goală aici.

`py -m mymoneylab.indicatori_bvb`: citește pagina, o scrie în `date/cache/indicatori_bvb.json` și spune câte rânduri.
"""
import html
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

URL = "https://bvb.ro/FinancialInstruments/SelectedData/Indicators"
FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "indicatori_bvb.json"   # rescris la fiecare citire
CAMPURI = ("isin", "capitalizare", "capitaluri", "data_capitaluri", "pbv", "per", "data_per", "divy", "an_dividend",
           "tip")
CAP = ("Simbol", "ISIN", "Capitalizare", "Capitaluri Proprii", "Data Capitaluri Proprii", "PBV", "PER", "Data PER",
       "DIVY", "An dividend", "Tip")
TIP = {"C": "situațiile consolidate (grupul)", "I": "situațiile individuale (compania singură)"}


@dataclass(frozen=True)
class Indicatori:
    simbol: str
    capitalizare: Decimal | None
    capitaluri: Decimal | None
    data_capitaluri: date | None
    pbv: Decimal | None
    per: Decimal | None
    data_per: date | None
    divy: Decimal | None
    an_dividend: int | None
    tip: str

    @property
    def profit(self) -> Decimal | None:
        """Rezultatul net pe 12 luni din care iese PER-ul: capitalizarea / PER (bvb.ro nu-l scrie separat)."""
        return self.capitalizare / self.per if self.capitalizare and self.per else None


def _celula(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def citeste(pagina: str) -> dict[str, dict]:
    """Simbol → celulele rândului, ca text (numerele în forma bvb.ro); capul tabelului trebuie să fie cel știut."""
    i = pagina.find('id="gv"')
    if i < 0:
        raise ValueError("bvb.ro, Indicatori: tabelul „gv” lipsește din pagină")
    tabel = pagina[i:pagina.find("</table>", i)]
    cap = tuple(_celula(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", tabel, re.S))
    if cap != CAP:
        raise ValueError(f"bvb.ro, Indicatori: capul tabelului s-a schimbat: {cap}")
    rez = {}
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tabel, re.S):
        celule = [_celula(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(celule) != len(CAP):
            continue
        rez[celule[0]] = dict(zip(CAMPURI, celule[1:]))
    if not rez:
        raise ValueError("bvb.ro, Indicatori: niciun rând în tabel")
    return rez


def _numar(x: str) -> Decimal | None:
    return Decimal(x.replace(".", "").replace(",", ".")) if x else None


def _zi(x: str) -> date | None:
    return datetime.strptime(x, "%d.%m.%Y").date() if x else None


def din_rand(simbol: str, r: dict) -> Indicatori:
    return Indicatori(simbol, _numar(r["capitalizare"]), _numar(r["capitaluri"]), _zi(r["data_capitaluri"]),
                      _numar(r["pbv"]), _numar(r["per"]), _zi(r["data_per"]), _numar(r["divy"]),
                      int(r["an_dividend"]) if r["an_dividend"] else None, r["tip"])


def descarca(cale=FISIER, aduce=None) -> int:
    """Citește pagina bvb.ro și o scrie pe disc; întoarce numărul de rânduri. Pagina stricată nu atinge fișierul."""
    if aduce is None:
        from mymoneylab.fundamentale_mf import _deschizator
        aduce = lambda: _deschizator().open(URL, timeout=60).read().decode("utf-8", "replace")
    randuri = citeste(aduce())
    Path(cale).parent.mkdir(parents=True, exist_ok=True)   # `date/cache/` nu vine cu clona (instalarea v2)
    Path(cale).write_text(json.dumps({"sursa": URL, "citit": datetime.now().isoformat(timespec="seconds"),
                                      "nota": "Cifrele bvb.ro, neschimbate (text); metoda: indicatori_bvb.py.",
                                      "randuri": randuri}, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(randuri)


def incarca(cale=FISIER) -> tuple[str, dict[str, Indicatori]]:
    """(ora citirii, simbol → Indicatori); fără fișier, („”, {})."""
    try:
        d = json.loads(Path(cale).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "", {}
    return d["citit"], {s: din_rand(s, r) for s, r in d["randuri"].items()}


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    n = descarca()
    citit, ind = incarca()
    print(f"bvb.ro, Indicatori: {n} rânduri, citite {citit}; C (grup) {sum(i.tip == 'C' for i in ind.values())}, "
          f"I (companie) {sum(i.tip == 'I' for i in ind.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
