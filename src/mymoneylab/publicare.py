"""Ziua de la care se pot folosi cifrele anuale ale unei companii (data publicării raportului anual), pentru v2: strategia
valorii (`docs/Strategii-actiuni.md`, „Valoarea”). Cifrele anului A nu se folosesc înainte de ziua aceasta.

**Sursa.** Tabul „Informatii financiare” al paginii bvb.ro a acțiunii (`fundamentale_mf.pagina_financiara`), tabelul
„Documente” (`gvRepDoc`): data și titlul fiecărui raport publicat de companie (citit pe 8.11.2026, 40 de acțiuni).

**Regula** (`din_tabel`): ziua anului A = cea mai veche dată a unui rând al cărui titlu conține „anual” urmat (în cel
mult 60 de caractere fără cifre) de anul A, fără rândurile „preliminar” și „remunerare”, și numai dacă data e după
31 decembrie A. Rândurile vechi încărcate cu data fictivă „31.12” a anului raportat (de pildă „31.12.2017 Raport anual
2017”) cad astfel singure. Intră și „Rezultate financiare anuale 2019”, „Completare…”, „…format ESEF” — cel mai vechi
câștigă.
**Unde lista nu are rândul**, ziua e 1 mai A+1 (termenul legal al raportului anual e 30 aprilie). **Unde cifrele vin
dintr-un fișier anume** (`fundamentale_banci` nu, `fundamentale_grupuri` da: DIGI, PE), ziua e cea mai târzie dintre
listă și data fișierului citit (DIGI 2021: lista dă 28.11.2022, versiunea în română; fișierul englez, 28.12.2022).

**Ce nu acoperă.** Lista bvb.ro nu e completă: la TEL, rezultatele anuale auditate apar cu alt titlu, cu o lună sau
două înaintea „Raportului anual” (2020: 28.04.2021 față de 23.06.2021); la BRK lipsește raportul pe 2017 (se ia
05.10.2018, rezultatele consolidate). Greșeala merge numai spre o zi **mai târzie** decât cea reală (prudent: nu se
folosesc cifre înainte de a fi publicate), cu excepția zilei din oficiu de 1 mai, unde raportul ar fi putut întârzia.

**Gardianul:** 0. ziua aleasă după 31 decembrie A+1 oprește (un an în titlu citit greșit; o completare târzie, ca CMP
2017 în 11.01.2019, nu contează dacă există un rând mai vechi); 1. ziua din listă e cel mult
data fișierului citit, la DIGI și PE (altfel cifrele ar fi fost publicate înaintea fișierului lor), arătat.

`py -m mymoneylab.publicare`: citește paginile, scrie `FISIER`, arată anii după 30 aprilie și anii cu cifre fără rând.
"""
import re
from datetime import date

from mymoneylab.fundamentale_mf import _cu_reincercari, pagina_financiara

FISIER = __import__("pathlib").Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "publicare.json"
ANI = range(2016, 2026)
_AN = re.compile(r"(?i)\banual\w*\b\D{0,60}?(?<!\d)(20\d\d)(?!\d)")
_FARA = re.compile(r"(?i)preliminar|remunerare")


