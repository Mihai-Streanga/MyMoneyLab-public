"""Seriile macro pe trecut, pentru proba scorului final (un document de lucru privat).

**Ce înseamnă.** Scorul macro de azi (`macro_scor.FACTORI`) are cifrele citite de mână, pe ziua ediției. Ca să se
poată socoti „la data lui” pe 2017–2026, fiecare rând care nu cere citirea unui document are nevoie de seria lui pe
ani. Aici se aduc din surse publice și se păstrează în `FISIER`, cu adresa și ziua citirii.

**Sursele** (FRED, folosit la ediția de azi, refuză conexiunea din scripturi; s-au luat sursele primare):
- dobânda BNR și a Fed: BIS, „Central bank policy rates” (zilnic). Pentru Fed, BIS dă mijlocul intervalului; limita de
  sus = mijlocul + 0,125 (intervalul e lat de 0,25 puncte din decembrie 2008). Regula se uită numai la mișcare.
- dobânda BCE (facilitatea de depozit): BCE, Data Portal, `FM.D.U2.EUR.4F.KR.DFR.LEV`;
- inflația României: Eurostat, HICP, rata anuală, lunar (`prc_hicp_minr`, ECOICOP 2, care a înlocuit `prc_hicp_manr`);
- PIB-ul României: Eurostat, `namq_10_gdp`, creșterea față de același trimestru, ajustată sezonier (SCA);
- randamentul titlurilor de stat pe 10 ani: Eurostat, `irt_lt_mcby_m` (seria din capitolul macro);
- S&P 500: Yahoo Finance, `^GSPC`, închiderea zilei (egală cu FRED `SP500` pe 30.09.2026 și 13.11.2026, cifrele
  ediției de azi);
- inflația americană: BLS, `CUUR0000SA0` (indicele prețurilor de consum), lunar;
- Brent: EIA, `RBRTE`, zilnic (aceeași sursă ca FRED `DCOILBRENTEU`);
- VIX: Cboe, `VIX_History.csv`, închiderea zilei;
- leul față de euro: BNR, pe disc (`curs_bnr`), nu aici.

**Seara** (din 19.11.2026; `descarca_actiuni --seara`, o dată pe zi): `actualizeaza` aduce fiecare serie separat;
una care nu vine o lasă pe cea de pe disc, cu ziua ei de citire (`citite`), și ajunge în jurnal. De aici citește
scorul macro de acum (`macro_la_zi`).

`py -m mymoneylab.serii_macro --descarca`: aduce tot și rescrie `FISIER`; `--actualizeaza`: ca seara; fără argumente:
ce e pe disc, pe scurt.
"""
import csv
import io
import json
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "macro" / "serii-trecut.json"
DE_LA = "2015-01-01"
_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
_EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

SURSE = {
    "bnr": "https://stats.bis.org/api/v1/data/WS_CBPOL/D.RO?startPeriod={de_la}&format=csv",
    "fed": "https://stats.bis.org/api/v1/data/WS_CBPOL/D.US?startPeriod={de_la}&format=csv",
    "bce": "https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV?format=csvdata&startPeriod={de_la}",
    "inflatie": _EUROSTAT + "prc_hicp_minr?geo=RO&coicop18=TOTAL&unit=RCH_A&sinceTimePeriod=2015-01",
    "pib": _EUROSTAT + "namq_10_gdp?geo=RO&unit=CLV_PCH_SM&s_adj=SCA&na_item=B1GQ&sinceTimePeriod=2015-Q1",
    "titluri_10_ani": _EUROSTAT + "irt_lt_mcby_m?geo=RO&sinceTimePeriod=2015-01",
    "sp500": "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?period1=1420070400&period2={pana}&interval=1d",
    "cpi_sua": "https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0?startyear={a}&endyear={b}",
    "brent": "https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls",
    "vix": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
}
NOTE = {
    "fed": "limita de sus = mijlocul intervalului dat de BIS + 0,125",
    "inflatie": "lună (AAAA-LL) → rata anuală, %",
    "pib": "trimestru (AAAA-Tn) → creșterea față de același trimestru al anului trecut, %, ajustată sezonier",
    "titluri_10_ani": "lună → randamentul mediu al lunii, %",
    "cpi_sua": "lună → indicele (1982–84 = 100)",
}


def _ia(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=_UA), timeout=120) as r:
        return r.read()


def _schimbari(zile: dict) -> dict:
    """Ziua → valoarea, păstrând numai zilele în care valoarea se schimbă (dobânzile), plus ultima zi a seriei: ea
    spune până când e publicată (BIS și BCE pot rămâne în urmă cu câteva zile după o ședință)."""
    rez, inainte = {}, None
    for z in sorted(zile):
        if zile[z] != inainte:
            rez[z] = zile[z]
            inainte = zile[z]
    if zile:
        rez[max(zile)] = zile[max(zile)]
    return rez


def _bis(text: str, plus: float = 0.0) -> dict:
    zile = {x["TIME_PERIOD"]: round(float(x["OBS_VALUE"]) + plus, 4)
            for x in csv.DictReader(io.StringIO(text)) if x["OBS_VALUE"] not in ("", "NaN")}
    return _schimbari(zile)


def _bce(text: str) -> dict:
    return _schimbari({x["TIME_PERIOD"]: float(x["OBS_VALUE"]) for x in csv.DictReader(io.StringIO(text))
                       if x["OBS_VALUE"]})


def _eurostat(d: dict) -> dict:
    inv = {v: k for k, v in d["dimension"]["time"]["category"]["index"].items()}
    return {inv[int(k)].replace("-Q", "-T"): v for k, v in sorted(d["value"].items(), key=lambda kv: int(kv[0]))}


