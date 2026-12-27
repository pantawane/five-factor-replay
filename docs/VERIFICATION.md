# Acceptance tests and judging evidence

All numbers here are **synthetic expectations**. No implementation or empirical result exists at planning time. [Rules](SPEC.md) govern the calculations. Use deliberately small fixtures whose expected values are computed separately from the implementation.

## Hand-check before trusting a chart

Start flat with $100,000. Signal close $100, score +2, 10 bps per side. Cap $102. Budget $500. Normal loss at cap $4.27992 per share. Risk permits 116 shares, exposure 196 and cash 979. Choose 116. At opening price $100, cost is $11.60 and available cash is $88,388.40. Verify each independent exit below.

| Next event | Expected result |
|---|---|
| Open $102.01 instead of $100, later low $99 | Expire. Zero shares, zero fees, log limit exceeded |
| Open exactly $102 | Fill 116. Stop $97.92. Planned loss $496.47072 |
| Entry $100, low touches $96 that day | Sell 116 at $96. Exit cost $11.136. Loss $486.736. End $99,513.264 |
| Entry $100, prior low above $96, next open $90 | Sell at $90. Loss $1,182.04. Flag $682.04 above budget, no second sale |
| Entry $100, later ordinary exit $110 | Gain $1,135.64. Total costs $24.36. End $101,135.64 |
| All capital controls allow zero whole shares | Log skipped order. No cost, no position, no win |

Use exact Decimal comparisons before display rounding. Keep these checks in automated tests so a visually plausible chart cannot conceal accounting errors.

## Test catalogue