def randuri(pagina: str) -> list:
    """(data, titlu) din tabelul „Documente” al tabului „Informatii financiare”."""
    from mymoneylab.emisiuni_bvb import _text
    k = pagina.find('id="gvRepDoc"')
    if k < 0:
        raise ValueError("pagina fără tabelul „Documente” (gvRepDoc)")
    e = pagina.find("</table>", k)
    rez = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina[k:e], re.S):
        c = [_text(x).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        if len(c) >= 2 and re.fullmatch(r"\d\d\.\d\d\.\d{4}", c[0]):
            z, l, a = c[0].split(".")
            rez.append((date(int(a), int(l), int(z)), c[1]))
    return rez


def din_tabel(randuri_: list) -> dict:
    """An → (ziua, titlul): regula din capul modulului."""
    rez = {}
    for zi, titlu in randuri_:
        m = _AN.search(titlu)
        if not m or _FARA.search(titlu):
            continue
        a = int(m.group(1))
        if zi <= date(a, 12, 31):
            continue
        if a not in rez or zi < rez[a][0]:
            rez[a] = (zi, titlu)
    for a, (zi, titlu) in rez.items():
        if zi > date(a + 1, 12, 31):
            raise ValueError(f"„{titlu}” din {zi}: anul {a} citit din titlu, peste un an după el")
    return rez


def ziua(zile: dict, simbol: str, an: int, fisiere: dict | None = None) -> date:
    """Ziua de la care se pot folosi cifrele anului `an` (regula, cu 1 mai și fișierul citit)."""
    z = zile.get(simbol, {}).get(an)
    z = z[0] if isinstance(z, tuple) else z if z else date(an + 1, 5, 1)
    f = (fisiere or {}).get((simbol, an))
    return max(z, f) if f else z


def fisiere_citite() -> dict:
    """(simbol, an) → ziua fișierului din care s-au citit cifrele (DIGI, PE)."""
    from mymoneylab import fundamentale_grupuri as g
    rez = {k: r.publicat for k, r in g.RAPOARTE.items()}
    rez.update({k: z for k, (_, z) in g.DIN_COLOANA_ANTERIOARA.items()})
    return rez


def scrie(zile: dict, citit, cale=FISIER) -> None:
    import json
    from pathlib import Path
    d = {"sursa": "bvb.ro, pagina acțiunii, tabul „Informatii financiare”, tabelul „Documente”",
         "citit": citit.isoformat(),
         "nota": "Ziua = cel mai vechi rând „raport anual «an»” de după sfârșitul anului; regula și ce nu acoperă: "
                 "publicare.py. Lipsă: 1 mai al anului următor.",
         "zile": {s: {str(a): {"zi": z.isoformat(), "titlu": t} for a, (z, t) in sorted(v.items()) if a in ANI}
                  for s, v in sorted(zile.items())}}
    Path(cale).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def incarca(cale=FISIER) -> dict:
    """simbol → {an: ziua} (numai rândurile găsite; `ziua` adaugă 1 mai și fișierul citit)."""
    import json
    from pathlib import Path
    d = json.loads(Path(cale).read_text(encoding="utf-8"))
    if not d.get("sursa") or not d.get("zile"):
        raise ValueError(f"{cale}: lipsesc sursa sau zilele")
    return {s: {int(a): date.fromisoformat(x["zi"]) for a, x in v.items()} for s, v in d["zile"].items()}


def main(argv) -> int:
    from mymoneylab import fundamentale_banci, fundamentale_grupuri, fundamentale_mf
    zile = {s: din_tabel(randuri(_cu_reincercari(pagina_financiara, s))) for s in fundamentale_mf.simboluri_citite()}
    scrie(zile, date.today())
    fis = fisiere_citite()
    for (s, a), f in sorted(fis.items()):
        z = zile.get(s, {}).get(a)
        if z and z[0] > f:
            print(f"  gardianul 1: {s} {a}: lista {z[0]}, după fișierul citit {f}")
    print(f"{sum(len([a for a in v if a in ANI]) for v in zile.values())} de zile găsite, {len(zile)} de acțiuni")
    for s, v in sorted(zile.items()):
        for a, (z, t) in sorted(v.items()):
            if a in ANI and z > date(a + 1, 4, 30):
                print(f"  după 30 aprilie: {s} {a}: {z} („{t}”)")
    cifre = {**fundamentale_mf.incarca(), **fundamentale_banci.incarca(), **fundamentale_grupuri.incarca()}
    fara = sorted(k for k in cifre if k[1] not in zile.get(k[0], {}))
    print(f"cifre fără rând în listă (ziua: 1 mai, sau fișierul citit): {len(fara)}: "
          + ", ".join(f"{s} {a} → {ziua(zile, s, a, fis)}" for s, a in fara))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
