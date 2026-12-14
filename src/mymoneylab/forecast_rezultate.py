"""Forecastul F2 al paginii „Analize”: rezultatul pe 9 luni față de anul trecut, scris înaintea raportului pe
trimestrul III (propunerea validată de autor, 18.11.2026, un document de lucru privat; planul
comis înainte: `docs/Jurnal-forecast.md`, „P9”).

**Ce înseamnă.** Înainte ca o firmă să-și publice rezultatele pe trimestrul III, scriem în jurnal șansa ca profitul ei pe
primele 9 luni din 2026 să iasă peste cel pe primele 9 luni din 2025. După publicare, raportul spune dacă a ieșit; Brier-ul
(media lui (p − rezultat)²) arată dacă regula știe mai mult decât reperul naiv.

**Evenimentul `P9`**: profitul net pe 9 luni 2026 > profitul net pe 9 luni 2025, amândouă din raportul pe trimestrul III
2026 (coloana de comparație a aceluiași raport), pe baza cifrelor de intrare (`Intrare.baza`): la grup, partea
acționarilor companiei-mamă, unde raportul o dă; altfel, profitul net al raportului.

**Regula `s1_persistenta`, versiunea 1** (exercițiu, netestat; pragurile alese, nu căutate pe trecut): semestrul I e
două treimi din cele 9 luni, deci sensul lui tinde să rămână. Creșterea pe semestrul I față de semestrul I 2025:
  - anul trecut cu profit: ≥ +10% → 0,80; între 0 și +10% → 0,60; între −10% și 0 → 0,40; ≤ −10% → 0,20;
  - anul trecut cu pierdere (sau zero): mai bine decât anul trecut → 0,70; altfel → 0,30.
**Reperul naiv** (`REPER`): de câte ori a crescut profitul anual față de anul dinainte, pe toate perechile (firmă, an)
din `date/piata/bvb/fundamentale.json`, 2017–2025: 130 din 238 = 0,5462; același pentru toate firmele.

**Intrările** (`INTRARI`) le transcrie agentul din raportul pe semestrul I al firmei, cu sursa; codul nu citește PDF-uri.
**Judecata** (`judeca`): din `rezultate_la_zi`, rândul firmei cu `sfarsit` 30.09.2026 și 9 luni; până atunci, None.

**Ce nu acoperă:** câștigurile o singură dată (la fonduri, reevaluările portofoliului) intră în profit, ca în raport;
la PE, cifrele în milioane de euro, rotunjite de firmă la o zecimală; firmele care au publicat înainte de 18.11.2026 nu
sunt aici (ele, separat, „aplicat după publicare”, nu în jurnal).

`py -m mymoneylab.forecast_rezultate`: arată forecasturile de azi; `--scrie`: le adaugă în jurnal; `--dupa`,
`--scrie-dupa`: aceeași regulă pe firmele care publicaseră deja, scrisă în `DUPA`, nu în jurnal.
"""
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from mymoneylab import jurnal_forecast as jf

EVENIMENT = "P9"
REGULA = "s1_persistenta"
VERSIUNE = "1"
REPER = Decimal("0.5462")          # 130 / 238, vezi capul modulului
SCRIS = "2026-11-18"


@dataclass(frozen=True)
class Intrare:
    simbol: str
    s1: Decimal               # profitul net pe semestrul I 2026
    s1_trecut: Decimal        # același, semestrul I 2025, din același raport
    unitate: str
    baza: str                 # „grup, partea companiei-mamă”, „grup”, „individual”
    publicat_s1: str          # ziua raportului pe semestrul I (ultima zi de date folosită)
    rezultate_t3: str         # ziua din calendarul financiar bvb.ro
    sursa: str


