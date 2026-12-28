# Five-Factor Replay

Offline, deterministic simulation of a five-factor daily trading decision system on historical `GOOG` (Nasdaq, USD) bars, with full trade-by-trade reconciliation, leave-one-out factor attribution, cost sensitivity, and risk controls.

**No AI is in the decision path.** Every vote, signal, position size, stop check, order fill, metric, and report artifact is computed deterministically using Python 3.12 standard library `Decimal` arithmetic. No LLM inference, machine learning, or external API calls occur anywhere in the trading or reporting code.

## What the final test showed

[One-page design and AI disclosure](submission/design-and-ai.pdf) | [Rules and rationale](docs/SPEC.md) | [Scenario results](results/final/scenarios.csv) | [Monthly results](results/final/periods.csv)

From January 2011 through December 2012, $100,000 grew to **$103,349.16** after $350.23 in trading costs. The system won 8 of 15 trades (53.33%) and reached its +0.50% monthly goal in **4/24 months**. The target never changes the trading rules.

| Simulation | Net return | Maximum drawdown |
|---|---:|---:|
| Five votes, 10 bps per side | +3.35% | 1.27% |
| Buy and hold, same first eligible open | +16.47% | 25.62% |
| Cash | 0.00% | 0.00% |

The strategy trailed buy and hold. It was exposed on 36.25% of sessions and averaged only 4.30% of equity invested across all sessions. Cash helps explain the smaller drawdown. Doubling costs cut the return to +2.85%. The small sample cannot establish a durable advantage.

## Quick start

Download and extract the repository or clone it. Open CMD in the folder containing `rules.toml`. To inspect the report immediately, open `results/final/index.html` locally. GitHub's file viewer shows HTML source.

Reproduce the published final holdout run offline into a separate `reproductions/<id>/` folder and verify byte-for-byte parity with `results/final/`:

```cmd
py -3.12 -m replay reproduce --block final
```

Run the independent non-browser test suite (does not access `data/final/` or `results/final/`):

```cmd
uv run --locked pytest -q
```

Open the latest self-contained offline HTML report directly in any browser (no server or network required):

```text
results/final/index.html
```

## Requirements & Setup

- **Python:** `3.12` (`>=3.12,<3.13`)
- **Runtime dependencies:** None (Python 3.12 standard library only: `decimal`, `dataclasses`, `csv`, `json`, `tomllib`, `argparse`, `html`, `pathlib`)
- **Development / test / calendar tools:** `uv` with locked dependencies (`pyproject.toml` and `uv.lock`)

Install the locked environment for tests, linting, and data preparation:

```cmd
uv sync --locked
```

For offline reproduction from a ZIP archive or checkout where `py -3.12` is installed, `py -3.12 -m replay reproduce --block final` runs with stock Python 3.12 and requires no third-party packages or `.git` directory.

## Data Provenance & Chronological Splits

- **Instrument:** Historical Google Class A common stock (`GOOG`, Nasdaq, USD), raw unadjusted daily `Open`, `High`, `Low`, `Close`, and `Volume` (`Adj Close` excluded).
- **Source archive:** Pinned Bokeh sample data archive (`bokeh/bokeh_sampledata` commit `d15511fb06b9bad0278af177bbcb82648764334c`, `stocks.csv.gz`), SHA-256 `5abadf99b2d394f920120a27de6f0df129859d71d4cfb0bf661bcc99446ab1fd`, originating from public-domain Quandl WIKI history.
- **Session validation:** Checked against the US equities NASDAQ calendar via `pandas_market_calendars` (including the 2007-01-02 closure). See `data/PROVENANCE.md` for flagged extreme sessions and hash-verified manifests.
- **Non-overlapping chronological blocks** (50-session warm-up from the prior block, `$100,000` fresh starting capital per scored block):
  - `history`: `2005-01-03` to `2005-12-30` (252 rows, warm-up only)
  - `dev`: `2006-01-03` to `2009-12-31` (1,007 rows, development and diagnostics)
  - `validation`: `2010-01-04` to `2010-12-31` (252 rows, single pre-freeze dress rehearsal)
  - `final`: `2011-01-03` to `2012-12-31` (502 rows, 24 monthly observations, blind holdout)

## Trace a decision

On January 3, 2011 the five votes were **0, +1, +1, 0, 0**. Momentum and range stability brought the score to the +2 entry threshold. With a $500 planned loss budget and a $616.437 opening cap, the system sized 19 shares before seeing the next open. Order `O-0001` filled at $605.62 on January 4. The January 6 score fell to zero, so the position exited at $615.91 on January 7. Trade `T-0001` earned **$172.30** after both fees.