def _yahoo(d: dict) -> dict:
    from datetime import datetime, timezone
    r = d["chart"]["result"][0]
    rez = {}
    for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
        if c is not None:
            z = (datetime.fromtimestamp(t, timezone.utc) - timedelta(hours=5)).date()   # ora New York
            rez[z.isoformat()] = round(c, 2)
    return rez


def _bls(bucati: list) -> dict:
    rez = {}
    for d in bucati:
        if d.get("status") != "REQUEST_SUCCEEDED":
            raise ValueError(f"BLS: {d.get('status')} {d.get('message')}")
        for x in d["Results"]["series"][0]["data"]:
            if x["period"].startswith("M") and x["period"] != "M13" and x["value"] not in ("-", ""):
                rez[f"{x['year']}-{x['period'][1:]}"] = float(x["value"])
    return dict(sorted(rez.items()))


def _eia(continut: bytes) -> dict:
    import xlrd
    s = xlrd.open_workbook(file_contents=continut).sheet_by_name("Data 1")
    rez = {}
    for i in range(3, s.nrows):
        zi, v = s.row_values(i)[:2]
        if v != "":
            rez[(date(1899, 12, 30) + timedelta(days=int(zi))).isoformat()] = float(v)
    return {k: v for k, v in rez.items() if k >= DE_LA}


def _cboe(text: str) -> dict:
    rez = {}
    for x in csv.DictReader(io.StringIO(text)):
        l, z, a = x["DATE"].split("/")
        k = f"{a}-{l}-{z}"
        if k >= DE_LA:
            rez[k] = float(x["CLOSE"])
    return rez


def _adrese(azi: date) -> dict:
    pana = int((azi + timedelta(days=1) - date(1970, 1, 1)).total_seconds())
    return {k: v.format(de_la=DE_LA, pana=pana, a="{a}", b="{b}") for k, v in SURSE.items()}


def aduce(k: str, azi: date, ia=_ia) -> dict:
    """O serie, citită de la sursa ei; goală: ValueError."""
    u = _adrese(azi)
    if k in ("bnr", "fed"):
        s = _bis(ia(u[k]).decode("utf-8"), plus=0.125 if k == "fed" else 0.0)
    elif k == "bce":
        s = _bce(ia(u[k]).decode("utf-8"))
    elif k in ("inflatie", "pib", "titluri_10_ani"):
        s = _eurostat(json.loads(ia(u[k])))
    elif k == "sp500":
        s = {z: v for z, v in _yahoo(json.loads(ia(u[k]))).items() if z < azi.isoformat()}   # azi: ședința nu s-a încheiat
    elif k == "cpi_sua":
        s = _bls([json.loads(ia(u[k].format(a=a, b=b))) for a, b in ((2014, 2023), (2024, azi.year))])
    elif k == "brent":
        s = _eia(ia(u[k]))
    elif k == "vix":
        s = _cboe(ia(u[k]).decode("utf-8"))
    else:
        raise KeyError(k)
    if not s:
        raise ValueError(f"seria {k} a venit goală")
    return s


def descarca(azi: date, ia=_ia) -> dict:
    """Toate seriile, cu adresele; o serie care nu vine oprește (nimic scris pe jumătate)."""
    serii = {k: aduce(k, azi, ia) for k in SURSE}
    return {"citit": azi.isoformat(), "citite": {k: azi.isoformat() for k in serii}, "surse": SURSE, "note": NOTE,
            "serii": serii}


def actualizeaza(azi: date, cale=FISIER, ia=_ia) -> tuple[dict, list[str]]:
    """Seara: fiecare serie adusă separat; una care nu vine rămâne cea de pe disc, cu ziua ei de citire. Întoarce
    (conținutul scris, erorile: „serie: motiv”)."""
    vechi = json.loads(Path(cale).read_text(encoding="utf-8")) if Path(cale).exists() else {}
    serii = dict(vechi.get("serii", {}))
    citite = dict(vechi.get("citite") or {k: vechi.get("citit", "") for k in serii})
    erori = []
    for k in SURSE:
        try:
            serii[k] = aduce(k, azi, ia)
            citite[k] = azi.isoformat()
        except Exception as ex:                  # noqa: BLE001 — o sursă căzută nu le oprește pe celelalte
            erori.append(f"{k}: {type(ex).__name__}: {ex}")
    d = {"citit": azi.isoformat(), "citite": citite, "surse": SURSE, "note": NOTE, "serii": serii}
    if len(erori) < len(SURSE):
        scrie(d, cale)
    return d, erori


def scrie(d: dict, cale=FISIER) -> None:
    Path(cale).parent.mkdir(parents=True, exist_ok=True)
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")


def citite(cale=FISIER) -> dict:
    """Numele seriei → ziua în care a fost citită (ISO); fișierele de dinainte de 19.11.2026 au o singură zi."""
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    return d.get("citite") or {k: d["citit"] for k in d["serii"]}


def incarca(cale=FISIER) -> dict:
    """Numele seriei → {cheia (zi, lună sau trimestru): valoarea}, sortat."""
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    return {k: dict(sorted(v.items())) for k, v in d["serii"].items()}


def main(argv) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--descarca"]:
        scrie(descarca(date.today()))
    elif argv[:1] == ["--actualizeaza"]:
        for e in actualizeaza(date.today())[1]:
            print("nu merge:", e)
    for k, v in incarca().items():
        ks = list(v)
        print(f"{k}: {len(v)} valori, {ks[0]} – {ks[-1]} (ultima {v[ks[-1]]})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
