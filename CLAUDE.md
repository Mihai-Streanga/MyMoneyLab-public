# MyMoneyLab — instructions for Claude Code

A local web application that analyses Romanian government bonds (Fidelis) and the shares of the Bucharest Stock
Exchange, so that one investor can decide on real figures, with every cost included. A personal prototype; nothing it
shows is investment advice. Code comments, docstrings and the interface are in Romanian; keep new ones in Romanian.

## Map

| path | what it holds |
|---|---|
| `src/mymoneylab/pagina.py` | the local server and every page; it calls the modules below and computes nothing itself |
| `src/mymoneylab/costuri.py`, `dobanda.py`, `randament.py`, `zile_bursa.py` | the core formulas: order cost and break-even, accrued interest, yield, trading days |
| `src/mymoneylab/profiluri_cost.json` | the fee profiles, as data, with their source |
| `src/mymoneylab/fundamental_scor.py`, `macro_scor.py`, `analiza_tehnica.py` | the scores and the analyses |
| `src/mymoneylab/sintetic.py` | the instance on an invented portfolio (`--sintetic`) |
| `date/piata/` | public market data, byte for byte; the corpus of the tests |
| `docs/` | the studies behind the formulas; one written company analysis (TLV) |
| `docs/ARCHITECTURE.md` | how the parts fit together |

## Commands

```bat
py -m pip install -r requirements-tests.txt
set PYTHONPATH=src
py -m mymoneylab.pagina --sintetic
py -m unittest discover -s tests -t .
```

Tests listed in `tests/privat.toml` need files kept in the author's private repository and are **skipped with their
reason** here; add any new test that needs them to that list.

## Invariants

None of these is broken without a written reason.

- **Every figure shows its formula or its source.** A new column gets its plain-words entry in the Manual.
- **A rule is an "exercise, untested" until it passes a test on history**, and the page says so.
- **Forecasts are judged only on what follows their writing.** The journals only grow.
- **The page computes nothing.** It calls the calculation modules.
- **No recommendation on any page.** The tests reject the word.
- **Nothing leaves the computer** except the market downloads; the server binds `127.0.0.1`.
- **Market data is kept byte for byte** as the source gave it (`.gitattributes`).
