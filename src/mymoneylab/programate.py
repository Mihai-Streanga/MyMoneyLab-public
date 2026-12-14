"""Au rulat la oră descărcările programate? (B35, auditul din 11.11.2026; un document de lucru privat, 5.)

Două surse, puse față în față:
  - orele: declanșatoarele sarcinilor „MyMoneyLab …” din Task Scheduler (`Get-ScheduledTask`; ora și zilele
    săptămânii), plus ultima rulare și codul ei (`Get-ScheduledTaskInfo`: 0 = încheiată bine). Nu se ține o listă
    a orelor în cod: dacă se schimbă programul, comanda îl citește de acolo;
  - rulările: fiecare sarcină pe jurnalul ei (`JURNALE`, B59, auditul v2): „MyMoneyLab descarcare BVB” (`descarca_bvb.py`)
    în `date/piata/bvb/istoric/descarcari/jurnal.txt`, „MyMoneyLab actiuni seara” (`descarca_actiuni.py`) în
    `date/piata/bvb/actiuni/jurnal.txt`, unde o rulare scrie câte un rând pe pas, toate cu ora pornirii: rândurile cu
    aceeași oră se citesc ca o singură linie, cu pașii despărțiți prin „; ”.
Pe fiecare din ultimele zile de bursă (`zile_bursa`): fiecare oră programată are o linie în cel mult `TOLERANTA`
după ea („la oră”), sau nu („lipsește”); orele încă neajunse azi nu se judecă. Liniile care nu țin de nicio oră
(rularea de la pornirea calculatorului, o reluare de mână) apar ca „în afara orelor”. O linie „cu erori” are
„eroare”, „N erori” sau „erori: N” cu N > 0, sau „nedescărcat”. Sub zile: erorile rămase la ultima rulare a fiecărei
zile — ce n-a reparat nici rularea de seară. Fiecare eroare a unei rulări (pe emisiune, sau pe fel: descărcarea,
confirmările; `unitati`) e „reluată cu bine” când o linie de mai târziu din aceeași zi rulează felul ei fără
ea (B54: 18:15 cu „rândul zilei lipsește” ×53, reparat la 19:03); altfel, „rămasă”. În cap, o rulare e reluată cu
bine când toate erorile ei sunt.

La o oră care lipsește, standby-ul din jurnalul Windows (B55): `Kernel-Power` 506 (intră în Modern Standby) și 507
(iese); ultimul eveniment dinaintea orei spune dacă mașina dormea și de când.

Nu acoperă: oprirea și hibernarea (alte evenimente; o intrare în standby fără ieșire până la oră arată „în standby”);
trezirea din standby la o rulare care a mers; o rulare care a pornit și a căzut înainte de a scrie (se vede numai ca
„lipsește”, iar codul din Task Scheduler, numai pentru ultima rulare).

`py -m mymoneylab.programate [N]`: ultimele N zile de bursă (implicit 10).
"""
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

from mymoneylab import zile_bursa
from mymoneylab.forma import zi_ro

_BVB = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb"
JURNAL = _BVB / "istoric" / "descarcari" / "jurnal.txt"
JURNALE = {"MyMoneyLab descarcare BVB": JURNAL, "MyMoneyLab actiuni seara": _BVB / "actiuni" / "jurnal.txt"}
TOLERANTA = timedelta(minutes=30)
SARCINI = "MyMoneyLab*"
ZILE_TS = {1: 6, 2: 0, 4: 1, 8: 2, 16: 3, 32: 4, 64: 5}   # bitul DaysOfWeek din Task Scheduler → weekday() Python
_ERORI = re.compile(r"\beroare\b|\b[1-9]\d* erori\b|\berori: [1-9]|\bnedescărcat\b")


@dataclass(frozen=True)
class Ora:
    sarcina: str
    ora: time
    zile: frozenset          # weekday(): 0 = luni
    de_la: date = date.min   # ziua de început a declanșatorului: înainte, ora nu se judecă


@dataclass(frozen=True)
class Sarcina:
    nume: str
    ultima: datetime | None   # ultima rulare (Task Scheduler)
    cod: int | None


