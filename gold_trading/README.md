# Gold trading test

**Question:** if you had traded our gold calls with real money since November 2013, paying real trading costs, what would have happened?

**Answer (13 Dec 2026):** only one kind of call passed: **gold calls marked Moderate or High**. Trading just those turned $100,000 into about $138,000, with a worst fall of 10%, and it beat 96% of 300 look-alike versions in the luck test (rerun 15 Dec 2026 after the full refresh added your karaka rule K-B1 to the labels; the first run on 13 Dec gave $143,000 and 100%). It is promising, not proven, so **paper-trade it through 2027** before using real money. Everything else was no better than luck, or worked only before 2020. The full table is in the 2026 calendar, section **Gold trading test**.

## What it does, step by step

1. **Our calls** (`export_signals.py`, run with FinAstro's Python). For every COMEX session from 20 Nov 2013 it writes one row with four calls (+1 buy, −1 sell, 0 stay out):
   - the calendar's gold label, walk-forward version;
   - gold model v1;
   - your karaka rules as one net call.

   It also writes the COMEX gold prices.
2. **The trading engine** (`run_test.py`, run in the engine's own environment). Aurum (github.com/zero-was-here/tradingbot, MIT licence) trades $100,000 on those calls:
   - it buys at the session's open on a bullish call, sells short on a bearish one, and stays out otherwise;
   - it pays the spread, slippage and commission;
   - it sizes each position so the account would swing about 10% a year, and cuts back after a 10% fall.
3. **The luck test.** Each strategy's calls are slid along the calendar 300 times. This keeps the same number of buys, sells and days out, and the same trading costs; only the link to the real sky dates is broken. A real edge must beat 95% of these look-alikes, and must make money in both 2013–2019 and 2020–2026.

## Use it day to day

```bash
python gold_trading/next_calls.py --account 100000
```

It prints today's call (BUY, SELL or no trade), the position size in ounces and the next Moderate or High windows. All run commands are in `HELP.md` at the top of the repository.

## Rerun it after a full refresh

`tools/refresh_all.py` can change the gold labels (for example when a rule is added), and this test does not run inside it. Rerun the three commands below after each full refresh.

## Run it

```bash
bash gold_trading/setup.sh
```

```bash
python gold_trading/export_signals.py
```

```bash
build/gold_trading/venv/bin/python gold_trading/run_test.py
```

```bash
python tools/calendar_2026.py && python tools/publish_reports.py
```

- `setup.sh` runs once. It installs the engine at the fixed commit in `AURUM_COMMIT`, in `build/gold_trading/venv` (git-ignored). FinAstro's own Python is not touched.
- `export_signals.py` takes about 10 seconds; `run_test.py` takes about 5 minutes.
- The last command shows the results in the calendar.

## Rules kept

- This is a separate tool. It reads FinAstro's price and call files; FinAstro's rules and calendars do not depend on it, and `tools/refresh_all.py` does not run it.
- No engine code is copied into this repository. To change the engine version, edit `AURUM_COMMIT` and run `setup.sh` again.
- Prices are COMEX gold futures (GC=F, daily). Their price already includes the cost of carry, so no extra financing is charged.
- Aurum's live trading, MetaTrader 5 link and LLM desk are not used.