| ID · owner file under tests/ | Exercise | Required observation |
|---|---|---|
| D1 · test_data.py | Wrong hash, duplicate, missing exchange date, unexpected date, reversed row, wrong symbol, zero/NaN, impossible OHLC, missing volume | Refuse input before simulation, identify problem, no partial report |
| D2 · test_data.py | Include misleading adjusted close, extra ticker and out-of-block rows in archive | Extract only declared raw series and allowed dates. Simulation loader rejects mixed files. Verify manifest counts and digest |
| D3 · test_data.py | Ask development mode for final data or supply a file spanning cutoff | Fail closed. Check with a file access spy that ordinary tests never open final inputs |
| D5 · test_data.py | Daily range exactly 15% and above, absolute close return exactly 20% and above | Flag only strictly larger moves, preserve row values and dates, never flag an unreleased block |
| FT1 · test_factors.py | 49 versus 50 observations. Trend exactly ±1%, momentum exactly ±2%, just inside both, change only C(t−10) while C(t−9) stays fixed | Warm-up then eligible. Exact boundaries directional, inside neutral |
| FT2 · test_factors.py | Recent range ratios 0.80, 1, 1.25 and zero prior range. Volume ratio 1.50 with positive, unchanged and negative close-to-close returns | +1, 0, −1, neutral with warning. Volume +1, 0, −1. Previous close 100, open 94, close 95 on double volume gives −1. Verify exclusion of today's volume from its denominator |
| FT3 · test_factors.py | Prior 100, openings 99.50 and 100.50, closes 100. Inside threshold, unfilled gap, equal opposite counts, event aging out | +1 and −1 events at boundaries. Other cases neutral. Count slides exactly one session |
| FT4 · test_factors.py | Replace every bar after day t with extreme but valid data | Votes and policy decisions through t unchanged for identical states |
| D4 · test_data.py | Pair history/dev, dev/validation and validation/final using synthetic slices with checked sessions | First eligible close has five votes. No marks or orders from history. Reject stale hashes, boundary gaps and insufficient prior bars |
| S1 · test_policy.py | Every combination of five ternary votes across flat and long states | 243 vectors per state. Correct threshold, no averaging, no short and no duplicate buy. Include halted and just-sold overrides |
| R1 · test_risk.py | Hand calculation above, zero affordable shares, exact price cap, zero costs, doubled costs, invalid settings | All three caps hold independently with synthetic configurable inputs. Reject incoherent rules. Fixed order size never depends on next open |
| R2 · test_risk.py | Peak $100,000 then $90,001 / $90,000 / $89,999. Trigger while long, then gap and later rebound | First stays active, other two halt. Exit once next open even on rebound. No further buys. Report overshoot. Reset only for independent block |
| E1 · test_engine.py | Friday close to next valid session after holiday, opening gap, intraday touch, same-day stop, scheduled exit plus gap, final-day stop or liquidation | Exact dates and priority from spec, one fill per exit, both costs, no entry after end |
| E2 · test_engine.py | Orders across month end, HALTED plus pending exit, open long on penultimate day, independent restart | Mark open P&L each close, charge only at actual fills. Final cash equals starting cash plus net closed P&L. No state leaks |
| E3 · test_engine.py | Change tomorrow’s opening and all later bars with a fixed horizon | Orders queued through today including quantity are identical. A changed opening can alter execution only |
| E4 · test_engine.py | Penultimate buy signal, simultaneous halt/signal/gap, zero quantity, expired cap and losses equal to or above budget | No final entry. One HALT sale, secondary triggers captured. SKIPPED and EXPIRED rows each link to the original decision. Only strictly excessive losses breach |
| M1 · test_metrics.py | Equity 100, 120, 90, 108. Trades +5, 0, −1. No trades. Monthly 100 to 100.50 then unchanged | Drawdown 25% from 120 to 90. 1/3 win rate or N/A. One hit in two months. Separately 0.499996% is a miss even if rounded to 0.50%. Period profits telescope |
| M2 · test_metrics.py | Compound +10% then −10%, cross-year trade, halted months, exact fee totals | −1% compounded. Zero-activity months retained. Costs counted once. Month and year dollars sum to block profit |
| M3 · test_metrics.py | Zero costs. Start $1,000. Four sessions, flat, one share bought at $100 and marked at $100, sold at next open for $110, then flat. Separately test same-day stop and zero trades | Exposure 2/4, 10% mean exposed weight, 5% across all dates, 0.5% mean exposed portfolio return. Same-day stop counts once. Empty conditional means N/A. With a hypothetical net benchmark return of 10%, default fixed-allocation return is about 1.1916% |
| M4 · test_metrics.py | Seven scored dates with opens 90, 100, 102, 103, 104, 105, 110. Put the first close alone in the +1 bucket for a controlled vote. Supply a large price outside the block in an adjacent fixture | First +1 row gives 2% over one session and 10% over five. Counts across buckets per factor sum to 5 and 1. Empty buckets N/A. No external price used. Future changes can alter diagnostics but never earlier orders |
| M5 · test_metrics.py | Initial equity 100 then 120, 120, 90, 90, 108. Separately test initial 100 then 95, and non-decreasing equity. A zero-cost share bought at 100, marked at month-end at 110 and sold next month at 105 | 25% drawdown, first 120 to first 90. Initial loss has peak INITIAL. Zero drawdown has no dates. Monthly marked changes +10 and −5 versus realized 0 and +5 |
| X1 · test_experiments.py | Neutralize each vote separately. Use inactive vote and pivotal vote fixtures. Exercise benchmark with cash remainder | Only named vote changes on same histories. Inactive variant identical. Pivotal +2 becomes +1, one changed action if flat and zero if long. Two benchmark costs. Ten labeled scenarios per block |
| X2 · test_experiments.py | Mutate one parameter or input after freeze, request final twice, replay a published run | Reject mismatch and duplicate initial evaluation. Explicit reproduction in a separate output preserves original evidence |
| X3 · test_experiments.py | Run temporary synthetic blocks through dev approval, validation receipt, freeze and final. Crash after access, rename completed output, alter README, then independently edit a rule, order or HTML cell | Missing receipt refuses access. No partial publication. Attempt survives a missing directory. README allowed. Every governed or output edit fails with filename |
| X4 · test_experiments.py | Change a threshold before validation extraction and after validation. Try an undocumented logic change, then a proven implementation defect with a failing synthetic test | Reject drift before reading the next block. Accept only documented implementation corrections, preserving the original records, approved specification and rule hash |
| H1 · test_report.py | Loss, no trades, no target hits, escaped text, long reason, zero drawdown, missing mandatory artifact | Accessible labels, correct units, N/A instead of invented values. All 15 vote rows, both counts per row and exposure columns match stored metrics. No script injection or network reference. Fail visibly if evidence missing |
| A1 · test_cli.py | Run dev CLI via subprocess in a temporary project copy with synthetic history, dev, sessions and matching manifests in a path with spaces, network unavailable. Repeat with same input and corrupt input | Exit zero twice, identical canonical CSV/JSON bytes and expected hand totals. Invalid input exits nonzero with useful error and no successful report |
| A2 · test_browser.py | Open local HTML, expand first trade by keyboard, inspect reasons and exports at 1366×768 and 390×844, print preview | All five votes and fill date visible. Verify heading order, table headers and text contrast. EXPIRED order ID matches CSV. Links resolve. No external requests or console errors. No clipped text or color-only state. Tables may scroll locally |