Follow the dates in [decisions](results/final/decisions.csv), [orders](results/final/orders.csv) and [trades](results/final/trades.csv). The 4% stop and 10% drawdown halt are triggers. An overnight gap can push losses beyond the planned budget or halt level.

| Vote | Why include it? | Return without it |
|---|---|---:|
| Trend | A 50-session average tests sustained direction. | +1.34% |
| Momentum | A 10-session return tests recent movement and may overlap with trend. | +1.27% |
| Range stability | Narrower daily ranges may favor holding, even though declines can be calm. | +3.43% |
| Volume | Unusual volume may confirm a daily move. | +2.73% |
| Rejected gaps | A weak open followed by a recovery can be invisible in close-to-close returns. | +3.59% |

Each row sets one vote to zero for the entire simulation with thresholds unchanged. Removing range stability or rejected gaps improved this sample. These comparisons change the trading path and exposure. They do not isolate causal effects. No rules were retuned.

## Replaying and testing

The release includes the required data and receipts. Preparation and first evaluation are one-time research operations. Use `reproduce` for the published result. For an isolated exercise, copy `rules.toml` to `practice.toml`, change only `entry_score` to `3` in the copy and run the following command. Output goes to `practice/dev/`.

```cmd
py -3.12 -m replay run --block dev --rules practice.toml
```

### Tests, lint and formatting

The browser suite uses installed Google Chrome. If Windows reports a hardlink error (396), run `set UV_LINK_MODE=copy` in the same CMD window before retrying uv.

```cmd
uv run --locked pytest -q
uv run --locked --group browser pytest -q -m browser tests/test_browser.py
uv run --locked ruff check .
uv run --locked ruff format --check .
```

## Latest Report & Deliverables

Open `results/final/index.html` in a browser offline. All tables, inline SVG charts, and expandable trade-by-trade five-factor explanations are generated from the single reconciled event ledger in `results/final/`:

- `results/final/index.html` — self-contained offline dashboard
- `results/final/decisions.csv` — daily close votes, scores, actions, and reasons
- `results/final/orders.csv` — submitted, filled, expired, and skipped orders
- `results/final/trades.csv` — closed trades with entry/exit fills, costs, P&L, and budget breach flags
- `results/final/equity.csv` — daily mark-to-market cash, shares, equity, drawdown, and halt state
- `results/final/periods.csv` — monthly marked-to-market returns and `+0.50%` monthly target tracking
- `results/final/scenarios.csv` — 10-scenario matrix (base, 5 leave-one-out vote neutralizations, 0/20 bps costs, cash, buy-and-hold)
- `results/final/metrics.json` — canonical metrics, annual results, scenario comparisons, and 15-row conditional vote attribution
- `results/final/manifest.json` — SHA-256 digests of all artifacts, inputs, rules, and renderer

## Judge Reproduction Steps

From a fresh clone or extracted ZIP archive (no `.git` or network required once prepared inputs and `protocol/` receipts are present):

1. Verify Python 3.12 (`py -3.12 --version`).
2. Run `py -3.12 -m replay reproduce --block final` (or `uv run --locked python -m replay reproduce --block final`).
   - Verifies `protocol/freeze.json`, governed file digests (`replay/*.py`, `tools/prepare.py`, `rules.toml`, `pyproject.toml`, `uv.lock`), and input manifests.
   - Recomputes all 10 scenarios on the `final` block into a fresh directory under `reproductions/<uuid>/` without modifying `results/final/`.
   - Compares every deterministic CSV, JSON, and HTML byte against `results/final/` and exits `0` only on an exact match.
3. Open `results/final/index.html` offline in Chrome or another browser and inspect the summary, 10 scenarios, monthly target table, and expandable trades.
4. Run `uv run --locked pytest -q` to confirm the unit/integration test suite passes independently of `data/final/`.

## Limitations

- **Simulation only:** No real money, live broker integration, streaming feed, partial fills, queue modeling, or tick rounding.
- **Single-stock sample:** Evaluates only pre-split `GOOG` (2005–2012), creating survivor bias and zero guarantee of future performance.
- **Long or cash only:** No short selling, leverage, dividends, interest, or taxes.
- **No ML or server:** Fixed deterministic `Decimal` rules in `rules.toml` (`entry_score = 2`, `exit_score = 0`); no parameter optimization, no model inference, and no hosted backend.
- **Local custody:** `protocol/` receipts and `freeze.json` verify internal file consistency; a later public upload cannot independently prove when the data was first seen.