def zilele(masca: int) -> frozenset:
    return frozenset(z for bit, z in ZILE_TS.items() if masca & bit)


def din_task_scheduler(rulare=subprocess.run) -> tuple[list[Ora], list[Sarcina]]:
    comanda = (f"Get-ScheduledTask -TaskName '{SARCINI}' | ForEach-Object {{ $i = $_ | Get-ScheduledTaskInfo; "
               "[pscustomobject]@{ Nume = $_.TaskName; Ultima = $i.LastRunTime.ToString('s'); Cod = $i.LastTaskResult; "
               "Ore = @($_.Triggers | ForEach-Object { [pscustomobject]@{ Start = $_.StartBoundary; "
               "Zile = [int]$_.DaysOfWeek } }) } } | ConvertTo-Json -Depth 4")
    r = rulare(["powershell", "-NoProfile", "-Command", comanda], capture_output=True, text=True, timeout=60)
    if r.returncode or not r.stdout.strip():
        raise RuntimeError(f"Task Scheduler nu răspunde: {r.stderr.strip()[:200] or 'nicio sarcină ' + SARCINI}")
    return citeste_sarcini(r.stdout)


def citeste_sarcini(text: str) -> tuple[list[Ora], list[Sarcina]]:
    date_ = json.loads(text)
    date_ = date_ if isinstance(date_, list) else [date_]
    ore, sarcini = [], []
    for s in date_:
        sarcini.append(Sarcina(s["Nume"], datetime.fromisoformat(s["Ultima"]) if s["Ultima"] else None, s["Cod"]))
        for o in s["Ore"] or []:
            start = datetime.fromisoformat(o["Start"])
            ore.append(Ora(s["Nume"], start.time().replace(tzinfo=None), zilele(o["Zile"]), start.date()))
    return sorted(ore, key=lambda o: o.ora), sarcini


