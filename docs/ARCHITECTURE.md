# MyMoneyLab — architecture

How the application is built, at version 2.0. Module names, comments and the interface are in Romanian; this page
names each part in English and gives the module in brackets.

## Shape

A local web page served by Python's standard library (`http.server`) on `127.0.0.1`, for a single user. Charts are
SVG drawn from Python; the page uses no JavaScript framework and no build step. Three optional libraries read
downloaded documents, each imported only inside its reading function, so the page and the calculations run without
them: `pymupdf` (company and exchange PDFs), `pypdf` (dynamic PDF forms), `xlrd` (one `.xls` series). The one
required package is `tzdata` (`requirements.txt`): the clocks of the exchange and of the news run on
`Europe/Bucharest`, and Windows has no time-zone database of its own.

```
py -m pip install -r requirements.txt         # once: tzdata
py -m mymoneylab.pagina --sintetic            # the page, on an invented portfolio, port 8795
py -m pip install -r requirements-tests.txt   # once, for the tests: numpy, one independent recomputation
py -m unittest discover -s tests -t .          # the tests, from the repository root
```

`tests/__init__.py` puts `src/` on the path; the application itself is not installed as a package.

## The pages

| Page | Path | What it shows |
|---|---|---|
| Start | `/` | a full-screen scene with eight buttons and the account's net result in the centre (`pagina_start.py`) |
| Portfolio | `/pozitii` | every position (shares, ETFs, Fidelis) on the same columns: cost with fees, bid, net value after fees and tax, P/L, break-even, holding days, P/E, P/BV, dividend yield, and the selling price for each row's target (`prima_pagina.py`) |
| BVB | `/actiuni` | the companies, the BET, BET-XT, BET-FI and BET-NG indices, each company's standard line, its place in its group, and a page per company (`?simbol=`) |
| Fidelis | `/fidelis` | the report on every issue, the bond positions, the order calculator, the reports as Excel and PDF |
| Weights | `/ponderi` | the account's diversification and "you against the market": the same money in the BET index ETF (`diversificare.py`, `portofoliu_fictiv.py`) |
| Analyses | `/analize` | three general analyses, with no company named: macroeconomic, fundamental, technical |
| Forecast | `/forecasturi` | each forecast, what it says now and how often it has been right, from the journal |
| Manual | `/manual` | every column in plain words, with its formula and the calculation on the account's figures |

## The modules

All in `src/mymoneylab/`, one module per reason to change; 115 in all.

| Group | What it holds | Examples |
|---|---|---|
| **Core: formulas and data readers** | order cost and break-even on the fee profile, accrued interest (actual/actual), yield to maturity, trading days and T+2 settlement, BNR exchange rates, the exchange's history files, the broker API client | `costuri`, `dobanda`, `randament`, `zile_bursa`, `curs_bnr`, `istoric_bvb` |
| **Data: download and joining** | the evening download, the order book, the day's trades, a history joined day by day from several sources that must agree on common days | `descarca_bvb`, `istoric_lipit`, `registru` |
| **Fidelis analyses** | the report, liquidity at the investor's amount, the yield curve (Nelson-Siegel), modified duration and the effect of a new issue's rate | `raport`, `lichiditate`, `curba`, `durata` |
| **The account** | positions, history, the decision journal written from the API, the order calculator, net tax on a sale | `portofoliu`, `istoric`, `jurnal`, `calculator`, `impozit_actiuni` |
| **Shares: data** | the universe, daily history, indices and their components, dividends, company figures from the Ministry of Finance forms and the annual reports, approved budgets, macro series | `univers`, `istoric_actiuni`, `indici_bvb`, `dividende_bvb`, `fundamentale_mf`, `bugete`, `serii_macro` |
| **Shares: the company sheet and the analyses** | the company sheet, price multiples, profitability, the 15-row macro score, the 32-row fundamental score, the technical analysis written by the program, entry and exit prices, the company against its sector | `fisa_actiune`, `multipli`, `rentabilitate`, `macro_scor`, `fundamental_scor`, `analiza_tehnica`, `intrare_iesire`, `sector` |
| **Forecasts and journals** | each forecast with its plan written first, the append-only journals, the naive benchmark, the Brier score | `jurnal_forecast`, `jurnal_grup`, `prognoze_macro` |
| **Exercises** | buying and selling rules tested on history, each marked "exercise, untested" until it passes | `exercitiu_trend_actiuni`, `exercitiu_momentum_actiuni` |
| **Page and outputs** | the server and every page, the Manual, Excel and PDF export, the synthetic instance | `pagina`, `pagina_analize`, `manual`, `export`, `sintetic` |

## The module contract

Who may import whom is held by a test (`tests/test_contract_module.py`), on the syntax tree, including imports inside
functions:

1. **The core stands alone.** Formulas and data readers import only from the core; a formula changes only for its
   own reason.
2. **The page is the top.** Nothing imports `pagina`; only `pagina` imports `export` and `manual`. The page computes
   nothing itself: it calls the calculation modules.
3. **The account and the broker API, through few doors.** The API client is imported by a fixed list of modules,
   each with its reason; a new one joins the list with its reason.
4. **Import cycles stay as they are.** A new cycle stops the test.

## The data

| Folder | What it holds |
|---|---|
| `date/piata/` | public market data, kept byte for byte (`.gitattributes`): BNR rates, trading days, the exchange's history files and daily downloads, Fidelis issues and editions, share history, indices, dividends, company figures with their pages, budgets, macro series; the corpus of the tests |
| `date/piata/fundamentale/` | the figures behind each company's fundamental score, each with its source and page |
| `date/desene/` | hand drawings and templates for the chart |
| `date/personal/` | the account (positions, orders, confirmations); ignored by git and absent here. `--sintetic` moves every path under it to `tmp-sintetic/` and writes an invented portfolio there |

## What is checked, and how

| Area | Check |
|---|---|
| Costs and break-even | worked examples from the specification; the fee profiles transcribed from the broker's schedule; the broker's confirmation notes, to 0.01 lei |
| Accrued interest, yield | independent recomputation; the broker's own figures from its API, with a three-state verdict |
| Exchange rate | against bnr.ro, three-state verdict |
| Reading files | a completeness guard counted on a different path from the reader; broken sample files that reach the error branch |
| Broker API | a fake local WebSocket server; a start-up that names the source of the error |
| Forecasts and exercises | judged only on what follows their writing; the journal only grows |
| The page | the presence of every figure and formula on the page is tested |

Tests that need files kept in the author's private repository are skipped here, each with its reason
(`tests/privat.toml`).
