# Experiment specification · Five-Factor Replay

**Decision to review.** Can a small set of daily observations explain when to own one stock and when to sit out, after costs and loss controls? The test asks whether each vote improved this particular historical simulation. No claim of future profit or statistical significance.

## Contract from the organizer

Source checked on both pages of the local Dumroo Hackathon 2026 Problem 1 PDF, SHA-256 `a400c2f3a2db57efa2106f01021000c207fc608f78f1b41cb4fe566b5f64e17c`. See the [submission note](SUBMISSION.md) for the event window.

- One product and market, at least two years of daily history, five justified factors, evidence for each, explicit buy/sell/stay-out reasoning.
- Define entries, exits, size, a periodic profit target, maximum loss per trade and overall. Include trading costs and unseen data for a final backtest. Historical or simulated only. AI is allowed.
- Deliver working code and setup, report including periodic profit, win rate, largest drawdown and target comparisons, short demo, and **one page total** for design, limits, omissions with reasons and AI use, mistakes and corrections.
- Original factor is a possible tiebreaker worth zero extra points. Missing the profit target is permitted with honest testing. Finalists explain and change code in a 15-minute call.
- Everything below is a proposed engineering choice. No results have been measured.

## Data and custody

**Product** — Google Class A common stock, historical GOOG, Nasdaq US, USD. Long or cash. SELL closes shares. A negative signal while flat means STAY OUT. No short sales, leverage, dividends credited, interest, taxes or fractional shares. One position at a time.

Select this stock in advance for unadjusted daily bars with a documented source, a long pre-split window and portable redistribution. One known survivor creates selection bias. This older sample cannot establish current profitability. No switching tickers after seeing results.