_I = "https://bvb.ro/infocont/infocont26/"
INTRARI = (
    Intrare("AROBS", Decimal("22525823"), Decimal("10203609"), "lei", "grup", "2026-08-27", "2026-11-19",
            _I + "AROBS_20260827181828_RO-AROBS-Raport-S1-2026-27082026.pdf (contul de profit, „PROFIT NET”)"),
    Intrare("CFH", Decimal("63.6"), Decimal("47.5"), "mil. lei", "grup", "2026-08-20", "2026-11-19",
            _I + "CFH_20260819175155_CFH-Raport-S1-2026-RO.pdf (p. rezumat, „Profitul net”)"),
    Intrare("EAI", Decimal("27935205"), Decimal("25770278"), "lei", "grup", "2026-08-21", "2026-11-20",
            _I + "EAI_20260821165248_EAI-S1-2026-RO.pdf („Profit net”)"),
    Intrare("M", Decimal("-27799153"), Decimal("-2561023"), "lei", "grup, partea companiei-mamă", "2026-08-28",
            "2026-11-20", "date/piata/rezultate/rezultate-la-zi.csv (raportul S1 2026)"),
    Intrare("SNN", Decimal("1079630144"), Decimal("826910137"), "lei", "grup, partea companiei-mamă", "2026-08-14",
            "2026-11-20", "date/piata/rezultate/rezultate-la-zi.csv (raportul S1 2026)"),
    Intrare("TLV", Decimal("2415415"), Decimal("1944731"), "mii lei", "grup, partea companiei-mamă", "2026-08-21",
            "2026-11-20", _I + "TLV_20260821153319_Rezultate-financiare-30-06-2026.pdf („Acționarilor Băncii”)"),
    Intrare("EVER", Decimal("224836174"), Decimal("110460666"), "lei", "grup", "2026-09-15", "2026-11-23",
            _I + "EVER_20260915174829_20260915-Raport-semestrial-si-SF-consolidate-S1-2026.pdf („Profit net”, nu "
                 "„rezultatul net”, care adaugă câștigul din vânzările FVTOCI)"),
    Intrare("IMP", Decimal("1164"), Decimal("9099"), "mii euro", "grup", "2026-08-19", "2026-11-23",
            _I + "IMP_20260819181446_Raport-S1-2026-IMP.pdf („Profit net (mii euro)”)"),
    Intrare("TGN", Decimal("285001580"), Decimal("503574330"), "lei", "grup, partea companiei-mamă", "2026-08-14",
            "2026-11-23", "date/piata/rezultate/rezultate-la-zi.csv (raportul S1 2026)"),
    Intrare("PE", Decimal("9.1"), Decimal("34.0"), "mil. euro", "grup", "2026-08-31", "2026-11-24",
            _I + "PE_20260831192329_RO-PE-S1-2026-Raport-31Aug2026.pdf („Profit net”, nu cel normalizat)"),
    Intrare("ATB", Decimal("15486690"), Decimal("59123795"), "lei", "individual", "2026-08-17", "2026-11-26",
            _I + "ATB_20260817080539_H1-2026-Report.pdf („Net profit”)"),
    Intrare("LION", Decimal("444334625"), Decimal("203760501"), "lei", "individual", "2026-08-28", "2026-11-27",
            "https://bvb.ro/Bilanturi/LION/LION_S_2026.pdf (formularul MF)"),
    Intrare("LONG", Decimal("529448101"), Decimal("108488607"), "lei", "individual", "2026-08-31", "2026-11-27",
            _I + "LONG_20260831153006_Longshield-Raport-S1-2026-RO.pdf (tabelul 4.3)"),
    Intrare("SFG", Decimal("13.6"), Decimal("12.6"), "mil. lei", "grup", "2026-08-31", "2026-11-27",
            _I + "SFG_20260828215716_SFG-S1-2026-RO.pdf („profitul net a crescut cu 7,8% … 13,6 milioane”; anul "
                 "trecut = 13,6 / 1,078)"),
    Intrare("TTS", Decimal("0.2"), Decimal("-20.7"), "mil. lei", "grup", "2026-08-31", "2026-11-27",
            _I + "TTS_20260831172524_Raport-curent---rezultate-financiare-S1-2026.pdf („profit net de 0,2 mil. lei "
                 "(+20,9 mil. lei comparativ cu S1_2025)”)"),
)


