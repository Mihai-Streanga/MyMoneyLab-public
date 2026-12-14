"""Pagina locală (SPEC, „Cum se vede că merge”, pașii 2–5; zona 13): autorul alege o emisiune sau „toate” și
vede raportul din `raport.py`; în „/calculator” dă un ordin ipotetic și vede costul, break-even-ul și profitul din
`calculator.py`; în „/rapoarte” descarcă raportul pe o emisiune sau pe „toate” ca fișier Excel sau PDF
(`export.py`; și din fiecare raport, „Ca fișier”). Paginile „Seara” și „Exercițiile” au ieșit (autorul, 18.11.2026:
„consum de timp și de resurse fără avantaj mare”); analiza de seară (`seara.py`) rămâne pentru jurnalul de ordine și
pentru „locul după randament” din „Pozițiile Fidelis”.
Fiecare cifră, cu formula ei.

Nu are formule și nici formatări de cifre proprii: liniile vin din `raport.text` și `calculator.text`, rândurile
tabelului din `raport.randuri_tabel`, legenda din `raport.LEGENDA`; pagina doar le pune în HTML. Nu dă verdicte și nici
recomandări. Biblioteca standard, fără framework și fără pas de build; ascultă numai pe 127.0.0.1.

Rapoartele unei zile se calculează o dată (~8 s pe toate) și se țin în memorie cât nu se schimbă fișierele
din `date/piata/` (descărcarea de seară le schimbă; atunci se refac).

Pornirea (tiparele din catalogul metodei, „Cod concret”, copiate din HarnessCraft, `interfata.py`; două programe
care trebuie să poată muri unul fără celălalt): o pornire nouă închide serverul rămas de la cele vechi, după
program și linia de comandă, fără arbore (`taskkill /T` închidea tot Chrome-ul autorului, pornit ca și copil al
serverului); portul fără SO_REUSEADDR pe Windows (lăsa două servere pe același port); tabul nou întâi, apoi cele
vechi, după titlu (`inchide_taburi.ps1`). Fără fereastră de terminal: `Porneste_MyMoneyLab.vbs` (`pyw`, stilul 0).

`py -m mymoneylab.pagina [--port N] [--fara-browser] [--sintetic]`, cu `src` pe PYTHONPATH; cu `--sintetic`,
instanța de probă pe date sintetice, pe 8795 (`sintetic.py`).
"""
import functools
import html
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NamedTuple
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from mymoneylab import (artefacte, calculator, costuri, curba, emisiuni,
                        grafic, exercitiu_sub_piata, export,
                        fisa_actiune, analize, desene, grafic_tehnic, impozit_actiuni, indici_bvb, indicatori_bvb, rezultate_la_zi, istoric_lipit, manual, portofoliu, prima_pagina, raport,
                        profit_12_luni, publicare, seara, tehnic, univers, zile_bursa, intrare_iesire, curs_bnr, diversificare,
                        analiza_tehnica, loc_grup, pagina_start)
from mymoneylab import istoric as istoric_
from mymoneylab.forma import cu_de, zi_ro

PORT = 8790
DATE = Path(__file__).resolve().parents[2] / "date" / "piata"
TITLU = "MyMoneyLab"
TOATE = "toate"

# --- Rapoartele, calculate o dată pe zi și pe starea fișierelor ---

_cache, _lacat, _seara = {}, threading.Lock(), {}
# Un lacăt pe fiecare memorie: „Pozițiile” nu mai stă la rând după raportul pe toate (~8 s), pe care nu-l folosește
# (18.11.2026: 17 s la prima deschidere după pornire, cât pregătirea calcula raportul).
_lacat_seara = threading.Lock()


def semnatura(dosar=DATE) -> tuple:
    """(câte fișiere, cel mai nou mtime) sub `date/piata/`: se schimbă la orice descărcare. Cu `os.scandir`, care pe
    Windows ia data din lista dosarului, fără o cerere pe fișier: 0,02 s pe 6.337 de fișiere, față de 0,12–0,78 s cu
    `rglob` și `stat` (18.11.2026; același rezultat, la ban, de trei ori)."""
    n, m, stiva = 0, 0, [str(dosar)]
    while stiva:
        try:
            intrari = os.scandir(stiva.pop())
        except FileNotFoundError:
            continue
        with intrari:
            for e in intrari:
                if e.is_dir(follow_symlinks=False):
                    stiva.append(e.path)
                elif e.is_file(follow_symlinks=False):
                    n, m = n + 1, max(m, e.stat(follow_symlinks=False).st_mtime)
    return n, m


def rapoarte_zilei(zi: date | None = None) -> tuple:
    """(ziua raportului, [Raport] pe toate emisiunile cu istoric până atunci), din memorie când se poate."""
    with _lacat:
        s = semnatura()
        for k in [k for k in _cache if k[1] != s]:
            del _cache[k]
        if (zi, s) not in _cache:
            zi_, rez = raport.rapoarte(zi)
            _cache[(zi, s)] = _cache[(zi_, s)] = (zi_, rez)
            while len(_cache) > 12:
                del _cache[next(iter(_cache))]
        return _cache[(zi, s)]


# --- HTML ---

CSS = """
:root { --violet: #68217a; --albastru: #1f3a5f; --albastru2: #2c5282; --linie: #1f3a5f; --zebra: #f1f5fa; --peste: #dfe9f5; }
body { font: 14px/1.5 "Segoe UI", system-ui, sans-serif; margin: 0; color: #1d2329; background: #eef1f5; }
header { background: var(--albastru); color: #fff; padding: 0 24px; display: flex; gap: 18px; align-items: center;
         flex-wrap: wrap; min-height: 54px; box-shadow: 0 2px 6px rgba(0, 0, 0, .18); }
header a { color: #fff; text-decoration: none; font-weight: 600; font-size: 15px; padding: 15px 4px 12px;
           border-bottom: 3px solid transparent; }
header a:hover { border-bottom-color: rgba(255, 255, 255, .45); }
header a.activ { border-bottom-color: #fff; }
header a.marca { font-size: 18px; letter-spacing: .3px; margin-right: 6px; }
header label { color: #d6e0ec; }
nav.sub { background: #dfe7f1; padding: 0 24px; display: flex; gap: 16px; align-items: center; flex-wrap: wrap;
          min-height: 44px; border-bottom: 1px solid #c3cfdd; }
nav.sub a { color: var(--albastru); text-decoration: none; font-weight: 600; padding: 11px 3px 8px;
            border-bottom: 3px solid transparent; }
nav.sub a:hover { border-bottom-color: #9fb3cb; } nav.sub a.activ { border-bottom-color: var(--albastru); }
nav.sub form { margin-left: auto; } nav.sub label { color: #4b5d75; }
nav.sub input[name=simbol] { width: 7.5em; } nav.sub input.zi { width: 7.6em; }
/* Aspectul (B28, auditul din 11.11.2026): câmpurile din bara de sus au aceeași lățime pe toate paginile, ca bara să
   se rupă în același loc oriunde, când fereastra e mai îngustă decât ea. */
header input[name=simbol] { width: 7.5em; } header input.zi { width: 7.6em; }
.intrari { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 18px 0; max-width: 1100px; }
a.intrare { display: flex; flex-direction: column; gap: 4px; background: #fff; border: 1px solid #cfd8e3;
            border-top: 4px solid var(--albastru); border-radius: 4px; padding: 14px 18px; text-decoration: none;
            color: #1d2329; box-shadow: 0 1px 3px rgba(31, 58, 95, .12); }
a.intrare:hover { background: var(--peste); } a.intrare b { font-size: 18px; color: var(--albastru); }
a.intrare .cate { font-weight: 600; } a.intrare .c { font-size: 12.5px; color: #5a6570; }
/* „Portofoliu” în stil întunecat, cu verde și roșu neon (proba autorului, 24.11.2026: „gen dark mode, cu verde și roșu
   fluorescent”); apoi pe toate paginile (autorul, 24.11.2026: „fă peste tot în stilul ăsta”): `pagina()` pune clasa
   pe <body>. PDF-ul (`de_tiparit`) n-o primește: rămâne deschis la culoare. */
/* roșul: cel de la început (autorul, 24.11.2026, după variante: „asta era bun de fapt”) */
body.neon { --neon-verde: rgb(62, 226, 196); --neon-rosu: #ff3b6b; --neon-cian: #5ab8cc; --fond: #070b10; --panou: #0e151d;
            --panou2: #121c27; --margine: #1e2c3b; --text: #d6e2ee; --stins: #7f93a8;
            --verde-rgb: 62, 226, 196; --rosu-rgb: 255, 59, 107;   /* strălucirea, pe aceleași culori */
/* peste tot, turcoazul hologramei cu roșul „Portofoliului” (autorul, 24.11.2026, după proba pe BET-NG: „da, rămâne cum
   e acum BET-NG [...] fă peste tot în stilul ăsta”); verdele neon #39ff88 a ieșit */
            background: radial-gradient(1200px 600px at 20% -10%, #0f2233 0%, var(--fond) 60%) fixed; color: var(--text); }
body.neon header { background: #05080c; box-shadow: 0 1px 0 var(--margine), 0 0 18px rgba(90, 184, 204, .12); }
body.neon header a.activ { border-bottom-color: var(--neon-cian); color: var(--neon-cian);
                           text-shadow: 0 0 6px rgba(90, 184, 204, .4); }
body.neon a { color: var(--neon-cian); }
body.neon .nota, body.neon details.formule { color: var(--stins); }
body.neon .banda.sus, body.neon .card { background: transparent; border: none; }
body.neon .caseta { background: var(--panou); border-color: var(--margine); box-shadow: 0 0 0 1px rgba(90, 184, 204, .04); }
body.neon .card b, body.neon .banda.sus .caseta b { color: var(--text); }
body.neon .banda.sus .caseta .et { color: var(--stins); } body.neon .banda.sus .caseta .c { color: var(--stins); }
body.neon button.caseta.clic { border-color: #2a4258; }
body.neon button.caseta.clic:hover { background: var(--panou2); border-color: var(--neon-cian);
                                     box-shadow: 0 0 12px rgba(90, 184, 204, .25); }
body.neon button.caseta.clic .et::after { color: var(--neon-cian); }
body.neon .caseta b[style*="2e7d32"] { color: var(--neon-verde) !important; text-shadow: 0 0 8px rgba(var(--verde-rgb), .55); }
body.neon .caseta b[style*="c62828"] { color: var(--neon-rosu) !important; text-shadow: 0 0 8px rgba(var(--rosu-rgb), .55); }
body.neon button, body.neon a.buton { background: transparent; color: var(--neon-cian); border-color: var(--neon-cian);
                                      box-shadow: 0 0 6px rgba(90, 184, 204, .25); }
body.neon button:hover, body.neon a.buton:hover { background: rgba(90, 184, 204, .12); border-color: var(--neon-cian);
                                                  box-shadow: 0 0 12px rgba(90, 184, 204, .45); }
body.neon input, body.neon select { background: #0a1118; color: var(--text); border-color: #2a4258; }
body.neon form.tinta-sus label { color: var(--stins); }
/* liniile din tabel, peste tot ca pe BET-NG (autorul, 25.11.2026): celulele 1,5 px, albastrul stins la 40%; capul 1 px,
   la 30%; marginea tabelului 1 px, la 45%. Numai culoarea și grosimea: tabelele fără linii (border: none) rămân fără. */
body.neon table { background: var(--panou); border-color: rgba(90, 184, 204, .45); box-shadow: 0 0 24px rgba(0, 0, 0, .5); }
body.neon th { background: #0a1219; color: #9fc4e6; border-color: rgba(90, 184, 204, .3); }
body.neon th a { color: #9fc4e6; border-bottom-color: rgba(159, 196, 230, .5); }
body.neon td { border-width: 1.5px; border-color: rgba(90, 184, 204, .4); }
body.neon tbody tr td, body.neon table.pp tr.total td { background: var(--panou); }
body.neon tbody tr:nth-child(even) td { background: #0b1219; }
body.neon tbody tr:hover td { background: #16222f; }
body.neon td a { color: var(--neon-cian); }
body.neon table.pp td.plus { color: var(--neon-verde); text-shadow: 0 0 4px rgba(var(--verde-rgb), .45); font-weight: 400; }
body.neon table.pp td.minus { color: var(--neon-rosu); text-shadow: 0 0 4px rgba(var(--rosu-rgb), .45); font-weight: 400; }
/* cifrele mai subțiri pe negru (autorul, 24.11.2026: „parcă sunt prea groase”): scris normal, strălucire mică */
body.neon .banda.sus .caseta b { font-weight: 600; } body.neon table.pp tr.total td { font-weight: 600; } body.neon table.pp td.atinsa { font-weight: 600; }
body.neon table.pp td.vechi { opacity: .45; text-shadow: none; }
body.neon table.pp td.fara-bid { color: var(--stins); }
body.neon table.pp td.in input { background: #0a1118; color: var(--text); border-color: #2a4258; }
body.neon table.pp tr.total td { border-top-color: var(--neon-cian); }
body.neon table.pp tr.atinsa td { background: rgba(var(--verde-rgb), .08); }
body.neon table.pp td.atinsa { color: var(--neon-verde); text-shadow: 0 0 8px rgba(var(--verde-rgb), .7); }
body.neon .semnal-tinta { background: rgba(var(--verde-rgb), .06); border-color: rgba(var(--verde-rgb), .5); }
body.neon .eroare { background: rgba(var(--rosu-rgb), .1); border-color: rgba(var(--rosu-rgb), .5); }
body.neon .pop { background: var(--panou); color: var(--text); border-color: var(--margine); }
body.neon .pop h4 { color: var(--neon-cian); }
body.neon h1.titlu { color: var(--text); } body.neon p.ajutor { color: var(--stins); }
table.pp td.vechi { opacity: .55; }
table.pp .zi-azi { display: block; font-size: .75em; }
/* „Portofoliu” (autorul, 24.11.2026): casetele de sus cu chenar albastru deschis; capul tabelului mai înalt, încadrat
   gros cu el, cu filtrul; liniile din tabel, tot el, subțiri. Chenarul albastru e al casetelor de sus, nu al barei. Numai pe pagină: PDF-ul rămâne deschis la culoare. */
body.neon .banda.sus .caseta { border: 1px solid rgba(90, 184, 204, .7); box-shadow: 0 0 6px rgba(90, 184, 204, .25); }
body.neon table.pp { border: 1px solid rgba(90, 184, 204, .45); }
body.neon table.pp td { border: 1.5px solid rgba(90, 184, 204, .4); }   /* mai groase (autorul, 24.11.2026: „nu prea le văd”) */
body.neon table.pp thead th { padding: 12px 6px 8px; border: 1px solid rgba(90, 184, 204, .3);
                              border-top: 1.5px solid var(--neon-cian); border-bottom: 1.5px solid var(--neon-cian);
                              vertical-align: middle; }   /* centrate (autorul, 24.11.2026) */
body.neon table.pp thead th:first-child { border-left: 1.5px solid var(--neon-cian); }
body.neon table.pp thead th:last-child { border-right: 1.5px solid var(--neon-cian); }
body.neon table.pp tfoot td { border-top: 1.5px solid var(--neon-cian); }
/* albastrul, mai stins, iar dungile groase, la jumătate (autorul, 24.11.2026: „prea săritor în ochi”); simbolurile,
   mai subțiri */
body.neon table.pp td a { color: #86c3d1; font-weight: 500; }
/* căsuțele țintei (autorul, 24.11.2026: „o culoare frumoasă”): fond închis, chenar albastru stins, cifra verde; și
   peste culoarea de completare automată a browserului, care le făcea albe */
body.neon form.tinta-sus input, body.neon table.pp td.in input { background: #0b1a22; color: #bff5d8;
    border: 1px solid rgba(90, 184, 204, .55); border-radius: 4px; box-shadow: inset 0 0 6px rgba(90, 184, 204, .12); }
body.neon form.tinta-sus input:focus, body.neon table.pp td.in input:focus { outline: none; border-color: var(--neon-cian);
    box-shadow: 0 0 8px rgba(90, 184, 204, .45); }
body.neon input:-webkit-autofill { -webkit-text-fill-color: #bff5d8; box-shadow: 0 0 0 40px #0b1a22 inset;
    caret-color: #bff5d8; }
body.neon input::placeholder { color: #5f7486; }
body.neon table.filtrabil th a.filtru { color: var(--neon-cian); } body.neon table.filtrabil th a.filtru.activ { color: #ffd54f; }
body.neon .filtru-lista { background: var(--panou2); color: var(--text); border-color: var(--neon-cian);
                          box-shadow: 0 0 16px rgba(90, 184, 204, .3); }
body.neon .filtru-lista.excel input[type=search] { background: #0a1118; color: var(--text); border-color: #2a4258; }
/* tabelul firmelor („linia”, pe indici și pe fișă) și tabelele de sub el, în stilul „Portofoliului” */
body.neon .linia-standard td.bine, body.neon table.chenar td.bine, body.neon table.multipli td.bine,
body.neon table.fata td.bine { background: rgba(var(--verde-rgb), .07); color: var(--neon-verde);
                               text-shadow: 0 0 4px rgba(var(--verde-rgb), .45); }
body.neon .linia-standard td.rau, body.neon table.chenar td.rau, body.neon table.multipli td.rau,
body.neon table.fata td.rau { background: rgba(var(--rosu-rgb), .08); color: var(--neon-rosu);
                              text-shadow: 0 0 4px rgba(var(--rosu-rgb), .45); }
body.neon span.bine { color: var(--neon-verde); } body.neon span.rau { color: var(--neon-rosu); }
body.neon table.scor-macro td.plus { color: var(--neon-verde); } body.neon table.scor-macro td.minus { color: var(--neon-rosu); }
body.neon table.scor-macro td.zero, body.neon table.scor-macro td.gri { color: var(--stins); }
body.neon table.scor-macro { border: 1px solid rgba(90, 184, 204, .45); }
body.neon table.scor-macro td { border: 1.5px solid rgba(90, 184, 204, .4); }
body.neon table.scor-macro th { border: 1px solid rgba(90, 184, 204, .3); vertical-align: middle; }
body.neon .linia-standard table.scor-macro thead tr:last-child th { border-bottom: 1.5px solid var(--neon-cian); }
body.neon .linia-standard table.scor-macro th.grup { background: #0c1822; color: var(--neon-cian);
    border: 1.5px solid rgba(90, 184, 204, .55); }
body.neon .linia-standard td a, body.neon table.loc-grup td a { color: #86c3d1; font-weight: 500; }
body.neon td.detii-celula, body.neon span.detii-celula { background: linear-gradient(180deg, #9f7aea 0%, #6d28d9 46%, #4c1d95 54%, #7c3aed 100%) !important; box-shadow: inset 0 0 8px rgba(196, 181, 253, .45); } body.neon .captiv { color: var(--neon-rosu); }
body.neon table.loc-grup tr.greu-de-vandut td { color: var(--stins); background: #0a1016; }
body.neon details.sectiune { border-top-color: var(--margine); } body.neon details.sectiune summary { color: var(--text); }
body.neon code { color: #9fc4e6; }
/* butoanele indicilor: cel ales, plin în albastrul stins; celelalte, cu chenar, ca restul butoanelor */
body.neon div.alege a.buton:not(.contur) { background: rgba(90, 184, 204, .22); color: #e6f6fa;
                                           box-shadow: 0 0 10px rgba(90, 184, 204, .45); }
body.neon form.t3-setare input { background: #0b1a22; color: #bff5d8; border: 1px solid rgba(90, 184, 204, .55);
                                 border-radius: 4px; }
/* Peste tot (autorul, 24.11.2026: „fă peste tot în stilul ăsta”): ce rămăsese deschis la culoare pe celelalte pagini,
   găsit de proba pe fonduri și pe scris (fișa acțiunii, Manualul, Istoricul, Fidelis, calculatorul, calendarul). */
body.neon nav.sub { background: #0a1118; border-bottom-color: var(--margine); }
body.neon nav.sub a { color: var(--text); } body.neon nav.sub a.activ { color: var(--neon-cian); border-bottom-color: var(--neon-cian); }
body.neon nav.sub a:hover { border-bottom-color: #2a4258; } body.neon nav.sub label { color: var(--stins); }
body.neon a.intrare { background: var(--panou); border-color: var(--margine); border-top-color: var(--neon-cian); color: var(--text); box-shadow: none; }
body.neon a.intrare:hover { background: var(--panou2); } body.neon a.intrare b { color: var(--neon-cian); } body.neon a.intrare .c { color: var(--stins); }
body.neon .sec b, body.neon .card b { color: #9fc4e6; }
body.neon h2, body.neon h3, body.neon section.fisa h2, body.neon .foaie h1, body.neon .foaie h2 { color: #9fc4e6; }
body.neon section.fisa, body.neon .foaie, body.neon form.calc { background: var(--panou); border-color: var(--margine);
    border-top-color: rgba(90, 184, 204, .7); box-shadow: none; }
body.neon .foaie p.grup-capitol { background: #0c1822; color: var(--neon-cian); border-left-color: var(--neon-cian); }
body.neon p.in-fata, body.neon .tinta-companie { background: #0c1822; border-left-color: var(--neon-cian); }
body.neon .ok { background: rgba(var(--verde-rgb), .07); border-color: rgba(var(--verde-rgb), .4); }
body.neon .atentie { background: rgba(224, 161, 0, .08); }
body.neon .legenda-grafic .l.pret { border-top-color: var(--neon-cian); }
body.neon .foaie .bine { background: rgba(var(--verde-rgb), .07); color: var(--neon-verde); }
body.neon .foaie .rau { background: rgba(var(--rosu-rgb), .08); color: var(--neon-rosu); }
body.neon table.ponderi tr.grup td, body.neon table.scor-macro tr.grup-scor td, body.neon table.ani tr.ultimul td,
body.neon table.ani td.ultimul { background: #0c1822; }
body.neon table.scor-macro tr.schimbat td { background: rgba(255, 213, 79, .07); }
body.neon table.scor-macro tr.vechi td { background: rgba(var(--rosu-rgb), .07); }
body.neon table.scor-macro td.vechi { color: var(--neon-rosu); } body.neon table.scor-macro .stire { color: #e0b050; }
body.neon table.scor-macro .general, body.neon table.scor-macro tr.total.general-tot td { color: var(--stins); }
body.neon table.scor-macro .per { border-left-color: var(--margine); }
body.neon table.scor-macro tr.total td { border-top-color: var(--neon-cian); }
body.neon table.pp td.plus, body.neon table.scor-macro td.pct.plus { color: var(--neon-verde); }
body.neon table.macheta thead tr th { background: #0a1219; color: #9fc4e6; }   /* Istoricul, Pozițiile Fidelis */
body.neon table.macheta thead tr:first-child th { background: #0c1822; color: var(--neon-cian); }
body.neon table.ani td.minus { color: var(--neon-rosu); } body.neon table.ani td.plus { color: var(--neon-verde); }
body.neon [style*="color:#c62828"] { color: var(--neon-rosu) !important; }   /* culoarea scrisă în element (`_culoare_suma`) */
body.neon [style*="color:#2e7d32"] { color: var(--neon-verde) !important; }
body.neon .formula { background: #0c1822; border-left-color: var(--neon-cian); }
body.neon .cut { background: #142030; } body.neon .cut .sub { color: var(--stins); }
body.neon .cut.plus { background: rgba(var(--verde-rgb), var(--a)) !important; }
body.neon .cut.minus { background: rgba(var(--rosu-rgb), var(--a)) !important; }
body.neon nav.parti a { color: var(--neon-cian); }
body.neon .filtru-lista.excel .valori { border-color: var(--margine); } body.neon .filtru-lista .rand a { color: var(--stins); }
body.neon .filtru-lista.excel .butoane button { background: transparent; color: var(--neon-cian); border-color: #2a4258; }
body.neon .filtru-lista.excel .butoane button:first-child { background: rgba(90, 184, 204, .22); color: #e6f6fa; border-color: var(--neon-cian); }
body.neon .filtru-lista input { accent-color: var(--neon-cian); }
body.neon .calendar { background: var(--panou2); color: var(--text); border-color: var(--neon-cian); box-shadow: 0 0 16px rgba(90, 184, 204, .3); }
body.neon .calendar .cap button, body.neon .calendar button.scadenta { color: var(--neon-cian); border-color: var(--neon-cian); }
body.neon .calendar .zs, body.neon .calendar p { color: var(--stins); }
body.neon .calendar .grila button:hover, body.neon .calendar button.scadenta:hover { background: #1a2836; }
body.neon .calendar .grila .zs.libera, body.neon .calendar .grila button.libera { color: var(--neon-rosu); }
body.neon .calendar .grila button.azi { outline-color: var(--neon-cian); }
body.neon .calendar .grila button.ales { background: rgba(90, 184, 204, .35); color: #fff; }
/* graficul Fidelis (`grafic.py`): culorile scrise în desen, întoarse pentru fondul închis */
body.neon svg.grafic text { fill: var(--stins); }
body.neon svg.grafic rect[stroke="#ccc"] { stroke: #2a3a4c; } body.neon svg.grafic [stroke="#888"] { stroke: #4a5d70; }
body.neon svg.grafic polyline[stroke="#246"] { stroke: var(--neon-cian); } body.neon svg.grafic g[fill="#246"] { fill: var(--neon-cian); }
body.neon svg.grafic g[stroke="#9bb"] { stroke: #3d6a72; }
/* graficul tehnic de pe fișa acțiunii (`grafic_tehnic.py`): cutia, uneltele și desenul; captura SVG își păstrează
   culorile deschise (`CSS_SVG`), ca PDF-ul */
body.neon .gt { background: var(--panou); border-color: var(--margine); }
body.neon .gt-cap, body.neon .gt-unelte, body.neon .gt-jos { background: var(--panou2); border-color: var(--margine); }
body.neon .gt-panou, body.neon .gt-sursa { border-top-color: var(--margine); }
body.neon .gt button.ales, body.neon .gt button.activ, body.neon .gt .gt-unelte button[data-comut].activ {
    background: rgba(90, 184, 204, .25); color: #e6f6fa; border-color: var(--neon-cian); }
body.neon .gt button.gen.activ { background: rgba(var(--verde-rgb), .25); border-color: var(--neon-verde); }
body.neon .gt .buton-bifa { background: transparent; border-color: #2a4258; color: var(--text); }
body.neon .gt .simbol, body.neon .gt-ohlc b, body.neon .gt .titlu-p .val { color: var(--text); }
body.neon .gt .nume, body.neon .gt-ohlc, body.neon .gt .gen-titlu, body.neon .gt .mic, body.neon .gt-gol,
body.neon .gt-sursa, body.neon .gt .lista b { color: var(--stins); }
body.neon .gt-ohlc b.plus, body.neon .gt-putere .plus { color: var(--neon-verde); }
body.neon .gt-ohlc b.minus, body.neon .gt-putere .minus { color: var(--neon-rosu); }
body.neon .gt .titlu-p { color: var(--stins); background: rgba(14, 21, 29, .8); }
body.neon .gt .lista { background: var(--panou2); border-color: var(--neon-cian); color: var(--text); }
body.neon .gt-gasit { background: rgba(var(--verde-rgb), .06); border-bottom-color: var(--margine); }
body.neon .gt-nota { background: rgba(224, 161, 0, .08); border-bottom-color: var(--margine); }
body.neon .gt-putere th { background: #0a1219; color: #9fc4e6; border: 1px solid rgba(90, 184, 204, .3); }
body.neon .gt-putere td { border: 1.5px solid rgba(90, 184, 204, .4); }   /* grila ca pe BET-NG (autorul, 25.11.2026) */
body.neon .gt-putere tr.gt-el td { background: #0c1822; }
body.neon .gt .cadru { stroke: #2a3a4c; } body.neon .gt .grila { stroke: #142030; } body.neon .gt .zero, body.neon .gt .prag { stroke: #3d5870; }
body.neon .gt .axa, body.neon .gt .axa-t { fill: var(--stins); }
body.neon .gt .up, body.neon .gt .l-ichA, body.neon .gt .l-pdi { stroke: var(--neon-verde); }
body.neon .gt .dn, body.neon .gt .l-ichB, body.neon .gt .l-ndi { stroke: var(--neon-rosu); }
body.neon .gt .up, body.neon .gt .vup, body.neon .gt .hup, body.neon .gt .sar-sus, body.neon .gt .lum-c { fill: var(--neon-verde); }
body.neon .gt .dn, body.neon .gt .vdn, body.neon .gt .hdn, body.neon .gt .sar-jos, body.neon .gt .lum-v { fill: var(--neon-rosu); }
body.neon .gt path.up, body.neon .gt path.dn { fill: none; }
body.neon .gt .lt-sus, body.neon .gt .sr-s { stroke: var(--neon-verde); } body.neon .gt .lt-jos, body.neon .gt .sr-r { stroke: var(--neon-rosu); }
body.neon .gt .l-pret, body.neon .gt .l-obv { stroke: var(--neon-cian); } body.neon .gt .l-adx { stroke: var(--text); }
body.neon .gt .l-ma200, body.neon .gt .l-rsi { stroke: #b48ae6; } body.neon .gt .cap { fill: #b48ae6; }
body.neon .gt .et-sr { fill: var(--text); } body.neon .gt .et-fib { fill: #d4b040; }
body.neon .gt .et-sr, body.neon .gt .et-fib, body.neon .gt .et-fig, body.neon .gt .et-iesire, body.neon .gt .et-ordin,
body.neon .gt .d-fib, body.neon .gt .d-text, body.neon .gt .gt-provizoriu text, body.neon .gt .lum { stroke: var(--panou); }
body.neon .gt .rupt, body.neon .gt .desen .maner { fill: var(--panou); } body.neon .gt .cump circle { stroke: var(--panou); }
body.neon .gt .gt-cruce line, body.neon .gt .cx { stroke: var(--stins); }
table.pp tfoot tr.total td { font-weight: 700; }
table.pp tr.total td { overflow: visible; }   /* totalul lung trece în celula goală de alături (24.11.2026) */   /* AZI (%) din altă ședință decât azi (autorul, 24.11.2026) */
main:has(table.pp) { max-width: none; }     /* prima pagină: plină, de la stânga la dreapta (autorul, 15.11.2026) */
table.pp { width: 100%; table-layout: fixed; margin-top: 4px; }
table.pp col.c-simbol { width: 5.5%; } table.pp col.c-cant { width: 4.5%; }   /* mai înguste (autorul, 16.11.2026) */
table.pp col.c-ingust { width: 4.2%; }
table.pp tr.atinsa td { background: #e3f4e8; } table.pp td.atinsa { color: #17733a; font-weight: 700; }   /* ținta atinsă */
table.pp td.atinsa-partial { color: #8a5a00; font-weight: 600; }
.semnal-tinta { border: 1px solid #9fd3ad; background: #eef8f1; border-radius: 6px; padding: 8px 12px; margin: 0 0 12px; }
.semnal-tinta ul { margin: 4px 0 0; padding-left: 20px; }   /* P/E … DY: cifre scurte, loc pentru CÂȘTIG ȚINTĂ (autorul, 17.11.2026) */
table.pp th { font-size: 11.5px; letter-spacing: .05em; text-align: center; vertical-align: middle; padding: 9px 6px; }
table.pp th a { border-bottom: none; } table.pp th a:hover { text-decoration: underline; }
table.pp td { padding: 3px 6px; overflow: hidden; text-overflow: ellipsis; }   /* rânduri mai joase (autorul, 18.11.2026) */
table.pp td.st { text-align: left; }   /* capul, tot centrat (autorul, 15.11.2026) */
table.pp td.plus { color: #17733a; font-weight: 600; } table.pp td.minus { color: #b42318; font-weight: 600; }
table.pp td.fara-bid { color: #6a7580; font-style: italic; }
table.pp td.in { padding: 1px 6px; }
.exemplu table.pp { table-layout: auto; } .exemplu table.pp td { overflow: visible; }   /* în manual, cifrele întregi */
table.pp td.in input { width: 100%; max-width: 76px; box-sizing: border-box; text-align: right; font: inherit; padding: 1px 6px;
                       border: 1px solid #9fb3cb; border-radius: 3px; }
/* „Ponderi” (autorul, 18.11.2026): rândurile felurilor îngroșate, pozițiile sub ele, retrase */
table.ponderi { width: 100%; margin: 4px 0 8px; } table.ponderi th, table.ponderi td { padding: 5px 10px; }
table.ponderi tr.grup td { font-weight: 700; background: #eef2f7; } table.ponderi td.sub { padding-left: 26px; }
table.ponderi tr.total td { font-weight: 700; border-top: 2px solid var(--albastru); }
table.ponderi.indicatori td { vertical-align: top; } table.ponderi.indicatori td:nth-child(2) { white-space: nowrap; }
table.pp tr.total td { font-weight: 700; border-top: 2px solid var(--albastru); background: #fff; }
table.istoric tr.total td { font-weight: 700; border-top: 2px solid var(--albastru); }
table.istoric tr.total .cut b { font-weight: 700; }
table.istoric { width: 100%; }
table.ani tr.ultimul td { font-weight: 700; background: #eef3f8; } table.ani td.ultimul { font-weight: 700; background: #eef3f8; }
table.ani td.minus { color: #b42318; }   /* anii de la vechi la nou, cel mai nou la capăt */
table.istoric thead tr + tr th, table.macheta.istoric thead tr th.ambele { vertical-align: middle; text-align: center; }
table.macheta.istoric thead tr th.ambele { background: var(--albastru); font-size: 12.5px; letter-spacing: normal;
                      text-transform: none; line-height: 1.25; }
.banda.sus.pp { margin: 0 0 12px; width: 100%; box-sizing: border-box; }   /* cât tabelul (autorul, 15.11.2026) */ .banda.sus.pp .casete { grid-template-columns: repeat(7, minmax(0, 1fr)); }
/* Prima pagină, banda mai joasă (autorul, 18.11.2026: „partea de cifre despre portofoliu ocupă prea mult loc”):
   casetele rămân, fiecare cu un singur rând mic de explicație; procentul lui P/L CONT, în paranteza sumei. */
.banda.sus.pp.acasa { padding: 5px 10px; margin-bottom: 8px; } .banda.sus.pp.acasa .casete { gap: 10px; }
.banda.sus.pp.acasa .caseta { gap: 0; padding: 4px 10px 5px; }
.banda.sus.pp.acasa .caseta b { font-size: 18px; line-height: 1.15; } .banda.sus.pp.acasa .caseta b .pc { font-size: 14px; }
.banda.sus.pp.acasa .caseta .c { font-size: 11px; }
.bara-pp { display: flex; align-items: center; gap: 18px; margin: 0 0 12px; }
.bara-pp .dreapta { margin-left: auto; display: flex; gap: 8px; }
form.tinta-sus { display: flex; align-items: center; gap: 8px; margin: 0; }
form.tinta-sus label { font-size: 11.5px; font-weight: 600; letter-spacing: .05em; color: #4b5d75; }
form.tinta-sus input { width: 76px; height: 34px; box-sizing: border-box; text-align: right; font: inherit; padding: 0 8px; margin-left: 6px;
                       border: 1px solid #9fb3cb; border-radius: 3px; }
details.formule { margin-top: 10px; color: #5a6570; } details.formule summary { cursor: pointer; }
section.fisa { background: #fff; border: 1px solid #cfd8e3; border-radius: 4px; padding: 12px 18px 16px; margin: 0 0 16px;
               box-shadow: 0 1px 3px rgba(31, 58, 95, .12); }
section.fisa h2 { font-size: 17px; color: var(--albastru); margin: 0 0 8px; }
section.fisa h3 { font-size: 15px; margin: 14px 0 6px; }
dl.calc { display: grid; grid-template-columns: max-content max-content auto; gap: 4px 16px; margin: 0 0 10px;
          align-items: baseline; }
dl.calc dt { color: #5a6570; } dl.calc dd { margin: 0; text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
dl.calc dd.f { text-align: left; font-weight: normal; color: #5a6570; font-size: 13px; }
.perioade a { color: var(--albastru2); font-weight: 600; text-decoration: none; } .perioade a.ales { text-decoration: underline; }
.legenda-grafic .l { display: inline-block; width: 18px; height: 0; border-top: 2px dashed; vertical-align: middle;
                     margin: 0 4px 0 10px; }
.legenda-grafic .l.pret { border-top: 2px solid #246; margin-left: 0; } .legenda-grafic .l.cumparare { border-color: #2a7a3a; }
.legenda-grafic .l.break_even { border-color: #b0402c; }
.legenda-grafic .l.ex { border-top-style: dotted; border-color: #8a6d1f; }
h1.titlu { font-size: 20px; color: var(--albastru); margin: 0 0 2px; } p.ajutor { margin: 0 0 14px; color: #5a6570; }
form { display: flex; gap: 10px; align-items: center; margin: 0; }
select, input { font: inherit; padding: 5px 8px; border: 1px solid #9aabbf; border-radius: 4px; background: #fff;
                color: #1d2329; }
select:focus, input:focus { outline: 2px solid #4a7ab5; outline-offset: -1px; }
button, a.buton { font: inherit; font-weight: 600; padding: 6px 16px; border: 1px solid var(--albastru);
                  border-radius: 4px; background: var(--albastru); color: #fff; cursor: pointer; text-decoration: none;
                  display: inline-block; line-height: 1.4; }
button:hover, a.buton:hover { background: var(--albastru2); border-color: var(--albastru2); }
header button { background: #fff; color: var(--albastru); border-color: #fff; }
header button:hover { background: #e3ebf5; border-color: #e3ebf5; }
a.buton.contur { background: #fff; color: var(--albastru); padding: 3px 12px; font-size: 13px; }
a.buton.contur:hover { background: #e3ebf5; }
div.alege { display: flex; gap: 6px; margin: 0 0 12px; } div.alege a.buton.contur { padding: 6px 16px; font-size: inherit; }
main { padding: 18px 24px 40px; max-width: 1400px; }
.rand { margin: 2px 0; }
.sec { margin-top: 14px; }
.sec b { color: var(--albastru); }
.i1 { margin-left: 1.6em; } .i2 { margin-left: 3.2em; }
.cod { font: 13px/1.4 Consolas, monospace; white-space: pre; margin: 0 0 0 3.2em; }
.grafic { display: block; max-width: 100%; height: auto; margin: 6px 0 2px; }
.nota { color: #5a6570; }
.cale { border-bottom: 1px dotted currentColor; cursor: help; }   /* B74: calea din depozit, la mouse */
.fisier { display: flex; gap: 8px; align-items: center; color: #5a6570; margin: 0 0 12px; }
.fisier .dreapta { margin-left: auto; display: flex; gap: 8px; }
.ok { background: #e8f5e9; border: 1px solid #9ccc9f; padding: 10px 14px; }
.eroare { background: #fdecea; border: 1px solid #e0a8a1; padding: 10px 14px; }
span.eroare { padding: 0 5px; -webkit-box-decoration-break: clone; box-decoration-break: clone; }  /* în text: nu acoperă rândurile vecine (autorul, 22.11.2026, pe TEL) */
table { border-collapse: collapse; background: #fff; font-variant-numeric: tabular-nums; border: 1px solid var(--linie);
        box-shadow: 0 1px 3px rgba(31, 58, 95, .12); }
th, td { padding: 4px 10px; border: 1px solid var(--linie); white-space: nowrap; }
/* Lățimea (gardianul: tests/test_latime.py): capul se rupe pe cuvinte; în tabelele late, celula numai înaintea
   completării (`_celula`, cu spațiile nedespărțitoare). Un rând se rupe numai când tabelul nu încape. */
th { white-space: normal; } table.rupt td { white-space: normal; }
th { background: var(--albastru); color: #fff; font-weight: 600; position: sticky; top: 0; text-align: center;
     padding: 7px 10px; border-color: #4f6d91; }
th a { color: #fff; text-decoration: none; border-bottom: 1px dotted rgba(255, 255, 255, .75); }
th a:hover { border-bottom-style: solid; }
td { text-align: right; } td.st, th.st { text-align: left; }
tbody tr:nth-child(even) td { background: var(--zebra); }
tbody tr:hover td { background: var(--peste); }
table.strans th, table.strans td { padding-left: 5px; padding-right: 5px; }
td a { color: var(--albastru2); font-weight: 600; text-decoration: none; } td a:hover { text-decoration: underline; }
td.ales, th.ales { outline: 3px solid #e0a100; outline-offset: -2px; }
ul.legenda { padding-left: 1.2em; } ul.legenda li { margin: 3px 0; }
form.calc { display: grid; grid-template-columns: repeat(4, 220px); gap: 8px 16px; margin-bottom: 16px;
            background: #fff; padding: 14px 16px; border: 1px solid #cfd8e3; border-top: 3px solid var(--albastru);
            border-radius: 4px; box-shadow: 0 1px 3px rgba(31, 58, 95, .12); }
form.calc label { display: flex; flex-direction: column; font-size: 13px; color: #5a6570; gap: 2px; }
form.calc button { align-self: end; justify-self: start; }
form.calc label input, form.calc label select { width: 100%; box-sizing: border-box; }
form.calc.linie { grid-template-columns: repeat(3, 220px) max-content; }   /* butonul pe rândul câmpurilor */
form.calc .indiciu { font-size: 12px; color: #7a8590; }
form.calc { align-items: start; }
/* cardul trece peste un rând gol, care ia surplusul lui: rândurile formularului rămân strânse */
form.calc.cu-card { grid-template-columns: repeat(4, 220px) auto; grid-template-rows: auto auto auto 1fr; }
.card { grid-column: 5; grid-row: 1 / span 4; align-self: start; justify-self: start; margin-left: 24px;
        padding: 10px 18px 12px; background: var(--zebra); border-left: 3px solid var(--albastru); border-radius: 4px; }
.card b { color: var(--albastru); display: block; margin-bottom: 6px; }
.card dl { display: grid; grid-template-columns: max-content max-content; gap: 4px 22px; margin: 0; }
.card dt { color: #5a6570; } .card dt.sub { padding-left: 1em; }
.card .lista { margin-top: 10px; display: flex; flex-direction: column; gap: 3px; align-items: flex-start; }
.lista .indiciu { font-size: 12px; color: #7a8590; max-width: 320px; }
.card dd { margin: 0; text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
.card.banda { display: flex; flex-wrap: wrap; gap: 6px 28px; align-items: flex-end; margin: 0 0 12px; }
.banda > div { display: flex; flex-direction: column; } .banda .et { font-size: 12px; color: #5a6570; }
.banda b { margin: 0; font-size: 17px; font-variant-numeric: tabular-nums; } .banda .c { font-size: 11px; color: #7a8590; }
.banda .lista { margin-top: 0; }
.banda.sus { display: block; padding: 14px 18px; }
.banda.sus .casete, .banda.sus .actiuni { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 12px; }
.caseta { display: flex; flex-direction: column; gap: 3px; min-width: 0; margin: 0; padding: 10px 12px 11px; background: #fff;
  border: 1px solid #d5dde8; border-radius: 8px; box-shadow: 0 1px 2px rgba(31, 58, 95, .08); text-align: left;
  font: inherit; color: inherit; }
.banda.sus .caseta .et { font-size: 11px; font-weight: 600; letter-spacing: .05em; text-transform: uppercase; color: #4b5d75; }
.banda.sus .caseta .et .mic { text-transform: lowercase; font-weight: normal; }
.banda.sus .caseta b { display: block; margin: 0; font-size: 19px; white-space: nowrap; font-variant-numeric: tabular-nums; }
.banda.sus .caseta .c { font-size: 11.5px; line-height: 1.3; color: #6a7580; }
button.caseta.clic { cursor: pointer; border-color: #7f98b8; }
/* la mouse, fundalul rămâne deschis: regula butoanelor îl făcea albastru închis, peste textul închis (autorul, 18.11.2026) */
button.caseta.clic:hover { background: #f3f7fc; border-color: var(--albastru); box-shadow: 0 2px 6px rgba(31, 58, 95, .18); }
button.caseta.clic .et::after { content: " ▾"; color: var(--albastru); }
.caseta.castig { box-shadow: inset 0 3px 0 #2e7d32, 0 1px 2px rgba(31, 58, 95, .08); }
.caseta.pierdere { box-shadow: inset 0 3px 0 #c62828, 0 1px 2px rgba(31, 58, 95, .08); }
.banda.sus .actiuni { margin-top: 12px; }
a.act { grid-column: 1; display: flex; align-items: center; justify-content: center; padding: 6px 16px; border-radius: 4px;
  background: var(--albastru); color: #fff; font-weight: 600; line-height: 1.4; text-decoration: none; align-self: start; }
a.act:hover { background: var(--albastru2); }
a.act.dreapta { grid-column: -2 / -1; } .banda.sus .actiuni .lat { grid-column: 1 / span 6; }
.pop:not(:popover-open) { display: none; } .pop { min-width: 320px; padding: 16px 20px; border: 1px solid #d5dde8; border-radius: 10px; box-shadow: 0 8px 28px rgba(31, 58, 95, .25); }
.pop::backdrop { background: rgba(31, 58, 95, .15); } .pop h4 { margin: 0 0 10px; color: var(--albastru); }
.pop table { margin-bottom: 12px; } .pop td:not(.st) { text-align: right; font-variant-numeric: tabular-nums; }
table.macheta th.grup { text-align: center; border-bottom: 1px solid rgba(255, 255, 255, .45); }
table.macheta thead tr:first-child th { background: #1a3150; font-size: 12px; letter-spacing: .06em; text-transform: uppercase; }
table.macheta thead tr + tr th { vertical-align: bottom; font-size: 12.5px; line-height: 1.25; padding-top: 7px; padding-bottom: 7px; }
table.macheta thead th .sub { display: block; font-size: 11px; font-weight: normal; opacity: .8; }
table.macheta th.g { border-left: 2px solid rgba(255, 255, 255, .55); } table.macheta td.g { border-left: 2px solid #9fb0c6; }
table.macheta td.cu-cut { padding: 2px 3px; vertical-align: middle; }
.cut { display: flex; flex-direction: column; align-items: flex-end; padding: 3px 7px; border-radius: 5px; background: #f1f4f8;
       line-height: 1.25; } .cut b { font-weight: 600; } .cut .sub { font-size: 11.5px; color: #3d4752; }
/* Pozițiile (cererea autorului, 9.11.2026): toată fereastra, coloanele la aceeași lățime, căsuțele cât celula (la fel
   de mari pe rând, și la procentele scurte); capul pe cel mult două rânduri, la mijloc, subtitlurile pe același rând. */
main:has(table.poz) { max-width: none; }
main:has(table.toate) { max-width: none; } table.toate { width: 100%; }   /* pe tot ecranul (autorul, 18.11.2026) */
table.poz { width: 100%; table-layout: fixed; }
table.poz td.cu-cut { height: 1px; padding: 2px; }
table.poz .cut { box-sizing: border-box; height: 100%; justify-content: center; padding: 3px 4px; }
table.poz .cut .sub { font-size: 11px; }
/* Sub 1.500 px (ecranul autorului are 1.631): coloanele egale ale pozițiilor și tabelele strânse încap cu un font mai
   mic, fără derulare orizontală (B28: la 1.400 px, celula cuponului ieșea cu 8 px, Dimineața cu 103, Seara cu 29). */
@media (max-width: 1500px) {
  table.poz td { font-size: 12px; }
  table.strans th, table.strans td { padding-left: 3px; padding-right: 3px; font-size: 12.5px; }
}
table.poz thead tr + tr th, table.macheta.poz thead tr th.ambele { vertical-align: middle; text-align: center; padding: 5px 3px; }
table.macheta.poz thead tr th.ambele { background: var(--albastru); font-size: 12.5px; letter-spacing: normal; text-transform: none;
                      line-height: 1.25; }
td[data-nume] { position: relative; cursor: help; }
td[data-nume]:hover::after { content: attr(data-nume); position: absolute; left: 6px; top: calc(100% - 4px); z-index: 5;
  padding: 4px 9px; border-radius: 6px; background: var(--albastru); color: #fff; font-size: 12px; font-weight: 600;
  white-space: nowrap; box-shadow: 0 3px 10px rgba(31, 58, 95, .3); }
table.macheta td { font-variant-numeric: tabular-nums; }
table.ex { margin: 4px 0 10px; } table.ex tbody + tbody { border-top: 2px solid var(--albastru); }
.foaie { background: #fff; border: 1px solid #cfd8e3; border-top: 3px solid var(--albastru); border-radius: 4px;
         padding: 18px 26px 22px; max-width: 980px; box-shadow: 0 1px 3px rgba(31, 58, 95, .12); }
.foaie.lata { max-width: none; } main:has(.foaie.lata) { max-width: none; }   /* manualul, plin (15.11.2026) */
.formula.calcul { white-space: normal; } form.alege { margin: 4px 0 8px; }
.foaie h1 { font-size: 22px; color: var(--albastru); margin: 0 0 4px; }
.foaie h2 { font-size: 15px; color: var(--albastru); margin: 18px 0 4px; }
.foaie p { margin: 4px 0; }
/* Capitolul macro (16.11.2026): grupurile secțiunilor și tabelul scorului */
.foaie p.grup-capitol { margin: 26px 0 0; padding: 4px 8px; background: #eef3f9; border-left: 4px solid var(--albastru);
  font-weight: 700; text-transform: uppercase; letter-spacing: .04em; font-size: 12px; color: var(--albastru); }
.foaie h3 + ol { margin-top: 2px; }
table.scor-macro { margin: 8px 0; font-size: 12.5px; width: 100%; table-layout: auto; }
table.scor-macro td, table.scor-macro th { padding: 4px 6px; vertical-align: top; text-align: left !important;
  white-space: normal; } table.scor-macro tr.total td { border-top: 2px solid var(--albastru); }
table.scor-macro .per { border-left: 2px solid #cfd8e3; } table.scor-macro td.gri { color: #8a949e; font-style: italic; }
table.scor-macro td.pct { font-weight: 700; white-space: nowrap; } table.scor-macro td.nr { white-space: nowrap; } table.scor-macro td.plus { color: #1b7a3a; }
table.scor-macro td.minus { color: #b3261e; } table.scor-macro td.zero { color: #5a6570; }
table.loc-grup { width: auto; min-width: 560px; } table.loc-grup td, table.loc-grup th { padding: 4px 18px 4px 8px; } table.loc-citire td { vertical-align: top; } td.detii-celula, span.detii-celula { background: linear-gradient(180deg, #b69cfb 0%, #7c3aed 46%, #5b21b6 54%, #8b5cf6 100%) !important; } td.detii-celula a, td.detii-celula a b, span.detii-celula b { color: #fff !important; text-shadow: 0 1px 1px rgba(46, 16, 101, .6); } span.detii-celula { padding: 1px 6px; } .captiv { color: #b91c1c; margin-left: 4px; font-weight: 700; } table.loc-grup tr.greu-de-vandut td { color: #6b7280; background: #fafafa; } table.sector-firma { width: auto; min-width: 620px; margin-top: 10px; } table.sector-firma td, table.sector-firma th { padding: 4px 16px 4px 8px; }
table.scor-macro tr.schimbat td { background: #fff4d6; } table.scor-macro tr.vechi td { background: #fdecea; }
p.in-fata { border-left: 4px solid var(--albastru); padding: 6px 10px; background: #f3f7fb; }
table.scor-macro td.vechi { color: #b3261e; font-weight: 700; } table.scor-macro .stire { color: #8a5a00; font-weight: 400; font-size: 12px; } table.scor-macro tr.grup-scor td { background: #eef3f8; } table.scor-macro .general { font-weight: 400; color: #5a6570;
  font-size: 11.5px; } table.scor-macro tr.total.general-tot td { border-top: 1px solid #cfd8e3; color: #5a6570; }
.foaie p.nota .dreapta { float: right; }
/* Pagina companiei (16.11.2026): bara părților, capul cu cifrele primei pagini, analiza pe secțiuni închise */
nav.parti { margin: 0 0 12px; font-weight: 600; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.tinta-companie { display: flex; align-items: center; gap: 18px; margin: 10px 0; padding: 8px 12px; background: #f3f6fa;
                  border: 1px solid #cfd8e3; border-radius: 4px; }   /* ȚINTĂ → PREȚ VÂNZARE (16.11.2026) */
.tinta-companie input { width: 5em; text-align: right; } .tinta-companie a { font-weight: 600; font-size: 12px; }
form.t3-setare { margin: 8px 0; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; } form.t3-setare input { width: 3.5em; text-align: right; }   /* ținta T3 (autorul, 21.11.2026) */
nav.parti a { color: var(--albastru); } nav.parti .dreapta { margin-left: auto; } nav.parti a.buton { color: #fff; }
.linia-standard { overflow-x: auto; } .linia-standard table { width: 100%; margin: 0; font-size: 11.5px; }
/* B75 (auditul v2): pe un ecran îngust, tabelul firmelor derulează în chenar, nu-și lipește cifrele (la 1.024 px: 71) */
.linia-standard table.indici { min-width: 1240px; }
.linia-standard table.scor-macro td, .linia-standard table.scor-macro th { padding: 3px 4px; } .linia-standard td.scurt { white-space: nowrap; }
table.chenar td.bine, table.multipli td.bine, table.fata td.bine, .linia-standard td.bine, .foaie .bine { background: #e6f4ea; color: #1b7a3a; } table.chenar td.rau, table.multipli td.rau, table.fata td.rau, .linia-standard td.rau, .foaie .rau { background: #fdecea; color: #c62828; }
span.bine { color: #1b7a3a; font-weight: 700; } span.rau { color: #c62828; font-weight: 700; }   /* culorile liniei, pasul 6 (20.11.2026) */
.linia-standard table.scor-macro th.grup { background: #dce7f3; color: #1a3150; border: 1px solid #b8c7d9; font-size: 11px; letter-spacing: .06em; text-transform: uppercase; } .linia-standard th a { color: inherit; text-decoration: underline dotted; }   /* linia sus (20.11.2026) */
.linia-standard table.scor-macro th, .linia-standard table.scor-macro td { text-align: center !important; vertical-align: middle; }
.linia-standard table.scor-macro td.st { text-align: left !important; } .linia-standard table.indici { font-size: 11px; }
.linia-standard table.indici td, .linia-standard table.indici th { padding: 3px 1px; } .linia-standard table.indici td.st { padding-left: 5px; }   /* 26 de coloane la 1400 px */   /* ca pe prima pagină: totul centrat, grupele deschise la culoare (autorul, 21.11.2026) */ .linia-standard table.egale { table-layout: fixed; }
.linia-standard table.egale th { hyphens: manual; }
/* cifrele pe un rând, titlurile pe două, numele firmei scurt, filtrele (autorul, 21.11.2026) */
.linia-standard table.scor-macro td { white-space: nowrap; } .linia-standard table.scor-macro td.na { white-space: normal; color: #6b7280; }   /* „nu se aplică”, la fonduri: pe două rânduri */ .linia-standard table.indici td.st { max-width: 92px; overflow: hidden; text-overflow: ellipsis; }
.linia-standard table.scor-macro th { line-height: 1.25; } .linia-standard table.indici th { padding: 4px 2px; } .linia-standard table.indici td { padding: 4px 2px; }
table.filtrabil th a.filtru { text-decoration: none; font-size: 15px; line-height: 1; padding: 2px 3px; opacity: .9; color: inherit; display: inline-block; }   /* mai mari (autorul, 23.11.2026: „e prea mic semnul de filtrare”) */
.linia-standard table.filtrabil thead tr:nth-child(2) th { padding-top: 7px; padding-bottom: 5px; } table.filtrabil th a.filtru.triunghi { font-size: 22px; padding: 0 3px; vertical-align: -2px; }   /* ▾, desenat mic în font */   /* rândul numelor, mai înalt */
.linia-standard th .um { font-weight: normal; font-size: 10px; opacity: .85; }   /* unitatea, sub nume (21.11.2026) */
table.filtrabil th a.filtru.activ { color: #ffd54f; opacity: 1; }
.filtru-lista { position: fixed; z-index: 50; background: #fff; border: 1px solid #b8c7d9; border-radius: 4px; box-shadow: 0 4px 14px rgba(0,0,0,.15); padding: 6px 10px; font-size: 12px; max-height: 320px; overflow-y: auto; min-width: 120px; }
.filtru-lista label { display: block; padding: 2px 0; white-space: nowrap; cursor: pointer; } .filtru-lista input { accent-color: #1a3150; } .filtru-lista a { display: block; font-size: 11px; margin-bottom: 4px; } .filtru-lista .sus { margin-bottom: 4px; } .filtru-lista .sus a { display: inline; margin-right: 12px; } .filtru-lista .rand { display: flex; align-items: center; justify-content: space-between; gap: 12px; } .filtru-lista .rand a { display: inline; margin: 0; color: #64748b; }
.filtru-lista.excel { padding: 8px; min-width: 190px; max-height: none; overflow: visible; } .filtru-lista.excel input[type=search] { width: 100%; box-sizing: border-box; margin-bottom: 6px; padding: 3px 6px; border: 1px solid #b8c7d9; border-radius: 3px; font: inherit; } .filtru-lista.excel .valori { max-height: 240px; overflow-y: auto; border: 1px solid #dfe7f1; padding: 4px 6px; } .filtru-lista.excel .butoane { display: flex; justify-content: flex-end; gap: 6px; margin-top: 8px; } .filtru-lista.excel .butoane button { font: inherit; min-height: 34px; padding: 6px 14px; border: 1px solid #9fb3cb; border-radius: 3px; background: #f5f8fb; color: #1a3150; cursor: pointer; } .filtru-lista.excel .butoane button:first-child { background: #1a3150; color: #fff; border-color: #1a3150; }
p.filtru-stare:empty { display: none; }
table.scor-macro.istoria td:not(.st), table.scor-macro.istoria th { text-align: center !important; vertical-align: middle; } table.istoria { width: auto; min-width: 900px; }   /* istoria firmei (23.11.2026) */
p.urmeaza-linie { margin: 6px 0 0; font-size: 13px; } .linia-standard td.semn { font-size: 16px; line-height: 1; }   /* „Trend”, săgeata (23.11.2026) */   /* grupele centrate, coloanele egale, „Urmează” sub linie (21.11.2026) */
a.caseta { text-decoration: none; color: inherit; } a.caseta:hover { border-color: var(--albastru); }
.analiza ul { margin: 4px 0 8px; } .analiza li { margin: 3px 0; }
details.sectiune { border-top: 1px solid #dfe5ec; padding: 6px 0; }
details.sectiune summary { cursor: pointer; font-weight: 700; color: var(--albastru); font-size: 15px; }
.analiza table.analiza { margin: 8px 0 12px; } .analiza table.analiza td { text-align: left; }
.analiza table.analiza td.nr { text-align: right; }
.formula { font: 13px/1.5 Consolas, monospace; background: var(--zebra); border-left: 3px solid var(--albastru);
           padding: 8px 12px; white-space: pre-wrap; }
div.exemplu { overflow-x: auto; margin: 8px 0; }
.atentie { background: #fff8e1; border-left: 3px solid #e0a100; padding: 8px 12px; }
.termeni { columns: 2; padding-left: 1.2em; } .termeni li { margin: 3px 0; }
/* calendarul (cererea autorului): în română, săptămâna de luni, zilele fără bursă cu roșu */
.calendar { position: absolute; z-index: 50; width: 252px; padding: 8px 10px 6px; background: #fff; color: #1d2329;
            border: 1px solid #c5cfdb; border-radius: 6px; box-shadow: 0 6px 18px rgba(0, 0, 0, .18); font-size: 13px; }
.calendar .cap { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.calendar .cap button { all: unset; cursor: pointer; padding: 0 10px; font-size: 18px; color: var(--albastru); }
.calendar .grila { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; text-align: center; }
.calendar .zs { font-size: 11px; font-weight: 600; color: #5a6570; }
.calendar .grila button { all: unset; cursor: pointer; padding: 4px 0; border-radius: 4px; text-align: center; }
.calendar .grila button:hover { background: var(--peste); }
.calendar .grila .zs.libera, .calendar .grila button.libera { color: #c0392b; }
.calendar .grila button.azi { outline: 1px solid var(--albastru2); }
.calendar .grila button.ales { background: var(--albastru); color: #fff; }
.calendar p { margin: 6px 0 0; font-size: 11px; color: #5a6570; }
.calendar button.scadenta { all: unset; cursor: pointer; display: block; box-sizing: border-box; width: 100%;
                            margin-top: 6px; padding: 4px 0; border: 1px solid var(--albastru); border-radius: 4px;
                            text-align: center; color: var(--albastru); font-weight: 600; }
.calendar button.scadenta:hover { background: var(--peste); }
"""


def _e(x) -> str:
    return html.escape(str(x), quote=True)


# Celula unui tabel lat (`table.rupt`): se rupe pe rânduri numai înaintea completării — „(…)”, „· …”, „≠ …”,
# „la HH:MM” — și după „;” (mai multe ordine) sau „,” (zilele tranșelor: „28.10, 03.11”, una sub alta în coloana
# egală a pozițiilor); o sumă cu unitatea („5.062,34 lei”) rămâne pe un rând.
RUPERE = re.compile(r"(?<![;,]) (?![(·≠]|la )")


def _celula(x) -> str:
    return RUPERE.sub(" ", _e(x))


def camp_propuneri(valoare: str, simboluri, id_: str) -> str:
    """Emisiunea, scrisă, cu propunerile din listă, care trimite formularul la alegere (B28: în locul listei derulante
    de ~77 de rânduri din bara de sus și din Manual, ca în Calculator)."""
    opt = "".join(f'<option value="{_e(s)}"></option>' for s in simboluri)
    return (f'<input type="text" name="simbol" value="{_e(valoare)}" list="{id_}" autocomplete="off" '
            f'aria-label="emisiunea" onfocus="this.select()" onchange="this.form.submit()"><datalist id="{id_}">{opt}</datalist>')


def camp_emisiune(eticheta: str, valoare: str, optiuni, id_: str, required: bool = False) -> str:
    """Emisiunea, scrisă, cu propunerile din listă pe măsură ce scrii („3202” → R3202A); nu o listă derulantă de ~80
    de rânduri (proba fără agent, 8.11.2026: autorul nu putea scrie în ea). `optiuni`: [(valoarea, eticheta)].
    Emisiunea necunoscută o refuză serverul, cu mesaj."""
    opt = "".join(f'<option value="{_e(v)}">{_e(t) if t != v else ""}</option>' for v, t in optiuni)
    return (f'<label>{_e(eticheta)}<input type="text" name="simbol" value="{_e(valoare)}" list="{id_}" size="12" '
            f'autocomplete="off" placeholder="scrie, ex. R3202A"{" required" if required else ""}>'
            f'<datalist id="{id_}">{opt}</datalist></label>')


# Calendarul câmpurilor de dată: fără bibliotecă, în pagină. Câmpul rămâne text (ZZ.LL.AAAA, se poate și tasta);
# controlul de dată al browserului urmează limba sistemului (lună/zi/an) și nu poate colora zilele.
CALENDAR_JS = r"""
(function () {
  const LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie",
                "octombrie", "noiembrie", "decembrie"];
  const cfg = JSON.parse(document.getElementById("zile-libere").textContent);
  const libere = new Set(cfg.zile), ani = new Set(cfg.ani);
  const doi = n => String(n).padStart(2, "0");
  const iso = d => d.getFullYear() + "-" + doi(d.getMonth() + 1) + "-" + doi(d.getDate());
  const ro = d => doi(d.getDate()) + "." + doi(d.getMonth() + 1) + "." + d.getFullYear();
  const fara = d => d.getDay() === 0 || d.getDay() === 6 || libere.has(iso(d));
  function citeste(t) {
    const m = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(t.trim());
    return m ? new Date(+m[3], m[2] - 1, +m[1]) : null;
  }
  let cal = null, camp = null, luna = null;
  function inchide() { if (cal) { cal.remove(); cal = camp = null; } }
  function deseneaza() {
    const an = luna.getFullYear(), l = luna.getMonth(), ales = citeste(camp.value), azi = iso(new Date());
    let h = '<div class="cap"><button type="button" data-pas="-1" aria-label="luna dinainte">‹</button><b>'
          + LUNI[l] + " " + an + '</b><button type="button" data-pas="1" aria-label="luna următoare">›</button></div>'
          + '<div class="grila">'
          + ["L", "Ma", "Mi", "J", "V", "S", "D"].map((z, i) => '<span class="zs' + (i > 4 ? " libera" : "") + '">'
                                                            + z + "</span>").join("")
          + "<span></span>".repeat((new Date(an, l, 1).getDay() + 6) % 7);
    for (let z = 1; z <= new Date(an, l + 1, 0).getDate(); z++) {
      const d = new Date(an, l, z), c = [];
      if (fara(d)) c.push("libera");
      if (iso(d) === azi) c.push("azi");
      if (ales && iso(d) === iso(ales)) c.push("ales");
      h += '<button type="button" class="' + c.join(" ") + '" data-zi="' + ro(d) + '" title="'
           + (fara(d) ? "fără bursă" : "zi de bursă") + '">' + z + "</button>";
    }
    cal.innerHTML = h + "</div>"
                    + (camp.name === "zi_vanzare" ? '<button type="button" class="scadenta" data-zi="la scadență" '
                       + 'title="ținut până la scadența titlului: nominalul și cupoanele">La scadență</button>' : "")
                    + "<p>Cu roșu: zilele fără bursă" + (ani.has(an) ? "" : "; lista BVB pe " + an
                    + " lipsește, deci numai sâmbăta și duminica") + ".</p>";
  }
  function deschide(c) {
    inchide();
    camp = c;
    const d = citeste(c.value) || new Date(), r = c.getBoundingClientRect();
    luna = new Date(d.getFullYear(), d.getMonth(), 1);
    cal = document.createElement("div");
    cal.className = "calendar";
    cal.style.left = (r.left + scrollX) + "px";
    cal.style.top = (r.bottom + scrollY + 4) + "px";
    cal.addEventListener("mousedown", e => e.preventDefault());
    cal.addEventListener("click", e => {
      const b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.pas) { luna = new Date(luna.getFullYear(), luna.getMonth() + +b.dataset.pas, 1); deseneaza(); }
      else { camp.value = b.dataset.zi; inchide(); }
    });
    document.body.appendChild(cal);
    deseneaza();
  }
  document.addEventListener("focusin", e => { if (e.target.matches("input.zi")) deschide(e.target); });
  document.addEventListener("click", e => { if (e.target.matches("input.zi") && !cal) deschide(e.target); });
  document.addEventListener("focusout", e => { if (e.target === camp) inchide(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") inchide(); });
  document.addEventListener("input", e => {
    if (e.target !== camp) return;
    const d = citeste(camp.value);
    if (d) luna = new Date(d.getFullYear(), d.getMonth(), 1);
    deseneaza();
  });
})();
"""


def zile_libere_json() -> str:
    """Zilele fără bursă din lista BVB (`zile_bursa`), pentru calendar; sâmbăta și duminica le pune calendarul."""
    c = zile_bursa.incarca()
    return json.dumps({"ani": sorted(c.ani), "zile": sorted(z.isoformat() for zile in c.ani.values() for z in zile)})


_ZI_RO = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")


def citeste_zi(text: str) -> date:
    """ZZ.LL.AAAA (cum o scrie calendarul) sau AAAA-LL-ZZ (în legături)."""
    m = _ZI_RO.fullmatch(text.strip())
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else date.fromisoformat(text.strip())
    except ValueError:
        # B46: forma bună, dar ziua nu există (31.02), nu e același lucru cu forma greșită
        if m:
            raise ValueError(f"ziua „{text}” nu există în calendar") from None
        raise ValueError(f"ziua „{text}” nu e scrisă ca ZZ.LL.AAAA (de pildă 12.11.2026)") from None


def zi_camp(x) -> str:
    """Ziua în câmp, ZZ.LL.AAAA (`zi_ro`); un text care nu e dată rămâne cum a venit."""
    if not x:
        return ""
    try:
        return zi_ro(citeste_zi(str(x)))
    except ValueError:
        return str(x)


def camp_zi(nume: str, valoare) -> str:
    return (f'<input type="text" class="zi" name="{nume}" value="{_e(zi_camp(valoare))}" placeholder="zz.ll.aaaa" '
            f'inputmode="numeric" autocomplete="off" size="10">')


# Navigarea (cererea autorului, 12.11.2026: „o pagină acasă, de unde aleg Acțiuni, ETF, Fidelis”): bara de sus are
# secțiunile; paginile Fidelis de dinainte stau sub „Fidelis”, cu bara lor (`TABURI_FIDELIS`) și alegerea emisiunii.
# Cererea autorului din 15.11.2026: „MyMoneyLab” e prima pagină, fără un „Acasă” separat; portofoliul întreg e pe ea,
# iar ce e numai la Fidelis (cuponul, scadența, randamentul, ordinele) trece sub „Fidelis”, ca „Pozițiile Fidelis”.
MACRO = "/manual?capitol=macro"   # autorul, 16.11.2026: „vreau sus, înainte de Manualul”, ca să nu caute prin manual
# „Ponderi”, după Acțiuni, ETF-uri și Fidelis (autorul, 18.11.2026): diversificarea, mutată de pe prima pagină
# „Portofoliu”, pagina lui, mutată de pe prima pagină (autorul, 24.11.2026); „/portofoliu” e al „Pozițiilor Fidelis”
POZITII = "/pozitii"
# „BVB” și „ETF” în bară, ca pe sferele paginii de start (autorul, 24.11.2026: „da”); paginile își păstrează titlul
SECTIUNI = ((POZITII, "Portofoliu"), ("/actiuni", "BVB"), ("/etf", "ETF"), ("/fidelis", "Fidelis"), ("/ponderi", "Ponderi"),
            # („Ponderi”, imediat după Fidelis: un document de lucru privat, 18.11.2026; „XTB”, după el, mutat în
            # myXTBmoney, 12.12.2026)
            ("/analize", "Analize"),   # în locul lui „Macro” (propunerea validată de autor, 18.11.2026)
            ("/forecasturi", "Forecast"),   # lângă cele trei analize (decizia autorului, 20.11.2026)
            ("/manual", "Manualul"))
TABURI_FIDELIS = (("/fidelis", "Toate emisiunile"), ("/portofoliu", "Pozițiile Fidelis"),
                  ("/calculator", "Calculatorul"),
                  ("/rapoarte", "Rapoartele"))
TABURI = SECTIUNI + TABURI_FIDELIS[1:]


# Termenii de meserie primesc explicația la prima apariție pe pagină, în cuvinte obișnuite (B25, auditul din
# 11.11.2026: REGT pe 6 ecrane, T+2 pe 6, Macaulay, Nelson-Siegel, „ținta B”, „cohorte”, nicăieri explicați pe ecran).
# Numai în text, nu în tabele (o paranteză lungă într-o celulă strică tabelul), nu în formulare și nici în cod; acolo
# termenul rămâne neexplicat până la prima apariție din proză.
TERMENI = (
    (re.compile(r"\bREGT\b"), "piața obișnuită a bursei pentru cumpărări și vânzări"),
    (re.compile(r"\bT\+2\b"), "banii și titlurile se schimbă la două zile de bursă după tranzacție"),
    (re.compile(r"\b[Dd]urata Macaulay\b"), "în câți ani, în medie, îți vin banii înapoi: cupoanele și nominalul, "
                                            "cântărite cu valoarea lor de azi"),
    (re.compile(r"\bNelson-Siegel\b"), "o curbă netedă trasă prin randamentele emisiunilor, după cât mai au până "
                                       "la scadență"),
    (re.compile(r"\bținta B\b"), "profitul net, în % din cât ai plătit, dacă ai cumpărat după seara analizei, la "
                                 "prețul ei, și ai vândut a cincea zi de bursă"),
    (re.compile(r"\bcohort[eăa]\b"), "o cohortă = o seară a analizei, cu emisiunile ei, urmărite cinci zile de bursă"),
    # B52: „API” rămâne (pe buton, în rezumat), cu contul numit la prima apariție în text; nu și lângă „brokerul”
    (re.compile(r"\bAPI(?:-ul)?\b(?!(?:-ul)? brokerul)"), "contul brokerului"),
)
_FARA_EXPLICATII = {"table", "script", "style", "title", "select", "textarea", "code", "a", "button", "label",
                    "header", "summary", "h1", "h2", "h3"}
_ETICHETA = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>")


# B74 (auditul v2; regula B25): căile din depozit, numele de module și comenzile de terminal nu stau pe ecran ca atare.
# Textele scrise de mână (fișele, Manualul) le folosesc ca sursă a cifrei; pe ecran, fiecare devine un nume obișnuit, iar
# calea exactă rămâne la mouse (`title`), ca sursa să se poată găsi. Numai în text, nu în etichete, scripturi sau stiluri.
_CALE = re.compile(r"(?<![\w/.:-])(?:py -m mymoneylab\.\w+(?: --?[\w-]+(?: (?![-«])[\w./-]+)?)*"
                   r"|(?:date|docs|rapoarte|principii|src|tests|\.claude)/[\w./«»-]*[\w»/]"
                   r"|[\w«»-]+\.(?:py|jsonl?|csv|md|xml|xlsx)\b)")
_FARA_CAI = {"script", "style", "textarea", "title"}


def _nume_cale(cale: str) -> str:
    if cale.startswith("py -m"):
        return "comanda aplicației"
    if cale.endswith(".py"):
        return "codul aplicației"
    if cale.endswith(".md"):
        return "documentul proiectului"
    return "datele aplicației"


def fara_cai(corp: str) -> str:
    """Corpul paginii cu fiecare cale din depozit înlocuită de numele ei pe înțeles, cu calea la mouse (B74)."""
    rez, poz, adanc = [], 0, 0
    inlocuieste = lambda t: _CALE.sub(lambda m: f'<span class="cale" title="{_e(m.group(0))}">'
                                                f'{_nume_cale(m.group(0))}</span>', t)
    for m in _ETICHETA.finditer(corp):
        bucata = corp[poz:m.start()]
        rez.append(inlocuieste(bucata) if not adanc else bucata)
        if m.group(2).lower() in _FARA_CAI and not m.group(3):
            adanc = max(adanc + (-1 if m.group(1) else 1), 0)
        rez.append(m.group(0))
        poz = m.end()
    rest = corp[poz:]
    rez.append(inlocuieste(rest) if not adanc else rest)
    return "".join(rez)


def explica_termeni(corp: str, termeni: tuple = TERMENI) -> str:
    """Corpul paginii, cu explicația fiecărui termen din `termeni` după prima lui apariție în text."""
    ramase, rez, adanc, poz = list(termeni), [], 0, 0

    def text(t: str) -> str:
        for tip, explicatie in list(ramase):
            m = tip.search(t)
            if not m:
                continue
            inainte, dupa, x = t[:m.end()], t[m.end():], _e(explicatie)
            if inainte.count("(") > inainte.count(")"):         # deja în paranteză: „(T+2, adică …, calendarul BVB)”
                t = f"{inainte}, adică {x}{dupa}"
            elif dupa.startswith(" ("):                          # lângă o paranteză: „REGT (…; 80 de titluri)”
                t = f"{inainte} ({x}; {dupa[2:]}"
            else:
                t = f"{inainte} ({x}){dupa}"
            ramase.remove((tip, explicatie))
        return t

    for m in _ETICHETA.finditer(corp):
        bucata = corp[poz:m.start()]
        rez.append(text(bucata) if ramase and not adanc else bucata)
        inchide, nume, singur = m.group(1), m.group(2).lower(), m.group(3)
        if nume in _FARA_EXPLICATII and not singur:
            adanc += -1 if inchide else 1
            adanc = max(adanc, 0)
        rez.append(m.group(0))
        poz = m.end()
    rest = corp[poz:]
    rez.append(text(rest) if ramase and not adanc else rest)
    return "".join(rez)


# Paginile cu un formular primesc sus titlul și ce face pagina, înaintea formularului (B28: ajutorul stătea sub el).
AJUTOR = {
    "/calculator": ("Calculatorul ordinului", "Cantitatea și prețul dau costul cumpărării și break-even-ul; prețul de "
                    "vânzare dă și profitul net. Cu emisiunea, dobânda se calculează din ziua cumpărării; fără ea, se "
                    "ia profilul și dobânda dată."),
    "/rapoarte": ("Rapoartele, ca fișier", "Același raport ca pe pagină, ca fișier: în Excel, cifrele din tabele sunt "
                  "numere, cu aceleași zecimale; în PDF, pagina tipărită. Analiza de seară e mereu pe datele cele mai "
                  "noi."),
    # B52: cele șapte pagini fără titlu primesc câte unul; cheia e titlul paginii, unde calea e a altei pagini
    # („Istoricul” stă sub „Portofoliu”) sau lipsește („Toate emisiunile”).
    "Toate emisiunile": ("Raportul pe toate emisiunile", "Fiecare emisiune Fidelis în lei pe un rând, după randament: "
                         "prețul, dobânda, lichiditatea, registrul și curba; un clic pe simbol deschide raportul ei."),
    "/portofoliu": ("Pozițiile Fidelis", "Titlurile de stat din cont, cu costul, ultimul preț, vânzarea la el și break-even-ul; "
                    "contul întreg, pe „Portofoliu”."),
    "Istoricul": ("Istoricul contului", "Execuțiile din cont, profitul fiecărei vânzări după costul mediu și cupoanele "
                  "încasate la Fidelis."),
}


def ziua_afisata() -> date | None:
    """Ziua pe care lucrează raportul implicit, din memorie (fără calcul): ca bara de sus s-o arate pe orice pagină."""
    return next((v[0] for k, v in list(_cache.items()) if k[0] is None), None)


def pagina(titlu: str, corp: str, zi: date | None = None, simboluri=(), ales: str = TOATE, cap: str = "",
           activ: str = "", tema: str = "neon") -> str:
    activ = activ or next((h for h, n in TABURI + TABURI_FIDELIS[:1] if n == titlu), "")
    ajutor = AJUTOR.get(titlu) or AJUTOR.get(activ)
    if ajutor:
        corp = f'<h1 class="titlu">{_e(ajutor[0])}</h1><p class="ajutor">{_e(ajutor[1])}</p>' + corp
    zi = zi or ziua_afisata()
    if activ not in ("/manual", MACRO):   # Manualul explică el însuși, în cuvinte, fiecare termen (decontarea, T+2)
        corp = explica_termeni(corp, TERMENI)
    corp = fara_cai(corp)
    fidelis = activ in {h for h, _ in TABURI_FIDELIS}
    sub = ""
    if fidelis:
        forma = (f'<form method="get" action="/fidelis"><label>Emisiunea '
                 f'{camp_propuneri(ales, (TOATE, *simboluri), "emisiuni-sus")}'
                 f'</label><label>pe datele până la {camp_zi("zi", zi)}'
                 f'</label><button>Arată</button></form>')
        sub = ('<nav class="sub">' + "".join(f'<a href="{h}"{' class="activ"' if h == activ else ""}>{n}</a>'
                                             for h, n in TABURI_FIDELIS) + forma + '</nav>')
    sectiune = "/fidelis" if fidelis else "/analize" if activ == MACRO else activ   # capitolul macro: „Metoda” lui Macro
    return (f'<!doctype html><html lang="ro"><head><meta charset="utf-8"><title>{_e(titlu)} — {TITLU}</title>'
            f'{cap}<style>{CSS}</style></head><body{f' class="{tema}"' if tema else ""}><header><a class="marca{" activ" if activ == "/" else ""}" href="/">'
            f'{TITLU}</a>'
            + "".join(f'<a href="{h}"{' class="activ"' if h == sectiune else ""}>{n}</a>' for h, n in SECTIUNI)
            + f'</header>{sub}'
            f'<main>{corp}</main><footer style="max-width:1100px;margin:24px auto;padding:0 16px;font-size:12px;opacity:.75">'
            'Prototip personal, pe un portofoliu inventat: fără recomandări de investiții și fără oferte de a cumpăra sau de a '
            'vinde. Cifrele pot avea erori, iar regulile marcate „exercițiu, netestat” nu sunt validate.</footer>'
            f'<script type="application/json" id="zile-libere">{zile_libere_json()}</script>'
            f'<script>{CALENDAR_JS}</script></body></html>')


_SECTIUNE = re.compile(r"(\d(?:–\d)?\. [^:]*:)(.*)")
_FLUX = re.compile(r" {5}(ziua |\d\d\.\d\d\.\d{4} |Σ )")


def html_emisiune(r) -> str:
    """Raportul pe o emisiune; legătura spre calculator e sus, în bara fișierelor (`buton_calculator`)."""
    return html_linii(raport.text(r))


def html_grafic(simbol: str, zi: date) -> str:
    """Graficul prețului (`grafic.py`), pe zilele REGT ale emisiunii până la ziua raportului, cu legenda în cuvinte."""
    try:
        zile = exercitiu_sub_piata.zile_bursa_reg(istoric_lipit.pana_la(istoric_lipit.incarca(simbol), zi))
    except (OSError, ValueError) as ex:
        return f'<p class="eroare">Graficul prețului nu se poate desena: {_e(ex)}.</p>'
    if not zile:
        return ""
    return grafic.svg(zile, f"Prețul {simbol}") + f'<p class="nota">{_e(grafic.legenda(zile))}</p>'


def buton_calculator(r) -> str:
    """Sus în dreapta, la îndemână (cererea autorului): calculatorul pe emisiune, 1 titlu, la prețul și pe ziua
    raportului; cantitatea se schimbă acolo."""
    calc = f"/calculator?simbol={quote(r.simbol)}&cantitate=1&pret={r.pret.inchidere}&zi={r.zi}"
    return (f'<a class="buton" href="{_e(calc)}" title="1 titlu la {_e(raport._n(r.pret.inchidere, 4))}, cumpărat în '
            f'{zi_ro(r.zi)}">Calculatorul pe {_e(r.simbol)}</a>')


def html_linii(linii) -> str:
    """Liniile unui raport text, una câte una: secțiunile numerotate, indentarea, tabelul fluxurilor."""
    rez = []
    for x in linii:
        if not x:
            rez.append('<div class="rand">&nbsp;</div>')
        elif _FLUX.match(x):
            rez.append(f'<div class="cod">{_e(x[5:])}</div>')
        elif m := _SECTIUNE.fullmatch(x):
            rez.append(f'<div class="rand sec"><b>{_e(m.group(1))}</b>{_e(m.group(2))}</div>')
        else:
            n = len(x) - len(x.lstrip(" "))
            cls = " i2" if n >= 5 else " i1" if n >= 3 else ""
            rez.append(f'<div class="rand{cls}">{_e(x.strip())}</div>')
    return "\n".join(rez)


def th(titlu: str, cheie: str | None, stanga: bool = False) -> str:
    """Titlul de coloană; cu termen în manual, legătură spre explicația lui."""
    text = _e(titlu)
    if cheie:
        text = f'<a href="/manual?c={cheie}" title="Ce înseamnă: {_e(manual.TERMENI[cheie].nume)}">{text}</a>'
    return f'<th{" class=st" if stanga else ""}>{text}</th>'


def td_uri(celule, coloane, stanga, spre: str) -> str:
    """Celulele unui rând; prima, simbolul, e legătura spre raportul emisiunii."""
    rez = []
    for j, (x, c) in enumerate(zip(celule, coloane)):
        x = f'<a href="{spre}">{_e(x)}</a>' if j == 0 else _celula(x)
        cls = ' class="st"' if c in stanga else ""
        rez.append(f"<td{cls}>{x}</td>")
    return "".join(rez)


def legatura(simbol: str, zi: date) -> str:
    return f"/fidelis?simbol={quote(simbol)}&zi={zi}"


def html_toate(zi: date, rez) -> str:
    """Tabelul din `raport.randuri_tabel`; simbolul duce la raportul emisiunii, cu fiecare calcul."""
    randuri, refuzate = raport.randuri_tabel(rez)
    cap = "".join(th(c, manual.cheie_raport(c), c in raport.STANGA) for c in raport.COLOANE)
    linii = []
    for i, (r, c) in enumerate(randuri, 1):
        celule = td_uri(c, raport.COLOANE, raport.STANGA, legatura(r.simbol, zi))
        linii.append(f'<tr><td>{i}</td>{celule}</tr>')
    corp = [f'<p>{_e(raport.titlu_tabel(zi, rez))}</p>',
            f'<table class="rupt toate"><thead><tr><th>#</th>{cap}</tr></thead><tbody>{"".join(linii)}</tbody></table>']
    if refuzate:
        corp.append("<p><b>Refuzate</b></p><ul>" + "".join(
            f'<li><a href="{legatura(r.simbol, zi)}">{_e(r.simbol)}</a> refuzat — {_e(r.refuzat)}</li>'
            for r in refuzate) + "</ul>")
    corp.append('<p><b>Formulele:</b></p><ul class="legenda">' + "".join(f"<li>{_e(f)}</li>" for f in raport.LEGENDA)
                + f"<li>Calendarul: {_e(raport.NOTA_CALENDAR)}.</li></ul>")
    return "\n".join(corp)


def raspuns(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/fidelis?simbol=…&zi=…” (fosta pagină de pornire, mutată sub „Fidelis”)."""
    pagina = functools.partial(globals()["pagina"], activ="/fidelis")
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    simbol = TOATE if q.get("simbol", TOATE).lower() == TOATE else q["simbol"].upper()
    try:
        zi = citeste_zi(q["zi"]) if q.get("zi") else None
    except ValueError as ex:
        return 400, pagina("Ziua", f'<p class="eroare">{_e(str(ex)[:1].upper() + str(ex)[1:])}.</p>')
    try:
        zi, rez = rapoarte_zilei(zi)
    except ValueError as ex:
        return 400, pagina("Fără raport", f'<p class="eroare">Raportul pe '
                                          f'{_e(zi_ro(zi) if zi else "ziua cea mai nouă")} nu se poate face: {_e(ex)}.</p>', zi)
    simboluri = [r.simbol for r in rez]
    if not rez:
        return 404, pagina("Fără date", f'<p class="eroare">Nicio emisiune din 2025 în lei nu are tranzacții pe REGT '
                                        f'până la {_e(zi_ro(zi))}.</p>', zi)
    if simbol == TOATE:
        jurnal = jurnal_raport(q, zi, rez, TOATE, "\n".join(raport.tabel(zi, rez)))
        return 200, pagina("Toate emisiunile", legaturi_fisier(TOATE, zi) + html_toate(zi, rez)
                           + jurnal, zi, simboluri)
    r = next((r for r in rez if r.simbol == simbol), None)
    if r is None:
        return 404, pagina(simbol, f'<p class="eroare">{_e(simbol)}: fără istoric pe REGT până la {_e(zi_ro(zi))}, sau nu e o '
                                   f'emisiune din 2025 în lei.</p>', zi, simboluri)
    jurnal = jurnal_raport(q, zi, [r], simbol, "\n".join(raport.text(r)))
    return 200, pagina(f"Raportul pe {simbol}", legaturi_fisier(simbol, zi, buton_calculator(r))
                       + html_grafic(simbol, r.zi) + html_emisiune(r)
                       + jurnal, zi, simboluri, simbol)


def nota_jurnal(eroare: str) -> str:
    """Sub artefact: nimic când rândul s-a scris; motivul, când nu."""
    return f'<p class="eroare">{_e(eroare)}.</p>' if eroare else ""


# Rândul jurnalului se scrie după ce pagina a plecat (autorul, 18.11.2026: „Toate emisiunile” aștepta ~2 s la fiecare
# deschidere amprenta celor 6.337 de fișiere din `date/piata/`; pe 8.11.2026, 0,16 s pe 2.239). Un singur fir, în ordinea
# deschiderilor; eroarea unui rând nescris se spune pe pagina următoare care scrie în jurnal. Ce nu acoperă: o descărcare
# care scrie în `date/piata/` între pagină și rând dă rândului amprenta datelor noi.
_coada_jurnal, _erori_jurnal = [], []
_lacat_jurnal = threading.Condition()


def _lucreaza_jurnal() -> None:
    while True:
        with _lacat_jurnal:
            while not _coada_jurnal:
                _lacat_jurnal.wait()
            argumente, fisier, ora = _coada_jurnal[0]
        eroare = artefacte.scrie(*argumente, fisier=fisier)
        with _lacat_jurnal:
            _coada_jurnal.pop(0)
            if eroare:
                _erori_jurnal.append(f"{eroare} (deschiderea de la {ora:%H:%M:%S})")
            _lacat_jurnal.notify_all()


_fir_jurnal = {"fir": None}


def jurnal_in_fundal(*argumente) -> str:
    """`artefacte.scrie(*argumente)` în firul jurnalului; întoarce nota erorilor rămase de la rândurile de dinainte."""
    with _lacat_jurnal:
        if artefacte.SCRIE:          # ca `artefacte.scrie` fără fișier dat: testele nu scriu în jurnalul autorului
            if _fir_jurnal["fir"] is None or not _fir_jurnal["fir"].is_alive():
                _fir_jurnal["fir"] = threading.Thread(target=_lucreaza_jurnal, daemon=True)
                _fir_jurnal["fir"].start()
            # ținta, luată la deschidere: firul n-o mai citește din `artefacte`
            _coada_jurnal.append((argumente, artefacte.FISIER, datetime.now()))
            _lacat_jurnal.notify_all()
        erori = "; ".join(_erori_jurnal)
        _erori_jurnal.clear()
    return nota_jurnal(erori[:1].upper() + erori[1:])


def jurnal_raport(q: dict, zi, rez, simbol: str, text: str) -> str:
    """Rândul raportului în jurnalul artefactelor (`artefacte.py`), scris în fundal; întoarce nota de sub raport."""
    return jurnal_in_fundal(artefacte.RAPORT, q, artefacte.intrari_raport(zi, raport.INCHIDERE, rez, simbol), text,
                            {r.simbol: artefacte.acoperire_raport(r) for r in rez})


def analiza_serii() -> tuple:
    """`seara.analiza()` pe datele de acum, din memorie cât nu se schimbă `date/piata/`."""
    with _lacat_seara:
        s = semnatura()
        if _seara.get("semnatura") != s:
            _seara.update(semnatura=s, rezultat=seara.analiza())
        return _seara["rezultat"]


# Macheta 4 (aprobată de autor, 4.11.2026): o cifră pe celulă, completarea în paranteză; coloanele grupate.
# Denumirile, refăcute la cererea autorului (9.11.2026): scurte, în cuvinte; paranteza din cap spune ce e în
# paranteză în celulă (Excel o face titlul coloanei de completare), iar pe pagină stă pe al doilea rând, mică.
POZ_GRUPURI = (("Emisiunea", ("simbol", "scadența", "titluri")),
               ("Cumpărarea", ("data", "preț net (brut)", "cost pe titlu (total)", "randament")),
               ("Acum", ("ultimul preț (când)", "evoluția", "profit net (lei)", "dobânda ta (lei)",
                         "cuponul (referința)", "break-even")),
               ("Ținta ta", ("prețul (profitul)", "randament (acum)")),
               ("Ordinul tău de vânzare", ("titluri × preț", "profit net (lei)")),
               ("", ("locul după randament",)))
ORD_GRUPURI = (("Emisiunea", ("simbol", "scadența", "deții")),
               ("Oferta ta", ("titluri", "ofertat la, net (brut)", "cost cu comisionul (blochează)", "valabil")),
               ("Piața", ("referința", "oferta față de referință", "locul după randament")))


def _plate(grupuri) -> tuple:
    return tuple(f"{g}: {c}" if g else c for g, cc in grupuri for c in cc)


PORTOFOLIU_COLOANE = _plate(POZ_GRUPURI)
ORDINE_COLOANE = _plate(ORD_GRUPURI)
PORTOFOLIU = "portofoliu"
PRIMA = "prima"                  # exportul primei pagini (macheta validată: Excel și PDF lângă „Istoricul meu”)
COMPANIE = "companie"            # pagina companiei, întreagă, numai PDF (autorul, 16.11.2026)
PONDERI = "ponderi"              # pagina „Ponderi”, numai PDF (autorul, 18.11.2026)
ISTORIC = "istoric"              # „Istoricul meu”, Excel și PDF (autorul, 18.11.2026)
CAPITOL = "capitol"              # un capitol al manualului, numai PDF (autorul, 16.11.2026: „trebuie să intre și în pdf”)
ANALIZA = "analiza"              # o analiză generală, numai PDF (autorul, 21.11.2026: „ca să le citesc sau să le pot da cuiva”)
FORECAST = "forecast"            # pagina „Forecast”, numai PDF (autorul, 21.11.2026)
INDICE = "indice"                # tabelul firmelor unui indice sau al celor cu analiza, numai PDF (autorul, 24.11.2026)


def valoare_totala(p) -> tuple:
    """(valoarea, câte poziții n-au intrat, câte la prețul platformei): cash + titlurile la ultimul preț, cu dobânda
    la decontarea vânzării, fără comisionul de vânzare; o poziție fără calcul (de pildă, cumpărată azi, fără netul
    încă), la `marketPrice` din platformă. Cash-ul platformei are deja scăzute toate cumpărările, și cele
    nedecontate (5.11.2026: cash + investit = suma depusă, la ban; „Evaluare totala” = cash + pozițiile), deci ele
    nu se mai scad."""
    titluri, lipsa, la_platforma = Decimal(0), 0, 0
    for x in p.pozitii:
        if x.calcul is not None and x.ultimul:
            titluri += x.cantitate * (x.ultimul[1] + x.calcul.dobanda_vanzare)
        elif x.pret_piata is not None:
            titluri += x.cantitate * x.pret_piata
            la_platforma += 1
        else:
            lipsa += 1
    return p.cash + titluri, lipsa, la_platforma


def pe_scurt(p) -> list:
    """[(eticheta, valoarea, unitatea, completarea)]: banda de sus a machetei 4; aceleași în pagină și în fișier."""
    investit = sum((x.investit for x in p.pozitii), Decimal(0))
    ordine = p.blocat - p.nedecontat
    valoare, lipsa, la_platforma = valoare_totala(p)
    citit = f"{zi_ro(p.copiat.date())}, {p.copiat:%H:%M}" if p.copiat else "—"
    return [("disponibil", raport._n(p.disponibil, 2), "lei", "cash − ordinele de cumpărare"),
            ("blocat", raport._n(p.blocat, 2), "lei",
             f"ordine {raport._n(ordine, 2)} + nedecontate {raport._n(p.nedecontat, 2)}"),
            ("cash total", raport._n(p.cash, 2), "lei", "disponibil + ordinele de cumpărare"),
            ("investit", raport._n(investit, 2), "lei", "cantitatea × costul mediu"),
            ("valoare totală", raport._n(valoare, 2), "lei",
             "; ".join(([f"fără {lipsa} poziții"] if lipsa else [])
                       + ([f"{la_platforma} la prețul brokerului"] if la_platforma else []))),
            ("depuneri totale", *depuneri_pe_scurt(p)),
            ("retrageri", *retrageri_pe_scurt(p)),
            (REZULTAT, *castig_pe_scurt(portofoliu.castig_total(p))),
            ("citit din API-ul brokerului" if p.sursa == "api" else "copiat de la broker", citit, "", ""),
            ("ședința vânzării", zi_ro(p.zi_vanzare), "", "")]


def castig_pe_scurt(c) -> tuple:
    """(valoarea, unitatea, completarea) pentru câștigul pe tot portofoliul (`portofoliu.castig_total`)."""
    if c.motiv:
        return "—", "", c.motiv
    platforma = (f"; {c.la_platforma} {'poziție' if c.la_platforma == 1 else 'poziții'} la prețul brokerului, fără "
                 "comisionul vânzării" if c.la_platforma else "")
    baza = (f"din banii puși de {raport._n(c.depus, 2)} lei (depunerile − retragerile de {raport._n(c.retras, 2)} lei)"
            if c.retras else f"din depunerile de {raport._n(c.depus, 2)} lei")
    return (raport._n(c.suma, 2, True), "lei",
            f"{raport._n(c.procent, 2, True)}% {baza}: dacă vinzi tot acum, "
            f"la ultimul preț, cu comisioanele{platforma}")


REZULTAT = "rezultat net"   # fost „câștig total”: numele dat de autor (9.11.2026), și pe pagina de pornire


def eticheta(et: str) -> str:
    """Eticheta benzii, ca un buton, cu majuscule (din CSS); ce e în paranteză rămâne cu litere mici (cererea
    autorului, 9.11.2026)."""
    return re.sub(r"(\([^)]*\))", r'<span class="mic">\1</span>', _e(et))


def _culoare(suma) -> str:
    """Verde la câștig, roșu la pierdere; fără culoare la zero sau fără cifră."""
    return "" if suma is None else (' style="color:#2e7d32"' if suma > 0 else ' style="color:#c62828"' if suma < 0 else "")


def depuneri_pe_scurt(p) -> tuple:
    """(valoarea, unitatea, completarea) pentru depunerile totale: Σ `Activity` „In”, din API."""
    if p.depuneri is None:
        return "—", "", "le dă numai API-ul brokerului"
    if p.lista_depuneri is None:
        return raport._n(p.depuneri, 2), "lei", "lista, la următoarea citire din API"
    n = len(p.lista_depuneri)
    return (raport._n(p.depuneri, 2), "lei",
            f"{n} {'depunere' if n == 1 else 'depuneri'}" + (f", din {zi_ro(p.lista_depuneri[0][0])}" if n else ""))


def retrageri_pe_scurt(p) -> tuple:
    """Retragerile: Σ `Activity` „Out” în lei, din API (`portofoliu.e_retragere`, văzut pe cont pe 10.12.2026). O altă
    operație, nici cumpărare, nici vânzare, nici depunere sau retragere în lei, se pomenește alături: ea oprește
    rezultatul net."""
    if p.alte_operatii is None:
        return "—", "", "le dă numai API-ul brokerului" if p.depuneri is None else "lista, la următoarea citire din API"
    r, n = p.lista_retrageri or (), len(p.alte_operatii) - len(p.lista_retrageri or ())
    alte = f"{n} {'operație necunoscută' if n == 1 else 'operații necunoscute'} în API: vezi lista" if n else ""
    if not r:
        return raport._n(Decimal(0), 2), "lei", alte or "nicio retragere în API"
    zile = sorted(z for z, _ in r if z)
    return (raport._n(p.retrageri, 2), "lei", "; ".join(
        x for x in (f"{len(r)} {'retragere' if len(r) == 1 else 'retrageri'}"
                    + (f", din {zi_ro(zile[0])}" if zile else ""), alte) if x))


def _lista_pop(id_: str, titlu: str, cap: tuple, randuri: list, gol: str) -> str:
    """Lista care se deschide la clic pe casetă (`popover`, fără JavaScript); se închide cu butonul sau cu un clic
    alături."""
    if randuri:
        corp = ('<table class="strans"><thead><tr>' + "".join(f"<th>{_e(c)}</th>" for c in cap) + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f'<td{" class=st" if k == 0 else ""}>{_e(c)}</td>' for k, c in enumerate(r))
                          + "</tr>" for r in randuri) + "</tbody></table>")
    else:
        corp = f'<p class="nota">{_e(gol)}</p>'
    return (f'<div id="{id_}" popover class="pop"><h4>{_e(titlu)}</h4>{corp}'
            f'<button type="button" popovertarget="{id_}" popovertargetaction="hide">Închide</button></div>')


def liste_portofoliu(p) -> str:
    """Listele din spatele casetelor „depuneri totale” și „retrageri”: fiecare operație, cu data."""
    dep = [(zi_ro(z), raport._n(s, 2) + " lei") for z, s in (p.lista_depuneri or ())]
    if p.lista_depuneri:
        dep.append(("total", raport._n(p.depuneri, 2) + " lei"))
    alte = [(zi_ro(z) if z else "—", "retragere", f"{raport._n(-s, 2)} lei") if portofoliu.e_retragere(tip, m, s) else
            (zi_ro(z) if z else "—", tip, "—" if s is None else f"{raport._n(s, 2)} {m}".strip())
            for z, tip, s, m in (p.alte_operatii or ())]
    if p.lista_retrageri:
        alte.append(("total retrageri", "", raport._n(p.retrageri, 2) + " lei"))
    if p.depuneri is None:
        gol_dep = gol_alte = "le dă numai API-ul brokerului"
    else:
        gol_dep = "lista apare la următoarea citire din API" if p.lista_depuneri is None else "nicio depunere în API"
        gol_alte = ("lista apare la următoarea citire din API" if p.alte_operatii is None else
                    "nicio retragere în API: în istoricul contului sunt numai cumpărări, vânzări și depuneri")
    return (_lista_pop("lista-depuneri", "Depunerile", ("data", "suma"), dep, gol_dep)
            + _lista_pop("lista-retrageri", "Retragerile și alte operații din API", ("data", "tipul", "suma"), alte,
                         gol_alte))


# --- Câștigul pe tot portofoliul, la fiecare deschidere a aplicației (cererea autorului, 7.11.2026): pe pagina de
# pornire, din ultimul instantaneu al API-ului; când are `portofoliu.VECHIME_API`, API-ul se citește din nou într-un
# fir (~10 s pe contul real), cu pagina reîncărcată, ca deschiderea să nu aștepte ---

CASTIG_LA_PORNIRE = True   # testele îl opresc (`tests/__init__.py`): ar citi portofoliul și API-ul autorului
_api, _lacat_api = {"fir": None, "eroare": "", "prima_deschidere": True}, threading.Lock()


def api_ruleaza() -> bool:
    """Se citește contul acum? Numai citirea din API: pregătirea paginilor de după ea (`pregateste`, ~12–24 s) nu
    ține pagina de start pe loc (autorul, 8.12.2026: „am numărat vreo 15 secunde… în portofoliul BVB ține mult mai
    puțin”; citirea însăși, 0,4 s)."""
    return _api["fir"] is not None and _api["fir"].is_alive() and _api.get("citeste", False)


def porneste_api(fortat: bool = False) -> bool:
    """Citirea API-ului într-un fir, dacă instantaneul e vechi (sau `fortat`: „Actualizează API”) și nu rulează deja
    una; întoarce dacă a pornit-o. În teste (`CASTIG_LA_PORNIRE` oprit), niciodată."""
    with _lacat_api:
        if not CASTIG_LA_PORNIRE or api_ruleaza() or not (fortat or portofoliu.de_reimprospatat()):
            return False

        def lucru():
            try:
                _api["eroare"] = portofoliu.la_zi(fortat=fortat)
            finally:
                _api["citeste"] = False
            pregateste(o_data=True)   # după portofoliul nou, memoria e la zi înainte de deschidere

        _api["citeste"] = True
        _api["fir"] = threading.Thread(target=lucru, daemon=True)
        _api["fir"].start()
        return True


def context_portofoliu() -> tuple:
    """(referința pe simbol, locul după randament pe simbol), din analiza de seară. Fără analiză (alt calendar, date
    lipsă), gol: coloanele arată „—”, iar pagina merge mai departe. Coloanele „șansa”, din forecast, au ieșit cu el
    (autorul, 18.11.2026: „scoate șansele”)."""
    ref, loc = {}, {}
    try:
        randuri = analiza_serii()[3]
        ref = {r.simbol: r.referinta for r in randuri}
        loc = {r.simbol: i for i, r in enumerate((r for r in randuri if not r.refuzat), 1)}
    except (ValueError, OSError, KeyError):
        pass
    return ref, loc


def _scadenta(s: str, lista) -> str:
    return f"{lista[s].emisiune.scadenta:%m.%Y}" if s in lista else "—"


# Data de referință a cuponului, când nu e cunoscută: cu atâtea zile înaintea plății (singurul caz verificat:
# R2706A, R2706B, R2906A, cupon 19.06.2026, referința 10.06.2026). Nici bvb.ro, nici API-ul n-o dau (probat 9.11.2026).
ZILE_REFERINTA = 9


def _cupon_urmator(s: str, lista, azi: date | None = None) -> str:
    """„plata (referința)”: data plății cuponului următor, la aniversarea emisiunii (aceeași cu `CouponDate` din
    API, 7 emisiuni din 7 pe 9.11.2026); referința cunoscută (`emisiuni.json`), altfel „~” cu `ZILE_REFERINTA`
    zile înainte."""
    if s not in lista:
        return "—"
    e, azi = lista[s].emisiune, azi or date.today()
    urm = next((c for c in e.cupoane() if c > azi), None)
    if urm is None:
        return "—"
    precedent = max((c for c in e.cupoane() if c <= azi), default=e.emisa)      # ca `calendar_studiu.fapte`
    ref = next((r for r in e.referinte if precedent < r < urm), None)
    return f"{urm:%d.%m.%Y} ({ref:%d.%m})" if ref else f"{urm:%d.%m.%Y} (~{urm - timedelta(days=ZILE_REFERINTA):%d.%m})"


def _cand(u) -> str:
    if len(u) > 2 and u[0] == date.today():        # prețul de azi din API; ora, numai în citirile vechi
        return "azi" + (f", {u[2]:%H:%M}" if u[2] is not None else "")
    return zi_ro(u[0]) + (f", {u[2]:%H:%M}" if len(u) > 2 and u[2] is not None else "")


def _lei_pc(net, din) -> str:
    return f"{raport._n(net / din * 100, 2, True)}% ({raport._n(net, 2, True)} lei)"


def randuri_portofoliu(p, tinta, ctx=None) -> list:
    """[(poziția, textul celulelor, legătura simbolului, legătura spre calculator)], pe coloanele `PORTOFOLIU_COLOANE`;
    fără calcul: simbolul, scadența, titlurile și ce lipsește, fără legături. Numai titlurile Fidelis: acțiunile și
    ETF-urile au calculele lor pe prima pagină (`prima_pagina`; cererea autorului, 15.11.2026)."""
    _, loc = ctx or context_portofoliu()
    lista = emisiuni.incarca()
    rez = []
    for x in p.pozitii:
        if fel_pozitie(x.simbol, lista) != FIDELIS_:
            continue
        cap = [x.simbol, _scadenta(x.simbol, lista), str(x.cantitate)]
        if x.calcul is None:
            rez.append((x, cap + [x.lipsa], None, None))
            continue
        c, v = x.calcul, x.calcul.variante[0]
        total, r, t, u = v.cumparare.total, v.rezultat, v.la_tinta, x.ultimul
        vanzari = [o for o in p.ordine if o.simbol == x.simbol and o.tip == portofoliu.VANZARE and o.activ]
        ord_txt = "; ".join(f"{o.cantitate} × {raport._n(o.pret, 4)}" for o in vanzari) or "—"
        ord_net = "; ".join(_lei_pc(o.calcul.variante[0].rezultat.net, o.calcul.variante[0].cumparare.total)
                            for o in vanzari if o.calcul is not None and o.calcul.variante[0].rezultat) or "—"
        text_ = cap + [
            ", ".join(f"{z:%d.%m}" for z, _, _ in x.loturi) or f"{x.zi:%d.%m}",
            f"{raport._n(x.pret, 4)} ({raport._n(x.pret + c.dobanda, 2)})",
            f"{raport._n(total / x.cantitate, 4)} ({raport._n(total, 2)} lei)" + ("" if x.potrivit else " ≠ platforma"),
            raport._n(x.y_cumparare, 2) + "%",
            f"{raport._n(u[1], 4)} ({_cand(u)})" if u else "—",
            raport._n((u[1] / x.pret - 1) * 100, 2, True) + "%" if u else "—",
            _lei_pc(r.net, total) if r else "—",
            _lei_pc(dob, total) if (dob := calculator.dobanda_detinere(c)) is not None else "—",
            _cupon_urmator(x.simbol, lista),
            raport._n(v.break_even, 4),
            f"{raport._n(t[0], 4)} ({raport._n(tinta, 2)}%)" if t else "—",
            (f"{raport._n(x.y_tinta, 2)}% ({raport._n(x.y_ultimul, 2)}%)" if x.y_ultimul is not None
             else f"{raport._n(x.y_tinta, 2)}%") if x.y_tinta is not None else "—",
            ord_txt, ord_net,
            str(loc[x.simbol]) if x.simbol in loc else "—"]
        calc = (f"/calculator?simbol={quote(x.simbol)}&cantitate={x.cantitate}&pret={x.pret}&zi={x.zi}"
                f"&zi_vanzare={p.zi_vanzare}&tinta={tinta}")
        spre = legatura(x.simbol, u[0]) if u else f"/fidelis?simbol={quote(x.simbol)}"
        rez.append((x, text_, spre, calc))
    return rez


def randuri_cumparari(p, ctx=None) -> list:
    """Ordinele de cumpărare active, pe coloanele `ORDINE_COLOANE`."""
    ref, loc = ctx or context_portofoliu()
    lista = emisiuni.incarca()
    detinute = {x.simbol: x.cantitate for x in p.pozitii}
    rez = []
    for o in p.ordine:
        if o.tip != portofoliu.CUMPARARE or not o.activ:
            continue
        r = ref.get(o.simbol)
        cost = o.calcul.variante[0].cumparare.total if o.calcul is not None else None
        rez.append([o.simbol, _scadenta(o.simbol, lista),
                    cu_de(detinute[o.simbol], "titluri", "titlu") if o.simbol in detinute else "", str(o.cantitate),
                    f"{raport._n(o.pret, 4)} ({raport._n(o.brut_decontare, 2)})" if o.brut_decontare else raport._n(o.pret, 4),
                    f"{raport._n(cost, 2)} ({raport._n(o.total, 2)})" if cost is not None else (o.eroare or "—"),
                    f"până la {zi_ro(o.pana_la)}" if o.pana_la else "până la anulare",
                    raport._n(r, 4) if r else "—",
                    raport._n((o.pret / r - 1) * 100, 2, True) + "%" if r else "—",
                    str(loc[o.simbol]) if o.simbol in loc else "—"])
    return rez


ORDINE_DE_MANA = ("simbol", "tip", "cant.", "preț net", "în lista platformei", "valabil până la", "stare")



def _cap_coloana(c: str) -> str:
    """„preț net (brut)” → „preț net”, iar „(brut)” pe al doilea rând, mic."""
    m = re.fullmatch(r"(.+?) (\(.+\))", c)
    return f'{_e(m[1])}<span class="sub">{_e(m[2])}</span>' if m else _e(c)


def _clase(*perechi) -> str:
    cc = [c for c, da in perechi if da]
    return f' class="{" ".join(cc)}"' if cc else ""


def inceputuri(grupuri) -> set:
    """Indicii coloanelor cu care începe un grup (în afară de prima): acolo, linia dintre grupuri."""
    rez, i = set(), 0
    for g, cc in grupuri:
        if i:
            rez.add(i)
        i += len(cc)
    return rez


def _cap_grupat(grupuri, stanga=(0,), cheie=None) -> str:
    """Două rânduri de cap: grupurile peste coloanele lor, apoi coloanele; cu `cheie` (coloana „grup: nume” →
    termenul din manual), titlul coloanei duce la explicația ei, ca în „Forecast”."""
    sus, jos, i, start = "", "", 0, inceputuri(grupuri)
    for k, (g, cc) in enumerate(grupuri):
        if g:
            sus += f'<th colspan="{len(cc)}"{_clase(("grup", True), ("g", k > 0))}>{_e(g)}</th>'
        for c in cc:
            text, ch = _cap_coloana(c), cheie(f"{g}: {c}" if g else c) if cheie else None
            if ch:
                text = f'<a href="/manual?c={ch}" title="Ce înseamnă: {_e(manual.TERMENI[ch].nume)}">{text}</a>'
            if g:
                jos += f'<th{_clase(("st", i in stanga), ("g", i in start))}>{text}</th>'
            else:   # fără grup: titlul pe ambele rânduri, nu o celulă goală deasupra (cererea autorului, 9.11.2026)
                sus += f'<th rowspan="2"{_clase(("ambele", True), ("st", i in stanga), ("g", i in start))}>{text}</th>'
            i += 1
    return f"<thead><tr>{sus}</tr><tr>{jos}</tr></thead>"


def titlu_portofoliu(p, tinta) -> str:
    """Rândul surselor, sub tabele."""
    citit = f"{zi_ro(p.copiat.date())} {p.copiat:%H:%M}" if p.copiat else "—"
    if p.sursa == "api":
        surse = (f"pozițiile, cash-ul, ordinele și execuțiile, API-ul brokerului, citit la {citit}; prețurile de azi, "
                 "ultima tranzacție din API (altfel închiderea ultimei zile, din istoric)")
    else:
        surse = ((f"pozițiile, lipitura din {citit}" if p.copiat else "pozițiile, fără lipitură")
                 + "; ordinele, trecute de mână sau din lista „Ordine”")
    return (f"Sursele: {surse}; referința și locul, din analiza de seară. Vânzările se calculează pe ședința din "
            f"{zi_ro(p.zi_vanzare)}; ținta {raport._n(tinta, 2)}% din totalul plătit. Fără verdicte și fără recomandări.")


def nota_vanzari(p) -> str:
    """Sub poziții, când niciun ordin de vânzare nu e deschis: de ce „Ordinul tău de vânzare” arată „—” (cererea
    autorului, 8.11.2026: din API veneau 0 ordine de vânzare deschise, 3 anulate, și pagina nu spunea)."""
    if any(o.tip == portofoliu.VANZARE and o.activ for o in p.ordine):
        return ""
    unde = ("în platforma brokerului (ordinele din API cu starea „la executie”)" if p.sursa == "api"
            else "printre ordinele trecute de mână sau din lista „Ordine”")
    return f"Niciun ordin de vânzare deschis {unde}: de aceea „Ordinul tău de vânzare” arată „—” pe fiecare poziție."


def _nume(x) -> str:
    """Numele firmei, la mouse pe simbol, la acțiuni și ETF-uri (M → Medlife; `Symbol.Name` din API): în tabel nu, să
    nu-l lățească (cererea autorului, 9.11.2026); o etichetă a paginii (`data-nume`, din CSS), imediat, nu indiciul
    browserului, care apare abia după o secundă și autorul nu l-a văzut."""
    return f' data-nume="{_e(x.nume)}"' if x.nume else ""


CU_SEMN = {"Acum: evoluția", "Acum: profit net (lei)", "Acum: dobânda ta (lei)", "Ordinul tău de vânzare: profit net (lei)"}
FARA_CASUTA = {"Emisiunea: simbol", "Emisiunea: scadența", "Emisiunea: titluri", "Cumpărarea: data"}
PLIN_LA = 1.0     # % la care verdele sau roșul ajunge la nuanța cea mai tare (profiturile Fidelis: zecimi de procent)


def _procentul(text: str) -> float | None:
    """„−0,46%” → −0.46; altfel None."""
    m = re.fullmatch(r"([+−-]?)([\d.]+,?\d*)%", text.strip())
    if not m:
        return None
    v = float(m[2].replace(".", "").replace(",", "."))
    return -v if m[1] in "−-" and m[1] else v


def casuta(coloana: str, text: str, cu_semn=None, fara=None) -> tuple:
    """(clasa celulei, HTML-ul): cifra în căsuță, completarea pe al doilea rând; fundalul verde la plus, roșu la minus,
    mai tare cu cât e mai departe de zero (plin la `PLIN_LA` %). `cu_semn`, `fara`: coloanele altei pagini (istoricul);
    implicit, ale „Pozițiilor Fidelis”."""
    cu_semn = CU_SEMN if cu_semn is None else cu_semn
    if coloana in (FARA_CASUTA if fara is None else fara) or text in ("—", "") or "; " in text:
        return "", _celula(text)
    if m := re.fullmatch(r"(\d+) × (\S+)", text):    # „2 × 98,5200” nu încape în coloana egală: prețul, sub el titlurile
        cap, sub = m[2], f"{m[1]} {'titlu' if m[1] == '1' else 'titluri'}"
    else:
        m = re.fullmatch(r"(.+?) (\(.+\)(?: ≠ platforma)?)", text)
        cap, sub = (m[1], m[2]) if m else (text, "")
    stil, v, semn = "", _procentul(cap), ""
    if coloana in cu_semn and v:
        a = 0.10 + 0.40 * min(abs(v) / PLIN_LA, 1)
        # `--a` și clasa: pe pagina întunecată, aceeași tărie în turcoaz și roșu (`body.neon .cut.plus`); PDF-ul, culoarea de aici
        stil = f' style="background: rgba({"46, 160, 67" if v > 0 else "207, 34, 46"}, {a:.2f}); --a: {a:.2f}"'
        semn = " plus" if v > 0 else " minus"
    return "cu-cut", (f'<div class="cut{semn}"{stil}><b>{_celula(cap)}</b>'
                      f'{f"<span class=sub>{_celula(sub)}</span>" if sub else ""}</div>')


def html_portofoliu(p, tinta, ctx=None) -> str:
    """Pozițiile și ordinele de cumpărare, cu formulele: în pagină și în PDF."""
    ctx = ctx or context_portofoliu()
    linii, start = [], inceputuri(POZ_GRUPURI)
    for x, text_, spre, calc in randuri_portofoliu(p, tinta, ctx):
        if calc is None:
            linii.append("<tr>" + f'<td class="st"{_nume(x)}>{_e(x.simbol)}</td>'
                         + "".join(f'<td class="st">{_e(c)}</td>' for c in text_[1:3])
                         + f'<td class="st" colspan="{len(PORTOFOLIU_COLOANE) - 3}">{_e(text_[3])}</td></tr>')
            continue
        celule = [f'<td class="st"{_nume(x)}><a href="{_e(spre)}" title="calculatorul: {_e(calc)}">{_e(x.simbol)}</a></td>']
        for i, c in enumerate(text_):
            if i:
                cls, h = casuta(PORTOFOLIU_COLOANE[i], c)
                celule.append(f'<td{_clase(("st", i == 1), (cls, bool(cls)), ("g", i in start))}>{h}</td>')
        linii.append("<tr>" + "".join(celule) + "</tr>")
    poz = (f'<table class="strans macheta rupt poz">{_cap_grupat(POZ_GRUPURI, (0, 1), manual.cheie_portofoliu)}<tbody>'
           f'{"".join(linii)}</tbody></table>'
           + (f'<p class="nota">{_e(nota_vanzari(p))}</p>' if nota_vanzari(p) else "")
           if linii else '<p class="nota">Nicio poziție.</p>')
    cc = randuri_cumparari(p, ctx)
    cump = (f'<table class="strans macheta rupt">{_cap_grupat(ORD_GRUPURI, (0, 1, 2, 6))}<tbody>'
            + "".join("<tr>" + "".join(f'<td{" class=st" if j in (0, 1, 2, 6) else ""}>{_celula(c)}</td>'
                                       for j, c in enumerate(r)) + "</tr>" for r in cc)
            + "</tbody></table>") if cc else '<p class="nota">Niciun ordin de cumpărare deschis.</p>'
    return "\n".join(["<h3>Pozițiile</h3>", poz, "<h3>Ordinele de cumpărare deschise</h3>", cump,
                      f'<p class="nota">{_e(titlu_portofoliu(p, tinta))}</p>',     # sub tabele: sus, numai tabelul
                      '<p><b>Formulele:</b></p><ul class="legenda">'
                      + "".join(f"<li>{_e(f)}</li>" for f in PORTOFOLIU_LEGENDA) + "</ul>"])


def foaie_portofoliu(p, tinta) -> tuple:
    """(numele foii, rândurile) pentru Excel, după macheta 4: banda, pozițiile, ordinele de cumpărare, formulele; capul
    grupat ca în pagină, o cifră pe celulă și completarea în coloana de lângă („A (B)” → A | „(B)”)."""
    ctx = context_portofoliu()
    poz = [t + [""] * (len(PORTOFOLIU_COLOANE) - len(t)) for _, t, _, _ in randuri_portofoliu(p, tinta, ctx)]
    sectiuni = [("Pozițiile", POZ_GRUPURI, poz),
                ("Ordinele de cumpărare deschise", ORD_GRUPURI, randuri_cumparari(p, ctx))]
    # ca pe pagină, fără casetele contului (ies, 18.11.2026): numai citirea API-ului și ședința vânzării
    banda = [(et, v + (f" {u}" if u else ""), c) for et, v, u, c in pe_scurt(p)[8:]]
    return export.tabele_grupate(PORTOFOLIU, titlu_portofoliu(p, tinta), banda, sectiuni, PORTOFOLIU_LEGENDA,
                                 )


def tiparit_portofoliu(p, tinta) -> str:
    """Corpul PDF-ului: pozițiile, ordinele de cumpărare și formulele, ca pe pagină; fără formulare."""
    return html_portofoliu(p, tinta)


def raspuns_portofoliu(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/portofoliu”: ținta, pozițiile, ordinele de cumpărare, formulele. Sursa e ultima citire
    a API-ului brokerului, arătată imediat; când are 15 minute (sau la „Actualizează API”, `?api=acum`), API-ul se
    citește din nou în fundal și pagina se reîncarcă singură (ca pagina de pornire). Casetele contului și secțiunea
    „Fără API” (lipitura, lista „Ordine”, ordinele de mână) au ieșit (autorul, 18.11.2026: „ocupă mult din ecran”,
    „sunt alte cifre față de portofoliul de pe prima pagină”; lipitura, de dinainte de API); casetele rămân pe prima
    pagină."""
    q = {k: v[-1] for k, v in parse_qs(interogare).items()}
    porneste_api(fortat=q.get("api") == "acum")
    citeste = api_ruleaza()
    try:
        tinta = _numar(q.get("tinta")) or portofoliu.TINTA
        p = portofoliu.calculeaza(portofoliu.incarca_complet(), tinta)
    except ValueError as ex:
        return 400, pagina("Pozițiile Fidelis", f'<p class="eroare">{_e(ex)}.</p>')
    # O singură bară, ca pe prima pagină (autorul, 18.11.2026: „mai restrânge partea de sus … multe spații, aia cu
    # ținta poate fi pusă la o treime”): API-ul, ținta, apoi, în dreapta, fișierele și istoricul.
    fara_api = {k: v for k, v in q.items() if k != "api"}
    din_nou = (f'<a class="buton" href="/portofoliu?{urlencode({**fara_api, "api": "acum"})}" '
               'title="citește din nou pozițiile, cash-ul, ordinele și execuțiile din API-ul brokerului">Actualizează API</a>')
    forma = ('<form class="tinta-sus" method="get" action="/portofoliu"><label title="profitul net, după comisioane, '
             'în % din totalul plătit; 3 = 3%">ȚINTĂ (%) DIN TOTALUL PLĂTIT '
             f'<input name="tinta" value="{_e(raport._n(tinta, 2))}" size="6" inputmode="decimal"></label>'
             '<button>Aplică</button></form>')
    fisiere = "".join(f'<a class="buton" href="/rapoarte/fisier?ce={PORTOFOLIU}&tinta={tinta}&format={f}" '
                      f'title="pagina, ca fișier {n}">{n}</a>' for f, (n, _) in FORMATE.items())
    bara = (f'<div class="bara-pp">{din_nou}{forma}<span class="dreapta">{fisiere}<a class="buton" href="/istoric" '
            'title="ce ai cumpărat, plătit, vândut și încasat">Istoricul meu</a></span></div>')
    if citeste:
        stare = ['<p class="nota">Se citește din nou API-ul brokerului; până atunci, ultima citire. Pagina se '
                 'reîncarcă singură.</p>']
    elif _api["eroare"]:
        stare = [f'<p class="eroare">{_e(_api["eroare"])}; se arată ultima citire.</p>']
    else:
        stare = []
    corp = [bara] + stare + [html_portofoliu(p, tinta)]
    return 200, pagina("Pozițiile Fidelis", "\n".join(corp),
                       cap='<meta http-equiv="refresh" content="5">' if citeste else "")

def istoricul_contului():
    """(istoricul, ora citirii) din ultima citire a API-ului; ValueError când citirea n-are operațiile."""
    d = portofoliu.incarca_complet()
    if "operatii" not in d:
        raise ValueError("ultima citire salvată a API-ului brokerului nu are operațiile; citește din nou din API")
    copiat = d.get("copiat")
    return istoric_.calculeaza(d["operatii"]), (datetime.fromisoformat(copiat) if copiat else None)


def citit_istoric(i, copiat) -> str:
    cand = f"{zi_ro(copiat.date())}, {copiat:%H:%M}" if copiat else "—"
    return (f"Sursa: {len(i.operatii)} operații din API, citite la {cand}. Fără verdicte și fără "
            "recomandări.")


def html_istoric(i, copiat) -> str:
    """Tabelele istoricului, cu formulele: în pagină și în PDF; capul grupat, ca la „Pozițiile Fidelis” (autorul,
    18.11.2026: „în stilul elegant și curat de la portofoliu”)."""
    corp = ["<h3>Pe titluri</h3>", _tabel_istoric(istoric_.GRUPURI_TITLURI, [istoric_.celule_titlu(t) for t in i.titluri],
                                                  istoric_.celule_total(i) if i.titluri else None),
            "<h3>Operațiile, cele mai noi întâi</h3>",
            _tabel_istoric(istoric_.GRUPURI_OPERATII, [istoric_.celule_operatie(o) for o in i.operatii])]
    lipsa = [f"<li>{_e(o.simbol)}, {_e(zi_ro(o.ora.date()))}: {_e(o.lipsa)}</li>" for o in i.operatii if o.lipsa]
    if lipsa:
        corp.append(f'<ul>{"".join(lipsa)}</ul>')
    corp.append("<h3>Cupoanele încasate (Fidelis)</h3>" + (
        _tabel_istoric(istoric_.GRUPURI_CUPOANE, [istoric_.celule_cupon(c) for c in i.cupoane],
                       ["Total", "", "", raport._n(i.total_cupoane)])
        if i.cupoane else '<p class="nota">Niciun cupon plătit până azi pe titlurile ținute.</p>'))
    if i.refuzate:
        corp.append("<ul>" + "".join(f"<li>{_e(s_)}: cupoanele nesocotite — {_e(m)}</li>" for s_, m in i.refuzate) + "</ul>")
    corp.append(f'<p class="nota">{_e(citit_istoric(i, copiat))}</p>')     # sub tabele, ca la „Pozițiile Fidelis”
    corp.append('<p><b>Formulele:</b></p><ul class="legenda">' + "".join(f"<li>{_e(f)}</li>" for f in istoric_.LEGENDA)
                + "</ul>")
    return "\n".join(corp)


def foaie_istoric(i, copiat) -> tuple:
    """(numele foii, rândurile) pentru Excel, după macheta 4, ca „Pozițiile Fidelis”: capul grupat, o cifră pe celulă,
    completarea în coloana de lângă."""
    sectiuni = [("Pe titluri", istoric_.GRUPURI_TITLURI,
                 [istoric_.celule_titlu(t) for t in i.titluri] + ([istoric_.celule_total(i)] if i.titluri else [])),
                ("Operațiile, cele mai noi întâi", istoric_.GRUPURI_OPERATII,
                 [istoric_.celule_operatie(o) for o in i.operatii])]
    if i.cupoane:
        sectiuni.append(("Cupoanele încasate (Fidelis)", istoric_.GRUPURI_CUPOANE,
                         [istoric_.celule_cupon(c) for c in i.cupoane] + [["Total", "", "", raport._n(i.total_cupoane)]]))
    cand = f"{zi_ro(copiat.date())}, {copiat:%H:%M}" if copiat else "—"
    banda = [("CITIT DIN API", cand, "contul brokerului"), ("OPERAȚII", str(len(i.operatii)), "cumpărări și vânzări")]
    return export.tabele_grupate(ISTORIC, f"{TITLU} — istoricul contului. {citit_istoric(i, copiat)}", banda,
                                 sectiuni, istoric_.LEGENDA)


def raspuns_istoric(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/istoric”: ce ai cumpărat și vândut, cu totalurile, profitul pe vânzări și cupoanele
    (`istoric.py`), din execuțiile API păstrate în instantaneul portofoliului; citit din nou ca la „Portofoliu”."""
    if api_ruleaza():
        _api["fir"].join()
    fortat = parse_qs(interogare).get("api") == ["acum"]   # B73: „Citește din nou” rămâne pe Istoric
    eroare = portofoliu.la_zi(fortat=fortat) if (CASTIG_LA_PORNIRE or not fortat) else ""
    try:
        i, copiat = istoricul_contului()
    except ValueError:
        return 200, pagina("Istoricul", '<p class="eroare">Istoricul vine din API-ul brokerului, iar ultima '
                           f'citire salvată nu are operațiile.</p><p><a class="buton" href="/istoric?api=acum">Citește '
                           'din nou din API</a></p>', activ=POZITII)
    # bara, ca la „Pozițiile Fidelis”: înapoi în stânga, fișierele în dreapta
    fisiere = "".join(f'<a class="buton" href="/rapoarte/fisier?ce={ISTORIC}&format={f}" '
                      f'title="istoricul, ca fișier {n}">{n}</a>' for f, (n, _) in FORMATE.items())
    corp = [f'<div class="bara-pp"><a class="buton" href="{POZITII}">← Portofoliu</a><span class="dreapta">{fisiere}'
            '</span></div>']
    if eroare:
        corp.append(f'<p class="eroare">{_e(eroare)}; se arată ultima citire.</p>')
    corp.append(html_istoric(i, copiat))
    return 200, pagina("Istoricul", "\n".join(corp), activ=POZITII)


def _tabel_istoric(grupuri, randuri, total=None) -> str:
    """Un tabel al istoricului, cu capul grupat și căsuțele „Pozițiilor Fidelis”; totalul, pe ultimul rând, aldin."""
    coloane = istoric_._plate(grupuri)
    start = inceputuri(grupuri)
    stanga = tuple(k for k, c in enumerate(coloane) if c in istoric_.STANGA)
    fara = set(istoric_.STANGA) | {c for c in coloane if c.endswith("titluri")}

    def rand(r, clasa=""):
        celule = []
        for k, (c, x) in enumerate(zip(coloane, r)):
            cls, h = casuta(c, x, istoric_.CU_SEMN, fara)
            celule.append(f'<td{_clase(("st", k in stanga), (cls, bool(cls)), ("g", k in start))}>{h}</td>')
        return f"<tr{clasa}>" + "".join(celule) + "</tr>"
    corp = "".join(rand(r) for r in randuri) + (rand(total, ' class="total"') if total else "")
    return f'<table class="strans macheta rupt istoric">{_cap_grupat(grupuri, stanga)}<tbody>{corp}</tbody></table>'


PORTOFOLIU_LEGENDA = portofoliu.LEGENDA   # în `portofoliu.py`: o citește și manualul


# --- Manualul: ce înseamnă fiecare coloană, din `manual.py`, cu exemplul pe datele de acum ---

EXEMPLU = "R3202A"   # emisiunea ordinului de probă; alta, din lista de pe pagină


def paragraf_larg(x: str) -> str:
    """Un paragraf al explicației lungi, cu începutul („Ce măsoară.”, „Cum se citește.”) îngroșat."""
    cap, _, rest = x.partition(". ")
    if rest and len(cap) <= 40:
        return f"<p><b>{_e(cap)}.</b> {_e(rest)}</p>"
    return f"<p>{_e(x)}</p>"


def _tabel_scor_macro() -> str:
    """Scorul macro (`macro_scor`; autorul, 16.11.2026: „tabelul în sine e greu de citit”): pe fiecare perioadă, două
    coloane, cifra și punctul; scrisul la stânga, fără bară de derulare; jos, scorul. Dedesubt: cum se citește, apoi
    de unde vine fiecare punct de acum (de la cât, la cât, între ce zile) și regula fiecărui rând, cu sursa."""
    from mymoneylab import macro_la_zi as mz, macro_scor as m
    azi = date.today()
    ff, cc = mz.factori(azi)
    cap1 = ('<tr><th rowspan="2">Secțiunea</th><th rowspan="2">Ce urmărim</th>'
            '<th rowspan="2" title="ponderea: punctul rândului merge de la minus pondere la plus pondere">pond.</th>'
            + "".join(f'<th colspan="2" class="per">{_e(c)}</th>' for c in coloane_macro(azi)) + "</tr>")
    cap2 = "<tr>" + '<th class="per">cifra</th><th>punct</th>' * len(m.COLOANE) + "</tr>"
    nr = {s.titlu: i for i, s in enumerate(manual.MACRO.sectiuni, 1)}
    clasa = lambda p: "plus" if p > 0 else "minus" if p < 0 else "zero"
    randuri = []
    for f in ff:
        celule = ""
        for j in range(len(m.COLOANE)):
            p, nota = m.punct(f, j)
            gri = " gri" if nota else ""
            vechi = j == 0 and cc[f.ce].de_reactualizat(azi)
            celule += (f'<td class="per{gri}{" vechi" if vechi else ""}">{_e(m.cifra(f, j))}'
                       + (f'<br><span class="general">{_e(cc[f.ce].zi)}</span>' if j == 0 else "")
                       + (" (de reactualizat)" if vechi else "") + '</td>'
                       f'<td class="pct {clasa(p)}">{_e(m.semn(p))}</td>')
        i = nr[f.sectiune]
        standard = f'<br><span class="general">{_e(f.standard)}</span>' if f.standard else ""
        randuri.append(f'<tr><td><a href="#s{i}">{i}. {_e(f.sectiune)}</a></td><td>{_e(f.ce)}{standard}</td>'
                       f'<td class="pct">de la −{f.pondere} la +{f.pondere}</td>{celule}</tr>')
    total = (f'<tr class="total"><td colspan="3"><b>Scorul macro</b> (suma punctelor, din maximum ±{m.maxim()})</td>'
             + "".join(
        f'<td class="per"><b>{_e(m.citire(s))}</b></td><td class="pct {clasa(s)}"><b>{_e(m.semn(s))}</b></td>'
        for s in m.scor(ff)) + "</tr>")
    de_ce = "<ul>" + "".join(f"<li><b>{_e(f.ce)}</b>: {_e(m.de_ce(f))}"
                             + (f' <b class="minus">· de reactualizat: {_e(_motiv_vechi(cc[f.ce]))}</b>'
                                if cc[f.ce].de_reactualizat(azi) else "") + "</li>" for f in ff) + "</ul>"
    reguli = "<ul>" + "".join(f"<li><b>{_e(f.ce)}</b>: {_e(f.regula)}. Sursa: {_e(f.sursa)}.</li>"
                              for f in ff) + "</ul>"
    return ('<h2 id="scor">Scorul macro, acum și pe trimestrele următoare</h2>'
            '<p class="nota">exercițiu, netestat</p>'
            f'<table class="scor-macro">{cap1}{cap2}{"".join(randuri)}{total}</table>'
            + "".join(f"<p>{_e(x)}</p>" for x in m.CUM_SE_CITESTE)
            + f'<p><b>Cifrele de acum, la {_e(zi_ro(azi))}</b>: {_e(mz.pe_scurt(cc, azi))}. Data și termenul fiecăreia: '
            '<a href="/analize?ce=macro#cifre">Analize → Macro</a>.</p>'
            + "<h3>De unde vine fiecare punct de acum</h3>" + de_ce
            + "<h3>Regula fiecărui rând, cu sursa</h3>" + reguli)


SEMN_MACRO = "<p>{{scor-macro}}</p>"   # locul tabelului în documentul analizei (`docs/«SIMBOL»-analiza-fundamentala.md`)
SEMN_PUTERE = "<p>{{puterea}}</p>"     # locul tabelului puterii în `docs/«SIMBOL»-analiza-tehnica.md`, secțiunea 2


def tabel_macro_titlu(simbol: str) -> str:
    """Scorul macro pe titlu (`macro_titlu`; autorul, 16.11.2026): pe fiecare rând al scorului general, cum ajunge
    cifra la firmă și de ce; pe fiecare perioadă, punctul titlului, iar unde diferă, și cel general; jos, scorul
    titlului și, dedesubt, cel general. Fără reguli scrise pentru titlu, fiecare rând cu punctul general și motivul
    `macro_titlu.NESCRIS` (planul fișelor pe firme, pasul 2)."""
    from mymoneylab import macro_la_zi as mz, macro_scor as m, macro_titlu as mt
    s = simbol.upper()
    azi = date.today()
    ff, cc = mz.factori(azi)
    stiri = _stiri_pe_randuri(azi)
    nr = {x.titlu: i for i, x in enumerate(manual.MACRO.sectiuni, 1)}
    clasa = lambda p: "plus" if p > 0 else "minus" if p < 0 else "zero"
    cap = ('<tr><th>Ce urmărim</th><th>Pe ' + _e(s) + '</th><th>De ce, pe scurt</th>'
           + "".join(f'<th class="per">{_e(c)}</th>' for c in coloane_macro(azi)) + "</tr>")
    randuri = []
    for f, r in mt.reguli(s, ff):
        celule, schimbat = "", False   # ponderea rândului e a scorului general (`macro_scor`)
        for i in range(len(m.COLOANE)):
            g, t = m.punct(f, i)[0], mt.punct(f, r, i)
            schimbat |= g != t
            celule += (f'<td class="per pct {clasa(t)}">{_e(m.semn(t))}'
                       + (f' <span class="general">(general {_e(m.semn(g))})</span>' if g != t else "") + "</td>")
        stire = "" if r.cum == mt.ZERO else "".join(
            f'<br><span class="stire">știre pe {_e(zi_ro(date.fromisoformat(z)))}: „{_e(titlu)}”; '
            + (f'{_e(_lamurire(z, titlu))}; ' if _lamurire(z, titlu) else "")
            + f'de verificat dacă atinge {_e(s)}</span>' for z, titlu in stiri.get(f.ce, ()))
        randuri.append(f'<tr{" class=schimbat" if schimbat else ""}><td><a href="/manual?capitol=macro#s{nr[f.sectiune]}">'
                       f'{_e(f.ce)}</a></td><td>{_e(r.cum)}</td><td>{_e(r.motiv)}{stire}</td>{celule}</tr>')
    tot = lambda clasa_rand, eticheta, scoruri, maxim: (
        f'<tr class="{clasa_rand}"><td colspan="3"><b>{eticheta}</b>, din maximum ±{maxim}</td>' + "".join(
            f'<td class="per pct {clasa(x)}">{_e(m.semn(x))}<br><span class="general">{_e(m.citire(x, maxim))}</span></td>'
            for x in scoruri) + "</tr>")
    st, sg = mt.scor(s, ff), m.scor(ff)
    dif = mt.diferite(s, ff)
    if dif:
        schimbari = "; ".join(f"{f.ce}: " + ", ".join(f"{c} {m.semn(g)} → {m.semn(t)}" for c, g, t in d)
                              for f, d in dif)
        rezumat = (f"Scorul macro pe {s} acum: {m.semn(st[0])} din maximum ±{mt.maxim(s, ff)} "
                   f"({m.citire(st[0], mt.maxim(s, ff))}), față de {m.semn(sg[0])} din maximum ±{m.maxim()} pe toată "
                   f"piața. Rândurile schimbate pe {s} (galben): {schimbari}."
                   + ("" if st != sg else " Schimbările se anulează între ele: scorul e același cu cel general pe "
                                          "toate perioadele."))
    elif not mt.scris(s):
        rezumat = (f"Pe {s}, cum ajunge fiecare canal la firmă nu e încă scris: fiecare rând are punctul general, "
                   "deci și scorul e cel general (planul fișelor pe firme, pasul 5).")
    else:
        rezumat = f"Pe {s}, niciun punct nu se schimbă: scorul e același cu cel general."
    trecut = ", ".join(m.semn(x) for x in mt.scor_trecut(s))
    editia = (f'<p>Față de ediția trecută ({_e(m.EDITIA_TRECUTA)} → {_e(m.EDITIA)}), scorul pe {_e(s)}: {_e(trecut)} → '
              f'{_e(", ".join(m.semn(x) for x in mt.scor(s)))} (acum, T4 2026, T1, T2, T3 2027; ediție față de ediție). '
              'Rândurile mutate și de ce: <a href="/analize?ce=macro#schimbari">Analize → Macro</a>.</p>')
    return (f'<p><b>{_e(rezumat)}</b></p>{editia}<table class="scor-macro">{cap}{"".join(randuri)}'
            + tot("total", f"Scorul macro pe {_e(s)}", st, mt.maxim(s, ff))
            + tot("total general-tot", "Scorul macro general", sg, m.maxim())
            + f'</table><p class="nota">{_e(mt.MASURAT)}</p>' + _cat_conteaza_titlu(s, azi)
            + f'<p class="nota"><b>Cifrele de acum, la {_e(zi_ro(azi))}</b>: {_e(mz.pe_scurt(cc, azi))}; data și termenul '
            'fiecăreia: <a href="/analize?ce=macro#cifre">Analize → Macro</a>. Prognozele pe trimestre, din ediția '
            f'{_e(m.EDITIA)}; punctele, regulile și sursele fiecărui rând: <a href="/manual?capitol=macro#scor">capitolul '
            'macro, scorul</a>. Exercițiu, netestat.</p>')


def _cat_conteaza_titlu(s: str, azi: date) -> str:
    """Măsurătoarea pasului 4 („cât contează fiecare factor”), pe titlu lângă BET (planul macro, pasul 7): pe luni,
    toată perioada și fără 2020. Numai descriere; „la fel” sau „nu o atinge” rămân din analiza firmei."""
    from mymoneylab import macro_factori as mf
    try:
        mm = mf.pe_titlu(s, azi)
    except (OSError, ValueError, KeyError) as ex:
        return f'<p class="nota">Cât contează fiecare factor pe {_e(s)}: lipsește ({_e(type(ex).__name__)}).</p>'
    nr = lambda x: mf._nr(x.r)
    corp = "".join(f'<tr><td>{_e(x.ce)}</td><td class="pct">{nr(x.bet)}</td><td class="pct">{nr(x.titlu)}</td>'
                   f'<td>{_e(x.titlu.citire(x.titlu.r))}</td><td class="pct">{nr(x.titlu_fara_2020)}</td>'
                   f'<td>{_e(x.titlu_fara_2020.citire(x.titlu_fara_2020.r))}</td></tr>' for x in mm)
    n = mm[0].titlu.n if mm else 0
    return (f'<h3>Cât contează fiecare factor, pe {_e(s)} lângă BET</h3>'
            f'<p>Aceeași măsurătoare ca pe <a href="/analize?ce=macro#cat-conteaza">Analize → Macro</a>, pe luni '
            f'({n} de luni din noiembrie 2016): cât merge prețul {_e(s)} (cu dividendele reinvestite, ca dividendul să '
            'nu pară scădere) împreună cu fiecare factor; corelația, de la −1 la +1. BET e fără dividende, ca în '
            'măsurătoarea generală. Numai descriere: „la fel” sau „nu o atinge” vin din analiza firmei, iar o legătură '
            'din trecut poate ține de o regulă care s-a schimbat (inflația, mai sus).</p>'
            '<table class="scor-macro"><tr><th>Rândul</th><th>BET</th><th>' + _e(s) + '</th><th>pe ' + _e(s) +
            '</th><th>' + _e(s) + ', fără 2020</th><th>fără 2020</th></tr>' + corp + '</table>'
            '<p class="nota"><code>macro_factori.pe_titlu</code>; pragul de zgomot 2/√n (≈0,18 pe toată perioada, '
            '≈0,20 fără 2020). Cele 6 rânduri fără serie pe ani nu se pot măsura așa.</p>')


def _la_sectiune(n: int, text: str) -> str:
    """Legătura spre secțiunea n a analizei de pe aceeași pagină, care o și deschide (secțiunile stau închise)."""
    return (f'<a href="#a{n}" onclick="var d=document.getElementById(\'a{n}\'); if (d) d.open=true">'
            f'{_e(text)}</a>')


def _reguli_fundamental() -> str:
    """Capitolul „Analiza fundamentală”, secțiunea „Scorul fundamental”: regulile, treptele și ponderile celor 32 de
    rânduri, cu numele standard, și ce rămâne afară (propunerea validată de autor, 16.11.2026; după datoria 31, fără
    nicio firmă: punctele pe o firmă stau pe pagina ei)."""
    from mymoneylab import fundamental_scor as fs
    # regulile sunt aceleași pe orice firmă (fără bănci, care au rândurile lor); se iau numai ele
    prima = next(s for s in fs.FIRME if s in fs.EDITII and fs.CIFRE[s].get("familia") not in (fs.BANCA, fs.FOND))
    rr = fs.FIRME[prima](fs.EDITII[prima])
    titlu = {l: t for l, t, _ in fs.SECTIUNI}
    randuri = "".join(
        f'<tr><td>{r.nr}</td><td>{_e(r.sectiune)}. {_e(titlu[r.sectiune])}</td><td>{_e(r.ce)}'
        + (' <span class="general">(document)</span>' if r.doar_acum else "")
        + (f'<br><span class="general">{_e(fs.STANDARD[r.nr])}</span>' if r.nr in fs.STANDARD else "")
        + f'</td><td>{_e(r.regula)}</td><td class="pct">de la −{r.pondere} la +{r.pondere}</td></tr>'
        for r in rr)
    pe_sect = "; ".join(f"{l}. {t.split(':')[0].lower()}, ±{m}" for l, t, _, _, m in fs.pe_sectiuni(rr))
    return ('<h2 id="scor">Scorul fundamental</h2><p class="nota">exercițiu, netestat</p>'
            + "".join(f"<p>{_e(x)}</p>" for x in fs.CUM_SE_CITESTE)
            + '<table class="scor-macro fundamental"><tr><th>#</th><th>Secțiunea</th><th>Ce urmărim</th>'
            '<th>Regula</th><th title="ponderea: punctul rândului merge de la minus pondere la plus pondere">pond.</th>'
            '</tr>' + randuri
            + f'<tr class="total"><td colspan="4"><b>Scorul</b>: suma punctelor, din maximum ±{fs.maxim(rr)}; pe '
            f'secțiuni, din maximum: {_e(pe_sect)}</td><td class="pct"><b>±{fs.maxim(rr)}</b></td></tr></table>'
            '<h3>Ce rămâne afară, și de ce</h3><ul>' + "".join(f"<li>{_e(x)}</li>" for x in fs.AFARA) + "</ul>")


PROBA_SCOR_FINAL = ("un document de lucru privat", "scorul final (macro + fundamental) n-a trecut "
                    "proba pe trecut: cu rândurile care se pot socoti la data lor (29 de puncte din 71), pe 2022–2026 "
                    "n-a ghicit mai bine decât „cât de des s-a întâmplat” nici dacă titlul bate fondul BET în 6 luni, "
                    "nici dacă aduce peste 20% net în 12 luni; de aceea scorurile rămân exercițiu, netestat")


REGULI_FORECAST = {"s1_persistenta": "regula „semestrul I”", "reper_naiv_p9": "reperul naiv"}


# „Urmează”: calendarul financiar și adunările acționarilor (autorul, 21.11.2026, „da”; auditul TGN/SNN, observația 5)
SURSA_URMEAZA = "calendarele bvb.ro: financiar și AGA"


def html_urmeaza(simbol: str, azi: date | None = None) -> str:
    """„Urmează” pe fișa firmei (cererea autorului, 19.11.2026): evenimentele din calendarul bvb.ro, ce se reface după
    fiecare și ce forecast se judecă; rapoartele trecute și netranscrise, „de reactualizat” (`urmeaza`)."""
    from mymoneylab import fundamental_scor as fs, urmeaza as u
    azi = azi or date.today()
    vin, restante, citit = u.urmatoare(simbol, azi)
    sursa = (f'{SURSA_URMEAZA}, citite {zi_ro(date.fromisoformat(citit))}' if citit else SURSA_URMEAZA)
    are_scor = simbol.upper() in fs.FIRME

    def ce_se_face(e) -> str:
        parti = []
        if e.randuri and are_scor:
            parti.append(f'se reface <a href="#scor-fundamental">scorul fundamental</a>, rândurile '
                         f'{u.intervale(e.randuri)} (ediția din {fs.EDITIA} rămâne, ca să se vadă ce s-a mutat)')
        if e.raport:
            parti.append("P/E și P/BV la zi, din raportul nou")
        if e.forecast:
            ff = "; ".join(f'{_e(REGULI_FORECAST.get(r, r))} {float(p) * 100:.0f}%' for _, r, p, _ in e.forecast)
            ev = e.forecast[0][0]
            parti.append(f'se judecă forecastul {_e(ev)} ({_e(u.jf.EVENIMENTE_REZULTATE.get(ev, ev))}), '
                         f'scris pe {zi_ro(date.fromisoformat(e.forecast[0][3]))}: {ff}')
        return ": " + "; ".join(parti) if parti else ""

    rr = [f'<span class="eroare">a apărut pe {e.zi:%d.%m.%Y}: {_e(e.ce)}, netranscris încă; de reactualizat</span>'
          f'{ce_se_face(e)}' for e in restante]
    rr += [f'<b>{e.zi:%d.%m.%Y}</b>, {_e(e.ce)}{ce_se_face(e)}' for e in vin]
    if not rr:
        return (f'<p><b>Urmează.</b> Nimic în {sursa}.</p>' if citit else
                '<p><b>Urmează.</b> <span class="gri">Calendarele bvb.ro (financiar și AGA) nu sunt citite pentru această firmă '
                '(se citește pentru acțiunile din cont).</span></p>')
    return (f'<p id="urmeaza"><b>Urmează</b> ({sursa}). ' + " · ".join(rr) + '. <span class="nota">Forecastul pe un '
            'raport se scrie înainte de publicare și se judecă după; unul scris după nu se judecă.</span></p>')


def tabel_fundamental(simbol: str) -> str:
    """Scorul fundamental pe firmă (`fundamental_scor`; propunerea validată de autor, 16.11.2026): verdictul, scorul
    pe secțiuni, apoi tabelul rândurilor (regula, cifra, punctul, ponderea), fiecare secțiune cu legătura spre
    secțiunea ei din analiză. Fără scor pentru firmă: șir gol."""
    from mymoneylab import fundamental_scor as fs
    if simbol.upper() not in fs.FIRME:
        return ""
    from mymoneylab import urmeaza as u
    s = simbol.upper()
    i = fs.la_zi(s)
    rr = fs.randuri(s, i)
    tot, mx = fs.scor(rr), fs.maxim(rr)
    _, restante, _ = u.urmatoare(s, date.today())
    vechi = {n for e in restante for n in e.randuri}
    stiri = fs.stiri_firma(s, date.today())
    raport = _raportul_citit(s)
    pe_rand = {}
    for z, titlu, nn in stiri:
        for n in nn:
            pe_rand.setdefault(n, (z, titlu))
    clasa = lambda p: "plus" if p > 0 else "minus" if p < 0 else "zero"
    semn = lambda p: "0" if p == 0 else f"+{p}" if p > 0 else f"−{-p}"
    sect = fs.pe_sectiuni(rr)
    fond = any(r.nr == 36 for r in rr)
    la, proprii = ("un fond", "36–38, proprii fondurilor") if fond else ("o bancă", "33–35, proprii băncilor")
    rezumat = (f"Scorul fundamental pe {s} acum: {semn(tot)} puncte, din maximum ±{mx}, {fs.verdict(tot, mx)} "
               f"(pragul: ±{round(mx / 5)}, o cincime din maxim). Pe secțiuni: "
               + "; ".join(f"{t.split(':')[0].lower()} {semn(p)}, din maximum ±{m}" for _, t, _, p, m in sect) + "."
               + (f" Necitite: {sum(r.necitit for r in rr)} din {len(rr)} rânduri (punct 0, în afara maximului; "
                  "fișa firmei se completează la pasul 5 al planului fișelor pe firme)." if any(r.necitit for r in rr)
                  else "")
               + (f" Nu se aplică la {la}: {sum(r.nu_se_aplica for r in rr)} rânduri (punct 0, în afara maximului: "
                  f"cifra n-are sens la {la}, deci nu se caută); în locul lor, rândurile {proprii}."
                  if any(r.nu_se_aplica for r in rr) else ""))
    randuri = []
    for l, t, a, p, m in sect:
        randuri.append(f'<tr class="grup-scor"><td colspan="4"><b>{l}. {_la_sectiune(a, t)}</b> '
                       f'<span class="general">(analiza, {a})</span></td>'
                       f'<td class="pct {clasa(p)}"><b>{semn(p)}</b></td><td class="pct">±{m}</td></tr>')
        for r in rr:
            if r.sectiune == l:
                doc = ' <span class="general">(document)</span>' if r.doar_acum else ""
                semn_ = (' <span class="eroare">de reactualizat: a apărut raportul nou</span>' if r.nr in vechi else "")
                if r.de_refacut:
                    semn_ += f' <span class="eroare">baza: {_e(r.de_refacut)}</span>'
                if r.nr in pe_rand:
                    z, ti = pe_rand[r.nr]
                    if fs.din_raportul_citit(z, (r.nr,), raport):
                        semn_ += (f' <span class="general">(știre pe {z:%d.%m.%Y}: „{_e(ti)}”: e raportul din '
                                  f'{raport.publicat:%d.%m.%Y}, deja în cifre)</span>')
                    else:
                        semn_ += f' <span class="eroare">știre pe {z:%d.%m.%Y}: „{_e(ti)}”; de verificat</span>'
                std = f'<br><span class="general">{_e(fs.STANDARD[r.nr])}</span>' if r.nr in fs.STANDARD else ""
                randuri.append(f'<tr><td>{r.nr}</td><td>{_e(r.ce)}{doc}{std}</td><td>{_e(r.regula)}</td>'
                               f'<td>{_e(r.cifra)} <span class="general">({_e(fs.SURSA[r.nr][0])}: {_e(r.sursa)}; '
                               f'{_e(r.baza) + "; " if r.baza else ""}cifra la {_e(r.zi)})</span>'
                               f'{semn_}</td>'
                               f'<td class="pct {clasa(r.punct)}">{semn(r.punct)}</td>'
                               f'<td class="pct">de la −{r.pondere} la +{r.pondere}</td></tr>')
    cap = ('<tr><th>#</th><th>Ce urmărim</th><th>Regula</th><th>Cifra, cu sursa</th><th>punct</th>'
           '<th title="ponderea: punctul rândului merge de la minus pondere la plus pondere">pond.</th></tr>')
    total = (f'<tr class="total"><td colspan="4"><b>Scorul fundamental pe {_e(s)}</b>: {_e(fs.verdict(tot, mx))}</td>'
             f'<td class="pct {clasa(tot)}"><b>{semn(tot)}</b></td><td class="pct"><b>±{mx}</b></td></tr>')
    return (f'<div class="scor-fundamental"><h3 id="scor-fundamental">Scorul fundamental, acum</h3>'
            f'<p class="nota">exercițiu, netestat · azi, din date: {_e(fs.pret(i))}; titlurile de stat: '
            f'{_e(fs._n(i.titluri))}% ({_e(i.titluri_ce)})</p>' + html_pbv_in_fata(s, i, rr)
            + html_schimbari_fundamental(s, rr)
            + html_stiri_firma(s, stiri) +
            f'<p class="nota"><b>{_e(PROBA_SCOR_FINAL[1])}</b> (<code>{PROBA_SCOR_FINAL[0]}</code>)</p>'
            f'<p><b>{_e(rezumat)}</b></p><table class="scor-macro fundamental">{cap}{"".join(randuri)}{total}</table>'
            + "".join(f'<p class="nota">{_e(x)}</p>' for x in fs.CUM_SE_CITESTE)
            + '<p class="nota">Regulile pe larg: <a href="/manual?capitol=fundamentala#scor">Manualul, „Analiza '
            'fundamentală”, scorul fundamental</a>.</p></div>')


def html_pbv_in_fata(s: str, i, rr) -> str:
    """P/BV în față și pe fișa firmei, ca pe „Analize” → Fundamentală (pasul 7 al planului fundamental): P/BV-ul firmei
    azi, față de mediana ei pe 10 ani (rândul 15) și față de bursa întreagă (`bursa_intreaga`); descriere, nu regulă."""
    from mymoneylab import bursa_intreaga as bi, fundamental_scor as fs, macro_la_zi as mz
    r15 = next(r for r in rr if r.nr == 15)
    med = fs.mediana([x[2] for x in fs.istoric(fs.CIFRE[s])]) if "istoric" in fs.CIFRE[s] else None
    firma = (f'P/BV pe {_e(s)}: <b>{fs._n(i.pbv)}</b> (cifra la {_e(r15.zi)})'
             + (f', de {fs._n(i.pbv / med)} ori mediana lui pe 10 ani ({fs._n(med)}, rândul 15)' if med else ""))
    bursa = ""
    luni = (bi.incarca().get("luni") or {})
    if luni:
        a = bi.acum(luni, None)
        l = a["luna"]
        bursa = (f'; bursa întreagă, la sfârșitul lui {mz.LUNI[int(l[5:7]) - 1]} {l[:4]}: {fs._n(a["pbv"]["acum"])}, '
                 f'față de {fs._n(a["pbv"]["mediana"])} de obicei')
    return (f'<p class="in-fata"><b>În față: P/BV, prețul față de averea netă.</b> {firma}{bursa}. Pe trecut, pe bursă, '
            'firmele cu P/BV mic au adus mai mult în 12 luni decât cele cu P/BV mare (descriere, nu regulă: '
            '<a href="/analize?ce=fundamentala#sinteza">„Analize” → Fundamentală</a>).</p>')


def html_schimbari_fundamental(s: str, rr) -> str:
    """Ce s-a mutat față de ediția de dinainte, cum a dat-o ea (`fundamental_scor.trecuta`), rând cu rând, cu motivul
    (`de_ce`) și cu cifra de atunci și de acum."""
    from mymoneylab import fundamental_scor as fs
    if s not in fs.EDITII:
        return '<p><b>Prima ediție</b> a scorului pe această firmă: nimic de comparat încă.</p>'
    vechi = fs.trecuta(s)
    semn = lambda p: "0" if p == 0 else f"+{p}" if p > 0 else f"−{-p}"
    zi = fs._zi_ro(fs.EDITII[s].zi)
    ss = fs.schimbari(rr, vechi)
    scor_v, maxim_v = fs.scor_trecut(s)
    cap = (f'<p><b>Față de ediția din {zi}</b>: {semn(scor_v)} din {maxim_v} → {semn(fs.scor(rr))} din '
           f'{fs.maxim(rr)}. ')
    if not ss:
        return cap + 'Niciun rând nu s-a mutat.</p>'
    motiv = fs.de_ce(s, rr)
    return cap + "; ".join(f'rândul {a.nr} ({_e(a.ce)}): {semn(b.punct)} → {semn(a.punct)}, {_e(motiv[a.nr])}; '
                           f'atunci {_e(b.cifra)}, acum {_e(a.cifra)}' for a, b in ss) + '.</p>'


def html_stiri_firma(s: str, stiri: list) -> str:
    """Titlurile despre firmă din „La Prima Oră” (ultimele zile), cu rândurile atinse; „de verificat”, nu cifră."""
    from mymoneylab import fundamental_scor as fs, stiri_macro as sm
    if not stiri:
        return f'<p class="nota">Știri despre {_e(s)} în „La Prima Oră”, ultimele {sm.ZILE} zile: niciuna.</p>'
    raport = _raportul_citit(s)
    def ce(z, nn):
        if not nn:
            return ""
        if fs.din_raportul_citit(z, nn, raport):
            return f' (rândurile {", ".join(map(str, nn))}: e raportul din {raport.publicat:%d.%m.%Y}, deja în cifre)'
        return f' (rândurile {", ".join(map(str, nn))}, de verificat)'
    return (f'<p class="nota">Știri despre {_e(s)} în „La Prima Oră”, ultimele {sm.ZILE} zile (numai titlul; cifra se '
            'schimbă din raport): ' + "; ".join(f'{z:%d.%m.%Y}, „{_e(t_)}”' + ce(z, nn) for z, t_, nn in stiri) + '.</p>')


def _raportul_citit(simbol: str):
    """Rezultatul cel mai nou al firmei din `rezultate-la-zi.csv`, sau None (fără fișier, stricat sau fără firmă)."""
    from mymoneylab import rezultate_la_zi as rz
    try:
        return rz.incarca().get(simbol.upper())
    except (OSError, ValueError):
        return None


_LEGATURA = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")


def _cu_legaturi(x: str) -> str:
    """Textul manualului, cu trimiterile „[[adresa|text]]” făcute legături (autorul, 16.11.2026: „dacă faci
    trimiteri, fă link”)."""
    return _LEGATURA.sub(lambda m: f'<a href="{m.group(1)}">{m.group(2)}</a>', _e(x))


def html_capitol(c, tipar: bool = False) -> str:
    """Corpul unui capitol al manualului: introducerea, (la macro) sinteza și scorul, cuprinsul pe grupuri, apoi
    secțiunile, fiecare cu ce e, de ce ne uităm, la ce ne uităm, (la macro) România acum, semnalele, (la macro) ce
    înseamnă pentru tine și exemplul pe TGN (la fundamentală); termenii explicați deja trimit la pagina lor.
    `tipar`: pentru PDF, fără butonul PDF."""
    pdf = ("" if tipar else f'<a class="buton" href="/rapoarte/fisier?ce={CAPITOL}&capitol={quote(c.cheie)}'
           '&format=pdf" title="tot capitolul, ca fișier PDF">PDF</a>')
    corp = [f'<div class="foaie lata"><p class="nota"><a href="/manual">Manualul</a> › capitole'
            f'<span class="dreapta">{pdf}</span></p>'
            f'<h1>{_e(c.titlu)}</h1>', *(f"<p>{_cu_legaturi(x)}</p>" for x in c.intro)]
    if c.cheie == "fundamentala":                   # scorul fundamental, înaintea cuprinsului (ca la macro)
        corp.append(_reguli_fundamental())
    if c.sinteza:                                   # capitolul macro: sinteza și scorul, înaintea cuprinsului
        corp += ['<h2 id="sinteza">Sinteza</h2>', *(f"<p>{_cu_legaturi(x)}</p>" for x in c.sinteza),
                 _tabel_scor_macro()]
    if any(s.grup for s in c.sectiuni):             # cuprinsul pe grupuri, numerotarea continuă
        cuprins, grup = [], None
        for i, s in enumerate(c.sectiuni, 1):
            if s.grup != grup:
                cuprins.append(("</ol>" if grup is not None else "") + f'<h3>{_e(s.grup)}</h3><ol start="{i}">')
                grup = s.grup
            cuprins.append(f'<li><a href="#s{i}">{_e(s.titlu)}</a></li>')
        corp += ['<h2>Cuprins, în ordinea importanței</h2>', *cuprins, "</ol>"]
    else:
        corp.append('<h2>Cuprins, în ordinea importanței</h2><ol>' + "".join(
            f'<li><a href="#s{i}">{_e(s.titlu)}</a></li>' for i, s in enumerate(c.sectiuni, 1)) + "</ol>")
    grup = None
    for i, s in enumerate(c.sectiuni, 1):
        if s.grup and s.grup != grup:
            corp.append(f'<p class="grup-capitol">{_e(s.grup)}</p>')
            grup = s.grup
        corp += [f'<h2 id="s{i}">{i}. {_e(s.titlu)}</h2>', *corp_sectiune(s)]
    corp += [f"<p>{_cu_legaturi(x)}</p>" for x in c.incheiere]
    return "".join(corp) + "</div>"


def corp_sectiune(s) -> list:
    """O secțiune a unui capitol, fără titlu: ce e, de ce ne uităm, la ce ne uităm, (la macro) România acum, semnalele,
    (la macro) ce înseamnă pentru tine, exemplul pe TGN (la fundamentală), termenii, criteriile pe larg. Aceeași în
    Manual și pe „Analize” → Macro (planul macro, pasul 6: un singur text)."""
    lista = lambda xs: "<ul>" + "".join(f"<li>{_cu_legaturi(x)}</li>" for x in xs) + "</ul>"
    corp = [f"<p><b>Ce e.</b> {_cu_legaturi(s.ce_e)}</p>", f"<p><b>De ce ne uităm.</b> {_cu_legaturi(s.de_ce)}</p>",
            "<h3>La ce ne uităm</h3>", lista(s.la_ce)]
    if s.acum:                                      # capitolul macro: cifrele de azi, cu sursa și data citirii
        corp += ["<h3>România acum</h3>", lista(s.acum)]
    corp += ["<h3>Ce e bine, ce e semnal de alarmă</h3>", lista(s.semnale)]
    if s.pe_bvb:                                    # capitolul tehnic: proba pe BVB, numai descriere (pasul 5)
        corp += ["<h3>Ce a arătat proba pe BVB</h3>", lista(s.pe_bvb)]
    if s.pentru_tine:                               # capitolul macro: acțiunile BVB, ETF-urile, Fidelis
        corp += ["<h3>Ce înseamnă pentru tine</h3>", lista(s.pentru_tine)]
    if s.pe_tgn:
        corp += ["<h3>Pe TGN</h3>", lista(s.pe_tgn)]
    if s.termeni:
        corp.append('<p class="nota">Pe larg, în manual: ' + ", ".join(
            f'<a href="/manual?c={k}">{_e(manual.TERMENI[k].nume)}</a>' for k in s.termeni) + "</p>")
    for titlu, paragrafe in s.pe_larg:              # scorurile, fiecare criteriu pe larg (autorul, 16.11.2026)
        corp += [f"<h3>{_e(titlu)}</h3>", *(f"<p><b>{_e(cap)}.</b> {_e(x)}</p>" for cap, x in paragrafe)]
    return corp


def raspuns_capitol(cheie: str) -> tuple:
    """Un capitol al manualului, ca pagină (`html_capitol`)."""
    c = manual.CAPITOLE.get(cheie)
    if c is None:
        return 404, pagina("Manualul", f'<p class="eroare">Capitolul „{_e(cheie)}” nu e în manual.</p>')
    return 200, pagina("Manualul", html_capitol(c), activ=MACRO if cheie == "macro" else "/manual")


def raspuns_manual(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/manual” (cuprinsul), „/manual?c=cheie&simbol=…” (un termen) și
    „/manual?capitol=cheie” (un capitol, `manual.CAPITOLE`)."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    if "capitol" in q:
        return raspuns_capitol(q["capitol"])
    cheie = q.get("c", "")
    if not cheie:
        corp = ['<div class="foaie lata"><h1>Manualul</h1><p>Ce înseamnă fiecare coloană din tabele, la ce îți folosește, '
                'cum se calculează și un exemplu pe datele de acum. Titlul unei coloane din tabel duce tot aici.</p>',
                '<h2 id="capitole">Capitole</h2><ul class=termeni>' + "".join(
                    f'<li><a href="/manual?capitol={k}">{_e(c.titlu)}</a> <span class="nota">({len(c.sectiuni)} '
                    'secțiuni, în ordinea importanței)</span></li>' for k, c in manual.CAPITOLE.items()) + "</ul>"]
        for titlu, tabel in (("Pe „Portofoliu”", "acasa"), ("Pe fișa acțiunii", "fisa"),
                             ("Pe pagina „Forecast” și în „Locul în grup”", "forecast"),
                             ("În raportul pe toate emisiunile", "toate"),
                             ("În portofoliu", "portofoliu")):
            corp.append(f'<h2 id="{tabel}">{titlu}</h2><ul class=termeni>' + "".join(
                f'<li><a href="/manual?c={k}">{_e(t.nume)}</a> <span class="nota">({_e(t.titlu)})</span></li>'
                for k, t in manual.TERMENI.items() if t.tabel == tabel) + "</ul>")
        return 200, pagina("Manualul", "".join(corp) + "</div>")
    t = manual.TERMENI.get(cheie)
    if t is None:
        return 404, pagina("Manualul", f'<p class="eroare">Termenul „{_e(cheie)}” nu e în manual.</p>')
    simbol = q.get("simbol", "FP" if cheie == "f_f5_fond" else
                   {"acasa": "TGN", "forecast": "TLV"}.get(t.tabel, EXEMPLU)).upper()
    tabelul ={"portofoliu": "portofoliu", "forecast": "pagina „Forecast”",
               "fisa": "fișa acțiunii", "acasa": "„Portofoliu”"}.get(t.tabel,
                                                                                                   "raportul pe toate")
    # la indicatori, explicația pe larg în locul celei pe scurt (cererea autorului, 15.11.2026: „vreau pe lung”)
    sens = (f'<h2>Ce înseamnă, pe larg</h2><p>{_e(t.pe_scurt)}</p>' + "".join(paragraf_larg(x) for x in t.pe_larg)
            if t.pe_larg else f'<h2>Pe scurt</h2><p>{_e(t.pe_scurt)}</p>')
    corp = [f'<div class="foaie lata"><p class="nota"><a href="/manual">Manualul</a> › {tabelul}</p>'
            f'<h1>{_e(t.nume)}</h1><p class="nota">În tabel: „{_e(t.titlu)}”</p>{sens}'
            f'<h2>La ce îți folosește</h2><p>{_e(t.la_ce)}</p>']
    if f := manual.formula(t):
        corp.append(f'<h2>Cum se calculează</h2><div class="formula">{_e(f)}</div>')
    try:
        ex_ = exemplu(t, simbol)
    except ValueError as ex:
        ex_ = f'<p class="eroare">Exemplul nu se poate face: {_e(ex)}.</p>'
    if t.tabel == "acasa":           # pe prima pagină: calculul pe cifre, imediat sub formulă („văzut cifrele în formulă”)
        corp.append(ex_)
    if t.atentie:
        corp.append(f'<h2>Atenție</h2><div class="atentie">{_e(t.atentie)}</div>')
    if t.tabel != "acasa":
        corp.append(ex_)
    return 200, pagina("Manualul", "".join(corp) + "</div>")


def exemplu(t, simbol: str) -> str:
    """Rândul emisiunii din tabelul termenului, cu coloana lui marcată, și calculul din raportul ei."""
    if t.tabel == "portofoliu":
        return exemplu_portofoliu(t, simbol)
    if t.tabel in ("fisa", "acasa"):
        return exemplu_v2(t, simbol)
    if t.tabel == "forecast":
        return exemplu_forecast(t, simbol)
    zi, rez = rapoarte_zilei()
    simboluri = [r.simbol for r in rez]
    rand = next(((r, c) for r, c in raport.randuri_tabel(rez)[0] if r.simbol == simbol), None)
    coloane = raport.COLOANE
    celule = rand[1] if rand else None
    ales = [manual.cheie_raport(c) == t.cheie for c in coloane]
    rez_ = [f'<h2>Exemplu, pe datele până la {zi_ro(zi)}</h2><form method="get" action="/manual">'
            f'<input type="hidden" name="c" value="{_e(t.cheie)}"><label>Emisiunea '
            f'{camp_propuneri(simbol, simboluri, "emisiuni-manual")}</label></form>']
    if celule is None:
        return "".join(rez_) + f'<p class="nota">{_e(simbol)} nu are rând în tabel pe {zi_ro(zi)}.</p>'
    cap = "".join(f'<th{" class=ales" if a else ""}>{_e(c)}</th>' for c, a in zip(coloane, ales))
    rand_ = "".join(f'<td{" class=ales" if a else ""}>{_e(c)}</td>' for c, a in zip(celule, ales))
    rez_.append(f'<div class="exemplu"><table><thead><tr>{cap}</tr></thead><tbody><tr>{rand_}'
                f'</tr></tbody></table></div>{LA_COLOANA_JS}')
    r = next((r for r in rez if r.simbol == simbol), None)
    if t.sectiune and r is not None:
        rez_.append(f'<p>Calculul, din <a href="{legatura(simbol, r.zi)}">raportul pe {_e(simbol)}</a>:</p>'
                    + html_linii(manual.sectiune(raport.text(r), t.sectiune)))
    return "".join(rez_)


# Exemplul din Manual e un rând întreg de tabel, mai lat decât foaia (1.248–2.097 px în 980): cutia se derulează singură
# până la coloana termenului, la mijloc (B28: coloana căutată putea fi chiar cea ascunsă).
LA_COLOANA_JS = ("<script>document.querySelectorAll('div.exemplu').forEach(d => { const c = d.querySelector('th.ales');"
                 " if (c) d.scrollLeft = c.offsetLeft - (d.clientWidth - c.offsetWidth) / 2; });</script>")


def exemplu_portofoliu(t, simbol: str) -> str:
    """Rândul unei poziții din „Portofoliu”, cu coloana termenului marcată; fără poziții, trimiterea spre pagină."""
    try:
        p = portofoliu.calculeaza(portofoliu.incarca_complet())
        randuri = [r for r in randuri_portofoliu(p, p.tinta) if r[3] is not None]
    except (ValueError, OSError, KeyError):
        randuri = []
    rez_ = ["<h2>Exemplu, pe portofoliul tău</h2>"]
    if not randuri:
        return "".join(rez_) + ('<p class="nota">Nicio poziție cu calcul în portofoliu: coloana se vede pe pagina '
                                '<a href="/portofoliu">Portofoliu</a>.</p>')
    simboluri = [x.simbol for x, *_ in randuri]
    simbol = simbol if simbol in simboluri else simboluri[0]
    text_ = next(tx for x, tx, *_ in randuri if x.simbol == simbol)
    optiuni = "".join(f'<option value="{_e(s)}"{" selected" if s == simbol else ""}>{_e(s)}</option>' for s in simboluri)
    rez_.append(f'<form method="get" action="/manual"><input type="hidden" name="c" value="{_e(t.cheie)}"><label>Poziția '
                f'<select name="simbol" onchange="this.form.submit()">{optiuni}</select></label></form>')
    ales = [manual.cheie_portofoliu(c) == t.cheie for c in PORTOFOLIU_COLOANE]
    cap = "".join(f'<th{" class=ales" if a else ""}>{_e(c.split(": ", 1)[-1])}</th>' for c, a in zip(PORTOFOLIU_COLOANE, ales))
    rand_ = "".join(f'<td{" class=ales" if a else ""}>{_e(c)}</td>' for c, a in zip(text_, ales))
    rez_.append(f'<div class="exemplu"><table><thead><tr>{cap}</tr></thead><tbody><tr>{rand_}'
                f'</tr></tbody></table></div>{LA_COLOANA_JS}')
    return "".join(rez_)


def calcul_manual(t, simbol: str, p, rr: list) -> str:
    """Calculul termenului pe cifrele autorului (`prima_pagina.pas_cu_pas`): la o coloană, pe titlul ales (implicit
    TGN); la o casetă de sus, pe tot contul."""
    if any(c == t.cheie for _, c in CASETE_PP):
        linii = prima_pagina.pas_cu_pas_sus(t.cheie, p, rr, prima_pagina.rezumat(p, rr))
        return ('<h2>Pe cifrele tale, pe tot contul</h2><div class="formula calcul">'
                + "<br>".join(_e(x) for x in linii) + "</div>")
    simboluri = [r.simbol for r in rr]
    simbol = simbol if simbol in simboluri else ("TGN" if "TGN" in simboluri else simboluri[0])
    r = next(x for x in rr if x.simbol == simbol)
    optiuni = "".join(f'<option value="{_e(s)}"{" selected" if s == simbol else ""}>{_e(s)}</option>' for s in simboluri)
    alege = (f'<form class="alege" method="get" action="/manual"><input type="hidden" name="c" value="{_e(t.cheie)}">'
             f'<label>Titlul <select name="simbol" onchange="this.form.submit()">{optiuni}</select></label></form>')
    linii = prima_pagina.pas_cu_pas(t.cheie, r)
    return (f'<h2>Pe cifrele tale, la {_e(simbol)}</h2>{alege}<div class="formula calcul">'
            + "<br>".join(_e(x).replace("  ", "&nbsp;&nbsp;") for x in linii) + "</div>")


def exemplu_forecast(t, simbol: str, azi: date | None = None, componenta: dict | None = None) -> str:
    """Exemplul lui F5 sau F6 (`manual.TERMENI`, tabelul „forecast”), socotit pe loc pe firma aleasă (implicit TLV):
    F5, în primul grup din `GRUPURI_FORECAST` care o are, ca pe „Forecast”; F6, între cele 33, ca pe fișă. Fiecare
    cifră, cu socoteala ei; nimic nu se scrie."""
    from mymoneylab import istoria_firmei, model_f6
    azi = azi or date.today()
    n_ = loc_grup._n
    de = lambda n: f'{raport._n(n, 0)} {"de " if n % 100 >= 20 or (n and n % 100 == 0) else ""}'   # „30 de firme”
    if t.cheie == "f_f5_fond":
        return exemplu_f5_fond(t, simbol, azi, componenta)
    univ = istoria_firmei.universul()
    simbol = simbol if simbol in univ else ("TLV" if "TLV" in univ else univ[0])
    optiuni = "".join(f'<option value="{_e(s)}"{" selected" if s == simbol else ""}>{_e(s)}</option>' for s in univ)
    rez = [f'<h2>Exemplu, pe {_e(simbol)}, azi ({zi_ro(azi)})</h2><form method="get" action="/manual">'
           f'<input type="hidden" name="c" value="{_e(t.cheie)}"><label>Firma <select name="simbol" '
           f'onchange="this.form.submit()">{optiuni}</select></label></form>']
    if t.cheie == "f_f6":
        m = model_f6.citeste()
        l6 = model_f6.loc_pe_univers(simbol, azi) if m else None
        if l6 is None:
            return "".join(rez) + (f'<p class="nota">{_e(simbol)} nu are azi toate cele patru cifre F6 (profitul și '
                                   'averea din anul publicat, prețul de acum un an).</p>')
        loc, din, nota, ll = l6
        brute = model_f6.pe_univers(azi)[simbol][2]
        w = [m["interceptul"]] + [m["ponderi"][k] for k in model_f6.INTRARI]
        linii = [f"Cele patru cifre ale lui {simbol}, azi: " + " · ".join(
                     f"{k} {n_(x * 100, 1)}%" for k, x in zip(model_f6.INTRARI, brute)),
                 f"Locul fiecăreia între cele {de(din)}firme care le au pe toate (0, cea mai slabă; 1, cea mai bună): "
                 + " · ".join(f"{k} {n_(x)}" for k, x in zip(model_f6.INTRARI, ll)),
                 f"Nota = {n_(w[0], 3)} + " + " + ".join(f"{n_(a, 3)} × {n_(x)}" for a, x in zip(w[1:], ll))
                 + f" = {n_(nota, 3)}",
                 f"Locul {loc} din {din} (1 = nota cea mai mare). Nota poate merge de la {n_(w[0], 3)} (ultima la "
                 f"toate patru) la {n_(sum(w), 3)} (prima la toate patru).",
                 f"Greutățile: date/piata/bvb/model-f6.json, socotite o singură dată pe {zi_ro(date.fromisoformat(m['scris']))}"
                 f", din {de(m['randuri'])}rânduri (sfârșiturile de lună {m['prima_luna'][:7]} – {m['ultima_luna'][:7]}, "
                 f"{de(len(m['firme']))}firme), și înghețate."]
        return ("".join(rez) + '<div class="formula calcul">' + "<br>".join(_e(x) for x in linii) + "</div>"
                + f'<p class="nota">Același rând, pe <a href="/actiuni?simbol={quote(simbol)}">fișa {_e(simbol)}</a>, '
                'în „Forecasturile pe titlu”. În grup (pe „Forecast”), locul se socotește numai între firmele grupului '
                'care se pot vinde, deci poate fi altul. E/P și B/P vin aici din ultimul an publicat, cifrele '
                'companiei singure, ca la învățare; F5 ia P/E și P/BV la zi, din linia firmei, deci pot ieși altfel.</p>')
    ind = (componenta if componenta is not None else _componenta_indici()).get("indici", {})
    # fondurile, numai pe BET-FI, cu F5-fond (autorul, 4.12.2026); F5 al firmelor nu le cuprinde
    g = next((g for g in GRUPURI_FORECAST if g != GRUP_FOND and simbol in fara_fonduri(g, ind.get(g, []))[0]), None)
    if g is None:
        if simbol in ind.get(GRUP_FOND, []):
            return "".join(rez) + (f'<p class="nota">{_e(simbol)} e fond: locul lui e numai pe {GRUP_FOND}, după '
                                   'P/VUAN (F5-fond, cu exemplul lui în Manual), nu la F5.</p>')
        return "".join(rez) + f'<p class="nota">{_e(simbol)} nu e în {", ".join(GRUPURI_FORECAST)}: F5 nu are grup.</p>'
    ss = fara_fonduri(g, ind[g])[0]
    capt = captive(linii_indici(ss))
    cc = cifre_grup(ss)
    if simbol in capt:
        return "".join(rez) + f'<p class="nota">În {_e(g)}, {_e(simbol)} e {_e(capt[simbol])}: fără loc la F5.</p>'
    gg = [s for s in ss if s in cc and s not in capt]
    ll = loc_grup.calculeaza({s: cc[s] for s in gg})
    f5 = ll["F5"].get(simbol)
    if f5 is None or f5.loc is None:
        return "".join(rez) + (f'<p class="nota">În {_e(g)}, {_e(simbol)} nu intră în F5: '
                               f'{_e(f5.cum if f5 else "fără cifre")}.</p>')
    a, b = ll["F1"].get(simbol), ll["istorie"].get(simbol)
    linii = [f"Grupul: {g}, {de(len(gg))}firme care se pot vinde (cele greu de vândut, {len(capt)}, nu intră).",
             f"F1, cât de ieftină față de celelalte: {a.cum}",
             f"Față de istoria ei: {b.cum if b is not None else 'fără cifre'}",
             f"F5: {f5.cum}",
             f"Locul {f5.loc} din {f5.din} care au cifrele (1 = nota cea mai mare), treimea {loc_grup.TREIMI[f5.treime]}."]
    return ("".join(rez) + '<div class="formula calcul">' + "<br>".join(_e(x) for x in linii) + "</div>"
            + f'<p class="nota">Tot grupul, în ordinea lui F5: <a href="/forecasturi#pe-grupuri">„Forecast”, „Pe grupuri”</a>.</p>')


def exemplu_f5_fond(t, simbol: str, azi: date, componenta: dict | None = None) -> str:
    """Exemplul lui F5-fond, pe fondul ales din BET-FI (implicit FP), ca pe pagina BET-FI: fiecare cifră, cu socoteala
    ei; nimic nu se scrie."""
    ind = (componenta if componenta is not None else _componenta_indici()).get("indici", {})
    ss = list(ind.get(GRUP_FOND, []))
    if not ss:
        return f'<h2>Exemplu</h2><p class="nota">Componența {GRUP_FOND} nu e citită.</p>'
    simbol = simbol if simbol in ss else ("FP" if "FP" in ss else ss[0])
    optiuni = "".join(f'<option value="{_e(s)}"{" selected" if s == simbol else ""}>{_e(s)}</option>' for s in ss)
    rez = [f'<h2>Exemplu, pe {_e(simbol)}, azi ({zi_ro(azi)})</h2><form method="get" action="/manual">'
           f'<input type="hidden" name="c" value="{_e(t.cheie)}"><label>Fondul <select name="simbol" '
           f'onchange="this.form.submit()">{optiuni}</select></label></form>']
    capt = captive(linii_indici(ss))
    if simbol in capt:
        return "".join(rez) + f'<p class="nota">{_e(simbol)} e {_e(capt[simbol])}: fără loc la F5-fond.</p>'
    cc = cifre_grup(ss)
    ll = loc_grup.fond({s: cc[s] for s in ss if s in cc and s not in capt})
    f5 = ll["F5-fond"].get(simbol)
    if f5 is None or f5.loc is None:
        return "".join(rez) + (f'<p class="nota">{_e(simbol)} nu intră în F5-fond: '
                               f'{_e(f5.cum if f5 else "fără cifre")}.</p>')
    a, b = ll["grup"].get(simbol), ll["istorie"].get(simbol)
    linii = [f"Grupul: {GRUP_FOND}, {f5.din} fonduri care se pot vinde (cele greu de vândut, {len(capt)}, nu intră).",
             f"Față de celelalte fonduri: {a.cum}",
             f"Față de istoria lui: {b.cum if b is not None else 'fără cifre'}",
             f"F5-fond: {f5.cum}",
             f"Locul {f5.loc} din {f5.din} (1 = cel mai ieftin la un loc), treimea {loc_grup.TREIMI[f5.treime]}."]
    return ("".join(rez) + '<div class="formula calcul">' + "<br>".join(_e(x) for x in linii) + "</div>"
            + f'<p class="nota">Toate cinci, în ordinea lui F5-fond: <a href="/actiuni?indice={GRUP_FOND}">'
            f'pagina {GRUP_FOND}</a>, sub tabelul fondurilor. {_e(VERDICT_FOND)}</p>')


def exemplu_v2(t, simbol: str) -> str:
    """Exemplul unui termen de pe fișa acțiunii sau de pe prima pagină: fișa în text a unei acțiuni ținute (implicit
    TGN, acțiunea primei etape), respectiv tabelul primei pagini, pe datele de acum, cu coloana termenului marcată."""
    d, p, eroare = portofoliul_autorului()
    if t.tabel == "acasa":
        if p is None or not p.pozitii:
            return ('<h2>Exemplu</h2><p class="nota">Fără portofoliu citit aici' + (f": {_e(eroare)}" if eroare else "")
                    + f'; tabelul se vede pe <a href="{POZITII}">Portofoliu</a>.</p>')
        rr = prima_pagina.randuri(d, p)
        calc = calcul_manual(t, simbol, p, rr)
        tabel = tabel_pp(rr)
        for i in (k for k, (_, c) in enumerate(COLOANE_PP) if c == t.cheie):   # MIN și MAX 52S: amândouă
            tabel = re.sub(r"(<tr>(?:<t[hd][^>]*>.*?</t[hd]>){%d})<t([hd])" % i, r'\1<t\2 data-ales="1"', tabel)
        if 'data-ales="1"' in tabel:
            tabel = tabel.replace('<th data-ales="1"', '<th class="ales"').replace('<td data-ales="1" class="',
                                                                               '<td class="ales ')
            tabel = tabel.replace('<td data-ales="1"', '<td class="ales"')
        return (calc + '<h2>Pe tot portofoliul</h2><div class="exemplu">' + tabel
                + f'<p class="nota">Cu ținta de pornire; pe <a href="{POZITII}">Portofoliu</a> o schimbi tu.</p></div>')
    lista = emisiuni.incarca()
    tinute = [x.simbol for x in (p.pozitii if p else ()) if fel_pozitie(x.simbol, lista) == ACTIUNI_]
    simbol = simbol if simbol in tinute else ("TGN" if "TGN" in tinute or not tinute else tinute[0])
    f = fisa_actiune.construieste(simbol, d)
    optiuni = "".join(f'<option value="{_e(s)}"{" selected" if s == simbol else ""}>{_e(s)}</option>' for s in tinute)
    alege = (f'<form method="get" action="/manual"><input type="hidden" name="c" value="{_e(t.cheie)}"><label>Acțiunea '
             f'<select name="simbol" onchange="this.form.submit()">{optiuni}</select></label></form>' if tinute else "")
    return (f'<h2>Exemplu, pe {_e(simbol)}</h2>{alege}<pre class="exemplu">{_e(chr(10).join(fisa_actiune.text(f)))}'
            f'</pre><p class="nota">Pe larg, cu fiecare calcul: <a href="/actiuni?simbol={quote(simbol)}">fișa '
            f'{_e(simbol)}</a>.</p>')


# --- Rapoartele ca fișier: Excel sau PDF, din `export.py` ---

FORMATE = {"xlsx": ("Excel", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
           "pdf": ("PDF", "application/pdf")}


def legaturi_fisier(ce: str, zi: date | None, dreapta: str = "", extra: str = "", formate=tuple(FORMATE)) -> str:
    m = (f"&zi={zi}" if zi else "") + extra
    return ('<div class="fisier">Ca fișier: ' + "".join(
        f'<a class="buton contur" href="/rapoarte/fisier?ce={quote(ce)}{m}&format={f}">{FORMATE[f][0]}</a>'
        for f in formate) + (f'<span class="dreapta">{dreapta}</span>' if dreapta else "") + "</div>")


def de_tiparit(titlu: str, corp: str) -> str:
    """Pagina fără bara de sus, pentru PDF; legăturile duc la pagina locală."""
    return (f'<!doctype html><html lang="ro"><head><meta charset="utf-8"><base href="http://127.0.0.1:{PORT}/">'
            f'<title>{_e(titlu)} — {TITLU}</title><style>{CSS}{export.TIPAR}</style></head><body><main>{corp}'
            f'</main></body></html>')


def raspuns_rapoarte(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/rapoarte”: alegerea raportului, a zilei și a formatului."""
    try:
        zi, rez = rapoarte_zilei()
    except ValueError as ex:
        return 400, pagina("Rapoartele", f'<p class="eroare">Raportul nu se poate face: {_e(ex)}.</p>')
    optiuni = "".join(f'<option value="{_e(v)}">{_e(t)}</option>' for v, t in
                      ((TOATE, "toate emisiunile"), *((r.simbol, r.simbol) for r in rez)))
    formate = "".join(f'<option value="{f}">{n}</option>' for f, (n, _) in FORMATE.items())
    return 200, pagina("Rapoartele", '<form class="calc linie" method="get" action="/rapoarte/fisier">'
                                     f'<label>Raportul<select name="ce">{optiuni}</select></label>'
                                     f'<label>pe datele până la{camp_zi("zi", zi)}</label>'
                                     f'<label>Formatul<select name="format">{formate}</select></label>'
                                     '<button>Descarcă</button></form>', zi, [r.simbol for r in rez])


def fisierul(interogare: str) -> tuple:
    """(cod HTTP, conținutul, tipul, numele fișierului sau None) pentru „/rapoarte/fisier?ce=…&zi=…&format=…”;
    la eroare, o pagină HTML, fără nume."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    ce = q.get("ce", TOATE)
    ce = ce.lower() if ce.lower() in (TOATE, PORTOFOLIU, PRIMA, COMPANIE, CAPITOL, ANALIZA, FORECAST, PONDERI, ISTORIC,
                                      INDICE) else ce.upper()
    fmt = q.get("format", "xlsx").lower()
    eroare = lambda cod, text: (cod, pagina("Rapoartele", f'<p class="eroare">{_e(text)}.</p>'), None, None)
    if fmt not in FORMATE:
        return eroare(400, f"Formatul „{fmt}” nu există: xlsx sau pdf")
    try:
        if ce == COMPANIE:
            if fmt != "pdf":
                return eroare(400, "Pagina companiei se exportă numai ca PDF")
            simbol = q.get("simbol", "").upper()
            d, p, _ = portofoliul_autorului()
            f = fisa_actiune.construieste(simbol, d)
            c = grafic_tehnic.din_interogare(cu_sablon({**q, "simbol": simbol}))
            zi, titlu, foaie = date.today(), simbol, None
            corp = html_fisa(f, c, prima_pagina.capul(f, d), tipar=True, tinta=_numar(q.get("tinta")), d=d,
                             valoare_cont=valoarea_contului(d, p), p=p)
        elif ce == CAPITOL:
            if fmt != "pdf":
                return eroare(400, "Capitolul se exportă numai ca PDF")
            c = manual.CAPITOLE.get(q.get("capitol", ""))
            if c is None:
                return eroare(404, f"Capitolul „{q.get('capitol', '')}” nu e în manual")
            zi, titlu, foaie, corp = date.today(), f"Manual-{c.cheie}", None, html_capitol(c, tipar=True)
        elif ce == ANALIZA:
            from mymoneylab import pagina_analize as pa
            if fmt != "pdf":
                return eroare(400, "Analizele se exportă numai ca PDF")
            a = q.get("analiza", "")
            if a not in dict(pa.ANALIZE):
                return eroare(404, f"Analiza „{a}” nu există")
            zi, titlu, foaie, corp = date.today(), f"Analiza-{a}", None, corp_analize(a, tipar=True)
        elif ce == FORECAST:
            if fmt != "pdf":
                return eroare(400, "Pagina „Forecast” se exportă numai ca PDF")
            zi, titlu, foaie, corp = date.today(), "Forecast", None, corp_forecast(tipar=True)
        elif ce == INDICE:
            if fmt != "pdf":
                return eroare(400, "Tabelul firmelor se exportă numai ca PDF")
            i = q.get("indice", "")
            indice = next((x for x, _ in INDICI_ACTIUNI if x.upper() == i.upper()), None)
            if i and indice is None:
                return eroare(404, f"Indicele „{i}” nu e pe pagină: BET, BET-XT, BET-FI, BET-NG")
            zi, foaie = date.today(), None
            titlu, corp = "Actiuni" + (f"-{indice}" if indice else ""), tiparit_indice(indice)
        elif ce == PONDERI:
            if fmt != "pdf":
                return eroare(400, "Ponderile se exportă numai ca PDF")
            d, p, motiv = portofoliul_autorului()
            if p is None:
                raise ValueError(motiv or "portofoliul nu se citește aici (probă fără contul autorului)")
            zi, titlu, foaie = p.acum or date.today(), "Ponderi", None
            corp = (f'<h1>{_e(TITLU)} — ponderile contului</h1><p class="nota">{_e(citit_pp(p))}</p>'
                    + (html_ponderi(p, tipar=True, fictiv=portofoliul_fictiv()) or '<p class="nota">Nu ții acțiuni acum.</p>'))
        elif ce == PRIMA:
            d, p, motiv = portofoliul_autorului()
            if p is None:
                raise ValueError(motiv or "portofoliul nu se citește aici (probă fără contul autorului)")
            toate, tinte = tinte_din(q)
            rr = prima_pagina.randuri(d, p, tinte, toate)
            z, zi, titlu = prima_pagina.rezumat(p, rr), p.acum or date.today(), "Pozițiile"
            foaie, corp = foaie_pp(p, rr, z), tiparit_pp(p, rr, z)
        elif ce == ISTORIC:
            i, copiat = istoricul_contului()
            zi, titlu = date.today(), "Istoric"
            foaie = foaie_istoric(i, copiat)
            corp = f"<h1>{_e(TITLU)} — istoricul contului</h1>" + html_istoric(i, copiat)
        elif ce == PORTOFOLIU:
            tinta = _numar(q.get("tinta")) or portofoliu.TINTA
            p = portofoliu.calculeaza(portofoliu.incarca_complet(), tinta)
            zi, titlu = p.acum or date.today(), "Portofoliu"
            foaie, corp = foaie_portofoliu(p, tinta), tiparit_portofoliu(p, tinta)
        else:
            zi, rez = rapoarte_zilei(_zi(q.get("zi")))
            if ce == TOATE:
                foaie, titlu, corp = export.toate(zi, rez), "Toate emisiunile", html_toate(zi, rez)
            else:
                r = next((r for r in rez if r.simbol == ce), None)
                if r is None:
                    return eroare(404, f"{ce}: fără istoric pe REGT până la {zi_ro(zi)}, sau nu e o emisiune din 2025 în lei")
                foaie, titlu, corp = export.emisiune(r), f"Raportul pe {ce}", html_emisiune(r)
    except ValueError as ex:
        return eroare(400, f"Raportul nu se poate face: {ex}")
    nume = f"{TITLU}-{ce}-{zi}.{fmt}"
    if ce == PRIMA:                  # numele cerut de autor (16.11.2026): „Portofoliu-data, ora”; „:” nu intră în nume
        nume = f"Portofoliu-{datetime.now():%d.%m.%Y_%H.%M}.{fmt}"   # 16.11.2026_14.35
    if ce in (COMPANIE, CAPITOL, ANALIZA, FORECAST, PONDERI, INDICE):    # ca la portofoliu: simbolul (sau „Manual-macro”), data_ora
        nume = f"{titlu}-{datetime.now():%d.%m.%Y_%H.%M}.pdf"
    if ce == ISTORIC:
        nume = f"{titlu}-{datetime.now():%d.%m.%Y_%H.%M}.{fmt}"
    if fmt == "xlsx":
        return 200, export.xlsx(*foaie), FORMATE[fmt][1], nume
    b = browserul() if os.name == "nt" else None
    if b is None:
        return eroare(400, "PDF-ul îl tipărește Chrome sau Edge, și niciunul nu e instalat")
    return 200, export.pdf(de_tiparit(titlu, corp), b), FORMATE[fmt][1], nume


CAMPURI_CALCULATOR = (("simbol", "Emisiunea (fără ea, profilul)"), ("profil", "Profilul"),
                      ("cantitate", "Cantitatea"), ("pret", "Prețul de cumpărare"), ("zi", "Ziua cumpărării"),
                      ("vanzare", "Prețul de vânzare"), ("zi_vanzare", "Ziua vânzării"),
                      ("dobanda", "Dobânda pe titlu la cumpărare"), ("dobanda_vanzare", "… la vânzare"),
                      ("curs", "Cursul lei/euro"), ("tinta", "Ținta, % din cumpărare"))
# Sub câmpurile care pot rămâne goale: ce face fiecare, și când nu se folosește.
INDICII = {"vanzare": "opțional: dă vânzarea și profitul",
           "zi_vanzare": "gol: ca la cumpărare; sau la scadență",
           "dobanda": "numai fără emisiune", "dobanda_vanzare": "numai fără emisiune; gol: ca la cumpărare",
           "curs": "numai cu fix în euro; gol: cursul BNR", "tinta": "în procente: 3 = 3%, 0,3 = 0,30%; opțional"}
# În ziua vânzării (cererea autorului): titlul ținut până la scadență, din butonul de sub calendar sau tastat.
LA_SCADENTA = ("la scadență", "la scadenta")


def _numar(text: str | None):
    """„98,20”, „98.20” sau „1.234,56” (punct la mii, cum îl scrie pagina); gol: None."""
    if not text:
        return None
    text = text.replace(" ", "")
    if "," in text:
        text = text.replace(".", "")
    try:
        x = Decimal(text.replace(",", "."))
    except InvalidOperation:
        x = None
    if x is None or not x.is_finite():
        raise ValueError(f"„{text}” nu e un număr")
    return x


def _zi(text: str | None):
    if not text:
        return None
    return citeste_zi(text)


def card_calculator(c) -> str:
    """Cifrele principale, din `calculator.pe_scurt`, într-un card lângă formular."""
    rand = "".join(f'<dt{" class=sub" if e[:1].islower() else ""}>{_e(e)}</dt><dd>{_e(v)}</dd>'
                   for e, v in calculator.pe_scurt(c))
    return f'<div class="card"><b>Pe scurt</b><dl>{rand}</dl></div>'


def detinute() -> dict:
    """{simbolul: {"cantitate", "pret", "zi"}} pentru emisiunile din portofoliu (API-ul brokerului, altfel lipitura),
    cu ziua și prețul net ale cumpărării; gol când portofoliul nu se poate citi."""
    try:
        d = portofoliu.incarca_complet()
    except (OSError, ValueError, KeyError):
        return {}
    cump = d.get("cumparari", {})
    return {h["symbol"]: {"cantitate": int(h["quantity"]), **cump[h["symbol"]]}
            for h in d.get("holdings", []) if h.get("type") != "CASH" and h["symbol"] in cump}


def din_portofoliu(q: dict, tale: dict, acum: datetime | None = None) -> str:
    """Cererea autorului (proba fără agent, 8.11.2026): „nu știu la ce preț am cumpărat și în ce dată; dacă dețin
    titlul, câmpurile trebuie completate automat”. La o emisiune deținută, cu prețul de cumpărare gol, completează în
    `q` prețul net și, numai unde sunt goale, cantitatea, ziua cumpărării și ziua vânzării (ședința de acum); ce a
    scris omul rămâne (B47). Întoarce nota cu ce a luat din portofoliu, pe nume, sau gol."""
    t = tale.get(q.get("simbol", ""))
    if not t or q.get("pret"):
        return ""
    zi = zi_ro(date.fromisoformat(t["zi"]))
    q["pret"] = raport._n(Decimal(t["pret"]), 4)
    luate = [f"prețul net {q['pret']} (cumpărat în {zi})"]
    if not q.get("cantitate"):
        q["cantitate"] = str(t["cantitate"])
        luate.append(f"cantitatea, {cu_de(t['cantitate'], 'titluri', 'titlu')}")
    if not q.get("zi"):
        q["zi"] = zi
        luate.append(f"ziua cumpărării, {zi}")
    if not q.get("zi_vanzare"):
        q["zi_vanzare"] = zi_ro(portofoliu.ziua_vanzarii(acum or datetime.now(), zile_bursa.incarca()))
        luate.append(f"vânzarea, în ședința din {q['zi_vanzare']}")
    pastrate = [] if q["zi"] == zi else [f"ziua cumpărării ta, {q['zi']}, rămâne"]
    return (f"Completat din portofoliul tău (Brokerul, {cu_de(t['cantitate'], 'titluri', 'titlu')} {q['simbol']}): {'; '.join(luate)}"
            + (f". {pastrate[0][0].upper() + pastrate[0][1:]}" if pastrate else "")
            + ". Poți schimba oricare câmp și apeși „Calculează”.")


def forma_calculator(q: dict, simboluri, profiluri, card: str = "", tale: dict | None = None) -> str:
    def camp(nume, eticheta):
        v = q.get(nume, calculator.DIN_2025 if nume == "profil" else "")
        if nume == "simbol":
            tale_ = tale or {}
            return camp_emisiune(eticheta, v, [(x, f"deții {tale_[x]['cantitate']}" if x in tale_ else x)
                                               for x in simboluri], "emisiuni-calc")
        if nume == "profil":
            opt = "".join(f'<option value="{_e(k)}"{" selected" if k == v else ""}>{_e(p.nume)}</option>'
                          for k, p in profiluri.items())
            return f'<label>{_e(eticheta)}<select name="profil">{opt}</select></label>'
        indiciu = f'<span class="indiciu">{_e(INDICII[nume])}</span>' if nume in INDICII else ""
        if nume.startswith("zi"):
            return f'<label>{_e(eticheta)}{camp_zi(nume, v)}{indiciu}</label>'
        return f'<label>{_e(eticheta)}<input type="text" name="{nume}" value="{_e(v)}" size="10">{indiciu}</label>'
    return (f'<form class="calc{" cu-card" if card else ""}" method="get" action="/calculator">'
            + "".join(camp(*c) for c in CAMPURI_CALCULATOR) + f'<button>Calculează</button>{card}</form>')


def raspuns_calculator(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/calculator?…”: formularul și, când are cantitatea și prețul, calculul."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    if q.get("simbol"):
        q["simbol"] = q["simbol"].upper()
    for k in ("pret", "vanzare", "dobanda", "dobanda_vanzare", "curs", "tinta"):   # „98.3595” din legătura raportului
        if q.get(k) and "," not in q[k]:                                          # se arată „98,3595” (B26)
            q[k] = q[k].replace(".", ",")
    lista, profiluri, tale = emisiuni.incarca(), costuri.incarca_profiluri(), detinute()
    completat = din_portofoliu(q, tale)
    nota = f'<p class="ok">{_e(completat)}</p>' if completat else ""
    fara = curba.cupon_majorat(emisiuni.din_2025(lista))     # seriile „+1 p.”, scoase (autorul, 18.11.2026)
    corp = forma_calculator(q, sorted(s for s in lista if s not in fara), profiluri, tale=tale) + nota
    ales = q.get("simbol") or TOATE    # bara de sus arată emisiunea paginii, nu „toate” (B51)
    if not q.get("cantitate") and not q.get("pret"):
        return 200, pagina("Calculatorul", corp, ales=ales)
    try:
        cantitate = q.get("cantitate", "")
        if not cantitate.isdigit():
            raise ValueError(f"cantitatea „{cantitate}” nu e un număr întreg de titluri")
        simbol = q.get("simbol") or None
        la_scadenta = q.get("zi_vanzare", "").lower() in LA_SCADENTA
        c = calculator.calculeaza(int(cantitate), _numar(q.get("pret")), _numar(q.get("vanzare")), simbol=simbol,
                                  profil=None if simbol else q.get("profil"), zi=_zi(q.get("zi")),
                                  zi_vanzare=None if la_scadenta else _zi(q.get("zi_vanzare")),
                                  dobanda_=_numar(q.get("dobanda")), dobanda_vanzare=_numar(q.get("dobanda_vanzare")),
                                  curs=_numar(q.get("curs")), tinta=_numar(q.get("tinta")), la_scadenta=la_scadenta,
                                  lista=lista)
    except ValueError as ex:
        return 400, pagina("Calculatorul", corp + f'<p class="eroare">Calculul nu se poate face: {_e(ex)}.</p>',
                           ales=ales)
    corp = forma_calculator(q, sorted(lista), profiluri, card_calculator(c), tale) + nota
    linii = calculator.text(c)
    jurnal = jurnal_in_fundal(artefacte.CALCUL, q, artefacte.intrari_calcul(c), "\n".join(linii),
                              artefacte.acoperire_calcul(c))
    return 200, pagina("Calculatorul", corp + html_linii(linii) + jurnal, ales=ales)


GAZDE = ("127.0.0.1", "localhost")


def de_aici(antete, port: int, schimba: bool) -> str:
    """Gol când cererea vine de la pagina însăși; altfel, motivul refuzului (B17, auditul din 11.11.2026). `Host`
    trebuie să fie adresa serverului, la toate cererile: o pagină străină care își mută numele pe 127.0.0.1 (DNS
    rebinding) trimite numele ei. La cererile care schimbă date, `Origin` (browserul îl trimite la orice POST) trebuie
    să fie tot pagina, iar `Sec-Fetch-Site`, când există, nu „cross-site”: un formular de pe alt site ar rescrie
    altfel portofoliul. Un client local fără browser (testele, `urllib`) nu trimite `Origin`, și trece."""
    gazda = antete.get("Host", "")
    if gazda not in {f"{g}:{port}" for g in GAZDE}:
        return f"adresa cerută („{gazda}”) nu e a paginii"
    if schimba:
        origine = antete.get("Origin")
        if origine is not None and origine not in {f"http://{g}:{port}" for g in GAZDE}:
            return f"cererea vine de pe altă pagină („{origine}”)"
        if antete.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
            return "cererea vine de pe alt site"
    return ""


def get_schimba(cale: str, interogare: str) -> bool:
    """Legăturile simple (GET) care schimbă date (B66, auditul v2, 12.12.2026): o conectare la contul brokerului
    (`/pozitii?api=acum`, `/istoric`), seriile macro aduse din nou (`/forecasturi?actualizeaza=acum`), ținta T3
    rescrisă (`?t3=…&luni=…`). Primesc verificarea de la `de_aici(schimba=True)`, ca un `<img src=…>` de pe alt site să
    nu le poată chema; din pagină și din bara browserului merg ca înainte."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    return ((cale == POZITII and q.get("api") == "acum") or cale == "/istoric"
            or (cale == "/forecasturi" and q.get("actualizeaza") == "acum") or bool(q.get("t3") and q.get("luni")))


# --- v2: pagina „Acasă”, „Acțiuni” cu fișa acțiunii, „ETF-uri” (cererea autorului, 12.11.2026; pasul 3 al planului v2)

ACTIUNI_, ETF_, FIDELIS_ = "Acțiuni", "ETF-uri", "Fidelis"


def fel_pozitie(simbol: str, lista) -> str:
    """Modulul unei poziții: Fidelis (în lista emisiunilor), ETF (simbolul se termină în „ETF”), altfel acțiune."""
    if simbol in lista or univers.FIDELIS.match(simbol):
        return FIDELIS_
    return ETF_ if simbol.upper().endswith("ETF") else ACTIUNI_


def citeste_bvb() -> str:
    """Indicatorii de pe bvb.ro, citiți din nou (`indicatori_bvb.descarca`); „” sau eroarea, spusă pe pagină. Fără
    citire, rămân cei de data trecută."""
    try:
        indicatori_bvb.descarca()
    except (OSError, ValueError) as ex:
        return f"indicatorii bvb.ro nu s-au citit ({ex}); rămân cei de data trecută"
    try:                                 # calendarul financiar al acțiunilor ținute: când apar rezultatele noi
        _, p, _ = portofoliul_autorului()
        lista = emisiuni.incarca()
        simboluri = {x.simbol for x in (p.pozitii if p else ()) if prima_pagina.fel(x.simbol, lista) == prima_pagina.ACTIUNE}
        if simboluri:
            rezultate_la_zi.citeste_calendare(simboluri)
        return ""
    except (OSError, ValueError) as ex:
        return f"calendarul financiar bvb.ro nu s-a citit ({ex}); rămâne cel de data trecută"


def portofoliul_autorului(recitire: bool = True) -> tuple:
    """(portofoliul ca dict, Portofoliu calculat, eroarea) pentru paginile v2; în teste (`CASTIG_LA_PORNIRE` oprit), gol:
    portofoliul autorului nu se citește. `recitire`: pornește citirea contului, dacă ultima e veche."""
    if not CASTIG_LA_PORNIRE:
        return {}, None, ""
    if recitire:
        porneste_api()
    try:
        d = portofoliu.incarca_complet()
        return d, portofoliu.calculeaza(d), ""
    except (ValueError, OSError, KeyError) as ex:
        return {}, None, str(ex)


# --- Prima pagină (cererea autorului din 15.11.2026, macheta validată): calculele în `prima_pagina`, aici HTML-ul ---

COLOANE_PP = (("SIMBOL", "pp_simbol"), ("CANT.", "pp_cant"), ("PREȚ ACHIZIȚIE", "pp_pret_ach"),
              ("TOTAL ACHIZIȚIE", "pp_total"),
              # AZI (%) înainte de LAST BID, nu lângă P/L NET (%), care încurca; BREAK-EVEN după el, ca bid-ul și pragul
              # să stea alături (autorul, 25.11.2026)
              ("AZI (%)", "pp_azi"), ("LAST BID", "pp_bid"), ("BREAK-EVEN", "pp_be"),
              ("MIN 52S", "pp_min_max"), ("MAX 52S", "pp_min_max"),
              ("VALOARE NETĂ", "pp_valoare"), ("P/L NET", "pp_pl"),
              ("P/L NET (%)", "pp_pl_pc"),
              ("ZILE DEȚINUTE", "pp_zile"), ("P/E", "pp_pe"), ("P/E FWD", "pp_pe_fwd"),
              ("P/BV", "pp_pbv"),
              ("D/E", "pp_de"), ("DY (%)", "pp_dy"), ("ȚINTĂ (%)", "pp_tinta"),
              ("CÂȘTIG ȚINTĂ", "pp_castig_tinta"), ("PREȚ VÂNZARE", "pp_pret_tinta"))   # câștigul în lei (17.11.2026)
INGUSTE_PP = {"pp_pe", "pp_pe_fwd", "pp_pbv", "pp_de", "pp_dy", "pp_azi", "pp_zile"}   # cifre scurte: loc pentru CÂȘTIG ȚINTĂ (autorul)
CASETE_PP = (("CASH", "pp_cash"), ("CASH BLOCAT", "pp_blocat"), ("INVESTIT", "pp_investit"),
             ("VALOARE NETĂ", "pp_valoare_neta"), ("DEPUNERI", "pp_depuneri"), ("RETRAGERI", "pp_retrageri"),
             ("P/L CONT", "pp_pl_total"))
FORMULAR_TINTE = "tinte"
_CHEI_PP = [k for _, k in COLOANE_PP]
GOALE_TOTAL = _CHEI_PP.index("pp_castig_tinta") - _CHEI_PP.index("pp_pl_pc") - 1   # rândul TOTAL, între ele


def _f(x, z: int = 2, semn: bool = False) -> str:
    return "—" if x is None else raport._n(x, z, semn)


def _f_mare(x) -> str:
    """Un multiplu, cu două zecimale; de la 1.000 în sus, fără (1.12.2026: P/E −4.440,73 trecea de celula lui pe BET-XT,
    cu coloanele fondurilor alături)."""
    return _f(x, 0 if x is not None and abs(x) >= 1000 else 2)


def _semn(x) -> str:
    return "" if x is None or not x else " plus" if x > 0 else " minus"


def cap_manual(titlu: str, cheie: str, stanga: bool = False, atribute: str = "") -> str:
    """Capul de coloană: un clic deschide termenul din manual (cererea autorului, 15.11.2026); la mouse, formula.
    `atribute`: ale filtrului (`data-col`, `data-ordine`, pentru `FILTRU_JS`)."""
    t = manual.TERMENI[cheie]
    return (f'<th{" class=st" if stanga else ""}{atribute}><a href="/manual?c={cheie}" title="{_e(manual.formula(t) or t.pe_scurt)}">'
            f'{_e(titlu)}</a></th>')


def _simbol_pp(r) -> str:
    """Acțiunea duce la pagina companiei (fișa, cu analiza fundamentală în ea; autorul, 16.11.2026)."""
    spre = {prima_pagina.ACTIUNE: f"/actiuni?simbol={quote(r.simbol)}", prima_pagina.ETF: "/etf",
            prima_pagina.FIDELIS: f"/fidelis?simbol={quote(r.simbol)}"}[r.fel]
    nume = r.nume or ("titlu de stat Fidelis" if r.fel == prima_pagina.FIDELIS else r.simbol)
    # în filtrul ▾, simbolul și felul („Acțiuni”, „ETF-uri”, „Fidelis”): un clic alege un fel întreg (24.11.2026)
    fel_ = {prima_pagina.ACTIUNE: ACTIUNI_, prima_pagina.ETF: ETF_, prima_pagina.FIDELIS: FIDELIS_}[r.fel]
    return (f'<td class="st" data-f="{_e(r.simbol)}|{_e(fel_)}"><a href="{spre}" title="{_e(nume)}">{_e(r.simbol)}</a>'
            "</td>")


def _bid_pp(r) -> str:
    if r.bid is None:
        return f'<td title="{_e(r.bid_sursa)}">—</td>'
    if r.bid_cant is None:
        return f'<td class="fara-bid" title="fără bid în piață: {_e(r.bid_sursa)}">{_f(r.bid, 4)}*</td>'
    if r.bid_partial:
        return (f'<td title="bid-ul cere {raport._n(r.bid_cant, 0)} din {raport._n(r.cantitate, 0)}">'
                f'{_f(r.bid, 4)}‹</td>')
    return f'<td title="cantitatea la bid: {raport._n(r.bid_cant, 0)}">{_f(r.bid, 4)}</td>'


def _extreme_pp(r) -> str:
    """MIN 52S și MAX 52S, pe coloane separate, ca rândurile să aibă aceeași înălțime (autorul, 16.11.2026: „b”, și pe
    pagină, și în PDF); la mouse, ziua fiecăruia."""
    e = r.extreme
    if e is None:
        return "<td>—</td><td>—</td>"
    aj = "; preț ajustat" if e.ajustate else ""
    return (f'<td title="minim pe {e.zi_minim:%d.%m.%Y}{aj}">{_f(e.minim, 4)}</td>'
            f'<td title="maxim pe {e.zi_maxim:%d.%m.%Y}{aj}">{_f(e.maxim, 4)}</td>')


def _indicator_pp(valoare, din: str, zi_raport) -> str:
    """P/E sau P/BV: o singură cifră (decizia autorului, 16.11.2026); la mouse, de unde vine."""
    if din == prima_pagina.DIN_RAPORT:
        return f'<td title="din raportul la {zi_raport:%d.%m.%Y}, partea acționarilor companiei-mamă">{_f(valoare)}</td>'
    if din == prima_pagina.DIN_BVB:
        return f'<td title="de pe bvb.ro">{_f(valoare)}</td>'
    return f"<td>{_f(valoare)}</td>"


def _anticipat_pp(r) -> str:
    """P/E FWD: la mouse, anul bugetului și marcajul exercițiului (propunerea validată, 15.11.2026)."""
    if r.pe_fwd is None:
        return "<td>—</td>" if r.fel == prima_pagina.FIDELIS else '<td title="fără buget aprobat pe anul în curs">—</td>'
    return (f'<td title="pe bugetul {r.an_fwd} al companiei; exercițiu, netestat">{_f(r.pe_fwd)}</td>')


def _pret_tinta_pp(r) -> str:
    """PREȚ VÂNZARE, cu semnalul țintei (cererea autorului, 17.11.2026): „✓” când bid-ul o atinge pentru toată
    cantitatea, „✓‹” când o atinge numai pentru o parte."""
    if r.tinta_atinsa == prima_pagina.ATINSA:
        return (f'<td class="atinsa" title="ținta atinsă: LAST BID {_f(r.bid, 4)} ≥ {_f(r.pret_tinta, 4)}, pentru '
                f'toate cele {raport._n(r.cantitate, 0)}">{_f(r.pret_tinta, 4)} ✓</td>')
    if r.tinta_atinsa == prima_pagina.ATINSA_PARTIAL:
        return (f'<td class="atinsa-partial" title="prețul ajunge (LAST BID {_f(r.bid, 4)} ≥ {_f(r.pret_tinta, 4)}), '
                f'dar bid-ul cere numai {raport._n(r.bid_cant, 0)} din {raport._n(r.cantitate, 0)}">'
                f"{_f(r.pret_tinta, 4)} ✓‹</td>")
    return f"<td>{_f(r.pret_tinta, 4)}</td>"


def _pret_ach_pp(r) -> str:
    """PREȚ ACHIZIȚIE; la Fidelis, netul fără dobândă, iar la mouse cel cu dobânda și comisionul (datoria 35)."""
    if r.fel != prima_pagina.FIDELIS or r.pret_net is None:
        return f"<td>{_f(r.pret_achizitie, 4)}</td>"
    return (f'<td title="fără dobânda strânsă și fără comision; cu ele, {_f(r.pret_achizitie, 4)} lei pe titlu '
            f'(TOTAL ACHIZIȚIE / cantitate)">{_f(r.pret_afisat, 4)}</td>')


def _azi_pp(r) -> str:
    """AZI (%), colorat ca P/L; gri când cifra nu e din ședința de azi (la mouse, ziua și cele două prețuri)."""
    v = r.azi
    if v is None:
        return '<td title="fără ultimul preț sau fără o închidere dinainte">—</td>'
    vechi = r.zi_calcul is not None and v.zi != r.zi_calcul
    cls = " ".join(x for x in (_semn(v.pc).strip(), "vechi" if vechi else "") if x)
    titlu = (f"{_f(v.pret, 4)} pe {v.zi:%d.%m.%Y} față de închiderea {_f(v.ref, 4)} din {v.zi_ref:%d.%m.%Y}"
             + ("; nu e ședința de azi" if vechi else ""))
    zi = f'<span class="zi-azi">{v.zi:%d.%m}</span>' if vechi else ""   # ziua ședinței, când nu e azi (datoria 35)
    return (f'<td{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} data-f="{_f(v.pc, 2, True)}" title="{_e(titlu)}">'
            f"{_f(v.pc, 2, True)}{zi}</td>")


def _be_pp(r) -> str:
    """BREAK-EVEN verde când LAST BID îl atinge sau trece, roșu când e sub el (autorul, 24.11.2026)."""
    if r.peste_break_even is None:
        return f"<td>{_f(r.break_even, 4)}</td>"
    if r.peste_break_even:
        return (f'<td class="plus" title="LAST BID {_f(r.bid, 4)} ≥ break-even: vânzarea acum nu e pe pierdere">'
                f"{_f(r.break_even, 4)}</td>")
    return (f'<td class="minus" title="LAST BID {_f(r.bid, 4)} sub break-even: {_e(_sub_be_fidelis(r))}">'
            f"{_f(r.break_even, 4)}</td>")


def _sub_be_fidelis(r) -> str:
    """Ce înseamnă bid-ul sub break-even. La Fidelis, break-even-ul e numai din preț (deciziile închise (private), 2.11.2026), iar
    P/L NET are și dobânda strânsă: vânzarea poate fi pe câștig cu prețul sub prag (autorul, 7.12.2026: „de ce pe 2709
    am profit, deși nu ating nici măcar break-even-ul?”). Se spun amândouă, cu cifrele rândului."""
    calcul = (r.det or {}).get("calcul") if r.fel == prima_pagina.FIDELIS else None
    if calcul is None or r.bid is None:
        return "vânzarea acum e pe pierdere"
    rz = calcul(r.bid).variante[0].rezultat
    net = r.pl if r.pl is not None else rz.net        # P/L NET din coloană, ca cele trei cifre să se adune la ban
    dobanda = Decimal(rz.dobanda).quantize(Decimal("0.01"))
    return (f"din preț, vânzarea acum e pe pierdere ({_f(net - dobanda, 2, True)} lei, după comisioane); dobânda "
            f"strânsă cât ai ținut titlul aduce {_f(dobanda, 2, True)} lei, deci P/L NET = {_f(net, 2, True)} lei"
            + (" (câștig)" if net > 0 else ""))


def _zile_text(r) -> str:
    z = r.zile_loturi
    if not z:
        return "—"
    return raport._n(z[0], 0) if z[0] == z[-1] else f"{raport._n(z[0], 0)}–{raport._n(z[-1], 0)}"


def _zile_pp(r) -> str:
    """ZILE DEȚINUTE: verde când toate loturile au cel puțin un an (cota mică la impozit); la mouse, fiecare lot."""
    if not r.zile_loturi:
        return '<td title="ziua cumpărării nu se știe">—</td>'
    loturi = "; ".join(f"{raport._n(q, 0)} din {z:%d.%m.%Y}" for z, q in sorted(r.cumparari))
    if r.fel == prima_pagina.FIDELIS:
        return f'<td title="{_e(loturi)}; fără impozit pe câștig">{_zile_text(r)}</td>'
    cota = {True: "toate loturile peste un an: impozit 3%", False: "sub un an: impozit 6%",
            None: "o parte peste un an (3%), o parte sub (6%)"}[r.peste_an]
    cls = ' class="plus"' if r.peste_an else ""
    return f'<td{cls} title="{_e(loturi)}; {cota}">{_zile_text(r)}</td>'


def semnal_pp(rr: list) -> str:
    """Deasupra tabelului, pozițiile cu ținta atinsă: ce nu trebuie căutat cu ochii pe rânduri."""
    def unul(r) -> str:
        cat = (f"pentru toate cele {raport._n(r.cantitate, 0)}" if r.tinta_atinsa == prima_pagina.ATINSA else
               f"dar bid-ul cere numai {raport._n(r.bid_cant, 0)} din {raport._n(r.cantitate, 0)}")
        return (f"<li><b>{_e(r.simbol)}</b>: LAST BID {_f(r.bid, 4)} ≥ PREȚ VÂNZARE {_f(r.pret_tinta, 4)}, {cat}; "
                f"câștig net {_f(r.castig_tinta, 2, True)} lei sau mai mult</li>")
    atinse = [r for r in rr if r.tinta_atinsa]
    if not atinse:
        return ""
    return ('<div class="semnal-tinta"><b>Ținta atinsă</b> (la bid-ul citit acum)<ul>' + "".join(unul(r) for r in atinse)
            + "</ul></div>")


def rand_pp(r) -> str:
    lipsa = f' title="{_e(r.lipsa)}"' if r.lipsa else ""
    camp = (f'<td class="in"><input form="{FORMULAR_TINTE}" name="t_{_e(r.simbol)}" value="{raport._n(r.tinta, 2)}" '
            f'inputmode="decimal" autocomplete="off" aria-label="ținta la {_e(r.simbol)}, %" onchange="this.form.submit()" '
            'onkeydown="if (event.key === &quot;Enter&quot;) { event.preventDefault(); this.form.submit(); }"></td>')
    return (('<tr class="atinsa">' if r.tinta_atinsa == prima_pagina.ATINSA else "<tr>") + _simbol_pp(r)
            + f"<td>{raport._n(r.cantitate, 0)}</td>" + _pret_ach_pp(r) +
            f"<td>{_f(r.total)}</td>" + _azi_pp(r) + _bid_pp(r) + _be_pp(r) + _extreme_pp(r) + f"<td{lipsa}>{_f(r.valoare)}</td>"
            f'<td class="{_semn(r.pl).strip()}">{_f(r.pl, 2, True)}</td>'
            f'<td class="{_semn(r.pl).strip()}">{_f(r.pl_pc, 2, True)}</td>'
            + _zile_pp(r) + _indicator_pp(r.pe, r.pe_din, r.zi_raport) + _anticipat_pp(r) +
            _indicator_pp(r.pbv, r.pbv_din, r.zi_raport) + f"<td>{_f(r.de)}</td>"
            f"<td>{_f(r.dy)}</td>" + camp + f'<td class="{_semn(r.castig_tinta).strip()}">'
            f"{_f(r.castig_tinta, 2, True)}</td>" + _pret_tinta_pp(r) + "</tr>")


# Filtrul și ordonarea pe „Portofoliu” (autorul, 24.11.2026: „butonul de filtrare așa cum am pus la BET-NG”): ▾ pe
# simbol (și felul), ⇅ pe coloanele cu cifre comparabile între poziții; nu pe prețuri și nu pe ținta din căsuță.
ORDONATE_PP = {"pp_total", "pp_valoare", "pp_pl", "pp_pl_pc", "pp_azi", "pp_zile", "pp_pe", "pp_pe_fwd", "pp_pbv",
               "pp_de", "pp_dy", "pp_castig_tinta"}


def _filtru_pp(i: int, cheie: str) -> str:
    return f' data-col="{i}"' if cheie == "pp_simbol" else f' data-ordine="{i}"' if cheie in ORDONATE_PP else ""


def tabel_pp(rr: list, total: bool = True, filtre: bool = False) -> str:
    """Tabelul primei pagini: un rând pe poziție, fără rânduri de categorii; jos, totalul. `filtre`: ▾ și ⇅ pe capul
    coloanelor (pe pagină; nu în PDF și nici în exemplul din Manual), cu totalul în <tfoot>, ca să nu se filtreze și
    să nu se mute la ordonare."""
    cap = "".join(cap_manual(t, k, i == 0, _filtru_pp(i, k) if filtre else "") for i, (t, k) in enumerate(COLOANE_PP))
    corp = "".join(rand_pp(r) for r in rr)
    jos = ""
    if total and rr:
        ach = sum((r.total for r in rr if r.total is not None), Decimal(0))
        val = None if any(r.valoare is None for r in rr) else sum((r.valoare for r in rr), Decimal(0))
        pl = None if val is None else val - ach
        castig = None if any(r.castig_tinta is None for r in rr) else sum((r.castig_tinta for r in rr), Decimal(0))
        corp += (f'<tr class="total"><td class="st">TOTAL</td><td></td><td></td><td>{_f(ach)}</td><td></td><td></td><td></td><td></td><td></td>'
                 f'<td>{_f(val)}</td><td class="{_semn(pl).strip()}">{_f(pl, 2, True)}</td>'
                 f'<td class="{_semn(pl).strip()}">{_f(None if pl is None or not ach else pl / ach * 100, 2, True)}</td>'
                 f'<td colspan="{GOALE_TOTAL}"></td><td class="{_semn(castig).strip()}" title="Σ câștigul net la țintă, pe toate '
                 f'rândurile">{_f(castig, 2, True)}</td><td></td></tr>')
        if filtre:
            corp, jos = corp[:corp.index('<tr class="total">')], f"<tfoot>{corp[corp.index('<tr class=' + chr(34) + 'total'):]}</tfoot>"
    coloane = "".join('<col class="c-ingust">' if k in INGUSTE_PP else "<col>" for _, k in COLOANE_PP[2:])
    cls = 'pp filtrabil" data-unitate="poziții' if filtre else "pp"
    return (f'<table class="{cls}"><colgroup><col class="c-simbol"><col class="c-cant">{coloane}</colgroup>'
            f'<thead><tr>{cap}</tr></thead><tbody>{corp}</tbody>{jos}</table>')


def valori_pp(p, z) -> dict:
    """Cheia casetei → (valoarea, completarea), aceleași pe pagină și în fișier."""
    dep = depuneri_pe_scurt(p)
    ret = retrageri_pe_scurt(p)
    # P/L CONT: procentul din depuneri, în paranteza sumei, pe același rând (autorul, 18.11.2026)
    pl = (f"{raport._n(z.pl, 2, True)} lei ({raport._n(z.pl_pc, 2, True)}%)" if z.pl is not None else "—")
    # completările, câte un rând scurt sub cifră, ca banda să fie mai joasă (autorul, 18.11.2026)
    valori = {"pp_cash": (f"{raport._n(z.cash, 2)} lei", "liber pentru ordine noi"),
              "pp_blocat": (f"{raport._n(z.blocat, 2)} lei", "ordine deschise + nedecontate"),
              "pp_investit": (f"{raport._n(z.investit, 2)} lei", "totalul achizițiilor"),
              "pp_valoare_neta": (f"{raport._n(z.valoare, 2)} lei" if z.valoare is not None else "—",
                                  "cash + tot vândut la bid, net" if z.valoare is not None else z.motiv),
              "pp_depuneri": (f"{dep[0]} {dep[1]}".strip(), dep[2]),
              "pp_retrageri": (f"{ret[0]} {ret[1]}".strip(), ret[2]),
              "pp_pl_total": (pl, _compunerea_pp(z) if z.pl is not None else z.motiv)}
    return valori


def _compunerea_pp(z) -> str:
    """Sub P/L CONT: cele două părți, ca să se lege la vedere cu totalul tabelului (propunerea validată, 16.11.2026),
    pe un rând; procentul a urcat în paranteza sumei (autorul, 18.11.2026)."""
    if z.pl_deschise is None:
        return "procentul, din depuneri"
    lipit = lambda x: x.replace(" ", " ")   # rândul se rupe numai la „·”, nu în mijlocul unei părți
    return (lipit(f"deschise {raport._n(z.pl_deschise, 2, True)}") + " · "
            + lipit(f"încheiate {raport._n(z.pl_incheiate, 2, True)}"))


def casete_pp(p, z, tipar: bool = False) -> str:
    """Banda de sus a primei pagini: șapte casete egale; DEPUNERI și RETRAGERI deschid lista lor. `tipar`: în PDF,
    părțile lui P/L CONT („deschise”, „încheiate”) stau pe rânduri separate, ca să rămână în casetă (autorul, 16.11.2026)."""
    valori = valori_pp(p, z)
    casete = []
    for titlu, cheie in CASETE_PP:
        v, c = valori[cheie]
        culoare = _culoare(z.pl) if cheie == "pp_pl_total" else ""
        linii = [x for x in (c or "").split(chr(10)) if x]
        if tipar:
            linii = [y for x in linii for y in x.split(" · ")]
        # P/L CONT: procentul, în paranteza sumei, colorat ca ea, cu litera mai mică (autorul, 16 și 18.11.2026)
        suma, _, procent = v.partition(" (")
        cifra = _e(suma) + (f' <span class="pc">({_e(procent)}</span>' if procent else "")
        interior = (f'<span class="et">{_e(titlu)}</span><b{culoare}>{cifra}</b>'
                    + "".join(f"<span class=c>{_e(x)}</span>" for x in linii))
        # la mouse, explicația casetei ei, nu paragraful întregii benzi, același pe toate 7 (autorul, 18.11.2026)
        formula_ = f' title="{_e(manual.TERMENI[cheie].pe_scurt)}"'
        lista_ = {"pp_depuneri": "lista-depuneri", "pp_retrageri": "lista-retrageri"}.get(cheie)
        # în PDF, fără buton: tiparul ascunde butoanele (fabd8c9), și cu ele dispăreau DEPUNERI și RETRAGERI (18.11.2026)
        if lista_ and not tipar:
            casete.append(f'<button type="button" class="caseta clic" popovertarget="{lista_}"{formula_}>{interior}'
                          '</button>')
        else:
            casete.append(f'<div class="caseta"{formula_}>{interior}</div>')
    return f'<div class="casete">{"".join(casete)}</div>'


def celule_pp(r) -> list:
    """Textul celulelor unui rând, pe coloanele `COLOANE_PP`, pentru fișier (Excel, PDF): ce se vede pe pagină."""
    if r.bid is None:
        bid = "—"
    else:
        bid = _f(r.bid, 4) + ("*" if r.bid_cant is None else "‹" if r.bid_partial else "")
    e = r.extreme
    mm = ["—", "—"] if e is None else [_f(e.minim, 4), _f(e.maxim, 4)]
    azi = _f(None, 2, True) if r.azi is None else _f(r.azi.pc, 2, True) + (
        f" ({r.azi.zi:%d.%m})" if r.zi_calcul is not None and r.azi.zi != r.zi_calcul else "")
    return [r.simbol, raport._n(r.cantitate, 0), _f(r.pret_afisat, 4), _f(r.total), azi, bid, _f(r.break_even, 4), *mm, _f(r.valoare),
            _f(r.pl, 2, True), _f(r.pl_pc, 2, True), _zile_text(r), _f(r.pe), _f(r.pe_fwd),
            _f(r.pbv), _f(r.de), _f(r.dy), raport._n(r.tinta, 2), _f(r.castig_tinta, 2, True), _f(r.pret_tinta, 4)]


def foaie_pp(p, rr: list, z) -> tuple:
    """(numele foii, rândurile) pentru Excel: casetele de sus, tabelul cu totalul, formulele."""
    valori = valori_pp(p, z)
    # casetele, una pe rând (eticheta, cifra, explicația), nu pe coloanele tabelului: acolo îi lățeau coloanele și
    # P/L CONT ieșea text (autorul, 18.11.2026: „nu arată bine în Excel”); procentul trece în explicație
    inainte = []
    for t, k in CASETE_PP:
        v, c = valori[k]
        suma, _, procent = v.partition(" (")
        c = c.replace(chr(10), "; ")
        if procent:
            c = f"{procent.rstrip(')')} din depuneri · {c}"
        inainte.append([t, suma, c])
    randuri = [celule_pp(r) for r in rr]
    ach = sum((r.total for r in rr if r.total is not None), Decimal(0))
    val = None if any(r.valoare is None for r in rr) else sum((r.valoare for r in rr), Decimal(0))
    castig = None if any(r.castig_tinta is None for r in rr) else sum((r.castig_tinta for r in rr), Decimal(0))
    total = ["TOTAL", "", "", _f(ach), "", "", "", "", "", _f(val), _f(None if val is None else val - ach, 2, True)]
    total += [""] * ([k for _, k in COLOANE_PP].index("pp_castig_tinta") - len(total)) + [_f(castig, 2, True)]
    randuri.append(total)
    titlu = f"{TITLU} — pozițiile" + (f", {citit_pp(p)}" if p.copiat else "")
    return export.tabele(PRIMA, titlu, [("", [t for t, _ in COLOANE_PP], randuri)], prima_pagina.LEGENDA, inainte)


def fara_casute(h: str) -> str:
    """Căsuțele țintei, înlocuite cu valoarea lor: pe hârtie nu se scrie în ele."""
    return re.sub(r'<td class="in"><input[^>]*value="([^"]*)"[^>]*></td>', r"<td>\1</td>", h)


def tiparit_pp(p, rr: list, z) -> str:
    """Corpul PDF-ului: casetele, tabelul (ținta ca text, nu căsuță), nota citirii și formulele, fără butoane."""
    tabel = fara_casute(tabel_pp(rr))
    return (f'<h1>{_e(TITLU)} — pozițiile</h1><div class="card banda sus pp acasa">{casete_pp(p, z, True)}</div>{tabel}'
            f'<p class="nota">{_e(citit_pp(p))}</p><ul class="legenda">'
            + "".join(f"<li>{_e(x)}</li>" for x in prima_pagina.LEGENDA) + "</ul>")


def tinte_din(q: dict) -> tuple:
    """(ținta pe toate rândurile sau None, {simbol: ținta rândului}) din interogare; o cifră greșită: ValueError."""
    toate = _numar(q.get("tinta"))
    tinte = {k[2:]: v for k, x in q.items() if k.startswith("t_") and (v := _numar(x)) is not None}
    return toate, tinte


def html_prima_pagina(p, rr: list, z, toate=None, citit: str = "") -> str:
    """Corpul primei pagini: casetele, butoanele, ținta pe toate rândurile, tabelul, formulele."""
    tt = ([("tinta", raport._n(toate, 2))] if toate is not None else []) + [
        (f"t_{r.simbol}", raport._n(r.tinta, 2)) for r in rr if toate is None or r.tinta != toate]
    pastra = "".join(f"&{quote(k)}={quote(v)}" for k, v in tt)
    fisiere = "".join(f'<a class="buton" href="/rapoarte/fisier?ce={PRIMA}&format={f}{pastra}" title="tabelul de mai '
                      f'jos, cu țintele de acum, ca fișier {n}">{n}</a>' for f, (n, _) in FORMATE.items())
    sus = (f'<form class="tinta-sus" method="get" action="{POZITII}"><label>ȚINTĂ (%) pe toate rândurile '
           f'<input name="tinta" value="{_e(raport._n(toate, 2)) if toate is not None else ""}" size="6" '
           'inputmode="decimal" autocomplete="off" placeholder="ex. 5"></label><button>Aplică</button></form>')
    actiuni = (f'<div class="bara-pp"><a class="buton" href="{POZITII}?api=acum" title="citește din nou contul brokerului">'
               f'Actualizează API</a>{sus}<span class="dreapta">{fisiere}<a class="buton" href="/istoric" title="ce ai '
               'cumpărat, plătit, vândut și încasat">Istoricul meu</a></span></div>')
    tinte = (f'<form id="{FORMULAR_TINTE}" method="get" action="{POZITII}">'
             + (f'<input type="hidden" name="tinta" value="{_e(raport._n(toate, 2))}">' if toate is not None else "")
             + '</form>')
    legenda = ('<details class="formule"><summary>Formulele (pe înțeles, în <a href="/manual#acasa">Manual</a>; un '
               'clic pe capul unei coloane deschide explicația ei)</summary><ul class="legenda">'
               + "".join(f"<li>{_e(x)}</li>" for x in prima_pagina.LEGENDA) + "</ul></details>")
    return (f'<div class="card banda sus pp acasa">{casete_pp(p, z)}</div>{liste_portofoliu(p)}{actiuni}{tinte}'
            + semnal_pp(rr) + f'<div class="pp-cutie">{tabel_pp(rr, filtre=True)}</div>'
            + '<p class="filtru-stare nota"></p>' + FILTRU_JS
            + (f'<p class="nota">{_e(citit)}</p>' if citit else "") + legenda)


def citit_pp(p) -> str:
    if p.copiat is None:
        return ""
    return (f"Contul brokerului citit la {zi_ro(p.copiat.date())}, {p.copiat:%H:%M}; bid-ul, la aceeași oră; vânzarea "
            f"socotită în ședința din {zi_ro(p.zi_vanzare)}.")


def spre_manual(h: str, tabel: str) -> str:
    """Titlurile de pe fișă sau de pe „Acasă” („<th>titlu</th>”, „<dt>titlu</dt>”) cu legătura spre termenul lor din
    manual, ca la tabelele Fidelis."""
    for t in manual.TERMENI.values():
        if t.tabel == tabel:
            for e in ("th", "dt"):
                h = h.replace(f"<{e}>{_e(t.titlu)}</{e}>",
                              f'<{e}><a href="/manual?c={t.cheie}" title="ce înseamnă">{_e(t.titlu)}</a></{e}>')
    return h


def raspuns_acasa(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/”, prima pagină: casetele contului, ținta pe toate rândurile și tabelul cu toate
    pozițiile (`prima_pagina`). `?api=acum` citește din nou contul; `?tinta=` pune ținta pe toate rândurile,
    `?t_SIMBOL=` pe un rând. Legăturile vechi „/?simbol=…” merg la raportul Fidelis, ca înainte."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    if q.keys() & {"simbol", "zi", "moment"}:
        return raspuns(interogare)
    eroare_api = ""
    if q.get("api") == "acum" and CASTIG_LA_PORNIRE:
        if api_ruleaza():
            _api["fir"].join()
        eroare_api = portofoliu.la_zi(fortat=True)
        if e := citeste_bvb():
            eroare_api = "; ".join(x for x in (eroare_api, e) if x)
    d, p, eroare = portofoliul_autorului()
    citeste = api_ruleaza()
    corp = []
    if eroare_api:
        corp.append(f'<p class="eroare">{_e(eroare_api)}; se arată ultima citire.</p>')
    if eroare:
        corp.append(f'<p class="eroare">Portofoliul nu se poate calcula: {_e(eroare)}.</p>')
    try:
        toate, tinte = tinte_din(q)
    except ValueError as ex:
        corp.append(f'<p class="eroare">Ținta: {_e(ex)}; se folosesc cele de pornire.</p>')
        toate, tinte = None, {}
    if p is not None and (p.pozitii or p.cash):
        if citeste:
            corp.append('<p class="nota">Contul brokerului se citește din nou acum; pagina se reîncarcă singură.</p>')
        rr = prima_pagina.randuri(d, p, tinte, toate)
        if noi := rezultate_la_zi.necitite(date.today(), rezultate_la_zi.incarca()):
            corp.append('<p class="nota">Rezultate noi anunțate în calendarul bvb.ro, netranscrise încă (P/E-ul la zi '
                        'le așteaptă): ' + _e("; ".join(f"{s} — {ce}, {z:%d.%m.%Y}" for s, z, ce in noi)) + '.</p>')
        corp.append(html_prima_pagina(p, rr, prima_pagina.rezumat(p, rr), toate, citit_pp(p)))
    elif p is None and not eroare:
        corp.append('<p class="nota">Portofoliul nu se citește aici (probă fără contul autorului).</p>')
    return 200, pagina("Portofoliu", "\n".join(corp), activ=POZITII, tema="neon",
                       cap='<meta http-equiv="refresh" content="5">' if citeste else "")


# Prima pagină (autorul, 24.11.2026): „trebuie să fie despre altceva, iar portofoliul trebuie să aibă pagina lui”; ce
# va fi pe ea se hotărăște pe măsură ce crește aplicația. Deocamdată, intrările în secțiuni; imaginea, după autor.
def raspuns_prima(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/”: scena cu proiecțiile și lumânările (`pagina_start`), fără bară. O legătură veche cu
    parametrii portofoliului (`api`, `tinta`, `t_…`) sau ai raportului Fidelis (`simbol`, `zi`, `moment`) merge unde
    mergea."""
    q = parse_qs(interogare)
    if q.keys() & {"simbol", "zi", "moment", "api", "tinta"} or any(k.startswith("t_") for k in q):
        return raspuns_acasa(interogare)
    # prima deschidere după pornirea aplicației citește contul din nou, oricât de nouă ar fi citirea (autorul,
    # 8.12.2026: „în continuare nu se actualizează suma pe pagina de start”: o repornire la mai puțin de
    # `portofoliu.VECHIME_API` de ultima citire arăta aceeași sumă); celelalte, numai după `VECHIME_API`
    if _api.pop("prima_deschidere", False):
        porneste_api(fortat=True)
    r = rezultat_start()        # pornește și recitirea contului, dacă ultima are `portofoliu.VECHIME_API`
    return 200, pagina_start.document(r, citeste=api_ruleaza())


def stare_rezultat_start() -> dict:
    """Pentru `/rezultat-start` (autorul, 8.12.2026: „când deschid aplicația îmi arată rezultatul vechi… ar trebui să
    facă o actualizare la pornire”): cât timp contul se citește din nou, {"citeste": true}; apoi cifra nouă, ca HTML,
    pusă de pagină în locul celei vechi, fără reîncărcarea scenei."""
    if api_ruleaza():
        return {"citeste": True}
    # fără o recitire nouă: dacă API-ul n-a răspuns, întrebările paginii nu pornesc citiri la nesfârșit
    return {"citeste": False, "html": pagina_start._rezultat(rezultat_start(recitire=False)), "eroare": _api["eroare"]}


def rezultat_start(recitire: bool = True) -> dict | None:
    """Pentru pagina de start: P/L CONT, din același calcul ca „Portofoliu” (`prima_pagina.rezumat`, cu țintele de
    pornire, care nu-l schimbă), în aceeași formă (`valori_pp`); fără cont sau la o eroare, None (pagina rămâne)."""
    try:
        d, p, eroare = portofoliul_autorului(recitire)
        if eroare or p is None or not (p.pozitii or p.cash):
            return None
        toate, tinte = tinte_din({})
        z = prima_pagina.rezumat(p, prima_pagina.randuri(d, p, tinte, toate))
    except Exception:   # pagina de start nu cade din cauza cifrei
        return None
    if z.pl is None:
        return None
    return {"pl": z.pl, "suma": f"{raport._n(z.pl, 2, True)} lei",
            "procent": f"{raport._n(z.pl_pc, 2, True)}%" if z.pl_pc is not None else "",
            "compunere": _compunerea_pp(z) + ("" if z.pl_deschise is None else " · procentul, din depuneri"),
            "citit": citit_pp(p).split(";")[0], "explicatie": manual.TERMENI["pp_pl_total"].pe_scurt}


def _lei(x, z=2, semn=False) -> str:
    return raport._n(x, z, semn)


def context_grafic(f, d: dict, azi: date | None = None) -> grafic_tehnic.Context:
    """Ce desenează graficul despre titlu și despre tine (`grafic_tehnic.Context`): execuțiile poziției (cu ora, din
    API), prețul mediu = Σ preț × cantitate / cantitate, break-even-ul fișei, ordinele active din cont pe titlu,
    datele ex, rapoartele publicate (anuale și semestriale, după ziua publicării) și cele anunțate în calendarul
    bvb.ro."""
    azi = azi or date.today()
    poz = f.pozitie
    ex = tuple((e.ora or e.zi, e.cantitate, float(e.pret), float(e.suma)) for e in poz.executii) if poz else ()
    cant = sum(x[1] for x in ex)
    ordine = tuple(("vânzare" if o.get("tip") == portofoliu.VANZARE else "cumpărare", int(o["cantitate"]),
                    float(o["pret"])) for o in d.get("ordine", ())
                   if o.get("simbol") == f.simbol and (not o.get("pana_la") or date.fromisoformat(o["pana_la"]) >= azi))
    _, zile_sem = profit_12_luni.incarca()
    rez = sorted([(z, f"raportul semestrului I {a}") for a, z in zile_sem.get(f.simbol, {}).items()]
                 + [(z, f"raportul anual {a}") for a, z in publicare.incarca().get(f.simbol, {}).items()])
    try:
        cal = json.loads(rezultate_la_zi.CALENDAR.read_text(encoding="utf-8"))["calendare"].get(f.simbol, [])
    except (FileNotFoundError, KeyError, ValueError):
        cal = []
    return grafic_tehnic.Context(
        ex, sum(x[2] * x[1] for x in ex) / cant if cant else None, float(poz.break_even) if poz else None, ordine,
        tuple((x.data_ex, float(x.brut)) for x in f.dividende), tuple(rez),
        # adunările (AGA) stau în „Urmează”, nu pe grafic: semnul de acolo e „R”, rezultatele
        tuple((date.fromisoformat(z), ce) for z, ce in cal if date.fromisoformat(z) > azi and not ce.startswith("AGA: ")),
        analiza_tehnica.sectorul(f.simbol), tuple(i for i in indici_bvb.ai_lui(f.simbol) if indici_bvb.zilnic(i)),
        surse_indici(), tuple(s for s in analize.simboluri() if s != f.simbol), desene.pentru_grafic(f.simbol),
        _sabloanele())


def _sabloanele() -> tuple:
    """(numele, interogarea lui, e implicit) pentru meniul „Șabloane” al graficului."""
    s = desene.sabloane()
    return tuple((n, urlencode(k), n == s["implicit"]) for n, k in sorted(s["sabloane"].items()))


def cu_sablon(q: dict) -> dict:
    """Interogarea graficului cu șablonul implicit, când adresa nu spune nimic despre bife (o deschidere simplă a
    paginii companiei); ce scrie adresa are întâietate."""
    if any(k in q for k in desene.CHEI_SABLON):
        return q
    return {**desene.sablon_implicit(), **q}


def posteaza_desene(cale: str, q: dict) -> tuple[int, str]:
    """(cod HTTP, JSON) pentru „/desene” și „/sabloane”, cerute de JavaScript-ul graficului."""
    try:
        if cale == "/desene":
            n = desene.schimba(q.get("simbol", ""), q.get("actiune", ""), q.get("desen", ""), q.get("id", ""))
            return 200, json.dumps({"desene": n})
        s = desene.schimba_sablon(q.get("actiune", ""), q.get("nume", ""), q.get("cerere", ""))
        return 200, json.dumps({"sabloane": len(s["sabloane"]), "implicit": s["implicit"]}, ensure_ascii=False)
    except ValueError as ex:
        return 400, json.dumps({"eroare": str(ex)}, ensure_ascii=False)


def surse_indici() -> str:
    """De unde vin componența indicilor și valorile lor, cu data citirii."""
    c = indici_bvb._incarca(indici_bvb.COMPONENTA)
    z = indici_bvb._incarca(indici_bvb.ZILNIC)
    rez = []
    if c:
        rez.append(f"Componența indicilor: bvb.ro, citită pe {date.fromisoformat(c['citit']):%d.%m.%Y}.")
    if z.get("luni"):
        rez.append(f"Valorile indicilor: buletinele lunare bvb.ro, {z['luni'][0]} … {z['luni'][1]}, citite pe "
                   f"{date.fromisoformat(z['citit']):%d.%m.%Y}.")
    return " ".join(rez)


def html_grafic_actiune(f, c: grafic_tehnic.Cerere, ctx: grafic_tehnic.Context) -> str:
    """Graficul nou al paginii companiei (`grafic_tehnic`), cu stilurile și JavaScript-ul lui, și legenda în cuvinte."""
    return (f'<style>{grafic_tehnic.CSS}{grafic_tehnic.CSS_SVG}</style>' + grafic_tehnic.html(c, ctx, f.nume)
            + '<p class="nota legenda-grafic">Cu mouse-ul pe grafic: crucea, cu cifrele barei în cap. Liniile întrerupte: '
              'verde, prețul tău mediu; roșu, break-even-ul, cu toate costurile; albastru, ordinele tale deschise. '
              'Pe axa timpului: D, data ex a unui dividend (de atunci, cine cumpără nu-l mai primește); R, un raport '
              'publicat; C, cumpărarea ta. Butoanele „Generează” aplică regulile din <a href="/manual?capitol=tehnica">'
              'capitolul „Analiza tehnică”</a>; exercițiu, netestat.</p>'
            + f'<script>{grafic_tehnic.JS}</script>')


def raspuns_grafic(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/grafic”: zona graficului, redesenată la cererea JavaScript-ului (perioada,
    intervalul, scara, apropierea, comparația); un fragment, nu o pagină."""
    q = {k: v[-1] for k, v in parse_qs(interogare).items()}
    try:
        c = grafic_tehnic.din_interogare(q)
        d, _, _ = portofoliul_autorului()
        f = fisa_actiune.construieste(c.simbol, d)
    except ValueError as ex:
        return 400, f'<div class="gt-zona" data-n="0"><p class="gt-gol">{_e(ex)}.</p></div>'
    return 200, grafic_tehnic.deseneaza(c, context_grafic(f, d))


def html_tinta(f, tinta: Decimal, tipar: bool = False) -> str:
    """Calculatorul țintei, ca pe prima pagină: ȚINTĂ (%) din totalul achiziției → PREȚ VÂNZARE (autorul, 16.11.2026)."""
    pret, dorit = prima_pagina.tinta_actiune(f, tinta)
    if pret is None and dorit is None:
        return ""
    camp = (f"<b>{raport._n(tinta, 2)}</b>" if tipar else
            f'<input name="tinta" value="{raport._n(tinta, 2)}" size="6" inputmode="decimal" aria-label="ținta, %">'
            '<button>Aplică</button>')
    forma = "div" if tipar else 'form method="get" action="/actiuni"'
    ascuns = "" if tipar else f'<input type="hidden" name="simbol" value="{_e(f.simbol)}">'
    return (f'<{forma} class="tinta-companie">{ascuns}<label><a href="/manual?c=pp_tinta">ȚINTĂ (%)</a> {camp}</label>'
            f'<span><a href="/manual?c=pp_pret_tinta">PREȚ VÂNZARE</a> <b>{_f(pret, 4)}</b></span>'
            f'<span class="nota">P/L net dorit {_f(dorit, 2, True)} lei, după comisioane și impozit</span>'
            f'</{forma.split()[0]}>')


def html_pozitia(f, tinta: Decimal | None = None, tipar: bool = False, cu_tinta: bool = True) -> str:
    """Poziția pe larg; `cu_tinta=False` (varianta A): ținta stă sus, în „Poziția ta” din sinteză."""
    p = f.pozitie
    if p is None:
        return ('<p class="nota">Nu ții această acțiune' + (f": {_e('; '.join(f.lipsuri))}" if f.lipsuri else "")
                + '.</p>')
    calcul = html_tinta(f, prima_pagina.TINTA_ACTIUNI if tinta is None else tinta, tipar) if cu_tinta else ""
    randuri, la_fel, comparate = [], 0, 0
    for e, rf in zip(p.executii, p.refacute):
        # un singur rând (autorul, 16.11.2026: „e derutant că sunt 2, trebuie să lăsăm doar una”): cursul zilei
        # tranzacției, ca la break-even; celălalt curs se numără în notă, unde dă alt total se spune
        if len(rf) > 1:
            comparate += 1
            la_fel += all(y.ordin.total.quantize(Decimal("0.01")) == rf[0].ordin.total.quantize(Decimal("0.01"))
                          for y in rf[1:])
        for x in rf[:1]:
            o = x.ordin
            randuri.append(
                f'<tr><td class="st">{zi_ro(e.zi)}</td><td>{e.cantitate}</td><td>{_lei(e.pret, 4)}</td>'
                f'<td>{_lei(o.valoare)}</td><td>{_lei(o.comision)}</td>'
                + (f'<td title="a doua execuție a aceluiași ordin: fixul s-a luat la prima">0,00 (același ordin)</td>'
                   if e.continuare else f'<td>{_lei(o.fix)}</td>')
                + f'<td class="st">{_e(calculator.NUME_REGULI[x.regula])}: {_lei(x.curs.valoare, 4)}, '
                f'BNR {zi_ro(x.curs.publicat)}</td><td>{_lei(o.asf)}</td><td>{_lei(o.total)}</td>'
                f'<td>{_lei(e.suma)}</td><td>{_lei(x.diferenta(e), 2, True)}</td></tr>')
    pr = f.profil
    tabel = ('<table><thead><tr><th>ziua</th><th>cantitatea</th><th>prețul</th><th>valoarea</th>'
             f'<th>comisionul {_lei(pr.comision * 100)}%</th><th>fixul {_lei(pr.fix_eur)} euro</th><th>cursul euro</th>'
             f'<th>taxa ASF {_lei(pr.asf_cumparare * 100)}%</th><th>total refăcut</th><th>plătit, din cont</th>'
             f'<th>diferența</th></tr></thead><tbody>{"".join(randuri)}</tbody></table>')
    v = p.vanzare
    vanz = ""
    if v is not None:
        motiv_cota = ("ținute cel puțin un an" if (f.ultimul.zi - p.executii[0].zi).days >= impozit_actiuni.ZILE_AN
                      else "ținute mai puțin de un an")
        vanz = (f'<h3>Dacă vinzi acum, la ultimul preț ({_lei(f.ultimul.pret, 4)} lei, {_e(f.ultimul.sursa)})</h3>'
                f'<dl class="calc"><dt>încasezi</dt><dd>{_lei(v.total)} lei</dd><dd class="f">{p.cantitate} × '
                f'{_lei(f.ultimul.pret, 4)} = {_lei(v.valoare)} − comisionul {_lei(v.comision)} − fixul {_lei(v.fix)}</dd>'
                f'<dt>câștigul</dt><dd>{_lei(p.castig_fiscal, 2, True)} lei</dd><dd class="f">încasezi − plătit '
                f'({_lei(p.platit)})</dd>'
                f'<dt>impozitul</dt><dd>{_lei(p.impozit)} lei</dd><dd class="f">{_lei(p.cota * 100, 0)}% din câștig, '
                f'{motiv_cota}; pe pierdere, zero</dd>'
                f'<dt>rămâne net</dt><dd><b{_culoare(p.net)}>{_lei(p.net, 2, True)} lei</b></dd>'
                f'<dd class="f">câștigul − impozitul</dd></dl>')
    return (f'<dl class="calc"><dt>ții</dt><dd>{p.cantitate} acțiuni</dd><dd class="f">din contul brokerului</dd>'
            f'<dt>ai plătit</dt><dd>{_lei(p.platit)} lei</dd><dd class="f">cu toate costurile cumpărării, din '
            f'execuțiile contului</dd>'
            f'<dt>break-even</dt><dd><b>{_lei(p.break_even, 4)} lei</b></dd><dd class="f">prețul de vânzare la care '
            f'ieși pe zero: (plătit {_lei(p.platit)} + fixul vânzării {_lei(pr.fix_eur)} euro × '
            f'{_lei(p.curs_vanzare.valoare, 4)}) / ({p.cantitate} × (1 − {_lei(pr.comision * 100)}%)), rotunjit în sus '
            f'la 0,0001</dd></dl>' + calcul +
            f'<h3>Costul cumpărării, refăcut și comparat cu contul</h3>{tabel}'
            '<p class="nota">Comisionul fix e în euro; cursul BNR folosit de broker nu e scris în grilă. Rândul '
            'folosește cursul din ziua tranzacției (al zilei dinainte, când BNR n-a publicat încă); pe cursul zilei '
            f'dinainte, totalul iese la fel la ban la {la_fel} din {comparate} cumpărări'
            + ("" if la_fel == comparate else "; la celelalte, diferența e de câțiva bani")
            + '. Diferența 0,00 înseamnă că brokerul a luat exact cât spune grila (Anexa 3A, 1 august 2026). Fixul se ia o dată pe ordin: când un ordin '
            'se execută în bucăți, numai prima bucată îl are (bucățile se leagă de ordin din jurnalul ordinelor).</p>' + vanz)


def _ultimul(x, toate) -> str:
    """Clasa rândului celui mai nou dintr-un tabel pe ani (ultimul, fiindcă anii merg de la vechi la nou)."""
    return ' class="ultimul"' if toate and x is toate[-1] else ""


def html_trimestre(f) -> str:
    """Rezultatele pe ultimele 8 trimestre (propunerea 1 a „cifrelor firmei”): de la cel mai vechi la cel mai nou, ca
    tabelul pe ani (propunerea 8), cel mai nou evidențiat; pierderile cu roșu; sub tabel, de unde vine fiecare."""
    if not getattr(f, "trimestre", ()):
        return html_buget(f)
    tt, baza, nota, *rest = f.trimestre
    if not tt:
        return html_buget(f)
    return html_fata(rest[0] if rest else None, baza) + html_buget(f) + _html_trimestre(tt, baza, nota)


def html_buget(f) -> str:
    """Bugetul anului față de anul trecut și cât s-a făcut din el până acum (propunerea 4 a „cifrelor firmei”,
    `bugete.realizare`): anul trecut la stânga, bugetul, variația, realizatul de la începutul anului, gradul."""
    from mymoneylab import bugete as bg, trimestre as tr
    r = getattr(f, "buget", None)
    if r is None:
        return ""
    if isinstance(r, str):
        return f'<h3>Bugetul anului</h3><p class="nota">{_e(r)}</p>'
    b = r.buget
    per = f"{tr.LUNA[r.luni]} {b.an}" if r.luni else ""

    def cel(v, z=1, unit="", cls="", semn=False):
        c = " ".join(c for c in ("minus" if v is not None and v < 0 else "", cls) if c)
        return f'<td{f" class={chr(34)}{c}{chr(34)}" if c else ""}>{_lei(v, z, semn) + unit if v is not None else "—"}</td>'

    mil = lambda x: x / 10**6 if x is not None else None
    randuri = "".join(
        f'<tr><td class="st">{_e(x.nume)}</td>{cel(mil(x.anul_trecut))}{cel(mil(x.buget), cls="ultimul")}'
        f'{cel(x.variatia, 1, "%", semn=True)}{cel(mil(x.realizat))}{cel(x.grad, 1, "%")}</tr>'
        for x in r.randuri if x.buget is not None)
    leg = lambda s, u: f'<a href="{_e(u)}">{_e(s)}</a>' if u else _e(s)
    note = [f'Bugetul ({_e(r.baza)}), public de pe {zi_ro(b.data)}: {_e(b.sursa)}.']
    v = b.inainte
    if v is not None and v.an == b.an and v.profit_net != b.profit_net:
        note.append(f'Înlocuiește bugetul publicat pe {zi_ro(v.data)}, cu profitul net {_lei(mil(v.profit_net), 1)} mil. lei.')
    ant = "; ".join(f'{_e(x.nume)}: {leg(*x.sursa_anul_trecut)}' for x in r.randuri if x.sursa_anul_trecut)
    if ant:
        note.append(f'Anul {b.an - 1}, pe baza bugetului: {ant}.')
    if r.sursa_realizat:
        note.append(f'Realizatul ({_e(r.baza_fisei)}, ca P/E-ul și tabelele de mai sus), {_e(per)}: {leg(*r.sursa_realizat)}.')
    else:
        note.append(f'Niciun raport pe {b.an} în perioadele fișei: realizatul lipsește.')
    note.append('Variația = (bugetul − anul trecut) / anul trecut; gradul de realizare = realizatul de la începutul '
                'anului / bugetul pe tot anul. Un an nu curge egal pe trimestre (energia face mai mult iarna), deci '
                '75% după 9 luni nu înseamnă „exact pe drum”; firmele de stat își fac bugete prudente.')
    if r.grup_companie:
        g, m, u = r.grup_companie
        note.append(f'<b>Bazele diferă:</b> bugetul e al companiei singure, realizatul al grupului. Cât contează: pe '
                    f'{b.an - 1}, profitul grupului a fost {_lei(mil(g), 1)} mil. lei, al companiei singure '
                    f'{_lei(mil(m), 1)} mil. (<a href="{_e(u)}">formularul MF</a>), '
                    + (f'o diferență de {_lei((g - m) * 100 / m, 1, True)}%.' if m > 0 else 'compania pe pierdere.'))
    vr = r.randuri[0]
    if vr.buget is not None and vr.realizat is None:
        de_ce = []
        if r.baza != r.baza_fisei:
            de_ce.append(f'rândul bugetului e al {"companiei singure" if r.baza == bg.COMPANIA else "grupului"}, '
                         f'iar al fișei, al {"grupului" if r.baza_fisei == bg.GRUPUL else "companiei singure"}')
        if not b.venit_ca_pe_fisa:
            de_ce.append(f'„{_e(vr.nume)}” nu e același rând cu „veniturile” din tabelele fișei'
                         + (' (veniturile totale cuprind și veniturile financiare și alte venituri)'
                            if "totale" in vr.nume else ''))
        note.append('La venituri, gradul nu se socotește: ' + '; '.join(de_ce) + '.')
    if b.profit_alta_baza:
        note.append(f'La profit, gradul nu se socotește: {_e(b.profit_alta_baza)}.')
    if b.profit_net <= 0:
        note.append('Bugetul prevede pierdere: gradul de realizare al profitului n-are sens („—”).')
    elif r.randuri[1].aproape_zero:
        note.append(f'Bugetul de profit e aproape zero (sub {_lei(bg.APROAPE_ZERO * 100, 0)}% din profitul de anul '
                    'trecut): gradul de realizare n-are sens („—”); cifrele bugetului rămân în tabel.')
    cap = (f'<tr><th></th><th>realizat {b.an - 1}</th><th class=ultimul>bugetul {b.an}</th><th>bugetul față de {b.an - 1}</th>'
           f'<th>realizat {_e(per) or "—"}</th><th>gradul de realizare</th></tr>')
    return (f'<h3>Bugetul pe {b.an} și cât s-a făcut din el (mil. lei)</h3>'
            f'<table class="ani buget"><thead>{cap}</thead><tbody>{randuri}</tbody></table>'
            f'<p class="nota">{" ".join(note)}</p>')


def html_fata(x, baza: str) -> str:
    """Perioada de acum față de aceeași perioadă de anul trecut (propunerea 2 a „cifrelor firmei”), din aceleași
    perioade cumulate ca trimestrele: anul trecut la stânga, acum la dreapta, evidențiat (propunerea 8)."""
    if x is None:
        return ""
    from mymoneylab import fundamental_scor as fs, trimestre as tr
    per = f"{x.perioada} {x.an - 1}", f"{x.perioada} {x.an}"
    inf = fs.inflatii()
    an_inf = max(inf) if inf else None

    def cel(v, z=1, unit="", cls="", semn=False, ce=""):
        # culoarea variației, numai la profit și la venituri (pasul 0 al etapei F, 23.11.2026): `tr.culoarea_variatiei`
        sens, regula = tr.culoarea_variatiei(ce, v, inf.get(an_inf)) if ce else (0, "")
        c = " ".join(c for c in ("minus" if v is not None and v < 0 else "", cls, {1: "bine", -1: "rau"}.get(sens, ""))
                     if c)
        t = f' title="{_e(regula)}"' if regula else ""
        return (f'<td{f" class={chr(34)}{c}{chr(34)}" if c else ""}{t}>'
                f'{_lei(v, z, semn) + unit if v is not None else "—"}</td>')

    randuri = []
    for nume, ce in (("veniturile", "venit"), ("EBITDA", "ebitda"), ("marja EBITDA", "m_ebitda"),
                     ("profitul net", "profit"), ("marja netă", "m_profit")):
        if ce.startswith("m_"):
            a, b = tr.marja(x.inainte, ce[2:]), tr.marja(x.acum, ce[2:])
            var = cel(b - a if a is not None and b is not None else None, 1, " p.p.", semn=True)
            randuri.append(f'<tr><td class="st">{nume}</td>{cel(a, 1, "%")}{cel(b, 1, "%", "ultimul")}{var}</tr>')
        else:
            a, b = x.inainte[ce], x.acum[ce]
            randuri.append(f'<tr><td class="st">{nume}</td>{cel(a / 10**6)}{cel(b / 10**6, cls="ultimul")}'
                           f'{cel(tr.variatia(b, a), 1, "%", semn=True, ce=ce)}</tr>')
    surse = "; ".join(f'<a href="{_e(u)}">{_e(s)}</a>' if u else _e(s) for s, u in x.surse)
    return (f'<h3>{_e(per[1])} față de {_e(per[0])} ({_e(baza)}, mil. lei)</h3>'
            f'<table class="ani fata"><thead><tr><th></th><th>{_e(per[0])}</th><th class=ultimul>{_e(per[1])}</th>'
            f'<th>variația</th></tr></thead><tbody>{"".join(randuri)}</tbody></table>'
            '<p class="nota">Perioada cea mai nouă din rapoarte, cumulată de la începutul anului, față de aceeași perioadă '
            'de anul trecut. EBITDA = rezultatul din exploatare + amortizarea; marja = cifra / veniturile; variația = '
            '(acum − anul trecut) / anul trecut, în procente, iar la marje diferența, în puncte procentuale (p.p.). '
            'Când anul trecut a fost pierdere, procentul n-are sens: „—”. <span class="bine">Verde</span> și '
            '<span class="rau">roșu</span>, numai la variația profitului (de la +5% bine, de la −5% rău: pragul rândului '
            '1 al scorului) și a veniturilor (peste inflația pe ' + (str(an_inf) if an_inf else "—") + ' cu cel puțin 5 '
            'puncte bine, sub ea rău: rândul 2), aplicate perioadei; scorul e pe ultimele 12 luni, deci punctul lui poate '
            'ieși altfel. Exercițiu, netestat. Cifrele: ' + surse + '.</p>')


def _html_trimestre(tt, baza, nota) -> str:
    ult = len(tt) - 1

    def cel(x, i):
        cls = " ".join(c for c in ("minus" if x < 0 else "", "ultimul" if i == ult else "") if c)
        return f'<td{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{_lei(x / 10**6, 1)}</td>'

    cap_t = "".join(f'<th{" class=ultimul" if i == ult else ""}>{_e(t.eticheta)}</th>' for i, t in enumerate(tt))
    randuri = "".join(f'<tr><td class="st">{_e(nume)}</td>{"".join(cel(getattr(t, ce), i) for i, t in enumerate(tt))}</tr>'
                      for nume, ce in (("veniturile", "venit"), ("EBITDA", "ebitda"),
                                       ("rezultatul din exploatare", "exploatare"), ("profitul net", "profit")))
    surse = "".join(f'<li><b>{_e(t.eticheta)}</b> = {_e(t.din)}: '
                    + "; ".join(f'<a href="{_e(u)}">{_e(x)}</a>' if u else _e(x) for x, u in t.surse) + '</li>'
                    for t in reversed(tt))
    return (f'<h3>Rezultatele pe trimestre ({_e(baza)}, mil. lei)</h3>'
            f'<table class="ani trimestre"><thead><tr><th></th>{cap_t}</tr></thead><tbody>{randuri}</tbody></table>'
            '<p class="nota">Trimestrul = perioada cumulată din raport − perioada de dinainte din același an (T3 = 9 '
            'luni − 6 luni; T4 = anul − 9 luni). EBITDA = rezultatul din exploatare + amortizarea. Fiecare perioadă, din '
            'raportul cel mai nou care o are (anul trecut, din coloana de comparație a raportului de anul acesta). '
            f'{_e(nota)}</p>'
            f'<details class="sectiune"><summary>De unde vine fiecare trimestru</summary><ul>{surse}</ul></details>')


def html_multipli(f, cifre: dict | None) -> str:
    """Multiplii într-un singur loc (propunerea 5 a „cifrelor firmei”, `multipli`): P/E, P/BV, EV/EBITDA, P/S, pe 12
    luni și pe bugetul anului, fiecare cu formula și sursa; aceleași cifre ca linia de sus."""
    if not cifre:
        return ""
    from mymoneylab import multipli as mu, trimestre as tr
    t = tr.incarca(f.simbol).get("pe_trimestre", {})
    r = getattr(f, "buget", None)
    buget = None if r is None or isinstance(r, str) else r.buget
    mm = mu.calculeaza(cifre, t.get("cumulate", {}), t.get("baza", "grupul"), buget, r if isinstance(r, str) else "")
    an = f" {buget.an}" if buget is not None else ""
    # aceeași culoare ca în linie, luată din linie (autorul, 23.11.2026, pasul 0 al etapei F: aceeași cifră nu poate fi
    # verde sus și albă jos); P/S n-are regulă: fără culoare
    ll = {x.nume: x for x in linia_standard(cifre)}
    din_linie = {("P/E", 12): "P/E", ("P/E", "b"): "P/E FWD", ("P/BV", 12): "P/BV", ("EV/EBITDA", 12): "EV/EBITDA"}

    def cel(v, m, unde):
        x = ll.get(din_linie.get((m.nume, unde), ""))
        cls = " ".join(k for k in ("minus" if v is not None and v < 0 else "",
                                   {1: "bine", -1: "rau"}.get(x.sens, "") if x is not None and v is not None else "") if k)
        t = f' title="{_e(x.regula)}"' if x is not None and v is not None else ""
        return f'<td{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}{t}>{_f(v) if v is not None else "—"}</td>'

    randuri = "".join(f'<tr><td class="st"><b>{_e(m.nume)}</b> <span class="nota">{_e(m.ce)}</span></td>'
                      f'{cel(m.pe_12, m, 12)}{cel(m.pe_buget, m, "b")}</tr>' for m in mm)
    cum = "".join(f'<li><b>{_e(m.nume)}</b>, pe 12 luni: {_e(m.cum_12)}. Pe buget{_e(an)}: {_e(m.cum_buget)}.</li>'
                  for m in mm)
    return (f'<h3>Multiplii: cât plătești, la prețul de azi, pentru cifrele firmei</h3>'
            f'<table class="ani multipli"><thead><tr><th></th><th>pe ultimele 12 luni</th><th>pe bugetul{_e(an)}</th>'
            f'</tr></thead><tbody>{randuri}</tbody></table>'
            '<p class="nota">Fiecare multiplu = capitalizarea (prețul × numărul de acțiuni) / cifra firmei. Mic '
            'înseamnă ieftin față de cifra aceea, nu neapărat bine: o firmă poate fi ieftină pentru că merge prost. '
            'P/E, P/BV, EV/EBITDA și P/E FWD sunt aceleași cifre ca în linia de sus. Bugetele firmelor de stat sunt '
            'des prudente, deci multiplii pe buget ies mai mari decât vor fi. Multiplii pe buget sunt exercițiu, netestat. '
            '<span class="bine">Verde</span> și <span class="rau">roșu</span>, aceleași ca în linie (la mouse, regula); '
            'P/S n-are regulă în scor: fără culoare.</p>'
            f'<details class="sectiune"><summary>Cum se socotește fiecare multiplu și de unde vine</summary><ul>{cum}</ul></details>')


def html_rentabilitate(f, cifre: dict | None) -> str:
    """Rentabilitatea și îndatorarea, într-un chenar (propunerea 6 a „cifrelor firmei”, `rentabilitate`): fiecare
    cifră cu formula și sursa; verde sau roșu numai unde scorul fundamental are regula (semnul punctului din rând)."""
    if not cifre:
        return ""
    from mymoneylab import rentabilitate as rt, trimestre as tr
    d = tr.incarca(f.simbol)
    t = d.get("pe_trimestre", {})
    ii = rt.calculeaza(cifre, t.get("cumulate", {}), t.get("baza", "grupul"), d.get("randuri", {}))
    cls = {1: ' class="bine"', -1: ' class="rau"', 0: ""}
    randuri = "".join(
        f'<tr><td class="st"><b>{_e(i.nume)}</b> <span class="nota">{_e(i.ce)}</span></td>'
        f'<td{cls[i.sens]}>{_f(i.valoare) + (i.unitate and "%") if i.valoare is not None else "—"}</td>'
        f'<td class="st nota">{_e(i.scurt)}</td></tr>' for i in ii)
    cum = "".join(f'<li><b>{_e(i.nume)}</b>: {_e(i.cum)}.' + (f' Culoarea: {_e(i.regula)}.' if i.regula else '')
                  + '</li>' for i in ii)
    return ('<h3>Rentabilitatea și îndatorarea</h3>'
            f'<table class="ani chenar"><thead><tr><th></th><th>acum</th><th>culoarea</th></tr></thead>'
            f'<tbody>{randuri}</tbody></table>'
            '<p class="nota"><span class="bine">Verde</span>, bine, și <span class="rau">roșu</span>, rău, numai unde '
            'scorul fundamental are deja regula și pragul: culoarea e semnul punctului din rândul lui (exercițiu, '
            'netestat); ROE are regula, dar rămâne fără culoare, ca în linie (pe bursa noastră, firmele cu ROE mare au '
            'câștigat cel mai puțin). Marjele, pe ultimele 12 luni, din aceleași perioade ca tabelele de mai jos; ROE și datoria netă / '
            'EBITDA, aceleași cifre ca în linia de sus. Gradul de îndatorare din tabelul „Pe ani” e al companiei singure, '
            'din formularele MF; cel de aici, al scorului, poate fi al grupului.</p>'
            f'<details class="sectiune"><summary>Cum se socotește fiecare cifră a chenarului și de unde vine</summary>'
            f'<ul>{cum}</ul></details>')


def html_cifre(f, cap: dict | None = None, cifre: dict | None = None) -> str:
    # P/E-ul de azi stă numai în capul paginii: al grupului, partea acționarilor companiei-mamă, adică ce e listat pe
    # BVB (regula autorului, 16.11.2026); aici rămâne istoricul companiei singure, din formularele MF (la companiile-mamă
    # străine, PE și DIGI, al grupului, din raportul anual: `fisa_actiune.surse_pdf`).
    grup = next((a.grup for a in f.ani if a.grup), "")
    per = ('<dt>P/E-ul de azi</dt><dd>în linia de sus și în tabelul multiplilor</dd><dd class="f">P/E = prețul / profitul pe 12 luni al grupului '
           'care revine acționarilor companiei listate pe BVB (ce cumperi cu o acțiune); P/E FWD, pe profitul bugetat. '
           f'Tabelul de mai jos dă P/E-ul {"grupului" if grup else "companiei singure"} la sfârșitul fiecărui an, ca '
           'istoric</dd>')
    per_an = {y.zi.year: y for y in f.per_ani}
    randuri = []
    for a in f.ani:                         # de la cel mai vechi la cel mai nou, ca dividendele (propunerea 8)
        y = per_an.get(a.an + 1)
        datorii = (a.datorii_scurt + a.datorii_lung) if a.datorii_scurt is not None else None
        randuri.append(
            f'<tr{_ultimul(a, f.ani)}><td class="st">{a.an}</td><td>{_lei(a.profit / 10**6, 1)}</td><td>{_lei(a.capitaluri / 10**6, 1)}</td>'
            f'<td>{_lei(datorii / 10**6, 1) if datorii is not None else "—"}</td><td>{_lei(a.grad)}</td>'
            f'<td class="st">{zi_ro(a.publicat)}</td>'
            f'<td>{_lei(y.valoare) if y else "—"}</td><td class="st">{_e(y.profit[2]) if y and y.profit else ""}</td>'
            f'<td class="st"><a href="{_e(a.pdf)}">{"raportul anual" if a.grup else "formularul"}</a>'
            + (f'; datoriile, din <a href="{_e(a.datorii_din)}">formularul pe {a.an + 1}</a>, coloana „începutul '
               'anului”' if a.datorii_din else "") + '</td></tr>')
    baza = "grupul" if grup else "compania singură"
    tabel = ('<table class="ani"><thead><tr><th>anul</th><th>profitul net (mil. lei)</th><th>averea netă (mil. lei)</th>'
             '<th>datoriile (mil. lei)</th><th>gradul de îndatorare</th><th>publicat pe</th>'
             f'<th>P/E la sfârșitul anului următor ({baza})</th><th>din profitul</th><th>sursa</th></tr></thead>'
             f'<tbody>{"".join(randuri)}</tbody></table>')
    grad = ""
    if f.ani and f.ani[-1].grad is not None:
        a = f.ani[-1]
        grad = (f'<dt>gradul de îndatorare</dt><dd><b>{_lei(a.grad)}</b></dd><dd class="f">datoriile '
                f'({_lei(a.datorii_scurt / 10**6, 1)} mil. pe sub un an + {_lei(a.datorii_lung / 10**6, 1)} mil. pe peste '
                f'un an) / averea netă ({_lei(a.capitaluri / 10**6, 1)} mil.), din raportul pe {a.an}, publicat pe '
                f'{zi_ro(a.publicat)}</dd>')
    sursa = (f'Cifrele sunt ale {_e(grup)}: compania-mamă e străină și nu depune formularul Ministerului Finanțelor; '
             'datoriile nu sunt citite din raport.' if grup else
             'Cifrele companiei singure (nu ale grupului), din formularele depuse la Ministerul Finanțelor, de pe bvb.ro.')
    return (f'{html_multipli(f, cifre)}{html_rentabilitate(f, cifre)}<dl class="calc">{per}{grad}</dl>{html_trimestre(f)}<h3>Pe ani</h3>{tabel}<p class="nota">{sursa} Fiecare cifră intră de la ziua '
            'publicării raportului anual sau semestrial, nu de la sfârșitul anului: P/E-ul de la sfârșitul anului '
            'folosește numai ce se știa atunci.</p>')


def html_dividende(f) -> str:
    if not f.dividende:
        return '<p class="nota">Niciun dividend în istoricul BVB (din 2012).</p>'
    q = f.pozitie.cantitate if f.pozitie else None
    # de la cel mai vechi la cel mai nou, ca tabelul pe ani (propunerea 8, autorul, 22.11.2026: cele două erau în
    # ordini opuse); cea mai nouă plată, la capăt și evidențiată
    randuri = "".join(
        f'<tr{_ultimul(d, f.dividende)}><td class="st">{zi_ro(d.data_ex)}</td><td>{d.an or "—"}</td><td>{_pret(d.brut, 6)}</td>'
        f'<td>{_pret(d.inchidere_inainte)}</td><td>{_lei(d.randament * 100) + "%" if d.randament else "—"}</td>'
        f'<td>{_lei(d.cota * 100, 0) + "%" if d.cota is not None else "—"}</td>'
        + (f'<td>{_lei(d.pe_azi * q) if d.pe_azi is not None else "—"}</td>' if q else "") + '</tr>'
        for d in f.dividende)
    return ('<table class="ani"><thead><tr><th>data ex</th><th>din anul</th><th>brut pe acțiune (lei)</th>'
            '<th>prețul din ziua dinainte</th><th>randamentul brut</th><th>impozitul pe dividend</th>'
            + (f'<th>brut pe cele {q} ale tale (lei)</th>' if q else "") + f'</tr></thead><tbody>{randuri}</tbody>'
            '</table><p class="nota">Randamentul brut = dividendul / prețul de închidere din ziua de bursă dinaintea '
            'datei ex. Pe cont intră brutul minus impozitul (cota anului plății) și comisionul de 1% al '
            'depozitarului. Sursa: pagina de dividende bvb.ro, cu copiile ei din arhivă. Coloana pe acțiunile tale e '
            'numai o socoteală pe cantitatea de azi (n-ai ținut acțiunile atunci), cu suma adusă la acțiunea de azi '
            'după acțiunile gratuite și split-uri (factorul din istoricul prețurilor); fără prețul zilei dinainte, '
            '„—”.</p>')


# Pagina companiei (autorul, 16.11.2026: „toată ordinea e ok, dar predicțiile trebuie să fie la vedere rapid, probabil
# sub analiza tehnică”; un document de lucru privat): capul, pe scurt, poziția, prețul (locul
# analizei tehnice), analiza fundamentală pe secțiuni închise, cifrele și dividendele la zi. Predicțiile au ieșit de pe
# pagină pe 17.11.2026: regula „ponderi egale” n-a trecut proba pe 2022–2026 (`proba_ponderi_egale` (scos, eticheta git `inainte-de-curatenie`), planul `c4b1800`).
# Varianta A a fișei (aleasă de autor pe 20.11.2026, din un document de lucru privat): un ecran ca
# la „Analize” (sinteza, linia standard, forecasturile pe titlu, poziția); al doilea, graficul (ancora rămâne „pretul”:
# graficul se întoarce la ea după o perioadă nouă); apoi Macro, Fundamentală, Tehnică, pliate; poziția pe larg, cifrele,
# dividendele. Refăcută după observațiile autorului (20.11.2026, „pare foarte amestecat”): linia standard sus, în locul
# capului vechi, unită cu cifrele lui; sinteza pe categorii; cele trei analize la fel, „pe scurt” la vedere, restul pliat.
PARTI_COMPANIE = (("linia", "Pe o linie"), ("sinteza", "Sinteza"), ("pretul", "Graficul"), ("macro", "Macro"), ("fundamentala", "Fundamentală"),
                  ("tehnica", "Tehnică"), ("istoria", "Istoria firmei"), ("conducerea", "Conducerea"), ("valoarea", "Prețul obișnuit"), ("pozitia", "Poziția, pe larg"), ("cifrele", "Cifrele firmei"),
                  ("dividendele", "Dividendele"))
def html_fundamentala(simbol: str, macro_afara: bool = False) -> tuple:
    """(HTML-ul „Pe scurt”, HTML-ul analizei fundamentale): din documentul ei (`analize`), secțiunile închise, fiecare
    la clic; fără document, spune că nu e scrisă. `macro_afara` (varianta A a fișei): secțiunea macro (cea cu
    `SEMN_MACRO`) iese din analiza fundamentală și vine a treia, `(scurt, corp, macro)`."""
    from mymoneylab import fundamental_scor as fs
    p = analize.cale(simbol)
    if p is None and simbol.upper() in fs.FIRME:       # fișierul de cifre, fără documentul analizei: numai scorul
        scurt = ('<p class="nota">Documentul analizei fundamentale nu e încă scris pentru această firmă; scorul vine '
                 'din fișierul ei de cifre (<code>date/piata/fundamentale/' + _e(simbol.upper()) + '.json</code>).</p>')
        corp = f'<div class="analiza">{pliata("Scorul fundamental, pe cele 32 de rânduri (tabelul)", tabel_fundamental(simbol), "tabel-fundamental")}</div>'
        return (scurt, corp, "") if macro_afara else (scurt, corp)
    if p is None:
        lipsa = '<p class="nota">Analiza fundamentală nu e încă scrisă pentru această firmă.</p>'
        return (lipsa, lipsa, "") if macro_afara else (lipsa, lipsa)
    _, scurt, intro, sectiuni = analize.parti(p.read_text(encoding="utf-8"))
    sectiuni = [(t, h.replace(SEMN_MACRO, tabel_macro_titlu(simbol)), SEMN_MACRO in h) for t, h in sectiuni]
    nr = lambda t: t.split(".", 1)[0] if t.split(".", 1)[0].isdigit() else ""
    sect = lambda t, h: (f'<details class="sectiune"{f" id=a{nr(t)}" if nr(t) else ""}><summary>{analize.in_linie(t)}'
                         f'</summary>{h}</details>')
    tabel = tabel_fundamental(simbol) + intro
    if macro_afara:                 # pe fișă: aceeași formă ca Macro și Tehnica, tabelul pliat sub „pe scurt”
        tabel = pliata("Scorul fundamental, pe cele 32 de rânduri (tabelul)", tabel, "tabel-fundamental")
    corp = (f'<div class="analiza">{tabel}' + "".join(
        sect(t, h) for t, h, m in sectiuni if not (macro_afara and m))
            + '<p class="nota">Metoda: <a href="/manual?capitol=fundamentala">Manualul, capitolul „Analiza '
            'fundamentală”</a>.</p></div>')
    if not macro_afara:
        return f'<div class="analiza">{scurt}</div>', corp
    macro = "".join(sect(t, h) for t, h, m in sectiuni if m)
    return f'<div class="analiza">{scurt}</div>', corp, (f'<div class="analiza">{macro}</div>' if macro else "")


PROBA_SCOR_TEHNIC = ("un document de lucru privat", "scorul tehnic n-a trecut proba pe trecut: "
                     "rândurile alese pe 2017–2021, în zilele „favorabile” din 2022–2026, au adus cu 1,0 puncte "
                     "procentuale mai puțin decât o zi oarecare, la trei luni; de aceea semnele rămân fără puncte")


def proba_pe_rand(familie: int) -> str:
    """Ce a arătat proba pe BVB la semnul rândului din tabelul de azi: prima propoziție din Manual
    (`analiza_tehnica.PROBA_PE_RAND`); „—” pe rândurile fără semn."""
    if familie not in analiza_tehnica.PROBA_PE_RAND:
        return "—"
    return manual.TEHNICA.sectiuni[familie - 1].pe_bvb[analiza_tehnica.PROBA_PE_RAND[familie]].split("; ")[0]


def tabel_tehnic(simbol: str, putere: bool = False) -> str:
    """Tabelul de azi al analizei tehnice (`tehnic.azi`; propunerea validată de autor, 17.11.2026): un rând pe
    întrebare (titlul din Manual), cu cifrele pe ultima ședință din istoric, semnul după regula scrisă, spus în cuvinte,
    și ce a arătat proba pe BVB la același semn (`proba_pe_rand`; pasul 7 al planului tehnic, același
    limbaj ca „Analize” → Tehnică); refăcut la fiecare cerere. Fără
    istoric: șir gol. `putere`: rândul 2 trimite la tabelul puterii din secțiunea 2 (observația 1 a autorului)."""
    try:
        s = tehnic.serie(simbol.upper())
        rr = tehnic.azi(s, tehnic.bet_la_zi(), tehnic.rapoarte_publicate(s.simbol))
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, statistics.StatisticsError, TypeError):
        return ""
    clasa = {"+": "plus", "−": "minus", "0": "zero"}
    trimitere = {2: (' · <a href="#puterea" onclick="document.getElementById(&#39;t2&#39;).open=true">puterea față de '
                     'piață și de sector, în secțiunea 2</a>') if putere else ""}
    intrebare = {i: x.titlu for i, x in enumerate(manual.TEHNICA.sectiuni, 1)}
    corp = "".join(f'<tr><td>{r.familie}. {_e(intrebare[r.familie])}</td><td>{_e(r.cifre)}{trimitere.get(r.familie, "")}</td>'
                   f'<td class="pct {clasa.get(r.semn, "gri")}">{_e(analiza_tehnica.SEMN_IN_CUVINTE.get(r.semn, r.semn))}</td>'
                   f'<td>{_e(proba_pe_rand(r.familie))}</td></tr>' for r in rr)
    return (f'<div class="scor-tehnic"><h3 id="tehnic-azi">Azi, pe cele zece întrebări</h3>'
            f'<p class="nota">Pe ședința din {s.zile[-1]:%d.%m.%Y} (închiderea {_f(s.c[-1])}), refăcut la fiecare deschidere '
            'a paginii. Pe fiecare întrebare a analizei tehnice (Manualul, capitolul „Analiza tehnică”): cifrele de azi; '
            'ce ar spune ele după regula din Manual (bine, rău sau nici una, nici alta; rândurile despre risc, evenimente, '
            'niveluri și figuri nu spun încotro, descriu); și ce a arătat proba pe toată bursa la același semn: cu câte '
            'puncte procentuale s-a câștigat mai mult (plus) sau mai puțin (minus) în trei luni după zilele cu semnul, '
            'față de o zi oarecare, pe 2017–2021 și pe 2022–2026. Fără puncte adunate: '
            f'<b>{PROBA_SCOR_TEHNIC[1]}</b> (<code>{PROBA_SCOR_TEHNIC[0]}</code>). Exercițiu, netestat.</p>'
            '<table class="scor-macro tehnic"><tr><th>Întrebarea</th><th>Azi</th><th>După Manual</th>'
            f'<th>Ce a arătat proba pe BVB</th></tr>{corp}</table></div>')


PROBA_INTRARE = ("docs/Intrare-iesire-proba.md", "n-a trecut proba pe istoric: pe 22 de titluri lichide, 296 de "
                 "intrări, câștigul net mediu 0,0% față de +0,7% al unei cumpărări într-o zi oarecare, ținută la fel "
                 "de mult; 73 din 296 pe plus")
VARIANTE_INTRARE = ("docs/Intrare-iesire-revizuita.md", "nici cele 7 variante încercate după un plan scris înainte (alese "
                    "pe 2017–2021, verificate pe 2022–2026) n-au câștigat mai mult decât o cumpărare într-o zi oarecare; "
                    "cifrele de mai jos arată unde sunt suportul, pragul și rezistențele, nu când să cumperi")


def calcul_intrare(f, ctx: grafic_tehnic.Context | None, valoare_cont: Decimal | None, tinta: Decimal | None,
                   azi: date) -> tuple | None:
    """(seria, nivelurile, poziția, intrarea, ieșirea) după regula de intrare și de ieșire; None fără istoric."""
    try:
        s = tehnic.serie(f.simbol.upper())
        niv = intrare_iesire.niveluri(s)
        profil = costuri.incarca_profiluri()[fisa_actiune.profil_cost(f.simbol)]
        cursuri = curs_bnr.incarca()
        cv = cursuri.curs("EUR", min(azi, max(cursuri.zile)), curs_bnr.IN_ZIUA).valoare
        rez = next((z for z, ce in (ctx.viitoare if ctx else ()) if ce.lower().startswith("rezultate")), None)
        pana = intrare_iesire.sedinte_pana(niv.zi, rez, zile_bursa.incarca().lucratoare)
        poz = f.pozitie
        a = intrare_iesire.intrare(niv, profil, cv, azi, valoare_cont, poz, pana)
        pv = prima_pagina.tinta_actiune(f, prima_pagina.TINTA_ACTIUNI if tinta is None else tinta, azi)[0] if poz else None
        b = intrare_iesire.iesire(s, niv, poz, profil, azi, pv) if poz else None
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, statistics.StatisticsError, TypeError):
        return None
    return s, niv, poz, a, b


def tabel_intrare_iesire(f, ctx: grafic_tehnic.Context | None, valoare_cont: Decimal | None,
                         tinta: Decimal | None = None, azi: date | None = None) -> str:
    """Prețul de intrare și de ieșire (`intrare_iesire`; regula validată de autor, 17.11.2026): dacă nu deții (sau
    mărești poziția) și dacă deții, cu cifrele nete din costul tău. Fără istoric: șir gol."""
    azi = azi or date.today()
    c = calcul_intrare(f, ctx, valoare_cont, tinta, azi)
    if c is None:
        return ""
    s, niv, poz, a, b = c
    z =max(2, intrare_iesire._z(niv.pas)) if niv.pas else 2
    n_ = lambda x: "—" if x is None else _f(x, z)
    lei = lambda x: "—" if x is None else _f(x, 2, True) + " lei"
    rand = lambda ce, cifra, cum: f'<tr><td class="st">{ce}</td><td><b>{cifra}</b></td><td class="st">{cum}</td></tr>'
    cap = '<table class="scor-macro tehnic"><tr><th>Ce</th><th>Cifra</th><th>De unde</th></tr>'
    titlu = "Dacă mărești poziția" if poz else "Dacă nu deții"
    r = [rand("prețul de intrare", n_(a.intrare),
              f"suportul de sub preț ({_f(niv.suport, 2) if niv.suport else '—'}), urcat la pasul de preț "
              f"({_f(niv.pas, z)} lei): ordin de cumpărare la limită"),
         rand("pragul de ieșire", n_(a.prag), f"fundul recent − 2 × ATR (cât se mișcă prețul de obicei într-o zi) = "
              f"{_f(niv.prag, 2) if niv.prag else '—'}, coborât la pasul de preț")]
    if a.limita is not None:
        r.append(rand("cantitatea în limită", f"{a.cantitate} acțiuni",
                      f"pierderea {'întregii poziții (ce ai + ce adaugi)' if poz else ''} până la prag, cu comisioanele "
                      f"și impozitul, ≤ 1% din valoarea netă a contului ({_f(a.limita, 2)} lei)"
                      + (f": {_f(a.pierdere_toata, 2)} lei" if a.pierdere_toata is not None else "")))
    if a.break_even_nou is not None:
        r.append(rand("break-even-ul nou", _f(a.break_even_nou, 4), f"pe {poz.cantitate + a.cantitate} acțiuni, cu "
                      "costul celor noi la prețul de intrare"))
    if a.pierdere is not None:
        r.append(rand("pierderea la prag", lei(-a.pierdere), f"pe {a.referinta} acțiuni noi, după costuri"))
    for t in a.trepte:
        r.append(rand(f"rezistența {_f(t.rezistenta, 2)}", f"ordin {n_(t.ordin)}: {lei(t.castig)}",
                      f"câștigul net pe {a.referinta} acțiuni noi; de "
                      + (f"{_f(t.raport, 2)} ori pierderea" if t.raport is not None else "—")
                      + (" · <b>ținta regulii</b>" if t is a.tinta else "")))
    verdict = ("<b>Regula spune: nu se intră acum</b> — " + "; ".join(_e(x) for x in a.opriri) + "." if a.opriri else
               f"<b>Regula spune:</b> cumpărare la {n_(a.intrare)}, ieșire la prag ({n_(a.prag)}) sau la ținta "
               f"({n_(a.tinta.ordin)}).")
    corp = f"<h4>{titlu}</h4>{cap}{''.join(r)}</table><p class=\"nota\">{verdict}</p>"
    if b is not None:
        rb = [rand("pragul de ieșire, care nu coboară", n_(b.prag) + (" ⚠ atins" if b.atins else ""),
                   f"cel mai mare prag de la prima cumpărare ({zi_ro(poz.executii[0].zi)}); azi {n_(b.prag_azi)}; "
                   f"P/L net la el: {lei(b.pl_prag)}"),
              rand("ordinul de vânzare", n_(b.ordin), f"un pas sub rezistența cea mai apropiată de PREȚ VÂNZARE "
                   f"({_f(b.rezistenta, 2) if b.rezistenta else '—'}); P/L net: {lei(b.pl_ordin)}"),
              rand("PREȚ VÂNZARE", _f(b.pret_vanzare, 4) if b.pret_vanzare else "—",
                   f"ținta ta de pe „Portofoliu”; P/L net: {lei(b.pl_vanzare)}")]
        corp = f"<h4>Dacă deții ({poz.cantitate} acțiuni)</h4>{cap}{''.join(rb)}</table>" + corp
    return (f'<div class="scor-tehnic"><h3 id="intrare-iesire">Intrarea și ieșirea</h3><p class="nota">pe ședința din '
            f'{niv.zi:%d.%m.%Y} (închiderea {_f(niv.pret, z)}); regula validată de autor pe 17.11.2026 '
            f'(<code>un document de lucru privat</code>); câștigurile și pierderile, nete, '
            f'cu comisioanele și impozitul, ca pe „Portofoliu”. <b>Exercițiu: {PROBA_INTRARE[1]}</b> '
            f'(<code>{PROBA_INTRARE[0]}</code>); <b>{VARIANTE_INTRARE[1]}</b> (<code>{VARIANTE_INTRARE[0]}</code>). '
            f'Cifre, nu recomandare.</p>{corp}</div>')


def document_tehnic(simbol: str, ctx: grafic_tehnic.Context | None = None, pret_vanzare: float | None = None,
                    azi: date | None = None) -> str | None:
    """Analiza tehnică a titlului, scrisă de program din cifre (`analiza_tehnica.document`; planul tehnic, pasul 2,
    aprobat de autor pe 19.11.2026), cu ce știe pagina: BET, ETF-ul pe BET, rapoartele, calendarul, dividendele,
    sectorul din fișierul firmei, prețul tău de vânzare și ce e „de reactualizat”. None fără istoric."""
    azi = azi or date.today()
    sim = simbol.upper()
    try:
        s = tehnic.serie(sim)
    except (OSError, ValueError, KeyError):
        return None
    if len(s.zile) < tehnic.DE_LA + 60:
        return None
    try:
        etf = tehnic.serie(analiza_tehnica.ETF_BET)
    except (OSError, ValueError, KeyError):
        etf = None
    try:
        neprelucrat = tuple(z for x, z, _ in rezultate_la_zi.necitite(azi, rezultate_la_zi.incarca()) if x == sim)
    except (OSError, ValueError, KeyError):
        neprelucrat = ()
    zi = zi_bursa_inainte(azi)
    d = analiza_tehnica.Date(bet=tehnic.bet_la_zi(), etf=etf, rapoarte=tuple(tehnic.rapoarte_publicate(sim)),
                             viitoare=ctx.viitoare if ctx else (), ex_div=ctx.ex_div if ctx else (),
                             sector=analiza_tehnica.sectorul(sim), pret_vanzare=pret_vanzare, neprelucrat=neprelucrat,
                             zi_bursa=zi, titluri=tuple(x.titlu for x in manual.TEHNICA.sectiuni))
    try:
        return analiza_tehnica.document(s, d)
    except (ValueError, KeyError, IndexError, ZeroDivisionError, statistics.StatisticsError, TypeError):
        return None


def pliata(titlu: str, h: str, ancora: str = "") -> str:
    """O secțiune pliată, ca secțiunile analizelor: titlul la vedere, conținutul la clic."""
    return (f'<details class="sectiune"{f" id={ancora}" if ancora else ""}><summary>{_e(titlu)}</summary>{h}'
            '</details>')


# Pe fișă, un clic pe o trimitere din pagină (#…) deschide întâi secțiunile pliate în care stă ținta, ca să ajungă
# ochiul la ea (autorul, 20.11.2026: „greu de plimbat prin pagină după informație”); la fel, la o adresă cu #.
DESCHIDE_JS = ("<script>function deschideLa(id){var e=document.getElementById(id);for(var d=e;d;d=d.parentElement)"
               "{if(d.tagName==='DETAILS')d.open=true;}}document.addEventListener('click',function(ev){var a=ev.target"
               ".closest('a[href^=\"#\"]');if(a)deschideLa(decodeURIComponent(a.getAttribute('href').slice(1)));});"
               "if(location.hash)deschideLa(decodeURIComponent(location.hash.slice(1)));</script>")


def html_tehnica(simbol: str, ctx: grafic_tehnic.Context | None = None, intrare_html: str = "",
                 pret_vanzare: float | None = None, pliat: bool = False) -> tuple:
    """(HTML-ul „Pe scurt” tehnic, HTML-ul analizei tehnice): tabelul de azi, apoi secțiunile analizei scrise de
    program (`document_tehnic`), închise, ca la cea fundamentală; fără istoric, numai tabelul, cu nota. Ediția scrisă
    de mână, unde există (`docs/«SIMBOL»-analiza-tehnica-editia-*.md`), stă jos, ca trimitere.
    Tabelul puterii față de piață și de sector (`grafic_tehnic.tabel_puterii`, cu `ctx`) stă în secțiunea 2, la
    `SEMN_PUTERE`, sau la începutul ei (observația 1 a autorului, 17.11.2026: „e la locul ei acolo?”)."""
    text = document_tehnic(simbol, ctx, pret_vanzare)
    try:
        putere = grafic_tehnic.tabel_puterii(simbol, ctx) if ctx is not None else ""
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, TypeError):
        putere = ""
    putere = putere.replace("<h3>", '<h3 id="puterea">', 1)
    tabel = tabel_tehnic(simbol, bool(putere)) + intrare_html
    if text is None:
        return "", (f'<div class="analiza">{tabel}{putere}<p class="nota">Analiza tehnică nu se poate scrie pentru '
                    'această firmă: istoricul e prea scurt.</p></div>' if tabel or putere else "")
    _, scurt, intro, sectiuni = analize.parti(text)
    editii = sorted(analize.DOSAR.glob(f"{simbol.upper()}-analiza-tehnica-editia-*.md"))
    nr = lambda t: t.split(".", 1)[0] if t.split(".", 1)[0].isdigit() else ""
    def cu_putere(t, h):
        if nr(t) != "2" or not putere:
            return h.replace(SEMN_PUTERE, "")
        return h.replace(SEMN_PUTERE, putere) if SEMN_PUTERE in h else putere + h
    if pliat:                       # pe fișă: aceeași formă ca Macro și Fundamentala, totul pliat sub „pe scurt”
        tabel = (pliata("Azi, pe cele zece întrebări (tabelul)", tabel_tehnic(simbol, bool(putere)) + intro, "tabel-tehnic")
                 + (pliata("Intrarea și ieșirea, cu cifrele tale", intrare_html, "pliat-intrare") if intrare_html else ""))
        intro = ""
    corp = (f'<div class="analiza tehnica">{"" if pliat else "<h3>Analiza tehnică</h3>"}{tabel}{intro}' + "".join(
        f'<details class="sectiune"{f" id=t{nr(t)}" if nr(t) else ""}><summary>{analize.in_linie(t)}</summary>'
        f'{cu_putere(t, h)}</details>' for t, h in sectiuni)
            + '<p class="nota">Metoda: <a href="/manual?capitol=tehnica">Manualul, capitolul „Analiza tehnică”</a>.'
            + "".join(f' Ediția scrisă de mână: <code>docs/{x.name}</code>.' for x in editii) + '</p></div>')
    scurt = scurt.replace("<b>Pe scurt, pentru decizie.</b>", "<b>Tehnic, pe scurt.</b>", 1)
    return (f'<div class="analiza">{scurt}</div>' if scurt else ""), corp


def valoarea_contului(d: dict, p) -> Decimal | None:
    """VALOARE NETĂ de pe prima pagină (`prima_pagina.rezumat`), pentru limita de risc a intrării; None fără ea."""
    if p is None:
        return None
    try:
        v = prima_pagina.rezumat(p, prima_pagina.randuri(d, p)).valoare
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
        return None
    return None if v is None else Decimal(str(round(v, 2)))


# Diversificarea contului (propunerea validată de autor, 17.11.2026; `diversificare.py`; proba, `diversificare_proba.py` (scos, eticheta git `inainte-de-curatenie`))
PROBA_DIVERSIFICARE = ("un document de lucru privat",
                       "pierderea într-o săptămână rea a trecut proba pe trecut (depășită în anul următor în 6,0% din săptămâni, "
                       "51.241 din 852.800, față de cele 5% așteptate); nota cumpărării n-a trecut-o: după „adaugă "
                       "varietate”, riscul a fost mai mic decât cu ETF-ul în 3.015 din 5.717 cazuri (52,7%), după "
                       "„concentrează”, mai mare în 5.017 din 9.669 (51,9%), cât o monedă aruncată; nu se caută alte "
                       "praguri pe același istoric")


def cont_diversificare(p) -> tuple | None:
    """(acțiunile și ETF-urile: simbolul → lei, Fidelis în lei, banii) din portofoliu; valoarea = cantitatea × prețul de
    piață din platformă (fără el, costul mediu). None fără portofoliu."""
    if p is None:
        return None
    lista = emisiuni.incarca()
    act, fid = {}, 0.0
    for x in p.pozitii:
        v = float(x.cantitate * (x.pret_piata if x.pret_piata is not None else x.cost_mediu))
        if prima_pagina.fel(x.simbol, lista) == prima_pagina.FIDELIS:
            fid += v
        else:
            act[x.simbol] = act.get(x.simbol, 0.0) + v
    return act, fid, float(p.cash)


def _pcd(x) -> str:
    return "—" if x is None else _f(x * 100, 1) + "%"


def _nume_titluri(p) -> dict:
    """Simbolul → numele firmei: din contul brokerului (`Symbol.Name`), apoi din universul BVB."""
    try:
        n = {t.simbol: t.nume for t in univers.incarca()}
    except (OSError, ValueError, KeyError):
        n = {}
    for x in p.pozitii:
        if getattr(x, "nume", ""):
            n[x.simbol] = x.nume
    for s, l in emisiuni.incarca().items():   # Fidelis: cuponul și scadența, din lista emisiunilor
        e = l.emisiune
        n.setdefault(s, f"Fidelis, cupon {raport._n(e.cupon, 2)}%, scadența {zi_ro(e.scadenta)}")
    return n


FELURI_PONDERI = ((prima_pagina.ACTIUNE, "Acțiuni"), (prima_pagina.ETF, "ETF-uri"),
                  (prima_pagina.FIDELIS, "Titluri de stat Fidelis"))


def portofoliul_fictiv():
    """(`portofoliu_fictiv.Rezultat` | None, motivul când lipsește, lunile scrise): A1, din jurnalul de decizii al
    autorului."""
    from mymoneylab import portofoliu_fictiv
    try:
        return portofoliu_fictiv.al_autorului(), "", portofoliu_fictiv.citeste_lunile()
    except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as ex:
        return None, str(ex), []


def _fata_de_piata_lunar(luni: list[dict]) -> str:
    """Lunile scrise ale lui A1 (`portofoliu_fictiv.LUNAR`): la sfârșitul fiecărei luni, totalul."""
    if not luni:
        return ('<p class="nota">La sfârșitul fiecărei luni, cifrele se scriu aici, ca să se vadă cum merge în timp '
                '(<code>py -m mymoneylab.portofoliu_fictiv --scrie</code>, în ultima ședință a lunii).</p>')
    D = Decimal
    rr = "".join(
        f'<tr><td class="st">{_e(zi_ro(date.fromisoformat(x["zi"])))}</td><td>{_f(D(x["dat"]), 0)}</td>'
        f'<td>{_f(D(x["real"]), 0)}</td><td>{_f(D(x["piata"]), 0)}</td>'
        f'<td class="{_semn(D(x["diferenta"])).strip()}">{_f(D(x["diferenta"]), 0, semn=True)}</td></tr>'
        for x in luni)
    return ('<h3>La sfârșitul fiecărei luni</h3><table class="ponderi"><tr><th class="st">Ultima ședință</th>'
            '<th>Ai dat până atunci (lei)</th><th>Al tău (lei)</th><th>Piața (lei)</th><th>Diferența (lei)</th></tr>'
            + rr + '</table>')


def html_fata_de_piata(f, motiv: str = "", nume: dict | None = None, luni: list | None = None) -> str:
    """„Tu față de piață”, A1 (pasul 3 al planului autorului, punctul 5; regulile aprobate pe 28.11.2026): pe fiecare
    titlu cumpărat, ce ai avea în mână azi față de aceiași bani puși, în aceeași zi, în TVBETETF; `f`:
    `portofoliu_fictiv.Rezultat`. Fără cumpărări de acțiuni, șir gol."""
    from mymoneylab import portofoliu_fictiv as pf
    cap = '<h2 id="fata-de-piata">Tu față de piață</h2>'
    if f is None:
        return cap + f'<p class="eroare">Comparația nu se poate calcula: {_e(motiv or "lipsesc datele")}.</p>'
    if not f.randuri and not f.lipsa:
        return ""
    nume = nume or {}
    pc = lambda a, b: a / b - 1 if b else None
    _pcd = lambda x: "—" if x is None else _f(x * 100, 1, semn=True) + "%"
    cel = lambda x, z=0: f'<td class="{_semn(x).strip()}">{_f(x, z, semn=True)}</td>'
    rr = []
    for x in f.randuri:
        a, b = pc(x.real_azi, x.dat), pc(x.fictiv_azi, x.dat)
        rr.append(f'<tr><td class="st">{_e(x.simbol)}</td><td class="st">{_e(nume.get(x.simbol, ""))}</td>'
                  f'<td class="st">{_e(zi_ro(x.prima_zi))}</td><td>{_f(x.dat, 0)}</td><td>{_f(x.real_azi, 0)}</td>'
                  f'<td class="{_semn(a).strip()}">{_pcd(a)}</td><td>{_f(x.fictiv_azi, 0)}</td>'
                  f'<td class="{_semn(b).strip()}">{_pcd(b)}</td>{cel(x.diferenta)}</tr>')
    a, b = pc(f.real_azi, f.dat), pc(f.fictiv_azi, f.dat)
    rr.append(f'<tr class="total"><td class="st">TOTAL</td><td></td><td></td><td>{_f(f.dat, 0)}</td>'
              f'<td>{_f(f.real_azi, 0)}</td><td class="{_semn(a).strip()}">{_pcd(a)}</td><td>{_f(f.fictiv_azi, 0)}</td>'
              f'<td class="{_semn(b).strip()}">{_pcd(b)}</td>{cel(f.diferenta)}</tr>')
    propozitie = ("" if not f.randuri else
                  f'<p><b>Alegerile tale {"au adus" if f.diferenta >= 0 else "au pierdut"} '
                  f'{_f(abs(f.diferenta), 0)} lei {"mai mult" if f.diferenta >= 0 else "față de"} piață</b>'
                  f'{"" if f.diferenta >= 0 else " (aceiași bani, puși în aceleași zile în " + pf.PIATA + ")"}, '
                  f'la închiderea din {_e(zi_ro(f.zi))}, după toate costurile.</p>')
    lipsa = "".join(f'<p class="eroare">{_e(s)}, lăsat deoparte: {_e(m)}.</p>' for s, m in f.lipsa)
    return (cap + '<p class="nota">La fiecare cumpărare de acțiuni, aceeași sumă, în aceeași zi, pusă pe '
            f'{pf.PIATA} (toată bursa, fără să alegi firme); azi, cât ai avea în mână din fiecare. Pe câteva '
            'săptămâni, diferența e mai ales zgomot; spune ceva după luni și ani.</p>' + propozitie
            + '<table class="ponderi"><tr><th class="st">Simbol</th><th class="st">Firma</th><th class="st">Prima '
            'cumpărare</th><th>Ai dat (lei)</th><th>Al tău, azi (lei)</th><th>Câștigul tău</th>'
            f'<th>Aceiași bani în {pf.PIATA}, azi (lei)</th><th>Câștigul pieței</th><th>Diferența (lei)</th></tr>'
            + "".join(rr) + '</table>' + lipsa + _fata_de_piata_lunar(luni)
            + '<p class="nota">cum se calculează: „ai dat” = tot ce a ieșit din cont la cumpărare (valoarea, '
            f'comisionul, ASF), din jurnalul de decizii; cu aceeași sumă se cumpără {pf.PIATA} la închiderea zilei, '
            'unități întregi, cu costurile lui (0,35%, ASF 0,04%, 0,3 euro pe ordin), iar restul rămâne numerar. '
            f'La o vânzare reală se vinde aceeași parte din {pf.PIATA}-ul titlului. Dividendele încasate de tine '
            f'intră ca bani, după impozit și comision; {pf.PIATA} nu plătește dividende, le are în preț. „Azi” = '
            'ce ai primi vânzând totul la ultima închidere: minus comisionul de vânzare și impozitul pe câștig (3% '
            'sau 6%), plus numerarul. Diferența = al tău − piața. Nu acoperă: ora cumpărării (piața ia închiderea '
            'zilei); dividendul se numără din ziua ex, nu din ziua plății.</p>')


def html_ponderi(p, azi: date | None = None, pierdere=None, tipar: bool = False, fictiv=None) -> str:
    """Corpul paginii „Ponderi” (autorul, 18.11.2026: diversificarea mutată de pe prima pagină, „un tabel mai complet,
    mai profesionist, cu denumiri care să se înțeleagă”): ce ai în cont, pe feluri și pe poziții; pe firme, cu ce ai
    prin ETF-ul pe BET; grupurile care se mișcă împreună; indicatorii de concentrare și de risc. Aceleași cifre ca
    `diversificare.imagine` (propunerea validată, 17.11.2026), fără nicio limită sau prag nou; la sfârșit, „Ce poți
    face”: suma în acțiuni pentru pierderea `pierdere` și locul până la limite; la urmă, „Tu față de piață” (A1), când
    se dă `fictiv` = (`portofoliu_fictiv.Rezultat` | None, motivul). `tipar`: fără câmpuri. Fără poziții, șir gol."""
    c = cont_diversificare(p)
    if c is None or not c[0]:
        return ""
    try:
        im = diversificare.imagine(c[0], c[1], c[2], azi or date.today())
        ponderi = diversificare.ponderi_bet()
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, TypeError):
        return ""
    t, ta = im.total, im.total_actiuni
    nume = _nume_titluri(p)
    lista = emisiuni.incarca()
    m = '<a href="/manual?capitol=diversificare#s{}">formula</a>'
    peste = lambda x, lim: '<b class="minus">⚠ peste</b>' if x > lim else "în limită"

    # 1. Ce ai în cont, pe feluri și pe poziții
    pe_fel = {f: [] for f, _ in FELURI_PONDERI}
    fara_pret = False
    for x in p.pozitii:
        v = float(x.cantitate * (x.pret_piata if x.pret_piata is not None else x.cost_mediu))
        fara_pret |= x.pret_piata is None
        pe_fel.setdefault(prima_pagina.fel(x.simbol, lista), []).append(
            (x.simbol + ("*" if x.pret_piata is None else ""), nume.get(x.simbol, ""), v))
    r1 = []
    for f, titlu in FELURI_PONDERI:
        poz = sorted(pe_fel.get(f, []), key=lambda q: -q[2])
        if not poz:
            continue
        s = sum(v for *_, v in poz)
        r1.append(f'<tr class="grup"><td class="st">{_e(titlu)}</td><td class="st">{"o poziție" if len(poz) == 1 else cu_de(len(poz), "poziții")}</td>'
                  f'<td>{_f(s)}</td><td>{_pcd(s / t)}</td></tr>')
        r1 += [f'<tr><td class="st sub">{_e(sim)}</td><td class="st">{_e(n)}</td><td>{_f(v)}</td><td>{_pcd(v / t)}</td>'
               '</tr>' for sim, n, v in poz]
    r1.append(f'<tr class="grup"><td class="st">Numerar</td><td class="st">cash în contul brokerului</td>'
              f'<td>{_f(im.bani)}</td><td>{_pcd(im.bani / t)}</td></tr>')
    t1 = ('<h2 id="cont">Ce ai în cont</h2><p class="nota">fiecare poziție la prețul de piață din platformă, fără '
          'costul vânzării; de aceea totalul diferă de „Valoare netă” de pe „Portofoliu”, socotită la bid, net'
          + ("; * fără preț de piață, la costul mediu" if fara_pret else "") + '.</p>'
          '<table class="ponderi"><tr><th class="st">Ce</th><th class="st">Denumirea</th><th>Valoarea (lei)</th>'
          '<th>Din cont</th></tr>' + "".join(r1)
          + f'<tr class="total"><td class="st">TOTAL</td><td></td><td>{_f(t)}</td><td>100,0%</td></tr></table>')

    # 2. Pe firme, cu ETF-ul pe BET despărțit
    etf = im.actiuni.get(diversificare.ETF_BET, 0.0)
    r2 = []
    for s, x in sorted(im.parti.items(), key=lambda q: -q[1]):
        direct, prin = im.actiuni.get(s, 0.0) if s != diversificare.ETF_BET else 0.0, etf * ponderi.get(s, 0.0)
        r2.append(f'<tr><td class="st">{_e(s)}</td><td class="st">{_e(nume.get(s, ""))}</td>'
                  f'<td>{_f(direct) if direct else "—"}</td><td>{_f(prin) if prin else "—"}</td>'
                  f'<td>{_f(direct + prin)}</td><td>{_pcd(x)}</td><td>{_pcd((direct + prin) / t)}</td>'
                  f'<td>{peste(x, diversificare.LIMITA_TITLU)}</td></tr>')
    t2 = (f'<h2 id="firme">Pe firme, cu ce ai prin ETF-ul pe BET</h2><p class="nota">{diversificare.ETF_BET} e o '
          'bucățică din fiecare firmă din indicele BET: aici e despărțit pe firme, după ponderile BET de pe bvb.ro, '
          'ca să se vadă cât depinzi de fiecare firmă, cu tot ce ai. Limita: o firmă cel mult '
          f'{_pcd(diversificare.LIMITA_TITLU)} din acțiuni; ' + m.format(1) + '.</p>'
          '<table class="ponderi"><tr><th class="st">Simbol</th><th class="st">Firma</th><th>Ținut direct (lei)</th>'
          f'<th>Prin {diversificare.ETF_BET} (lei)</th><th>Total (lei)</th><th>Din acțiuni</th><th>Din cont</th>'
          f'<th>Limita {_pcd(diversificare.LIMITA_TITLU)}</th></tr>' + "".join(r2)
          + f'<tr class="total"><td class="st">TOTAL</td><td></td><td>{_f(ta - etf)}</td><td>{_f(etf)}</td>'
          f'<td>{_f(ta)}</td><td>100,0%</td><td>{_pcd(ta / t)}</td><td></td></tr></table>')

    # 3. Grupurile care se mișcă împreună
    r3 = [f'<tr><td class="st">{_e(", ".join(toti))}</td><td class="st">{_e(", ".join(tinuti))}</td>'
          f'<td>{_pcd(x)}</td><td>{peste(x, diversificare.LIMITA_GRUP)}</td></tr>' for tinuti, toti, x in im.grupuri]
    t3 = ('<h2 id="grupuri">Firmele care urcă și coboară împreună</h2><p class="nota">firmele dintr-un grup '
          'au crescut și au scăzut în aceleași săptămâni în ultimii doi ani (corelația săptămânală medie de cel puțin '
          '0,50): banii puși în ele nu împart riscul, cad odată. Limita: un grup cel mult '
          f'{_pcd(diversificare.LIMITA_GRUP)} din acțiuni; ' + m.format(3) + '.</p>'
          + ('<table class="ponderi"><tr><th class="st">Grupul (toate firmele lui)</th><th class="st">Ce ai din el'
             f'</th><th>Din acțiuni</th><th>Limita {_pcd(diversificare.LIMITA_GRUP)}</th></tr>' + "".join(r3)
             + '</table>' if r3 else '<p>Nicio firmă din cont nu e într-un grup.</p>'))

    # 4. Indicatorii de concentrare și de risc
    sus = sorted(im.parti.items(), key=lambda q: -q[1])
    primul, trei = sus[0], sus[:3]
    rand = lambda ce, cifra, inseamna, cum: (f'<tr><td class="st"><b>{ce}</b></td><td>{cifra}</td>'
                                             f'<td class="st">{inseamna}</td><td class="st">{cum}</td></tr>')
    r4 = [rand("Cea mai mare firmă", f"{_e(primul[0])} {_pcd(primul[1])}",
               "cât din acțiunile tale stă într-o singură firmă; dacă ea scade cu 10%, acțiunile tale scad, numai "
               f"din ea, cu {_pcd(primul[1] / 10)}",
               f"partea ei din acțiuni, cu ce ai prin ETF; limita: {_pcd(diversificare.LIMITA_TITLU)}; " + m.format(1)),
          rand("Primele trei firme", _pcd(sum(x for _, x in trei)),
               _e(", ".join(s for s, _ in trei)) + ": cât din acțiuni depinde de trei firme",
               "suma părților lor din acțiuni; " + m.format(1)),
          rand("Numărul echivalent de firme", _f(im.n_efectiv, 1),
               f"banii tăi sunt împărțiți ca în {_f(im.n_efectiv, 1)} firme cu sume egale; cu {diversificare.ETF_BET} "
               f"socotit ca o singură firmă: {_f(im.n_efectiv_etf, 1)}",
               "numărul efectiv = 1 / Σ (partea firmei)²; " + m.format(2))]
    sapt = (f"pozițiile de azi trecute prin ultimele {cu_de(diversificare.SAPTAMANI, 'săptămâni')}, până pe "
            f"{zi_ro(im.zi)}")
    if im.lipsa:
        r4.append(rand("Pierderea într-o săptămână rea", "—", f"lipsește: {_e(im.lipsa)}", m.format(4)))
    else:
        r4 += [rand("Pierderea într-o săptămână rea", f"{_f(im.s, 0)} lei ({_pcd(im.s / t)} din cont)",
                    "în ultimii doi ani, contul de azi ar fi pierdut mai mult de atât într-o săptămână din 20 "
                    "(valoarea la risc, VaR 95%, pe o săptămână)",
                    f"{sapt}; a {diversificare.A_CATEA}-a cea mai mare pierdere din "
                    f"{diversificare.SAPTAMANI}; " + m.format(4)),
               rand("Cea mai mare pierdere într-o săptămână", f"{_f(im.cea_mai, 0)} lei ({_pcd(im.cea_mai / t)} din "
                    "cont)", "cea mai rea săptămână din ultimii doi ani, cu pozițiile de azi", sapt + "; " + m.format(4)),
               rand("Cât te apără împărțirea", _pcd(im.scade) if im.scade is not None else "—",
                    "o săptămână rea a contului costă cu atât mai puțin decât dacă fiecare firmă ar avea săptămâna ei "
                    "rea în același timp: firmele nu cad toate odată",
                    "1 − pierderea contului / Σ pierderile firmelor luate singure; " + m.format(4))]
        if im.atinge is None:
            r4.append(rand("Riscul tău față de piață", "—", "lipsește: " + _e(
                f"{diversificare.ETF_BET} n-are prețuri pe {cu_de(diversificare.SAPTAMANI, 'săptămâni')}"),
                m.format(6)))
        else:
            r4 += [rand(f"Aceeași sumă în {diversificare.ETF_BET}", f"{_f(im.s_standard, 0)} lei",
                        f"pierderea într-o săptămână rea dacă toate acțiunile tale ({_f(ta, 0)} lei) ar fi în "
                        f"{diversificare.ETF_BET}, adică în piață", "aceeași socoteală, pe ETF; " + m.format(6)),
                   rand("Riscul tău față de piață", f"<b>{_pcd(im.atinge)}</b>",
                        f"{_e(diversificare.propozitia(im.atinge))}; 100% = ca piața, sub 100% pierzi mai mult "
                        "decât ea, peste 100% mai puțin; descrie ultimii doi ani, nu spune ce va fi",
                        f"pierderea pe {diversificare.ETF_BET} / pierderea ta = {_f(im.s_standard, 0)} / "
                        f"{_f(im.s, 0)}; " + m.format(6))]
    t4 = ('<h2 id="indicatori">Concentrarea și riscul</h2><table class="ponderi indicatori rupt"><tr><th class="st">'
          'Indicatorul</th><th>Valoarea</th><th class="st">Ce înseamnă</th><th class="st">Cum se calculează</th></tr>'
          + "".join(r4) + f'</table><p class="nota">Proba pe trecut: {_e(PROBA_DIVERSIFICARE[1])} '
          f'(<code>{PROBA_DIVERSIFICARE[0]}</code>).</p>')
    # 5. Ce poți face: suma în acțiuni pentru o pierdere aleasă și locul până la limite (autorul, 18.11.2026: „da”)
    t5 = ['<h2 id="ce-poti-face">Ce poți face</h2>']
    if im.s and not im.lipsa:
        if not tipar:
            t5.append('<form class="tinta-sus" method="get" action="/ponderi#ce-poti-face"><label>Cât ai accepta să '
                      'pierzi într-o săptămână rea, în lei <input name="pierdere" value="'
                      + (_e(_f(pierdere, 0)) if pierdere is not None else "") + '" size="8" inputmode="decimal" '
                      'placeholder="ex. 500"></label><button>Arată</button></form>')
        l_ = float(pierdere) if pierdere is not None else round(im.s / 2)
        pilda = "" if pierdere is not None else "De pildă, la jumătate din cea de acum: "
        if l_ >= im.s:
            t5.append(f'<p>{pilda}pierderea ta într-o săptămână rea e acum {_f(im.s, 0)} lei, deja sub '
                      f'{_f(l_, 0)} lei: nu e nevoie să muți nimic.</p>')
        else:
            y = diversificare.actiuni_pentru(l_, im.s, ta)
            t5.append(f'<p>{pilda}ca pierderea într-o săptămână rea să fie cel mult <b>{_f(l_, 0)} lei</b> (acum '
                      f'{_f(im.s, 0)}), acțiunile și ETF-urile (acum {_f(ta, 0)} lei) trebuie să fie cel mult '
                      f'<b>{_f(y, 0)} lei</b>: muți <b>{_f(ta - y, 0)} lei</b> în Fidelis sau în bani, din fiecare '
                      f'poziție aceeași parte, {_pcd(1 - y / ta)}.</p>')
        t5.append('<p class="nota">cum se calculează: acțiunile cel mult = acțiunile de acum × pierderea aleasă / '
                  'pierderea de acum. Socoteala e exactă numai dacă micșorezi toate pozițiile în aceeași proporție: '
                  'pierderea unei săptămâni e suma pierderilor pozițiilor, deci scade în aceeași proporție. Dacă vinzi '
                  'numai unele titluri, pierderea scade altfel, iar care titluri ar scădea-o mai mult nu se poate spune '
                  'dinainte (proba pe trecut a nimerit în 52% din cazuri, ca o monedă aruncată). Pierderea e măsurată pe '
                  'ultimii doi ani: o criză mai mare poate costa mai mult.</p>')
    grup_al = {s: (toti, x) for _, toti, x in im.grupuri for s in toti}
    lei_ = lambda v: (f'<b class="minus">peste, cu {_f(-v, 0)} lei</b>' if v < 0 else f"{_f(v, 0)} lei")
    r5 = []
    for s, x in sorted(im.parti.items(), key=lambda q: -q[1]):
        if not im.actiuni.get(s) or s == diversificare.ETF_BET:
            continue                                        # numai firmele ținute direct: acolo se cumpără
        lf = diversificare.loc_pana_la(diversificare.LIMITA_TITLU, x * ta, ta)
        g = grup_al.get(s)
        lg = diversificare.loc_pana_la(diversificare.LIMITA_GRUP, g[1] * ta, ta) if g else None
        cat = lf if lg is None else min(lf, lg)
        de_ce = "" if lg is None or lf <= lg else " (îl oprește grupul)"
        r5.append(f'<tr><td class="st">{_e(s)}</td><td class="st">{_e(nume.get(s, ""))}</td><td>{_f(x * ta, 0)}</td>'
                  f'<td>{lei_(lf)}</td><td class="st">{_e(", ".join(g[0])) if g else "—"}</td>'
                  f'<td>{lei_(lg) if lg is not None else "—"}</td>'
                  f'<td><b>{_f(cat, 0) + " lei" if cat > 0 else "nimic"}</b>{de_ce}</td></tr>')
    if r5:
        t5.append('<table class="ponderi"><tr><th class="st">Simbol</th><th class="st">Firma</th>'
                  '<th>Ai acum, cu ETF-ul (lei)</th>'
                  f'<th>Loc până la limita firmei, {_pcd(diversificare.LIMITA_TITLU)}</th><th class="st">Grupul ei</th>'
                  f'<th>Loc până la limita grupului, {_pcd(diversificare.LIMITA_GRUP)}</th>'
                  '<th>Cât mai poți cumpăra</th></tr>' + "".join(r5) + '</table>'
                  '<p class="nota">cumpărarea, cu bani din cont sau din Fidelis, nu din alte acțiuni; partea de acțiuni '
                  'crește cu ea, deci locul = (limita × acțiunile − ce ai) / (1 − limita); „cât mai poți cumpăra” = '
                  'cel mai mic dintre cele două locuri. Limitele sunt reguli de prudență, alese de agent și aprobate de '
                  'tine: spun cât ai pus într-un loc, nu ce va face prețul.</p>')
    t6 = html_fata_de_piata(fictiv[0], fictiv[1], nume, fictiv[2] if len(fictiv) > 2 else []) if fictiv is not None else ""
    return t1 + t2 + t3 + t4 + "".join(t5) + t6


def raspuns_ponderi(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/ponderi”: cum sunt împărțiți banii din cont (`html_ponderi`)."""
    d, p, eroare = portofoliul_autorului()
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    try:
        pierdere = _numar(q.get("pierdere"))
        if pierdere is not None and pierdere <= 0:
            raise ValueError("pierderea acceptată trebuie să fie mai mare decât zero")
        greseala = ""
    except ValueError as ex:
        pierdere, greseala = None, str(ex)
    corp = ['<div class="bara-pp"><h1 class="titlu">Ponderile contului</h1><span class="dreapta"><a class="buton" '
            f'href="/rapoarte/fisier?ce={PONDERI}&format=pdf" title="pagina întreagă, ca fișier PDF">PDF</a></span>'
            '</div><p class="ajutor">Cum sunt împărțiți banii din cont și cât '
            'depinzi de o singură firmă sau de un grup de firme. O însușire a contului, nu a firmelor, deci în afara '
            'scorurilor; nu e recomandare. Refăcută la fiecare deschidere, din pozițiile citite din cont'
            + (f' ({_e(citit_pp(p).rstrip("."))})' if p is not None and citit_pp(p) else "") + '.</p>']   # B72
    if eroare:
        corp.append(f'<p class="eroare">Portofoliul nu se poate calcula: {_e(eroare)}.</p>')
    elif p is None:
        corp.append('<p class="nota">Portofoliul nu se citește aici (probă fără contul autorului).</p>')
    else:
        if greseala:
            corp.append(f'<p class="eroare">Pierderea acceptată: {_e(greseala)}; se arată pilda.</p>')
        corp.append(html_ponderi(p, pierdere=pierdere, fictiv=portofoliul_fictiv())
                    or '<p class="nota">Nu ții acțiuni acum.</p>')
    return 200, pagina("Ponderi", "\n".join(corp), activ="/ponderi")


def html_macro_general() -> str:
    """„Analize” → Macro, numai generală (planul macro, pasul 6, „da” de la autor, 19.11.2026): sus, sinteza, scorul
    acum și pe trimestre, regimul și ce s-a schimbat de la ediția trecută; cifrele scorului, cu data lor; cât contează
    fiecare factor; apoi secțiunile capitolului, pliate. Nicio firmă: macro pe o firmă stă pe pagina ei (azi, TGN)."""
    from mymoneylab import macro_la_zi as mz, macro_scor as m
    azi = date.today()
    ff, cc = mz.factori(azi)
    clasa = lambda p: "plus" if p > 0 else "minus" if p < 0 else "zero"
    celule = lambda scoruri, maxim: "".join(
        f'<td class="per pct {clasa(x)}">{_e(m.semn(x))}<br><span class="general">{_e(m.citire(x, maxim))}</span></td>'
        for x in scoruri)
    cap = "".join(f'<th class="per">{_e(c)}</th>' for c in coloane_macro(azi))
    general = (f'<table class="scor-macro"><tr><th>Toată piața</th>{cap}</tr><tr class="total"><td><b>Scorul macro '
               f'general</b>, din maximum {m.maxim()}</td>{celule(m.scor(ff), m.maxim())}</tr></table>')
    reg = html_regim()
    c = manual.CAPITOLE["macro"]
    sectiuni = "".join(
        f'<details class="sectiune" id="s{i}"><summary>{i}. {_e(s.titlu)}</summary>{"".join(corp_sectiune(s))}'
        '</details>' for i, s in enumerate(c.sectiuni, 1))
    # B71 (auditul v2): sinteza e scrisă de mână, pe ediție; tabelul de sub ea e calculat azi — banda spune care e care
    return ('<h2 id="sinteza">Sinteza</h2>'
            + f'<p class="nota">Ediția din {_e(m.EDITIA)}, scrisă la raportul BNR asupra inflației; cifrele de azi, în '
              'tabelul de mai jos.</p>'
            + "".join(f"<p>{_cu_legaturi(x)}</p>" for x in c.sinteza)
            + '<h2 id="scor">Scorul macro, acum și pe trimestre</h2>'
            + f'<p>Vântul macro pentru acțiunile de la BVB, acum și pe trimestrele următoare (cifrele de acum, la '
              f'{_e(zi_ro(azi))}; prognozele pe trimestre, din ediția {_e(m.EDITIA)}; punctele fiecărui rând: '
              '<a href="/manual?capitol=macro#scor">capitolul macro, scorul</a>).</p>' + general
            + reg + html_schimbari_macro()
            + html_cifre_macro(ff, cc, azi)
            + html_stiri_macro(azi)
            + html_cat_conteaza()
            + '<p class="nota">Exercițiu, netestat: regulile și pragurile scorului sunt alese, nu încercate pe trecut.</p>'
            + f'<h2 id="sectiuni">Secțiunile, în ordinea importanței</h2><p>Aceleași ca în <a href="/manual?capitol=macro">'
              f'capitolul macro din Manual</a>; un clic deschide una.</p>{sectiuni}')


def html_regim() -> str:
    """Starea pieței (M1, `regim.py`), explicată (autorul, 19.11.2026: „trebuie explicat mai clar: acum suntem în ce e
    cu bold? față de ce, cum e gândită”): trei întrebări, fiecare cu răspunsul de acum, regula și cifrele ei."""
    from mymoneylab import macro_scor as m, regim
    try:
        r = regim.azi()
    except (OSError, ValueError, KeyError) as ex:   # fără serii, se spune, nu cade pagina
        return (f'<h3 id="regim">Starea pieței acum (M1)</h3><p class="nota">Lipsește ({_e(type(ex).__name__)}: '
                f'{_e(ex)}).</p>')
    zi = lambda s: zi_ro(date.fromisoformat(s))
    n = lambda x, z=2: m.numar(x, z) if x is not None else "lipsește"
    pct = lambda x: m.numar(x * 100, 1) + "%" if x is not None else "lipsește"
    if r.pret is not None:
        fata = "peste" if r.pret > r.media else "sub"
        urca = "a urcat" if r.media > r.media_inainte else "a coborât"
        directie = (f"prețul {n(r.pret)} lei, {fata} media pe 200 de ședințe ({n(r.media)}); media {urca} față de "
                    f"acum 20 de ședințe ({n(r.media_inainte)})")
    else:
        directie = "lipsește: istoricul e prea scurt"
    vix = (f"VIX {n(r.vix)} la {zi(r.vix_zi)}: {'sub' if r.vix < regim.PRAG_VIX else 'peste'} pragul de "
           f"{n(regim.PRAG_VIX, 0)}" if r.vix is not None else "lipsește")
    agit = (f"{pct(r.volatilitate)} pe ultimele 20 de ședințe, față de {pct(r.mediana_volatilitatii)} cât e de obicei "
            f"(mediana pe 5 ani): {'peste' if r.volatilitate > r.mediana_volatilitatii else 'sub'} obicei"
            if r.volatilitate is not None and r.mediana_volatilitatii is not None else "lipsește")
    rr = (("Lumea caută risc sau fuge de el?", r.risc,
           "după indicele fricii de pe bursa americană (VIX, Cboe): cât de mari se așteaptă investitorii să fie "
           f"mișcările în următoarele 30 de zile. Sub {n(regim.PRAG_VIX, 0)}, „caută risc” (sunt liniștiți, cumpără "
           f"acțiuni); de la {n(regim.PRAG_VIX, 0)} în sus, „fuge de risc” (se tem, vând). E frica de afară, nu a BVB.",
           vix),
          ("Bursa de la București urcă, coboară sau se plimbă?", r.directie,
           "prețul TVBETETF (fondul care copiază BET, socotit cu dividendele) față de media lui pe ultimele 200 de "
           "ședințe (cam 10 luni). Peste medie, cu media în urcare față de acum 20 de ședințe: „urcă hotărât”; sub "
           "medie, cu media în coborâre: „coboară hotărât”; altfel, „se plimbă”.", directie),
          ("E agitată sau liniștită?", r.agitatie,
           "cât de mult sare prețul TVBETETF de la o zi la alta pe ultimele 20 de ședințe (volatilitatea, pe an), "
           "față de cât sărea de obicei în ultimii 5 ani (mediana la sfârșiturile de lună). Peste obicei, „agitată”; "
           "altfel, „liniștită”.", agit))
    corp = "".join(f"<tr><td>{_e(q)}</td><td><b>{_e(raspuns or 'lipsește')}</b></td><td>{_e(cum)}</td>"
                   f"<td>{_e(cifra)}</td></tr>" for q, raspuns, cum, cifra in rr)
    return (f'<h3 id="regim">Starea pieței acum (M1), la {_e(zi(r.zi))}: {_e(r.eticheta())}</h3>'
            '<p>Cum e „vremea” pe bursă, în trei întrebări, fiecare cu răspunsul ei; eticheta de sus le pune unul '
            'lângă altul. Nu spune ce urmează și nu e semnal de cumpărare sau vânzare: e starea în care citim scorul '
            'și forecasturile, ca să putem număra mai târziu cum au ieșit pe fiecare stare. Se scrie în jurnal o dată '
            'pe lună, la sfârșitul ei.</p>'
            '<table class="scor-macro"><tr><th>Întrebarea</th><th>Acum</th><th>Cum se hotărăște</th>'
            f'<th>Cifrele de acum</th></tr>{corp}</table>'
            '<p class="nota">Răspunsurile pot părea că se bat cap în cap (azi: frică afară, dar BVB urcă liniștit): '
            'prima întrebare e despre lumea întreagă, celelalte două despre bursa noastră. Exercițiu, netestat: '
            'pragurile sunt alese, nu încercate pe trecut; regulile: <code>regim.py</code>.</p>')


def html_schimbari_macro() -> str:
    """Ce s-a schimbat de la ediția trecută (`macro_scor.schimbari`): scorul ediției, înainte și acum; rândurile
    cu punctele mutate, cu cifra înainte și acum pe coloanele mutate și motivul; apoi, pe scurt, rândurile cu cifră
    nouă și același punct. Ediție față de ediție: coloana „acum” de pe pagină vine din seriile de seară."""
    from mymoneylab import macro_scor as m
    ss = m.schimbari()
    clasa = lambda p: "plus" if p > 0 else "minus" if p < 0 else "zero"
    rand = lambda eticheta, xs: (f"<tr><td>{_e(eticheta)}</td>" + "".join(
        f'<td class="per pct {clasa(x)}">{_e(m.semn(x))}</td>' for x in xs) + "</tr>")
    tabel = ('<table class="scor-macro"><tr><th>Scorul ediției</th>'
             + "".join(f'<th class="per">{_e(c)}</th>' for c in m.COLOANE) + "</tr>"
             + rand(f"înainte, ediția {m.EDITIA_TRECUTA}", m.scor_trecut()) + rand(f"acum, ediția {m.EDITIA}", m.scor())
             + "</table>")
    rr = []
    for s in (x for x in ss if x.s_au_mutat_punctele):
        mutate = [i for i in range(len(m.COLOANE)) if s.puncte_inainte[i] != s.puncte_acum[i]]
        cum = "; ".join(f"{m.COLOANE[i]}: {s.cifre_inainte[i]} → {s.cifre_acum[i]}, punctul "
                        f"{m.semn(s.puncte_inainte[i])} → {m.semn(s.puncte_acum[i])}" for i in mutate)
        rr.append(f"<li><b>{_e(s.ce)}</b>: {_e(cum)}" + (f". De ce: {_e(s.de_ce)}" if s.de_ce else "") + ".</li>")
    doar_cifra = [s.ce for s in ss if not s.s_au_mutat_punctele]
    return (f'<h3 id="schimbari">Ce s-a schimbat de la ediția trecută ({_e(m.EDITIA_TRECUTA)} → {_e(m.EDITIA)})</h3>'
            + tabel
            + (f'<p>Rândurile cu punctele mutate:</p><ul>{"".join(rr)}</ul>' if rr
               else '<p>Niciun rând nu și-a mutat punctele.</p>')
            + (f'<p>Cu cifră nouă și același punct: {_e(", ".join(doar_cifra))}.</p>' if doar_cifra else "")
            + '<p class="nota">Ediție față de ediție; coloana „acum” din tabelul de sus vine din cifrele citite seara, '
              'deci poate diferi de ediție.</p>')


def _lamurire(zi: str, titlu: str) -> str:
    """Ce spune de fapt o știre macro, verificat în sursă (`stiri_macro.CITITE`); gol dacă n-a fost verificată."""
    from mymoneylab import stiri_macro
    return stiri_macro.lamurire(zi, titlu)


def _stiri_pe_randuri(azi: date) -> dict:
    from mymoneylab import stiri_macro
    try:
        return stiri_macro.pe_randuri(azi)
    except (OSError, ValueError, KeyError):         # fără fișier sau stricat: tabelul rămâne cum era
        return {}


def html_stiri_macro(azi: date) -> str:
    """Titlurile macro din „La Prima Oră” din ultimele zile (`stiri_macro`; planul macro, „Pasul 6, adaos”), cu
    rândul scorului pe care îl atinge fiecare; înaintea unei ședințe BNR, titlul despre BNR, ca sursă posibilă pentru
    M5. Numai titluri; nicio firmă."""
    from mymoneylab import macro_la_zi as mz, stiri_macro as sm
    try:
        rr = sm.recente(azi)
    except (OSError, ValueError, KeyError) as ex:
        return (f'<h3 id="stiri">Știrile macro din ultimele {sm.ZILE} zile</h3><p class="nota">Lipsesc '
                f'({_e(type(ex).__name__)}).</p>')
    sedinte = [date.fromisoformat(z) for z in mz.SEDINTE["bnr"]]
    def m5(zi: str, randuri: list) -> str:
        d = date.fromisoformat(zi)
        s = next((x for x in sedinte if timedelta(0) < x - d <= timedelta(days=7)), None)
        return (f'<br><span class="stire">înaintea ședinței BNR din {_e(zi_ro(s))}: sursă posibilă pentru '
                'așteptarea din M5</span>' if s and "dobânda BNR" in randuri else "")
    corp = "".join(
        f'<tr><td><a href="{_e(sm.PORTAL.format(zi=zi))}">{_e(zi_ro(date.fromisoformat(zi)))}</a></td>'
        f'<td>{_e(titlu)}</td><td>{_e("; ".join(randuri)) if randuri else "<span class=gri>niciunul</span>"}'
        + (f'<br><span class="stire">{_e(sm.lamurire(zi, titlu))}</span>' if sm.lamurire(zi, titlu) else "")
        + f'{m5(zi, randuri)}</td></tr>' for zi, titlu, randuri in rr)
    tabel = (f'<table class="scor-macro"><tr><th>Ziua</th><th>Titlul</th><th>Rândul scorului atins</th></tr>{corp}'
             '</table>' if rr else f'<p class="gri">Niciun titlu în ultimele {sm.ZILE} zile.</p>')
    return (f'<h3 id="stiri">Știrile macro din ultimele {sm.ZILE} zile</h3>'
            f'<p>Din {_e(sm.SURSA)}, citite seara, odată cu descărcarea. Un titlu care atinge un rând al scorului '
            'apare și în tabelul de mai sus, lângă rând, cu „de verificat”: titlul nu e cifră, iar cifra se schimbă '
            'tot după sursa oficială. Ziua duce la textul întreg, pe portalul brokerului (cu contul tău).</p>'
            + tabel +
            '<p class="nota">Legătura titlu–rând vine din cuvinte alese (<code>stiri_macro.CUVINTE</code>): poate '
            'atinge un rând fără să-i schimbe cifra sau îl poate rata. Exercițiu, netestat.</p>')


def html_cat_conteaza() -> str:
    """Rezultatul pasului 4 al planului macro (`macro_factori.py`), ca descriere: numai informație, nu schimbă
    ponderile."""
    return ('<h3 id="cat-conteaza">Cât contează fiecare factor</h3><p>Cât din mișcarea BET merge împreună cu fiecare '
            'rând al scorului, pe luni, noiembrie 2016 – septembrie 2026 (corelația, de la −1 la +1; pragul de zgomot, 0,18; <code>macro_factori.py</code>, '
            '<code>un document de lucru privat</code>, 19.11.2026). Numai descriere: ponderile scorului '
            'nu se schimbă.</p><ul>'
            '<li><b>Bursa americană (S&amp;P 500)</b> e singurul factor care ține la toate probele: în aceeași lună, '
            '+0,44 (fără 2020, +0,30), și anunță luna următoare (+0,27; fără 2020, +0,21).</li>'
            '<li><b>Indicele fricii (VIX)</b> merge cu BET-ul pe dos (−0,34 pe luni), dar fără 2020 cade sub prag '
            '(−0,16): legătura stă mai ales pe criza COVID.</li>'
            '<li><b>Petrolul (Brent)</b>: BET urcă odată cu el (+0,31), invers decât regula scorului; fără 2020, '
            'legătura dispare (+0,06).</li>'
            '<li><b>Dobânzile (BNR, BCE, Fed), inflația, PIB-ul și cursul pe luni</b> nu se deosebesc de zgomot. Nu '
            'înseamnă că nu contează: o dobândă se simte în preț pe ani, iar piața se mișcă la așteptare, nu la '
            'decizie (de aici M5, surpriza la BNR).</li></ul>')


def _la_s(n: int, text: str) -> str:
    """Legătura spre secțiunea pliată n a capitolului de pe „Analize”, care o și deschide."""
    return (f'<a href="#s{n}" onclick="var d=document.getElementById(\'s{n}\'); if (d) d.open=true">{_e(text)}</a>')


def _luni(n: int) -> str:
    """„118 luni”, „120 de luni”: „de” de la 20 în sus, afară de 101–119 ș.a.m.d."""
    return f"{n} de luni" if n % 100 >= 20 or (n >= 100 and n % 100 == 0) else f"{n} luni"


def _cu_cod(text: str) -> str:
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", _e(text))


def _reguli_rr() -> tuple:
    """Rândurile scorului fundamental, numai pentru reguli, ponderi și secțiuni (aceleași pe orice firmă; ca în
    Manual, `_reguli_fundamental`)."""
    from mymoneylab import fundamental_scor as fs
    prima = next(s for s in fs.FIRME if s in fs.EDITII and fs.CIFRE[s].get("familia") not in (fs.BANCA, fs.FOND))
    return fs.FIRME[prima](fs.EDITII[prima])


def html_fundamental_general() -> str:
    """„Analize” → Fundamentală, numai generală (planul fundamental, pasul 6, 19.11.2026; modelul, pasul 6 macro): sus,
    pe scurt, la ce ne uităm, în ordinea importanței, cu P/BV în față (autorul, la pasul 4); bursa întreagă, acum; grila
    scorului (regula, ponderea, numele standard, de unde vine cifra, baza, evenimentele care o schimbă); cât contează
    fiecare rând, ca descriere; cele 11 secțiuni, pliate, din același text ca Manualul. Nicio firmă."""
    from mymoneylab import bursa_intreaga as bi
    c = manual.CAPITOLE["fundamentala"]
    sectiuni = "".join(
        f'<details class="sectiune" id="s{i}"><summary>{i}. {_e(s.titlu)}</summary>{"".join(corp_sectiune(s))}'
        '</details>' for i, s in enumerate(c.sectiuni, 1))
    bursa = bi.incarca()
    return (html_pe_scurt_fundamental(c, bursa) + html_bursa_intreaga(bursa, date.today())
            + html_grila_fundamental() + html_cat_conteaza_fundamental()
            + '<p class="nota">Exercițiu, netestat: regulile, pragurile, treptele și ponderile scorului sunt alese, nu '
              'încercate pe trecut; scorul final (macro + fundamental) n-a trecut proba pe istoric.</p>'
            + f'<h2 id="sectiuni">Secțiunile, în ordinea importanței</h2><p>Aceleași ca în <a href="/manual?capitol='
              f'fundamentala">capitolul fundamental din Manual</a>; un clic deschide una.</p>{sectiuni}')


def html_pe_scurt_fundamental(c, bursa: dict) -> str:
    """Sus, pe scurt: ce întreabă analiza, P/BV în față (ce s-a văzut pe trecut, din intro-ul capitolului, un singur
    text; P/BV-ul bursei întregi, acum) și secțiunile în ordinea importanței, cu rândurile scorului din fiecare."""
    from mymoneylab import bursa_intreaga as bi, fundamental_scor as fs, macro_la_zi as mz, urmeaza as u
    trecut = next(x for x in c.intro if x.startswith("Ce s-a văzut pe trecut"))
    luni = bursa.get("luni") or {}
    acum = sinteza = ""
    if luni:
        a = bi.acum(luni, None)
        l = a["luna"]
        acum = (f' Pe bursa întreagă, la sfârșitul lui {mz.LUNI[int(l[5:7]) - 1]} {l[:4]}: P/BV {bi._n(a["pbv"]["acum"])}, '
                f'față de {bi._n(a["pbv"]["mediana"])} cât e de obicei (mediana pe {_luni(a["luni"])}); '
                '<a href="#bursa">mai jos</a>.')
        p = a["pbv"]
        scump = "scumpă" if p["acum"] > p["mediana"] else "ieftină"
        sinteza = (f'<p>Pe scurt, la sfârșitul lui {mz.LUNI[int(l[5:7]) - 1]} {l[:4]} (ultimul buletin BVB). Pe '
                   f'cifrele firmelor, bursa întreagă e {scump} față de istoria ei: plătești {bi._n(p["acum"])} lei pentru '
                   f'fiecare leu de avere netă a firmelor (P/BV), față de {bi._n(p["mediana"])} cât e de obicei; în '
                   f'{p["mai_ieftin"]} din ultimele {_luni(a["luni"])} a fost mai ieftină decât acum. Pe trecut, pe BVB, prețul mic față '
                   'de avere a fost cel mai limpede semn bun; rentabilitatea mare (ROE) a mers invers (<a href="#cat-'
                   'conteaza">mai jos</a>). Descriere, nu recomandare.</p>')
    rr = _reguli_rr()
    pe_sect = {a: (l, m) for l, _, a, _, m in fs.pe_sectiuni(rr)}
    def randuri(i: int) -> str:
        if i not in pe_sect:
            return '<span class="gri">fără rânduri proprii în scor (se citește din documente, ca descriere)</span>'
        l, m = pe_sect[i]
        nr = [r.nr for r in rr if r.sectiune == l]
        return f'rândurile {u.intervale(nr)} ale scorului (<a href="#scor-{l}">{l}</a>, din maximum ±{m})'
    lista = "".join(f'<li>{_la_s(i, s.titlu)}: {randuri(i)}</li>' for i, s in enumerate(c.sectiuni, 1))
    return ('<h2 id="sinteza">Sinteza</h2>' + sinteza + f'<p>{_cu_legaturi(c.intro[0])}</p>'
            f'<p class="in-fata"><b>În față: P/BV, prețul față de averea netă.</b> {_cu_legaturi(trecut)}{acum}</p>'
            '<p>Secțiunile, în ordinea importanței (cea de sus schimbă cel mai mult decizia); o alarmă sus cântărește '
            f'mai mult decât un indicator bun jos:</p><ol>{lista}</ol>')


def html_bursa_intreaga(bursa: dict, azi: date) -> str:
    """Bursa întreagă, acum (pasul 4 al planului fundamental, ideea 1; `bursa_intreaga`): P/BV (în față), P/E și
    randamentul dividendului pe toată piața, față de istoria lor și de Fidelis-ul de referință, cu luna buletinului și
    „de reactualizat” după termen."""
    from mymoneylab import actiuni_fidelis, bursa_intreaga as bi, macro_la_zi as mz
    cap = '<h2 id="bursa">Bursa întreagă acum, pe cifrele firmelor</h2>'
    luni = bursa.get("luni") or {}
    if not luni:
        return (cap + '<p class="nota">Lipsește: fișierul nu e scris (<code>py -m mymoneylab.bursa_intreaga</code>, după '
                'buletinele lunare BVB).</p>')
    try:
        ref = actiuni_fidelis.referinta(azi, actiuni_fidelis.emisiuni())
    except (OSError, ValueError, KeyError):
        ref = None
    a = bi.acum(luni, ref.cupon if ref else None)
    n = bi._n
    luna = lambda l: f"{mz.LUNI[int(l[5:7]) - 1]} {l[:4]}"
    nume = (("pbv", "P/BV (prețul față de averea netă)"), ("pe", "P/E (prețul față de profit)"),
            ("dy", "randamentul dividendului, %"))
    corp = "".join(f'<tr><td>{"<b>" + _e(t) + "</b>" if k == "pbv" else _e(t)}</td><td class="pct"><b>{n(a[k]["acum"])}</b>'
                   f'</td><td class="pct">{n(a[k]["mediana"])}</td><td class="pct">{n(a[k]["min"])}</td>'
                   f'<td class="pct">{n(a[k]["max"])}</td><td>{a[k]["mai_ieftin"]} din {a["luni"]}</td></tr>'
                   for k, t in nume)
    pana = bi.pana_la(a["luna"])
    stare = (f'<span class="eroare">de reactualizat: buletinul pe luna următoare trebuia să apară până la '
             f'{_e(zi_ro(pana))}</span>' if azi > pana else f'<span class="plus">la zi până la {_e(zi_ro(pana))}</span>')
    fid = ""
    if ref:
        fid = (f'<p>Față de Fidelis: la 100 de lei puși pe bursă, firmele fac {n(a["ep"])} lei profit pe an (E/P = 100 / '
               f'P/E), iar Fidelis-ul de referință ({_e(ref.simbol)}, listat {ref.listare:%d.%m.%Y}) plătește '
               f'{n(ref.cupon)}: <b>{n(a["ep_fidelis"])}</b>. Din dividende vin {n(a["dy"]["acum"])} lei: '
               f'<b>{n(a["dy_fidelis"])}</b> din Fidelis.</p>')
    pe_cate = (f' (piața principală BVB: {a["firme"]} de firme în {_e(luna(a["luna"]))}, {a["firme_la_inceput"]} în '
               f'{_e(luna(a["de_la"]))}; cifrele le face BVB, pe toate firmele, nu noi pe o listă)'
               if a.get("firme") and a.get("firme_la_inceput") else "")
    return (cap + f'<p>Cât plătești acum pentru toată bursa{pe_cate}, față de ultimele {_luni(a["luni"])} '
            f'({_e(luna(a["de_la"]))} – {_e(luna(a["luna"]))}). Ieftin înseamnă P/BV și P/E mici, randament al dividendului mare. Cifra lunii '
            f'{_e(luna(a["luna"]))}: {stare}.</p>'
            '<table class="scor-macro"><tr><th></th><th>acum</th><th>mediana</th><th>cea mai mică</th>'
            f'<th>cea mai mare</th><th>luni mai ieftine decât acum</th></tr>{corp}</table>' + fid
            + '<p>Nu spune că bursa scade: spune cât plătești acum față de istorie. E aceeași întrebare ca M2 (acțiuni '
              'sau Fidelis), pe cifrele firmelor, nu pe macro; descriere, nu forecast.</p>'
              f'<p class="nota">Sursa: {_e(bursa.get("sursa", "buletinul lunar BVB"))}, citit '
              f'{_e(zi_ro(date.fromisoformat(bursa["citit"])) if bursa.get("citit") else "?")}'
            + (f'; sărite: {_e("; ".join(bursa["sarite"]))}' if bursa.get("sarite") else "")
            + '. BVB publică cifrele pe toată piața, nu pe BET, și nu scrie cum socotește P/E-ul pieței; P/BV și '
              'randamentul dividendului, numai pe firmele din România; o firmă mare care intră sau iese mută cifra. ' + " ".join(f'{_e(x)}.' for x in bi.SALTURI)
            + ' Se reface lunar, după buletin: <code>py -m mymoneylab.indici_bvb --zilnic date/cache/buletine-lunare-bvb'
              '</code>, apoi <code>py -m mymoneylab.bursa_intreaga</code>.</p>')


def html_grila_fundamental() -> str:
    """Grila scorului fundamental, pe orice firmă: cele 32 de rânduri, pe secțiuni, cu regula, ponderea („de la −3 la
    +3”), numele standard, de unde vine cifra („din date” sau „din documente”, `fundamental_scor.SURSA`), baza
    (`BAZA_GENERALA`) și evenimentele care o schimbă (`urmeaza.EVENIMENTE`); dedesubt, evenimentele, cu sursa lor."""
    from mymoneylab import fundamental_scor as fs, urmeaza as u
    rr = _reguli_rr()
    randuri = []
    for l, t, a, _, m in fs.pe_sectiuni(rr):
        randuri.append(f'<tr class="grup-scor" id="scor-{l}"><td colspan="6"><b>{l}. {_la_s(a, t)}</b> '
                       f'<span class="general">(secțiunea {a}; din maximum ±{m})</span></td></tr>')
        for r in (x for x in rr if x.sectiune == l):
            fel, de_unde = fs.SURSA[r.nr]
            acum = ('<br><span class="general">se dă numai pe „acum”: nu se poate reface pe anii trecuți</span>'
                    if r.doar_acum else "")
            randuri.append(
                f'<tr><td>{r.nr}</td><td>{_e(r.ce)}<br><span class="general">{_e(fs.STANDARD[r.nr])}</span></td>'
                f'<td>{_e(r.regula)}</td><td class="pct">de la −{r.pondere} la +{r.pondere}</td>'
                f'<td><b>{_e(fel)}</b>: {_e(de_unde)}<br><span class="general">baza: {_e(fs.BAZA_GENERALA[r.nr])}'
                f'</span>{acum}</td><td>{_e("; ".join(u.pe_rand(r.nr)))}</td></tr>')
    pe_fel = {f: [r for r in rr if fs.SURSA[r.nr][0] == f] for f in (fs.DIN_DATE, fs.NEADUSA, fs.DIN_DOCUMENTE)}
    fel = "; ".join(f"{f}, {len(x)} rânduri, {fs.maxim(x)} puncte" for f, x in pe_fel.items())
    total = (f'<tr class="total"><td colspan="3"><b>Scorul</b>: suma punctelor, din maximum ±{fs.maxim(rr)}</td>'
             f'<td class="pct"><b>±{fs.maxim(rr)}</b></td><td colspan="2">{_e(fel)}</td></tr>')
    ev = "".join(f'<tr><td>{_e(ce)}</td><td>{_e(u.intervale(nn))}</td><td>{_cu_cod(cum)}</td></tr>'
                 for ce, nn, cum in u.EVENIMENTE)
    # la bănci (familia „banca”: TLV, BRD; aprobat de autor, 25.11.2026, un document de lucru privat)
    rb = fs.reguli_banca(rr)
    vechi = {r.nr: r for r in rr}
    alt = [r for r in rb if r.nr in vechi and not r.nu_se_aplica and (r.ce, r.regula, r.pondere) != (
        vechi[r.nr].ce, vechi[r.nr].regula, vechi[r.nr].pondere)] + [r for r in rb if r.nr not in vechi]
    banci = "".join(
        f'<tr><td>{r.nr}</td><td>{_e(r.ce)}<br><span class="general">{_e(fs.STANDARD[r.nr])}</span></td>'
        f'<td>{_e(r.regula)}</td><td class="pct">de la −{r.pondere} la +{r.pondere}</td>'
        f'<td><b>{_e(fs.SURSA[r.nr][0])}</b>: {_e(fs.SURSA[r.nr][1] if r.nr > 32 else "ca la orice firmă")}</td></tr>'
        for r in alt)
    from dataclasses import replace
    nu = [r for r in rb if r.nu_se_aplica]
    lista_nu = "".join(f"<li>{r.nr}, {_e(r.ce.split(' (')[0])}: "
                       f"{_e(r.cifra.removeprefix('nu se aplică la o bancă: '))}</li>" for r in nu)
    maxim_banca = fs.maxim([replace(r, necitit=False) for r in rb])     # cu toate cifrele citite
    return ('<h2 id="scor">Grila scorului fundamental</h2>'
            '<p>Aceeași pe orice firmă: 32 de rânduri în 7 secțiuni. Pe fiecare, regula care dă punctul, cât de departe '
            'merge punctul (ponderea), numele standard în investiții, de unde vine cifra și ce eveniment o schimbă. '
            'Punctele pe o firmă stau pe pagina ei. Cum se citesc ponderea, scorul și baza, și ce rămâne afară: '
            '<a href="/manual?capitol=fundamentala#scor">capitolul fundamental, scorul</a>.</p>'
            '<table class="scor-macro fundamental"><tr><th>#</th><th>Ce urmărim</th><th>Regula</th>'
            '<th title="ponderea: punctul rândului merge de la minus pondere la plus pondere">pond.</th>'
            f'<th>De unde vine cifra</th><th>Se schimbă la</th></tr>{"".join(randuri)}{total}</table>'
            f'<p><b>Din date</b> înseamnă că aplicația o citește azi singură, pe orice firmă; <b>{_e(fs.NEADUSA)}</b>, că '
            'cifra e în formularul MF de pe bvb.ro (al companiei singure, deci numai la firmele fără filiale), dar codul '
            'n-o citește încă; <b>din documente</b>, că cere citirea raportului firmei, a ratingului sau a deciziilor.</p>'
            '<h3 id="evenimente">Evenimentele care schimbă rândurile</h3>'
            '<table class="scor-macro"><tr><th>Evenimentul</th><th>Rândurile</th><th>De unde se află</th></tr>'
            f'{ev}</table><p class="nota">Forecastul pe un raport se scrie înainte de publicare și se judecă după; '
            'ediția de dinainte a scorului rămâne, ca să se vadă ce s-a mutat. Pe fișa firmei, rândul „Urmează” spune '
            'ziua următorului raport și rândurile pe care le reface.</p>'
            '<h3 id="banci">La bănci</h3>'
            f'<p>O bancă trăiește din datorii: depozitele clienților sunt chiar marfa ei. De aceea {len(nu)} '
            'din cele 32 de rânduri nu se aplică (punct 0, în afara maximului, cu motivul: altceva decât „necitit”, '
            'fiindcă cifra n-are sens la o bancă), iar trei rânduri proprii le iau locul. Maximul la o bancă: '
            f'±{maxim_banca}; secțiunea D se numește „Capitalul”. Pragurile rândurilor 33–35 vin din EBA (<i>Risk '
            'Dashboard</i>, T2 2026, p. 3; testul de rezistență 2025), nu din cifrele băncilor; exercițiu, netestat '
            '(<code>un document de lucru privat</code>, aprobat de autor pe 25.11.2026).</p>'
            '<table class="scor-macro fundamental"><tr><th>#</th><th>Ce urmărim</th><th>Regula</th><th>pond.</th>'
            f'<th>De unde vine cifra</th></tr>{banci}</table>'
            f'<p class="nota">Nu se aplică la o bancă:</p><ul class="nota">{lista_nu}</ul>'
            + _grila_fonduri(rr))


def _grila_fonduri(rr: tuple) -> str:
    """„La fonduri”, sub „La bănci”, în grila scorului (familia „fond”: BET-FI; aprobat de autor, 25.11.2026,
    un document de lucru privat): rândurile schimbate și cele trei proprii, apoi lista celor care nu se
    aplică, cu motivul."""
    from dataclasses import replace
    from mymoneylab import fundamental_scor as fs
    rf = fs.reguli_fond(rr)
    vechi = {r.nr: r for r in rr}
    alt = [r for r in rf if r.nr in vechi and not r.nu_se_aplica and (r.ce, r.regula, r.pondere) != (
        vechi[r.nr].ce, vechi[r.nr].regula, vechi[r.nr].pondere)] + [r for r in rf if r.nr not in vechi]
    sursa = {**fs.SURSA, **fs.SURSA_FOND}
    randuri = "".join(
        f'<tr><td>{r.nr}</td><td>{_e(r.ce)}<br><span class="general">'
        f'{_e(fs.STANDARD_FOND.get(r.nr, fs.STANDARD[r.nr]))}</span></td>'
        f'<td>{_e(r.regula)}</td><td class="pct">de la −{r.pondere} la +{r.pondere}</td>'
        f'<td><b>{_e(sursa[r.nr][0])}</b>: {_e(sursa[r.nr][1])}</td></tr>' for r in alt)
    nu = [r for r in rf if r.nu_se_aplica]
    lista_nu = "".join(f"<li>{r.nr}, {_e(r.ce.split(' (')[0])}: "
                       f"{_e(r.cifra.removeprefix('nu se aplică la un fond: '))}</li>" for r in nu)
    maxim_fond = fs.maxim([replace(r, necitit=False) for r in rf])
    return ('<h3 id="fonduri">La fonduri</h3>'
            '<p>Un fond de investiții nu produce și nu vinde nimic: ține acțiuni la alte firme, iar „profitul” lui e mai '
            f'ales cât au crescut prețurile lor. De aceea {len(nu)} din cele 32 de rânduri nu se aplică (punct 0, în '
            'afara maximului, cu motivul), rentabilitatea se măsoară pe VUAN (averea pe o acțiune, raportată lunar), nu '
            'pe profitul din contabilitate, iar trei rânduri proprii le iau locul: discountul față de VUAN (cât plătești '
            'pe un leu din averea fondului), cât costă fondul pe an și averea pe acțiune față de bursă. Maximul la un '
            f'fond: ±{maxim_fond}. Pragurile vin din rândurile 14 și 17 ale scorului și din ESMA (<i>Costs and '
            'Performance of EU Retail Investment Products 2025</i>, p. 12 și p. 30), nu din cifrele fondurilor; '
            'exercițiu, netestat (<code>un document de lucru privat</code>, aprobat de autor pe '
            '25.11.2026).</p>'
            '<table class="scor-macro fundamental"><tr><th>#</th><th>Ce urmărim</th><th>Regula</th><th>pond.</th>'
            f'<th>De unde vine cifra</th></tr>{randuri}</table>'
            f'<p class="nota">Nu se aplică la un fond:</p><ul class="nota">{lista_nu}</ul>')


def html_cat_conteaza_fundamental() -> str:
    """Rezultatul pasului 4 al planului fundamental, ideea 2 (`fundamental_factori.py`, rulat o singură dată), ca
    descriere, cu P/BV în față: nu schimbă ponderile."""
    return ('<h2 id="cat-conteaza">Cât contează fiecare rând</h2><p>Pe cele 8 rânduri care se pot reface pe anii '
            'trecuți, cât s-a potrivit fiecare cu ce a urmat: titlurile cumpărabile ale jurnalului, la fiecare sfârșit de '
            'lună, 30.11.2018 – 31.10.2026 (1.476 de cazuri), cu câștigul net în 6 și în 12 luni (corelația de rang, de '
            'la −1 la +1: +1 = titlurile cu cifra cea mai bună după regulă au câștigat cel mai mult, în ordine; '
            '<code>fundamental_factori.py</code>, 19.11.2026). Numai descriere: ponderile scorului nu se schimbă.</p><ul>'
            '<li><b>P/BV sub mediana proprie (rândul 15)</b> e cel mai limpede semn: la 12 luni, 0,25, cu 52 de luni din '
            '66 pe plus; treimea cea mai ieftină a câștigat cu 10,8 puncte procentuale mai mult decât cea mai scumpă.</li>'
            '<li><b>E/P față de titlurile de stat (13)</b>, tot în sensul regulii, mai slab: 0,10, 54 de luni din 78, '
            '9,2 puncte.</li>'
            '<li><b>ROE-ul (28), invers decât regula</b>: firmele cu rentabilitatea cea mai mare au câștigat cel mai '
            'puțin (−0,19, numai 26 de luni din 78 pe plus, treimea de sus cu 14,2 puncte sub cea de jos).</li>'
            '<li><b>Randamentul dividendului (25)</b>: ordinea pe cifră, aproape zero; ca rând punctat, după punct '
            'negativ s-a câștigat mai mult (30,0% în 12 luni, față de 17,1%).</li>'
            '<li><b>Fără legătură care se vede</b>: creșterea profitului (1), P/E față de mediana proprie (14), '
            'datoriile (20), creșterea dividendului (27).</li></ul>'
            '<p class="nota">Cât e zgomot: cu ~15 titluri pe lună, corelația lunară se mișcă din întâmplare cu ±0,25, iar '
            'lunile se suprapun (la 12 luni, doar ~6–7 perioade independente); numai 15 și 28 ies peste zgomot, 13 la '
            'limită. E aceeași istorie pe care s-a judecat scorul, deci nu e probă: se judecă numai înainte, prin F1 '
            '(prețul față de profit și avere, în grup) și F4 (scorul întreg). Ce nu acoperă: cifrele companiei singure '
            '(formularele MF), nu ale grupului; 12 titluri fără formular; o singură perioadă de piață; celelalte 24 de '
            'rânduri nu se pot măsura așa.</p>')


def _md_scurt(text: str) -> str:
    """Un rând markdown scurt („**îngroșat**”, „`cod`”) ca HTML."""
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", _cu_cod(text))


def zi_bursa_inainte(azi: date) -> date | None:
    """Ziua de bursă de dinainte de azi: prețurile mai vechi decât ea sunt „de reactualizat”. None fără calendar."""
    try:
        cal = zile_bursa.incarca()
        zi = azi - timedelta(days=1)
        while not cal.lucratoare(zi):
            zi -= timedelta(days=1)
        return zi
    except (OSError, ValueError, KeyError):
        return None


def html_tehnic_general(azi: date | None = None) -> str:
    """„Analize” → Tehnică, numai generală (planul tehnic, pasul 6; refăcută pe înțeles, în stilul paginii Macro, după
    observațiile autorului din 20.11.2026): sinteza, în cuvinte; bursa întreagă acum, pe întrebări (ca starea pieței,
    M1); ce a arătat proba pe trecut, pe grupuri; intrarea și ieșirea; cele 10 întrebări, cu indicatorii, regula și
    de unde vin cifrele; întrebările pe larg, pliate, din același text ca Manualul. Nicio firmă."""
    from mymoneylab import piata_tehnic
    azi = azi or date.today()
    c = manual.CAPITOLE["tehnica"]
    sectiuni = "".join(
        f'<details class="sectiune" id="s{i}"><summary>{i}. {_e(s.titlu)}</summary>{"".join(corp_sectiune(s))}'
        '</details>' for i, s in enumerate(c.sectiuni, 1))
    try:
        piata = piata_tehnic.acum()
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, statistics.StatisticsError):
        piata = None
    return (html_sinteza_tehnic(c, piata, azi) + html_piata_tehnic(piata, azi, zi_bursa_inainte(azi))
            + html_grila_tehnic(c) + html_cat_conteaza_tehnic(c) + html_intrare_iesire_general()
            + '<p class="nota">Exercițiu, netestat: pragurile de la „ce e bine, ce e semnal de alarmă” sunt repere ale '
              'meseriei, nu reguli încercate pe BVB; scorul tehnic și regula de intrare și ieșire n-au trecut proba pe '
              'trecut, deci semnele stau fără puncte.</p>'
            + f'<h2 id="sectiuni">Secțiunile, în ordinea probelor</h2><p>Cele 10 întrebări, pe larg, aceleași ca în '
              f'<a href="/manual?capitol=tehnica">capitolul tehnic din Manual</a>: fiecare indicator explicat în cuvinte, '
              f'cu regula și formula; un clic deschide una.</p>{sectiuni}')


def _seriile(p) -> tuple:
    """(ETF-ul pe BET, BET) din `piata_tehnic.Piata`; oricare poate lipsi."""
    etf = next((s for s in p.serii if s.nume != "BET"), None) if p else None
    bet = next((s for s in p.serii if s.nume == "BET"), None) if p else None
    return etf, bet


_DIRECTIA = {"urcare": "urcă", "coborâre": "coboară", "fără direcție": "fără direcție"}


def text_piata_tehnic(p) -> str:
    """Bursa întreagă, acum, într-un paragraf, din cifre (după reguli, nu scris de mână): direcția pe termen lung,
    anul, ultimele 3 luni, cât e sub vârf, cât de largă e urcarea. Gol fără date."""
    from mymoneylab import tehnic
    etf, bet = _seriile(p)
    s = etf or bet
    if not s:
        return ""
    _p = lambda x: tehnic._p(abs(x))[1:]
    nume = ("Bursa (ETF-ul pe BET, cu dividende" if s is etf else "Bursa (BET") + f", la {zi_ro(s.zi)})"
    dir_ = {"urcare": "urcă pe termen lung", "coborâre": "coboară pe termen lung"}.get(s.trend,
                                                                                  "n-are o direcție pe termen lung")
    t = [f"{nume} {dir_}" + (f": în ultimul an a {'câștigat' if s.r12 >= 0 else 'pierdut'} {_p(s.r12)}."
                             if s.r12 is not None else ".")]
    if s.r3 is not None:
        insa = " însă" if (s.r3 < 0) == (s.trend == "urcare") else ""
        t.append(f"În ultimele 3 luni a {'urcat' if s.r3 >= 0 else 'scăzut'}{insa} cu {_p(s.r3)} și e cu "
                 f"{_p(s.valoare / s.varf - 1)} sub cel mai sus punct, din {zi_ro(s.zi_varf)}.")
    peste, tot = p.latimea
    if tot:
        t.append(f"Urcarea e {'largă' if peste * 2 > tot else 'îngustă'}: {peste} din {tot} "
                 f"{'de ' if tot % 100 >= 20 or tot % 100 == 0 else ''}titluri sunt peste media lor pe 200 de zile.")
    return " ".join(t)


def html_sinteza_tehnic(c, p, azi: date) -> str:
    """Sus, ca la Macro: pe scurt, acum (bursa, din cifre); ce a arătat proba pe trecut; ce urmărește analiza."""
    acum = text_piata_tehnic(p)
    return ('<h2 id="sinteza">Sinteza</h2>'
            + (f'<p>Pe scurt, la {_e(zi_ro(azi))}. {_e(acum)} Detaliile, <a href="#piata">mai jos</a>.</p>' if acum
               else "")
            + '<p>Ce a arătat proba pe trecut. Am verificat 20 de semne ale analizei tehnice pe 21 de acțiuni de la BVB, '
              'în fiecare zi din 2017 până în 2026: cât ar fi câștigat în trei luni cine cumpăra în zilele cu semnul, '
              'față de celelalte zile. Adunate într-un scor, semnele n-au ajutat. Luate pe rând, pe bursa noastră a '
              'mers mai bine să cumperi după ce un titlu a coborât prea repede (cel mai limpede: RSI sub 30) decât după '
              'ce a urcat: semnele de tipul „urcă, ține-te de el” au încurcat, invers decât spun studiile. Nici regula '
              'de intrare și ieșire n-a trecut proba. De aceea analiza tehnică stă aici ca descriere, fără puncte; '
              'ideile se judecă numai pe ce urmează, prin forecasturile T1–T4 (<a href="#cat-conteaza">semn cu '
              'semn</a>).</p>'
            + f'<p>{_cu_legaturi(c.intro[0])} {_cu_legaturi(c.intro[1])} Lista lor, cu ce urmărește fiecare: '
              '<a href="#grila">mai jos</a>. Descriere, nu recomandare.</p>')


def html_piata_tehnic(p, azi: date, zi_bursa: date | None) -> str:
    """Bursa întreagă, acum, pe prețuri (pasul 4 al planului tehnic, ideea 1; `piata_tehnic`), ca starea pieței de pe
    Macro: întrebarea, răspunsul de acum, cum se hotărăște, cifrele. Seria de bază e ETF-ul pe BET, cu dividende, zilnic;
    BET (fără dividende, din buletinul lunar) stă alături. „De reactualizat”: BET mai vechi de `BET_VECHI` zile (ca pe
    fișă); ETF-ul și lățimea, când ultima ședință e mai veche decât ziua de bursă de dinainte de azi."""
    from mymoneylab import analiza_tehnica as at, tehnic
    cap = '<h2 id="piata">Bursa întreagă acum, pe prețuri</h2>'
    etf, bet = _seriile(p)
    s = etf or bet
    if not s:
        return cap + '<p class="nota">Lipsește: nici BET, nici ETF-ul pe BET nu sunt în date.</p>'
    _p, _n = tehnic._p, tehnic._n
    z = lambda x: _n(x, 0 if x >= 1000 else 2)

    def stare(x) -> str:
        if x.nume == "BET":
            pana = x.zi + timedelta(days=at.BET_VECHI)
            return (f'<span class="eroare">de reactualizat: termenul a trecut pe {_e(zi_ro(pana))}</span>' if azi > pana
                    else f'<span class="plus">la zi până la {_e(zi_ro(pana))}</span>')
        if zi_bursa and x.zi < zi_bursa:
            return f'<span class="eroare">de reactualizat: ziua de bursă de dinainte de azi e {_e(zi_ro(zi_bursa))}</span>'
        return '<span class="plus">la zi</span>'
    n_s = lambda x: "TVBETETF" if x is etf else "BET"
    opt = lambda x: _p(x) if x is not None else "—"
    alt = lambda f: f"; BET: {f(bet)}" if (s is etf and bet) else ""
    sapt = lambda x: (f"{_e(_DIRECTIA[x.saptamani[0]])}, {_p(x.saptamani[2] / x.saptamani[3] - 1)} față de media pe 40 "
                      "de săptămâni") if x.saptamani else "—"
    randuri = [
        ("Bursa urcă sau coboară pe termen lung?", _DIRECTIA[s.trend],
         "prețul față de media lui pe ultimele 200 de zile de bursă (cam 10 luni). Peste medie, cu media în creștere "
         "față de acum o lună: „urcă”; sub medie, cu media în scădere: „coboară”; altfel, „fără direcție”. E regula "
         "primei întrebări, aplicată pe toată bursa.",
         f"{n_s(s)}: {z(s.valoare)}, {_p(s.valoare / s.ma200 - 1)} față de media de {z(s.ma200)} (acum o lună, "
         f"{z(s.ma200_inainte)})" + alt(lambda b: f"{_p(b.valoare / b.ma200 - 1)} față de media lui, "
                                                  f"„{_DIRECTIA[b.trend]}”")),
        ("Și privită de mai departe, pe săptămâni?", _DIRECTIA[s.saptamani[0]] if s.saptamani else "—",
         "aceeași regulă pe prețul de la sfârșitul fiecărei săptămâni, cu media pe 40 de săptămâni (tot cam 10 luni): "
         "o a doua privire, pe care câteva zile nu o mută.",
         f"{n_s(s)}: {sapt(s)}" + alt(sapt)),
        ("Cât a urcat în ultimul an?", opt(s.r12),
         "cât a câștigat cine a cumpărat acum 12 luni; alături, fără ultima lună (impulsul 12−1, a doua întrebare), "
         "fiindcă pe o lună prețurile tind să se întoarcă.",
         f"{n_s(s)}: {opt(s.r12)}; fără ultima lună, {opt(s.impuls_12_1)}"
         + alt(lambda b: f"{opt(b.r12)} (fără dividende)")),
        ("Dar în ultimele 3 luni?", opt(s.r3), "același lucru, pe 3 luni: arată dacă urcarea mai ține.",
         f"{n_s(s)}: {opt(s.r3)}" + alt(lambda b: opt(b.r3))),
        ("Cât e sub cel mai sus punct?", _p(s.valoare / s.varf - 1),
         "cât e prețul de azi sub cel mai mare preț atins, în tot istoricul avut (din noiembrie 2016).",
         f"{n_s(s)}: vârful, {z(s.varf)}, pe {_e(zi_ro(s.zi_varf))}"
         + alt(lambda b: f"{_p(b.valoare / b.varf - 1)} sub vârful din {_e(zi_ro(b.zi_varf))}")),
    ]
    peste, tot = p.latimea
    if p.avansuri and tot:
        zi, sus, jos, la_fel = p.avansuri
        vechi = (f'<br><span class="eroare">de reactualizat: ziua de bursă de dinainte de azi e '
                 f'{_e(zi_ro(zi_bursa))}</span>' if zi_bursa and zi < zi_bursa else "")
        randuri.append(("Urcă multe titluri sau doar câteva?", f"{peste} din {tot}",
                        "câte titluri de la BVB stau peste propria medie pe 200 de zile (lățimea bursei); peste "
                        "jumătate înseamnă că urcarea e largă, nu sprijinită pe câteva firme mari.",
                        f"{round(peste * 100 / tot)} din 100; în ultima zi de bursă ({_e(zi_ro(zi))}), {sus} au urcat, "
                        f"{jos} au coborât, {la_fel} au rămas la fel{vechi}"))
    corp = "".join(f'<tr><td>{_e(q)}</td><td><b>{_e(a)}</b></td><td>{_e(cum)}</td><td>{cifre}</td></tr>'
                   for q, a, cum, cifre in randuri)
    serii = (f'TVBETETF (fondul care copiază BET, cu dividendele adunate), la {_e(zi_ro(etf.zi))}: {stare(etf)}'
             if etf else "")
    if bet:
        serii += ("; " if serii else "") + (f'BET (indicele celor mai mari firme, fără dividende, din buletinul lunar '
                                            f'bvb.ro), la {_e(zi_ro(bet.zi))}: {stare(bet)}')
    return (cap + '<p>Încotro merge toată bursa de la București, numai din prețuri, în câteva întrebări, fiecare cu '
            'răspunsul de acum, cum se hotărăște și cifrele. Când toată bursa coboară, cele mai multe acțiuni coboară '
            f'cu ea, oricât de bune ar fi. Cifrele: {serii}.</p>'
            '<table class="scor-macro"><tr><th>Întrebarea</th><th>Acum</th><th>Cum se hotărăște</th>'
            f'<th>Cifrele de acum</th></tr>{corp}</table>'
            f'<p>{_e(text_piata_tehnic(p))} Descriere, nu semnal: pe BVB, în 2017–2026, a cumpăra când toată bursa '
            'urca n-a adus mai mult, ba chiar mai puțin (<a href="#cat-conteaza">mai jos</a>, semnele P1 și P2).</p>'
            '<p class="nota">BET scade în fiecare zi ex-dividend a firmelor mari (firma a dat bani din ea), de aceea '
            'seria de bază e ETF-ul, cu dividendele adunate; BET vine din buletinul lunar bvb.ro, deci cu până la o '
            'lună și jumătate în urmă. Sursa: <code>py -m mymoneylab.piata_tehnic</code>.</p>')


def html_cat_conteaza_tehnic(c) -> str:
    """Ce a arătat proba scorului tehnic, semn cu semn (pasul 4 al planului tehnic, ideea 2; `analiza_tehnica.PROBA`,
    din singura rulare, 17.11.2026), pe înțeles și pe grupuri (`GRUPURI_PROBA`): numai descriere, nu schimbă nimic."""
    from mymoneylab import analiza_tehnica as at, scor_tehnic as st
    pp = lambda x: f"{x:+.1f}".replace(".", ",").replace("-", "−").replace("+0,0", "0,0")
    d = lambda x: f"<b>{pp(x)}</b>" if abs(x) >= at.ZGOMOT else pp(x)
    rand = {x[0]: x for x in at.PROBA}
    rr = []
    for titlu, cum, coduri in at.GRUPURI_PROBA:
        rr.append(f'<tr class="grup-scor"><td colspan="5"><b>{_e(titlu)}</b> <span class="general">({_e(cum)})'
                  '</span></td></tr>')
        for k in coduri:
            f = st.COD[k].familie
            rr.append(f'<tr><td>{k}</td><td>{_e(at.SEMNE_PE_INTELES[k])}</td>'
                      f'<td>{_la_s(f, c.sectiuni[f - 1].titlu.split(":")[0])}</td>'
                      f'<td class="nr">{d(rand[k][2])}</td><td class="nr">{d(rand[k][3])}</td></tr>')
    return ('<h2 id="cat-conteaza">Cât contează fiecare semn</h2>'
            '<p>Ce am verificat: pe 21 de acțiuni de la BVB, în fiecare zi, ce spunea fiecare din 20 de semne și cât ar '
            'fi câștigat în următoarele trei luni cine cumpăra atunci. Cifra din tabel: cu câte puncte procentuale s-a '
            'câștigat mai mult după zilele în care semnul spunea „bine” decât după cele în care spunea „rău” (de la 5% '
            'la 8% sunt 3 puncte). Plus înseamnă că semnul a ajutat; minus, că a încurcat. Exemplu: RSI sub 30, +3,6 pe '
            '2022–2026: cine cumpăra în zilele cu RSI sub 30 a câștigat în trei luni cu 3,6 puncte mai mult decât cine '
            'cumpăra în zilele cu RSI peste 70.</p>'
            '<p>De ce două perioade: semnele s-au ales pe 2017–2021 și s-au judecat pe 2022–2026, ani pe care alegerea '
            'nu i-a văzut. Un semn care ține pe amândouă e mai greu de pus pe seama norocului. Îngroșat: cel puțin '
            f'{pp(at.ZGOMOT)[1:]} puncte, peste ce poate face întâmplarea.</p>'
            '<table class="scor-macro"><tr><th>#</th><th>Semnul (ce spune că e bine)</th><th>Întrebarea</th>'
            f'<th>2017–2021</th><th>2022–2026</th></tr>{"".join(rr)}</table>'
            '<p class="nota">Numai descriere, din singura rulare a probei (17.11.2026, <code>scor_tehnic.py</code>); '
            'nimic nu se schimbă după ea: ar fi o alegere făcută după ce am văzut rezultatul. „Toată bursa în urcare” '
            'și „60 din 100 de titluri peste medie” sunt aceleași pentru toate titlurile într-o zi, deci miile lor de '
            'zile vin din câteva perioade de piață. Ce nu acoperă: lista de azi a titlurilor; zilele care se '
            'suprapun; un singur istoric, 2017–2026. Codurile T1–T4 de aici sunt semnele trendului, nu forecasturile '
            'T1–T4 de mai jos.</p>')


def html_intrare_iesire_general() -> str:
    """Regula de intrare și de ieșire, cu verdictul probei (același text ca secțiunea 11 a analizei pe o firmă)."""
    from mymoneylab import analiza_tehnica as at
    return ('<h2 id="intrare-iesire">Intrarea și ieșirea</h2>'
            '<p>La ce preț să cumperi și la ce preț să vinzi, din prețurile trecute (întrebarea ta din 17.11.2026).</p>'
            f'<p>{_md_scurt(at.REGULA_II)}</p><p>{_md_scurt(at.VERDICT_II)}</p>'
            '<p>Pe pagina unei firme, regula arată azi unde sunt suportul, pragul și rezistențele, ca exercițiu: unde '
            'sunt prețurile, nu când să cumperi.</p>')


def html_grila_tehnic(c) -> str:
    """Cele 10 întrebări, pe orice firmă (`analiza_tehnica.GRILA`): ce urmărește fiecare, indicatorii cu numele
    standard, regula (din capitol, același text), de unde vin cifrele, ce le schimbă și când sunt vechi."""
    from mymoneylab import analiza_tehnica as at
    rr = "".join(
        f'<tr><td>{g.familia}</td><td>{_la_s(g.familia, c.sectiuni[g.familia - 1].titlu)}<br>'
        f'<span class="general">indicatorii: {_e(g.indicatori)}</span></td>'
        f'<td>{"; ".join(_e(x) for x in c.sectiuni[g.familia - 1].semnale)}</td><td>{_cu_cod(g.de_unde)}</td>'
        f'<td>{_e(g.se_schimba)}' + (f'<br><span class="general">vechi când: {_cu_cod(g.vechi)}</span>'
                                     if g.vechi != "—" else "") + '</td></tr>' for g in at.GRILA)
    return ('<h2 id="grila">Cele 10 întrebări: ce urmărim și de unde vin cifrele</h2>'
            '<p>Aceleași pe orice firmă. La fiecare întrebare: indicatorii care îi răspund (un indicator e o cifră '
            'socotită după o formulă din prețurile trecute; numele lor standard, în gri), regula meseriei (ce e bine, '
            'ce e semnal de alarmă), de unde vin cifrele și ce le schimbă. Totul vine din prețul zilnic, din dividende '
            'și din BET, deci se reface singur pe orice titlu, fără documente; cifrele pe o firmă stau pe pagina ei, '
            'scrise de program la fiecare deschidere. În cărțile de analiză tehnică, întrebările acestea se numesc '
            '„familii” de indicatori.</p>'
            '<table class="scor-macro"><tr><th>#</th><th>Întrebarea și indicatorii</th><th>Regula (reper, nu probă)</th>'
            f'<th>De unde vin cifrele</th><th>Se schimbă la</th></tr>{rr}</table>')


def coloane_macro(azi: date) -> tuple:
    """Coloanele scorului macro, cu ziua lângă „acum” (autorul, 19.11.2026: „ca să nu ia cineva o cifră și să fie
    veche și să creadă că e de acum”)."""
    from mymoneylab import macro_scor as m
    return tuple(f"acum, la {zi_ro(azi)}" if c == "acum" else c for c in m.COLOANE)


def _motiv_vechi(c) -> str:
    return c.motiv or f"termenul a trecut pe {zi_ro(c.pana_la)}"


def html_cifre_macro(ff, cc: dict, azi: date) -> str:
    """Cifrele coloanei „acum” a scorului macro (planul macro, pasul 2): pe fiecare, ziua ei, cum vine (singură,
    seara, sau de mână), ziua citirii, până când e la zi și, după termen, „de reactualizat”, cu motivul. Dedesubt,
    prognozele pe trimestre și cifrele din secțiunile capitolului, cu termenul lor."""
    from mymoneylab import macro_la_zi as mz, macro_scor as m
    stiri = _stiri_pe_randuri(azi)
    rr = []
    for f in ff:
        c = cc[f.ce]
        vechi = c.de_reactualizat(azi)
        stire = "".join(f'<br><span class="stire">știre pe {_e(zi_ro(date.fromisoformat(z)))}: „{_e(titlu)}”; '
                        f'{_e(_lamurire(z, titlu) or "de verificat")}</span>' for z, titlu in stiri.get(f.ce, ()))
        stare = (f'<td class="vechi">de reactualizat: {_e(_motiv_vechi(c))}{stire}</td>' if vechi
                 else f'<td class="plus">la zi{stire}</td>')
        rr.append(f'<tr{" class=vechi" if vechi else ""}><td>{_e(f.ce)}</td><td>{_e(c.cifra)}</td><td>{_e(c.zi)}</td>'
                  f'<td>{"singură, seara" if c.singura else "de mână"}</td>'
                  f'<td>{_e(zi_ro(c.citit)) if c.citit else "—"}</td>'
                  f'<td>{_e(zi_ro(c.pana_la))} <span class="general">({_e(c.termen)})</span></td>{stare}</tr>')
    for ce, pana, termen in (mz.PROGNOZE, mz.SECTIUNI):
        vechi = azi > pana
        rr.append(f'<tr class="grup-scor{" vechi" if vechi else ""}"><td>{_e(ce)}</td><td colspan="2">ediția '
                  f'{_e(m.EDITIA)}</td><td>de mână</td><td>{_e(m.EDITIA)}</td>'
                  f'<td>{_e(zi_ro(pana))} <span class="general">({_e(termen)})</span></td>'
                  + (f'<td class="vechi">de reactualizat: termenul a trecut pe {_e(zi_ro(pana))}</td>' if vechi
                     else '<td class="plus">la zi</td>') + '</tr>')
    return (f'<h3 id="cifre">Cifrele scorului de acum: de când sunt și până când sunt la zi</h3>'
            f'<p><b>{_e(mz.pe_scurt(cc, azi))}.</b> Cele citite singure vin cu descărcarea de seară a acțiunilor '
            f'(19:15, reluări la 20:00 și 22:15) și sunt la zi cât au fost citite cel mult {mz.ZILE_CITIRE} zile în '
            'urmă și cifra nu e mai veche decât publică sursa de obicei; celelalte se refac de mână, la termenul lor. '
            '„De reactualizat”: cifra a trecut de termen sau sursa n-a prins încă o ședință din calendar.</p>'
            '<table class="scor-macro"><tr><th>Ce urmărim</th><th>Cifra acum</th><th>Ziua cifrei</th><th>Cum vine</th>'
            f'<th>Citită</th><th>La zi până la</th><th>Starea, la {_e(zi_ro(azi))}</th></tr>{"".join(rr)}</table>')


INTRO_FORECAST = ('<p>Un forecast e o prognoză scrisă înainte, ca să vedem după dacă a ieșit. Fiecare e o comparație '
                  'într-un grup sau o șansă, nu „prețul va fi X”; fiecare intră în jurnal cu planul scris înainte '
                  '(<code>docs/Jurnal-forecast.md</code>) și se judecă numai pe ce urmează. Până la prima judecată, '
                  'niciunul nu e semnal.</p>'
                  '<p><b>Două lucruri diferite.</b> <b>„Acum”</b> e ce spune forecastul pe cifrele cele mai noi: se '
                  'reface la fiecare deschidere și la „Actualizează cifrele”, de câte ori vrei. <b>Jurnalul</b> e '
                  'scrierea de la o dată fixă (cele mai multe, o dată pe lună), după care se judecă: acolo nu se '
                  'rescrie. Prognozele scrise zi de zi, pe aceeași lună înainte, ar fi aproape aceeași prognoză '
                  'numărată de 20 de ori, iar rezultatul ar părea mai sigur decât e.</p>')


# „pe scurt” pe fiecare analiză, la vedere; planul și jurnalul, pliate (pasul 3 al planului forecasturilor, 20.11.2026)
PE_SCURT_FORECAST = {
    "macro": "M2 ajută o decizie: banii noi, în acțiuni sau în Fidelis. M1 e starea pieței, în care citim celelalte; "
             "M4 verifică prognozele din scorul macro; M5 numără surprizele la BNR. Scrise: M2 și M4; primul rezultat, "
             "M4, la 31.12.2026.",
    "fundamentala": "F1, F4, E6 și E12 ajută la ales din grup sau la cumpărat. E6 și E12 sunt aceeași idee ca F1 (titlul "
                    "ieftin față de profit și avere), din jurnalul vechi: regula „ponderi egale” n-a trecut proba pe "
                    "istoric, jurnalul continuă și se judecă numai pe ce urmează. F2 spune dacă raportul iese mai bun "
                    "decât anul trecut, nu ce face prețul. F3, dividendul următor. Scrise: E6, E12 și F2 (trimestrul III "
                    "2026); F1, F3, F4, încă nescrise.",
    "tehnica": "T1 e starea titlului, în care citim celelalte; T2, intervalul de preț pe o lună (unde pui ordinul); T3, "
               "șansa de a-ți atinge PREȚ VÂNZARE; T4, puterea față de bursă și de domeniu. „Acum” al lor e pe fișa "
               "firmei; în jurnal, încă nescrise.",
}


def html_forecast_linia() -> str:
    """Linia de sus a paginii „Forecast”: fiecare forecast pe un rând, cu decizia la care ajută, ce spune acum și
    jurnalul (pasul 3 al planului forecasturilor, un document de lucru privat). Întâi stările (M1, T1)."""
    from mymoneylab import actiuni_fidelis, regim, pagina_analize as pa
    toate, sectiunea = pa.toate(), {f.cod: ce for ce, ff in pa.FORECASTURI.items() for f in ff}
    acum = {}
    try:
        r = regim.azi()
        acum["M1"] = f'<b>{_e(r.risc)} · {_e(r.directie)} · {_e(r.agitatie)}</b>'
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        acum["M1"] = "nu se poate socoti: lipsesc seriile (VIX sau TVBETETF)"
    try:
        acum["M2"] = ("; ".join(f'<b>{x["p"] * 100:.0f}%</b> în {x["luni"]} luni' for x in actiuni_fidelis.forecasturi())
                      + " (șansa ca bursa să aducă mai mult decât Fidelis-ul)")
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        acum["M2"] = "nu se poate socoti acum"
    acum["M4"] = "nu se reface: se scrie o dată pe ediția scorului macro"
    acum["M5"] = "se scrie în săptămâna dinaintea ședinței BNR"
    for ev, (zi, p, n_rep, n_reg) in pa.vechi_acum().items():
        acum[ev] = (f'scris {_e(zi_ro(date.fromisoformat(zi)))}: <b>{p * 100:.0f}%</b> pe toate cele {n_rep} titluri '
                    f'(reperul naiv); regula, pe {n_reg}, n-a trecut proba pe istoric' if p is not None else "—")
    pf = pa.pe_firme()
    jud = sum(f.iesit is not None for f in pf)
    acum["F2"] = (f'trimestrul III 2026: {len(pf)} firme scrise, {jud} judecate; '
                  '<a href="#pe-firme">pe firme</a>') if pf else "nimic scris încă"
    pe_fisa = 'pe <a href="/actiuni?simbol=TGN">fișa firmei</a> (azi, TGN); pe grup, în „Locul în grup”, sub tabelul indicelui'
    rr = []
    for cod in pa.LINIA:
        f = toate[cod]
        rr.append(f'<tr><td><b><a href="#{sectiunea[cod]}">{_e(cod)}</a></b></td>'
                  f'<td title="se judecă: {_e(f.se_judeca)}">{_e(f.nume)}</td><td>{_e(pa.DECIZII[cod])}</td>'
                  f'<td>{acum.get(cod, pe_fisa)}</td><td>{_e(pa.stare(f))}</td></tr>')
    return ('<h2 id="acum">Fiecare forecast pe un rând, acum</h2><p>Ce spune fiecare forecast azi, la ce decizie '
            'ajută și cât s-a scris în jurnal; codul duce la secțiunea lui, mai jos.</p><table class="scor-macro"><tr>'
            '<th></th><th>Forecastul</th><th>La ce decizie ajută</th><th>Ce spune acum</th><th>Jurnalul</th></tr>'
            f'{"".join(rr)}</table>')


def html_sinteza_forecast() -> str:
    """„Sinteza” paginii „Forecast”, în cuvinte, ca la cele trei analize (ordinea autorului, 21.11.2026: „Forecast”
    refăcută ca analizele): ce e un forecast, câte sunt și la ce ajută, ce spun azi M1 și M2, câte s-au judecat."""
    from mymoneylab import actiuni_fidelis, regim, pagina_analize as pa
    try:
        r = regim.azi()
        m1 = (f"Starea pieței (M1) e azi „{_e(r.risc)} · {_e(r.directie)} · {_e(r.agitatie)}”: e starea în care se "
              "citesc celelalte, nu un semnal. ")
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        m1 = ""
    try:
        m2 = ("Acțiuni sau Fidelis (M2): șansa ca bursa, cu dividende, să aducă mai mult decât Fidelis-ul de referință e "
              + " și ".join(f'{x["p"] * 100:.0f}% în {x["luni"]} luni' for x in actiuni_fidelis.forecasturi()) + ". ")
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        m2 = ""
    pf = pa.pe_firme()
    jud = sum(f.iesit is not None for f in pf)
    judecate = (f"Judecate până acum: {jud} {'caz' if jud == 1 else 'cazuri'} F2 (trimestrul III 2026), informație, nu verdict."
                if jud else "Niciunul nu e judecat încă.")
    return ('<h2 id="sinteza">Sinteza</h2>'
            f'<p><b>Pe scurt.</b> Un forecast e o prognoză scrisă înainte, ca să vedem după dacă a ieșit: o comparație '
            f'într-un grup sau o șansă, nu „prețul va fi X”. Sunt {len(pa.LINIA)}. Nouă ajută o decizie: ce cumpăr, ce '
            'aleg din grup, acțiuni sau Fidelis, unde pun ordinul. Patru sunt condiții sau verificări (M1, T1, M4, '
            f'M5); F2 spune numai dacă raportul iese bun.</p><p>{m1}{m2}{judecate} Până la prima judecată, niciunul nu e '
            'semnal de cumpărare sau de vânzare. Se judecă cu costurile incluse și numai pe ce s-a scris înainte; ce s-a '
            'socotit pe istoric stă separat, ca informație. Exercițiu, netestat.</p>')


def html_judecate_forecast() -> str:
    """„Cât au nimerit până acum”, locul lui „cât contează” de la analize: starea jurnalului pe fiecare forecast
    început, din jurnal (nimic socotit aici)."""
    from mymoneylab import pagina_analize as pa
    toate = pa.toate()
    rr = [(cod, toate[cod], pa.stare(toate[cod])) for cod in pa.LINIA]
    incepute = [(c, f, s) for c, f, s in rr if not s.startswith(("neînceput", "nimic scris"))]
    tabel = "".join(f'<tr><td><b>{_e(c)}</b></td><td>{_e(f.nume)}</td><td>{_e(s)}</td><td>{_e(f.se_judeca)}</td></tr>'
                    for c, f, s in incepute)
    return ('<h2 id="judecate">Cât au nimerit până acum</h2><p>Un forecast se judecă abia după termenul lui, pe ce '
            f'a urmat. Din {len(rr)}, {len(incepute)} au rânduri în jurnal; celelalte încep la '
            'prima lor scriere.</p><table class="scor-macro"><tr><th></th><th>Forecastul</th><th>Jurnalul</th>'
            f'<th>Cum se judecă</th></tr>{tabel}</table><p class="nota">Numai ce s-a scris înainte; jurnalul nu se '
            'rescrie. Exercițiu, netestat.</p>')


def html_forecasturi(ce: str, titlu: str = "", nr: int = 0) -> str:
    """O analiză pe pagina „Forecast”, ca secțiune pliată, numerotată, ca secțiunile analizelor: „pe scurt”, apoi
    planul și jurnalul pe fiecare forecast."""
    from mymoneylab import pagina_analize as pa
    ff = pa.FORECASTURI[ce]
    rr = "".join(f'<tr><td><b>{MAN_COD.get(f.cod, _e(f.cod))}</b></td><td>{_e(f.nume)}</td><td>{_e(f.pe_inteles)}</td>'
                 f'<td>{_e(f.scriere) if f.scriere else "—"}</td><td>{_e(f.se_judeca)}</td><td>{_e(pa.stare(f))}</td></tr>'
                 for f in ff)
    nota = {"fundamentala": '<p class="nota">Planurile întregi: <code>docs/Jurnal-forecast.md</code>, „Planurile '
                            'F1–F4”. Măsurătoarea „cât contează fiecare rând” nu schimbă nimic în ele.</p>',
            "tehnica": '<p class="nota">Planurile întregi: <code>docs/Jurnal-forecast.md</code>, „Planurile T1–T4” (nu '
                       'sunt rândurile T1–T4 ale probei scorului tehnic). Măsurătoarea „cât contează fiecare semn” nu '
                       'schimbă nimic în ele.</p>'}.get(ce, "")
    tabel = ('<table class="scor-macro"><tr><th></th><th>Forecastul</th><th>Pe înțeles</th><th>Se scrie</th>'
             f'<th>Se judecă</th><th>Starea jurnalului</th></tr>{rr}</table>{nota}')
    return (f'<details class="sectiune" id="{ce}"><summary>{nr}. {_e(titlu or dict(pa.ANALIZE)[ce])}</summary>'
            f'<p><b>Pe scurt.</b> {_e(PE_SCURT_FORECAST[ce])}</p><h3>Planul și jurnalul, pe fiecare</h3>{tabel}'
            '</details>')


def html_forecast_acum() -> str:
    """„Acum”: ce spun M1 și M2 pe cifrele cele mai noi, lângă starea jurnalului (autorul, 20.11.2026: „forecasturile
    trebuie să le pot actualiza de câte ori doresc”; VIX „o ia razna și se schimbă rapid”). Nimic nu se scrie."""
    from mymoneylab import actiuni_fidelis, regim
    rr = []
    try:
        r = regim.azi()
        rr.append(f'<tr><td><b>M1</b></td><td>Regimul pieței</td><td><b>{_e(r.risc)} · {_e(r.directie)} · '
                  f'{_e(r.agitatie)}</b></td><td>VIX {_f(r.vix)} la {_e(zi_ro(date.fromisoformat(r.vix_zi)))} (pragul '
                  f'{_f(regim.PRAG_VIX)}: sub el, „caută risc”); TVBETETF {_f(r.pret)} la '
                  f'{_e(zi_ro(date.fromisoformat(r.zi)))}, media pe 200 de ședințe {_f(r.media)} (acum 20 de ședințe, '
                  f'{_f(r.media_inainte)}); volatilitatea {_f(r.volatilitate * 100, 1)}%, față de '
                  f'{_f(r.mediana_volatilitatii * 100, 1)}% de obicei</td><td>{_e(regim.stare())}</td></tr>')
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        rr.append('<tr><td><b>M1</b></td><td>Regimul pieței</td><td colspan="3">nu se poate socoti: lipsesc '
                  'seriile (VIX sau TVBETETF)</td></tr>')
    try:
        for x in actiuni_fidelis.forecasturi():
            ref = x["referinta"] or "Fidelis-ul de referință"
            rr.append(f'<tr><td><b>M2</b></td><td>Acțiuni sau Fidelis, {x["luni"]} luni</td><td><b>{x["p"] * 100:.0f}%'
                      f'</b> șansa ca BET cu dividende să aducă mai mult decât {_e(ref)} ({_f(x["cupon"])}%) până la '
                      f'{_e(zi_ro(date.fromisoformat(x["pana"])))}</td><td>de obicei {x["reper"] * 100:.0f}% '
                      f'({_e(x["reper_cazuri"])} de luni); scorul macro {_f(x["scor_macro"], 0, semn=True)}, „{_e(x["citire"])}”, din '
                      f'ediția {_e(x["editia_scorului"])}: se mișcă numai cu ediția</td>'
                      f'<td>{_e(actiuni_fidelis.stare())}</td></tr>')
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        rr.append('<tr><td><b>M2</b></td><td>Acțiuni sau Fidelis</td><td colspan="3">nu se poate socoti acum</td></tr>')
    return ('<p>Se reface la fiecare deschidere; nu se scrie în jurnal. Celelalte forecasturi (F, T) se scriu pe '
            'firme, la evenimentul lor; „acum” al lor vine pe fișa firmei.</p><table class="scor-macro"><tr><th></th>'
            '<th>Forecastul</th><th>Ce spune acum</th>'
            f'<th>Din cifrele</th><th>Jurnalul</th></tr>{"".join(rr)}</table>')


GRUPURI_FORECAST = ("BET-XT", "BET", "BET-NG", "BET-FI")   # BET, planul F pe BET (4.12.2026)
# F5 și F6, legate spre Manual de oriunde apar (autorul, 24.11.2026: „unde sunt explicațiile astea pentru cineva care
# vede prima oară F6?”): „Forecast”, „Pe grupuri”; „Locul în grup”, „Cum se citește”; fișa, „Forecasturile pe titlu”
MAN_F5 = '<a href="/manual?c=f_f5" title="Ce înseamnă: F5, clasamentul după cât de ieftină e firma">F5</a>'
MAN_F6 = '<a href="/manual?c=f_f6" title="Ce înseamnă: F6, modelul care învață din trecut">F6</a>'
MAN_F5_FOND = ('<a href="/manual?c=f_f5_fond" title="Ce înseamnă: F5-fond, locul fondurilor BET-FI după P/VUAN">'
               'F5-fond</a>')
MAN_COD = {"F5": MAN_F5, "F6": MAN_F6, "F5-fond": MAN_F5_FOND}
MAN_CITIRE = {"Clasamentul (F5)": f"Clasamentul ({MAN_F5})", "Modelul (F6)": f"Modelul ({MAN_F6})"}
_grupuri_forecast: dict = {}


def html_forecast_grupuri(nr: int = 0, componenta: dict | None = None, azi: date | None = None) -> str:
    """Pe grupuri (etapa G, pasul 6; un document de lucru privat, „Pasul 6”): pe fiecare grup, firmele cu
    F5 și F6 (locul între cele care se pot vinde, ca în jurnal), prețul obișnuit (pasul 4), conducerea în ultimele 12
    luni (pasul 2) și legătura la istoria firmei (pasul 1). Socotit o dată pe zi (`_grupuri_forecast`). Numai
    informație: exercițiu, netestat."""
    from mymoneylab import conducerea_c1 as c1, istoria_firmei, jurnal_grup, valoarea_corecta as vc
    azi = azi or date.today()
    if componenta is None and azi in _grupuri_forecast:
        return _grupuri_forecast[azi]
    ind = (componenta if componenta is not None else _componenta_indici()).get("indici", {})
    univ = set(istoria_firmei.universul())
    nume = nume_firme()
    tabele = []
    for g in GRUPURI_FORECAST:
        ss = fara_fonduri(g, ind.get(g, []))[0]   # fondurile, numai pe BET-FI (autorul, 4.12.2026)
        if not ss:
            continue
        linii = linii_indici(ss)
        capt = captive(linii)
        cc = cifre_grup(ss)
        gg = [s for s in ss if s in cc and s not in capt]
        fond = g == GRUP_FOND                 # fondurile: F5-fond pe P/VUAN, F6 nu se aplică (planul BET-FI, 2.12.2026)
        f5 = ({} if not gg else loc_grup.fond({s: cc[s] for s in gg})["F5-fond"] if fond
              else loc_grup.calculeaza({s: cc[s] for s in gg})["F5"])
        try:
            f6 = ({s: loc_grup.Loc(None, None, "nu se aplică la fonduri: F6 e învățat pe firme cu profit") for s in gg}
                  if fond else jurnal_grup.f6([s for s in gg if s in univ], azi))
        except (OSError, ValueError, KeyError, ArithmeticError):
            f6 = {}
        loc = lambda l: (f'<td data-f="{l.loc}" title="{_e(l.cum)}"><b>{l.loc} din {l.din}</b></td>'
                         if l is not None and l.loc is not None else
                         f'<td title="{_e(l.cum if l is not None else "fără cifre")}">—</td>')

        def valoare(s):
            if s not in univ:
                return '<td>—</td>'
            try:
                d = vc.pentru(s)
            except (OSError, ValueError, KeyError, StopIteration, ArithmeticError):
                return '<td>—</td>'
            pp = [f'{v.fel} {_lei(v.fata_de_azi, 0, True)}%' for v in (d["pe"], d["pbv"]) if v.valoare is not None]
            return f'<td>{" · ".join(pp) or "—"}</td>'

        def conducerea(s):
            d = c1.ultimele_12(s, azi) if s in univ else None
            if d is None:
                return '<td>—</td>'
            if not d["notificari"]:
                return '<td>nicio notificare</td>'
            return f'<td>{_lei(d["net"], 0, True)} lei ({d["cumparari"]} cump., {d["vanzari"]} vânz.)</td>'

        ordine = sorted(ss, key=lambda s: (s in capt, f5[s].loc if s in f5 and f5[s].loc else 99, ss.index(s)))
        rr = "".join(
            f'<tr><td><a href="/actiuni?simbol={quote(s)}"><b>{_e(s)}</b></a></td>'
            f'<td class="st">{_e(nume_scurt(nume.get(s) or "—"))}</td>'
            + ('<td colspan="2">greu de vândut: fără loc</td>' if s in capt else loc(f5.get(s)) + loc(f6.get(s)))
            + valoare(s) + conducerea(s)
            + (f'<td><a href="/actiuni?simbol={quote(s)}#istoria">istoria</a></td>' if s in univ else '<td>—</td>')
            + '</tr>' for s in ordine)
        tabele.append(f'<h3>{_e(g)}</h3>'
                      + (f'<p class="nota">La fonduri, {MAN_F5_FOND} (P/VUAN în grup și față de istorie); F6 nu se '
                         f'aplică. {_e(VERDICT_FOND)}</p>' if fond else '')
                      + f'<table class="scor-macro"><tr><th>Simbolul</th><th>Firma</th><th>{MAN_F5_FOND if fond else MAN_F5}</th>'
                      f'<th>{MAN_F6}</th><th>Prețul obișnuit față de azi</th><th>Conducerea, 12 luni (net)</th><th></th></tr>'
                      f'{rr}</table>')
    h = (f'<details class="sectiune" id="pe-grupuri"><summary>{nr}. Pe grupuri: tot ce avem pe fiecare firmă'
         '</summary><p>Pe fiecare grup, firmele în ordinea lui F5, cu F6 alături (locul între firmele care se pot vinde, ca '
         f'în jurnal; ce sunt, pe larg, cu un exemplu: {MAN_F5}, {MAN_F6}), prețul obișnuit (prețul la nivelul obișnuit al firmei, după P/E și după P/BV: peste 0% înseamnă '
         'că azi e mai ieftină decât de obicei), netul cumpărărilor conducerii în ultimele 12 luni și istoria firmei. '
         'Pe o firmă, totul pe larg, pe fișa ei.</p>' + "".join(tabele)
         + '<p class="nota">Cum se folosește: o dată pe lună, la decizie; o firmă sus la F5 și la F6, sub prețul ei '
         'obișnuit și fără vânzări ale conducerii, merită citită pe fișă. Exercițiu, netestat: F5 și F6 se judecă numai '
         'înainte, după 24 de date; conducerea n-a trecut proba pe trecut (C1); prețul obișnuit nu e o prognoză. Prețul '
         'obișnuit, conducerea și F6 se socotesc pe cele 33 ale etapei G (BET-XT și GREEN, OIL, PTR, RRC); pe celelalte, '
         '„—”.</p></details>')
    if componenta is None:
        _grupuri_forecast.clear()
        _grupuri_forecast[azi] = h
    return h


def html_forecast_pe_firme(nr: int = 0) -> str:
    """Forecasturile scrise pe firme (azi, F2 pe trimestrul III 2026, în jurnal P9, pe 15 firme din BET-XT), cu ce a
    ieșit; „pe scurt” la vedere, tabelul pliat. E6 și E12 (jurnalul vechi) au rândul lor la Fundamentală."""
    from mymoneylab import pagina_analize as pa
    rr = []
    for f in pa.pe_firme():
        sanse = "; ".join(f"{_e(REGULI_FORECAST.get(r, r))} {p * 100:.0f}%" for r, p in f.sanse)
        rez = ('<td>nejudecat încă</td>' if f.iesit is None else
               f'<td class="{"plus" if f.iesit else "minus"}">{"a ieșit peste" if f.iesit else "a ieșit sub"}</td>')
        rr.append(f'<tr><td><a href="/actiuni?simbol={_e(f.simbol)}">{_e(f.simbol)}</a></td>'
                  f'<td>{"F2 · trim. III 2026" if f.eveniment == "P9" else _e(f.eveniment)}</td>'
                  f'<td>{_e(zi_ro(date.fromisoformat(f.scris)))}</td>'
                  f'<td>{_e(zi_ro(date.fromisoformat(f.date_pana_la)))}</td><td>{sanse}</td>{rez}</tr>')
    pf = pa.pe_firme()
    jud = [f for f in pf if f.iesit is not None]
    return (f'<details class="sectiune" id="pe-firme"><summary>{nr}. Pe firme, scrise până acum</summary>'
            '<p><b>Pe scurt.</b> F2 pe trimestrul III 2026 (în '
            f'jurnal, codul P9): pe {len(pf)} firme, șansa ca profitul pe 9 luni 2026 să iasă peste cel pe 9 luni 2025, '
            'scrisă înaintea raportului; '
            + (f'{len(jud)} judecate, {sum(f.iesit for f in jud)} peste anul trecut' if jud else 'nejudecat încă')
            + '. Spune dacă raportul iese bun, nu ce face prețul: nu e semnal de cumpărare.</p>'
            + '<h3>Firmele, cu șansa și rezultatul</h3><p>Lângă regula „semestrul I” stă reperul naiv, regula simplă '
            'cu care se compară.</p><table class="scor-macro"><tr><th>Firma</th><th></th><th>Scris pe</th>'
            '<th>Cu datele până la</th><th>Șansa</th><th>Rezultatul</th></tr>' + "".join(rr) + '</table></details>')


def raspuns_forecasturi(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/forecasturi” (decizia autorului, 20.11.2026: forecasturile ies din cele trei analize,
    într-o pagină a lor, ușor de consultat). `?actualizeaza=acum`: aduce din nou seriile macro (VIX, S&P 500, petrolul,
    dobânzile; `serii_macro.actualizeaza`), ca descărcarea de seară, și reface „Acum”."""
    from mymoneylab import serii_macro
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    mesaj = ""
    if q.get("actualizeaza"):
        try:
            _, erori = serii_macro.actualizeaza(date.today())
            mesaj = ('<p class="ok">Seriile macro, aduse acum, la ' + datetime.now().strftime("%H:%M")
                     + (f'; n-au venit: {_e("; ".join(erori))} (rămâne cifra de dinainte).' if erori else '.') + '</p>')
        except (OSError, ValueError) as ex:
            mesaj = f'<p class="eroare">Seriile macro n-au venit: {_e(str(ex))}; rămân cele de dinainte.</p>'
    return 200, pagina("Forecast", corp_forecast(mesaj=mesaj), activ="/forecasturi")


def corp_forecast(tipar: bool = False, mesaj: str = "") -> str:
    """Corpul paginii „Forecast”, așezat ca cele trei analize (ordinea autorului, 21.11.2026): sinteza; acum (fiecare
    forecast pe un rând; cifrele lui M1 și M2); cât au nimerit; secțiunile pliate, numerotate; coloanele lor din linia
    standard; metoda. `tipar`: pentru PDF, fără butoane, cu secțiunile deschise."""
    from mymoneylab import pagina_analize as pa, serii_macro
    citite = serii_macro.citite()
    vix = serii_macro.incarca().get("vix") or {}
    ajutor = ""
    if vix and citite.get("vix"):
        ajutor = (f'<p class="nota">VIX: ultima închidere {_f(vix[max(vix)])}, la '
                  f'{_e(zi_ro(date.fromisoformat(max(vix))))}; seria citită pe '
                  f'{_e(zi_ro(date.fromisoformat(citite["vix"])))}. Cboe publică închiderea după ce se închide bursa '
                  'americană (23:00, ora noastră): descărcarea de seară (19:15) o prinde pe cea din ziua dinainte, '
                  '„Actualizează cifrele” dimineața o prinde pe cea de aseară. Cifra din timpul ședinței nu se citește '
                  '(sursa Cboe o refuză). Prețurile TVBETETF vin cu descărcarea de seară a acțiunilor.</p>')
    if tipar:
        cap = (f'<h1>{_e(TITLU)} — forecasturile</h1><p class="nota">Generale, fără firme, afară de cele scrise pe '
               f'firme; tipărite pe {datetime.now():%d.%m.%Y, %H:%M}. Exercițiu, netestat: nu sunt recomandări.</p>')
    else:
        cap = ('<div class="bara-pp"><h1 class="titlu">Forecast</h1><div class="alege"><a class="buton" '
               'href="/forecasturi?actualizeaza=acum" title="aduce din nou VIX, S&amp;P 500, petrolul, dobânzile și '
               'celelalte serii macro, ca seara">Actualizează cifrele</a></div><span class="dreapta"><a class="buton" '
               f'href="/rapoarte/fisier?ce={FORECAST}&format=pdf" title="pagina întreagă, ca fișier PDF">PDF</a>'
               '</span></div><p class="ajutor">Forecasturile celor trei analize: ce spun acum, la ce decizie ajută, cum '
               'se judecă și ce s-a scris în jurnal. Pe o firmă, „acum” al lor stă pe fișa ei (azi, TGN).</p>' + mesaj)
    sectiuni = [_e("1. Ce e un forecast și cum se citește pagina"), *(f"{i}. {_e(t)}" for i, (_, t) in
                                                                    enumerate(pa.ANALIZE, 2)), "5. Pe firme", "6. Pe grupuri"]
    corp = [cap, html_sinteza_forecast(), html_forecast_linia(),
            '<h3 id="cifre-acum">Cifrele de acum: M1 și M2</h3>' + html_forecast_acum() + ajutor,
            html_judecate_forecast(),
            '<h2 id="sectiuni">Secțiunile</h2><p>Ce e un forecast, apoi forecasturile fiecărei analize, cu planul și '
            'jurnalul, și cele scrise pe firme; un clic deschide una.</p>',
            f'<details class="sectiune" id="ce-e"><summary>{sectiuni[0]}</summary>{INTRO_FORECAST}</details>',
            *(html_forecasturi(k, t, i) for i, (k, t) in enumerate(pa.ANALIZE, 2)),
            html_forecast_pe_firme(len(pa.ANALIZE) + 2),
            html_forecast_grupuri(len(pa.ANALIZE) + 3),
            html_linia_analizei("forecast"),
            '<h2 id="metoda">Metoda</h2><p>Planul fiecărui forecast, scris înainte de prima scriere: '
            '<code>docs/Jurnal-forecast.md</code>; jurnalul, <code>date/jurnal/forecast.jsonl</code>, nu se rescrie. '
            'Analizele din care vin: ' + ", ".join(f'<a href="/analize?ce={k}">{_e(t)}</a>' for k, t in pa.ANALIZE)
            + '.</p>']
    h = "\n".join(corp)
    return h.replace('<details class="sectiune"', '<details open class="sectiune"') if tipar else h + DESCHIDE_JS


def corp_analize(ce: str, tipar: bool = False) -> str:
    """Corpul paginii unei analize (`pagina_analize.ANALIZE`), fără firme. `tipar`: pentru PDF (ordinea autorului,
    21.11.2026: „le pot genera sub formă de PDF ca să le citesc sau să le pot da cuiva”): fără butoane, cu titlul și
    ziua, secțiunile pliate deschise, ca fișierul să se citească întreg."""
    from mymoneylab import pagina_analize as pa
    nume = dict(pa.ANALIZE)[ce]
    if tipar:
        cap = (f'<h1>{_e(TITLU)} — analiza {_e(nume.lower())}</h1><p class="nota">Generală, fără firme; tipărită pe '
               f'{datetime.now():%d.%m.%Y, %H:%M}. Exercițiu, netestat: scorurile și forecasturile nu sunt recomandări.</p>')
    else:
        butoane = " ".join(f'<a class="buton{"" if k == ce else " contur"}" href="/analize?ce={k}">{_e(t)}</a>'
                           for k, t in pa.ANALIZE)
        cap = (f'<div class="bara-pp"><h1 class="titlu">Analize</h1><div class="alege">{butoane}</div>'
               f'<span class="dreapta"><a class="buton" href="/rapoarte/fisier?ce={ANALIZA}&analiza={ce}&format=pdf" '
               f'title="analiza {_e(nume.lower())}, întreagă, ca fișier PDF">PDF</a></span></div>'
               '<p class="ajutor">Fiecare analiză, generală, fără firme: ce arată azi, ce forecasturi scrie și cum au '
               'ieșit, și unde e metoda. Pe o firmă, analiza stă pe pagina ei (azi, numai TGN).</p>')
    corp = [cap, {"macro": html_macro_general, "fundamentala": html_fundamental_general,
                  "tehnica": html_tehnic_general}[ce](), html_linia_analizei(ce),
            f'<h2 id="forecast">Forecasturile</h2><p>Forecasturile analizei, cu ce spun acum și cu jurnalul lor, stau pe '
            f'pagina <a href="/forecasturi#{ce}">Forecast</a> (decizia autorului, 20.11.2026: ușor de consultat, lângă '
            'cele trei analize).</p>',
            f'<h2 id="metoda">Metoda</h2><p><a href="/manual?capitol={ce}">{_e(manual.CAPITOLE[ce].titlu)}</a>, în '
            'Manual: fiecare rând, cu regula, pragul și sursa.</p>']
    h = "\n".join(corp)
    return h.replace('<details class="sectiune"', '<details open class="sectiune"') if tipar else h


def raspuns_analize(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/analize?ce=macro|fundamentala|tehnica” (`pagina_analize`)."""
    from mymoneylab import pagina_analize as pa
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    ce = q.get("ce") or "macro"
    if ce not in dict(pa.ANALIZE):
        return 404, pagina("Analize", f'<p class="eroare">Analiza „{_e(ce)}” nu există.</p>', activ="/analize")
    return 200, pagina("Analize", corp_analize(ce), activ="/analize")


def suma_regulii(f, ctx, valoare_cont: Decimal | None, tinta: Decimal | None, azi: date) -> float | None:
    """Suma cumpărării după regula de intrare: cantitatea în limita de 1% × prețul de intrare; None fără ea."""
    c = calcul_intrare(f, ctx, valoare_cont, tinta, azi)
    if c is None:
        return None
    a = c[3]
    return float(a.cantitate * a.intrare) if a.limita is not None and a.cantitate and a.intrare else None


def html_daca_mai_cumperi(simbol: str, p, suma: float | None, din_regula: bool, azi: date | None = None) -> str:
    """Rândul „Dacă mai cumperi” din „Poziția ta” (`diversificare.nota`): nota cumpărării față de aceeași sumă în
    ETF-ul pe BET, cu cifrele care o dau; caseta pentru altă sumă. Fără cont, șir gol."""
    c = cont_diversificare(p)
    if c is None:
        return ""
    forma = (f'<form class="fisier" method="get" action="/actiuni#mai-cumperi"><input type="hidden" name="simbol" '
             f'value="{_e(simbol)}"><label>Altă sumă, în lei <input name="suma" size="8"></label>'
             '<button>Socotește</button></form>')
    cap = f'<div class="scor-tehnic"><h3 id="mai-cumperi">Dacă mai cumperi</h3>'
    if not suma:
        return (cap + '<p class="nota">Regula de intrare nu dă o sumă acum; scrie una ca să vezi ce face cu riscul '
                'contului.</p>' + forma + "</div>")
    try:
        n = diversificare.nota(c[0], simbol, suma, azi or date.today())
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError, TypeError):
        return ""
    de_unde = ("suma din regula de intrare (pierderea până la prag ≤ 1% din valoarea netă a contului)" if din_regula
               else "suma scrisă de tine")
    rand = lambda ce, cifra, cum: f'<tr><td class="st">{ce}</td><td>{cifra}</td><td class="st">{cum}</td></tr>'
    lei = lambda x: "—" if x is None else _f(x, 0) + " lei"
    r = [rand("suma", lei(suma), de_unde)]
    if n.nota is None:
        r.append(rand("nota", "—", _e(n.lipsa)))
    else:
        r += [rand("pierderea contului într-o săptămână rea", f"acum {lei(n.s_acum)}; cu suma în {_e(simbol)}: <b>{lei(n.s_a)}</b>"
                   f"; cu suma în ETF-ul pe BET: {lei(n.s_b)}", "a 6-a cea mai mare pierdere din ultimele 104 săptămâni,"
                   " cu pozițiile de azi și suma adăugată din bani"),
              rand(f"partea lui {_e(simbol)} după", _pcd(n.parte_titlu), "din acțiuni, cu ETF-ul despărțit; limita "
                   f"{_pcd(diversificare.LIMITA_TITLU)}")]
        if n.grup:
            r.append(rand("grupul lui, după", f"{_e(', '.join(n.grup[0]))}: {_pcd(n.grup[1])}",
                          f"titlurile care urcă și coboară împreună; limita {_pcd(diversificare.LIMITA_GRUP)}"))
        r.append(rand("nota", f"<b>{_e(n.nota)}</b>", "față de aceeași sumă în ETF-ul pe BET: „adaugă varietate” dacă "
                      "riscul crește cu cel puțin 10% mai puțin, „concentrează” dacă crește cu cel puțin 10% mai mult "
                      "sau titlul ori grupul lui trec de limită, altfel „ca piața”"))
    return (cap + '<p class="nota">Ce face o cumpărare nouă cu riscul contului, nu dacă titlul e bun; nu e '
            'recomandare.</p>' + (f'<p>{pe_scurt_cumparare(simbol, suma, n)}</p>' if n.nota is not None else "")
            + '<table class="scor-macro tehnic"><tr><th>Ce</th><th>Cifra</th><th>De unde</th></tr>' + "".join(r)
            + '</table><p class="nota"><b>Nota n-a trecut proba pe trecut</b>: pe 16.400 de cumpărări închipuite, '
            '2019–2025, n-a ghicit care cumpărare va fi mai riscantă decât ETF-ul în anul următor (52,7% după „adaugă '
            'varietate”, 51,9% după „concentrează”, cât o monedă aruncată). Limitele rămân: spun cât ai pus într-un '
            f'loc, nu ce va face prețul (<code>{PROBA_DIVERSIFICARE[0]}</code>; '
            '<a href="/manual?capitol=diversificare#s5">formula</a>).</p>' + forma + "</div>")


def pe_scurt_cumparare(simbol: str, suma: float, n) -> str:
    """Fraza în cuvinte obișnuite de deasupra tabelului „Dacă mai cumperi” (autorul, 17.11.2026: „nu înțeleg ce vrei
    să zici aici”): cât crește pierderea într-o săptămână rea cu titlul și cu ETF-ul, și ce limită se trece."""
    lei = lambda x: _f(x, 0) + " lei"
    cu_semn = lambda x: ("+" if x >= 0 else "−") + lei(abs(x))
    da, db = round(n.s_a) - round(n.s_acum), round(n.s_b) - round(n.s_acum)   # din cifrele de pe ecran
    fr = (f"<b>Pe scurt:</b> dacă mai cumperi {_e(simbol)} cu {lei(suma)}, luați din bani, pierderea contului într-o "
          f"săptămână rea crește de la {lei(n.s_acum)} la {lei(n.s_a)} ({cu_semn(da)}); aceeași sumă pusă în ETF-ul pe "
          f"BET ar crește-o la {lei(n.s_b)} ({cu_semn(db)}).")
    trec = []
    if n.parte_titlu is not None and n.parte_titlu > diversificare.LIMITA_TITLU:
        trec.append(f"{_e(simbol)} ar ajunge {_pcd(n.parte_titlu)} din acțiunile tale (limita "
                    f"{_pcd(diversificare.LIMITA_TITLU)})")
    if n.grup and n.grup[1] > diversificare.LIMITA_GRUP:
        trec.append(f"titlurile care urcă și coboară împreună cu el ({_e(', '.join(n.grup[0]))}) ar ajunge "
                    f"{_pcd(n.grup[1])} (limita {_pcd(diversificare.LIMITA_GRUP)})")
    if trec:
        fr += " În plus, " + " și ".join(trec) + ": ai pune și mai mulți bani în același loc."
    return fr + f" De aici nota: <b>{_e(n.nota)}</b>."



T3_FISIER = Path(__file__).resolve().parents[2] / "date" / "personal" / "t3-tinta.json"
# ținta implicită a lui T3: câștigul pe an dorit de autor (minimum 20%, dezirabil 30%; un document de lucru privat,
# 9.11.2026), pe 12 luni; autorul o schimbă deasupra tabelului (21.11.2026: „pun ținta de ex. 5 sau 30 și vedem șansa;
# 5 la 2 luni e altceva decât 30 la 12 luni”)
T3_IMPLICIT = (30.0, 12)


def t3_setare(q: dict | None = None, fisier=None) -> tuple:
    """(ținta, %, orizontul, luni) lui T3. Cu `t3` și `luni` în `q`, valide (ținta între 1 și 300%, orizontul între 1
    și 24 de luni), se scriu în fișier și rămân de la o pagină la alta; altfel, cele din fișier sau `T3_IMPLICIT`."""
    f = Path(fisier or T3_FISIER)
    if q and q.get("t3") and q.get("luni"):
        try:
            pct, luni = float(q["t3"].replace(",", ".")), int(q["luni"])
        except ValueError:
            pct = luni = None
        if pct is not None and 1 <= pct <= 300 and 1 <= luni <= 24:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"tinta": pct, "luni": luni}), encoding="utf-8")
            return pct, luni
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return float(d["tinta"]), int(d["luni"])
    except (OSError, ValueError, KeyError, TypeError):
        return T3_IMPLICIT


def form_t3(ascunse: dict | None = None) -> str:
    """Ținta și orizontul lui T3, deasupra liniei: se aplică pe toate firmele și rămân până la schimbare."""
    pct, luni = t3_setare()
    h = "".join(f'<input type="hidden" name="{_e(k)}" value="{_e(v)}">' for k, v in (ascunse or {}).items())
    return (f'<form class="t3-setare" method="get" action="/actiuni">{h}<span><b>T3</b>, șansa să urce cu</span>'
            f'<input name="t3" value="{_f(pct, 0)}" inputmode="decimal" aria-label="ținta, procente"> % în '
            f'<input name="luni" value="{luni}" inputmode="numeric" aria-label="orizontul, luni"> luni '
            '<button type="submit">Aplică</button></form>')


def tiparit_t3() -> str:
    """Ținta lui T3, ca text, pentru PDF (câmpurile formularului nu se pot completa pe hârtie)."""
    pct, luni = t3_setare()
    return f'<p class="t3-setare"><b>T3</b>, șansa să urce cu {_f(pct, 0)}% în {luni} luni.</p>'


def cu_unitate(nume: str, v: str) -> str:
    """Cifra cu unitatea din titlu, pentru rândul de text: „45.000 mil. lei”, „8,2%”, „80% ✓”, „−8/+9%”."""
    if v in ("—", "la fișa firmei") or nume not in UNITATI:
        return v
    u = UNITATI[nume]
    cifra, _, coada = v.partition(" ")
    return cifra + ("" if u == "%" else " ") + u + (" " + coada if coada else "")


def rand_si(toate, simbol: str, tipar: bool = False) -> str:
    """Rândul „Și:” de sub linia fișei: ce a ieșit din tabel (`PE_FISA`), fiecare cu explicația la mouse, și indicii din
    care face parte firma (autorul, 23.11.2026: coloana „Indici” scoasă, „nu ajută la mare lucru”); la tipar (PDF), și
    `IN_TEXT_TIPAR`, mișcarea prețului."""
    from mymoneylab import indici_bvb
    v = {x.nume: x for x in toate}
    parti = [f'<span title="{_e(v[n].ce)} · {_e(v[n].de)}">{_e(n)} <b>{_e(cu_unitate(n, v[n].valoare))}</b></span>'
             for n in PE_FISA if n in v]
    if tipar:
        mers = ", ".join(f"în {n} {cu_unitate(n, v[n].valoare)}" for n in IN_TEXT_TIPAR if n in v)
        parti += [f"mișcarea prețului: {_e(mers)}"] if mers else []
    try:
        ind = ", ".join(indici_bvb.ai_lui(simbol))
    except (OSError, ValueError):
        ind = ""
    parti += [f'<span title="indicii BVB din care face parte firma">indicii: <b>{_e(ind)}</b></span>'] if ind else []
    return f'<p class="urmeaza-linie"><b>Și:</b> {" · ".join(parti)}.</p>' if parti else ""


def cifre_firmei(simbol: str, cap: dict | None = None, azi: date | None = None, pv: float | None = None,
                 t3_pct: tuple | None = None) -> dict:
    """Cifrele fișei, socotite o dată, pentru linia standard și sinteza (varianta A, aleasă de autor pe 20.11.2026): din
    prețuri (orice titlu cu istoric), de pe bvb.ro (orice acțiune), din capul primei pagini (P/E, P/E FWD) și, unde
    firma are fișa făcută, din scorul fundamental, scorul macro pe titlu, jurnalul forecasturilor și calendarul bvb.ro.
    Ce lipsește nu intră în dicționar. `pv`: PREȚ VÂNZARE pe poziția ta (T3 pe poziție e pe „Forecasturile pe titlu”);
    `t3_pct`: (ținta, %, luni) pentru T3 din linie; fără, `t3_setare()`.
    Forecasturile pe titlu din linie (T2, T3, T4; pasul 4 al planului forecasturilor, ales de autor pe 20.11.2026), pe
    regulile din `forecast_titlu`, ca pe „Forecasturile pe titlu”."""
    from mymoneylab import forecast_titlu as ft
    from mymoneylab import fundamental_scor as fs, macro_scor as m, macro_titlu as mt, pagina_analize as pa
    from mymoneylab import urmeaza as u
    azi = azi or date.today()
    sim = simbol.upper()
    c: dict = {"simbol": sim}
    try:
        s = tehnic.serie(sim)
    except (OSError, ValueError, KeyError):
        s = None
    # Fiecare cifră cere numai fereastra ei, nu cele 220 de ședințe ale mediei pe 200 (planul F pe BET, pasul 2,
    # 4.12.2026: EAI, cu 192 de ședințe, ieșea fără preț, lichiditate, „1 / 3 / 6 luni” și RSI, ca la T4): prețul,
    # oricând; randamentul pe n luni și lichiditatea, când prețurile acoperă fereastra; RSI, după primele 14 ședințe
    if s is not None and s.zile:
        z, tr = s.zile, s.tr
        c.update(pret=s.c[-1], zi=z[-1])
        for n in (1, 3, 6, 12):
            if z[0] <= tehnic._luni_inapoi(z[-1], n):
                c[f"r{n}"] = tehnic.randament(z, tr, tehnic._luni_inapoi(z[-1], n), z[-1])
        if z[0] <= tehnic._luni_inapoi(z[-1], LICHID_LUNI):
            c["val_zi"] = statistics.median(v for d, v in zip(z, s.valoare) if d > tehnic._luni_inapoi(z[-1], LICHID_LUNI))
        if (rsi_ := tehnic.rsi(s.c)[-1]) is not None:
            c["rsi"] = rsi_
    if s is not None and len(s.c) >= 220:
        c.update(sub_varf=1 - tr[-1] / max(tr), zi_varf=z[tr.index(max(tr))], m200=tehnic.sma(s.c, 200)[-1],
                 trend=tehnic.trend(tr, tehnic.dmi(s.h, s.l, s.c)[2][-1]))
    if s is not None and len(s.tr) > ft.SEDINTE_SIGMA:
        c["t2"] = ft.t2(s)
        pct, luni = t3_pct or t3_setare()
        sedinte = round(luni * 250 / 12)
        c["t3_pct"] = (pct, luni, sedinte)
        c["t3"] = ft.t3(s, s.c[-1] * (1 + pct / 100), (sedinte,))
    # T4 cere numai 6 luni de prețuri, nu cele 250 de ședințe ale lui T2 (planul F pe BET, pasul 1, 4.12.2026: EAI, cu
    # prețuri din 3.03.2026, 192 de ședințe, ieșea fără T4)
    if s is not None and s.zile and s.zile[0] <= tehnic._luni_inapoi(s.zile[-1], 6):
        vec = {}
        for v in analiza_tehnica.sectorul(sim):
            try:
                vec[v] = tehnic.serie(v)
            except (OSError, ValueError, KeyError):
                pass
        c["t4"], c["t4_sector"], c["t4_vecini"] = *ft.t4(s, vec), tuple(vec)
    try:
        citit, ind = indicatori_bvb.incarca()
    except (OSError, ValueError, KeyError):
        citit, ind = None, {}
    b = ind.get(sim)
    if b is not None:
        c["bvb_zi"] = zi_ro(date.fromisoformat(citit[:10])) if citit else "?"
        for k, v in (("capitalizare", b.capitalizare and b.capitalizare / 10**6), ("pe_bvb", b.per),
                     ("pbv_bvb", b.pbv), ("dy_bvb", b.divy)):
            if v is not None:
                c[k] = float(v)
    if cap is None:                 # fără capul paginii (o probă, o firmă neținută): același calcul, fără contul autorului
        try:
            cap = prima_pagina.capul(fisa_actiune.construieste(sim, {}), {})
        except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
            cap = {}
    for k in ("pe", "pe_fwd", "an_fwd", "pbv", "dy", "bid", "bid_cant", "bid_sursa", "extreme", "pe_din", "pbv_din",
              "zi_raport"):
        if cap.get(k) is not None:
            c[k] = cap[k]
    if sim in fs.FIRME:
        i = fs.la_zi(sim, azi)
        rr = fs.randuri(sim, i)
        c["fund"] = fs.numere(sim, i)
        c["scor_f"], c["max_f"] = fs.scor(rr), fs.maxim(rr)
        c["verdict_f"] = fs.verdict(c["scor_f"], c["max_f"])
        c["semn_f"] = m.semn(c["scor_f"])
        c["puncte_f"] = {r.nr: (r.punct, r.regula) for r in rr}
        c["randuri_f"] = {r.nr: r for r in rr}          # rândurile întregi: multiplii și chenarul rentabilității
        r31 = next((r for r in rr if r.nr == 31 and r.cifra), None)       # free float-ul, la persoanele fizice
        # procentul, primul din text: la FP cifra începe cu „persoanele fizice 48,23%” (1.12.2026: coloana ieșea goală)
        pf = None if r31 is None else re.search(r"(\d[\d.]*(?:,\d+)?)%", r31.cifra)
        if pf is not None:
            c["free_float"] = (float(pf.group(1).replace(".", "").replace(",", ".")), r31.cifra, r31.sursa)
        c["f3"] = ft.f3(sim)
    if sim in fs.fonduri():          # coloanele fondurilor (autorul, 1.12.2026, „da”: VUAN și ce e specific fondurilor)
        c["fond"] = fs.cifre_fond(sim)
        if sim in fs.FIRME and c.get("pret"):     # DY cu restituirile de capital, pe fondurile cu fișă (rândul 25)
            zi = c["zi"] if isinstance(c["zi"], str) else c["zi"].isoformat()
            brut, ale = fs.distribuit_12(sim, zi)
            c["dy_fond"] = (brut / c["pret"] * 100, ale)
    try:                            # pe orice titlu: fără reguli scrise, punctul general (`macro_titlu.NESCRIS`)
        from mymoneylab import macro_la_zi as mz
        ff = mz.factori()[0]
        c["scor_m"], c["max_m"] = mt.scor(sim, ff)[0], mt.maxim(sim, ff)
        c["macro_scris"] = mt.scris(sim)
        c["citire_m"] = m.citire(c["scor_m"], c["max_m"])
        c["randuri_m"] = [(f_.ce, mt.punct(f_, r_, 0)) for f_, r_ in mt.reguli(sim, ff) if mt.punct(f_, r_, 0)]
    except (OSError, ValueError, KeyError):
        pass
    try:
        c["sector"] = analiza_tehnica.sectorul(sim)
    except (OSError, ValueError, KeyError):
        pass
    p9 = [x for x in pa.pe_firme() if x.simbol == sim]
    if p9:
        c["p9"] = p9[0]
    vin = u.urmatoare(sim, azi)[0]
    if vin:
        c["urmeaza"] = vin[0]
        c["judecata_p9"] = next((e for e in vin if any(x[0] == "P9" for x in e.forecast)), None)
    return c


def _pc(x, semn: bool = False, z: int = 1) -> str:
    return "—" if x is None else _f(x * 100, z, semn) + "%"


def _pcn(x, semn: bool = False, z: int = 1) -> str:
    """Procentul fără „%”: în linie, unitatea stă în titlul coloanei (`UNITATI`)."""
    return "—" if x is None else _f(x * 100, z, semn)


def _sanse_p9(x) -> str:
    """„20% (reperul 55%)”, din jurnal; cu rezultatul, unde a apărut."""
    d = dict(x.sanse)
    t = (f'{d["s1_persistenta"] * 100:.0f}%' if "s1_persistenta" in d else "—") + (
        f' (reperul {d["reper_naiv_p9"] * 100:.0f}%)' if "reper_naiv_p9" in d else "")
    return t + ("" if x.iesit is None else "; profitul a ieșit peste anul trecut" if x.iesit
                 else "; profitul a ieșit sub anul trecut")


def _pret(x, z: int = 4) -> str:
    """Prețul în linie, cu câte zecimale are (până la `z`, 4), cel puțin 2: „119,60”, „0,1572” (autorul, 21.11.2026:
    „să încapă frumos pe un rând”; era „119,6000”). Cu `z=6`, dividendul pe acțiune, cu zecimalele bvb.ro: „0,006839”
    (rotunjit la 4, „0,0068”; verificarea cifrelor firmei, 22.11.2026)."""
    if x is None:
        return "—"
    t = _f(x, z)
    while t[-1] == "0" and len(t) - t.rfind(",") > 3:
        t = t[:-1]
    return t


def _sanse_p9_scurt(x) -> str:
    """„20%”, pe un rând în linie (autorul, 21.11.2026); cu rezultatul, „80% ✓” când forecastul a nimerit (șansa de peste
    50% și profitul peste anul trecut, sau sub 50% și sub), „80% ✗” când n-a nimerit (autorul, 21.11.2026: „→ sub” nu se
    înțelegea și lățea coloana). Reperul, în explicația coloanei."""
    d = dict(x.sanse)
    if "s1_persistenta" not in d:
        return "—"
    p = d["s1_persistenta"]
    return f"{p * 100:.0f}" + ("" if x.iesit is None else " ✓" if (p >= 0.5) == bool(x.iesit) else " ✗")


class Coloana(NamedTuple):
    """O coloană a liniei standard: numele, valoarea de azi, ce e, de unde vine, grupa (în ordinea sintezei) și
    termenul din Manual, unde are unul."""
    nume: str
    valoare: str
    ce: str
    de: str
    grup: str
    manual: str = ""
    spre: str = ""          # locul din fișă, când coloana n-are termen în Manual
    sens: int = 0           # pasul 5 al forecasturilor: +1 bine, −1 rău, 0 fără culoare; numai din reguli scrise
    regula: str = ""        # pragul de unde vine sensul, sau de ce coloana n-are culoare


GRUPE_LINIE = ("Firma", "Macro", "Fundamentală", "Tehnică", "Forecast", "Total")
# unde se rupe un titlu de coloană: cu cratimă, sau pe două rânduri (autorul, 21.11.2026)
DESPARTIRI = {"Capitalizarea": "Capitali&shy;zarea", "Fundamental": "Funda&shy;mental", "EV/EBITDA": "EV/<br>EBIT&shy;DA",
              "Simbolul": "Sim&shy;bolul", "ND/EBITDA": "ND/<br>EBIT&shy;DA", "P/E FWD": "P/E<br>FWD", "LAST BID": "LAST<br>BID",
              "MIN 52S": "MIN<br>52S", "MAX 52S": "MAX<br>52S", "12 luni": "12<br>luni", "Sub vârf": "Sub<br>vârf",
              "Total": "", "Persoane fizice": "Pers.<br>fizice", "1 lună": "1<br>lună", "3 luni": "3<br>luni", "6 luni": "6<br>luni"}
# unitatea, în titlu, pe rândul al treilea, nu lângă fiecare cifră (autorul, 21.11.2026: „la F3 nu scriem 1,41 lei,
# scriem sus în titlu, sub el, în paranteză, că e vorba de lei”), ca să se îngusteze coloanele
UNITATI = {"Capitalizarea": "mil. lei", "Persoane fizice": "%", "Lichid": "%", "DY": "%", "ROE": "%", "Prețul": "lei", "LAST BID": "lei", "MIN 52S": "lei",
           "MAX 52S": "lei", "1 lună": "%", "3 luni": "%", "6 luni": "%", "12 luni": "%", "Sub vârf": "%", "F2": "%",
           "F3": "lei", "T2": "%", "T3": "%", "T4": "p.p.",
           "VUAN": "lei", "VUAN 12 luni": "%", "VUAN 5 ani": "% pe an", "Costuri": "% pe an"}   # p.p.: puncte procentuale
# „Total”, gol: numele e în rândul grupelor, dedesubt doar filtrul (autorul, 21.11.2026)
titlu_coloana = lambda nume: DESPARTIRI.get(nume, _e(nume)) + (
    f'<br><span class="um">({UNITATI[nume]})</span>' if nume in UNITATI else "")
# captivitatea (autorul, 21.11.2026: „e important să nu rămâi captiv pe o acțiune din cauza free float-ului”): suma lui
# pentru o acțiune (decizia din 11.11.2026, un document de lucru privat) față de valoarea unei zile obișnuite; roșu
# peste o zi întreagă, verde până la o zecime; praguri alese din logica sumei, nu căutate pe istoric
LICHID_SUMA, LICHID_VERDE = 15000, 0.10
# fereastra medianei valorii zilnice (autorul, 23.11.2026, „da, pe 3 luni”: pe 24 de luni, RRC ieșea cu 4.822 lei pe zi,
# din anii fără tranzacții, deși în ultima lună se schimbau 2,4 mil. pe zi; un document de lucru privat)
LICHID_LUNI = 3
# ieșite din tabel (autorul, 23.11.2026: „are multe chestii [...] acum e greu de urmărit”; „da, scoatem și LAST BID,
# lăsăm MIN și MAX 52”; un document de lucru privat): cifre de citit pe o singură firmă, nu de
# comparat între firme; rămân în linie (Total, jurnalul P9 nu se schimbă), arătate pe fișă pe rândul „Și:” de sub ea
PE_FISA = ("Capitalizarea", "Persoane fizice", "LAST BID", "F2", "T2")
IN_TEXT = ("Urmează",) + PE_FISA   # în linie, dar arătate pe un rând de text sub tabel, nu ca o coloană (autorul, 21.11.2026)
# la tipar (PDF), și acestea ies pe un rând de text: foaia A4 culcată nu le încape pe toate (autorul, 21.11.2026: „la
# printul fișei în PDF nu se văd bine toate cifrele din linie; strict la print, anumite coloane scrise ca text, alea cu
# 1, 3 și 6, last bid, indici din care face parte”); pe ecran și pe paginile indicilor rămân coloane
IN_TEXT_TIPAR = ("1 lună", "3 luni", "6 luni")
# „Trend”, pe semne, ca coloana să fie îngustă (autorul, 23.11.2026, „da”); cuvântul, la mouse
TREND = {tehnic.SUS: "↗", tehnic.JOS: "↘", tehnic.FARA: "→"}
DIRECTIE = {tehnic.SUS: "urcare", tehnic.JOS: "scădere", tehnic.FARA: "fără direcție"}


# coloanele liniei mai late decât celelalte, ca textul lor să încapă pe un rând (autorul, 21.11.2026: „pe un singur
# rând”; măsurat cu unealta de capturi a depozitului privat): de câte ori lățimea unei coloane obișnuite
# (refăcut 21.11.2026: unitățile în titlu, filtrul pe rândul lui; „MACRO” și „TOTAL”, grupe de o coloană, cer lățimea lor)
# (refăcut 23.11.2026: „Trend”, pe semne, îngustă; ce a ieșit pe rândul „Și:” nu mai are lățime)
# 23.11.2026, autorul: „unele coloane sunt prea late față de altele, de ex. macro”: măsurate în browser la 1400 px
# (lățimea naturală a fiecărei coloane, cu tot conținutul pe un rând), toate încap în ~52 px; deci egale, și „Trend”
# (autorul, 23.11.2026: „fă și trend egal cu celelalte”). Era: Macro 1,2 (63 px, cerea 48), P/E 1,35 (71 px, cerea 37)
LATE: dict = {}


def latimi(ll, fata: tuple = ()) -> str:
    """`colgroup` pentru linie: `fata`, procentele coloanelor din fața ei; ale liniei, egale, afară de `LATE`."""
    unit = (100 - sum(fata)) / max(sum(LATE.get(x.nume, 1) for x in ll), 1)
    return "<colgroup>" + "".join(f'<col style="width:{w:.2f}%">' for w in tuple(fata) + tuple(
        LATE.get(x.nume, 1) * unit for x in ll)) + "</colgroup>"


def linia_standard(c: dict) -> tuple:
    """Linia cu ce contează (cererea autorului, 20.11.2026: „o linie cu ce contează, ca să poată fi preluată standard
    pentru analiza de grup”; „cel puțin indicatorii standard de pe BVB plus cei de forward”), unită cu cifrele capului
    vechi (autorul, 20.11.2026: „o singură linie din ambele ture de cifre”, „sus, în locul rândului vechi”): aceleași
    coloane, în aceeași ordine, pe orice firmă, pe grupe, în ordinea sintezei (`GRUPE_LINIE`). O singură cifră pe
    indicator (decizia autorului, 16.11.2026): P/E și P/BV ca pe prima pagină, din raport când e mai nou decât bvb.ro.
    Pe o firmă fără fișă, coloanele analizelor spun „la fișa firmei”."""
    from mymoneylab import macro_scor as m
    fisa = "fund" in c
    lipsa = lambda: "—" if fisa else "la fișa firmei"
    n = c.get("fund", {})
    num = lambda x, z=2: lipsa() if x is None else _f(x, z)
    u_ = c.get("urmeaza")
    e = c.get("extreme")
    bvb = f"bvb.ro, „Indicatori”, {c.get('bvb_zi', '?')}"
    din = lambda k: (f"raportul la {zi_ro(c['zi_raport'])}, cu capitalizarea bvb.ro" if c.get(k) == prima_pagina.DIN_RAPORT
                     and c.get("zi_raport") else bvb)
    bid = c.get("bid")
    t2, t3, f3, t3p = c.get("t2"), c.get("t3"), c.get("f3"), c.get("t3_pct")
    pf = c.get("puncte_f", {})
    rand_f = lambda nr: (({1: 1, -1: -1}.get((pf[nr][0] > 0) - (pf[nr][0] < 0), 0), f"rândul {nr} al scorului "
                          f"fundamental: {pf[nr][1]}") if nr in pf else (0, f"rândul {nr} al scorului fundamental, "
                                                                              "la fișa firmei"))
    citire_m = m.citire(c["scor_m"], c["max_m"]) if "scor_m" in c else ""
    sens_m = 1 if citire_m == "vânt din spate" else -1 if citire_m == "vânt din față" else 0
    v_f = c.get("verdict_f")
    from mymoneylab import fundamental_scor as fs_
    sens_f = 1 if v_f == fs_.SOLIDA else -1 if v_f == fs_.SLABA else 0
    cincime = lambda mx: f"de la +{m.prag(mx)} în sus, bine; de la −{m.prag(mx)} în jos, rău (o cincime din maxim)"
    rsi = c.get("rsi")
    sens_rsi = 0 if rsi is None else 1 if rsi < 30 else -1 if rsi > 70 else 0
    invers = lambda regula, bursa: (0, f"regula spune: {regula}; pe bursa noastră a mers invers ({bursa}): fără "
                                       "culoare, până la decizia autorului")
    citit = "cifră de citit, nu de judecat: fără culoare"
    pe_, fwd_ = c.get("pe"), c.get("pe_fwd")
    sens_fwd = ((0, "fără P/E sau fără buget (ori pe pierdere): fără culoare") if not (pe_ and fwd_ and pe_ > 0 and fwd_ > 0)
                else (BANDA(pe_ / fwd_), f"P/E FWD / P/E = {_f(fwd_ / pe_)}: mai mic decât P/E înseamnă profit bugetat mai "
                      "mare decât cel de acum, bine; mai mare, rău; la ±10%, egal. Firmele de stat își bugetează des "
                      "prudent: roșul poate fi al bugetului, nu al firmei"))
    # fără dividend pe anul trecut (autorul, 21.11.2026, „da”: o firmă care nu dă ieșea neutră, deci mai bine decât una
    # care dă, dar mai puțin): roșu, dacă nici estimarea nu dă nimic; verde, dacă începe să plătească
    an_trecut = None if f3 is None else int(f3.pana_la[:4]) - 1
    fara_div = f3 is not None and (not f3.reper or f3.reper_an is None or f3.reper_an < an_trecut)
    sens_f3 = ((0, "fără estimare: fără culoare") if f3 is None
               else ((1, f"fără dividend pe {an_trecut}, iar estimarea dă {_f(f3.estimare)} lei: bine, începe să "
                         "plătească") if f3.estimare > 0 else (-1, f"nu dă dividend: nici pe {an_trecut}, nici în "
                                                                   "estimare; rău")) if fara_div
               else (BANDA(f3.estimare / f3.reper), f"F3 / dividendul pe {f3.reper_an} = {_f(f3.estimare / f3.reper)}: "
                     "mai mare, bine (dividendul crește); mai mic, rău; la ±10%, egal"))
    ff, vz = c.get("free_float"), c.get("val_zi")
    parte = None if not vz else LICHID_SUMA / vz
    sens_ff = ((0, "fără istoric de prețuri: fără culoare") if parte is None else (
        -1 if parte > 1 else 1 if parte <= LICHID_VERDE else 0,
        f"într-o zi obișnuită se schimbă {_f(vz, 0)} lei (mediana pe {LICHID_LUNI} luni, pe zilele cu tranzacții); "
        f"{_f(LICHID_SUMA, 0)} lei, suma ta pentru o acțiune, sunt {_pc(parte, z=1 if parte < 1 else 0)} dintr-o zi. "
        f"Roșu: mai mult decât o zi întreagă (ieși în mai multe zile și îți miști singur prețul: rămâi captiv); verde: "
        f"cel mult {_pc(LICHID_VERDE, z=0)} dintr-o zi; între, fără culoare. Pe {LICHID_LUNI} luni, starea de acum: "
        "tranzacțiile venite odată cu o urcare bruscă pot dispărea la fel de repede. Exercițiu, netestat"))
    ll = (
        Coloana("Capitalizarea", _f(c.get("capitalizare"), 0), "cât costă toată firma la bursă, în milioane de lei",
                bvb, "Firma"),
        Coloana("Persoane fizice", lipsa() if ff is None else _f(ff[0]),
                # numai persoanele fizice, nu tot free float-ul (autorul, 21.11.2026: „ne interesează doar persoanele
                # fizice, că nu pot concura cu fondurile de investiții”)
                "partea din acțiuni la persoanele fizice: investitorii mici, cu care concurezi la cumpărare și la "
                "vânzare (din free float, fără fondurile și firmele)" + (
                    "" if ff is None else f": {ff[1]}") + "; culoarea: cât se tranzacționează într-o zi față de "
                f"suma ta ({_f(LICHID_SUMA, 0)} lei), ca să nu rămâi captiv",
                "scorul fundamental, rândul 31" + ("" if ff is None else f", {ff[2]}"), "Firma"),
        # lichiditatea, în coloana ei (autorul, 23.11.2026, pasul 0 al etapei F: culoarea stătea pe „Persoane fizice”,
        # pe o cifră care nu se vedea în celulă)
        Coloana("Lichid", "—" if parte is None else _f(parte * 100, 1 if parte < 0.1 else 0),
                f"cât din tranzacțiile unei zile obișnuite sunt cei {_f(LICHID_SUMA, 0)} lei ai tăi, suma pentru o "
                "acțiune: peste 100%, nu ieși într-o zi", f"istoricul zilnic BVB, mediana pe {LICHID_LUNI} luni a valorii "
                "tranzacționate, pe zilele cu tranzacții", "Firma"),
        Coloana("Urmează", "—" if u_ is None else f"{u_.zi:%d.%m.%Y} {u_.ce}", "evenimentul care mută cifrele",
                SURSA_URMEAZA, "Firma"),
        Coloana("Macro", lipsa() if "scor_m" not in c else m.semn(c["scor_m"]),
                f"vântul macro pe titlu, din maximum ±{c.get('max_m', '…')}" + (
                    "" if c.get("macro_scris", True) else "; nescris încă pe firmă: punctele scorului general"),
                "scorul macro pe titlu; exercițiu, netestat" if c.get("macro_scris", True)
                else "scorul macro general, nescris încă pe firmă; exercițiu, netestat", "Macro"),
        Coloana("P/E", _f_mare(c.get("pe")), "prețul / profitul pe 12 luni al grupului", din("pe_din"), "Fundamentală",
                "pp_pe"),
        Coloana("P/E FWD", _f_mare(c.get("pe_fwd")), f"pe profitul bugetat pe {c['an_fwd']} („forward”, înainte)"
                if "an_fwd" in c else "pe profitul bugetat („forward”, înainte)",
                "bugetul aprobat; exercițiu, netestat", "Fundamentală", "pp_pe_fwd"),
        Coloana("P/BV", _f(c.get("pbv")), "prețul față de averea netă", din("pbv_din"), "Fundamentală", "pp_pbv"),
        Coloana("DY", _f(c["dy_fond"][0]) if "dy_fond" in c else _f(c.get("dy")),
                "randamentul dividendului (dividendul / prețul)" + (
                    "" if "dy_fond" not in c else ": la un fond, tot ce s-a plătit pe acțiune în 12 luni, dividende și "
                    "restituiri de capital (" + (" + ".join(f"{_f(s, 4)} lei, ex {zi_ro(date.fromisoformat(z))}"
                                                            for z, s in c["dy_fond"][1]) or "nimic") + "), brut, / prețul"),
                "„Info dividend” bvb.ro, ca la rândul 25 al scorului; prețul de închidere" if "dy_fond" in c else bvb,
                "Fundamentală", "pp_dy"),
        Coloana("EV/EBITDA", num(n.get("ev_ebitda")), "prețul întregii firme, cu datoria, față de profitul "
                "operațional", "scorul fundamental, rândul 16", "Fundamentală"),
        Coloana("ROE", lipsa() if n.get("roe") is None else _f(n["roe"]),
                "profitul la 100 de lei ai acționarilor, pe 12 luni", "scorul fundamental, rândul 28", "Fundamentală"),
        Coloana("ND/EBITDA", num(n.get("datorii_ebitda")),
                "datoria netă / EBITDA (net debt / EBITDA): în câți ani de profit operațional s-ar plăti datoria", "scorul fundamental, rândul 18", "Fundamentală"),
        *coloane_fond(c, lipsa),
        Coloana("Fundamental", lipsa() if "scor_f" not in c else m.semn(c["scor_f"]),
                f"scorul pe 32 de rânduri, din maximum ±{c.get('max_f', '…')}",
                "scorul fundamental; exercițiu, netestat", "Fundamentală"),
        Coloana("Prețul", _pret(c.get("pret")), "închiderea ultimei ședințe",
                f"istoricul zilnic BVB, {zi_ro(c['zi'])}" if "zi" in c else "istoricul zilnic BVB", "Tehnică"),
        Coloana("LAST BID", "—" if bid is None else _pret(bid) + ("*" if c.get("bid_cant") is None else ""),
                "cea mai bună cerere de cumpărare din piață; cu „*”, fără bid, ultimul preț",
                c.get("bid_sursa") or "contul brokerului", "Tehnică", "pp_bid"),
        Coloana("MIN 52S", "—" if e is None else _pret(e.minim), "cel mai mic preț pe 52 de săptămâni",
                "—" if e is None else f"istoricul zilnic BVB, pe {zi_ro(e.zi_minim)}", "Tehnică", "pp_min_max"),
        Coloana("MAX 52S", "—" if e is None else _pret(e.maxim), "cel mai mare preț pe 52 de săptămâni",
                "—" if e is None else f"istoricul zilnic BVB, pe {zi_ro(e.zi_maxim)}", "Tehnică", "pp_min_max"),
        *(Coloana(f"{n} {'lună' if n == 1 else 'luni'}", _pcn(c.get(f"r{n}"), True),
                  f"cât a crescut prețul în {'ultima lună' if n == 1 else f'{n} luni'}, cu dividendele",
                  "calcul din prețuri", "Tehnică") for n in (1, 3, 6, 12)),
        Coloana("Sub vârf", _pcn(c.get("sub_varf")), "cât e prețul cu dividende sub cel mai mare preț al lui",
                f"calcul din prețuri; vârful pe {zi_ro(c['zi_varf'])}" if "zi_varf" in c else "calcul din prețuri",
                "Tehnică"),
        Coloana("Trend", "—" if "trend" not in c else TREND[c["trend"]],
                "încotro merge prețul (întrebarea 1 a analizei tehnice): ↗ urcare, → fără direcție, ↘ scădere",
                "regula din Manual, pe prețul cu dividende", "Tehnică"),
        Coloana("RSI", _f(c.get("rsi"), 1),
                "a urcat sau a coborât prea repede (peste 70, prea repede în sus; sub 30, în jos)", "pe 14 ședințe",
                "Tehnică"),
        Coloana("F2", lipsa() if "p9" not in c else _sanse_p9_scurt(c["p9"]),
                "șansa ca profitul pe 9 luni (trimestrul III 2026) să iasă peste anul trecut" + (
                    "" if "p9" not in c else f" ({_sanse_p9(c['p9'])})") + "; cu ✓, rezultatul a venit și forecastul a "
                "nimerit; cu ✗, n-a nimerit; nu e semnal de cumpărare",
                f"jurnalul forecasturilor (acolo, P9), scris {zi_ro(date.fromisoformat(c['p9'].scris))}" if "p9" in c
                else "jurnalul forecasturilor (acolo, P9)", "Forecast"),
        Coloana("F3", lipsa() if f3 is None else _f(f3.estimare),
                "dividendul următor pe acțiune, estimat acum" + ("" if f3 is None else (
                    f": profitul pe 12 luni până la {zi_ro(date.fromisoformat(f3.pana_la))} ({_f(f3.profit12 / 10**6, 1)} mil.) × "
                    f"partea din profit dată ca dividend, mediana {f3.ani[0][0]}–{f3.ani[-1][0]} ({_pc(f3.distribuire)}: "
                    + ", ".join(f"{a} {_pc(r)}" for a, r in f3.ani) + f") / {_f(f3.bucati, 0)} acțiuni"
                    + ("" if f3.reper is None else f"; reperul, dividendul pe {f3.reper_an}: {_f(f3.reper)} lei"))),
                "regula F3 din docs/Jurnal-forecast.md, pe profitul de până acum; se scrie în jurnal abia la rezultatul "
                "anual preliminar; exercițiu, netestat", "Forecast"),
        Coloana("T2", "—" if t2 is None else f"{_f((t2.jos / t2.pret - 1) * 100, 0, True)}/{_pcn(t2.sus / t2.pret - 1, True, 0)}",
                "unde va fi prețul peste 20 de ședințe, în 8 cazuri din 10, față de prețul de azi" + (
                    "" if t2 is None else f": între {_f(t2.jos)} și {_f(t2.sus)} lei"),
                "mișcarea obișnuită pe zi a titlului (σ), pe 250 de ședințe; exercițiu, netestat", "Forecast"),
        Coloana("T3", "—" if t3 is None else f"{t3.sanse[t3p[2]] * 100:.0f}" + (
                    f" · {t3.reper[t3p[2]] * 100:.0f}" if t3p[2] in t3.reper else ""),
                ("șansa ca prețul să urce cu " + _f(t3p[0], 0) + f"% în {t3p[1]} luni ({t3p[2]} de ședințe), până la "
                 + _pret(t3.tinta) + " lei, pe drum: după cât se mișcă de obicei prețul · cât de des a făcut-o titlul în "
                 "ultimii 5 ani (ținta și orizontul, deasupra liniei)") if t3 is not None else
                "șansa să urce cu ținta aleasă deasupra liniei; fără 250 de ședințe de istoric, goală",
                "mișcarea obișnuită pe zi a titlului (σ), pe 250 de ședințe, și istoria titlului; exercițiu, netestat",
                "Forecast"),
        Coloana("T4", "—" if c.get("t4_sector") is None else _f(c["t4_sector"] * 100, 1, True),
                "câștigul pe 6 luni, cu dividende" + ("" if c.get("t4") is None else f" ({_pc(c['t4'], True)})")
                + (f", minus media domeniului ({', '.join(c['t4_vecini'])}), în puncte procentuale (p.p.)" if c.get("t4_vecini")
                   else ", minus media domeniului; fără domeniu, gol") + "; locul în grup, în „Locul în grup”, sub tabelul indicelui",
                "calcul din prețuri; exercițiu, netestat", "Forecast"),
    )
    # pasul 5 (sensul) și 6 (legături pe toate): unde duce coloana, ce e bine și ce e rău, cu pragul la vedere
    sens = {
        "Capitalizarea": ("cifrele", (0, citit)), "Urmează": ("urmeaza", (0, citit)),
        "Persoane fizice": ("fundamentala", (0, "cifră de citit: partea acționarilor mici; dacă ieși ușor din "
                                                "acțiune spune coloana „Lichid”: fără culoare")),
        "Lichid": ("pretul", sens_ff),
        "Macro": ("macro", (sens_m, "verdictul scorului macro: " + cincime(c["max_m"])) if "scor_m" in c
                  else (0, "scorul macro, la fișa firmei")),
        "P/E": ("", rand_f(14)), "P/E FWD": ("", sens_fwd), "P/BV": ("", rand_f(15)),
        "DY": ("", invers("rândul 25, randamentul dividendului, net de impozit, față de Fidelis, ≥ 1 bine, sub 0,5 rău",
                          "după punctul negativ s-a câștigat mai mult")),
        "EV/EBITDA": ("fundamentala", rand_f(16)),
        "ROE": ("fundamentala", invers("rândul 28, ROE peste Fidelis cu 2 puncte bine, sub rău",
                                       "firmele cu ROE mare au câștigat cel mai puțin")),
        "ND/EBITDA": ("fundamentala", rand_f(18)),
        "Fundamental": ("fundamentala", (sens_f, "verdictul scorului fundamental: " + cincime(c["max_f"]))
                        if "max_f" in c else (0, "scorul fundamental, la fișa firmei")),
        "Prețul": ("pretul", (0, citit)), "LAST BID": ("", (0, citit)), "MIN 52S": ("", (0, citit)),
        "MAX 52S": ("", (0, citit)),
        "12 luni": ("tehnica", invers("crescut în 12 luni e bine (impulsul)", "I1 a încurcat pe ambele perioade")),
        **{x: ("tehnica", (0, "cifră de citit, ca „12 luni”: impulsul pe 12 luni (I1) a încurcat pe bursa noastră, "
                              "pe termenele scurte nemăsurat: fără culoare")) for x in ("1 lună", "3 luni", "6 luni")},
        "Sub vârf": ("tehnica", invers("aproape de vârf e bine", "N1 a încurcat pe ambele perioade")),
        "Trend": ("tehnica", (lambda s_, r_: (s_, ("" if "trend" not in c else DIRECTIE[c["trend"]] + "; ") + r_))(
            *invers("în urcare e bine", "T1 a încurcat pe ambele perioade"))),
        "RSI": ("tehnica", (sens_rsi, "sub 30, a coborât prea repede: bine pentru cumpărare (pe bursa noastră a "
                                      "ajutat, O1); peste 70, a urcat prea repede: rău pentru cumpărare (nemăsurat)")),
        "F2": ("forecasturi-titlu", (0, "nu e semnal de cumpărare: fără culoare")),
        "F3": ("forecasturi-titlu", sens_f3), "T2": ("forecasturi-titlu", (0, "cât de larg se mișcă prețul e risc, "
                                                                            "nu bine sau rău: fără culoare")),
        "T3": ("forecasturi-titlu", (0, "șansa după mișcare crește cu cât prețul se mișcă mai mult, în sus și în jos; "
                                        "nu spune dacă firma e bună: fără culoare")),
        "T4": ("forecasturi-titlu", (0, "se judecă numai înainte (pe trecut a mers invers): fără culoare")),
        **{x: ("fundamentala", (0, "numai la fonduri") if "fond" not in c else (0, citit) if x == "VUAN"
               else rand_f(nr)) for x, nr in (("VUAN", 36), ("P/VUAN", 36), ("VUAN 12 luni", 28), ("VUAN 5 ani", 38),
                                              ("Costuri", 37))},
    }
    ll = tuple(x._replace(spre=sens[x.nume][0], sens=sens[x.nume][1][0], regula=sens[x.nume][1][1]) for x in ll)
    if "fond" in c:                  # la un fond, cele șase „nu se aplică”, cu motivul scorului (autorul, 1.12.2026)
        ll = tuple(x._replace(valoare=NU_SE_APLICA, sens=0, regula="nu se aplică la un fond: " + NU_SE_APLICA_FOND[x.nume])
                   if x.nume in NU_SE_APLICA_FOND else x for x in ll)
    return ll + (total(ll),)


# coloanele fondurilor BET-FI (autorul, 1.12.2026, „da”; un document de lucru privat): cinci
# coloane proprii, la capătul grupei „Fundamentală”, iar șase coloane de fabrică „nu se aplică”, cu motivul din scor
COLOANE_FOND = ("VUAN", "P/VUAN", "VUAN 12 luni", "VUAN 5 ani", "Costuri")
NU_SE_APLICA = "nu se aplică"
NU_SE_APLICA_FOND = {
    "P/E": "profitul unui fond e mai ales cât au urcat prețurile din portofoliu, deci P/E-ul spune cum a mers bursa, "
           "nu cât de ieftin e fondul; prețul unui fond se judecă după P/VUAN (rândurile 13 și 14 ale scorului)",
    "P/E FWD": "profitul bugetat al unui fond e o presupunere despre bursă, nu un plan al firmei (rândul 8)",
    "P/BV": "la un fond capitalurile sunt chiar averea, deci P/BV e aproape P/VUAN: ar număra reducerea de două ori "
            "(rândul 15)",
    "EV/EBITDA": "un fond n-are profit operațional (EBITDA) (rândul 16)",
    "ROE": "câștigul unui fond se măsoară pe averea pe acțiune, nu pe profitul din contabilitate: „VUAN 12 luni” "
           "(rândul 28)",
    "ND/EBITDA": "un fond n-are EBITDA; datoriile lui se judecă la rândul 20",
}


def coloane_fond(c: dict, lipsa) -> tuple:
    """Cele cinci coloane ale fondului (`COLOANE_FOND`): pe o firmă care nu e fond, goale; pe un fond fără cifră,
    „—” sau „la fișa firmei” (`lipsa`)."""
    f = c.get("fond")
    gol = lambda: "" if f is None else lipsa()
    v, r12, r5, cost = (None,) * 4 if f is None else (f.get("vuan"), f.get("vuan_12"), f.get("vuan_5"), f.get("cost"))
    pv = None if v is None or not c.get("pret") else c["pret"] / v[0]
    pret_zi = f", {zi_ro(c['zi'])}" if "zi" in c else ""
    return (
        Coloana("VUAN", gol() if v is None else _f(v[0], 4),
                "averea fondului pe o acțiune, în lei (valoarea unitară a activului net)" + (
                    "" if v is None else f", la {v[1]}"), "raportul lunar al fondului" if v is None else v[2],
                "Fundamentală"),
        Coloana("P/VUAN", gol() if pv is None else _f(pv),
                "cât plătești la bursă pentru 1 leu din averea fondului (prețul / VUAN); sub 1, cu reducere (discount)"
                + ("" if pv is None else f": {_pret(c['pret'])} / {_f(v[0], 4)} = {_f(pv)}, discount "
                                         f"{_f((1 - pv) * 100, 1)}%"),
                "prețul de închidere" + pret_zi + "; VUAN-ul" + ("" if v is None else f" la {v[1]}")
                + "; culoarea, din rândul 36 al scorului (față de discountul obișnuit pe 10 ani și de celelalte fonduri)",
                "Fundamentală"),
        Coloana("VUAN 12 luni", gol() if r12 is None else _f(r12[0], 1, True),
                "cât a câștigat averea pe o acțiune în ultimul an, cu ce s-a dat acționarilor (randamentul VUAN-ului, "
                "„NAV total return”)" + ("" if r12 is None else f", {r12[1]}"),
                "rapoartele lunare ale fondului, rândul 28 al scorului" + ("" if r12 is None else f": {r12[2]}"),
                "Fundamentală"),
        Coloana("VUAN 5 ani", gol() if r5 is None else _f(r5[0], 1, True),
                "același câștig al averii pe o acțiune, pe an, pe ultimii 5 ani încheiați" + (
                    "" if r5 is None else f" ({r5[2]})" + ("" if r5[1] is None else
                                                          f"; bursa cu dividende (BET-TR), {_f(r5[1], 1, True)}% pe an")),
                "rapoartele anuale ale fondului, rândul 38 al scorului" + ("" if r5 is None else f": {r5[3]}"),
                "Fundamentală"),
        Coloana("Costuri", gol() if cost is None else _f(cost[0]),
                "cât îl costă pe acționar administrarea, pe an: cheltuielile totale / averea medie (TER)" + (
                    "" if cost is None else f" ({cost[1]})"),
                "rapoartele fondului, rândul 37 al scorului" + ("" if cost is None else f": {cost[2]}"), "Fundamentală"),
    )


def ascunse(fonduri) -> set:
    """Coloanele scoase dintr-un tabel (sau de pe linia unei fișe) după ce conține: fără niciun fond, cele cinci ale
    fondurilor; numai fonduri, cele șase care nu se aplică (BET-FI: tabelul nu se lățește); amestecat, nimic.
    `fonduri`: câte un bool pe fiecare rând (e fond)."""
    ff = list(fonduri)
    return set(COLOANE_FOND) if not any(ff) else set(NU_SE_APLICA_FOND) if all(ff) else set()


def e_fond(ll) -> bool:
    """Linia e a unui fond: coloana „VUAN” nu e goală (la o firmă care nu e fond, e „”)."""
    return any(x.nume == "VUAN" and x.valoare != "" for x in ll or ())


def BANDA(r: float) -> int:
    """+1 la cel puțin 10% peste, −1 la cel puțin 10% sub, 0 între (banda „egal”, aleasă din logică, nu din trecut)."""
    return 1 if r >= 1.1 else -1 if r <= 1 / 1.1 else 0


def total(ll) -> "Coloana":
    """„Total” (autorul, 21.11.2026: „o coloană gen total, un semnal foarte rapid la prima vedere”, „un scor după care să
    ordonez”): câte coloane verzi minus câte roșii; culoarea, după semn. Nu e un scor testat: exercițiu, netestat."""
    from mymoneylab import macro_scor as m
    v = [x.nume for x in ll if x.sens == 1]
    r = [x.nume for x in ll if x.sens == -1]
    n = len(v) - len(r)
    cine = f"verzi: {', '.join(v) or 'niciuna'}; roșii: {', '.join(r) or 'niciuna'}"
    return Coloana("Total", m.semn(n), "câte coloane verzi minus câte roșii are linia; un clic pe ⇅ ordonează tabelul",
                   "numărătoarea culorilor, fără ponderi; fundamentala are cele mai multe coloane colorate, deci "
                   "cântărește mai mult; exercițiu, netestat, judecat numai înainte, în jurnal", "Total",
                   spre="linia", sens=(n > 0) - (n < 0), regula=cine)


def html_linia_standard(c: dict, tipar: bool = False) -> str:
    """Linia standard, sus pe fișă, în locul capului vechi: un rând cu grupele, unul cu coloanele (la mouse, ce e și de
    unde; un clic pe cele din Manual deschide termenul), unul cu cifrele; dedesubt, „Urmează” pe un rând de text
    (autorul, 21.11.2026: „scoate de acolo ce urmează și pune un rând în text dedesubt”) și, pliat, tabelul coloanelor.
    Coloanele, de lățime egală (`colgroup`), titlurile grupelor, centrate. `tipar`: pentru PDF, `IN_TEXT_TIPAR` și
    indicii din care face parte firma, pe un rând de text sub tabel, iar ținta T3, text, nu câmpuri."""
    toate = linia_standard(c)
    u_ = next((x for x in toate if x.nume == "Urmează"), None)
    afara = IN_TEXT + (IN_TEXT_TIPAR if tipar else ()) + tuple(ascunse([e_fond(toate)]))   # fondul: ale lui, nu cele șase
    ll = tuple(x for x in toate if x.nume not in afara)
    grupe = "".join(f'<th class="grup" colspan="{sum(1 for x in ll if x.grup == g)}">{_e(g)}</th>'
                    for g in GRUPE_LINIE if any(x.grup == g for x in ll))
    nume = lambda x: (f'<a href="/manual?c={x.manual}">{titlu_coloana(x.nume)}</a>' if x.manual
                      else f'<a href="#{x.spre}">{titlu_coloana(x.nume)}</a>' if x.spre else titlu_coloana(x.nume))
    cap = "".join(f'<th title="{_e(x.ce)} · {_e(x.de)}">{nume(x)}</th>' for x in ll)
    fel = {1: ' class="bine"', -1: ' class="rau"', 0: ""}
    td = lambda x: (f'<td class="{" ".join(k for k in ({1: "bine", -1: "rau"}.get(x.sens, ""), "scurt" if len(x.valoare) <= 10 else "", "semn" if x.nume == "Trend" and x.valoare != "—" else "") if k)}"'
                    if x.sens or len(x.valoare) <= 10 else "<td")
    rand = "".join(f'{td(x)} title="{_e(x.regula)}"><b>{_e(x.valoare)}</b></td>' for x in ll)
    cuv = {1: "bine", -1: "rău", 0: "—"}
    # și ce stă pe rândul „Și:” (`PE_FISA`): în PDF nu e mouse, explicația lor rămâne aici
    si = ' <span class="um">(pe rândul „Și:”)</span>'
    expl = "".join(f'<tr><td>{_e(x.grup)}</td><td><b>{_e(x.nume)}</b>{si if x.nume in PE_FISA else ""}</td><td>{_e(x.ce)}</td><td>{_e(x.de)}</td>'
                   f'<td{fel[x.sens]}>{_e(x.valoare)}</td><td>{cuv[x.sens]}: {_e(x.regula)}</td></tr>'
                   for x in toate if x in ll or x.nume in PE_FISA)
    urm = ("" if u_ is None else f'<p class="urmeaza-linie"><b>Urmează:</b> {_e(u_.valoare if u_.valoare != "—" else "nimic anunțat în " + SURSA_URMEAZA)}'
           f'{"" if u_.valoare == "—" else f" ({SURSA_URMEAZA})"}.</p>')
    return ((tiparit_t3() if tipar else form_t3({"simbol": c.get("simbol", "")}))
            + f'<div class="linia-standard"><table class="scor-macro egale">{latimi(ll)}<tr>{grupe}</tr><tr>{cap}</tr>'
            f'<tr>{rand}</tr></table></div>{rand_si(toate, c.get("simbol", ""), tipar)}{urm}<p class="nota">Aceleași coloane, în aceeași ordine, pe orice firmă: un rând în '
            'tabelul grupului. Grupele, în ordinea sintezei de dedesubt. Unde scrie „la fișa firmei”, cifra vine cu '
            'analiza firmei. Scorurile (macro, fundamental) și forecasturile sunt exercițiu, netestat: n-au trecut proba pe trecut, nu '
            'sunt recomandări. <span class="bine">Verde</span>, bine, și <span class="rau">roșu</span>, rău, numai '
            'unde o regulă scrisă dă pragul (la mouse pe cifră); fără culoare: cifrele de citit și cele la care regula '
            'și bursa noastră spun invers. Un clic pe numele coloanei duce la Manual sau la locul ei din fișă.</p>'
            '<details class="sectiune"><summary>Ce e fiecare coloană, de unde vine, ce e bine și ce e rău</summary>'
            '<table class="scor-macro"><tr><th>Grupa</th><th>Coloana</th><th>Ce e</th><th>De unde</th><th>Acum</th>'
            f'<th>Bine sau rău</th></tr>{expl}</table></details>')


# culoarea coloanelor care o iau din cifrele firmei, spusă fără firmă, pentru paginile „Analize” și „Forecast”
# (ordinea autorului, 21.11.2026: paginile teoretice arată tot ce s-a făcut, linia cu culorile ei); aceleași praguri
# ca în `linia_standard`, scrise în cuvinte
_RAND_F = lambda nr, ce: (f"culoarea punctului de pe rândul {nr} al scorului fundamental ({ce}): punct pe plus, "
                          "verde; pe minus, roșu; zero, fără culoare")
CULOARE_GENERALA = {
    "Lichid": (f"cât se schimbă într-o zi obișnuită (mediana pe {LICHID_LUNI} luni) față de {_f(LICHID_SUMA, 0)} lei, suma "
                   "ta pentru o acțiune: roșu dacă suma e mai mare decât o zi întreagă (ieși în mai multe zile și îți "
                   f"miști singur prețul: rămâi captiv); verde dacă e cel mult {_pc(LICHID_VERDE, z=0)} dintr-o zi; "
                   "între, fără culoare. Exercițiu, netestat"),
    "Macro": "verdictul scorului macro pe titlu: de la o cincime din maxim în sus, verde; de la o cincime în jos, roșu",
    "Fundamental": "verdictul scorului fundamental: de la o cincime din maxim în sus, verde; de la o cincime în jos, roșu",
    "P/E": _RAND_F(14, "P/E față de mediana proprie pe 10 ani"),
    "P/BV": _RAND_F(15, "P/BV față de mediana proprie pe 10 ani"),
    "EV/EBITDA": _RAND_F(16, "sub 6, bine; peste 12, rău"),
    "ND/EBITDA": _RAND_F(18, "sub 1,5, bine; peste 3,5, rău"),
    "P/E FWD": ("P/E FWD față de P/E: cu cel puțin 10% mai mic, verde (profitul bugetat e mai mare decât cel de acum); "
                "cu cel puțin 10% mai mare, roșu; între, fără culoare. Firmele de stat își bugetează des prudent: "
                "roșul poate fi al bugetului, nu al firmei"),
    "P/VUAN": _RAND_F(36, "la fonduri: P/VUAN față de mediana proprie pe 10 ani și față de celelalte fonduri"),
    "VUAN 12 luni": _RAND_F(28, "la fonduri: randamentul VUAN-ului pe 12 luni față de Fidelis-ul de referință"),
    "VUAN 5 ani": _RAND_F(38, "la fonduri: randamentul VUAN-ului pe 5 ani față de BET-TR"),
    "Costuri": _RAND_F(37, "la fonduri: sub 1,32% pe an, bine; peste 2,3%, rău"),
    "F3": ("dividendul estimat față de cel de anul trecut: cu cel puțin 10% mai mare, verde; cu cel puțin 10% mai mic, "
           "roșu; între, fără culoare. Fără dividend anul trecut: roșu, dacă nici estimarea nu dă nimic; verde, dacă "
           "începe să plătească"),
    "Total": ("câte coloane verzi minus câte roșii are linia, fără ponderi: pe plus, verde; pe minus, roșu. Fundamentala "
              "are cele mai multe coloane colorate, deci cântărește mai mult; exercițiu, netestat, judecat numai "
              "înainte, în jurnal"),
}
# coloanele fiecărei pagini: grupa ei din linie, fără ce stă pe rândul „Și:” (`PE_FISA`; „Persoane fizice”, scoasă din
# tabel pe 23.11.2026, venea din rândul 31 al scorului); „Lichid”, tot în „Firma”, vine din istoricul zilnic, la analiza tehnică
COLOANE_ANALIZEI = {"macro": ("Macro",), "fundamentala": ("Fundamentală",), "tehnica": ("Tehnică", "Lichid"),
                    "forecast": ("Forecast",)}


def html_linia_analizei(ce: str) -> str:
    """Secțiunea „În linia standard” a unei analize (sau a lui „Forecast”), fără firme: coloanele ei din linie, ce e
    fiecare, de unde vine și cum se colorează (verde și roșu după o regulă scrisă; fără culoare, cifrele de citit și
    cele la care regula și bursa noastră au mers invers), plus „Total”."""
    ll = linia_standard({})
    ale = [x for x in ll if (x.grup in COLOANE_ANALIZEI[ce] or x.nume in COLOANE_ANALIZEI[ce]) and x.nume not in IN_TEXT]
    curat = lambda t: re.sub(r", \?$|, din maximum ±…", "", t).replace("—", "istoricul zilnic BVB")

    def culoarea(x) -> tuple:
        if x.nume in CULOARE_GENERALA:
            return "bine / rău", CULOARE_GENERALA[x.nume]
        if x.nume == "RSI":
            return "bine / rău", x.regula
        if "invers" in x.regula:
            return "fără culoare: invers", x.regula
        return "fără culoare: de citit", x.regula
    rr = "".join(f'<tr><td><b>{_e(x.nume)}</b>{" (grupa „Firma”)" if x.grup != dict(GRUPE_LINIE_PAGINI).get(ce, x.grup) else ""}'
                 f'</td><td>{_e(curat(x.ce))}</td><td>{_e(curat(x.de))}</td><td>{_e(culoarea(x)[0])}</td>'
                 f'<td>{_e(culoarea(x)[1])}</td></tr>' for x in ale)
    return ('<h2 id="linia">În linia standard</h2><p>Pe fișa fiecărei firme și pe paginile indicilor, „Ce contează, pe '
            'o linie” pune cifrele firmei pe un singur rând, cu aceleași coloane în aceeași ordine (grupele: '
            + ", ".join(GRUPE_LINIE) + '). Coloanele acestei pagini, fără firme: ce e fiecare, de unde vine și cum se '
            'colorează. <span class="bine">Verde</span> (bine) și <span class="rau">roșu</span> (rău) apar numai unde '
            'o regulă scrisă dă pragul; fără culoare rămân cifrele de citit și cele la care regula spune un lucru, iar '
            'pe bursa noastră, pe trecut, a mers invers (până la decizia ta).</p>'
            '<table class="scor-macro"><tr><th>Coloana</th><th>Ce e</th><th>De unde</th><th>Culoarea</th>'
            f'<th>Regula</th></tr>{rr}</table>'
            f'<p class="nota"><b>Total</b>, ultima coloană a liniei: {_e(CULOARE_GENERALA["Total"])}. Pe '
            'tabelele indicilor, ⇅ ordonează după ea.</p>')


GRUPE_LINIE_PAGINI = (("macro", "Macro"), ("fundamentala", "Fundamentală"), ("tehnica", "Tehnică"), ("forecast", "Forecast"))


def _prima_propozitie(simbol: str) -> str:
    """Prima propoziție din „Pe scurt” al analizei fundamentale (ce face firma, în cuvintele analizei), fără
    parantezele cu cifre; șir gol fără analiză scrisă."""
    p = analize.cale(simbol)
    if p is None:
        return ""
    t = re.sub(r"<[^>]+>", "", analize.parti(p.read_text(encoding="utf-8"))[1])
    t = html.unescape(t).replace("Pe scurt, pentru decizie.", "").strip()
    t = re.split(r"(?<=[a-zăâîșț)])\. (?=[A-ZĂÂÎȘȚ])", t, maxsplit=1)[0].rstrip(".")
    return re.sub(r" \([^()]*\)", "", t) + "."


def html_sinteza_firmei(c: dict) -> str:
    """Sinteza, în cuvinte, pe categorii (autorul, 20.11.2026: „pe categorii: despre firmă ce-i cu ea, după aia macro,
    fundamentale, tehnic, câte un paragraf pentru fiecare cu ce este relevant”): Firma, Macro, Fundamentală, Tehnică,
    în ordinea grupelor liniei de sus și a analizelor de jos; fiecare cifră din `cifre_firmei`."""
    from mymoneylab import macro_scor as m
    sim = c["simbol"]
    pp = []
    firma = [_e(_prima_propozitie(sim))] if "fund" in c else []
    if "capitalizare" in c:
        firma.append(f'La bursă, toată firma costă {_f(c["capitalizare"], 0)} mil. lei (capitalizarea, bvb.ro, '
                     f'{_e(c.get("bvb_zi", "?"))}).')
    if c.get("sector"):
        firma.append(f'În același sector: {_e(", ".join(c["sector"]))}.')
    if c.get("urmeaza"):
        u_ = c["urmeaza"]
        firma.append(f'Urmează: {_e(zi_ro(u_.zi))}, {_e(u_.ce)}.')
    if firma:
        pp.append('<p><b>Firma.</b> ' + " ".join(x for x in firma if x) + '</p>')
    if "scor_m" in c:
        scurt = lambda ce: re.sub(r" \([^()]*\)", "", ce)
        sus = [f'{_e(scurt(ce))} ({m.semn(p)})' for ce, p in sorted(c.get("randuri_m", []), key=lambda x: -abs(x[1])) if p > 0]
        jos = [f'{_e(scurt(ce))} ({m.semn(p)})' for ce, p in sorted(c.get("randuri_m", []), key=lambda x: -abs(x[1])) if p < 0]
        macro = [f'Vântul macro pe {_e(sim)}: <b>{_e(m.semn(c["scor_m"]))} din ±{c["max_m"]}, {_e(c["citire_m"])}</b>.']
        if sus:
            macro.append(f'Ajută: {", ".join(sus)}.')
        if jos:
            macro.append(f'Trag în jos: {", ".join(jos)}.')
    else:
        macro = ['Scorul macro pe titlu nu e încă făcut pentru această firmă.']
    try:
        from mymoneylab import regim
        r = regim.azi()
        macro.append(f'Afară, lumea {_e(r.risc or "—")} (VIX {_f(r.vix)}, la {_e(zi_ro(date.fromisoformat(r.vix_zi)))}); '
                     f'bursa de la București {_e(r.directie or "—")}, {_e(r.agitatie or "—")} (starea pieței, M1).')
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError):
        pass
    pp.append('<p><b>Macro.</b> ' + " ".join(macro) + '</p>')
    if "fund" in c and c["fund"].get("crestere_profit") is None and {28, 36, 38} <= set(c.get("randuri_f", {})):
        # un fond (fișa FP, 25.11.2026): profitul, P/BV și E/P nu i se aplică; se judecă pe VUAN (rândurile 36, 28, 38)
        r = c["randuri_f"]
        pp.append(f'<p><b>Fundamentală.</b> Un fond se judecă pe averea pe acțiune (VUAN), nu pe profit. Discountul: '
                  f'{_e(r[36].cifra.split(";")[0])}. Averea pe acțiune, cu distribuțiile: {_e(r[28].cifra)}; pe 5 ani, '
                  f'{_e(r[38].cifra)}. Scorul fundamental: <b>{_e(m.semn(c["scor_f"]))} din ±{c["max_f"]}, '
                  f'{_e(c["verdict_f"])}</b>.</p>')
    elif "fund" in c:
        n = c["fund"]
        cr = n["crestere_profit"]
        div = {-2: " Dividendele s-au plătit din credite.", 2: " Dividendele s-au plătit din banii firmei."}
        # fără mediană (fișa GREEN, 22.11.2026: un singur an la bursă, rândul 15 necitit), fără comparație
        med = (f', de {_f(n["pbv"] / n["mediana_pbv"])} ori cât era de obicei în ultimii 10 ani (mediana, '
               f'{_f(n["mediana_pbv"])})' if n.get("mediana_pbv") else
               ', fără comparație cu anii trecuți (istoricul la bursă e prea scurt pentru o mediană)')
        pp.append(f'<p><b>Fundamentală.</b> Profitul pe 12 luni {"crește" if cr >= 0 else "scade"} '
                  f'({_f(cr, 1, True)}% la {_e(zi_ro(date.fromisoformat(n.get("zi_crestere") or n["zi"])))}).{div.get(n.get("dividend_26"), "")} '
                  f'Prețul e de {_f(n["pbv"])} ori averea netă (P/BV){med}; la 100 de lei plătiți pe acțiuni, firma '
                  f'face {_f(n["ep"])} lei profit pe an (E/P), față de {_f(n["titluri"])} lei dobândă la Fidelis-ul de '
                  f'referință. Scorul fundamental: <b>{_e(m.semn(c["scor_f"]))} din ±{c["max_f"]}, '
                  f'{_e(c["verdict_f"])}</b>.</p>')
    else:
        pp.append('<p><b>Fundamentală.</b> Analiza fundamentală nu e încă făcută pentru această firmă: sus stau numai '
                  'cifrele din prețuri și cele publicate de bursă (bvb.ro).</p>')
    if "m200" in c:                 # analiza tehnică pe scurt cere media pe 200 de ședințe
        rsi = c["rsi"]
        cum = ("prea repede în sus" if rsi > 70 else "prea repede în jos" if rsi < 30
               else "nici prea repede în sus, nici în jos")
        pp.append(f'<p><b>Tehnică.</b> Prețul e {_e(analiza_tehnica.stare(c["trend"]))}: {_f(c["pret"])} lei, '
                  f'{_e(analiza_tehnica.fata(c["pret"] / c["m200"] - 1))} media pe 200 de ședințe ({_f(c["m200"])}); '
                  f'pe 12 luni {_pc(c["r12"], True)}, pe 3 luni {_pc(c["r3"], True)}, cu dividende; cu '
                  f'{_pc(c["sub_varf"])} sub vârful din {_e(zi_ro(c["zi_varf"]))}. A mers {cum} (RSI {_f(rsi, 1)}). '
                  'Semnele tehnice descriu: adunate într-un scor, n-au trecut proba pe trecut.</p>')
    return '<div class="analiza">' + "".join(pp) + '</div>'


def html_forecast_titlu(f, c: dict, pv: float | None) -> str:
    """Forecasturile pe titlu (decizia autorului, 20.11.2026: forecasturile intră pe fișa fiecărei firme): „acum”, pe
    cifrele cele mai noi, refăcut la fiecare deschidere (`forecast_titlu`, regulile planurilor T1–T4), lângă jurnal,
    care nu se rescrie, ca pe pagina „Forecast”. Nimic nu se scrie de aici."""
    from mymoneylab import forecast_titlu as ft, pagina_analize as pa
    sim = c["simbol"]
    plan = {x.cod: x for ff in pa.FORECASTURI.values() for x in ff}
    try:
        s = tehnic.serie(sim)
    except (OSError, ValueError, KeyError):
        s = None
    rr = []
    rand = lambda cod, nume, acum, jurnal, judeca: (f'<tr><td><b>{MAN_COD.get(cod, _e(cod))}</b></td><td title="se judecă: {_e(judeca)}">'
                                                    f'{_e(nume)}</td><td>{acum}</td><td>{jurnal}</td></tr>')
    neinceput = lambda cod: ("neînceput: încă nescris" if pa.stare(plan[cod]).startswith("neînceput")
                             else _e(pa.stare(plan[cod])))
    if "p9" in c:
        x, e = c["p9"], c.get("judecata_p9")
        rr.append(rand("F2", "profitul pe 9 luni peste anul trecut (trimestrul III 2026; în jurnal, P9)",
                       "nu se reface: se scrie o dată, înaintea raportului",
                       f'scris {_e(zi_ro(date.fromisoformat(x.scris)))}: <b>{_e(_sanse_p9(x))}</b>; se judecă '
                       + (f"după raportul din {zi_ro(e.zi)}" if e else "după raportul pe trimestrul III"),
                       plan["F2"].se_judeca))
    if "fund" in c:
        n = c["fund"]
        rr.append(rand("F1", plan["F1"].nume, f'E/P {_f(n["ep"])}% (P/E {_f(n["pe"])}), P/BV {_f(n["pbv"])}; locul în '
                       'grup (cât de ieftin față de celelalte), în „Locul în grup”, sub tabelul indicelui', neinceput("F1"), plan["F1"].se_judeca))
        rr.append(rand("F3", plan["F3"].nume, "— (se socotește în seara rezultatului anual preliminar)",
                       neinceput("F3"), plan["F3"].se_judeca))
        rr.append(rand("F4", plan["F4"].nume, f'scorul {_e(c["semn_f"])} din ±{c["max_f"]}; locul '
                       'în grup, în „Locul în grup”, sub tabelul indicelui', neinceput("F4"), plan["F4"].se_judeca))
    try:                     # F6, etapa G, pasul 5: locul între cele 33; în jurnal, în grup, lângă F5
        from mymoneylab import model_f6
        l6 = model_f6.loc_pe_univers(sim, date.today())
    except (OSError, ValueError, KeyError, ArithmeticError):
        l6 = None
    if l6 is not None:
        rr.append(rand("F6", plan["F6"].nume, f'<b>locul {l6[0]} din {l6[1]}</b> între cele 33 (nota {_f(l6[2], 3)}; '
                       'locurile, de la 0 la 1: ' + ", ".join(f"{_e(k)} {_f(x)}" for k, x in zip(model_f6.INTRARI, l6[3]))
                       + '); în jurnal, locul în grup, lângă F5', neinceput("F6"), plan["F6"].se_judeca))
    if s is not None and len(s.tr) > ft.SEDINTE_SIGMA:
        a = ft.t1(s)
        rr.append(rand("T1", plan["T1"].nume, f'<b>{_e(a.directie)} · {_e(a.agitatie or "—")} · {_e(a.varf)}</b> '
                       f'(volatilitatea pe 20 de ședințe {_pc(a.volatilitate)}, de obicei {_pc(a.mediana)}; '
                       f'{_pc(a.sub_varf)} sub maximul pe un an)', neinceput("T1"), plan["T1"].se_judeca))
        b = ft.t2(s)
        rr.append(rand("T2", plan["T2"].nume, f'<b>între {_f(b.jos)} și {_f(b.sus)}</b> peste 20 de ședințe, în 8 cazuri '
                       f'din 10 (pornind de la {_f(b.pret)}; mișcarea obișnuită pe zi, σ, {_pc(b.sigma, z=2)})'
                       + (f'; reperul, din istoria titlului: {_f(b.reper_jos)}–{_f(b.reper_sus)}' if b.reper_jos else ""),
                       neinceput("T2"), plan["T2"].se_judeca))
        t3 = ft.t3(s, pv) if pv else None
        rr.append(rand("T3", plan["T3"].nume, (
            f'<b>{t3.sanse[20] * 100:.0f}% într-o lună, {t3.sanse[60] * 100:.0f}% în trei luni</b> să atingă PREȚ '
            f'VÂNZARE {_f(pv, 4)} (de la {_f(t3.pret)})' + (
                f'; reperul: {t3.reper[20] * 100:.0f}%, {t3.reper[60] * 100:.0f}%' if len(t3.reper) == 2 else ""))
            if t3 else ("— (ai PREȚ VÂNZARE sub prețul zilei)" if pv else "— (nu ai poziție cu PREȚ VÂNZARE)"),
            neinceput("T3"), plan["T3"].se_judeca))
        vec = {}
        for v in analiza_tehnica.sectorul(sim):
            try:
                vec[v] = tehnic.serie(v)
            except (OSError, ValueError, KeyError):
                pass
        r6, fata_sector = ft.t4(s, vec)
        rr.append(rand("T4", plan["T4"].nume, f'pe 6 luni, cu dividende, {_pc(r6, True)}'
                       + (f'; față de media {_e(", ".join(vec))}: {_f(fata_sector * 100, 1, True)} puncte'
                          if fata_sector is not None else "") + '; locul în grup, în „Locul în grup”, sub tabelul indicelui',
                       neinceput("T4"), plan["T4"].se_judeca))
    if not rr:
        return ""
    return (f'<h3 id="forecasturi-titlu">Forecasturile pe {_e(sim)}</h3><table class="scor-macro"><tr><th></th>'
            '<th>Forecastul</th><th>Acum, pe cifrele cele mai noi</th><th>Jurnalul</th></tr>'
            + "".join(rr) + '</table><p class="nota">„Acum” se reface la fiecare deschidere a paginii, după regulile '
            'scrise înaintea primei scrieri (<code>docs/Jurnal-forecast.md</code>); jurnalul rămâne cum s-a scris, '
            'la data lui, și după el se judecă (cum, la mouse pe nume; pe larg, pe <a href="/forecasturi">pagina '
            '„Forecast”</a>). Exercițiu, netestat: '
            'niciunul n-a trecut încă proba.</p>')


def html_pozitia_scurt(f, ctx, valoare_cont: Decimal | None, tinta: Decimal | None, pv, tipar: bool = False) -> str:
    """Poziția pe un rând (varianta A): câte ai, cât ai plătit, break-even-ul, netul dacă vinzi acum, pragul de ieșire și
    PREȚ VÂNZARE, cu ținta de schimbat; pe larg, mai jos."""
    p = f.pozitie
    if p is None:
        return '<h3>Poziția ta</h3><p class="nota">Nu ții această acțiune.</p>'
    c = calcul_intrare(f, ctx, valoare_cont, tinta, date.today())
    prag = c[4].prag if c and c[4] is not None else None
    net = (f'<span{_culoare(p.net)}>{_lei(p.net, 2, True)} lei</span> net' if p.net is not None else "—")
    return ('<h3>Poziția ta</h3><table class="scor-macro"><tr><th>Ai</th><th>Ai plătit</th><th>Break-even</th>'
            '<th>Dacă vinzi acum</th><th>Pragul de ieșire</th><th>PREȚ VÂNZARE</th></tr>'
            f'<tr><td>{p.cantitate} acțiuni</td><td>{_lei(p.platit)} lei</td><td>{_lei(p.break_even, 4)}</td>'
            f'<td>{net}</td><td>{_f(prag)}</td><td>{_f(pv, 4)}</td></tr></table>'
            + html_tinta(f, prima_pagina.TINTA_ACTIUNI if tinta is None else tinta, tipar)
            + '<p class="nota">Pe larg (costul refăcut, vânzarea la ultimul preț, dacă mai cumperi): '
            '<a href="#pozitia">mai jos</a>.</p>')


def html_fisa(f, c: grafic_tehnic.Cerere | None = None, cap: dict | None = None, tipar: bool = False,
              tinta: Decimal | None = None, d: dict | None = None, valoare_cont: Decimal | None = None,
              p=None, suma: Decimal | None = None) -> str:
    """Pagina companiei, în varianta A (aleasă de autor pe 20.11.2026; `PARTI_COMPANIE`): sus, linia standard, pe
    grupe; sinteza pe categorii, forecasturile pe titlu, ce urmează, poziția; apoi graficul, apoi Macro, Fundamentală,
    Tehnică, la fel („pe scurt” la vedere, restul pliat), poziția pe larg, cifrele, dividendele. `tipar`: pentru PDF (autorul, 16.11.2026:
    „toată analiza trebuie să poată fi exportată”), secțiunile deschise și fără butonul PDF. `p`: portofoliul, pentru
    „Dacă mai cumperi”; `suma`: suma scrisă de autor (fără ea, cea din regula de intrare)."""
    from mymoneylab import macro_scor as m
    scurt, fundamentala, macro = html_fundamentala(f.simbol, macro_afara=True)
    scurt = scurt.replace("<b>Pe scurt, pentru decizie.</b>", "<b>Fundamental, pe scurt.</b>", 1)
    ctx = context_grafic(f, d or {})
    try:
        pv = prima_pagina.tinta_actiune(f, prima_pagina.TINTA_ACTIUNI if tinta is None else tinta)[0] if f.pozitie else None
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
        pv = None
    scurt_t, tehnica = html_tehnica(f.simbol, ctx, tabel_intrare_iesire(f, ctx, valoare_cont, tinta),
                                    float(pv) if pv is not None else None, pliat=True)
    cifre = cifre_firmei(f.simbol, cap, pv=float(pv) if pv is not None else None)
    mai = ""
    if p is not None:
        din_regula = suma is None
        s_ = suma_regulii(f, ctx, valoare_cont, tinta, date.today()) if din_regula else float(suma)
        mai = html_daca_mai_cumperi(f.simbol, p, s_, din_regula)
    pdf = ("" if tipar else f'<a class="buton" href="/rapoarte/fisier?ce={COMPANIE}&simbol={quote(f.simbol)}'
           f'&perioada={c.perioada if c else "1A"}'
           f'{"" if tinta is None else "&tinta=" + quote(raport._n(tinta, 2))}&format=pdf" title="toată pagina '
           'companiei, cu analizele desfăcute, ca fișier PDF">PDF</a>')
    bara = ('<nav class="parti">' + " · ".join(f'<a href="#{a}">{_e(t)}</a>' for a, t in PARTI_COMPANIE)
            + f'<span class="dreapta">{pdf}</span></nav>')
    parte = lambda a, titlu, h: f'<section class="fisa" id="{a}"><h2>{titlu}</h2>{h}</section>'
    vecini = analiza_tehnica.sectorul(f.simbol)
    zi = f'prețul la {zi_ro(cifre["zi"])}' if "zi" in cifre else ""
    sector = f'în același sector: {", ".join(vecini)}' if vecini else ""
    macro_corp = ((f'<div class="analiza"><p><b>Macro, pe scurt.</b> Pe {_e(f.simbol)}: <b>{_e(m.semn(cifre["scor_m"]))} '
                   f'din ±{cifre["max_m"]}, {_e(cifre["citire_m"])}</b>. Pe fiecare rând al scorului macro general, dacă atinge firma și de ce; '
                   'tabelul și cât contează fiecare factor pe titlu, în secțiunea de mai jos. Exercițiu, netestat. Scorul '
                    'general și starea pieței: <a href="/analize?ce=macro">„Analize” → Macro</a>; M1 și M2 acum: '
                   '<a href="/forecasturi">pagina „Forecast”</a>.</p></div>' if "scor_m" in cifre else "") + macro if macro else
                  (f'<div class="analiza"><p><b>Macro, pe scurt.</b> Pe {_e(f.simbol)}: <b>{_e(m.semn(cifre["scor_m"]))} '
                   f'din ±{cifre["max_m"]}, {_e(cifre["citire_m"])}</b>, cu punctele scorului general: cum ajunge fiecare '
                   'canal la această firmă nu e încă scris (fișa ei de mână, planul fișelor pe firme, pasul 5). Exercițiu, '
                   'netestat. Scorul general și starea pieței: <a href="/analize?ce=macro">„Analize” → Macro</a>.</p>'
                   + pliata("Scorul macro pe titlu, rând cu rând (tabelul)", tabel_macro_titlu(f.simbol), "tabel-macro")
                   + '</div>') if "scor_m" in cifre else
                  '<p class="nota">Scorul macro pe titlu nu se poate calcula acum; starea pieței, pe '
                  '<a href="/analize?ce=macro">„Analize” → Macro</a>.</p>')
    h = (f'<h1 class="titlu">{_e(f.simbol)}{" — " + _e(f.nume) if f.nume else ""}</h1>'
            f'<p class="ajutor">{_e(" · ".join(x for x in (zi, sector) if x))}. Sus, linia cu ce contează; dedesubt, '
            'sinteza pe categorii, forecasturile și poziția; apoi graficul și cele trei analize, fiecare cu „pe scurt” '
            'la vedere și restul pliat. Fiecare cifră are formula și sursa lângă ea.</p>'
            + bara + parte("linia", "Ce contează, pe o linie", html_linia_standard(cifre, tipar) + html_sector(f.simbol))
            + parte("sinteza", "Sinteza", html_sinteza_firmei(cifre)
                     + html_forecast_titlu(f, cifre, float(pv) if pv is not None else None) + html_urmeaza(f.simbol)
                     + html_pozitia_scurt(f, ctx, valoare_cont, tinta, float(pv) if pv is not None else None, tipar))
            + parte("pretul", "Graficul", html_fata_de_indice(f.simbol)
                    + html_grafic_actiune(f, c or grafic_tehnic.Cerere(f.simbol), ctx))
            + parte("macro", "Macro", macro_corp)
            + parte("fundamentala", "Fundamentală", scurt + fundamentala)
            + parte("tehnica", "Tehnică", scurt_t + tehnica)
            + parte("istoria", "Ce a urmat, pe istoria firmei", html_istoria(f.simbol))
            + parte("conducerea", "Conducerea: ce a cumpărat și ce a vândut", html_conducerea(f.simbol))
            + parte("valoarea", "Prețul obișnuit, la nivelul obișnuit al firmei", html_valoarea_corecta(f.simbol))
            + parte("pozitia", "Poziția, pe larg", html_pozitia(f, tinta, tipar, cu_tinta=False) + mai)
            + parte("cifrele", "Cifrele firmei, la data lor", html_cifre(f, cap, cifre))
            + parte("dividendele", "Dividendele", html_dividende(f)) +
            '<p><b>Formulele:</b> (pe larg, în <a href="/manual#fisa">manual</a>)</p><ul class="legenda">'
            + "".join(f"<li>{_e(x)}</li>" for x in fisa_actiune.LEGENDA) + "</ul>" + DESCHIDE_JS)
    return h.replace('<details class="sectiune"', '<details open class="sectiune"') if tipar else h


def html_inventar_firme(rr: list | None = None, linii: dict | None = None) -> str:
    """Universul fișelor (pasul 1 al planului fișelor pe firme, aprobat de autor pe 20.11.2026): pe fiecare simbol,
    familia, ce date are (`inventar_firme`) și câte coloane ale liniei de pe fișă sunt goale azi. Pe „Acțiuni”, nu pe
    „Analize”: „Analize” nu are nicio firmă (decizia autorului, 18.11.2026). `linii`: {simbol: linia}, pentru probe."""
    from mymoneylab import inventar_firme as inv
    rr = inv.inventar() if rr is None else rr
    if linii is None:
        linii = {}
        for r in rr:
            try:
                linii[r.simbol] = linia_standard(cifre_firmei(r.simbol))
            except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
                linii[r.simbol] = None
    gol = lambda x: x.valoare in ("—", "la fișa firmei")
    cap = "".join(f"<th>{_e(k)}</th>" for k in ("Simbolul", "Familia") + inv.SURSE + ("Linia, goale",))

    def rand(r) -> str:
        ll = linii.get(r.simbol)
        ll = ll if ll is None else tuple(x for x in ll if x.nume not in ascunse([e_fond(ll)]))
        goale = "—" if ll is None else f"{sum(1 for x in ll if gol(x))} din {len(ll)}"
        titlu = "" if ll is None else ", ".join(x.nume for x in ll if gol(x))
        return (f'<tr><td><a href="/actiuni?simbol={quote(r.simbol)}">{_e(r.simbol)}</a></td><td>{_e(r.familia)}</td>'
                + "".join(f"<td>{_e(r.surse[k] or '—')}</td>" for k in inv.SURSE)
                + f'<td class="nr" title="{_e(titlu)}">{goale}</td></tr>')
    lipsa = ", ".join(f"{_e(k)} la {n}" for k in inv.SURSE if (n := sum(1 for r in rr if k in r.lipsesc)))
    afara = [r.simbol for r in rr if r.simbol in inv.IN_AFARA]      # B73: fiecare număr spune ce numără
    cate = (f'{_e(cu_de(len(rr), "simboluri"))}: {_e(cu_de(len(rr) - len(afara), "simboluri"))} din {inv.INDICE}'
            + (f' și {_e(", ".join(afara))}, cerut în afara lui' if afara else ""))
    return (f'<h1 class="titlu">Universul fișelor</h1><p class="ajutor">{cate}. Pe fiecare: ce date are fișa azi (ziua '
            'sau anul celei mai noi) și câte coloane ale liniei de sus sunt goale (la mouse, care). Un clic pe simbol '
            'deschide fișa. E lista de lucru a planului fișelor: scade pe măsură ce firmele se completează.</p>'
            f'<table class="strans"><thead><tr>{cap}</tr></thead><tbody>{"".join(rand(r) for r in rr)}</tbody></table>'
            f'<p class="nota">Lipsesc: {lipsa or "nimic"}. „Raport la zi”: ultimul raport periodic transcris (din el, '
            'P/E-ul nostru); „calendar”: calendarul financiar bvb.ro (rândul „Urmează”); „fișier de cifre” și „macro '
            'pe firmă”: lucrul de mână al fișei. T3 e gol aici pe orice simbol: cere PREȚ VÂNZARE, deci poziția ta, pe fișă. Ce nu acoperă: dacă cifra e la zi față de raportul publicat (asta, '
            '„de reactualizat”, pe fișă).</p>')


# Indicii de pe „Acțiuni” (cererea autorului, 21.11.2026: „pe pagina de acțiuni trebuie să facem indicii și să punem
# acțiunile acolo, ca să am pe ce să dau să văd analizele pe ei”; „nu facem toți: BET, BET-XT, BET-FI și BET energie”):
# indicele, cum îl scrie bvb.ro, și ce adună, în cuvinte.
INDICI_ACTIUNI = (
    ("BET", "cele mai tranzacționate firme de pe piața principală a BVB"),
    ("BET-XT", "cele mai tranzacționate firme, cu fondurile de investiții (universul fișelor)"),
    ("BET-FI", "fondurile de investiții (fostele SIF-uri și Fondul Proprietatea)"),
    ("BET-NG", "energia și utilitățile"),
)


def butoane_actiuni(ales: str) -> str:
    """Rândul de butoane de pe „Acțiuni”: „Acțiuni”, firmele cu analiza făcută (autorul, 21.11.2026: „pe prima, numită
    «Acțiuni», vor fi toate la care avem analiza”), apoi cei patru indici (`INDICI_ACTIUNI`)."""
    bb = [("/actiuni", "Acțiuni", "")] + [(f"/actiuni?indice={quote(i)}", i, i) for i, _ in INDICI_ACTIUNI]
    return '<div class="alege">' + " ".join(
        f'<a class="buton{"" if k == ales else " contur"}" href="{h}">{_e(t)}</a>' for h, t, k in bb) + '</div>'


_linii_indici, _lacat_indici = {}, threading.Lock()


def _componenta_indici() -> dict:
    from mymoneylab import indici_bvb
    try:
        return json.loads(indici_bvb.COMPONENTA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def linii_indici(simboluri=None) -> dict:
    """{simbol: (are fișă completă, linia standard sau None)} pe firmele indicilor de pe „Acțiuni”, din memorie: se
    refac numai după date noi (`semnatura`) sau într-o zi nouă (BET-XT, ~4 s de calculat, autorul, 18.11.2026: „când
    trec de la o pagină la alta durează mult”). Fără `simboluri`, toate firmele celor patru indici (`pregateste`)."""
    if simboluri is None:
        ind = _componenta_indici().get("indici", {})
        simboluri = list(dict.fromkeys(s for i, _ in INDICI_ACTIUNI for s in ind.get(i, [])))
    with _lacat_indici:
        cheie = (semnatura(), date.today(), t3_setare())
        if _linii_indici.get("cheie") != cheie:
            _linii_indici.clear()
            _linii_indici["cheie"] = cheie
        for s in simboluri:
            if s not in _linii_indici:
                try:
                    c = cifre_firmei(s)
                    _linii_indici[s] = ("fund" in c, linia_standard(c))
                    _linii_indici[("grup", s)] = {**{k: c.get(k) for k in loc_grup.CHEI},   # locul în grup (etapa F)
                                                  "pe": pe_grup(c),
                                                  "mediana_pbv": (c.get("fund") or {}).get("mediana_pbv"),
                                                  **cifre_grup_fond(c)}
                    _linii_indici[("sector", s)] = cifre_sector(s, c, _linii_indici[s][1])   # firma cu tot sectorul
                except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
                    _linii_indici[s] = (False, None)
        return {s: _linii_indici[s] for s in simboluri}


def _numar_linie(v: str) -> float | None:
    """Cifra din linie („15,18”, „−1,7”, „1.234,5”) ca număr; None la „—”, „·” sau text."""
    try:
        return float(v.replace(".", "").replace(",", ".").replace("−", "-").replace("+", ""))
    except (AttributeError, ValueError):
        return None


def cifre_sector(simbol: str, c: dict, linia) -> dict:
    """Cifrele pentru „firma cu tot sectorul” (`sector.INDICATORI`): P/E, P/BV, EV/EBITDA, ROE și „6 luni” din linie
    (aceleași cifre ca sus), marja netă din chenarul „Rentabilitatea” (`rentabilitate`, pe ultimele 12 luni)."""
    ll = {x.nume: x.valoare for x in linia or ()}
    rez = {k: _numar_linie(ll.get(n, "—")) for n, k in (("P/E", "pe"), ("P/BV", "pbv"), ("EV/EBITDA", "ev_ebitda"),
                                                   ("ROE", "roe"), ("6 luni", "r6"))}
    if rez["pe"] is None:           # pe pierdere, linia scrie „—”; aici intră P/E-ul negativ și ia locul cel mai slab
        rez["pe"] = pe_grup(c)      # (`sector.INGRIJORARE`), ca la F1 (planul F pe BET, pasul 0)
    try:
        from mymoneylab import rentabilitate as rt, trimestre as tr
        d = tr.incarca(simbol)
        t = d.get("pe_trimestre", {})
        ii = rt.calculeaza(c, t.get("cumulate", {}), t.get("baza", "grupul"), d.get("randuri", {}))
        rez["marja"] = next((float(i.valoare) for i in ii if i.nume == "marja netă" and i.valoare is not None), None)
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
        rez["marja"] = None
    return rez


def html_fata_de_indice(simbol: str, s=None, zv=None, zv_tr=None) -> str:
    """Firma față de indicele ei, la vedere, lângă graficul cu „Compară” (etapa F, pasul 3, `sector.fata_de_indice`):
    pe firmele BET-NG, față de BET-NG, fără dividende; pe celelalte din BET (fără fonduri), cu dividende față de BET-TR
    (`html_fata_de_bet`); pe cele din BET-XT din afara BET, cu dividende față de BET-XT-TR. `s`, `zv`, `zv_tr`: seria firmei și (zilele, valorile) indicilor, pentru teste."""
    from mymoneylab import indici_bvb, sector as se
    ind = _componenta_indici().get("indici", {})
    if simbol not in ind.get(se.GRUP, []):
        bet, _ = fara_fonduri(se.GRUP_BET, ind.get(se.GRUP_BET, []))
        if simbol in bet:
            return html_fata_de_bet(simbol, s, zv, zv_tr)
        xt, _ = fara_fonduri(GRUP_JURNAL, ind.get(GRUP_JURNAL, []))
        return html_fata_de_bet(simbol, s, zv, zv_tr, GRUP_JURNAL) if simbol in xt else ""
    try:
        s = s if s is not None else tehnic.serie(simbol)
        zv = zv if zv is not None else indici_bvb.zilnic(se.GRUP)
    except (OSError, ValueError, KeyError):
        return ""
    r = se.fata_de_indice(s, *zv) if zv else None
    if r is None:
        return ""
    return (f'<p class="fata-indice"><b>Față de indicele ei:</b> pe 6 luni, de la {zi_ro(r.de_la)} la {zi_ro(r.pana)}, '
            f'<b>{_e(simbol)} {_pc(r.firma, True)}</b>, <b>{_e(r.indice)} {_pc(r.ind, True)}</b> (diferența '
            f'<b>{_f(r.diferenta, 1, True)} puncte</b>), amândouă fără dividende, fiindcă {_e(r.indice)} se publică numai '
            f'așa. Cu dividendele reinvestite, ca la T4, {_e(simbol)} {_pc(r.firma_tr, True)}. Indicele vine din '
            f'buletinul lunar al bursei, publicat în luna următoare: de aceea se oprește la {zi_ro(r.pana)}. Pe grafic, '
            f'„Compară” cu {_e(r.indice)} arată drumul zi cu zi.</p>')


def html_fata_de_bet(simbol: str, s=None, zv=None, zv_tr=None, indice: str | None = None) -> str:
    """Firma din BET care nu e de energie, față de BET-TR (planul F pe BET, pasul 3, aprobat de autor pe 4.12.2026): pe 6
    luni, firma cu dividendele reinvestite față de BET cu dividendele reinvestite; fără dividende, față de BET, alături,
    ca informație. Fereastra se oprește la ultima zi a indicilor (buletinul lunar al bursei). `indice`: implicit BET
    (cu BET-TR); pe cele 4 firme din BET-XT din afara BET, BET-XT, cu BET-XT-TR (planul clasamentului pe BET-XT, pasul
    2, aprobat de autor pe 5.12.2026)."""
    from mymoneylab import indici_bvb, sector as se
    ind = indice or se.GRUP_BET
    ind_tr = se.INDICE_TR if ind == se.GRUP_BET else ind + "-TR"
    try:
        s = s if s is not None else tehnic.serie(simbol)
        zv = zv if zv is not None else indici_bvb.zilnic(ind)
        zv_tr = zv_tr if zv_tr is not None else indici_bvb.zilnic(ind_tr)
    except (OSError, ValueError, KeyError):
        return ""
    r = se.fata_de_indice(s, *zv, indice=ind, tr=zv_tr, indice_tr=ind_tr) if zv and zv_tr else None
    if r is None:
        return ""
    return (f'<p class="fata-indice"><b>Față de indicele ei:</b> pe 6 luni, de la {zi_ro(r.de_la)} la {zi_ro(r.pana)}, '
            f'cu dividendele reinvestite la amândouă, <b>{_e(simbol)} {_pc(r.firma_tr, True)}</b>, '
            f'<b>{_e(r.indice_tr)} {_pc(r.ind_tr, True)}</b> (diferența <b>{_f(r.diferenta_tr, 1, True)} puncte</b>). '
            f'{_e(r.indice_tr)} e {_e(r.indice)} cu dividendele reinvestite, deci o firmă care plătește dividende nu iese '
            f'mai bună doar din cauza lor. Fără dividende, ca informație: {_e(simbol)} {_pc(r.firma, True)}, '
            f'{_e(r.indice)} {_pc(r.ind, True)} (diferența {_f(r.diferenta, 1, True)} puncte). Indicii vin din '
            f'buletinul lunar al bursei, publicat în luna următoare: de aceea se oprește la {zi_ro(r.pana)}. Pe grafic, '
            f'„Compară” cu {_e(r.indice)} arată drumul zi cu zi.</p>')


def html_istoria(simbol: str, d: dict | None = None) -> str:
    """„Ce a urmat, pe istoria firmei” (etapa G, pasul 1, `istoria_firmei`): pe fiecare fel de întâmplare, câte cazuri și
    ce a făcut prețul după o lună și după trei luni, lângă o zi oarecare a firmei și lângă același fel pe toate cele 33;
    sub tabel, câte diferențe mari ar ieși din noroc; cazurile, pliate. Numai informație: fără culori, fără puncte."""
    from mymoneylab import istoria_firmei as ist
    d = ist.citeste() if d is None else d
    if d is None:
        return ('<p class="nota">Istoria firmei nu e încă socotită: <code>py -m mymoneylab.istoria_firmei --scrie</code>.</p>')
    s = simbol.upper()
    if s not in d["firme"]:
        return (f'<p class="nota">Istoria se socotește pe cele 33 de firme ale etapei G (BET-XT și {", ".join(ist.IN_PLUS)}); '
                f'{_e(s)} nu e printre ele.</p>')
    f = d["firme"][s]
    rr = {(x[0], x[1]): x for x in ist.randuri(d, s)}
    pc = lambda x: "—" if x is None else f"{x * 100:.0f}%"
    r_ = lambda x: "—" if x is None else _pcn(x, True) + "%"

    def celule(fel, k) -> str:
        _, _, n, sus, med, pb, mb, _, mr = rr[(fel, k)]
        if sus is None:
            return '<td colspan="3">prea puține</td>'
        return f'<td>{pc(sus)}{" *" if mr else ""}</td><td>{r_(med)}</td><td>{pc(pb)}</td>'

    def rand(fel) -> str:
        n20, n60 = rr[(fel, 20)][2], rr[(fel, 60)][2]
        tot = rr[(fel, 60)][7]
        return (f'<tr><td class="st">{_e(fel)}</td><td>{n20}{"" if n60 == n20 else f" / {n60}"}</td>'
                f'{celule(fel, 20)}{celule(fel, 60)}<td>{pc(tot) if fel != ist.OARECARE else ""}</td></tr>')
    cazuri = "".join(f'<li><b>{_e(fel)}</b> ({len(cc)}): {_e(", ".join(f"{ce} ({zi_ro(date.fromisoformat(z))})" for ce, z in cc) or "niciunul")}</li>'
                     for fel, cc in f["cazuri"].items())
    nor = "; ".join(f"după {'o lună' if k == '20' else 'trei luni'}, din {n} tabele (o firmă, un fel, cu cel puțin "
                    f"{ist.MIN_CAZURI} cazuri), {m} arată o diferență mare; din noroc, de așteptat ~{e:.0f}"
                    for k, (n, m, e) in d["noroc"].items())
    return ('<div class="analiza"><p>De câte ori s-a întâmplat ceva cu firma (rezultatele, dividendul, o lună de cădere sau '
            'de urcare) și ce a făcut prețul după aceea, cu dividendele: după o lună de bursă (20 de ședințe) și după trei '
            '(60). Alături, <b>o zi oarecare</b> a firmei, ca reper, și <b>același fel pe toate cele 33 de firme</b>. Numai '
            'informație, nu semnal: nimic de aici nu intră în scoruri sau în jurnal.</p>'
            '<table class="scor-macro istoria"><tr><th rowspan="2">Ce s-a întâmplat</th><th rowspan="2">Cazuri</th>'
            '<th colspan="3">după o lună</th><th colspan="3">după trei luni</th><th rowspan="2">pe toate 33,<br>mai sus '
            'după trei luni</th></tr><tr><th>mai sus în</th><th>mediana</th><th>peste BET în</th><th>mai sus în</th>'
            f'<th>mediana</th><th>peste BET în</th></tr>{"".join(rand(x) for x in (ist.OARECARE,) + ist.FELURI)}</table>'
            f'<p class="nota">„Mai sus în”: în câte din cazuri prețul cu dividende a fost mai sus decât în ziua de pornire; '
            f'„peste BET”: a urcat mai mult decât BET cu dividende (BET-TR, buletinele BVB, până la '
            f'{zi_ro(date.fromisoformat(d["piata_pana_la"]))}); „cazuri”: la o lună / la trei luni, unde diferă. „*”: '
            f'diferență mare, cel puțin {ist.DIFERENTA_MARE * 100:.0f} de puncte față de ziua oarecare. <b>Din noroc</b>: {_e(nor)} '
            f'(aceleași numere de cazuri în zile luate la întâmplare, de {_f(d["rulari"], 0)} ori). Deci o diferență mare pe '
            f'o singură firmă nu spune singură nimic.</p>'
            + pliata("Cazurile, pe fiecare fel (ziua de pornire)", f'<ul class="legenda">{cazuri}</ul>', "istoria-cazuri")
            + f'<p class="nota">Pragurile, fixate înaintea primei rulări: {_e(d["planul"])}. Socotit la '
            f'{zi_ro(date.fromisoformat(d["scris"]))}, pe istoria de la {zi_ro(date.fromisoformat(f["de_la"]))}. Ce nu '
            'acoperă: firmele ieșite de pe bursă lipsesc; cazurile din aceleași zile nu sunt independente; profitul e al '
            'companiei singure; ziua dividendului e a raportului anual (propunerea poate veni mai devreme sau mai târziu); un '
            'dividend lipsă din arhiva bvb.ro iese „oprit”. Exercițiu, netestat.</p></div>')


def html_conducerea(simbol: str, d: dict | None = None, proba: dict | None = None, azi: date | None = None) -> str:
    """„Conducerea, în ultimele 12 luni” (etapa G, pasul 2; planul C1, „Pe fișă”, din `docs/Jurnal-forecast.md`): câte
    cumpărări și vânzări, netul în lei, fiecare notificare cu legătura ei, cele necitite numărate, cu motivul. Numai
    informație: proba C1 pe trecut n-a trecut."""
    from mymoneylab import conducerea, conducerea_c1 as c1
    s = simbol.upper()
    d = c1.ultimele_12(s, azi) if d is None else d
    if d is None:
        return (f'<p class="nota">Notificările conducerii se citesc pe cele 33 de firme ale etapei G (BET-XT și '
                f'GREEN, OIL, PTR, RRC); {_e(s)} nu e printre ele.</p>')
    proba = c1.citeste() if proba is None else proba
    zi_ = lambda z: zi_ro(datetime.strptime(z, "%d.%m.%Y %H:%M:%S").date())
    leg = lambda pp: " ".join(f'<a href="{_e(u)}" target="_blank" rel="noopener">PDF{f" {k}" if len(pp) > 1 else ""}</a>'
                              for k, u in enumerate(pp, 1))
    de_la, pana = zi_ro(date.fromisoformat(d["de_la"])), zi_ro(date.fromisoformat(d["pana_la"]))
    cate = lambda k, unu, multe: f"{k} {unu if k == 1 else multe}"
    if d["notificari"]:
        cap = (f'<p><b>Conducerea, în ultimele 12 luni: {cate(d["cumparari"], "cumpărare", "cumpărări")}, '
               f'{cate(d["vanzari"], "vânzare", "vânzări")}, net '
               f'{_lei(d["net"], 0, True)} lei</b> (cumpărări {_lei(d["valoare_cumparari"], 0)} lei − vânzări '
               f'{_lei(d["valoare_vanzari"], 0)} lei; valoarea = preț × acțiuni, pe fiecare tranzacție; notificările '
               f'publicate pe bvb.ro între {de_la} și {pana}).</p>')
    else:
        cap = (f'<p><b>Conducerea, în ultimele 12 luni: nicio notificare{" citită" if d["necitite"] else ""}</b> '
               f'(de la {de_la} la {pana}).</p>')
    rr = "".join(f'<tr><td class="st">{zi_(n["zi"])}</td><td>{n["cumparari"]}</td><td>{n["vanzari"]}</td>'
                 f'<td>{n.get("nu_intra", 0) or ""}</td><td>{_lei(n["net"], 0, True)}</td><td>{leg(n["pdf"])}</td></tr>'
                 for n in d["notificari"])
    tabel = ('<table class="scor-macro"><tr><th>Publicată</th><th>Cumpărări</th><th>Vânzări</th><th>Nu intră</th>'
             f'<th>Net, lei</th><th>Notificarea</th></tr>{rr}</table><p class="nota">Pe fiecare notificare, câte tranzacții; '
             '„nu intră”: acțiuni primite gratuit, prin opțiuni sau planuri de remunerare, fără plată.</p>' if rr else "")
    nec = d["necitite"]
    necitite = (f'<p class="nota">Necitite în aceeași perioadă: {len(nec)} (nu intră în net): '
                + "; ".join(f'{zi_(n["zi"])}, {_e(n["motiv"])} ({leg(n["pdf"])})' for n in nec) + ".</p>"
                if nec else '<p class="nota">Necitite în aceeași perioadă: niciuna.</p>')
    plin = (f' Fila bvb.ro dă cel mult {conducerea.PLIN} de notificări pe firmă: la {_e(s)} s-au citit numai cele mai noi '
            f'{conducerea.PLIN}.' if d["plin"] else "")
    m = (proba or {}).get("masura")
    verdict = (f'Proba pe trecut (C1, „conducerea cumpără”): <b>{_e(proba["verdict"])}</b>: în {m["n"]} de luni cu '
               f'cumpărări nete, pe {len({c["simbol"] for c in proba["cazuri"]})} firme, acțiunea a mers peste BET-TR '
               f'la 60 de ședințe în {_pcn(m["peste_bet"])}% din cazuri, o zi oarecare a acelorași firme în '
               f'{_pcn(m["reper"])}%; deci numai informație. ' if m else
               'Proba pe trecut (C1) nu s-a rulat încă. ')
    sursa = conducerea.NOTIFICARI
    actualizat = zi_ro(date.fromtimestamp(sursa.stat().st_mtime)) if sursa.exists() else "—"
    return ('<div class="analiza">' + cap + tabel + necitite
            + f'<p class="nota">{verdict}Sursa: notificările „Tranzacții management – art. 19”, de pe fila „Știri” a '
            f'simbolului pe bvb.ro, lista actualizată la {actualizat}; tranzacțiile citite din PDF-uri; acțiunile primite '
            f'gratuit sau prin planuri de remunerare nu intră. Ce nu acoperă: formularele scanate (fără text) nu se citesc; '
            f'tranzacțiile sub pragul de raportare (20.000 de euro pe an) nu apar.{plin}</p></div>')


def html_valoarea_corecta(simbol: str, d: dict | None = None, universul: list | None = None) -> str:
    """„Prețul obișnuit” (etapa G, pasul 4; regula în un document de lucru privat, „Pasul 4: decizia
    autorului și regula”): prețul de azi × mediana pe 10 ani / raportul de azi, cu P/E și cu P/BV, lângă prețul de azi.
    Numai informație: fără puncte, fără scor, fără jurnal."""
    from mymoneylab import istoria_firmei, valoarea_corecta as vc
    s = simbol.upper()
    if s not in (istoria_firmei.universul() if universul is None else universul):
        return (f'<p class="nota">Prețul obișnuit se socotește pe cele 33 de firme ale etapei G (BET-XT și GREEN, OIL, '
                f'PTR, RRC); {_e(s)} nu e printre ele.</p>')
    try:
        d = vc.pentru(s) if d is None else d
    except (OSError, ValueError, KeyError, StopIteration, ArithmeticError) as e:
        return f'<p class="nota">Prețul obișnuit nu se poate socoti acum ({_e(type(e).__name__)}: {_e(str(e))}).</p>'
    z = 4 if d["pret"] < 1 else 2
    pret = f'{_lei(d["pret"], z)} lei'
    vv = (d["pe"], d["pbv"])
    scurt = "; ".join(f'<b>{_lei(v.valoare, z)} lei după {v.fel}</b> ({_lei(v.fata_de_azi, 0, True)}% față de azi)'
                      if v.valoare is not None else f"după {v.fel}, niciunul" for v in vv)
    ani = lambda v: (f'{v.ani[0][0]}–{v.ani[-1][0]}, {len(v.ani)} ani' + (f" din {v.toti_anii}" if len(v.ani) < v.toti_anii
                                                                          else "")) if v.ani else "—"
    rand = lambda v: (f'<tr><td class="st">{v.fel}</td><td>{_lei(v.mediana)} ({ani(v)})</td><td>{_lei(v.azi)}</td>'
                      + (f'<td>{_lei(d["pret"], z)} × {_lei(v.mediana)} / {_lei(v.azi)}</td><td><b>{_lei(v.valoare, z)}</b>'
                         f'</td><td>{_lei(v.fata_de_azi, 0, True)}%</td>' if v.valoare is not None else
                         f'<td colspan="3">{_e(v.motiv)}</td>') + '</tr>')
    tabel = ('<table class="scor-macro"><tr><th>Raportul</th><th>Mediana (anii)</th><th>Azi</th>'
             '<th>Socoteala: prețul de azi × mediana / azi</th><th>Prețul obișnuit, lei</th><th>Față de azi</th></tr>'
             + "".join(rand(v) for v in vv) + '</table>')
    pe_ani = "".join(f'<p class="nota">{v.fel} pe ani: ' + " · ".join(f"{a}: {_lei(x)}" for a, x in v.ani) + ".</p>"
                     for v in vv if v.ani)
    sursa = ("P/E și P/BV de azi și medianele, aceleași ca la rândurile 14 și 15 ale scorului fundamental (fișierul "
             "firmei, anii din formularele MF sau din situațiile consolidate); " + _e(d["pe"].azi_ce)
             if d["din"] == "fișa" else
             "anii 2016–2025 din formularele depuse la Ministerul Finanțelor (compania singură; la bănci, situațiile "
             "individuale; la DIGI, grupul), capitalizarea la sfârșitul fiecărui an = prețul de atunci × acțiunile de "
             "atunci; azi, pe aceeași bază: " + _e(d["pe"].azi_ce) + "; P/BV: " + _e(d["pbv"].azi_ce)
             + ". Nu e P/E-ul de pe „Portofoliu”: acela, la firmele cu filiale, e al grupului")
    return ('<div class="analiza">'
            f'<p><b>Prețul obișnuit</b>, adică prețul la care firma s-ar vinde dacă ar fi la fel de scumpă ca de obicei '
            f'față de profit și de avere: {scurt}. Azi: {pret} ({zi_ro(d["zi"])}).</p>' + tabel
            + pliata("Raportul pe fiecare an", pe_ani or '<p class="nota">Niciun an.</p>')
            + f'<p class="nota">Mediana = valoarea din mijloc a rapoartelor de la sfârșitul fiecărui an. Cel puțin '
            f'{vc.MIN_ANI} ani în mediană (la P/E, numai anii cu profit), altfel niciun preț. Numai informație: nu '
            f'primește puncte și nu e o prognoză. Sursa: {sursa}. Ce nu acoperă: anii cu profit foarte mic dau un P/E '
            f'foarte mare și urcă mediana; firma care s-a schimbat (fuziuni, alt fel de afacere) nu mai seamănă cu '
            f'mediana ei.</p></div>')


def _valori_sector(ss) -> dict:
    """{simbol: cifrele „firmei cu tot sectorul”} pe `ss`, din aceeași memorie ca liniile (`linii_indici`)."""
    linii_indici(list(ss))
    with _lacat_indici:
        return {s: _linii_indici[("sector", s)] for s in ss if ("sector", s) in _linii_indici}


def _n_firme(n: int) -> str:
    """„19 firme”, „23 de firme”: în română, „de” după numerele de la 20 în sus (afară de 101–119 etc.)."""
    return f'{n} {"de " if n % 100 >= 20 or (n >= 100 and n % 100 == 0) else ""}firme'


def html_sector_bet(simbol: str, ss: list, indice: str | None = None) -> str:
    """Firma cu tot sectorul pe BET (planul F pe BET, pasul 2, aprobat de autor pe 4.12.2026), pe firmele care nu sunt
    de energie: băncile, una lângă alta; celelalte, lângă mediana celor din BET (`ss`, fără fonduri), locul între ele
    și vecinii de pe fișă (`analiza_tehnica.sectorul`). Unde lipsește o cifră, „·”. `indice`: implicit BET; pe cele 4
    firme din BET-XT din afara BET (BVB, SFG, AROBS, IMP), BET-XT, cu mediana celor din BET-XT (planul clasamentului pe
    BET-XT, pasul 2, aprobat de autor pe 5.12.2026)."""
    from mymoneylab import fundamental_scor as fs, sector as se
    grup = indice or se.GRUP_BET
    vv = _valori_sector(ss)
    if simbol not in vv:
        return ""

    def cifra(v, u, gol="—"):
        return gol if v is None else _f(v, 1 if u else 2) + u

    banci = [s for s in ss if (fs.CIFRE.get(s) or {}).get("familia") == fs.BANCA]
    if simbol in banci:
        bb = [simbol] + [s for s in banci if s != simbol]
        rr = "".join(f'<tr><td class="st"><b>{_e(n)}</b></td>'
                     + "".join(f'<td>{"<b>" if i == 0 else ""}{cifra(v, u, "·")}{"</b>" if i == 0 else ""}</td>'
                               for i, v in enumerate(vals)) + '</tr>'
                     for n, u, vals in se.una_langa_alta(bb, vv))
        return (f'<h3>{_e(simbol)} lângă celelalte bănci din {_e(grup)}</h3>'
                '<table class="scor-macro sector-firma"><thead><tr><th></th>'
                + "".join(f'<th>{_e(s)}</th>' for s in bb) + f'</tr></thead><tbody>{rr}</tbody></table>'
                f'<p class="nota">Pe {_e(grup)}, băncile se judecă una lângă alta, nu lângă mediana celor '
                f'{_n_firme(len(vv))}: o bancă nu seamănă cu o rețea electrică sau cu o fabrică. EV/EBITDA și marja netă nu '
                'se aplică la bănci. Cifrele sunt cele din linie, cu bazele lor. Descriere, nu semnal: fără culoare. Pe '
                'trecut, ROE mare a mers invers (firmele cu ROE mare au câștigat mai puțin): ROE-ul mai mare nu e o '
                'recomandare.</p>')
    vec = list(analiza_tehnica.sectorul(simbol))
    vecv = _valori_sector(vec)
    vec = [v for v in vec if v in vecv]
    rr = "".join(f'<tr><td class="st"><b>{_e(n)}</b></td><td><b>{cifra(v, u)}</b></td>'
                 f'<td>{"—" if mg is None else f"{cifra(mg[0], u)} <span class=um>({mg[1]} firme)</span>"}</td>'
                 f'<td>{"—" if l_ is None else f"{l_[0]} din {l_[1]}"}</td>'
                 + "".join(f'<td>{cifra(x, u, "·")}</td>' for x in xx) + '</tr>'
                 for n, u, v, mg, l_, xx in se.comparatie_cu_vecinii(simbol, vv, {s: vecv[s] for s in vec}))
    cap_vec = "".join(f'<th>{_e(s)}<br><span class="um">vecin de pe fișă</span></th>' for s in vec)
    in_afara = [s for s in vec if s not in ss]
    return (f'<h3>{_e(simbol)} lângă {_e(grup)}{" și vecinii de pe fișă" if vec else ""}</h3>'
            f'<table class="scor-macro sector-firma"><thead><tr><th></th><th>{_e(simbol)}</th>'
            f'<th>mediana {_e(grup)}</th><th>locul în {_e(grup)}</th>{cap_vec}</tr></thead>'
            f'<tbody>{rr}</tbody></table>'
            f'<p class="nota">{_e(grup)} nu e un singur sector: mediana celor {_n_firme(len(vv))} (fără fonduri, care '
            'stau numai pe BET-FI) pune alături energie, bănci și firme din alte domenii, deci spune numai unde stă firma '
            'în piața mare. Mediana e cifra din mijloc când firmele se pun în ordine (nu media, ca o cifră uriașă să n-o '
            'tragă). Locul 1: cea mai ieftină la P/E, P/BV și EV/EBITDA (o pierdere ia locul cel mai slab), cea mai '
            'rentabilă la ROE și marja netă, cea care a urcat cel mai mult în 6 luni. La P/E, firmele pe pierdere '
            'intră cu cifra negativă: iau locul cel mai slab și trag mediana în jos. '
            + (f'Vecinii sunt firmele din același domeniu de pe fișă (aceiași ca la T4), validați de autor'
               + (f'; {", ".join(in_afara)} {"e" if len(in_afara) == 1 else "sunt"} în afara {_e(grup)}, deci '
                  'au numai cifrele care vin singure, din prețuri și de pe bvb.ro (P/E, P/BV, 6 luni), fără fișă'
                  if in_afara else "") + '; „·” = cifra lipsește. '
               if vec else f'{_e(simbol)} n-are vecini pe fișă: rămâne numai lângă mediana {_e(grup)}. ')
            + 'Cifrele sunt cele din linie (marja netă, din „Rentabilitatea și îndatorarea”), cu bazele lor. Descriere, '
            'nu semnal: fără culoare. Pe trecut, ROE mare a mers invers: locul 1 la ROE nu e o recomandare.</p>')


def html_sector(simbol: str) -> str:
    """Firma cu tot sectorul (etapa F, pasul 2, `sector`), pe fișă, sub linie: pe firmele BET-NG, tabelul cu
    subsectorul; pe celelalte din BET (fără fonduri), `html_sector_bet`; pe cele din BET-XT din afara BET, la fel, cu
    mediana BET-XT."""
    from mymoneylab import sector as se
    ind = _componenta_indici().get("indici", {})
    ss = ind.get(se.GRUP, [])
    if simbol not in ss:
        bet, _ = fara_fonduri(se.GRUP_BET, ind.get(se.GRUP_BET, []))
        if simbol in bet:
            return html_sector_bet(simbol, bet)
        xt, _ = fara_fonduri(GRUP_JURNAL, ind.get(GRUP_JURNAL, []))
        return html_sector_bet(simbol, xt, GRUP_JURNAL) if simbol in xt else ""
    linii_indici(ss)
    with _lacat_indici:
        vv = {s: _linii_indici[("sector", s)] for s in ss if ("sector", s) in _linii_indici}
    if simbol not in vv:
        return ""
    sub = se.subsector(simbol)
    n_sub = len(se.SUBSECTOARE.get(sub or "", ()))

    def cifra(v, u):
        return "—" if v is None else _f(v, 1 if u else 2) + u

    def med(m, u):
        return "—" if m is None else f'{cifra(m[0], u)} <span class="um">({m[1]} firme)</span>'

    rr = "".join(f'<tr><td class="st"><b>{_e(n)}</b></td><td><b>{cifra(v, u)}</b></td><td>{med(mg, u)}</td>'
                 f'<td>{"—" if l_ is None else f"{l_[0]} din {l_[1]}"}</td><td>{med(ms, u)}</td></tr>'
                 for n, u, v, mg, l_, ms in se.comparatie(simbol, vv))
    return (f'<h3>{_e(simbol)} lângă tot sectorul ({_e(se.GRUP)})</h3>'
            f'<table class="scor-macro sector-firma"><thead><tr><th></th><th>{_e(simbol)}</th>'
            f'<th>mediana {_e(se.GRUP)}</th><th>locul în {_e(se.GRUP)}</th>'
            f'<th>mediana subsectorului<br><span class="um">{_e(sub or "—")}, {n_sub} firme</span></th></tr></thead>'
            f'<tbody>{rr}</tbody></table>'
            '<p class="nota">Mediana e cifra din mijloc când firmele se pun în ordine: jumătate sub ea, jumătate peste '
            '(nu media, ca o cifră uriașă, ca RRC +600% în 6 luni, să n-o tragă). Locul 1 înseamnă: cea mai ieftină la '
            'P/E, P/BV și EV/EBITDA (o pierdere ia locul cel mai slab), cea mai rentabilă la ROE și marja netă, cea care a '
            'urcat cel mai mult în 6 luni. Subsectoarele: petrol și gaze (SNP, SNG, RRC, PTR); electricitate (H2O, SNN, '
            'PE, GREEN); rețele și transport, reglementate (TGN, TEL, EL, COTE, OIL). Cifrele sunt cele din linie (marja '
            'netă, din „Rentabilitatea și îndatorarea”), cu bazele lor. Descriere, nu semnal: fără culoare; cu 4–5 firme '
            'pe subsector, mediana se mișcă ușor. Pe trecut, ROE mare a mers invers (firmele cu ROE mare au câștigat mai '
            'puțin): locul 1 la ROE nu e o recomandare.</p>')


def cifre_grup(simboluri) -> dict:
    """{simbol: cifrele pentru locul în grup (`loc_grup.CHEI`)}, din aceeași memorie ca liniile (`linii_indici`)."""
    linii_indici(simboluri)
    with _lacat_indici:
        return {s: _linii_indici[("grup", s)] for s in simboluri if ("grup", s) in _linii_indici}


def cifre_jurnal(simboluri) -> tuple[dict, set]:
    """(cifrele locului în grup, firmele greu de vândut), pentru scrierea lunară (`jurnal_grup`, etapa F, pasul 4)."""
    return cifre_grup(simboluri), set(captive(linii_indici(simboluri)))


# locul în grup, pe BET-NG (etapa F), pe BET-FI (fondurile, pe P/VUAN; planul aprobat pe 2.12.2026), pe BET (planul
# F pe BET, aprobat pe 4.12.2026) și pe BET-XT (un document de lucru privat, aprobat pe 5.12.2026)
GRUP_LOC = ("BET-XT", "BET", "BET-NG", "BET-FI")
GRUP_FOND = "BET-FI"
# pe BET-XT, clasamentul numai pe firmele grupului BET-XT din jurnal (cele cumpărabile), ca pagina și jurnalul să aibă
# aceleași locuri; celelalte, la sfârșit, fără loc, cu motivul (planul clasamentului pe BET-XT, varianta a)
GRUP_JURNAL = "BET-XT"
PLAN_BET_XT = "un document de lucru privat"


def in_afara_jurnalului(indice: str, ss: list, d: dict | None = None) -> dict:
    """{simbol: motivul} pe firmele de pe pagina `indice` care nu intră în grupul lui din jurnal: numai pe BET-XT
    (`jurnal_grup.necumparabile`); pe ceilalți indici grupul din jurnal e chiar pagina, deci nimic. `d`: pentru teste."""
    if indice != GRUP_JURNAL:
        return {}
    from mymoneylab import jurnal_forecast, jurnal_grup
    try:
        return jurnal_grup.necumparabile(ss, d if d is not None else jurnal_forecast.incarca_tot())
    except (OSError, ValueError, KeyError) as e:
        return {s: f"nu s-a putut verifica dacă e în jurnal: {e}" for s in ss}


def fara_fonduri(indice: str, ss: list) -> tuple[list, str]:
    """(firmele de pe pagina indicelui, nota): fondurile stau numai pe BET-FI, cu clasamentul lor pe P/VUAN; pe BET și
    BET-XT ies cu totul, ca tabelele să nu se aglomereze cu coloanele VUAN (autorul, 4.12.2026: „le scoatem de tot din
    BET și BET-XT, rămân doar în BET-FI”). Nota spune care au ieșit."""
    from mymoneylab import fundamental_scor as fs
    if indice == GRUP_FOND:
        return list(ss), ""
    fonduri = fs.fonduri()
    afara = [s for s in ss if s in fonduri]
    if not afara:
        return list(ss), ""
    return ([s for s in ss if s not in fonduri],
            f"; fără {'fondul' if len(afara) == 1 else 'fondurile'} {', '.join(afara)}, care "
            f"{'stă' if len(afara) == 1 else 'stau'} numai pe BET-FI, cu clasamentul "
            f"{'lui' if len(afara) == 1 else 'lor'} după P/VUAN")


def pe_grup(c: dict):
    """P/E-ul pentru locul în grup: cel din linie; la o firmă pe pierdere, linia scrie „—” (`prima_pagina.alege`), iar
    aici intră P/E-ul negativ al scorului fundamental (capitalizarea / pierderea pe 12 luni, `fundamental_scor`), ca
    regula F1 să pună firma pe ultimul loc, cum e scrisă („pierderea dă rangul cel mai mic”; planul F pe BET, pasul 0,
    aprobat de autor pe 4.12.2026). Înainte, firma pe pierdere ieșea „fără cifră” din clasament."""
    if c.get("pe") is not None:
        return c["pe"]
    pe = (c.get("fund") or {}).get("pe")
    return pe if pe is not None and pe < 0 else None


def cifre_grup_fond(c: dict) -> dict:
    """La un fond, cifrele locului în grup pe BET-FI (`loc_grup.CHEI_FOND`): P/VUAN de azi, ca în coloana P/VUAN
    (prețul de închidere / ultimul VUAN publicat), și mediana lui pe 10 ani, ca în rândul 36; la o firmă, nimic."""
    f = c.get("fond")
    if not f:
        return {}
    v, m = f.get("vuan"), f.get("mediana_pvuan")
    return {"pvuan": c["pret"] / v[0] if v and c.get("pret") and v[0] else None,
            "mediana_pvuan": m[0] if m else None}


# cum se citește fiecare coloană (observația 3 a autorului, 23.11.2026: „nu înțeleg cum să îl citesc, ce e bine și ce e
# rău”); după cererea lui de a face clasamentul numai din ce a mers (F5, `docs/Jurnal-forecast.md`), coloanele F5
CITIRE_LOC = (
    ("Clasamentul (F5)", "cea mai ieftină, la un loc: față de celelalte firme și față de propria istorie",
     "media celor două coloane de alături, cu greutăți egale",
     "componentele au mers (rândurile de dedesubt); clasamentul însuși e nou: se judecă numai înainte, în jurnal"),
    ("F1", "cea mai ieftină față de profitul și averea ei, între firmele din grup (P/E și P/BV cele mai mici)",
     "ieftin e bine: plătești mai puțin pentru fiecare leu de profit și de avere",
     "în sensul regulii: exact socoteala de aici (E/P și B/P, în grup), pe 2022–2026: din treimea cea mai ieftină, 66 "
     "din 100 au adus peste 20% în 12 luni; din cea mai scumpă, 34 din 100 (proba „ponderi egale”, 17.11.2026)"),
    ("P/BV față de istoria ei", "prețul cel mai mic față de averea netă, comparat cu cum se vindea firma de obicei "
     "(mediana pe 10 ani)", "sub mediana proprie e bine: firma e mai ieftină decât de obicei",
     "în sensul regulii: treimea cea mai ieftină față de istoria ei, cu 10,8 puncte peste cea mai scumpă în 12 luni; 52 "
     "de luni din 66 pe plus (planul analizei fundamentale, pasul 4, ideea 2)"),
    ("Modelul (F6)", "nota cea mai mare din patru cifre: cât de ieftină e față de profit și avere, dividendul și cât a "
     "urcat prețul pe 12 luni, fiecare ca loc în grup", "greutățile, învățate o singură dată din 2017–2026 (cea mai mare, "
     "urcarea pe 12 luni) și înghețate; nu intră în F5, stă alături",
     "pe trecutul pe care a învățat nu se judecă; legătura învățată e slabă (nota merge doar de la 0,34 la 0,66); se "
     "judecă numai înainte, în jurnal, după 24 de date (planul F6)"),
    ("RSI", "informație, nu intră în clasament: sub 30, prețul a coborât prea repede",
     "sub 30, revenire mai probabilă în următoarele 3 luni",
     "în sensul regulii, pe ambele perioade: în zilele cu RSI sub 30, câștigul în 3 luni a fost cu 2,7 puncte peste o "
     "zi oarecare (planul analizei tehnice, pasul 4, ideea 2). E un semn de moment, nu un loc între firme"),
    ("DY", "informație, nu intră în clasament: cât din preț s-a dat ca dividend pe ultimul an (bvb.ro, „Indicatori”)",
     "rândul 25 al scorului fundamental: net de impozit, față de dobânda Fidelis, de cel puțin atât bine, sub jumătate rău",
     "a mers invers (după punctul negativ s-a câștigat mai mult), deci nu intră în clasament; stă aici pentru ce "
     "primești cât ții acțiunea, dacă prețul stă pe loc (autorul, 23.11.2026)"),
)
# ce a ieșit din clasament și de ce (autorul, 23.11.2026: „dacă sunt amestecate, nu-l putem folosi”; „nu e mai relevant
# cel total?”): rămân în tabelul firmelor, ca informație
SCOASE_LOC = ("Scorul fundamental (F4) și „Total” din tabelul de sus: nemăsurate pe trecut (24 din 32 de rânduri nu se "
              "pot reface, iar partea refăcută n-a deosebit firmele care au urcat; proba scorului final, 17.11.2026), deci "
              "niciunul nu e mai relevant decât celălalt. Puterea pe 6 luni (T4): dovezi amestecate (între firme, în "
              "sensul ei; pe același titlu, invers). Rentabilitatea (ROE) și dividendul: au mers invers. Toate rămân în "
              "tabelul de sus, ca informație.")


def nume_firme() -> dict:
    """{simbol: numele din univers}; gol, dacă universul nu se citește."""
    from mymoneylab import univers
    try:
        return {t.simbol: t.nume for t in univers.incarca()}
    except (OSError, ValueError, AttributeError):
        return {}


def captive(linii: dict) -> dict:
    """{simbol: explicația} pe firmele unde suma ta e mai mult decât se tranzacționează într-o zi: coloana „Lichid”,
    roșie (regula ei, `LICHID_SUMA`; autorul, 23.11.2026: „e o capcană de lichiditate, să nu cumpăr din greșeală o
    companie din care nu pot să ies”)."""
    rez = {}
    for s, (_, ll) in linii.items():
        x = next((c for c in ll or () if c.nume == "Lichid"), None)
        if x is not None and x.sens == -1:
            rez[s] = f"greu de vândut: suma ta e {x.valoare}% din ce se tranzacționează într-o zi obișnuită"
    return rez


def detii_celula(s: str, tale: dict) -> str:
    """Clasa celulei simbolului: la o acțiune pe care o deții, celula întreagă în violet metalic (autorul, 25.11.2026:
    „nu vreau simbolul în chenar violet. vreau celula să fie violet”)."""
    return " detii-celula" if s in tale else ""


def simbol_firma(s: str, tale: dict) -> str:
    """Simbolul, cu legătura spre pagina firmei; la o acțiune pe care o deții, clasa „detii” și titlul cu cantitatea
    (culoarea e a celulei, `detii_celula`; autorul, 25.11.2026: „în loc de bulină facem cu violet metalic”)."""
    if s in tale:
        return (f'<a class="detii" href="/actiuni?simbol={quote(s)}" title="o deții: '
                f'{_e(str(tale[s].get("cantitate", "")))} titluri"><b>{_e(s)}</b></a>')
    return f'<a href="/actiuni?simbol={quote(s)}"><b>{_e(s)}</b></a>'


def semne_firma(s: str, tale: dict, capt: dict) -> str:
    """Semnul de lângă simbol (autorul, 23.11.2026): ⚠ greu de vândut (captiv). „O deții” nu mai e un semn, ci
    culoarea simbolului (`simbol_firma`, 25.11.2026); `tale` rămâne în semnătură pentru apelurile vechi."""
    return f'<span class="captiv" title="{_e(capt[s])}">⚠</span>' if s in capt else ""


LEGENDA_DETII = '<span class="detii-celula"><b>SIMBOL</b></span>'


MELE = "(acțiunile mele)"


def filtru_simbol(s: str, tale: dict) -> str:
    """Valorile simbolului în filtrul ▾: simbolul și, la o firmă pe care o deții, „(acțiunile mele)” (autorul,
    23.11.2026: „cum selectez din BET-XT doar acțiunile mele?”): bifată singură, arată numai pozițiile tale."""
    return s + ("|" + MELE if s in tale else "")


def _tale() -> dict:
    """Pozițiile tale (`detinute`); gol, dacă portofoliul nu se citește."""
    try:
        return detinute()
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def nota_banci(ss) -> str:
    """Nota de sub clasament, când în grup sunt bănci (planul F pe BET, pasul 1, aprobat pe 4.12.2026): locul lor e și
    mai puțin sigur, iar scorul fundamental (F4) le pune pe altă grilă; fără bănci, nimic."""
    from mymoneylab import fundamental_scor as fs
    bb = [s for s in ss if (fs.CIFRE.get(s) or {}).get("familia") == fs.BANCA]
    if not bb:
        return ""
    return (f'<p class="nota"><b>Băncile ({", ".join(bb)}).</b> Intră în clasament: P/E și P/BV au sens la o bancă, iar '
            'P/BV e chiar măsura ei obișnuită. Ce s-a văzut pe bursa noastră (coloana a patra din „Cum se citește”) nu '
            'acoperă însă băncile, deci la ele locul e și mai puțin sigur. Scorul fundamental (F4, în tabelul de sus) '
            'le pune pe altă grilă: 14 rânduri nu se aplică la o bancă și 3 sunt numai ale băncilor; partea din maxim '
            'se poate compara, rândurile nu.</p>')


def nota_jurnal(afara: dict) -> str:
    """Nota de sub clasament, pe BET-XT, când firme de pe pagină nu intră în grupul BET-XT al jurnalului (planul
    clasamentului pe BET-XT, aprobat de autor pe 5.12.2026, varianta a); fără ele, nimic."""
    if not afara:
        return ""
    from mymoneylab import jurnal_forecast as jf
    suma = f"{int(jf.SUMA):,}".replace(",", ".")
    de_ce = "; ".join(f"<b>{_e(s)}</b>: {_e(m)}" for s, m in afara.items())
    return (f'<p class="nota"><b>În afara jurnalului ({len(afara)}), la sfârșit, fără loc.</b> Jurnalul lunar ia din '
            f'BET-XT numai firmele „cumpărabile”: cel puțin {jf.ANI_LICHIDITATE} ani de bursă și o zi care să acopere '
            f'{suma} de lei în cel puțin {jf.PRAG:.0%} din zilele ultimilor {jf.ANI_LICHIDITATE} ani (regula scrisă '
            'înaintea codului, în <code>docs/Jurnal-forecast.md</code>). Clasamentul paginii se socotește pe aceleași '
            'firme, ca locurile de aici să fie cele din jurnal și să se poată judeca lunar '
            f'(<code>{PLAN_BET_XT}</code>, varianta a). {de_ce}. Cifrele lor stau alături, numai ca informație.</p>')


def html_loc_grup(ss, cc: dict, linii: dict | None = None, nume: dict | None = None, tale: dict | None = None,
                  afara: dict | None = None) -> str:
    """Locul în grup, sub tabelul firmelor (etapa F): clasamentul F5 (numai ce a mers pe bursa noastră; planul în
    `docs/Jurnal-forecast.md`), firmele în ordinea lui, cu componentele (F1, P/BV față de istoria ei) și RSI alături; în
    fiecare căsuță locul („2 din 13”), treimea și cifrele; celula simbolului în violet metalic, o deții; ⚠ greu de vândut; ▾ filtrul pe simbol, ⇅ ordonarea.
    Refăcut după autor (23.11.2026). Fără culoare: exercițiu, netestat. `afara`: {simbol: motivul} pe firmele care nu
    intră în grupul din jurnal (pe BET-XT, `in_afara_jurnalului`): la sfârșit, după cele greu de vândut, fără loc."""
    nume = nume if nume is not None else nume_firme()
    linii = linii if linii is not None else {}
    tale = tale if tale is not None else _tale()
    capt = captive(linii)
    afara = {s: m for s, m in (afara or {}).items() if s not in capt}
    # clasamentul, numai pe firmele care se pot vinde; cele greu de vândut, la sfârșit, fără loc (autorul, 23.11.2026;
    # adaosul la planul F5); cifrele lor, din socoteala pe tot grupul, numai ca informație
    toate = [s for s in ss if s in cc]
    gg = [s for s in toate if s not in capt and s not in afara]
    ll = loc_grup.calculeaza({s: cc[s] for s in gg})
    cifre_toate = loc_grup.calculeaza({s: cc[s] for s in toate})
    try:                     # F6, modelul care învață din trecut (etapa G, pasul 5): pe aceleași firme ca F5
        from mymoneylab import jurnal_grup
        ll = {**ll, "F6": jurnal_grup.f6(gg, date.today())}
    except (OSError, ValueError, KeyError, ArithmeticError) as e:
        ll = {**ll, "F6": {s: loc_grup.Loc(None, None, f"F6 nu se poate socoti acum: {e}") for s in gg}}
    cifre_toate = {**cifre_toate, "F6": {}}
    f5 = ll["F5"]
    gg.sort(key=lambda s: (f5[s].loc if f5.get(s) and f5[s].loc else 99, toate.index(s)))
    greu = [s for s in toate if s in capt]
    nejurnal = [s for s in toate if s in afara]
    cap = (("F5", "Clasamentul", "după ce a mers: ½ × F1 + ½ × P/BV față de istoria ei (planul F5, docs/Jurnal-forecast.md)"),
           ("F1", "cât de ieftină în grup", "prețul față de profit (E/P) și față de averea netă (B/P), între firmele din grup"),
           ("istorie", "P/BV față de istoria ei", "P/BV de azi / mediana pe 10 ani (rândul 15 al scorului fundamental)"),
           ("F6", "Modelul", "învățat din trecut: E/P, B/P, dividendul și urcarea pe 12 luni, cu greutăți înghețate "
            "(planul F6, docs/Jurnal-forecast.md); alături de F5, nu în el"))
    th = "".join(f'<th title="{_e(t)}" data-ordine="{2 + i}">{_e(n)}<br><span class="um">'
                 f'{"rândul 15" if k == "istorie" else k}</span></th>' for i, (k, n, t) in enumerate(cap))

    def cel(loc):
        if loc is None or loc.loc is None:
            return f'<td data-f="—" title="{_e(loc.cum if loc else "fără cifre")}">—</td>'
        return (f'<td data-f="{loc.loc}" title="{_e(loc.cum)}"><b>{loc.loc} din {loc.din}</b> · '
                f'{loc_grup.TREIMI[loc.treime]}<br><span class="um">{_e(loc.cifra)}</span></td>')

    def din_linie(s, nume_col):
        x = next((c for c in (linii.get(s, (False, None))[1] or ()) if c.nume == nume_col), None)
        return x.valoare if x else "—"

    def dy(s):
        v = din_linie(s, "DY")
        return f'<td data-f="{_e(v)}">{_e(v)}{"%" if v != "—" else ""}</td>'

    def rsi(s):
        v = din_linie(s, "RSI")
        try:
            sub = float(v.replace(",", ".")) < 30
        except ValueError:
            sub = False
        return f'<td data-f="{_e(v)}">{_e(v)}' + ('<br><span class="um">sub 30</span>' if sub else "") + '</td>'

    def fara_loc(s, k):
        x = cifre_toate[k].get(s)
        c = "în afara clasamentului" if k in ("F5", "F6") else x.cifra if x is not None and x.cifra else "—"
        de_ce, scurt = (capt[s], "greu de vândut") if s in capt else (afara[s], "nu e în jurnal")
        return (f'<td data-f="—" title="{_e(de_ce)}: fără loc în clasament"><b>fără loc</b> · {scurt}'
                f'<br><span class="um">{_e(c)}</span></td>')

    def rand(s):
        n = nume.get(s) or "—"
        cc_ = ("".join(fara_loc(s, k) for k, _, _ in cap) if s in capt or s in afara
               else "".join(cel(ll[k].get(s)) for k, _, _ in cap))
        return (f'<tr{" class=" + chr(34) + "greu-de-vandut" + chr(34) if s in capt or s in afara else ""}><td{f' class={chr(34)}{detii_celula(s, tale).strip()}{chr(34)}' if s in tale else ""} data-f="{_e(filtru_simbol(s, tale))}">'
                f'{simbol_firma(s, tale)}'
                f'{semne_firma(s, tale, capt)}</td><td class="st" title="{_e(afara.get(s) or n)}">{_e(nume_scurt(n))}</td>'
                + cc_ + rsi(s) + dy(s) + '</tr>')

    n = len(gg)
    citire = "".join(f'<tr><td><b>{MAN_CITIRE.get(k, _e(k))}</b></td><td>{_e(unu)}</td><td>{_e(regula)}</td><td>{_e(vazut)}</td></tr>'
                     for k, unu, regula, vazut in CITIRE_LOC)
    return ('<h2 class="titlu">Locul în grup: clasamentul după ce a mers</h2>'
            '<div class="loc-grup-cutie"><table class="scor-macro loc-grup filtrabil"><thead><tr>'
            f'<th data-col="0">Simbolul</th><th>Firma</th>{th}<th data-ordine="6" title="pe 14 ședințe; informație, '
            'nu intră în clasament">RSI<br><span class="um">informație</span></th><th data-ordine="7" title="dividendul '
            '/ prețul, pe ultimul an (bvb.ro); informație, nu intră în clasament (autorul, 23.11.2026: „dacă mă '
            'procopsesc cu o acțiune care înțepenește, măcar să iau dividend pe ea”)">DY<br><span class="um">'
            'informație</span></th></tr></thead>'
            f'<tbody>{"".join(rand(s) for s in gg + greu + nejurnal)}</tbody></table></div><p class="filtru-stare nota"></p>' + FILTRU_JS +
            f'<p class="nota">Firmele, în ordinea clasamentului; cele greu de vândut ({len(greu)}), la sfârșit, '
            'fără loc: clasamentul se socotește numai pe cele care se pot vinde. În fiecare căsuță: locul (1 = primul), '
            f'treimea în care cade (la {n} firme, {n // 3} · {n - 2 * (n // 3)} · {n // 3}) și, dedesubt, cifrele; la mouse, socoteala '
            'întreagă. ' + LEGENDA_DETII + ' (celula în violet metalic): o deții; <span class="captiv">⚠</span> greu de vândut: suma ta e mai '
            'mult decât se tranzacționează într-o zi obișnuită (coloana „Lichid”, roșie). ▾ pe simbol alege firmele; ⇅ '
            'ordonează. Regula clasamentului, scrisă înaintea codului, în <code>docs/Jurnal-forecast.md</code> („Planul '
            'F5”). La atât de puține firme, locul se mută ușor.</p>'
            + nota_jurnal(afara) +
            '<h3>Cum se citește</h3>'
            '<table class="scor-macro loc-citire"><tr><th>Coloana</th><th>Locul 1 înseamnă</th><th>Ce spune regula</th>'
            f'<th>Ce s-a văzut pe bursa noastră</th></tr>{citire}</table>'
            f'<p class="nota"><b>Ce nu intră în clasament.</b> {_e(SCOASE_LOC)}</p>'
            + nota_banci(toate) +
            '<p class="nota"><b>Exercițiu, netestat.</b> Componentele au mers pe trecut, dar au fost alese după ce s-a '
            'văzut trecutul: dacă clasamentul prezice câștigul se vede numai înainte, în jurnal, după 24 de date '
            'judecate; de aceea nicio culoare.</p>')


# Locul în grup pe BET-FI (planul aprobat de autor pe 2.12.2026, un document de lucru privat,
# secțiunile 2 și 6): proba pe istoric n-a trecut, deci tabelul e descriere, cu verdictul lângă el
PLAN_FOND = "un document de lucru privat"
VERDICT_FOND = ("Pe istoric (12.2019–11.2025), n-a trecut: e descriere, nu semnal. Fondul clasat cel mai ieftin n-a "
                "câștigat în anul următor mai mult decât cel clasat cel mai scump destul de des (în 51% din luni, pragul "
                "fixat înainte era 60%) și nici în ambele jumătăți ale perioadei (până în aprilie 2022, pe minus). "
                f"Cifrele, în {PLAN_FOND}, secțiunea 6. De acum, locul se scrie lunar în jurnal (F5-fond) și se judecă "
                "numai înainte.")
CITIRE_FOND = (
    ("Clasamentul (F5-fond)", "fondul cel mai ieftin, la un loc: față de celelalte fonduri și față de propria istorie",
     "media celor două coloane de alături, cu greutăți egale (ca F5 la firme, cu P/VUAN în locul lui P/E și P/BV)",
     "pe 12.2019–11.2025, n-a trecut proba: corelația dintre loc și câștigul din anul următor +0,127 (pragul 0,10, "
     "atins), locul 1 minus ultimul +6,91 puncte în medie, dar pe plus numai în 51% din luni (pragul 60%) și pe minus "
     "până în aprilie 2022"),
    ("P/VUAN în grup", "cel mai mic P/VUAN din cele cinci: plătești cel mai puțin pentru 1 leu din averea fondului",
     "ieftin e bine: cumperi avere cu reducere mai mare",
     "pe istoric, nimic: corelația +0,017, locul 1 minus ultimul −1,60 puncte. FP a fost cel mai scump în 66 din 72 de "
     "luni: partea aceasta arată mai mult ce fond e decât cât de ieftin e acum"),
    ("P/VUAN față de istoria lui", "cel mai mic raport între P/VUAN de azi și mediana proprie pe 10 ani (rândul 36)",
     "sub 1 e bine: fondul e mai ieftin decât se vindea de obicei",
     "pe istoric, mai bine: corelația +0,243, locul 1 minus ultimul +14,59 puncte, pe plus în 71% din luni. S-a văzut "
     "însă după rezultat, deci nu se ia singură: se judecă numai înainte, în jurnal"),
    ("Modelul (F6)", "nu se aplică la fonduri", "F6 e învățat pe firme cu profit (E/P, B/P, dividendul, urcarea)",
     "profitul unui fond e mai ales reevaluare, deci cifrele din care a învățat F6 nu spun același lucru la un fond"),
) + tuple(x for x in CITIRE_LOC if x[0] in ("RSI", "DY"))


def html_loc_fond(ss, cc: dict, linii: dict | None = None, nume: dict | None = None, tale: dict | None = None) -> str:
    """Locul în grup pe BET-FI, sub tabelul fondurilor (planul, secțiunea 2): fondurile în ordinea scorului (½ × rangul
    P/VUAN în grup + ½ × rangul P/VUAN față de mediana proprie pe 10 ani, `loc_grup.fond`), cu locul („2 din 5”),
    treimea și cifrele; F6, „nu se aplică”; greu de vândut, la sfârșit, fără loc, ca la firme. Verdictul probei pe
    istoric (n-a trecut), lângă tabel: descriere, fără culoare."""
    nume = nume if nume is not None else nume_firme()
    linii = linii if linii is not None else {}
    tale = tale if tale is not None else _tale()
    capt = captive(linii)
    toate = [s for s in ss if s in cc]
    gg = [s for s in toate if s not in capt]
    ll = loc_grup.fond({s: cc[s] for s in gg})
    cifre_toate = loc_grup.fond({s: cc[s] for s in toate})
    f5 = ll["F5-fond"]
    gg.sort(key=lambda s: (f5[s].loc if f5.get(s) and f5[s].loc else 99, toate.index(s)))
    greu = [s for s in toate if s in capt]
    cap = (("F5-fond", "Clasamentul", "½ × P/VUAN în grup + ½ × P/VUAN față de istoria lui (planul, secțiunea 2)"),
           ("grup", "P/VUAN în grup", "prețul / averea pe acțiune (VUAN), între cele cinci fonduri; mai mic, mai ieftin"),
           ("istorie", "P/VUAN față de istoria lui", "P/VUAN de azi / mediana lui pe 10 ani (rândul 36 al scorului "
            "fundamental)"))
    um = {"F5-fond": "F5-fond", "grup": "coloana P/VUAN", "istorie": "rândul 36"}
    th = "".join(f'<th title="{_e(t)}" data-ordine="{2 + i}">{_e(n)}<br><span class="um">{um[k]}</span></th>'
                 for i, (k, n, t) in enumerate(cap))

    def cel(loc):
        if loc is None or loc.loc is None:
            return f'<td data-f="—" title="{_e(loc.cum if loc else "fără cifre")}">—</td>'
        return (f'<td data-f="{loc.loc}" title="{_e(loc.cum)}"><b>{loc.loc} din {loc.din}</b> · '
                f'{loc_grup.TREIMI[loc.treime]}<br><span class="um">{_e(loc.cifra)}</span></td>')

    def din_linie(s, nume_col):
        x = next((c for c in (linii.get(s, (False, None))[1] or ()) if c.nume == nume_col), None)
        return x.valoare if x else "—"

    def rsi(s):
        v = din_linie(s, "RSI")
        try:
            sub = float(v.replace(",", ".")) < 30
        except ValueError:
            sub = False
        return f'<td data-f="{_e(v)}">{_e(v)}' + ('<br><span class="um">sub 30</span>' if sub else "") + '</td>'

    def dy(s):
        v = din_linie(s, "DY")
        return f'<td data-f="{_e(v)}">{_e(v)}{"%" if v not in ("—", "") else ""}</td>'

    f6 = ('<td data-f="—" title="F6 e învățat pe firme cu profit; la un fond, profitul e mai ales reevaluare">'
          'nu se aplică</td>')

    def fara_loc(s, k):
        x = cifre_toate[k].get(s)
        c = "în afara clasamentului" if k == "F5-fond" else x.cifra if x is not None and x.cifra else "—"
        return (f'<td data-f="—" title="{_e(capt[s])}: fără loc în clasament"><b>fără loc</b> · greu de vândut'
                f'<br><span class="um">{_e(c)}</span></td>')

    def rand(s):
        n = nume.get(s) or "—"
        cc_ = ("".join(fara_loc(s, k) for k, _, _ in cap) if s in capt
               else "".join(cel(ll[k].get(s)) for k, _, _ in cap))
        clasa = f' class="{detii_celula(s, tale).strip()}"' if s in tale else ""
        return (f'<tr{" class=" + chr(34) + "greu-de-vandut" + chr(34) if s in capt else ""}><td{clasa} '
                f'data-f="{_e(filtru_simbol(s, tale))}">{simbol_firma(s, tale)}{semne_firma(s, tale, capt)}</td>'
                f'<td class="st" title="{_e(n)}">{_e(nume_scurt(n))}</td>' + cc_ + f6 + rsi(s) + dy(s) + '</tr>')

    n = len(gg)
    man = {"Clasamentul (F5-fond)": f"Clasamentul ({MAN_F5_FOND})", "Modelul (F6)": f"Modelul ({MAN_F6})"}
    citire = "".join(f'<tr><td><b>{man.get(k, _e(k))}</b></td><td>{_e(unu)}</td><td>{_e(regula)}</td>'
                     f'<td>{_e(vazut)}</td></tr>' for k, unu, regula, vazut in CITIRE_FOND)
    return ('<h2 class="titlu">Locul în grup: fondurile, după cât de ieftine sunt</h2>'
            f'<p class="nota verdict-fond"><b>Verdictul.</b> {_e(VERDICT_FOND)}</p>'
            '<div class="loc-grup-cutie"><table class="scor-macro loc-grup loc-fond filtrabil"><thead><tr>'
            f'<th data-col="0">Simbolul</th><th>Fondul</th>{th}<th title="modelul învățat din trecut (F6): nu se aplică '
            'la fonduri">Modelul<br><span class="um">F6</span></th><th data-ordine="6" title="pe 14 ședințe; '
            'informație, nu intră în clasament">RSI<br><span class="um">informație</span></th><th data-ordine="7" '
            'title="dividendul și restituirile de capital / prețul, pe ultimul an; informație, nu intră în clasament">'
            'DY<br><span class="um">informație</span></th></tr></thead>'
            f'<tbody>{"".join(rand(s) for s in gg + greu)}</tbody></table></div><p class="filtru-stare nota"></p>'
            + FILTRU_JS +
            f'<p class="nota">Fondurile, în ordinea clasamentului; cele greu de vândut ({len(greu)}), la sfârșit, fără '
            'loc: clasamentul se socotește numai pe cele care se pot vinde. În fiecare căsuță: locul (1 = cel mai '
            f'ieftin), treimea în care cade (la {n} fonduri, {n // 3} · {n - 2 * (n // 3)} · {n // 3}) și, dedesubt, '
            'cifrele; la mouse, socoteala întreagă. P/VUAN e cel din coloana P/VUAN de sus (prețul de închidere / '
            'ultimul VUAN publicat), iar mediana pe 10 ani e cea din rândul 36 al fișei: nicio cifră nouă. '
            + LEGENDA_DETII + ' (celula în violet metalic): o deții; <span class="captiv">⚠</span> greu de vândut. '
            f'Regula, scrisă și aprobată înaintea codului, în <code>{PLAN_FOND}</code>, secțiunea 2. La cinci fonduri, '
            'o treime e un singur fond, deci locul se mută ușor.</p>'
            '<h3>Cum se citește</h3>'
            '<table class="scor-macro loc-citire"><tr><th>Coloana</th><th>Locul 1 înseamnă</th><th>Ce spune regula</th>'
            f'<th>Ce s-a văzut pe bursa noastră</th></tr>{citire}</table>'
            '<p class="nota"><b>Descriere, nu semnal.</b> Proba pe istoric, fixată înainte de rulare, n-a trecut (planul, '
            'secțiunea 6); nu se mai caută altă greutate, alt prag sau altă perioadă pe istoricul acesta. De aceea '
            'nicio culoare. Locul se scrie lunar în jurnal (F5-fond) și se judecă numai înainte, după 24 de date.</p>')


def cu_analiza(componenta: dict | None = None, dosar=None) -> list:
    """Simbolurile cu analiza făcută (fișierul de cifre în `date/piata/fundamentale/`), în ordinea ponderii din indici
    (BET-XT, apoi ceilalți de pe pagină), cele din afara lor la sfârșit, alfabetic."""
    from mymoneylab import fundamental_scor
    toate = sorted(x.stem for x in Path(dosar or fundamental_scor.FUNDAMENTALE).glob("*.json"))
    ind = (componenta if componenta is not None else _componenta_indici()).get("indici", {})
    ordine = list(dict.fromkeys(s for i in ("BET-XT",) + tuple(i for i, _ in INDICI_ACTIUNI) for s in ind.get(i, [])))
    return sorted(toate, key=lambda s: (ordine.index(s) if s in ordine else len(ordine), s))


def html_indice(indice: str, componenta: dict | None = None, linii: dict | None = None) -> str:
    """Firmele unui indice, în ordinea de pe bvb.ro (după pondere), fiecare cu linia standard a fișei ei; un clic pe
    simbol deschide fișa, cu cele trei analize. `componenta` și `linii`, pentru teste."""
    if componenta is None:
        componenta = _componenta_indici()
    ss = componenta.get("indici", {}).get(indice, [])
    if not ss:
        return f'<p class="eroare">Componența {_e(indice)} nu e citită: <code>py -m mymoneylab.indici_bvb --componenta</code>.</p>'
    ss, fara = fara_fonduri(indice, ss)
    ce = dict(INDICI_ACTIUNI).get(indice, "")
    din_memorie = linii is None             # în teste, liniile date: fără locul în grup, care cere cifrele firmelor
    linii = linii if linii is not None else linii_indici(ss)
    complete = sum(1 for s in ss if linii.get(s, (False,))[0])
    return (f'<p class="ajutor"><b>{_e(indice)}</b>: {_e(ce)}, {len(ss)} {"de " if len(ss) % 100 >= 20 else ""}firme, în ordinea de pe bvb.ro (după '
            f'pondere; componența citită la {_e(componenta.get("citit", "?"))}){fara}. Un clic pe simbol deschide fișa, cu '
            f'cele trei analize. Fișa completă are cifrele citite din rapoartele firmei ({complete} din {len(ss)}); '
            'cea din șablon, numai ce vine singur (prețul, tehnica, macro general), iar coloanele care cer rapoartele '
            'firmei arată „·”. La mouse pe simbol, numele firmei și indicii din care face parte.</p>'
            + tabel_firme(ss, linii, componenta.get("indici", {}))
            + ((html_loc_fond(ss, cifre_grup(ss), linii) if indice == GRUP_FOND
                else html_loc_grup(ss, cifre_grup(ss), linii, afara=in_afara_jurnalului(indice, ss)))
               if indice in GRUP_LOC and din_memorie else ""))


def capul_actiuni(indice: str = "") -> str:
    """Titlul „Acțiunile”, cu butonul PDF în dreapta (autorul, 24.11.2026: „buton de export PDF și pentru tabelul de pe
    BET-NG și ceilalți indici”), ca pe „Ponderi”; `indice` gol: firmele cu analiza făcută."""
    i = f"&indice={quote(indice)}" if indice else ""
    return ('<div class="bara-pp"><h1 class="titlu">Acțiunile</h1><span class="dreapta"><a class="buton" '
            f'href="/rapoarte/fisier?ce={INDICE}{i}&format=pdf" title="tabelul firmelor, cu explicația coloanelor'
            f'{" și locul în grup" if indice in GRUP_LOC else ""}, ca fișier PDF">PDF</a></span></div>')


def tiparit_indice(indice: str | None) -> str:
    """Corpul PDF-ului tabelului firmelor: ținta T3 ca text, tabelul fără filtre (pe hârtie nu se apasă nimic, deci
    fără scripturi) și explicația coloanelor deschisă. `indice` None: firmele cu analiza făcută."""
    corp = html_indice(indice) if indice else html_cu_analiza()
    corp = re.sub(r"<script>.*?</script>", "", corp, flags=re.S).replace('<details class="sectiune">',
                                                                          '<details class="sectiune" open>')
    cine = f"firmele din {indice}" if indice else "firmele cu analiza făcută"
    return (f'<h1>{_e(TITLU)} — {_e(cine)}, la {zi_ro(date.today())}</h1>' + tiparit_t3() + corp)


def html_cu_analiza(componenta: dict | None = None, linii: dict | None = None, dosar=None) -> str:
    """Primul buton de pe „Acțiuni”: firmele cu analiza făcută, cu linia lor; un clic deschide fișa."""
    ss = cu_analiza(componenta, dosar)
    if not ss:
        return '<p class="ajutor">Nicio firmă cu analiza făcută încă.</p>'
    linii = linii if linii is not None else linii_indici(ss)
    xt = set((componenta if componenta is not None else _componenta_indici()).get("indici", {}).get("BET-XT") or ss)
    afara = [s for s in ss if s not in xt]                          # B73: fiecare număr spune ce numără
    cate = f'{len(ss)}' + (f' ({len(ss) - len(afara)} din BET-XT și {", ".join(afara)}, în afara lui)' if afara else "")
    return (f'<p class="ajutor">Firmele cu analiza făcută: {_e(cate)}, cu fișa completă (cifrele citite din rapoartele '
            'firmei, macro scris pe firmă, documentul analizei), în ordinea ponderii din BET-XT. Un clic pe simbol '
            'deschide fișa, cu cele trei analize. Celelalte firme, din șablon, sunt pe butoanele indicilor; lista crește '
            'pe măsură ce se fac fișele (<a href="/actiuni?ce=univers">universul fișelor</a>).</p>'
            + tabel_firme(ss, linii, (componenta if componenta is not None else _componenta_indici()).get("indici", {})))


def nume_scurt(nume: str) -> str:
    """Numele firmei fără forma juridică (S.n.g.n., C.n.t.e.e., SC, S.A., Plc), ca să încapă îngust (autorul,
    21.11.2026: „restrânge coloana cu denumirea firmei”); numele întreg, la mouse."""
    cuv = [w for w in nume.replace("Public Company Limited", "").split()
           if "." not in w and w.upper() not in ("SC", "SA", "PLC", "AG")]
    return " ".join(cuv) or nume


# filtrul pe coloane (autorul, 21.11.2026: „filtru pe coloana cu indici și cu scoruri, una sau mai multe”): la clic pe
# „▾”, valorile coloanei cu căsuțe; un rând rămâne dacă la fiecare coloană filtrată are o valoare bifată
FILTRU_JS = ("<script>document.querySelectorAll('table.filtrabil:not([data-gata])').forEach(function(t){t.dataset.gata=1;"
             "var rows=[].slice.call(t.tBodies[0].rows),activ={};"
             "function val(td){return td?(td.dataset.f||td.textContent.trim()).split('|'):[''];}"
             "function nr(v){return parseFloat(v.replace('−','-').replace('+','').split('.').join('').replace(',','.'));}"
             "function cmp(a,b){var x=nr(a),y=nr(b);return isNaN(x)||isNaN(y)?a.localeCompare(b,'ro'):x-y;}"
             "function inchide(){document.querySelectorAll('.filtru-lista').forEach(function(x){x.remove();});"
             "t.querySelectorAll('a.filtru').forEach(function(b){delete b.dataset.deschis;});}"
             "function filtreaza(){var n=0;rows.forEach(function(r){r.hidden=Object.keys(activ).some(function(c){"
             "return activ[c]&&!val(r.cells[c]).some(function(v){return activ[c].has(v);});});if(!r.hidden)n++;});"
             "var a=t.parentElement.nextElementSibling;if(a&&a.classList.contains('filtru-stare'))a.textContent="
             "Object.keys(activ).some(function(c){return activ[c];})?'Filtrat: '+n+' din '+rows.length+' '+(t.dataset.unitate||'firme')+'.':'';}"
             "t.querySelectorAll('th[data-col]').forEach(function(th){var col=+th.dataset.col,b=document.createElement('a');"
             "if(th.textContent.trim())th.appendChild(document.createElement('br'));"
             "b.href='#';b.className='filtru triunghi';b.textContent='▾';b.title='Filtrează coloana';th.appendChild(b);"
             "b.onclick=function(ev){ev.preventDefault();ev.stopPropagation();var avea=b.dataset.deschis;inchide();"
             "if(avea)return;b.dataset.deschis=1;"
             "var vs=[];rows.forEach(function(r){val(r.cells[col]).forEach(function(v){if(vs.indexOf(v)<0)vs.push(v);});});"
             # ca în Excel (autorul, 23.11.2026: „fă clasic, ca la un Excel”): căutarea, „(Selectează tot)”, valorile, OK și
             # Anulare; nimic nu se aplică înainte de OK; cu text în căutare, OK păstrează numai rezultatele bifate
             "vs.sort(cmp);var d=document.createElement('div');d.className='filtru-lista excel';"
             "d.onclick=function(e){e.stopPropagation();};"
             "var q=document.createElement('input');q.type='search';q.placeholder='Caută';d.appendChild(q);"
             "var li=document.createElement('div');li.className='valori';d.appendChild(li);"
             "function cutie(text,bifat){var l=document.createElement('label'),c=document.createElement('input');"
             "c.type='checkbox';c.checked=bifat;l.appendChild(c);l.appendChild(document.createTextNode(' '+text));"
             "li.appendChild(l);return c;}"
             "var tot=cutie('(Selectează tot)',!activ[col]),cc=[];"
             "vs.forEach(function(v){var c=cutie(v||'(goale)',!activ[col]||activ[col].has(v));c.value=v;cc.push(c);});"
             "function vaz(){return cc.filter(function(c){return !c.parentNode.hidden;});}"
             "function sus(){tot.checked=vaz().every(function(c){return c.checked;});}"
             "tot.onchange=function(){vaz().forEach(function(c){c.checked=tot.checked;});};"
             "cc.forEach(function(c){c.onchange=sus;});"
             "q.oninput=function(){var s=q.value.trim().toLowerCase();cc.forEach(function(c){"
             "c.parentNode.hidden=!!s&&c.value.toLowerCase().indexOf(s)<0;if(s&&!c.parentNode.hidden)c.checked=true;});sus();};"
             "function ok(){var s=new Set(),cu=!!q.value.trim();cc.forEach(function(c){"
             "if(c.checked&&!(cu&&c.parentNode.hidden))s.add(c.value);});"
             "activ[col]=s.size===vs.length?null:s;b.classList.toggle('activ',!!activ[col]);filtreaza();inchide();}"
             "q.onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();ok();}if(e.key==='Escape')inchide();};"
             "var bt=document.createElement('div');bt.className='butoane';"
             "[['OK',ok],['Anulare',inchide]].forEach(function(x){var k=document.createElement('button');k.type='button';"
             "k.textContent=x[0];k.onclick=x[1];bt.appendChild(k);});d.appendChild(bt);"
             "var r=b.getBoundingClientRect();d.style.left=Math.min(r.left,innerWidth-200)+'px';d.style.top=(r.bottom+2)+'px';"
             "document.body.appendChild(d);q.focus();};});document.addEventListener('click',inchide);"
             "addEventListener('scroll',inchide,true);"
             "t.querySelectorAll('th[data-ordine]').forEach(function(th){var col=+th.dataset.ordine,jos=true,"
             "x=th.textContent.trim()&&!th.querySelector('.um,a.filtru')&&th.appendChild(document.createElement('br')),"
             "o=document.createElement('a');o.href='#';o.className='filtru';o.textContent='⇅';o.title='Ordonează după coloană';"
             "th.appendChild(o);o.onclick=function(e){e.preventDefault();e.stopPropagation();var tb=t.tBodies[0];"
             # `data-n`, cifra de ordonare când celula arată altceva
             "function k(r){var c=r.cells[col],x=c&&c.dataset.n!==undefined?parseFloat(c.dataset.n):nr(val(c)[0]);"
             "return isNaN(x)?-1e9:x;}"
             "rows.slice().sort(function(a,b){return jos?k(b)-k(a):k(a)-k(b);}).forEach(function(r){tb.appendChild(r);});"
             "jos=!jos;};});});</script>")
# „Fișa”, un semn (autorul, 21.11.2026: „sub o formă mult mai îngustă”): ✓ completă, ◐ din șablon; cuvântul, la mouse
# în fața liniei, numai simbolul (autorul, 23.11.2026: numele, la mouse pe simbol; „Fișa” și „Indici” scoase)
LATIMI_FATA = (5.6,)    # simbolul, cu ⚠, în procente
FILTRATE = ("Macro", "Fundamental", "Trend", "Total")
# ordonarea (⇅), pe ce se compară între firme (autorul, 21.11.2026: „ordonare după P/E sau după 3 luni sau 6 luni ...
# nu LAST BID sau astea care sunt numai pe firmă”): fără prețuri (lei pe acțiune), F3 (lei pe acțiune), T2 (un interval)
ORDONATE = ("Lichid", "Macro", "P/E", "P/E FWD", "P/BV", "DY", "EV/EBITDA", "ROE", "ND/EBITDA",
            "P/VUAN", "VUAN 12 luni", "VUAN 5 ani", "Costuri", "Fundamental",
            "1 lună", "3 luni", "6 luni", "12 luni", "Sub vârf", "RSI", "T3", "T4", "Total")   # scorurile și starea


def tabel_firme(ss, linii: dict, indici: dict | None = None, tale: dict | None = None) -> str:
    """Tabelul firmelor `ss`, în ordinea dată: simbolul (legătura spre fișă), numele, felul fișei și linia standard,
    aceeași ca pe fișă (autorul, 21.11.2026): la mouse pe numele coloanei, ce e; la clic, termenul din Manual sau
    rândul coloanei în tabelul pliat de dedesubt; grupele centrate; „Urmează” pe un rând de text. Refăcut după autor
    (21.11.2026): „FIRMA” peste primele coloane (simbolul, numele, fișa, indicii), titlurile pe două rânduri, cifrele pe
    un rând, filtre pe scoruri; 23.11.2026: numele, felul fișei și indicii, la mouse pe simbol (`PE_FISA`). `indici`: {indice: [simboluri]}. Autorul, 23.11.2026:
    ▾ pe simbol, ca să aleagă firmele; celula simbolului în violet metalic, o deții (`detii_celula`), și ⚠ greu de vândut (`semne_firma`). `tale`: pozițiile."""
    indici = indici if indici is not None else _componenta_indici().get("indici", {})
    din = {s: [i for i, _ in INDICI_ACTIUNI if s in indici.get(i, ())] for s in ss}
    nume = nume_firme()
    tale = tale if tale is not None else _tale()
    capt = captive(linii)
    urm = sorted((x.valoare[6:10] + x.valoare[3:5] + x.valoare[:2], s, x.valoare) for s in ss
                 for x in (linii.get(s, (False, None))[1] or ()) if x.nume == "Urmează" and x.valoare != "—")
    # aceleași coloane ca pe fișă (autorul, 21.11.2026: „ar trebui să fie la fel cele două”); „Urmează”, sub tabel
    # coloanele fondurilor (autorul, 1.12.2026): numai unde e un fond; pe BET-FI, în locul celor șase care nu se aplică
    jos = set(IN_TEXT) | ascunse(e_fond(linii[s][1]) for s in ss if linii.get(s, (False, None))[1])
    linii = {s: (f, None if ll is None else tuple(x for x in ll if x.nume not in jos))
             for s, (f, ll) in linii.items()}
    model = next((ll for f, ll in linii.values() if ll and f), None) or next((ll for _, ll in linii.values() if ll), ())
    fata = len(LATIMI_FATA)          # simbolul: în grupa „Firma”, înaintea coloanelor liniei
    grupe = "".join(f'<th class="grup" colspan="{sum(1 for x in model if x.grup == g) + (fata if g == "Firma" else 0)}">'
                    f'{_e(g)}</th>' for g in GRUPE_LINIE if any(x.grup == g for x in model))
    spre = lambda i, x: f'/manual?c={x.manual}' if x.manual else f'#col-{i}'
    filtru = lambda i, x: (f' data-col="{fata + i}"' if x.nume in FILTRATE else "") + (
        f' data-ordine="{fata + i}"' if x.nume in ORDONATE else "")
    cap = "".join(f'<th title="{_e(x.ce)}"{filtru(i, x)}><a href="{spre(i, x)}">{titlu_coloana(x.nume)}</a></th>'
                  for i, x in enumerate(model))

    def celula(x) -> str:
        cls = {1: "bine", -1: "rau"}.get(x.sens, "")
        v = "·" if x.valoare == "la fișa firmei" else x.valoare
        # „Trend”: în filtru, semnul cu cuvântul lui
        f_ = next((f' data-f="{s_} {DIRECTIE[k]}"' for k, s_ in TREND.items() if x.nume == "Trend" and v == s_), "")
        cls = " ".join(k for k in (cls, "semn" if f_ else "", "na" if v == NU_SE_APLICA else "") if k)
        return f'<td{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}{f_} title="{_e(x.regula or x.valoare)}">{_e(v)}</td>'

    def rand(s) -> str:
        fisa, ll = linii.get(s, (False, None))
        cif = "".join(celula(x) for x in ll) if ll else f'<td colspan="{len(model)}">fără cifre</td>'
        n, ii = nume.get(s) or "—", din.get(s, [])
        cine = n + ("" if fisa else "; fișa din șablon") + "; " + (", ".join(ii) or "în niciunul din cei patru indici")
        return (f'<tr><td class="st{detii_celula(s, tale)}" data-f="{_e(filtru_simbol(s, tale))}" title="{_e(cine)}">'
                f'{simbol_firma(s, tale)}{semne_firma(s, tale, capt)}</td>{cif}</tr>')
    cuv = {1: "bine", -1: "rău", 0: "—"}
    expl = "".join(f'<tr id="col-{i}"><td>{_e(x.grup)}</td><td><b>{_e(x.nume)}</b></td><td>{_e(x.ce)}</td>'
                   f'<td>{cuv[x.sens] if x.sens else "fără culoare"}: {_e(x.regula)}</td></tr>' for i, x in enumerate(model))
    urmeaza = ("; ".join(f'<a href="/actiuni?simbol={quote(s)}">{_e(s)}</a>, {_e(v[:5])}, {_e(v[11:])}' for _, s, v in urm)
               or "nimic anunțat în " + SURSA_URMEAZA)
    return ('<div class="linia-standard"><table class="scor-macro egale indici filtrabil">' + latimi(model, LATIMI_FATA) +
            f'<thead><tr>{grupe}</tr><tr><th data-col="0" title="la mouse pe simbol, numele firmei și indicii din care face parte">{titlu_coloana("Simbolul")}</th>'
            f'{cap}</tr></thead><tbody>{"".join(rand(s) for s in ss)}</tbody></table></div><p class="filtru-stare nota"></p>'
            + FILTRU_JS +
            f'<p class="urmeaza-linie"><b>Urmează:</b> {urmeaza} ({SURSA_URMEAZA}).</p>'
            '<p class="nota">Aceleași coloane ca linia de sus a fiecărei fișe: la mouse pe numele coloanei, ce e; un clic '
            'deschide termenul din Manual sau explicația de dedesubt; la mouse pe cifră, pragul culorii. Scorurile sunt '
            'exercițiu, netestat, nu recomandări. <span class="bine">Verde</span> și <span class="rau">roșu</span>, numai '
            'unde o regulă scrisă dă pragul. Unitatea, în paranteză sub numele coloanei. ' + LEGENDA_DETII + ' (celula în violet metalic): o deții; <span class="captiv">⚠</span>: greu de vândut (coloana „Lichid”, roșie). ▾ filtrează (pe simbol, alegi firmele); ⇅ ordonează, pe coloanele '
            'care se compară între firme (nu pe prețuri, în lei pe acțiune). T3: ținta și orizontul, deasupra tabelului; pe poziția ta, cu PREȚ VÂNZARE, pe fișă. „Total”, '
            'verzi minus roșii, cu ⇅ ordonează: la firmele fără fișă completă (cu „·” în coloanele analizelor) are mai puține '
            'coloane colorate, deci nu se compară cu cele cu fișa completă; exercițiu, netestat. La mouse pe simbol, numele '
            'firmei și indicii din care face parte; capitalizarea, persoanele fizice, LAST BID, F2 și T2, pe fișă, sub linie. Ce nu face '
            'tabelul: nu compară firmele între ele; comparația e în „Locul în grup”, dedesubt, pe BET-XT, BET, '
            'BET-NG și BET-FI.' + ('' if set(COLOANE_FOND) <= jos else ' La fonduri (BET-FI) se judecă averea pe acțiune, nu '
                            'profitul: VUAN, P/VUAN (cât plătești pentru 1 leu din avere), câștigul averii pe 12 luni și pe '
                            '5 ani, costul administrării; DY cuprinde și restituirile de capital, la fondurile cu fișă. '
                            'P/E, P/E FWD, P/BV, EV/EBITDA, ROE și ND/EBITDA nu se aplică la fonduri (la mouse, motivul)'
                            + ('; pe un tabel numai cu fonduri, nu apar.' if set(NU_SE_APLICA_FOND) <= jos else
                               '; celulele fondurilor sunt goale la celelalte firme.')) + '</p>'
            '<details class="sectiune"><summary>Ce e fiecare coloană și ce e bine sau rău</summary>'
            '<table class="scor-macro"><tr><th>Grupa</th><th>Coloana</th><th>Ce e</th><th>Bine sau rău</th></tr>'
            f'{expl}</table></details>' + DESCHIDE_JS)


def raspuns_actiuni(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/actiuni”: firmele cu analiza făcută; cu `?simbol=`, fișa acțiunii; cu `?ce=univers`, universul
    fișelor; cu `?indice=`, firmele unuia dintre indicii din `INDICI_ACTIUNI`."""
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    t3_setare(q)                     # ținta T3 aleasă deasupra liniei, ținută până la schimbare
    if q.get("ce") == "univers":
        return 200, pagina("Universul fișelor", html_inventar_firme(), activ="/actiuni")
    if "indice" in q:
        indice = next((i for i, _ in INDICI_ACTIUNI if i.upper() == q["indice"].upper()), None)
        if indice is None:
            return 404, pagina("Acțiuni", butoane_actiuni("") + f'<p class="eroare">Indicele „{_e(q["indice"])}” nu e '
                               'pe pagină: BET, BET-XT, BET-FI, BET-NG.</p>', activ="/actiuni")
        return 200, pagina(f"Acțiuni · {indice}", f'{capul_actiuni(indice)}{butoane_actiuni(indice)}'
                           + form_t3({"indice": indice}) + html_indice(indice), activ="/actiuni")
    simbol = q.get("simbol", "").upper()
    if simbol:
        d, p, eroare = portofoliul_autorului()
        try:
            f = fisa_actiune.construieste(simbol, d)
        except ValueError as ex:
            return 404, pagina("Acțiuni", f'<p class="eroare">{_e(ex)}.</p>', activ="/actiuni")
        try:
            c = grafic_tehnic.din_interogare(cu_sablon({**q, "simbol": simbol}))
        except ValueError as ex:
            return 400, pagina("Acțiuni", f'<p class="eroare">Graficul: {_e(ex)}.</p>', activ="/actiuni")
        try:
            tinta = _numar(q.get("tinta"))
        except ValueError as ex:
            return 400, pagina("Acțiuni", f'<p class="eroare">Ținta: {_e(ex)}.</p>', activ="/actiuni")
        try:
            suma = _numar(q.get("suma"))
        except ValueError as ex:
            return 400, pagina("Acțiuni", f'<p class="eroare">Suma: {_e(ex)}.</p>', activ="/actiuni")
        if suma is not None and suma <= 0:
            return 400, pagina("Acțiuni", '<p class="eroare">Suma: trebuie să fie mai mare decât zero.</p>',
                               activ="/actiuni")
        return 200, pagina(f"Fișa {simbol}", spre_manual(html_fisa(f, c, prima_pagina.capul(f, d), tinta=tinta, d=d,
                                                                 valoare_cont=valoarea_contului(d, p), p=p, suma=suma),
                                                       "fisa"), activ="/actiuni")
    # acțiunile autorului au ieșit de aici: le vede pe prima pagină, în portofoliu (autorul, 21.11.2026)
    corp = [capul_actiuni() + butoane_actiuni("") + form_t3(), html_cu_analiza(),
            '<form class="fisier" method="get" action="/actiuni"><label>Fișa oricărei acțiuni de pe BVB, după simbol '
            '<input name="simbol" size="8"></label><button>Deschide fișa</button></form>']
    return 200, pagina("Acțiuni", "\n".join(corp), activ="/actiuni")


def lista_pp(d, p, eroare: str, q: dict, fel_: str, unde: str, gol: str) -> list:
    """Pe „Acțiuni” și „ETF-uri”: tabelul primei pagini, numai cu pozițiile de felul acela, cu ținta lor."""
    corp = []
    if eroare:
        corp.append(f'<p class="eroare">Portofoliul nu se poate calcula: {_e(eroare)}.</p>')
    if p is None:
        return corp
    try:
        toate, tinte = tinte_din(q)
    except ValueError as ex:
        corp.append(f'<p class="eroare">Ținta: {_e(ex)}; se folosesc cele de pornire.</p>')
        toate, tinte = None, {}
    rr = [r for r in prima_pagina.randuri(d, p, tinte, toate) if r.fel == fel_]
    if not rr:
        return corp + [f'<p class="nota">{_e(gol)}</p>']
    return corp + [f'<form id="{FORMULAR_TINTE}" method="get" action="{unde}"></form>', tabel_pp(rr)]


def raspuns_etf(interogare: str) -> tuple:
    """(cod HTTP, HTML) pentru „/etf”: ETF-urile ținute. Fișa ETF-ului vine după fișa acțiunii."""
    d, p, eroare = portofoliul_autorului()
    q = {k: v[-1].strip() for k, v in parse_qs(interogare).items()}
    corp = ['<h1 class="titlu">ETF-urile</h1><p class="ajutor">Fondurile listate pe care le ții. Fișa lor (graficul, '
            'dividendele, costurile) vine după fișa acțiunii.</p>']
    corp += lista_pp(d, p, eroare, q, prima_pagina.ETF, "/etf", "Nu ții ETF-uri acum.")
    return 200, pagina("ETF-uri", "\n".join(corp), activ="/etf")



class Cereri(BaseHTTPRequestHandler):
    def _refuzat(self, schimba: bool) -> bool:
        motiv = de_aici(self.headers, self.server.server_address[1], schimba)
        if motiv:
            self._trimite(403, pagina("Refuzat", f'<p class="eroare">Cererea nu e primită: {_e(motiv)}.</p>'))
        return bool(motiv)

    def do_POST(self):
        # corpul se citește înaintea refuzului: un socket închis cu date necitite primește RST pe Windows, iar
        # clientul pierde răspunsul 403 (`ConnectionAbortedError`, testul B17, intermitent, 11.11.2026)
        corp = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self._refuzat(schimba=True):
            return
        u = urlsplit(self.path)
        q = {k: v[-1] for k, v in parse_qs(corp.decode("utf-8", "replace")).items()}
        if u.path in ("/desene", "/sabloane"):
            return self._trimite(*posteaza_desene(u.path, q), tip="application/json; charset=utf-8")
        return self._trimite(404, pagina("Negăsit", '<p class="eroare">Pagina nu există.</p>'))

    def do_GET(self):
        u = urlsplit(self.path)
        if self._refuzat(schimba=get_schimba(u.path, u.query)):
            return
        if u.path == "/viata":
            return self._trimite(200, "viu", "text/plain; charset=utf-8")
        if u.path == "/rezultat-start":    # pagina de start întreabă până se termină citirea contului
            return self._trimite(200, json.dumps(stare_rezultat_start()), "application/json; charset=utf-8")
        if u.path == "/rapoarte/fisier":
            try:
                cod, corp, tip, nume = fisierul(u.query)
            except Exception as ex:   # ca la celelalte pagini: se spune pe pagină
                cod, corp, tip, nume = 500, pagina("Eroare", f'<p class="eroare">Fișierul n-a ieșit: '
                                                             f'{_e(type(ex).__name__)}: {_e(ex)}</p>'), None, None
            return self._trimite(cod, corp, tip or "text/html; charset=utf-8", nume)
        pagini = {"/": raspuns_prima, POZITII: raspuns_acasa, "/fidelis": raspuns, "/actiuni": raspuns_actiuni, "/etf": raspuns_etf,
                  "/ponderi": raspuns_ponderi, "/analize": raspuns_analize, "/forecasturi": raspuns_forecasturi,
                  "/portofoliu": raspuns_portofoliu, "/istoric": raspuns_istoric, "/calculator": raspuns_calculator,
                  "/rapoarte": raspuns_rapoarte, "/grafic": raspuns_grafic,
                  "/manual": raspuns_manual}
        if u.path not in pagini:
            return self._trimite(404, pagina("Negăsit", '<p class="eroare">Pagina nu există.</p>'))
        try:
            cod, corp = pagini[u.path](u.query)
        except Exception as ex:   # se spune pe pagină, nu se ascunde într-un jurnal pe care nu-l vede nimeni
            cod, corp = 500, pagina("Eroare", f'<p class="eroare">Raportul a căzut: {_e(type(ex).__name__)}: '
                                              f'{_e(ex)}</p>')
        self._trimite(cod, corp)

    def _trimite(self, cod, text, tip="text/html; charset=utf-8", nume=None):
        date_ = text if isinstance(text, bytes) else text.encode("utf-8")
        self.send_response(cod)
        self.send_header("Content-Type", tip)
        if nume:
            self.send_header("Content-Disposition", f'attachment; filename="{nume}"')
        self.send_header("Content-Length", str(len(date_)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(date_)

    def log_message(self, *_):   # sub pyw nu există stderr
        pass


class _Server(ThreadingHTTPServer):
    # Pe Windows, SO_REUSEADDR (pus de HTTPServer) lasă al doilea server pe un port ocupat, iar cererile ajung la
    # cel vechi (HarnessCraft). Fără el, portul ocupat se vede la pornire.
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def server(port=PORT):
    return _Server(("127.0.0.1", port), Cereri)


# --- Pornirea: închide ce a rămas de la pornirile vechi ---

# Serverul pornit din `Porneste_MyMoneyLab.vbs` sau din terminal: după program și linia de comandă. Un shell care
# doar pomenește modulul (o comandă a agentului) nu se atinge.
_PROGRAME = {"py.exe", "pyw.exe", "python.exe", "pythonw.exe"}
_VECHI = re.compile(r"-m mymoneylab\.pagina\b", re.I)


def de_oprit(procese, eu, sintetic=False):
    """procese: [(pid, părinte, program, linia de comandă)]. Pornirile vechi, fără mine și fără strămoșii mei
    (lansatorul `pyw`), ca să nu se închidă chiar pornirea de acum. Numai cele de același fel (B38): instanța de
    probă (`--sintetic`) le închide pe cele de probă, pornirea obișnuită pe cele obișnuite — proba agentului nu
    închide pagina autorului, nici invers."""
    parinte = {p: pp for p, pp, _, _ in procese}
    ai_mei, x = set(), eu
    while x in parinte and x not in ai_mei:
        ai_mei.add(x)
        x = parinte[x]
    ai_mei.add(x)
    return [p for p, _, prog, linie in procese
            if p not in ai_mei and (prog or "").lower() in _PROGRAME and _VECHI.search(linie or "")
            and ("--sintetic" in (linie or "")) == sintetic]


PS_PROCESE = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process | ForEach-Object { "
              "[Console]::Out.WriteLine(('{0}{4}{1}{4}{2}{4}{3}' -f $_.ProcessId, $_.ParentProcessId, $_.Name, "
              "($_.CommandLine -replace '\\s+', ' '), [char]9)) }")
_FARA_FEREASTRA = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # sub pyw, powershell și-ar deschide consola


def _procese():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", PS_PROCESE], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60, creationflags=_FARA_FEREASTRA)
    procese = [(int(c[0]), int(c[1]), c[2], c[3]) for c in (x.split("\t", 3) for x in r.stdout.splitlines())
               if len(c) == 4 and c[0].isdigit() and c[1].isdigit()]
    if not procese:
        raise ValueError(f"lista proceselor e goală ({r.stderr.strip()[:200]})")
    return procese


def opreste_vechi(port=PORT, sintetic=False) -> int:
    """Închide serverele rămase de la pornirile vechi de același fel (`de_oprit`); numai pe Windows. Întoarce câte
    a găsit."""
    if os.name != "nt":
        return 0
    try:
        vechi = de_oprit(_procese(), os.getpid(), sintetic)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0   # pornește oricum; un port ocupat se spune mai jos
    for p in vechi:
        # numai procesul găsit, fără copiii lui (/T): browserul pornit de un server vechi e copilul lui
        subprocess.run(["taskkill", "/F", "/PID", str(p)], capture_output=True, creationflags=_FARA_FEREASTRA)
    for _ in range(30):   # portul se eliberează după ce moare procesul
        try:
            server(port).server_close()
            break
        except OSError:
            time.sleep(0.1)
    return len(vechi)


def browserul() -> Path | None:
    """Chrome, altfel Edge, după cale. Browserul implicit nu e de ajuns: pe mașina autorului, `http` duce la Edge
    (`MSEdgeHTM`), care nu pornește, iar Windows deschide dialogul „Pick an app” (3 nov. 2026)."""
    for var, cale in (("ProgramFiles", r"Google\Chrome\Application\chrome.exe"),
                      ("ProgramFiles(x86)", r"Google\Chrome\Application\chrome.exe"),
                      ("LOCALAPPDATA", r"Google\Chrome\Application\chrome.exe"),
                      ("ProgramFiles(x86)", r"Microsoft\Edge\Application\msedge.exe"),
                      ("ProgramFiles", r"Microsoft\Edge\Application\msedge.exe")):
        if os.environ.get(var) and (p := Path(os.environ[var]) / cale).is_file():
            return p
    return None


def deschide_tab(adresa):
    """Un tab nou în Chrome sau Edge; fără ele, browserul implicit."""
    p = browserul() if os.name == "nt" else None
    if p is None:
        return webbrowser.open(adresa)
    subprocess.Popen([str(p), adresa])   # Chrome deja pornit primește tabul și procesul acesta iese
    return True


def deschide_in_browser(adresa, deschide=deschide_tab) -> int:
    """Deschide un tab nou, apoi închide taburile vechi ale paginii (Chrome sau Edge, `inchide_taburi.ps1`): întâi
    cel nou, altfel fereastra rămasă goală se închide și Chrome își reface sesiunea cu tabul vechi. Câte a închis."""
    if os.name != "nt":
        deschide(adresa)
        return 0
    try:
        ps = subprocess.Popen(["powershell", "-NoProfile", "-Command", (Path(__file__).parent / "inchide_taburi.ps1")
                               .read_text(encoding="utf-8")], stdout=subprocess.PIPE, text=True,
                              creationflags=_FARA_FEREASTRA)
        for rand in ps.stdout:   # „pregatit”: taburile vechi sunt ținute minte
            if rand.strip() == "pregatit":
                break
        deschide(adresa)
        rest = ps.stdout.read().split()
        ps.wait(timeout=60)
        return int(rest[-1]) if rest and rest[-1].isdigit() else 0
    except (OSError, ValueError, subprocess.SubprocessError):
        deschide(adresa)
        return 0


def nu_porneste(text, caseta=None) -> int:
    """Fără fereastră de terminal, motivul se vede într-o casetă pe ecran."""
    print(text)
    if caseta is None and os.name == "nt":
        import ctypes
        caseta = lambda x: ctypes.windll.user32.MessageBoxW(None, x, TITLU, 0x30)   # 0x30: semnul de atenție
    if caseta:
        caseta(text)
    return 1


PREGATIRE_SECUNDE = 60


def pregateste(o_data: bool = False) -> None:
    """Ține în memorie ce cer „Toate emisiunile” (raportul pe toate, ~8 s), „Pozițiile Fidelis” (analiza de seară,
    ~2 s) și indicii de pe „Acțiuni” (liniile firmelor, ~4 s): la pornire, apoi o dată pe minut; se recalculează numai după date noi (descărcarea de seară, API-ul),
    altfel e o verificare de ~0,3 s (autorul, 18.11.2026: „când trec de la o pagină la alta durează mult”)."""
    while True:
        for f in (context_portofoliu, rapoarte_zilei, linii_indici):   # întâi cea scurtă
            try:
                f()
            except Exception:   # pagina însăși spune eroarea, la deschidere
                pass
        if o_data:
            return
        time.sleep(PREGATIRE_SECUNDE)


def main(argv) -> int:
    if {"-h", "--help"} & set(argv):    # nu pornește nimic: pornirea închide serverul autorului (13.12.2026)
        print(__doc__.split(chr(10) + chr(10))[0] + chr(10) + chr(10) + "Opțiunile: --port N, --fara-browser, --sintetic, --locuri-grup.")
        return 0
    if sys.stdout:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--locuri-grup" in argv:      # etapa F, pasul 4: scrierea lunară a locurilor în grup; fără server
        from mymoneylab import jurnal_grup
        return jurnal_grup.main(argv, cifre_jurnal, _componenta_indici().get("indici", {}))
    if "--sintetic" in argv:         # instanța de probă, lângă a autorului (B33)
        from mymoneylab import sintetic
        mutate = sintetic.muta()
        desene.DOSAR = sintetic.DOSAR / "desene"     # desenele și șabloanele probei nu ating ale autorului
        print(f"Pe date sintetice, în {sintetic.DOSAR}: {len(mutate)} căi mutate din date/personal; "
              f"rămase: {len(sintetic.ramase())}; contul, închis.")
    implicit = PORT if "--sintetic" not in argv else sintetic.PORT
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else implicit
    if n := opreste_vechi(port, "--sintetic" in argv):
        print(f"Am închis {n} procese rămase de la pornirile vechi.")
    try:
        s = server(port)
    except OSError:
        return nu_porneste(f"{TITLU} nu poate porni: portul {port} e ocupat de alt program. Dacă pagina rulează deja, "
                           f"deschide http://127.0.0.1:{port} în browser.")
    adresa = f"http://127.0.0.1:{port}"
    print(f"{TITLU} rulează la {adresa}")
    threading.Thread(target=pregateste, daemon=True).start()   # ziua cea mai nouă, cât se deschide browserul
    if "--sintetic" not in argv:
        threading.Thread(target=citeste_bvb, daemon=True).start()   # indicatorii bvb.ro, la fiecare pornire
    if "--fara-browser" not in argv:
        # instanța de probă deschide numai tabul ei: taburile vechi se închid după titlu, deci și al autorului (B38)
        tab = deschide_tab if "--sintetic" in argv else deschide_in_browser
        threading.Thread(target=tab, args=(adresa,), daemon=True).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