- [Bokeh stocks documentation](https://docs.bokeh.org/en/latest/docs/reference/sampledata.html#stocks) identifies public-domain Quandl WIKI history, the historical ticker mapping and raw OHLCV. [Pinned loader](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/stocks.py) and [archive](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/_data/stocks.csv.gz). Use that revision's raw download. Keep attribution and access date.
- Inspected archive metadata, header and GOOG dates only. Compressed size 294,246 bytes, SHA-256 `5abadf99b2d394f920120a27de6f0df129859d71d4cfb0bf661bcc99446ab1fd`. The full archive passed through memory. No price analysis or return calculation was performed. Download again only in the approved preparation step.
- Keep Ticker = GOOG only. Read Date, Open, High, Low, Close, Volume. Discard Adj Close entirely. Treat dates as exchange session dates. [Google's 10-K](https://www.sec.gov/Archives/edgar/data/1288776/000128877615000008/goog2014123110-k.htm) describes no cash dividends through 2014 and the April 2014 split, outside this period. Flag a daily range (high − low) / close above 15% or an absolute close-to-close return above 20%. These are review prompts, not exclusion criteria. Record date, measure and source check for each flag. During development inspect only released bars. For later blocks generate flags automatically and examine them only after preserving the scheduled run. Keep valid extremes and disclose unresolved quality issues. A demonstrated source error invalidates the affected evidence and requires a documented correction.
- Expected date counts follow. Check independently against US equities trading sessions including special closures. Reject missing or duplicated sessions, unsorted dates, wrong symbol, nonfinite or nonpositive prices, nonpositive or nonintegral volume, low above open/close, high below open/close or low above high. Report the offending date and field. Never silently repair, interpolate or drop a bar.

| Input | Daily rows | Use |
|---|---:|---|
| 2005 | 252 | History only, no trades |
| 2006–2009 | 251 + 251 + 253 + 252 = 1,007 | Development, fixtures, demonstration and diagnostics |
| 2010 | 252 | One dress rehearsal, then freeze |
| 2011–2012 | 252 + 250 = 502 | One final experiment with 24 monthly observations |

Before each authorized extraction, record the stage, reason and attempt. Fetch the pinned compressed archive into memory, verify it, stream only the allowed rows to the output and discard the buffer. Keep no raw archive on disk. Never print excluded rows. First release history and dev only. Before requesting 2010, lock the strategy definitions, rules, computations, diagnostics and approved development inputs as specified in T6b. Once validation opens, no design or threshold changes are allowed. Correct only a documented implementation error against the locked specification with a failing synthetic regression and a labeled rerun. Require a completed development review receipt for validation and a verified freeze for final extraction. Refuse to overwrite a release. Check the project data directory for unreleased bars after each step. This is a procedural holdout. The history is public, models may know it and a local log cannot independently prove secrecy.

Every release includes its own CSV, expected dates from the checked calendar and immutable manifest with both file hashes, source digest, symbol, period, row count and extraction version. Preserve the [pinned provenance](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/stocks.py#L7-L20) in data/PROVENANCE.md with source terms and raw price basis. Publish the narrow data only after evaluation.

Load two independently checked inputs for each scored block. Pair history → dev, dev → validation and validation → final. Require adjacent exchange sessions at the boundary and 50 prior observations. Only the trailing 50 historical bars feed features. No history orders, decisions or marks. Reject mixed dates within either file.

Each scored block starts with $100,000 cash, zero positions, no pending order and its own high-water mark. Use the last 50 prior completed sessions only as feature history. First signal at the first in-block close. End flat at the final close. Never carry capital, orders or outcomes between blocks. Never join independent equity curves as if continuous. Use [chronological evaluation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) as the organizing principle. No random splits or parameter search.

## What each close can tell us

Use Decimal values from strings, precision 28, unrounded comparisons, display dollars to cents and percentages to two decimal places using half-even. A basis point is 0.01%. Each vote is −1, 0 or +1 with equal weight. Store the raw measure, threshold, vote and a plain-language reason. The most recent completed session is t. All windows count observed sessions. If fewer than 50 bars including t exist, return WARMUP and send no order.

| Vote | Exact measure | +1 / −1 / otherwise 0 | Reason to test and failure case |
|---|---|---|---|
| F1 Trend | Close divided by mean of last 50 closes including t, minus 1 | ≥ 1% / ≤ −1% | Favors a sustained upward level. Lags reversals. |
| F2 Momentum | C(t) / C(t−10) − 1, using 11 closes including today | ≥ 2% / ≤ −2% | Distinguishes recent movement from the longer level. May duplicate F1. |
| F3 Range stability | Mean of (high − low) / close for last 5 sessions divided by mean for preceding 20, with no overlap | ≤ 0.80 / ≥ 1.25. Zero denominator gives neutral with reason | Tests whether quieter conditions favor holding a long position. Calm declines can earn +1. A wide bullish breakout can earn −1 and cancel F4’s +1. |
| F4 Volume confirmation | Today's volume divided by mean volume of 20 prior sessions excluding today | If ratio ≥ 1.50, vote with sign of close minus previous close. Otherwise 0 | Confirm net daily direction on unusual volume. A rally from 94 to 95 after a previous close of 100 is still a negative day. One news event can mislead. |
| F5 Rejected gaps | Over last 10 sessions count downside gaps reclaimed by close minus upside gaps surrendered by close | Positive count difference / negative difference / tie 0 | Tests whether intraday trading repeatedly contradicted opening sentiment. Sparse events may add little. |

**Interpreting the votes.** F1 and F2 can both react to one price change. They are separate windows, not independent confirmations. F3 measures the range of price movement without its direction. Keep it additive so its influence is visible and testable. The assumption that calm conditions help a long position is unproven. F4 uses the previous close as the reference after the engineering review. F5 gives a narrow and a decisive count majority the same weight. Keep both event counts in the explanation.

**F5 design origin.** Two sessions can both finish flat relative to yesterday. One may have opened sharply lower and recovered. Codex proposed a vote to retain that information. Each day inspect its open against the preceding close. Count +1 if the open is at least 0.5% lower and the close reaches or exceeds that preceding close. Count −1 for an open at least 0.5% higher and a close at or below that preceding close. Otherwise count zero. Sum the ten events, then take the sign once. Prior close 100, open 99, close 100 contributes +1. Open 101, close 100 contributes −1. A tie across the window is neutral. Describe this as an AI-assisted project construction, with no claim of research novelty. Record the actual human decision in the AI log.

## From votes to an order

Sum five votes to get −5 through +5. Use two thresholds to reduce churn. Positive support of at least +2 opens a position. Once invested, +1 permits holding. A score of 0 or less exits. HALTED overrides all votes. Every scored session records state before and after, immutable decision, order reference and reason, even when no trade occurs.

| At the close | Result |
|---|---|
| Flat and score ≥ +2 | BUY next open if size ≥ 1 and execution conditions hold |
| Flat otherwise | STAY OUT with score shortfall or risk reason |
| Long and score ≤ 0 | SELL all next open |
| Long and score > 0 | HOLD existing shares, never add |
| Already exited today | No re-entry order today. Evaluate again at the following close |
| Halted or last session | No new orders. Apply required liquidation rules |

**Illustration only.** Votes +1, +1, −1, 0, +1 give +2. Removing F5 on this date leaves +1, so a flat trader would stay out. This local explanation differs from rerunning the full strategy without F5, which can also change earlier trades.

## Money, timing and risk

All numerical targets are fixed simulation assumptions chosen for interpretability. Assess them honestly. Use no actual account.

- Monthly goal +0.50% net on beginning monthly equity, purely a reporting target. No extra trading or reset to meet it.
- Deduct 10 basis points of gross fill value **per side** as one cost line comprising 5 bps assumed fees and 5 bps assumed slippage. No separate fill-price shift. These estimates are illustrative. Run 0 and 20 bps per side for sensitivity. Recompute sizing with each rate.
- Risk at most 0.50% of decision-close equity under a normal 4% stop fill, including both costs. Entry notional capped at 20% of equity. At the close set maximum accepted opening price P = 1.02 × close. Model a next-opening-auction limit order expiring immediately if open > P. Ignore intraday retracements for an expired order. Assume full fills within the limit. No partial fills or queue modeling.
- With cost fraction c and stop fraction s = 0.04, loss per share at the cap is P × [s + c × (2 − s)]. Quantity is the floor of the minimum of risk budget divided by this loss, 20% equity divided by P, and available cash divided by [P × (1 + c)]. Fix quantity **before** the next open. Zero means skip. Actual stop is 96% of actual entry price, unchanged until exit. Apply costs even to forced exits.
- **Overall maximum loss rule** — if closing equity falls 10% or more below its running peak, block new buys, latch HALTED for the remainder of the block and liquidate any remaining shares at the next open. Record first trigger, equity then, actual liquidation and worst realized overshoot. Include starting cash in peak. Per-trade and overall limits are intervention thresholds. Gaps and delayed exits can exceed them. [Investor.gov on stop execution](https://www.investor.gov/introduction-investing/investing-basics/glossary/stop-order).
- Cash changes by gross proceeds less cost on sales and by negative gross spend less cost on purchases. Equity equals cash plus remaining shares at close. Store exact intermediate values. No further rounding for sizing beyond flooring shares. Model prices as continuous, disclose lack of tick rounding.

**Effective position limit.** At entry, before integer rounding, the strategy risk budget permits at most 12.50%, 11.92% and 11.38% of equity at 0, 10 and 20 bps respectively. The 20% cap is a fallback. At 10 bps per side it would become the tighter constraint only for stop widths below about 2.3023%, holding the other settings fixed. These bounds concern order size relative to decision equity. Weight can rise after entry and the benchmark does not use these caps. Keep the 10% halt as a backstop. From a peak, 21 successive exact 0.5% losses leave 90.009% and 22 leave 89.559%. Gaps or reversals from unrealized gains can trigger it sooner. Report observed activations separately from synthetic tests. A trade breaches its budget only when negative net P&L in absolute dollars strictly exceeds the original order budget. Report the excess regardless of exit reason.

**Target context.** Keep the monthly goal as a fixed reporting hurdle. With $100,000 at the start of the month, a $500 gain from one unchanged $11,600 entry requires 4.31% net on that trade’s initial notional. At the theoretical 11.916% entry weight the corresponding figure is 4.196%. Neither number is a universal monthly requirement because timing, exposure, costs and the number of trades vary. After a closing halt, any position awaiting next-open liquidation still carries overnight risk.

### Resolve events in this order

Track FLAT or LONG separately from the latched halt flag. Never queue a buy at the penultimate close or allow a new position on the final session. Log END_OF_BLOCK for suppressed entries. A sale may still be queued. Primary reason priority is HALT, SIGNAL, STOP_GAP, STOP_INTRADAY, FINAL. Record simultaneous applicable secondary reasons at execution, never later hypothetical events. For an opening gap record STOP_GAP even when another reason wins.

1. At open execute a pending forced liquidation first, then a scheduled signal exit if still long. Otherwise an overnight open at or below the stop sells at that open. Record one sale and secondary conditions if multiple triggers coincide.
2. If flat with a valid prior buy, fill at the open only within the limit. An opening gap above it expires the order. A new decision may be made that evening. Never use the session high, low or close to size or accept an opening fill.
3. For any remaining or newly opened long, low at or below stop sells at stop. An opening gap through a pre-existing stop already exited in step 1. No take-profit order means no ambiguous stop-versus-target priority.
4. On the known final session, liquidate any remaining long at close as a predeclared closing-auction exit. Include costs before metrics. Do not manufacture a final signal fill.
5. Mark equity, update peak and latch any drawdown breach. Evaluate factors using information through this close and queue the permitted next-session action. Record separate signal, order, fill and exit dates. Reject duplicate trades, negative cash or a share count below zero.

## Evidence the report must produce

Run the same predeclared matrix per block. Keep identical dates, warm-up, timing, initial capital, risk and costs except for the named intervention.

- Base, five leave-one-out runs with only that vote forced to zero, and two cost variants. Preserve thresholds. Risk checks always remain. Show full minus omitted net return in percentage points, change in maximum drawdown magnitude and closed trade count, plus how often the vote was nonzero. Call these sensitivity tests. Count pivotal closes by replacing one vote with zero while holding base state, date, cash and other votes fixed and recomputing the action. Report this count alongside the full rerun’s exposure and return differences. F1 and F2 alone can trigger entry. F3 rewards calm even during declines. Count positive F1/F2 agreements and sessions with F3 = −1 and F4 = +1. A positive difference means the full strategy earned more in this block. Removing a negative vote can also enable a new trade. The score is a signed sum, so removal can change exposure in either direction. Report worse drawdown separately. An inactive vote or comparison with no trades on either side is uninformative. Show ties explicitly. Correlated votes and changed exposure prevent causal conclusions.
- Include cash at zero return and buy-and-hold GOOG with whole shares bought at the first eligible open after the first block close using affordable cash including cost, sold at final close with cost. Benchmark is fully invested subject to cash and exempt from strategy stops. Show exposure and explain unequal risk.
- Report marked-to-market net equity changes by month, year and block in dollars and percent. A trade held over month-end contributes unrealized gains or losses to that month. A separate closed-trade ledger groups realized P&L by exit. They agree over the entire flat-to-flat block, but can differ by month. First period starts at starting cash, later periods at previous period-end equity. Count every complete month including flat months. Show target dollars, actual, shortfall or excess, hit count and denominator. Exactly +0.50% is a hit. Persist an explicit hit flag from the unrounded return, even if a miss displays as 0.50%.
- Closed-trade net profit includes both costs. Win rate = strictly profitable trades divided by all closed trades. Break-even is a separate count and stays in the denominator. No trades means N/A. Maximum drawdown is the maximum of zero and 1 − equity / running peak over daily close marks including starting cash. Use INITIAL for the starting peak, otherwise the earliest peak before the earliest tied trough. If exact maximum drawdown is zero, both dates are N/A. A positive value rounded to zero retains dates. Report total costs, trade count, worst trade, risk breaches, time exposed as defined below, and final cash reconciliation.
- Show an actual loss, a no-trade and an entry with all five contributions when available. Select first chronological examples to avoid cherry-picking. If none exist, say so and use a separate labeled synthetic fixture for demonstration. Never mix fixture results into empirical tables.

### Compare capital use alongside returns

For each of the ten scenarios use the same scored dates and the previous close’s equity as the opening denominator, starting with initial cash. Persist shares carried into the open, shares immediately after opening fills, opening fill price and previous mark so that each result can be checked.

- Count a session once if shares were held immediately before or immediately after opening execution. Include an exit at the open, an entry stopped that day and a closing liquidation. An expired order while flat contributes zero. Time exposed equals that count divided by scored sessions.
- For an overnight holding, use prior-close position value divided by prior equity. For a new entry, use actual entry notional divided by prior equity. Otherwise use zero. Show mean capital weight for exposed sessions and across all sessions. These are session snapshots, not intraday time weights.
- Mean return per exposed session is the arithmetic mean of net daily portfolio returns (closing equity / prior equity − 1) over the exposed dates. With no exposure, time and overall mean weight are zero, conditional weight and return are N/A. Compare these columns in scenarios.csv and HTML. This does not measure risk-adjusted alpha.
- Alongside full buy-and-hold show a fixed starting allocation illustration. Multiply its net block return by the predeclared base risk fraction divided by the base stop-loss fraction including costs (0.005 / 0.04196). The rest is zero-interest cash. This proportionally scales the already costed benchmark, with no second fee or rebalancing. Label it an illustrative 11.92% starting allocation. It neither copies realized exposure nor simulates another whole-share account. Keep ten actual scenarios.

### Inspect each vote after simulation

Compute a descriptive table from completed base decisions and in-block raw bars only. Use every scored close with a valid vote, including flat or halted days, independently of subsequent execution. For each factor, group by −1, 0 and +1. At horizons h of 1 and 5 sessions, measure the stock’s gross return from open(t+1) to open(t+1+h) as the latter divided by the former minus one. Include only pairs wholly inside the scored block. No cross-boundary prices, interpolation, fees or substitutions. Record sample count and arithmetic mean for each group and horizon, including zero counts with N/A means.

Keep all 15 rows with two horizons in metrics.json and an expandable report table. These are historical associations. Five-session windows overlap, observations can be sparse, and correlated votes can describe the same move. Display those warnings with counts. Never use these returns to choose parameters or feed them into decisions. Compute them after the entire run with a separate reporting calculation.
