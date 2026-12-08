"""The nightly stock screen: lists every US and Oslo stock over $2B, runs each through the price test, and runs the
health checks and F-score on those that pass. Writes results.csv, a dated copy and summary.json into a folder, and
hitrate.json: how each pick in screener/picks.csv has done against its own sector fund.

GitHub runs this every weekday morning (.github/workflows/screener-nightly.yml) and saves the files to the
`screener-data` branch. It only connects the other files: data.py fetches, engine.py and valuation.py test, export.py
writes (docs/decisions.md, 7 Dec 2026). Run it by hand with:  python run_screen.py --out screen-output --limit 40
"""

import argparse
import datetime
import json
import os
import zoneinfo

import assumptions
import data
import engine
import export

# Yahoo is asked for prices 250 shares at a time, like its screener pages.
PRICE_BATCH = 250
CHICAGO = zoneinfo.ZoneInfo("America/Chicago")      # every time shown to Haavard is Chicago time (project rule)


def sample(universe, limit):
    """Take an even spread of limit stocks from the list (every n-th one), so a short test run still covers several
    sectors and both markets."""
    if not limit or limit >= len(universe):
        return universe
    step = len(universe) / limit
    return [universe[int(i * step)] for i in range(limit)]


def score_picks():
    """Score every pick in screener/picks.csv against its fund, with Yahoo's closes since the earliest pick."""
    picks = data.read_picks()
    tickers = sorted({pick["ticker"] for pick in picks} | {pick["benchmark"] for pick in picks})
    start = min(pick["price_date"] for pick in picks)
    return engine.score_picks(picks, data.dated_closes_since(tickers, start))


def run(out_folder, limit=None):
    """Fetch, screen and write the files. Returns the summary, which is also printed."""
    started = datetime.datetime.now(datetime.timezone.utc)
    rate = data.fetch_norges_bank_usd_nok()
    universe = sample(data.screen_universe(rate["nok_per_usd"], assumptions.SCREEN_MIN_MARKET_CAP_USD_MILLIONS,
                                           assumptions.SCREEN_US_EXCHANGES, list(assumptions.SCREEN_SECTOR_FUNDS)), limit)
    tickers = [stock["ticker"] for stock in universe]
    tickers += list(assumptions.SCREEN_SECTOR_FUNDS.values()) + [assumptions.SCREEN_OSLO_BENCHMARK]
    closes = {}
    for start in range(0, len(tickers), PRICE_BATCH):
        closes.update(data.closes_by_ticker(tickers[start:start + PRICE_BATCH]))
    rows = engine.screen_market(universe, closes, data.screen_statements, rate["nok_per_usd"])
    hit_rate = score_picks()

    chicago = started.astimezone(CHICAGO)
    summary = {
        "run_at_utc": started.isoformat(timespec="seconds"),
        "run_at_chicago": chicago.strftime("%Y-%m-%d %H:%M %Z"),
        "screened": len(universe),
        "price_passed": len(rows),
        "quality_passed": sum(row["quality"] == "passed" for row in rows),
        "nok_per_usd": rate["nok_per_usd"],
        "rate_date": rate["date"],
        "rate_source": "Norges Bank",
        "limit": limit,
    }
    os.makedirs(os.path.join(out_folder, "history"), exist_ok=True)
    text = export.screen_results_csv(rows)
    for name in ("results.csv", os.path.join("history", f"results-{chicago:%Y-%m-%d}.csv")):
        with open(os.path.join(out_folder, name), "w", encoding="utf-8") as file:
            file.write(text)
    with open(os.path.join(out_folder, "summary.json"), "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    with open(os.path.join(out_folder, "hitrate.json"), "w", encoding="utf-8") as file:
        json.dump(dict(hit_rate, scored_at_chicago=summary["run_at_chicago"]), file, indent=2)
    print(json.dumps(hit_rate["hit_rate"], indent=2))
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the stock screen and write the results files.")
    parser.add_argument("--out", default="screen-output", help="folder to write the files into")
    parser.add_argument("--limit", type=int, default=None, help="screen only this many stocks (a quick test run)")
    arguments = parser.parse_args()
    run(arguments.out, arguments.limit)
