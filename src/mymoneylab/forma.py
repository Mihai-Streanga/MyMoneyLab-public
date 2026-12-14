"""Forma în care se arată o zi, peste tot (cererea autorului): ZZ.LL.AAAA, ca în calendarul câmpurilor din pagină.

Legăturile (`?zi=2026-11-02`), argumentele din linia de comandă, numele fișierelor și datele de pe disc rămân
AAAA-LL-ZZ; numai ce citește autorul trece prin `zi_ro`.
"""

from datetime import date


# Singularul substantivelor numărate pe ecran (B73, auditul v2: „1 tranzacții”); primul cuvânt, restul rămâne.
SINGULAR = {"tranzacții": "tranzacție", "titluri": "titlu", "zile": "zi", "emisiuni": "emisiune", "simboluri": "simbol",
            "firme": "firmă", "ședințe": "ședință", "ferestre": "fereastră", "execuții": "execuție", "luni": "lună",
            "ani": "an", "poziții": "poziție", "ordine": "ordin", "acțiuni": "acțiune", "rânduri": "rând",
            "cumpărări": "cumpărare", "vânzări": "vânzare", "operații": "operație", "cazuri": "caz"}


def cu_de(n: int, multe: str, unu: str | None = None) -> str:
    """Acordul numeralului, peste tot (B49): „9 emisiuni”, „28 de zile”, „100 de titluri”; de la 20 în sus (și la
    sutele întregi), cu „de”. `unu`: forma de singular, „1 titlu”, când n = 1; fără ea, din `SINGULAR`."""
    if n == 1 and unu is None:
        primul, _, rest = multe.partition(" ")
        unu = SINGULAR[primul] + (f" {rest}" if rest else "") if primul in SINGULAR else None
    if n == 1 and unu:
        return f"1 {unu}"
    return f"{n} de {multe}" if n % 100 >= 20 or (n and n % 100 == 0) else f"{n} {multe}"


def zi_ro(zi: date) -> str:
    """2026-11-02 → „02.11.2026”."""
    return f"{zi:%d.%m.%Y}"
