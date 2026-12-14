"""Zilele de bursă și decontarea T+2, din lista zilelor nelucrătoare publicată de BVB.

Lista stă în `date/piata/bvb/zile_nelucratoare.json`, cu adresa paginii, ziua citirii și textul ei.
BVB nu tranzacționează sâmbăta, duminica și în zilele din listă; lista se dă pe an, iar BVB scrie
că „pot fi adaugate noi zile”. Decontarea se socotește pe aceleași zile: titlurile Fidelis în lei se
decontează în zilele în care BVB tranzacționează (pagina dă o listă separată numai pentru
instrumentele decontate în euro).

Instrumentele decontate în euro (Fidelis în euro, datoria 21), `incarca(moneda="EUR")`, au două calendare:
  - **tranzacționarea**: zilele BVB, fără zilele în care TARGET2 e închis (cheia „euro” din fișier, cu sursele); pe 3
    și 6 aprilie 2026, lei s-au tranzacționat, euro nu;
  - **decontarea**: zilele TARGET2, chiar și când BVB e închisă (sărbătorile românești). Dedus din valoarea
    tranzacțiilor (`descarca_api.valoarea_pe_zile`): cu decontarea pe zilele BVB, pe R2706AE, R2702AE și R3601AE, 25 de
    zile din 795 diferă, toate înaintea unei sărbători românești (1.12, 6–7.01, Paștele ortodox, Rusaliile), iar
    dobânda calculată e mai mare decât cea din valoare: decontarea a venit mai devreme.
Un an fără lista euro se oprește, ca un an fără lista BVB.

Un an care nu e în listă nu se ghicește: calculul se oprește și cere anul.
"""
import json
from datetime import date, timedelta
from pathlib import Path

FISIER = Path(__file__).resolve().parents[2] / "date" / "piata" / "bvb" / "zile_nelucratoare.json"
ZILE_DECONTARE = 2


class Calendar:
    def __init__(self, ani: dict, sursa: str, ani_decontare: dict | None = None):
        self.ani = ani      # an -> set de date nelucrătoare
        self.sursa = sursa
        self.ani_decontare = ani if ani_decontare is None else ani_decontare   # în euro: zilele TARGET2

    def _libere(self, zi: date, ani: dict | None = None) -> set:
        ani = self.ani if ani is None else ani
        if zi.year not in ani:
            # B45: pe ecran, ce înseamnă și ce poți face; fișierul (`self.sursa`) și pagina BVB „Orar de
            # tranzactionare”, de unde se adaugă anul, rămân aici și în handoff (datoria 19)
            if ani and zi.year < min(ani):
                raise ValueError(f"o zi din {zi.year} nu se poate socoti: zilele în care bursa a fost închisă în "
                                 f"{zi.year} nu sunt în aplicație. Alege o zi din {min(ani)}–{max(ani)}")
            raise ValueError(f"o zi din {zi.year} nu se poate socoti încă: BVB n-a publicat zilele în care bursa e "
                             f"închisă în {zi.year} (se verifică în decembrie). Alege o zi până la "
                             f"31.12.{max(ani, default=zi.year - 1)}")
        return ani[zi.year]

    def lucratoare(self, zi: date) -> bool:
        if zi.weekday() >= 5:
            return False
        return zi not in self._libere(zi)

    def de_decontare(self, zi: date) -> bool:
        return zi.weekday() < 5 and zi not in self._libere(zi, self.ani_decontare)

    def decontare(self, tranzactie: date, zile: int = ZILE_DECONTARE) -> date:
        """Ziua decontării: a `zile`-a zi de decontare (în lei, de bursă) după ziua tranzacției."""
        if not self.lucratoare(tranzactie):
            raise ValueError(f"{tranzactie:%d.%m.%Y} nu e zi de bursă")   # B73: ZZ.LL.AAAA, ca pe ecran
        zi = tranzactie
        while zile:
            zi += timedelta(days=1)
            if self.de_decontare(zi):
                zile -= 1
        return zi


def _ani(cale, lista: dict) -> dict:
    ani = {}
    for an, zile in lista.items():
        libere = {date.fromisoformat(z) for z in zile}
        if any(z.year != int(an) for z in libere):
            raise ValueError(f"{cale}: anul {an} are zile din alt an")
        ani[int(an)] = libere
    return ani


def incarca(cale=FISIER, moneda: str = "RON") -> Calendar:
    continut = json.loads(Path(cale).read_text(encoding="utf-8"))
    ani = _ani(cale, continut["ani"])
    sursa = f"{Path(cale).name} ({continut['sursa']}, citit {continut['citit']})"
    if moneda == "EUR":
        euro = _ani(cale, continut["euro"]["ani"])
        ani = {an: zile | euro[an] for an, zile in ani.items() if an in euro}
        return Calendar(ani, sursa + ", cu zilele euro", {an: euro[an] for an in ani})
    elif moneda != "RON":
        raise ValueError(f"moneda {moneda!r}: RON sau EUR")
    return Calendar(ani, sursa)