# Firmele din BET-XT care publicaseră deja pe trimestrul III la 18.11.2026 (cererea autorului): aceeași regulă, aplicată
# după publicare, scrisă separat (`DUPA`), nu în jurnal. Intrările s-au transcris înainte de deschiderea rapoartelor pe
# 9 luni; la FP și TRP, cifra pe 9 luni era deja în `rezultate-la-zi.csv` (regula e mecanică, nu se schimbă de la ea).
DUPA = jf.FISIER.with_name("p9-aplicat-dupa.jsonl")
INTRARI_DUPA = (
    Intrare("SNP", Decimal("1802"), Decimal("2088"), "mil. lei", "grup, partea companiei-mamă", "2026-07-31",
            "2026-10-29", _I + "SNP_20260731073532_OMV-Petrom-Noutati-Investitori-T2-2026.pdf („Profit net atribuibil "
                              "actionarilor societatii-mama”, S1/26 și S1/25)"),
    Intrare("SNG", Decimal("1735.9"), Decimal("1679.2"), "mil. lei", "grup", "2026-08-13", "2026-11-13",
            _I + "SNG_20260813164929_Introducere-la-Raport-Semestrul-1-2026.pdf („Profit net”)"),
    Intrare("H2O", Decimal("2571"), Decimal("1587"), "mil. lei", "grup", "2026-08-11", "2026-11-16",
            _I + "H2O_20260811190800_H2O-RO-S1-2026-Sinteza.pdf („Profit net”)"),
    Intrare("BRD", Decimal("784"), Decimal("764"), "mil. lei", "grup", "2026-07-30", "2026-10-29",
            _I + "BRD_20260730075522_BRD-Raport-semestrial-30062026.pdf („profit net de 784 milioane … 764”)"),
    Intrare("EL", Decimal("457.5"), Decimal("421.4"), "mil. lei", "grup", "2026-08-31", "2026-11-16",
            _I + "EL_20260831180959_20260831-ELSA-RO-Results-S1-2026-Raport-IFRS-vf.pdf („Profit net”)"),
    Intrare("DIGI", Decimal("-48227"), Decimal("5042"), "mii euro", "grup, partea companiei-mamă", "2026-08-14",
            "2026-11-13", _I + "DIGI_20260814073631_Digi---Raport-financiar-S1-2026.pdf (6 luni, „Atribuibil "
                              "proprietarilor”)"),
    Intrare("TEL", Decimal("356"), Decimal("256"), "mil. lei", "grup", "2026-08-13", "2026-11-13",
            _I + "TEL_20260813155023_Pachet-raportare-S1-2026-RO.pdf („Profit net”)"),
    Intrare("FP", Decimal("324.6"), Decimal("140.6"), "mil. lei", "individual", "2026-08-14", "2026-11-13",
            _I + "FP_20260814173311_Raport-rezultate-S1-2026.pdf („Profitul perioadei”)"),
    Intrare("ONE", Decimal("79.2"), Decimal("247.5"), "mil. lei", "grup", "2026-08-25", "2026-11-12",
            _I + "ONE_20260825203658_ONE-S1-2026-RO-Full.pdf („79,2 milioane … în scădere cu 68%”; anul trecut = "
                 "79,2 / 0,32)"),
    Intrare("TRANSI", Decimal("94.85"), Decimal("108.51"), "mil. lei", "individual", "2026-08-25", "2026-11-13",
            _I + "TRANSI_20260825164401_Raport-S1-2026-Transilvania-Investments---RO-s.pdf („94,85 milioane lei, mai "
                 "mic cu 12,59%”; anul trecut = 94,85 / 0,8741)"),
    Intrare("AQ", Decimal("-21.11"), Decimal("29.26"), "mil. lei", "grup", "2026-08-12", "2026-11-12",
            _I + "AQ_20260812173443_AQ---Raport-CA-S1-2026-final.pdf („Profit Net”)"),
    Intrare("BVB", Decimal("13.8"), Decimal("1.48"), "mil. lei", "grup", "2026-08-12", "2026-11-17",
            _I + "BVB_20260812183738_Sumar-Raport-semestrial-S12026.pdf („Profit net al Grupului BVB”)"),
    Intrare("TRP", Decimal("-4.006"), Decimal("3.4"), "mil. lei", "grup", "2026-08-05", "2026-11-05",
            _I + "TRP_20260805081215_Grupul-TeraPlast-cre-te-veniturile-i-mbun-t-e-te-marja-b.pdf („Rezultatul net "
                 "a fost de -4 milioane … 3,4”)"),
    Intrare("COTE", Decimal("12.346"), Decimal("22.568"), "mil. lei", "individual", "2026-08-13", "2026-11-12",
            _I + "COTE_20260813180148_Sinteza-raport-sem-I-2026-ST-BVB-CU-NR-RO.pdf („Profit net”)"),
)