### Integration and release checks

- [ ] Run the non-browser catalogue through A1 before unlocking validation. Exercise A2 in Chrome against the fixture and development report. Save failure screenshots without account data. If Playwright setup fails use the same recorded manual Chrome steps and disclose the missing automation.
- [ ] Independently recompute a winning or losing trade from fills and the largest drawdown from daily equity. Compare to report. Verify every buy is preceded by an eligible decision, every exit links to its entry and no order uses a future close.
- [ ] Test the real development data offline. Ensure every factor has an activity count, explanatory text and a comparison even when its contribution is zero. Flag weak sample sizes. No minimum profit or trade count to pass.
- [ ] Before final access, freeze the input policy and ten scenarios. Once released, preserve the first result even if disappointing. On a real defect log original result, diagnosis, failing test, fix and labeled rerun. A corrected rerun is no longer blind.
- [ ] In a fresh checkout follow only README with Python 3.12. Reproduce saved final results separately and compare hashes of canonical ledgers, configuration and metrics. Exclude timestamps and machine paths from these artifacts. Open the saved report offline. Verify all links and final commit visibility as the intended judge.
- [ ] Review the single-page PDF at normal zoom, replay the short demo from start to end, and prove a development-only rule change can be explained and reversed. No changes to the submitted evidence.

## Internal planning scorecard

These are the organizer’s maximum weights. Evidence must be produced and checked before any delivery score can be assigned.

| Judging area | Maximum points | Proof required before claiming delivery |
|---|---:|---|
| Decision system and factors | 25 | FT1–FT4, S1, X1. Five rationales, custom gap example, decision ledger and all five removal comparisons |
| Backtest quality | 25 | D1–D5, E1–E4, M1–M5, X1–X4. Dated split, frozen run, cost sensitivity, benchmark, monthly and yearly results, drawdown and target table |
| Code quality | 20 | A1, review of named modules, passing lint and formatting, clean setup and reproducible artifacts, live-change rehearsal |
| Risk management | 15 | R1–R2, E1–E2. Sizing worksheet, risk events, gap overshoots, total halt, target misses and exact net ledger |
| Demo, explanation and AI log | 15 | H1, A2, playable recording, legible one-page design and actual AI corrections, finalist drill |
| **Available points** | **100** | **No tests executed. Recruiter score unknown.** |

### Self-review findings resolved in the plan

1. Using the observed opening price to choose quantity would give the order information it did not yet have. Size against a cap the night before and test opening expiry.
2. A stop alone cannot promise a cash loss ceiling. Fill gaps at open and report breaches. Count every halted month.
3. A useful-looking vote can duplicate another. Keep weights fixed and show both the local decision difference and full path comparison.
4. A website with a separate calculation engine could disagree with the report. Render everything from one ledger and test offline.
5. Locked submission fields can hide a repository or demo requirement. Check them after selection and verify access before declaring delivery. Advance on evidence and finish early.
6. Restricting the final test to a single year would leave room for doubt about two years of testing. Reserve two complete years for final evaluation alone.
