# Historical GOOG · Nasdaq · USD

Retrieved 2026-12-28 UTC from the [pinned Bokeh sample archive](https://raw.githubusercontent.com/bokeh/bokeh_sampledata/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/_data/stocks.csv.gz).
The [loader](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/stocks.py#L7-L20) and [Bokeh documentation](https://docs.bokeh.org/en/latest/docs/reference/sampledata.html#stocks) identify the public-domain Quandl WIKI history.
Only raw daily Open, High, Low, Close and Volume for GOOG are retained. Adjusted Close is excluded.
Source SHA-256 `5abadf99b2d394f920120a27de6f0df129859d71d4cfb0bf661bcc99446ab1fd`. Each manifest binds the raw-price CSV and expected session list.

pandas_market_calendars 5.7.3 maps NASDAQ to its NYSE US equities calendar. Both slices passed exact ordered date comparison.
The calendar excludes [January 2, 2007](https://www.nasdaqtrader.com/content/newsalerts/2006/upcnotices/068-06.pdf), a Nasdaq closure.

## Data review

Flags cover ranges above 15% and absolute close changes above 20%, including the history to development boundary.
Each flagged bar below matches the verified archive after numeric round trip. This checks extraction accuracy only. Source errors remain possible.

- 2006-02-28 · range · 16.27874910374496718327725994% · source match, retained