def din_jurnal_windows(zile: int, rulare=subprocess.run) -> list[tuple[datetime, bool]]:
    """[(ora, True = intră în standby / False = iese)], din jurnalul System, pe ultimele `zile` zile."""
    comanda = ("Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; "
               f"Id=506,507; StartTime=(Get-Date).AddDays(-{zile})}} -ErrorAction SilentlyContinue | "
               "ForEach-Object { '{0:s} {1} {2}' -f $_.TimeCreated, $_.Id, $_.RecordId }")
    r = rulare(["powershell", "-NoProfile", "-Command", comanda], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(f"jurnalul Windows nu răspunde: {r.stderr.strip()[:200]}")
    return citeste_standby(r.stdout)


def citeste_standby(text: str) -> list[tuple[datetime, bool]]:
    """Rândurile „ora id nr”, în ordinea din jurnal (nr = RecordId): la aceeași secundă, ieșirea și intrarea din nou
    (6.11.2026 10:53:08) se deosebesc numai prin ea."""
    rand = [r.split() for r in text.splitlines() if r.strip()]
    return [(datetime.fromisoformat(r[0]), r[1] == "506") for r in sorted(rand, key=lambda r: int(r[2]))]


def standby(evenimente, moment: datetime) -> str:
    """„în standby de la …, până la …”, „fără standby”, sau „” fără evenimente (jurnalul necitit)."""
    if not evenimente:
        return ""
    inainte = [e for e in evenimente if e[0] <= moment]
    if not inainte or not inainte[-1][1]:
        return "fără standby în jurnalul Windows"
    urm = next((e for e in evenimente if e[0] > moment), None)      # o altă intrare înainte: ieșirea lipsește
    iesire = urm[0] if urm and not urm[1] else None
    zi = lambda t: f"{zi_ro(t.date())} {t:%H:%M}" if t.date() != moment.date() else f"{t:%H:%M}"
    return f"în standby de la {zi(inainte[-1][0])}" + (f" până la {zi(iesire)}" if iesire else ", fără ieșire în jurnal")


def citeste_jurnal(cale: Path = JURNAL) -> list[tuple[datetime, str]]:
    linii = []
    for r in Path(cale).read_text(encoding="utf-8").splitlines():
        if r.strip():
            ora, _, text = r.partition("  ")
            ora = datetime.fromisoformat(ora)
            if linii and linii[-1][0] == ora:          # aceeași rulare, alt pas (jurnalul acțiunilor)
                linii[-1] = (ora, f"{linii[-1][1]}; {text.strip()}")
            else:
                linii.append((ora, text.strip()))
    return linii


def cu_erori(text: str) -> bool:
    return bool(_ERORI.search(text))


@dataclass(frozen=True)
class Zi:
    zi: date
    rulari: list            # (ora programată, linia sau None, "încă nu" dacă n-a venit vremea)
    in_afara: list          # liniile care nu țin de nicio oră
    ultima: tuple | None    # ultima linie a zilei
    linii: tuple = ()       # toate liniile zilei, în ordine
    ultime: tuple = ()      # ultima linie a zilei din fiecare jurnal


def judeca(ore: list[Ora], linii: list | dict, zile: list[date], acum: datetime) -> list[Zi]:
    """`linii`: o listă (un singur jurnal, pentru toate sarcinile) sau {numele sarcinii: liniile jurnalului ei}
    (B59); o oră se caută numai în jurnalul sarcinii ei."""
    jurnale = linii if isinstance(linii, dict) else {None: linii}
    rez = []
    for zi in zile:
        pe_jurnal = {k: [l for l in v if l[0].date() == zi] for k, v in jurnale.items()}
        ale_zilei = sorted((l for v in pe_jurnal.values() for l in v), key=lambda l: l[0])
        folosite, rulari = set(), []
        for o in (o for o in ore if zi.weekday() in o.zile and zi >= o.de_la):
            start = datetime.combine(zi, o.ora)
            ale_ei = pe_jurnal.get(o.sarcina, []) if o.sarcina in pe_jurnal else pe_jurnal.get(None, [])
            # întâi linia din jurnal: o rulare scrisă deja nu e „încă nu”, nici în primele 30 de minute (B39)
            gasita = next((l for l in ale_ei if start <= l[0] <= start + TOLERANTA and id(l) not in folosite), None)
            if gasita:
                folosite.add(id(gasita))
            rulari.append((o, gasita, "încă nu" if gasita is None and start + TOLERANTA > acum else ""))
        rez.append(Zi(zi, rulari, [l for l in ale_zilei if id(l) not in folosite], ale_zilei[-1] if ale_zilei else None,
                      tuple(ale_zilei), tuple(v[-1] for v in pe_jurnal.values() if v)))
    return rez


def _scurt(text: str, n: int = 160) -> str:
    return text if len(text) <= n else text[:n - 1] + "…"


def bucatile_cu_erori(text: str) -> str:
    """Numai părțile liniei (despărțite prin „; ”) care au erori."""
    return "; ".join(_scurt(b, 120) for b in text.split("; ") if cu_erori(b))


def fel(bucata: str) -> str:
    """Felul unei bucăți de linie: „descărcarea” (și o emisiune, „R2706A: eroare: …”, și „nedescărcat”), altfel ce
    stă înainte de „:” („confirmări”)."""
    cap = bucata.split(":")[0].strip()
    if "descărca" in bucata or cap == "dimineața" or re.fullmatch(r"[A-Z0-9]+", cap):
        return "descărcarea"
    return cap


def _simbol(bucata: str) -> str | None:
    cap = bucata.split(":")[0].strip()
    return cap if re.fullmatch(r"[A-Z][A-Z0-9]*", cap) else None          # R2706A, TVBETETF, M


def unitati(text: str) -> set:
    """Erorile liniei, câte una pe (fel, emisiune): „R2706A: eroare: …” e („descărcarea”, „R2706A”); numărătoarea
    „55 erori” (emisiune None) numai când linia nu le spune pe nume."""
    u = {(fel(b), _simbol(b)) for b in text.split("; ") if cu_erori(b)}
    return {x for x in u if x[1] or not any(y[0] == x[0] and y[1] for y in u)}


def reluari(linie: tuple, linii) -> tuple[datetime | None, int, int]:
    """(ora ultimei reparări, câte erori reluate cu bine, câte rămase): o eroare e reluată cu bine la prima linie de
    mai târziu, din aceeași zi, cu felul ei rulat și fără ea (nici fără nume, ca numărătoare)."""
    ore, ramase = [], 0
    for f, simbol in unitati(linie[1]):
        bune = [l[0] for l in linii if l[0] > linie[0] and f in {fel(b) for b in l[1].split("; ")}
                and (f, simbol) not in unitati(l[1]) and (f, None) not in unitati(l[1])]
        if bune:
            ore.append(bune[0])
        else:
            ramase += 1
    return (max(ore) if ore else None), len(ore), ramase


def text(zile: list[Zi], sarcini: list[Sarcina], evenimente=()) -> list[str]:
    rez, lipsa, erori, reluate = [], 0, 0, 0
    for z in zile:
        parti = []
        for o, linie, stare in z.rulari:
            if stare:
                parti.append(f"{o.ora:%H:%M} {stare}")
            elif linie is None:
                lipsa += 1
                somn = standby(evenimente, datetime.combine(z.zi, o.ora))
                parti.append(f"{o.ora:%H:%M} LIPSEȘTE" + (f" ({somn})" if somn else ""))
            else:
                e = cu_erori(linie[1])
                ora, bune, ramase = reluari(linie, z.linii) if e else (None, 0, 0)
                erori, reluate = erori + e, reluate + (e and not ramase)
                parti.append(f"{o.ora:%H:%M} la {linie[0]:%H:%M}" + (
                    "" if not e else " (cu erori, rămase)" if not bune else
                    f" (cu erori, reluate cu bine la {ora:%H:%M})" if not ramase else
                    f" (cu erori: reluate cu bine până la {ora:%H:%M}: {bune}; rămase: {ramase})"))
        if z.in_afara:
            parti.append("în afara orelor: " + ", ".join(f"{l[0]:%H:%M}" for l in z.in_afara))
        rez.append(f"{zi_ro(z.zi)}: " + "; ".join(parti))
    rez.insert(0, f"Descărcările programate, pe ultimele {len(zile)} zile de bursă (o linie în jurnal în cel mult "
                  f"{int(TOLERANTA.total_seconds() // 60)} de minute după ora din Task Scheduler): "
                  f"{lipsa} lipsă, {erori} cu erori (reluate cu bine în aceeași zi: {reluate}; rămase: "
                  f"{erori - reluate}).")
    rez.append("Erorile rămase la ultima rulare a zilei:")
    ramase = [(z.zi, l) for z in zile for l in sorted(z.ultime, key=lambda l: l[0]) if cu_erori(l[1])]
    rez += [f"  {zi_ro(zi)} {l[0]:%H:%M}: {bucatile_cu_erori(l[1])}" for zi, l in ramase] or ["  niciuna"]
    rez.append("Task Scheduler, ultima rulare (codul 0 = încheiată bine):")
    rez += [f"  {s.nume}: " + (f"{zi_ro(s.ultima.date())} {s.ultima:%H:%M}" if s.ultima else "niciodată")
            + f", codul {s.cod}" + ("" if s.cod == 0 else " — NU s-a încheiat bine")
            for s in sarcini]
    return rez


def main(argv, acum: datetime | None = None) -> int:
    n = int(argv[0]) if argv else 10
    acum = acum or datetime.now()
    calendar = zile_bursa.incarca()
    zile, zi = [], acum.date()
    while len(zile) < n:
        if calendar.lucratoare(zi):
            zile.append(zi)
        zi -= timedelta(days=1)
    try:
        ore, sarcini = din_task_scheduler()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as ex:
        print(f"nu merge: {ex}", file=sys.stderr)
        return 1
    try:
        evenimente, nota = din_jurnal_windows((acum.date() - min(zile)).days + 2), []
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as ex:
        evenimente, nota = [], [f"Standby-ul la orele lipsă: necunoscut ({ex})."]
    jurnale = {s.nume: citeste_jurnal(JURNALE.get(s.nume, JURNAL)) for s in sarcini}
    print("\n".join(text(judeca(ore, jurnale, sorted(zile), acum), sarcini, evenimente) + nota))
    return 0


if __name__ == "__main__":
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
