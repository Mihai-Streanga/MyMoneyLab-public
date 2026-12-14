"""Pagina „Analize” (propunerea validată de autor, 18.11.2026: un document de lucru privat;
Macro, numai generală, după pasul 6 al planului macro, 19.11.2026).

**Ce înseamnă.** „Analize” ia locul lui „Macro” în bara de sus. Sus, trei butoane: Macro · Fundamentală · Tehnică.
Fiecare analiză e generală, un șablon, fără firme (autorul, 18.11.2026): pe o firmă, analiza stă pe pagina ei (azi,
numai TGN). Pe fiecare: ce arată azi, forecasturile ei generale, cu starea jurnalului (câte s-au scris, câte s-au
judecat; până la prima judecată, „nejudecat încă”, fără să pară semnal), și legătura la capitolul din Manual.

Întâi Macro (sinteza, scorul, ce s-a schimbat, secțiunile; `pagina.html_macro_general`); apoi Fundamentală (pe
scurt, cu P/BV în față; bursa întreagă; grila scorului; cât contează fiecare rând; secțiunile; F1–F4 cu planul și
starea; `pagina.html_fundamental_general`, pasul 6 al planului ei); apoi Tehnică (pe scurt, cu proba pe BVB în
față; piața întreagă, acum; grila indicatorilor; cât contează fiecare semn; intrarea și ieșirea, cu verdictul probei;
familiile; T1–T4 cu planul și starea; `pagina.html_tehnic_general`, pasul 6 al planului tehnic). M3 (macro pe titlu) a
ieșit din listă: e pe firme, vine la etapa firmelor.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

RADACINA = Path(__file__).resolve().parents[2]
JURNAL = RADACINA / "date" / "jurnal" / "forecast.jsonl"
DUPA = RADACINA / "date" / "jurnal" / "p9-aplicat-dupa.jsonl"
P9_REZULTATE = RADACINA / "date" / "piata" / "rezultate" / "p9-rezultate.csv"
PROPUNERE = "un document de lucru privat"
ANALIZE = (("macro", "Macro"), ("fundamentala", "Fundamentală"), ("tehnica", "Tehnică"))


@dataclass(frozen=True)
class Forecast:
    cod: str
    nume: str
    pe_inteles: str
    se_judeca: str
    eveniment: str = ""     # evenimentul din jurnal, când a început
    plan: str = ""          # unde e planul scris, înaintea primei scrieri
    scriere: str = ""       # când și ce se scrie, din plan (la Fundamentală, pe pagină: „Se scrie”)


PLAN_F = "docs/Jurnal-forecast.md, „Planurile F1–F4”"
PLAN_T = "docs/Jurnal-forecast.md, „Planurile T1–T4”"


FORECASTURI = {
    "macro": (
        Forecast("M1", "Regimul pieței", "o etichetă lunară: piața caută risc sau fuge de el; BET urcă hotărât sau se "
                 "plimbă; e agitată sau liniștită", "nu e forecast singur: celelalte se vor număra și pe regimuri", "M1",
                 scriere="la sfârșitul fiecărei luni"),
        Forecast("M2", "Acțiuni sau Fidelis", "șansa ca BET cu dividendele să aducă mai mult decât Fidelis-ul de "
                 "referință în 3 și în 12 luni, din scorul macro", "cât de aproape au fost șansele de ce s-a întâmplat "
                 "(scorul Brier), față de cât de des s-a întâmplat de obicei", "M2",
                 scriere="la sfârșitul fiecărei luni"),
        Forecast("M4", "Cât de bune sunt prognozele macro", "prognozele folosite (dobânzile BNR, BCE și Fed, "
                 "inflația, PIB-ul) se scriu azi și se compară cu cifra reală când apare",
                 "eroarea, rând cu rând, față de reperul „rămâne cum e acum”", "M4",
                 scriere="o dată pe fiecare ediție nouă a scorului macro"),
        Forecast("M5", "Surpriza la BNR", "înaintea fiecărei ședințe BNR, așteptarea; după, cât s-a abătut decizia",
                 "se numără ce a făcut BET după surprize, cu numărul cazurilor", "M5",
                 scriere="în săptămâna dinaintea fiecărei ședințe BNR (prima, înaintea celei din 19.01.2027)"),
    ),
    "fundamentala": (    # din `docs/Jurnal-forecast.md`, „Planurile F1–F4” (pasul 4 al planului fundamental, ideea 4)
        Forecast("F1", "Prețul față de profit și avere, în grup", "titlurile grupului, puse în ordine după cât de "
                 "ieftine sunt față de profit (P/E) și față de averea netă (P/BV), ca pe prima pagină și în linia de sus a fișei; se "
                 "vede dacă cele ieftine câștigă mai mult decât cele scumpe",
                 "dacă cele mai ieftine au câștigat mai mult decât cele mai scumpe, la 6 și la 12 luni (corelația de "
                 "rang; treimea de sus minus cea de jos); verdict după 24 de luni judecate la 6 luni", plan=PLAN_F,
                 eveniment="F1",
                 scriere="la sfârșitul fiecărei luni, odată cu jurnalul, pe toate titlurile grupului: scorul, "
                 "treimea, P/E și P/BV cu sursa lor"),
        Forecast("E6", "Titlul bate fondul pe BET, net, în 6 luni (jurnalul vechi)", "șansa ca titlul să aducă, "
                 "net, mai mult decât TVBETETF în 6 luni; regula „ponderi egale” (cât de ieftin e față de profit și "
                 "avere și cât a căzut în ultimul an) n-a trecut proba pe istoric, jurnalul continuă: aceeași idee ca "
                 "F1, judecată ca șansă pe fiecare titlu",
                 "cât de aproape au fost șansele de ce s-a întâmplat (scorul Brier), față de reperul naiv; numai pe ce "
                 "urmează", "E6", plan="docs/Jurnal-forecast.md, „Planul regulii «ponderi egale»”",
                 scriere="la sfârșitul fiecărei luni, pe titlurile cumpărabile: reperul naiv și regula"),
        Forecast("E12", "Peste 20% net în 12 luni (jurnalul vechi)", "șansa ca titlul să aducă peste 20% net în 12 "
                 "luni (ținta ta); aceeași regulă și același jurnal ca E6",
                 "ca la E6", "E12", plan="docs/Jurnal-forecast.md, „Planul regulii «ponderi egale»”",
                 scriere="ca la E6"),
        Forecast("F2", "Rezultatul față de anul trecut", "înaintea fiecărui raport periodic, șansa ca profitul "
                 "cumulat al anului să iasă peste aceeași perioadă de anul trecut; primul sezon, trimestrul III 2026 "
                 "(în jurnal, codul P9); spune dacă raportul iese bun, nu ce face prețul: nu e semnal de cumpărare",
                 "cât de aproape au fost șansele de ce s-a întâmplat (scorul Brier), față de o regulă simplă, pe "
                 "fiecare sezon de rapoarte; verdict după cel puțin 60 de cazuri",
                 "P9", plan=PLAN_F,
                 scriere="în seara în care calendarul bvb.ro arată raportul în următoarele 7 zile; o firmă care a "
                 "publicat deja nu se scrie"),
        Forecast("F3", "Dividendul următor", "estimarea dividendului pe acțiune înainte ca firma să-l propună: "
                 "profitul anului × partea distribuită de obicei (mediana pe 3 ani) / numărul de acțiuni",
                 "cât s-a abătut estimarea de la dividendul aprobat, față de regula simplă „ca anul trecut”; verdict "
                 "după 2 ani", plan=PLAN_F,
                 scriere="în seara în care apare rezultatul anual preliminar, dacă propunerea de dividend nu e "
                 "publicată"),
        Forecast("F4", "Scorul fundamental întreg, în grup", "cele 32 de rânduri, pe fiecare titlu; mai ales, dacă "
                 "rândurile din documente adaugă ceva peste prețul singur (F1)",
                 "ca la F1, și dacă scorul întreg bate prețul singur (F1) pe aceleași luni; verdict după 24 de luni "
                 "judecate",
                 plan=PLAN_F, eveniment="F4",
                 scriere="la sfârșitul fiecărei luni, odată cu F1, pe titlurile care au scorul întreg"),
        Forecast("F5", "Clasamentul în grup, după ce a mers", "titlurile grupului care se pot vinde, puse în ordine "
                 "după cât de ieftine sunt față de celelalte (F1) și față de propria istorie (P/BV față de mediana pe "
                 "10 ani); clasamentul de pe paginile BET-NG și BET",
                 "ca la F1, la 6 și la 12 luni; verdict după 24 de luni judecate", plan="docs/Jurnal-forecast.md, "
                 "„Planul F5”", eveniment="F5",
                 scriere="la sfârșitul fiecărei luni, odată cu F1, numai pe firmele care se pot vinde"),
        Forecast("F6", "Modelul care învață din trecut, în grup", "titlurile grupului care se pot vinde, puse în "
                 "ordine după o notă din patru cifre (cât de ieftine sunt față de profit și avere, dividendul pe 12 "
                 "luni, cât a urcat prețul în 12 luni), cu greutăți învățate o singură dată din 2017–2026 și înghețate",
                 "ca F5, pe aceleași firme, la 6 și la 12 luni; verdict după 24 de luni judecate; pe trecutul pe care "
                 "a învățat nu se judecă", plan="docs/Jurnal-forecast.md, „Planul F6”", eveniment="F6",
                 scriere="la sfârșitul fiecărei luni, odată cu F5, numai pe firmele care se pot vinde"),
        # C1, etapa G, pasul 2 (`conducerea_c1`): scris lunar din 24.11.2026; lipsea de aici (pasul 1 al planului
        # autorului din 24.11.2026, „paginile teoretice la zi”)
        Forecast("C1", "Conducerea cumpără", "firmele din cele 33 în care conducerea (consiliul, directorii și cei "
                 "apropiați lor) a cumpărat în luna încheiată mai mult decât a vândut, din notificările de pe bvb.ro; "
                 "se așteaptă ca acțiunea să meargă peste bursă (BET-TR) în următoarele 60 de ședințe. Pe trecut, pe "
                 "BVB, n-a trecut proba: 41 din 100 de cazuri peste bursă, față de 38 într-o zi oarecare",
                 "partea cazurilor peste BET-TR la 60 de ședințe, față de o zi oarecare a aceleiași firme; verdict "
                 "după 24 de cazuri judecate", plan="docs/Jurnal-forecast.md, „Planul C1”", eveniment="C1",
                 scriere="la sfârșitul fiecărei luni, odată cu F1, pe fiecare firmă cu cumpărări nete în luna încheiată"),
    ),
    "tehnica": (        # din `docs/Jurnal-forecast.md`, „Planurile T1–T4” (pasul 4 al planului tehnic, ideea 3)
        Forecast("T1", "Starea fiecărui titlu", "o etichetă pe fiecare titlu, ca starea bursei (M1): urcă hotărât, "
                 "coboară hotărât sau se plimbă; agitat sau liniștit; aproape de vârf sau departe de el",
                 "nu se judecă singur: e starea în care citim celelalte forecasturi, ca să vedem pe ce stări au mers",
                 plan=PLAN_T,
                 scriere="în ultima zi de bursă a fiecărei luni, pe toate titlurile grupului, cu trendul pe "
                 "săptămâni alături"),
        Forecast("T2", "Cât se va mișca prețul", "un interval de preț în care titlul ar trebui să stea peste o lună "
                 "(20 de zile de bursă), în 8 cazuri din 10, socotit din cât s-a mișcat în ultimul an; spune cât de "
                 "lat, nu încotro",
                 "de câte ori prețul a rămas în interval (ar trebui 8 din 10), față de un interval făcut doar din "
                 "istoria titlului; verdict după 12 luni de scrieri", plan=PLAN_T,
                 scriere="lunar, pe titlurile grupului cu cel puțin un an de istoric"),
        Forecast("T3", "Șansa de a atinge prețul tău de vânzare", "pe fiecare acțiune pe care o ai, șansa ca PREȚ "
                 "VÂNZARE să fie atins într-o lună și în trei luni; pe toate titlurile grupului, la fel, pentru o "
                 "creștere de 10%, judecată separat",
                 "cât de aproape au fost șansele de ce s-a întâmplat (scorul Brier), față de o regulă simplă: cât de "
                 "des a urcat titlul atât de mult în trecut; verdict după cel puțin 60 de cazuri; alături, ca "
                 "informație: în cazurile neatinse, cât s-a mișcat prețul până la sfârșitul orizontului", plan=PLAN_T,
                 scriere="lunar, pe pozițiile cu ținta peste prețul zilei, și la fiecare cumpărare nouă"),
        Forecast("T4", "Puterea față de bursă și de domeniu", "titlurile grupului, puse în ordine după cât au urcat în "
                 "6 luni față de bursă și de firmele din domeniu; se vede dacă cele mai puternice merg mai bine în "
                 "următoarele 3 luni. Pe trecut, pe BVB, a mers invers: de aceea se judecă numai pe ce urmează",
                 "dacă primele din ordine au câștigat mai mult decât ultimele, la 3 luni; verdict după 24 de luni "
                 "judecate", plan=PLAN_T, eveniment="T4",
                 scriere="lunar, pe titlurile grupului cu 6 luni de istoric"),
    ),
}

# la ce decizie ajută fiecare (pasul 2 al planului forecasturilor, aprobat de autor pe 20.11.2026)
DECIZII = {
    "M1": "condiție: starea în care citim celelalte", "M2": "banii noi, în acțiuni sau în Fidelis?",
    "M4": "cât să crezi coloanele „viitor” ale scorului macro", "M5": "niciuna: o descriere, cu numărul cazurilor",
    "F1": "ce aleg din grup", "E6": "cumpăr titlul sau fondul pe BET?", "E12": "cumpăr? (ținta ta de 20%)",
    "F2": "niciuna încă: spune dacă raportul iese bun", "F3": "cumpăr pentru dividend sau aștept?",
    "F4": "ce aleg din grup", "F5": "ce aleg din grup (clasamentul de pe BET-NG și BET)", "F6": "ce aleg din grup (alături de F5)",
    "C1": "niciuna încă: o informație de citit pe fișă (proba pe trecut n-a trecut)", "T1": "condiție: starea în care citim celelalte",
    "T2": "unde pun ordinul; cât de departe e realist", "T3": "păstrez PREȚ VÂNZARE sau îl mut?",
    "T4": "ce aleg din grup",
}
# ordinea liniei de sus: întâi stările (pasul 1a, rândul 3), apoi pe analize
LINIA = ("M1", "T1", "M2", "M4", "M5", "F1", "E6", "E12", "F2", "F3", "F4", "F5", "F6", "C1", "T2", "T3", "T4")


def toate() -> dict:
    """{cod: Forecast}, din toate analizele."""
    return {f.cod: f for ff in FORECASTURI.values() for f in ff}


def vechi_acum(jurnal=JURNAL) -> dict:
    """{„E6”|„E12”: (ziua ultimei scrieri, șansa reperului naiv, câte titluri cu reperul, câte cu regula)}: ce spune
    jurnalul vechi la ultima scriere (nu se reface: e scris)."""
    r: dict = {}
    if Path(jurnal).exists():
        for l in Path(jurnal).read_text(encoding="utf-8").splitlines():
            x = json.loads(l) if l.strip() else {}
            if x.get("eveniment") in ("E6", "E12"):
                r.setdefault(x["eveniment"], []).append(x)
    out = {}
    for ev, xs in r.items():
        zi = max(x["scris"] for x in xs)
        ult = [x for x in xs if x["scris"] == zi]
        rep = [float(x["p"]) for x in ult if x.get("regula", "").startswith("reper")]
        out[ev] = (zi, rep[0] if rep else None, len(rep), len(ult) - len(rep))
    return out


def stare(f: Forecast, jurnal=JURNAL, rezultate=P9_REZULTATE, dupa=DUPA) -> str:
    """Starea jurnalului pe forecast, în cuvinte."""
    if not f.eveniment:
        if f.plan:
            return f"neînceput: planul scris ({f.plan}); încă nescris"
        return "neînceput: planul se scrie înaintea primei scrieri"
    if f.eveniment == "M1":
        from mymoneylab import regim
        return regim.stare()
    if f.eveniment == "M2":
        from mymoneylab import actiuni_fidelis
        return actiuni_fidelis.stare()
    if f.eveniment == "M4":
        from mymoneylab import prognoze_macro
        return prognoze_macro.stare()
    if f.eveniment in ("E6", "E12"):
        v = vechi_acum(jurnal).get(f.eveniment)
        if not v:
            return "nimic scris încă"
        from datetime import date
        z = date.fromisoformat(v[0])
        luni = 6 if f.eveniment == "E6" else 12
        primul = date(z.year + (z.month + luni - 1) // 12, (z.month + luni - 1) % 12 + 1, z.day)
        return (f"{v[2] + v[3]} scrise înainte, ultima scriere {z:%d.%m.%Y} ({v[2]} cu reperul, {v[3]} cu regula); "
                f"nejudecat încă (primele rezultate după {primul:%d.%m.%Y})")
    if f.eveniment in ("F1", "F4", "F5", "F6", "T4"):        # locurile în grup (etapa F, pașii 4 și 5)
        from mymoneylab import comparatie_grup
        return comparatie_grup.stare(f.eveniment, f.plan)
    if f.eveniment == "M5":
        from mymoneylab import surpriza_bnr
        j = surpriza_bnr.citeste()
        if j:                                       # seriile se încarcă numai când e ceva de judecat
            from mymoneylab import serii_macro, tehnic
            j = surpriza_bnr.judeca(j, serii_macro.incarca().get("bnr", {}), tehnic.bet_la_zi())
        return surpriza_bnr.stare(j).removeprefix("M5: ")
    scrise = set()
    if Path(jurnal).exists():
        for r in Path(jurnal).read_text(encoding="utf-8").splitlines():
            x = json.loads(r) if r.strip() else {}
            if x.get("eveniment") == f.eveniment and not x.get("regula", "").startswith("reper"):
                scrise.add(x["simbol"])
    judecate = set()
    if f.eveniment == "P9" and Path(rezultate).exists():
        with open(rezultate, newline="", encoding="utf-8") as fis:
            judecate = {r["simbol"] for r in csv.DictReader(fis)} & scrise
    t = f"{len(scrise)} scrise înainte; " + (f"{len(judecate)} judecate" if judecate else "nejudecat încă")
    if f.eveniment == "P9" and Path(dupa).exists():
        n = sum(1 for r in Path(dupa).read_text(encoding="utf-8").splitlines() if r.strip())
        t += f"; alte {n}, aplicate după publicare (informație, nu judecată)"
    return t


@dataclass(frozen=True)
class PeFirma:
    """Un forecast scris pe o firmă, cu ce a ieșit (pagina „Forecast”, „Pe firme”)."""
    simbol: str
    eveniment: str
    scris: str              # ziua scrierii, ISO
    date_pana_la: str       # ultima zi a datelor folosite, ISO
    sanse: tuple            # (regula, șansa), în ordinea din jurnal
    iesit: bool | None      # None: nejudecat încă


def pe_firme(jurnal=JURNAL, rezultate=P9_REZULTATE) -> list[PeFirma]:
    """Forecasturile din jurnal scrise pe firme, după planul de acum (azi, numai P9), cu rezultatul, unde a apărut:
    P9 a ieșit când profitul pe 9 luni e peste cel de anul trecut (`p9-rezultate.csv`)."""
    pe: dict = {}
    if Path(jurnal).exists():
        for r in Path(jurnal).read_text(encoding="utf-8").splitlines():
            x = json.loads(r) if r.strip() else {}
            if x.get("eveniment") == "P9":
                pe.setdefault(x["simbol"], []).append(x)
    iesit = {}
    if Path(rezultate).exists():
        with open(rezultate, newline="", encoding="utf-8") as fis:
            iesit = {r["simbol"]: float(r["profit_9l"]) > float(r["profit_9l_an_trecut"]) for r in csv.DictReader(fis)}
    return [PeFirma(s, "P9", xs[0]["scris"], xs[0]["date_pana_la"], tuple((x["regula"], float(x["p"])) for x in xs),
                    iesit.get(s)) for s, xs in sorted(pe.items())]


def vechi(jurnal=JURNAL) -> tuple:
    """(câte rânduri, ziua) din jurnalul vechi: E6 și E12, regula „ponderi egale”, care n-a trecut proba; jurnalul
    lor continuă (un document de lucru privat), ca informație."""
    n, zile = 0, set()
    if Path(jurnal).exists():
        for r in Path(jurnal).read_text(encoding="utf-8").splitlines():
            x = json.loads(r) if r.strip() else {}
            if x.get("eveniment") in ("E6", "E12"):
                n += 1
                zile.add(x["scris"])
    return n, (max(zile) if zile else "")
