# MyMoneyLab — a personal lab for Romanian government bonds and stocks

> **Not investment advice.** MyMoneyLab is a personal prototype, built for one investor. Nothing in this repository —
> the figures, the scores, the forecasts or the company analysis it contains — is investment advice, a recommendation,
> or an offer or solicitation to buy or sell any security. Figures may contain errors; rules marked "exercise,
> untested" have not been validated; past performance does not guarantee future results. Investing involves risk,
> including the loss of the money invested. Before any decision, read the original sources and consult an authorised
> investment adviser.

MyMoneyLab is a local web application that analyses Romanian retail government bonds (Fidelis, listed on the
Bucharest Stock Exchange) and the shares traded on the Bucharest Stock Exchange (BVB), so that one investor can decide
what to buy and what to sell on real figures, with every cost included. It was built for the author's own account,
which connects to it through the broker's read-only API.

This copy is **version 2.0**, running on an **invented portfolio**: the author's account, orders and journals are not
in it, and the broker connection is closed.

It is a project of the [Streanga Method](https://github.com/Mihai-Streanga/streanga-method-for-claude), designed in
claude.ai and built in Claude Code.

## The problem

A beginner investor with a few thousand lei wants to trade Fidelis bonds on the exchange before maturity, then
shares. Analysing a single bond issue by hand takes hours; the real cost of an order and the price at which it starts
to make money are worked out by hand and easily got wrong. The broker's platform does not show why a price moves, how
liquid an issue is at the investor's amount, or whether a buying rule would have worked in the past. Without those
figures, the decision stays emotional.

## What it does

| Area | What the application computes |
|---|---|
| **Costs** | the cost of an order and its break-even price, on the broker's fee schedule; the price needed for a target profit; the net result after fees and tax |
| **Fidelis bonds** | accrued interest, yield to maturity, modified duration, liquidity at the investor's amount, the yield curve (Nelson-Siegel) and how far each issue sits from it |
| **Shares (BVB)** | for each of the 29 companies in the BET-XT index: price ratios (P/E, P/BV, EV/EBITDA), profitability, debt, dividends, a 32-row fundamental score, a technical analysis written by the program, the company against its sector and index |
| **Market** | a 15-factor macroeconomic score for Romania, the whole exchange's valuation month by month, the market's trend and breadth |
| **The account** | positions, profit and loss net of fees and tax, diversification, and the same money as if it had gone into the BET index ETF |
| **Forecasts** | comparisons between companies, each written down with its plan before the first figure and judged only on what follows |

![The company page, Banca Transilvania (TLV)](docs/screenshots/company-tlv.png)

| | |
|---|---|
| ![Start](docs/screenshots/start.png) | ![Portfolio, on the invented portfolio](docs/screenshots/portfolio.png) |
| ![Fidelis: every issue, ranked by yield](docs/screenshots/fidelis.png) | ![The Manual](docs/screenshots/manual.png) |

Every page is plain HTML served by Python's standard library on `127.0.0.1`; the charts are SVG drawn from Python.
**No AI model is called anywhere**: every figure is computed by code from written rules.

## How it is built to be trusted

- **Every figure shows its formula or its source.** The Manual (`/manual`) explains each column in plain words, with
  the formula and the calculation on the account's own figures.
- **A rule is an "exercise, untested" until it passes a test on history.** The pages say so next to it.
- **Forecasts are judged forward, not fitted backward.** Each one is written to an append-only journal with its plan,
  and scored only on what happens after it was written. Two candidate scores (technical; macro plus fundamental) were
  tested on past data and failed; the pages say that too.
- **Independent recomputation.** Costs, accrued interest, yield and the exchange rate are checked against a second,
  independent calculation, and against the broker's own figures, with a three-state verdict (agrees, differs,
  cannot tell).
- **Guards that stop the run.** A file that reads incomplete stops the calculation with the reason, instead of
  producing a wrong number quietly.

## What this repository holds

- `src/mymoneylab/` — the application (115 modules) and its fee profiles;
- `tests/` — the test suite (`unittest`), built from worked examples, from figures recomputed independently on real
  market data, and from broken files that reach the error branches;
- `date/piata/` — the public market data the application and the tests run on: exchange history, BNR exchange
  rates, company reports, budgets, macro series;
- `docs/` — the studies behind the formulas (liquidity, the yield curve, duration, total return, the scores), in
  Romanian;
- **one written company analysis, Banca Transilvania (TLV)**, as an example: `docs/TLV-analiza-fundamentala.md`,
  shown on the company's page in the application. It is **valid as of 25 November 2026**, with the third-quarter
  2026 report (published 20 November 2026) and that day's price. In the author's copy it is redone when a new report
  or a new price changes its figures; here it stays as it was on that date.

What stays private: the author's account (positions, orders, credentials), the decision journals, the working
reports, the written analyses of the other companies, and the working method itself.

The interface and the code comments are in **Romanian**: the tool was made for a Romanian investor.

## Running it

Windows, Python 3.12 or newer (developed on 3.14). Besides the standard library, the application needs one package,
`tzdata`, the time-zone database that Windows does not ship; three optional libraries (`pymupdf`, `pypdf`, `xlrd`)
are needed only to read newly downloaded PDF and XLS reports.

Once, from a terminal in the repository folder:

```bat
py -m pip install -r requirements.txt
```

Then double-click `Porneste_MyMoneyLab.vbs`, or from the same terminal:

```bat
set PYTHONPATH=src
py -m mymoneylab.pagina --sintetic
```

The browser opens at `http://127.0.0.1:8795`, on the invented portfolio. Every page works on the market data in
`date/piata/`, as it stood at version 2.0; the download buttons need the broker's API and stay closed.

The tests (one of them recomputes a correlation independently with `numpy`, which the application does not use):

```bat
py -m pip install -r requirements-tests.txt
py -m unittest discover -s tests -t .
```

## License

© 2026 Mihai Streanga. All rights reserved. Source shown for portfolio purposes: you may clone, install and run it to
evaluate it. Any other use (copying, modifying, redistributing, commercial use) needs the author's written permission.

## About the author

Mihai Streanga is an HR and payroll specialist who builds tools with Claude.
[LinkedIn](https://www.linkedin.com/in/mihai-%C5%9Ftreang%C4%83-aa3a2b176/)