def scrie_dupa(intrari=INTRARI_DUPA, cale=DUPA, scris: str = SCRIS) -> int:
    """Rândurile „aplicat după publicare”: o dată, numai se adaugă; o firmă scrisă deja oprește."""
    import json
    from pathlib import Path
    vechi = {json.loads(x)["simbol"] for x in Path(cale).read_text(encoding="utf-8").splitlines()
             if x.strip()} if Path(cale).exists() else set()
    noi = [x for x in intrari if x.simbol not in vechi]
    if len(noi) != len(intrari):
        raise ValueError(f"scrise deja: {sorted(vechi & {x.simbol for x in intrari})}")
    with open(cale, "a", encoding="utf-8", newline="\n") as f:
        for x in noi:
            f.write(json.dumps({"scris": scris, "simbol": x.simbol, "eveniment": EVENIMENT, "regula": REGULA,
                                "versiune": VERSIUNE, "p": str(p(x.s1, x.s1_trecut)), "reper": str(REPER),
                                "aplicat_dupa_publicare": True, "s1": str(x.s1), "s1_trecut": str(x.s1_trecut),
                                "unitate": x.unitate, "baza": x.baza, "publicat_s1": x.publicat_s1,
                                "rezultate_t3": x.rezultate_t3, "sursa": x.sursa}, ensure_ascii=False) + "\n")
    return len(noi)

def p(s1: Decimal, s1_trecut: Decimal) -> Decimal:
    """Șansa evenimentului P9 după regula `s1_persistenta` v1 (capul modulului)."""
    if s1_trecut <= 0:
        return Decimal("0.70") if s1 > s1_trecut else Decimal("0.30")
    g = (s1 - s1_trecut) / s1_trecut
    if g >= Decimal("0.10"):
        return Decimal("0.80")
    if g >= 0:
        return Decimal("0.60")
    if g > Decimal("-0.10"):
        return Decimal("0.40")
    return Decimal("0.20")


def forecasturi(intrari=INTRARI, scris: str = SCRIS) -> list:
    rez = []
    for x in intrari:
        rez.append(jf.Forecast(scris, x.publicat_s1, x.simbol, EVENIMENT, str(p(x.s1, x.s1_trecut)), REGULA, VERSIUNE))
        rez.append(jf.Forecast(scris, x.publicat_s1, x.simbol, EVENIMENT, str(REPER), "reper_naiv_p9", "1"))
    return rez


def detalii(intrari=INTRARI, scris: str = SCRIS) -> list[dict]:
    return [{"scris": scris, "simbol": x.simbol, "regula": REGULA, "versiune": VERSIUNE, "s1": str(x.s1),
             "s1_trecut": str(x.s1_trecut), "unitate": x.unitate, "baza": x.baza, "rezultate_t3": x.rezultate_t3,
             "sursa": x.sursa} for x in intrari]


def judeca(simbol: str, rezultate: dict) -> bool | None:
    """True / False dacă raportul pe 9 luni 2026 e transcris în `rezultate_la_zi`; altfel None."""
    r = rezultate.get(simbol)
    if r is None or r.sfarsit != date(2026, 9, 30) or r.luni != 9:
        return None
    return r.profit_perioada > r.profit_perioada_an_trecut


def _pc(x: Intrare) -> str:
    if x.s1_trecut <= 0:
        return "anul trecut pierdere"
    return f"{(x.s1 - x.s1_trecut) / x.s1_trecut * 100:+.1f}%".replace(".", ",")


def main(argv) -> int:
    for x in sorted(INTRARI, key=lambda i: i.rezultate_t3):
        print(f"{x.rezultate_t3}  {x.simbol:6} S1 {x.s1} față de {x.s1_trecut} {x.unitate} ({_pc(x)})  "
              f"p = {p(x.s1, x.s1_trecut)}  reper {REPER}")
    if "--scrie" in argv:
        n = jf.adauga(forecasturi())
        jf.adauga_detalii(detalii())
        print(f"scrise în jurnal: {n} rânduri")
    if "--dupa" in argv:
        for x in INTRARI_DUPA:
            print(f"{x.rezultate_t3}  {x.simbol:6} S1 {x.s1} față de {x.s1_trecut} {x.unitate} ({_pc(x)})  "
                  f"p = {p(x.s1, x.s1_trecut)}  (aplicat după publicare)")
    if "--scrie-dupa" in argv:
        print(f"scrise în {DUPA.name}: {scrie_dupa()} rânduri")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
