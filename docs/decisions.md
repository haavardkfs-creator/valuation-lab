# Decisions

One dated paragraph per decision, and the reason.

## 2026-09-15 — Project skeleton and rules

Set up the Phase 0 skeleton before any valuation or app code: README, CLAUDE.md, docs
folder, `.streamlit/config.toml`, `.github` templates and workflow, and `.claude`
commands. Reason: the project needs a working structure, phase plan, and guard rails in
place before real code starts, so every later pull request has somewhere to record status
and decisions instead of living only in chat. Python 3.12, a light theme, and
`streamlit`/`pytest` pinned to their current versions were decided by Haavard ahead of
this session.

## 2026-09-15 — pytest exit code 5 treated as a pass

`pytest` exits with code 5 when it finds no test files at all, which would make the
GitHub Actions workflow show red before any tests exist. Reason: Phase 0 has no code to
test yet — `test_valuation.py` doesn't arrive until Phase 2 — so the workflow explicitly
treats exit code 5 as success, with a comment in `tests.yml` marking it as a temporary
workaround. Remove this workaround once Phase 2 adds real tests.

## 2026-11-04 — Phase 2: shape of valuation.py and where the base case lives

`valuation.py` is a set of small functions, one per formula line in `docs/model.md`, plus
`run_full_dcf`, which calls them in order and returns every intermediate number in a
dictionary. Two small helpers were added beyond the agreed list: `discount_factor`, shared
by both present-value functions, and `peer_median`, which uses Python's built-in
`statistics` module (no new dependency). Reason: small functions can each be checked
against one Excel cell, and the app can later call only `run_full_dcf`. No number is
hard-coded in `valuation.py`; the base case inputs live in a labelled block at the top of
`test_valuation.py`, each with a comment naming its Excel cell and source, so no new files
were needed. The cost of debt in that block is the exact Excel value (4.1642276…%), not the
rounded 4.16%, so the tests match the workbook to many decimal places.

## 2026-11-04 — pytest exit code 5 workaround removed

`test_valuation.py` now exists, so `tests.yml` runs plain `pytest` again. Reason: with real
tests present, a run that finds no tests would mean something is broken and should show
red, not pass quietly. This closes the 2026-09-15 workaround above.

## 2026-11-05 — Phase 3: data.py starts with a frozen snapshot, and test_data.py is added

`data.py` holds a written list of the figures every data source must supply
(`PACKAGE_FIELDS`), one first source (`snapshot_source`, Adobe's numbers exactly as typed
into the Excel model, frozen on 4 Nov 2026), a registry of sources (`SOURCES`), and
`get_company_data`, which fetches from the chosen source and checks the package is
complete. Reason for a snapshot first, not a live feed: a live source needs a new
dependency and its numbers would move, so they would stop matching the $305.60 Excel
answer and no test could pin them. A live source comes later as its own pull request and
plugs into `SOURCES` without changing `valuation.py`. The package holds facts only; growth,
margins, tax rate, D&A %, capex %, working capital % and terminal growth are judgments and
stay out (they become the sliders in Phase 5). Because `data.py` must not calculate, debt
(6,210) and cash and investments (6,595) are stored as finished totals with a comment
showing the sum. Tests for `data.py` go in a new file, `test_data.py`, which is not in
CLAUDE.md's folder table: one test file per module keeps each easy to find. It imports the
base case assumptions from `test_valuation.py` so they stay in one named place.

## 2026-11-05 — The forecast assumptions get their own file, assumptions.py

The seven forecast assumptions (revenue growth, operating margins, tax rate, D&A %, capex %,
working capital % and terminal growth) move out of `test_valuation.py` into a new file,
`assumptions.py`, one named constant each, with the Excel cell it came from. A matching
`test_assumptions.py` checks each value against Excel and runs them through `valuation.py`
to confirm the $305.60 answer. Neither file is in CLAUDE.md's folder table. Reason: the app
needs these numbers in one named place, and they fit nowhere else: they are judgments, so
not `data.py` (facts only), and they are numbers, so not `valuation.py` (maths only). Only
the single base case is held; slider ranges and scenarios wait for Phase 5. The base case
block in `test_valuation.py` stays as it is, on purpose: those tests keep their own copy of
the Excel values so they fail if `assumptions.py` ever drifts.

## 2026-11-05 — run_multiples added to valuation.py before the app is built

The Phase 4 app will show the multiples as well as the DCF. The multiples steps (three peer
medians, three prices, the middle price and the gap to the DCF) were only chained together
inside tests, so `app.py` would have had to repeat that chaining, which breaks guard rail 5
(the app draws, it does not compute). `valuation.py` now has `run_multiples`, which does
the chaining and returns every number in a dictionary, the same way `run_full_dcf` does for
the DCF. Reason: the app calls one function per part of the valuation and only draws what
comes back. It is its own pull request ahead of the app, one idea per pull request. No new
files: the tests went into `test_valuation.py`, which already holds the base case.

## 2026-11-05 — Phase 4: the first app shows Adobe's DCF and multiples, nothing else

`app.py` fetches Adobe's figures with `data.get_company_data`, takes the assumptions from
`assumptions.py`, calls `run_full_dcf` and `run_multiples`, and shows the results as number
tiles under two headings, with the "learning project, not investment advice" footer
(guard rail 13). Its only own functions are two display formatters (`dollars`, `percent`),
`run_valuation` (which calls `valuation.py` in the right order and does no maths) and three
drawing functions. Left out on purpose and left for Phase 5: sliders, charts, the
sensitivity heatmap, explanation panels, and a ticker box. The company is a named constant
(`TICKER = "ADBE"`) because the snapshot only holds Adobe. No test file for `app.py` was
added: the numbers it shows come from functions that are already tested against Excel, and
a page test would be a new file outside CLAUDE.md's folder table. Deployment to Streamlit
Community Cloud is done by Haavard after this is merged.

## 2026-11-05 — The Phase 5 heatmap uses the exact WACC, not the rounded 10.93%

The Excel sensitivity table (valuation sheet, rows 34–38) builds its middle row from a
rounded WACC of 10.93%, so its centre cell shows $305.48, while the model's own answer is
$305.60 (WACC 10.9266%). The Phase 5 heatmap will be centred on the exact WACC, so its
centre cell equals the headline price. Reason: two different numbers for the same base case
on one page would be confusing, and the rounding in the workbook was a typing shortcut, not
a modelling choice. The cost: the heatmap's middle row will differ from the workbook's table
by a few tenths of a dollar, and a test for it cannot copy that row from Excel directly. No
code was changed by this decision; it only settles the question for Phase 5.

## 2026-11-05 — Phase 5 sliders move all five years together: shift_rates in valuation.py

Growth and operating margin are lists of five yearly numbers, so a slider per year would mean
ten sliders. Instead one slider each will shift every year by the same number of percentage
points (for example +1.0 point turns 9% growth into 10%), and a shift of 0 gives the base
case, so the page still opens at $305.60. Terminal growth is a single number and gets an
ordinary slider. The adding is done by a new function, `shift_rates` in `valuation.py`,
because it is maths and `app.py` does not compute (guard rail 5). It is its own pull
request ahead of the sliders. Its tests are worked out by hand, not copied from an Excel
cell, because the Excel model has no shift; the one Excel-linked test shows that a shift of
0 still gives $305.60. No new files.

## 2026-11-05 — Phase 5: three sliders in the sidebar, ranges in assumptions.py

`app.py` gets three sidebar sliders: a growth shift and a margin shift (each moves every
forecast year by the same amount, -5 to +5 percentage points in steps of 0.5) and terminal
growth (0% to 4% in steps of 0.25). All three start at the base case, so the page still
opens at $305.60. The ranges are named constants in `assumptions.py` with a comment
(guard rail 6), checked by four new tests in `test_assumptions.py`, including one that runs
the DCF at all eight extreme corners to prove it always returns a positive price. Terminal
growth stops at 4% because the Gordon growth formula needs it to stay well below the WACC
(10.93%) and long-run growth above the economy's is not realistic. The sliders hold plain
decimals and Streamlit's own `"percent"` display format shows them as percentages, so
`app.py` does no ×100 maths. The ranges are my proposal; they are Haavard's to change.
The multiples do not move with the sliders, on purpose: they come from peers' multiples and
Adobe's reported figures, not from the forecast. No new files. Not yet built: a WACC slider
(needs an override in `valuation.py`), the heatmap, the charts and the explanation panels.

## 2026-11-05 — run_full_dcf can take a WACC of its own

`run_full_dcf` gets one optional input, `wacc_override`. Left out, nothing changes: WACC is
worked out from the cost of equity and cost of debt as before, and the base case is still
$305.60. When given, that rate is used as the discount rate instead, and the returned
`"wacc"` is the rate actually used. Reason: the Phase 5 heatmap needs the price at other
WACCs, and a later WACC slider needs the same thing, and a WACC that is only ever calculated
cannot be moved. The change is one `if` and no new function. It is checked against all 25
cells of the workbook's sensitivity table (valuation D34:H38), which uses the rounded WACCs
9.93% to 11.93%; that is only to prove the override matches Excel. The heatmap itself will
still be centred on the exact WACC (see the decision above). No new files.

## 2026-11-05 — Phase 5: the sensitivity heatmap, and pandas becomes a listed dependency

`valuation.py` gets `sensitivity_table`, which runs the DCF at every pairing of a WACC and a
terminal growth rate and returns the grid of prices; `app.py` draws it as a 5x5 table under
the DCF, WACC down the side (the model's exact WACC plus or minus 0.5 and 1 point) and
terminal growth along the top (1.5% to 3.5%), so the middle cell is the headline $305.60.
Each cell is tinted against the market price: white at it, greener above, redder below, so
the table says something at a glance. The growth and margin sliders move the whole table;
the terminal growth slider does not, because terminal growth is one of the table's axes.
Checked against the whole workbook table by giving it the workbook's rounded WACC.
`pandas==3.1.1` is added to `requirements.txt`: Streamlit already installs it, and the
styled table needs it, so this only lists and pins what was already there (guard rail 7,
agreed with Haavard). `matplotlib` is not needed because the colours are picked by a small
function in `app.py`. The table's pandas styling cannot draw a cell outline, so the base case
is shown in bold. Done as one pull request, not two, because the function and the table are
one idea and Haavard was short on time. No new files.

## 2026-11-05 — Phase 5: a WACC slider behind a "Set the WACC myself" box

The sidebar gets a fourth control: a tick box, "Set the WACC myself", and, only when it is
ticked, a WACC slider (6% to 14% in steps of 0.25%, starting at 11%) that is passed to
`run_full_dcf` as `wacc_override`. Unticked, the model uses its own exact WACC, so the page
still opens at $305.60 and the user can always get back to the exact base case, which a
slider alone could not do (its steps never land on 10.9266%). When the slider is in use the
WACC tile is labelled "WACC (your setting)". The heatmap stays centred on the model's own
WACC whether or not the slider is used, so it always shows the same base case; only the
headline moves. The slider's bottom is 6% so it always stays above the 4% top of the terminal
growth slider. Ranges are named constants in `assumptions.py` with tests. No new files and
no change to `valuation.py`: this reuses `wacc_override` from the earlier pull request.

## 2026-11-05 — Phase 5: two charts under the headline, using Streamlit's own bar chart

A "Behind the number" section sits between the DCF tiles and the heatmap. The left chart
shows revenue and free cash flow for FY2026-30 as paired bars, and moves with the growth and
margin sliders. The right chart shows the two parts of enterprise value, the five forecast
years and the terminal value, with a caption giving the dollar amounts. It uses Streamlit's
built-in `st.bar_chart` (with the `pandas` already pinned), so there is no new dependency, and
`valuation.py` does not change: every number was already returned by `run_full_dcf`. The year
labels are a named constant, `FORECAST_YEAR_LABELS`, in `assumptions.py` with a test, so
`app.py` does no year arithmetic. Two things found while checking in a real browser: the
dollar signs in the caption must be escaped (`\$`), because Streamlit reads text between two
dollar signs as a maths formula; and the charts zoom if the mouse wheel is turned over
them, which is a Streamlit feature, not a bug. No new files.

## 2026-11-05 — Phase 5: plain-language boxes from the glossary, and test_explanations.py is added

`explanations.py` (already in CLAUDE.md's folder table for Phase 5+) holds twelve terms, each
copied word for word from Haavard's `docs/glossary.md`: its name, and its explanation. A
closed "What do these terms mean?" box under each of the four sections (DCF, Behind the
number, Sensitivity, Peer multiples) lists the terms that section uses, drawn by
`draw_explanations` in `app.py`. Only the glossary's definition sentences are used, not its
"in this model..." sentences, because those quote base-case numbers ($305.60, about 70%)
that the sliders change, and a panel that says $305.60 beside a price of $318 would mislead.
The glossary stays the source and stays Haavard's: Claude did not write or edit it. Tests for
this go in a new file, `test_explanations.py`, which is not in the folder table (one test
file per module, as before). It checks that every text is word for word in the glossary (so
the panels cannot drift from his wording), that no text contains a digit, `$` or `%`, and
that every term is used. Still to come as a follow-up pull request, once Haavard has written
the glossary entries: Upside vs market, Revenue growth, Operating margin, Peer median and
DCF vs multiples.

## 2026-11-05 — Five more terms added to the boxes: Phase 5 is complete

The five glossary entries Haavard wrote (Upside vs market, Revenue growth, Operating margin,
Peer median, DCF vs multiples) are added to `explanations.py`, word for word, bringing it to
seventeen terms. Claude checked them for accuracy first: two were sent back, because the first
version of Upside vs market described a stock's return against the stock market (it is the
DCF price against the stock's own market price), and DCF vs multiples named the two methods
without saying what the percentage means. Both were rewritten by Haavard. Placement:
Upside vs market in the DCF box; Revenue growth and Operating margin in the "Behind the
number" box, next to the forecast chart they drive; Peer median and DCF vs multiples in the
multiples box. `test_explanations.py` already checks each text against the glossary, so it
covered the new ones with no change. With this, every part of Phase 5 in CLAUDE.md is built:
sliders, sensitivity heatmap, charts, and a plain-language panel under every metric.

## 2026-11-06 — Phase 6: the README says what the app does today, and the live link goes in

The README is rewritten. It had still described Phase 0 ("No valuation or app code exists
yet") and promised "type a stock ticker or search for a company", which the app cannot do:
it values Adobe only, from a frozen snapshot. The new README says that plainly, gives the live
link (https://valuation-l3b.streamlit.app), lists what the page does, gives the steps to run
it locally on Python 3.12, and moves the ticker idea and saving under "Planned". Reason: the
front page of the project should match what exists, especially for anyone reading it as a
portfolio piece. No new files.

## 2026-11-06 — Design decision for other companies: assumptions start from the company's own last year

The forecast assumptions in `assumptions.py` (growth, margins, tax rate, D&A %, capex %,
working capital %, terminal growth) are Haavard's judgments for Adobe and would be wrong for
any other company. For a company other than Adobe the app will derive a starting point from
that company's own last reported year: hold its operating margin, tax rate, D&A % and capex %
where they were, and fade revenue growth from last year's rate towards the terminal growth
rate over the five forecast years. The sliders then adjust it, and the page will say clearly
that this is a starting point from the last reported year, not a forecast. The other options
were generic defaults for everyone (a poor fit for most companies) and making the user type
everything in (it defeats the point of choosing a ticker). Consequences, for when the live data
source is built: `data.py`'s package must grow (last year's capex, tax and prior-year revenue
at least), the default-deriving functions belong in `valuation.py` with tests, and the page
should warn that a DCF suits stable cash-generating companies and is a poor fit for banks,
loss-making and early-stage ones. Adobe keeps its hand-chosen assumptions, because those
are the Excel model's. Nothing is built yet; this only records the decision.

## 2026-11-06 — The live data source: yfinance for share price and beta, not yet switched on

`data.py` gets a second source, `live_source`, registered as `"live"` in `SOURCES`. It asks
Yahoo Finance for the current share price and beta and takes every other figure from the
snapshot, so the package stays complete and `valuation.py` and `app.py` need no change. New
dependency: `yfinance==1.8.0`, pinned, agreed with Haavard first. It is a free, unofficial
wrapper around Yahoo Finance, the same site the snapshot already cites for these two
numbers; the cost is that Yahoo does not support it, so it can break or be rate-limited
without warning. Because of that, the default source stays `"snapshot"` and the app is not
switched over in this pull request: that is a separate step, with a fallback to the snapshot
if Yahoo fails, so the page only changes after the source has been reviewed. The import of
`yfinance` sits inside the one function that touches the internet, and the tests feed in
fake Yahoo replies instead, so CI never depends on Yahoo being up. A missing,
zero or negative price, or a missing beta, stops with a plain error rather than flowing into
the DCF. No new files.

## 2026-11-06 — The app switches to the live source, with a snapshot fallback

`app.py` now asks `data.get_company_data_with_fallback`, which tries the `"live"` source
(Yahoo share price and beta) and uses the `"snapshot"` if that fails, and returns which one
it used. The fallback lives in `data.py` because it is about where figures come from, not
maths. The page remembers the answer for 15 minutes (`LIVE_DATA_CACHE_SECONDS` in `app.py`),
because Streamlit reruns the page on every slider move and each move would otherwise be a
Yahoo call; the cost is that after one Yahoo failure the page stays on the snapshot until the
memory expires. A line under the title says where the price and beta came from: a quiet grey
caption when live, a yellow warning when it fell back. Agreed with Haavard: with live figures
the page no longer shows the Excel model's $305.60 at the default sliders, because beta
changes the WACC. This is on purpose. The tests still match Excel to the cent, because they
run on the snapshot, which stays the default source in `data.py`. Only the fetching is
covered by tests; how the page looks was checked by running it. No new files.

## 2026-11-06 — The Excel "starting point" sheet: how a forecast starts from a company's last year

Haavard built a new sheet, `starting point`, in `excel/valuation-lab.xlsx` (Excel first, as in
Phase 1; the Python comes after and must match it to the cent). It uses Adobe's FY2025 as
the test case and links to `Projection` column G for last year's ratios (no new 10-K figures
are needed). The rules, from the 2026-11-06 design decision: revenue growth steps down in a
straight line from last year's rate to the terminal growth rate, reaching it in the last of
five forecast years (each year = the year before + (terminal growth - last year's growth) /
years in the forecast; for Adobe 10.53%, 8.92%, 7.32%, 5.71%, 4.11%, 2.50%); operating
margin, tax rate, D&A % and capex % stay at last year's level. Terminal growth is a link to
`valuation` C17, so it lives in one place; the number of years (5) is the one typed input
(`starting point` C13). Working capital % also stays at last year's level. That was Haavard's
call, made over the alternative of setting it to zero: he judged holding it more realistic.
The trade-off, for the record: Adobe's working capital is a cash inflow (2.55% of revenue)
because customers pay for subscriptions up front, and carrying an inflow forward is
optimistic for a company where that is a one-off; a company that uses cash keeps using it
under the same rule. The page will present the result as a starting point, not a forecast.
The workbook is replaced as a whole file: the six original sheets are identical in formulas
and values (checked), so the $305.60 result is unchanged. No new files.

## 2026-11-06 — The starting point maths in Python: three functions, one constant, nothing wired in yet

`valuation.py` gets three functions that follow the "starting point" sheet and `docs/model.md`
exactly: `last_year_ratios` (the six ratios from a company's last-year figures),
`fade_growth_rates` (equal steps from last year's growth to the terminal rate, reaching it in
the last forecast year) and `starting_point_assumptions` (the fade plus the other five ratios
held flat, returned in the shapes `run_full_dcf` already takes). The number of years is
`STARTING_POINT_YEARS = 5` in `assumptions.py`, pointing at the sheet's cell C13. Agreed with
Haavard: `last_year_ratios` stops with a plain error if revenue is zero in either year or if
the company made no profit before tax, because the tax rate and margins would mean nothing
(the page already warns that loss-making companies are a poor fit); and if last year's
growth was below the terminal rate, the same rule steps growth up, which is documented in a
test. Capex is passed in as a positive amount of spending and cash from working capital as
positive when it is an inflow, as on the `Projection` sheet. The 19 new tests use the
workbook's own cells as expected values; the one test that has no Excel value (the starting
point fed through `run_full_dcf`) only checks that the shapes fit and a price comes out. A
check that the tests can fail: changing the step to divide by years + 1 made five of them
fail. Not built yet, on purpose: getting last year's figures into `data.py` and putting any of
this on the page. No new files.

## 2026-11-06 — Last year's figures join the data package (Adobe only so far)

The package every data source must supply (`PACKAGE_FIELDS` in `data.py`) grows by five
figures, the ones `last_year_ratios` needs and the package did not yet hold:
`prior_year_revenue`, `income_tax`, `income_before_tax`, `capex` and
`cash_from_working_capital`. The snapshot fills them in for Adobe from the 10-K (pages 48 and
51), the same figures as the workbook: 21,505, 1,604, 8,734, 179 and 605. Capex is stored as a
positive amount of spending (the 10-K shows it as -179) and cash from working capital as
positive when cash comes in, as on the `Projection` sheet; working capital is the six cash
flow lines added together, because the package holds finished totals and `data.py` does not
compute (see the earlier note on debt and cash). `live_source` builds on the snapshot, so it
carries the new fields without any change. Because `check_package` insists on every field, any
future source must supply all five. Two new tests run Adobe's snapshot through
`last_year_ratios` and `starting_point_assumptions` and expect the `starting point` sheet's
cells. Not done on purpose: getting these figures for other companies from Yahoo, and
anything on the page. No new files.

## 2026-11-06 — Cost of debt for other companies: interest expense divided by debt, and no peers yet

Adobe's pre-tax cost of debt (4.16%) comes from the 10-K's debt note, which a data source
cannot supply for an arbitrary company. For other companies the model estimates it as the
yearly interest expense divided by financial debt. Haavard added it to the `starting point`
sheet first (rows 24-27: 263 / 6,210 = 4.24% for Adobe, close to the 4.16% from the notes),
and `estimate_pre_tax_cost_of_debt` in `valuation.py` matches that cell. Because `data.py`
does not calculate (guard rail 5), the package will hold the `interest_expense` and the
division happens in `valuation.py`; the package field itself comes in the next pull request.
A company with no debt gets a cost of debt of 0, which does not matter because debt then has
no weight in the WACC; a negative interest expense or debt is refused with a plain error,
because it almost always means a sign was mixed up. Also agreed with Haavard: Yahoo cannot
say who a company's peers are, so for companies other than Adobe the page will show the DCF
only, and the multiples section stays Adobe-only until there is a way to choose peers.
Housekeeping in the same pull request: `.gitignore` now ignores `~$*`, the temporary lock
file Excel creates next to a workbook while it is open, so it cannot be committed by
accident. No new files.

## 2026-11-06 — A "yahoo" data source for any company; peers and the 10-K cost of debt become optional

`data.py` gets a third source, `"yahoo"`, that builds the whole package for any ticker from
Yahoo Finance's financial statements. One function, `fetch_yahoo_statements`, touches the
internet and returns plain figures in the package's units (dollars turned into $ millions,
capex and interest expense as positive amounts); `yahoo_source` turns that into a package. To
make this possible, `interest_expense` joins the required package fields (Adobe: 263), and
the cost of debt from the 10-K notes and the four peer fields move to a new `OPTIONAL_FIELDS`,
because Yahoo cannot supply them: for other companies the cost of debt is estimated from
interest expense and the page shows the DCF only (both agreed earlier today). Agreed with
Haavard: the risk-free rate (5.29%) and equity risk premium (4.41%) are market-wide, so every
company gets the same Damodaran figures, now named constants in `data.py` dated 1 Nov 2026
(the Adobe snapshot uses the same constants, so there is one place to update); a missing core
line stops with a plain error naming it; a missing current debt line counts as 0, because
Yahoo leaves it out when there is none. One thing was decided while building, and is flagged
here: a missing long-term debt line is not guessed as 0, so a company with no debt at all
stops with an error for now. Debt is current plus long-term debt, leases left out, like
Adobe's; the addition is done by a new `valuation.financial_debt` (tested against WACC C22),
and `data.py` calls it, because the rule is that `data.py` does not calculate. The tests use
fake Yahoo replies shaped like the real ones. Checked once by hand on real data: Yahoo's
Adobe reply gives the 10-K figures and reproduces the starting point sheet's ratios and its
4.24% cost of debt; Microsoft works too, with a cost of debt estimate of 7.6% that looks high
(see status). Not done on purpose: the ticker box and anything else on the page. No new
files.

## 2026-11-06 — The ticker box: any company, as a starting point; and test_app.py is added

The page gets a "Company ticker" box at the top of the sidebar, opening on ADBE so the page
is exactly as before. For Adobe nothing changes: hand-chosen assumptions, the cost of debt
from the 10-K notes, FY2026-FY2030 labels, peer multiples, and the live-or-snapshot source.
For any other ticker the page uses the `"yahoo"` source (no snapshot fallback, because the
snapshot only has Adobe) and: the forecast assumptions from `last_year_ratios` and
`starting_point_assumptions`; the cost of debt estimated from interest expense and debt;
forecast years labelled "Year 1" to "Year 5" (other companies have other fiscal year-ends;
agreed with Haavard); no multiples section, because Yahoo cannot say who the peers are; and
a yellow warning, in wording agreed with Haavard, that this is a starting point and not a
forecast and that a DCF suits stable, cash-generating companies. The company the hand-chosen
assumptions belong to is now one named constant, `BASE_CASE_TICKER` in `assumptions.py`. If a
company cannot be valued (Yahoo knows nothing about the ticker, no pre-tax profit, or a WACC at
or below terminal growth) the page shows one plain red error naming the ticker and the footer,
instead of crashing; when Yahoo has no figures at all the message says to check the ticker,
instead of listing every missing field. One detail to know: the growth fade always ends at
the base 2.5% terminal growth, as in the Excel sheet, so moving the terminal growth slider
changes the terminal value but not the fade. The figures are remembered per ticker for 15
minutes, as before. New file `test_app.py` (not in the folder table in CLAUDE.md; one test
file per module, as before) runs the real page with Streamlit's built-in test runner and fake
Yahoo replies, so it adds no dependency and never touches the internet: it checks the Adobe
page, the fallback, another company, the warning, the missing multiples, the exact price, and
each error case, and that the footer is always there. One of its tests passed for the wrong
reason at first (the price differed from Adobe's anyway, because the cost of debt differs); it
was found by deliberately breaking the page and replaced with one that works the price out
independently. Run for real on Adobe, Microsoft and a nonsense ticker. Microsoft's result
(a DCF price 79% below the market price, because last year's capex of about 35% of revenue is
held for ever) is recorded in `docs/status.md` as a limit of the starting point, not an error.

## 2026-11-06 — Capex fades down to D&A in the starting point

Running real companies through the ticker box showed that holding capex at last year's share
of revenue for ever is too harsh for a company in a heavy-spending year: Microsoft's capex was
about 35% of revenue against D&A of about 12%, which put its DCF price 79% below the market.
In the long run a company cannot spend far more than it depreciates, because the terminal
value assumes a steady state. So capex now fades, in equal steps over the five years, from
last year's level down to last year's D&A level, the same way growth fades to the terminal rate.
Haavard built it in Excel first: row 21 of the `starting point` sheet uses
`=C21+(MIN($C$21,$C$20)-$C$21)/$C$13`, plus a worked example in rows 29-32 (capex 35%, D&A 12%,
giving 30.4%, 25.8%, 21.2%, 16.6%, 12.0%) that the Python is tested against. The fade is only
ever downwards: the target is the lower of capex % and D&A %, so a company whose capex is
already below its D&A stays flat. That matters for Adobe, whose D&A includes amortisation of
acquired intangibles; pushing its capex up to match would punish asset-light companies for no
reason. Adobe's starting point and page are unchanged (its capex row is flat, checked in the
tests; the page uses its hand-chosen assumptions anyway). In Python, `fade_capex_pcts` reuses
the same equal-steps function as the growth fade, and `starting_point_assumptions` calls it.
Result on real data on 6 Nov 2026: Microsoft's DCF price moves from 79% below its market price
to 48% below. Real companies also showed two further problems, recorded in `docs/status.md`
and not fixed here: working capital held at last year's level sinks Coca-Cola (a -15% of
revenue outflow held for ever), and Apple has no interest expense on Yahoo at all, so it cannot
be valued. No new files.

## 2026-11-06 — Every figure from the yahoo source is in US dollars

Aker ASA (AKER.OL) showed Norwegian kroner with dollar signs, and checking Yahoo showed worse:
Novo Nordisk reports in DKK but its shares trade in the US in dollars, and Shell reports in
dollars but its London shares are quoted in pence, so the page mixed currencies and gave
nonsense. Decided with Haavard: convert everything to US dollars, not show each company in its
own currency. The reason is that the model's discount-rate inputs (risk-free rate 5.29%,
equity risk premium 4.41%) are US dollar figures, and discounting krone cash flows with them
would be inconsistent; converting also fixes the mixed cases. `fetch_yahoo_statements` now
returns the statement currency, the price currency and Yahoo's exchange rate to dollars for
each (a London price in "GBp" goes through pounds, a hundredth of a pound), and `yahoo_source`
multiplies every money figure by the statements' rate and the share price by the price's rate
using the new `valuation.convert_currency`. Counts (shares) and ratios (beta, growth,
margins) are not converted, and converting does not change any ratio, which a test checks. If
Yahoo has no rate, the page stops with a plain error naming the currency. The four currency
fields are optional package fields (Adobe's snapshot is in dollars and has none), and the page
shows one line saying what was converted and at what rate. Limits, recorded in status: one
rate for all of last year's statements, and ADR share ratios are not checked. While running
real companies a latent crash was found and fixed: a low WACC (a very low beta) could sit
within a point of the highest terminal growth rate in the heatmap, where the formula has no
answer, and the error was raised outside the page's error handling. The heatmap now says why it
cannot be drawn and the rest of the page stays; a test guards it. No new files.

## 2026-11-06 — Working capital now fades to zero (replacing "hold at last year's level")

Haavard's earlier choice for the starting point was to hold working capital at last year's
share of revenue, because it seemed more realistic. Real companies showed its downside: Coca-Cola's
last year was a cash outflow of 15% of revenue, probably a one-off, and holding it for ever put its
DCF price 74% below the market; Adobe's inflow of 2.5%, held for ever, flatters it. Comparing three
rules on 6 Nov 2026 (hold, fade to zero, set to zero) gave Coca-Cola $25, $69 and $72 against a
market price of $96, so fading to zero was recommended and Haavard chose it. The reasoning is
the same as for growth and capex: a number that is unusual this year drifts towards a steady
state over the forecast, because a company cannot keep gaining or losing a large share of its
revenue in working capital every year. It is symmetric: an inflow and an outflow both fade to
zero. Built Excel first: `starting point` row 22 uses `=C22-$C$22/$C$13`; `fade_working_capital_pcts`
matches D22:H22 (Adobe: 2.55%, 2.04%, 1.53%, 1.02%, 0.51%, 0%). Adobe's page still uses its
hand-chosen 1% a year, so it is unchanged. The starting point now has four moving parts (growth,
capex and working capital fade; margin, tax rate and D&A are held), all following the sheet.
Result on real data: Coca-Cola from 74% below the market to 28% below, Aker from 31% below to 2%
above. No new files.

## 2026-11-16 — A fallback cost of debt when Yahoo has no interest expense

Apple could not be valued: Yahoo has no interest expense for it, so interest expense divided by
debt could not be worked out and the page stopped with a red error. Asked what an analyst would
do, the answer was to estimate the cost of debt from the market, as the risk-free rate plus a
credit spread for the company's rating, and not to give up. Haavard agreed. Built Excel first:
`starting point` C35 (risk-free rate, linked to WACC C8), C36 (spread 1.11%, Damodaran synthetic
rating spreads, Jan 2026, Baa2/BBB, a middle-of-the-road choice) and C37 (their sum, 6.40%). A
worked example in rows 39-58 values Apple's WACC both ways: 10.010% with the BBB fallback and
10.002% with Apple's own AA spread (0.55%), a gap of 0.009 points, because debt is only 1.85% of
Apple's capital. In Python, `fallback_pre_tax_cost_of_debt` in `valuation.py` matches C37 and
D55, `CREDIT_SPREAD` in `data.py` holds the spread, and `yahoo_source` uses the fallback only
when Yahoo has no interest expense (it is no longer a required figure). The package then has
`interest_expense` set to None, the estimated `pre_tax_cost_of_debt`, and
`cost_of_debt_is_fallback` set to True, and the page shows a yellow note saying the cost of debt
is an estimate. A company that does have an interest expense is unchanged. The new field is
only for companies that use the fallback, so `test_expected_snapshot_lists_every_package_field`
now leaves it out of what Adobe's snapshot must list, as it does the currency fields. Known
limit: the fallback uses one spread for every company, so it is least accurate for heavily
indebted ones. No new files.

## 2026-11-16 — A caution when the price rests mostly on the far future

Coca-Cola's WACC is 6.14% (a low beta), only 3.6 points above terminal growth, and 88% of its
enterprise value comes from the terminal value. Asked what an analyst would do, the answer was to
sanity-check the discount rate and to look at how much of the value is terminal value (above
roughly 75% is a red flag), and not to cap the WACC. Planned as a warning for WACCs close to
terminal growth, but trying four real companies (6 Nov data) showed that a 2-point limit would
miss Coca-Cola, whose gap is 3.6 points, so Haavard chose 4 points. Terminal value share: Adobe
70%, Apple 72%, Microsoft 78%, Coca-Cola 88%. Built Excel first: `valuation` rows 30-32, C31
(`=C19/C20`, 70.0%) and C32 (`=C8-C17`, 8.4 points). In Python, `terminal_value_share` and
`wacc_minus_terminal_growth` in `valuation.py` match them, the two limits
(`TERMINAL_VALUE_SHARE_WARNING` 75%, `WACC_GAP_WARNING` 4 points) are named constants in
`assumptions.py`, and `terminal_value_cautions` in `app.py` turns them into plain sentences. The
page always says what share of enterprise value is terminal value, and shows a yellow caution when
a limit is crossed. The caution is not an error: the price is still shown. The limits are not part
of the Excel valuation, so they have no Excel cell. Adding these rows moved the workbook's
sensitivity table from `valuation` rows 34-38 to rows 37-41 (growth rates in row 36); the numbers
are the same, and the cell references in the comments of `test_valuation.py` and `assumptions.py`
were updated. An adjusted beta, the usual cure for a very low beta, is a separate pull request
later. No new files.

## 2026-11-16 — Peers: a missing multiple drops that peer from that one multiple, and 2 peers are the minimum

Haavard wants other companies to get peer multiples too, with the peers suggested automatically
and editable. The first step is the maths for peers that have no usable multiple, because Yahoo
gives all three multiples for ordinary peers but not for loss-making ones. Asked what an analyst
would do, the answer was to drop that peer from that one multiple only, take the median of the
rest, and not to show a "median" of a single number. Haavard agreed to a minimum of 2 peers.
Built Excel first: `Multiples` rows 41-49, a worked example with PepsiCo, Keurig Dr Pepper and
Mondelez where Keurig's P/E is blank on purpose (medians 2.663, 14.749 and 19.944; the P/E count
is 2; the check F49 is 0). In Python, `usable_multiples` and `median_of_usable_multiples` in
`valuation.py` match D46:F46 and F47, and `MINIMUM_PEERS = 2` is a named constant in
`assumptions.py`. `run_multiples` now takes `minimum_peers`. A multiple with too few peers gives
None for its median and its price, and the middle price is taken over the prices that exist (None
if none do). Adobe is unchanged. The page does not use the new None results yet; that comes with
the peers box. The whole peers feature is split into four pull requests: this maths, then fetching
a peer's multiples from Yahoo and suggesting peers (same industry, between a tenth and ten times
the company's size, closest five by market value), then the sidebar box and the multiples section
for other companies, then a chart of the peers. No new files.

## 2026-11-16 — Suggesting peers from Yahoo's industry list, by size

Haavard wanted the app to find similar companies itself. Yahoo's industry lists were tried on three
companies: good for Coca-Cola (PepsiCo, Monster, Keurig Dr Pepper), loose for Adobe (Uber, Shopify
and ADP mixed in with Salesforce and Intuit), useless for Apple (only tiny companies). Asked what
an analyst would do, the answer was to screen by industry, then narrow by size, so the design is
suggest-then-edit: the app suggests up to 5 peers and the reader can change them (the box comes in
the next pull request). Rule: the first 20 companies in the industry list, US-dollar listings only,
within 10 times the company's market value, the 5 closest in size. 20 candidates keep the first
load to about 4 seconds (about 0.2 seconds per company), and the same Yahoo call gives a peer's
market value and its three multiples. No Excel example, by Haavard's choice: it is a screening
rule, so it lives in `docs/model.md` ("Suggesting peers"). In Python, `size_gap` and `closest_peers`
in `valuation.py` do the picking; `fetch_peer_candidates`, `fetch_peer_quote`, `peer_multiples` and
`suggest_peers` in `data.py` do the fetching, and can be swapped for the tests; the three numbers
(20, 10, 5) are `PEER_CANDIDATES_TO_CHECK`, `PEER_BIGGEST_SIZE_GAP` and `SUGGESTED_PEERS` in
`assumptions.py`. One peer Yahoo cannot read is skipped; if none can be read, there is a plain
error. A company with no suitable peers gets empty lists, not an error. Nothing is on the page yet.
Known limits: a company with fewer than 2 suitable peers (Apple, Microsoft) gets no multiples until
the reader types peers; non-US-dollar peers are not suggested; "closest in size" is not the same as
"most similar business". No new files.

## 2026-11-16 — The peer box: suggested, editable, and the multiples section for every company

The last piece of the peers feature that Haavard asked for: other companies now get peer multiples
on the page. Agreed with Haavard: Adobe is unchanged (its four hand-chosen peers, no box); any
other company gets a "Peer tickers" sidebar box, filled in the first time with the suggestions
from the previous pull request and editable; a small table of the peers' multiples under the prices;
and a cap of 8 typed peers. The box has its own state per company (key `peers_<ticker>`), so
switching companies does not carry the peers over. Suggestions and peer multiples are remembered
for 15 minutes like the company's own figures. Where a multiple has fewer than 2 usable peers its
price says "Not enough peers" and "DCF vs multiples" says "Not available". With no peers at all
(Apple) the section stays, with a note on how to add some; this replaces the old behaviour of
hiding the section for other companies, so `test_app.py`'s test of that case now expects the
section and the note, and still expects no prices. The label "Middle of the three" became "Middle
of the prices", because it can be the middle of two. If Yahoo's industry lookup fails the page
shows a yellow warning and an empty box; if the typed peers cannot be fetched it warns too; a
ticker Yahoo knows nothing about is named in a note and left out. No Excel change: the maths
(`run_multiples`, the usable-peer median) was already matched to the Multiples sheet. On real data
(16 Nov 2026): Coca-Cola gets PEP, MNST, KDP and prices $36.05 / $54.80 / $99.38 against a market
price of $99.18; Apple gets an empty box; Pfizer gets five peers, with Gilead's missing P/E left
out. No new files.

## 2026-11-18 — An overview of eight numbers, and the peers' operating margins

Haavard asked for the company's operating margin and its own multiples on the page, "an important
factor to look at for investing", and then for the other numbers an analyst would look at for an
overview. Asked what an analyst checks, the answer was five questions: is it growing, does it earn
on its sales, does profit become cash, is the debt a risk, and is the price fair. Eight numbers
answer them, all from figures the page already has: revenue growth, operating margin, free cash
flow yield, net debt over EBITDA, EV/Sales, EV/EBITDA and P/E (plus the market value and enterprise
value behind them). Left for later, with reasons: ROIC and ROE (need new balance sheet figures),
dividend yield and the 52-week range (say less about value), interest cover (Yahoo has no interest
expense for some companies, such as Apple) and analyst forecasts (outside what the app does).
Built Excel first: `Multiples` rows 52-64, every figure linked, with a check cell (C64) that ties
the last-year free cash flow to `Projection` G18. The page shows them in an "Overview" section
under the DCF section; the peers table gets the company itself as its first row, a "Peer median"
row last, and a column of peers' operating margins, fetched with the same Yahoo call as their
multiples (`operatingMargins`, trailing twelve months). For Adobe, whose peers come from the
snapshot of the Excel model, the margins are fetched live and the column is blank if Yahoo cannot
be reached. Margins differ from multiples in one rule: a negative margin counts in the peer
median, because a loss is real information, while a negative multiple is left out. A number that
would mean nothing shows "Not meaningful". The company's own row uses its last full year and
today's price, and the peers use Yahoo's trailing twelve months, so the page says small
differences are expected. In Python, `stock_overview` and the small functions behind it, and
`median_of_available`, are in `valuation.py`, matched to the cells; `peer_operating_margin` joined
the peer figures in `data.py`. The page's tooltips are short plain definitions; the glossary
entries for the new terms are Haavard's to write. Existing tests of the peers table now expect the
extra rows and column. No new files.

## 2026-11-18 — The website roadmap and the order of work

Haavard shared a list of 11 improvements to make the site a good tool, most important first:
history, a reverse DCF, a margin-and-growth sensitivity, visible assumptions, more robust peer
multiples, scenarios, quality metrics, adjustments for one-off items, a transparent WACC, forward
multiples, and a thesis field with export. It is recorded in full in `docs/status.md` under "Next".
Before ordering it, Yahoo was checked for what it can supply: 4-5 years of annual statements (not
10), 7 quarters (enough for a trailing-twelve-month view) and analyst estimates. So history starts
with 4-5 years, and 10 would need a second data source later. The order of work follows dependency
and size, not only importance: transparency first (visible assumptions and a transparent WACC, both
small), because the reverse DCF, scenarios and one-off adjustments all depend on seeing exactly which
path the model uses; then the quick peer warnings; then history; then the reverse DCF and the second
sensitivity table; then the larger peer changes; then quality metrics, adjustments and scenarios;
then forward multiples and the thesis export. Haavard agreed to this order and can change it. Two
items need decisions when their turn comes: how to choose peers by business type (Yahoo only has
industry), and a new dependency for PDF export. This is a plan, not a build: nothing in the code
changes in this pull request, and no new files.

## 2026-11-18 — Visible assumptions, and sliders that are clearly a change (roadmap #4)

The first item built from the roadmap. The sliders said "0 %", which could mean the actual growth or
an adjustment, and sometimes "-0 %". The cause of "-0 %" was found: stepping from -5% in steps of
0.005 comes to -5.2e-18, not 0, and the browser shows that as "-0 %"; the page's own `percent()`
also wrote tiny negative rates as "-0.0%". Decided with Haavard: the growth and margin sliders now
work in percentage points ("+0.0 pts", half-point steps, the same ±5 range), which lands exactly
on zero and says plainly that the slider is a change from the base case; and a new section, "What
the model assumes", shows the actual growth, margin, tax rate, D&A, capex and working capital for
each forecast year after the sliders, with the terminal growth rate, the WACC and the slider
changes in a line below. `percent()` and `precise_percent()` never write a negative zero. In
`assumptions.py` the points constants are the single source, and the old decimal ones are derived
from them (divided by 100), so the model and its tests are unchanged. No Excel step: nothing new is
calculated, the table shows numbers the model already uses. Verified in the running app by stepping
a slider up from its minimum to zero. One existing test changed: the very-low-WACC page test said
"no table" when the heatmap is missing; it now says the only table is the assumptions table. The
tooltips on the sliders point to the new table. No new files.

## 2026-11-18 — A transparent WACC (roadmap #9)

Haavard asked for the inputs behind the WACC to be visible so a reader can see why it is, for
example, 12.7%. The `WACC` sheet already had every step (rows 8-29), so there was no Excel step.
A new section, "How the WACC is built", under "What the model assumes", shows each step as a row
(risk-free rate, beta, equity risk premium, cost of equity, pre-tax cost of debt, tax rate, cost of
debt after tax, market value of equity, debt, the two weights, the WACC), a "where it comes from"
column, and one sentence that says why the number is what it is. Agreed with Haavard: that place,
and the source column. In Python, `capital_weights` (the sheet's C24 and C25) is new, `wacc()` now
uses it so the table and the DCF cannot disagree, and `wacc_breakdown` returns every step; all are
tested against the sheet's cells. `MARKET_FIGURES_SOURCE` in `data.py` holds the source and date of
the two typed-in market figures, so the page and the constants cannot drift apart. The section uses
a static table (`st.table`), so it does not count among the page's interactive tables. If the reader
sets a WACC of their own, the table keeps showing the model's build. Seeing the inputs for real
companies exposed a problem, recorded under "Open" in `docs/status.md`: Pfizer's last-year tax rate is
negative (-3.54%, a tax benefit), and the starting point holds it flat, which flatters its cash flows.
Together with its low beta (0.30, a cost of equity of 6.60%) this explains its odd DCF price. Not
fixed here: one idea per pull request. No new files.

## 2026-11-18 — Warnings about the peers (roadmap #5a)

The first part of the peer-robustness item. Real peer groups were tried before choosing the rules:
First Solar's own margin of 30.6% against its peers' 6.3%, Enphase with a margin of 0.6% and an
EV/EBITDA of 31.9x, Sunrun with a P/E of 3.9x, Merck with 139x. Haavard chose to flag and not
exclude (the median already resists one outlier, excluding hides information, and he can still
remove a peer from the box), and agreed the limits: a margin gap over 10 points, a margin under 5%,
and a multiple over 3 times or under a third of the peers' middle. A "Flag" column marks the peers,
a line explains each, a yellow warning says when the margins are far apart, and the "middle" price
is named honestly: "Middle of the three prices", "Average of two prices" (with a warning) or "The
only price". In `valuation.py`: `margin_gap`, `is_outlier` and `flag_peers`; the limits are named
constants in `assumptions.py`. One change after the agreement, found while checking on live data:
the multiple was first compared with the middle of the OTHER peers, which gave a false alarm for
Pfizer's Bristol-Myers (a normal P/E of 13.2 looked far from 49.1, because Merck's 139.2 had dragged
the others' middle up). It is now compared with the middle of ALL the peers, the same middle the
price uses; Merck is flagged, Bristol-Myers is not, and Sunrun, Enphase and Synopsys still are. This
makes the rule simpler to explain and consistent with the page, and is easy to revert. Known limit:
Adobe's page now shows the margin warning too (11.8 points), and a flag on Synopsys, which the
Excel notes already call an outlier. Rules of thumb, so no Excel step; the rules are written up in
`docs/model.md` ("Warnings about the peers") for Haavard to check. No new files.

## 2026-11-18 — The history section (roadmap #1, first slice)

The biggest item on the roadmap: everything on the page rested on one year, which can be a peak or a
bottom. Yahoo was checked first: 4 or 5 years of annual statements for six companies, not 10 (10
years would need a second data source, later), with Adobe's income statement at 4 years and its cash
flow at 5. The item is built in two slices, agreed with Haavard: this one, the history itself, and the
next one, a check of the latest year against the history (a peak or a bottom). Built Excel first:
sheet `history` with Adobe's four years typed in from Yahoo and the ratios as formulas (C8:F18). The
page has a "History" section under the Overview: a table with a column per year, two charts, and
notes. Two definitions matter and were decided with Haavard: free cash flow is shown as the company
REPORTS it (cash from operations minus capital spending), clearly labelled, with a note quoting how
it differs from the model's own free cash flow (Adobe: $9,852m against $8,351m); and the share count is
the diluted AVERAGE over each year, not the shares outstanding (427m against 413m). In `data.py`,
`fetch_yahoo_history` reads the years oldest first and matches free cash flow to its year by date, not
by position (Yahoo's two statements do not always have the same years), `history_in_dollars` converts
the money, and `get_history` wraps both with plain errors. In `valuation.py`, `yearly_growth` and
`ratios_by_year` match the sheet's cells. The page fetches the history on its own, remembers it for 15
minutes, and if Yahoo fails says so in one line and carries on. Two things found while checking it in
the running app: a note with two dollar signs was shown as a maths formula (so its dollar signs are
escaped, as in the earlier charts section), and a chart legend was cut off (its series is called "FCF
margin"). Adding a second static table meant the WACC tests now find their table by its content, not
its position. No Excel change beyond the new sheet; no new files in the repository.

## 2026-11-18 — Is the latest year typical? (roadmap #1b)

The second slice of the history item, agreed with Haavard: use the history to say whether the latest year
may be a peak or a bottom, which is the First Solar question. Eight real companies were tried first
(latest operating margin against the average of the earlier years, and the swing between the best and
worst year). Haavard agreed the limits: 5 points from the earlier average and 15 points of swing. The
two numbers separate the cases cleanly: First Solar +14.2 and 43.9, Nvidia +14.6 and 41.7, Ford -8.2,
Pfizer 5.0 (just under) but a swing of 30.3, against Adobe, Coca-Cola and Apple within 2.3 points and
a swing under 4. A third rule had to be named: at least 3 years of margins are needed
(`MINIMUM_HISTORY_YEARS`), because an average of one earlier year is not a history; I added it and said so.
Built Excel first: `history` C20 (the earlier average), C21 (the gap in points) and C22 (the swing in
points). In Python, `history_check` in `valuation.py` matches all three; the limits are named constants in
`assumptions.py`; `margin_history_warnings` in `app.py` writes the sentences ("may be a peak", "may be a
bottom", "swung by"), shown as yellow warnings at the top of the History section. The warnings change
nothing in the valuation: using an average margin in the starting point would be a model change, for
later. Found while checking on live data and recorded under "Open" in `docs/status.md`: for a company that
lost money last year (Ford) the page shows only the "no pre-tax profit" error, so the overview and the
history never appear, exactly when a history would help most. Not fixed here. No new files.

## 2026-11-18 — The reverse DCF: what does the market price imply? (roadmap #2)

Haavard asked for the tool to work out, from the market price, the margin or growth it implies, for
example "the market is pricing in a 20% margin", the most useful insight from his First Solar analysis.
Agreed with Haavard: solve for the margin and for the growth separately, each holding the other as
modelled; report the average over the five forecast years; and put it in a section right under the DCF
numbers, set against the company's history as a reading aid. Tried first on real numbers: First Solar
20.3%, Adobe 30.2%, Coca-Cola 42.6%, Nvidia 94.7%. Built Excel first: sheet `reverse dcf`, a copy of the
DCF with a margin shift and a growth shift (check cell C37 is 0 at zero shifts) and the two Goal Seek
results typed in (C41:D42). In Python, `solve_for_target` finds, by repeatedly halving a range, where a
steadily rising or falling function reaches a target, and `reverse_dcf` uses it with `run_full_dcf`; they
match the Goal Seek results to within 0.00001 points (Excel stops at its own tolerance). The search range
(50 points either way) and the tolerance (1e-9) are named constants in `assumptions.py`; an answer outside
the range is reported as "No answer". The answers use the page's WACC (the model's, or the reader's),
terminal growth and sliders, so they move with them. The implied margin is an absolute figure: moving the
margin slider changes the model's margin but not what the price needs. The history comparison needed the
history before the section is drawn, so the page now loads it earlier. No new files in the repository.

## 2026-11-19 — A second sensitivity table: margin and growth (roadmap #3)

WACC and terminal growth are not the biggest risks, so a second table varies the operating margin and the
revenue growth. Tried first on Adobe and First Solar: a 10-point cut in margin costs Adobe $73 a share, a
4-point cut in growth $47. Agreed with Haavard: margin -10, -5, 0, +5, +10 points and growth -4, -2, 0, +2,
+4 points; labels showing the actual averages, not only the shifts; and a place under the WACC table.
The Excel step was to be an Excel Data Table on the `reverse dcf` sheet, but the table never filled (the
saved file had headers and no results, and no Data Table formula), so the check became six readings of
the price at chosen shifts (C55:E60): the base case, the four corners and (+5, +2). Python matches all six
to within 0.000001, and the corners to 12 digits. In `valuation.py`, `margin_growth_table` returns the
prices and the averages; the steps are named constants in `assumptions.py`. Unlike the WACC table, which
varies the WACC itself and so ignores the WACC slider, this one uses the WACC the DCF uses, so its middle
cell is always the DCF price above; the sliders move it. Labels use two decimals because an average of
37.65% is stored just below the halfway point and one decimal showed 37.6% or 37.7% arbitrarily. Two
existing tests changed: the low-WACC page test now says the WACC heatmap is missing (it used to say the
only table was the assumptions table). The empty Data Table grid is still on the `reverse dcf` sheet
(rows 44-51); Haavard can delete it. No new files in the repository.

## 2026-11-19 — The company on trailing twelve months, like its peers (roadmap #5b)

Yahoo's peer multiples and margins are trailing twelve months, while the company's own numbers used its last
fiscal year, so the comparison was not like for like. Tried first on real companies: First Solar's operating
margin is 30.6% for the fiscal year and 37.7% over the last twelve months (against peers at 6.3%), and
summing the last four quarters reproduces Yahoo's own trailing revenue exactly. Agreed with Haavard: only
what the peers table compares goes on TTM (EV/Sales, EV/EBITDA, P/E and the operating margin, in the
Overview and in the peers table's own row), with debt and cash from the latest quarter; free cash flow
yield, net debt over EBITDA, revenue growth, the History and the DCF stay on the last fiscal year and the
page says which is which; the DCF's own base stays on the fiscal year for now. Built Excel first: sheet
`ttm` with Adobe's four quarters typed in from Yahoo and the multiples as formulas (G6:G9, C14:C25). In
Python, `trailing_total` and `ttm_overview` in `valuation.py` match the sheet's cells; `fetch_yahoo_ttm`,
`ttm_in_dollars` and `get_ttm` in `data.py` read the quarters; `apply_ttm` in `app.py` puts them in the
Overview. Two real-world gaps found on live data and handled: a quarter that has just ended can be a column
with no figures yet (Nvidia), so the latest four quarters with revenue are used; and Yahoo leaves
"Long Term Debt" out when it is zero (First Solar), which is believed only when a total debt figure is
there. If the quarters cannot be had, the page keeps the fiscal year and says so. The margin warning
against peers now uses the TTM margin, which makes it like for like (First Solar's gap is 31.4 points, not
24.3). No new files.

## 2026-11-19 — Suggest peers by profile, and top up from the sector (roadmap #5c)

The hard part of the peer-robustness item: choosing peers by business type, not size. Yahoo only has an
industry and a sector, so there is no real business description to match on. Three ideas were tried on real
companies and Haavard agreed to the first two together: rank the industry's candidates by how close their
operating margin and revenue growth are to the company's (equal weights, size kept only as a filter of a
tenth to ten times), and top up from the wider sector when the industry gives fewer than 2 suitable peers,
labelled so the reader checks them. The third idea, doing nothing more, remained as the editable box. It is
a screening rule, so no Excel step; it is written up in `docs/model.md` ("Suggesting peers"). Results: Adobe's
size ranking had brought in Snowflake (a loss-maker); by profile Intuit, Autodesk and Cadence come first;
Pfizer gains Johnson & Johnson; Apple and Microsoft get large technology companies with the sector note;
First Solar is not topped up, which is right because its sector top-up would be Seagate, ADP and Accenture.
In `valuation.py`, `profile_distance` is new and `closest_peers` ranks by it (candidates without a margin or
growth, or a company without its own, fall back to size, so the old behaviour is kept when profile data is
missing). In `data.py`, the quotes now carry revenue growth, `fetch_sector_candidates` is new, and
`suggest_peers` ranks, tops up and says where the peers came from (`peer_source`); a sector that cannot be
had only means no top-up. `PEER_SECTOR_CANDIDATES_TO_CHECK` (30) is a named constant. The page's caption,
the peer box's tooltip and a note for sector-sourced peers say what was done; the note disappears when the
reader edits the box. A first load that needs the sector is slower (about 11 to 12 seconds on live data, 5
to 8 otherwise). Known limits: growth is the latest quarter against a year earlier, so it is noisy; "closest
in margin and growth" is not "most similar business". No new files.

## 2026-11-20 — Quality numbers (roadmap #7)

To help separate a good business from a cheap one, four numbers were added: return on invested capital, cash
conversion, interest cover and the change in the share count. Tried first on seven real companies. Two
decisions with Haavard. First, invested capital is debt + equity - cash, matching the net debt used everywhere
else, and not Yahoo's own figure, which does not subtract cash (Adobe's ROIC is 63% against 40% on Yahoo's);
buybacks that shrink equity push the ROIC up (Apple 97%, Nvidia 107%) and negative equity makes it "not
meaningful". Second, the tax rate in ROIC is floored at zero, because Pfizer's -3.5% (a benefit) would inflate it;
this is only for this number and does not settle the open question about the forecast's negative tax rate. Built
Excel first: the `history` sheet, rows 24-35 (cash conversion by year, equity, invested capital, NOPAT, ROIC,
interest cover, share count change). In Python, `cash_conversion`, `invested_capital`,
`return_on_invested_capital`, `interest_cover`, `share_count_change` and `quality_numbers` in `valuation.py`
match the sheet's cells. The data package gains the optional `stockholders_equity` (from Yahoo's balance sheet,
converted like the other money figures; typed into Adobe's snapshot from the sheet). Cash conversion uses the
reported free cash flow from the History, because that is the figure people compare. The page shows the four
numbers as the last row of the Overview and cash conversion as a row of the History table; it says "Not
available" where Yahoo has no figure, "No interest" for a company with no interest expense, and "Not
meaningful" where the number would mean nothing. Checked in the running app, which showed two labels cut off
("Return on invested capital", "-9.3% over 3 years"): the label is now "ROIC" with the full name in its tooltip,
and the years sit in the small line under the share count change. In my plan I wrote FY2022's cash conversion as
1.55x; the sheet says 1.56x (7,396 / 4,756 = 1.555). No new files.

## 2026-11-20 — Hardening against Yahoo limiting the live app

On 18 and 20 Nov 2026 the live app showed "Yahoo Finance did not supply ... company_name, ... share_price,
beta" for companies other than Adobe, and a yellow "could not be reached" warning for Adobe. From the
developer's machine Yahoo answered normally, so it was not the code: Yahoo was limiting the Streamlit server,
which shares its internet address with many other apps. `yfinance` is an unofficial tool, so this can happen
without warning, and a reboot does not help. Agreed with Haavard to fix this before the next roadmap item.
Three changes, with no Excel step because nothing new is calculated. (1) A plain message: when the statements
arrive but none of the quote figures (name, currencies, exchange rates, shares, price, beta) do, the reader
sees "Yahoo Finance isn't answering the app right now. It sometimes limits shared servers, so try again in a
few minutes. Adobe still works from a frozen snapshot." instead of a list of field names; if neither the
statements nor the quote arrive, the old "check the ticker" message stays, and if only some figures are
missing they are still named. (2) One retry: an empty quote (no name, price or share count) is asked for again
once, after `YAHOO_RETRY_PAUSE_SECONDS` (2 seconds), with a fresh request because the first one keeps its
empty answer; the live Adobe quote does the same. (3) Fewer requests: the history, the last twelve months and
the suggested peers (the most expensive part of a first load: up to 50 lookups) are remembered for 6 hours
(`SLOW_DATA_CACHE_SECONDS`) instead of 15 minutes, because they change only when a company reports or hardly
ever; the share price, the company's own figures and the peers' multiples keep the 15 minutes because they
move with the market. The 6 hours were agreed with Haavard. In the tests the pause is a function of its own
(`data._pause`) that they replace; replacing `time.sleep` for the whole program made Streamlit's own test
harness busy-loop and slowed the suite from 16 to 75 seconds. A second data source that does not depend on
Yahoo is the real fix and is still open. No new files.

## 2026-11-20 — A field to adjust operating income for one-off items (roadmap #8)

Without it a margin can look better or worse than it really is: First Solar's 45X tax credits sit inside its
operating income. Tried first on First Solar with assumed amounts: -$500m takes the DCF from $221 to $156 (the
market price is $152), -$1,000m to $91. Three decisions with Haavard. (1) One yearly amount, applied to both the
last fiscal year and the last twelve months, so the DCF, the margins, EV/EBITDA and the peer comparison agree; a
recurring distortion such as a tax credit is in both. (2) Net income and the P/E stay as reported, with a note, and a
one-time gain in net income is a different adjustment, not built. (3) A sidebar box for companies other than
Adobe, whose DCF uses hand-chosen assumptions. Built Excel first: `starting point` rows 60-66 (adjusted EBIT 7,706,
adjusted margin 32.42%) and `ttm` rows 27-33 (adjusted TTM margin 31.85%, adjusted EV/EBITDA 11.57x); the existing
`last_year_ratios` and `ttm_overview` already reproduce those cells exactly, so no new maths was needed.
`apply_adjustment` and `apply_adjustment_to_ttm` in `app.py` add the amount to EBIT and to TTM operating income
before anything else is worked out, so every number worked from them follows, and `adjustment_note` writes the yellow
note saying what changed and what is as reported. The box has its own state per company. Two things found while
testing: the implied margin in the reverse DCF does not change with the adjustment (what the price needs is
absolute; it is the model's own margin in the sentence and the implied growth that move), and the tax rate is left
as reported (income tax over pre-tax income) rather than recomputed. Known limit: the same amount is applied to both
periods, which suits a recurring item but only approximates a one-off in a single period. No new files.

## 2026-11-20 — A second data source: Financial Modeling Prep, behind Yahoo

Yahoo kept refusing the Streamlit server, so every company but Adobe showed an error. Haavard asked for a backup so
the app does not depend on one provider; Claude declined to log in to his Nordnet account (a password is not
something Claude handles, and Nordnet is not a data feed), so the backup is Financial Modeling Prep (FMP), a data
provider with a keyed interface. Decisions made with Haavard. (1) Yahoo first, FMP second, the frozen Adobe snapshot
last: `_yahoo_then_fmp` in `data.py` tries Yahoo, and only a `SourceUnavailable` error (Yahoo not answering, the
network, a daily limit) makes it try FMP; a real answer about the company (unknown ticker, no pre-tax profit, a company
FMP's free plan does not cover) is passed on as it is (`UnknownCompany`), because asking another provider would only
repeat it. (2) A five-minute cool-down (`YAHOO_COOLDOWN_SECONDS`): once Yahoo has refused, the page does not ask it
again for five minutes, so each page load does not spend ten seconds waiting on a provider that is refusing us.
(3) One pull request for the whole backup, because it is one idea; Adobe's chain is live Yahoo, then live FMP
(`live_fmp`), then the snapshot. (4) FMP's free plan allows 250 requests a day and five rows per request, so every
answer is remembered for six hours (`FMP_CACHE_SECONDS`), one company costs about 12 requests, and peers cost two
requests each. To save requests FMP's suggested peers are the ones from its own peer list closest in size, without the
margin-and-growth ranking or the sector top-up Yahoo's get, and the peers' revenue growth is left out. The page says
which list was used. (5) The key lives only in Streamlit's private settings (`.streamlit/secrets.toml`, git-ignored, or
the Secrets box on Streamlit Cloud); `app.py` copies it into the environment, `data.py` reads it there, and it is never
printed, put in a message or committed. Without a key the backup is simply off. (6) One new dependency,
`requests==2.34.2`: it was already installed because `yfinance` needs it, and it is now pinned because `data.py` uses it
directly. Known limits: US companies only on the free plan; FMP's share count is market value over price, so it is only
as good as those two; its beta may be measured differently from Yahoo's; the 250 requests a day would run out after
roughly twenty fresh companies. No new files.

## 2026-11-20 — Scenarios: bear, base, bull and a probability-weighted price (roadmap #6)

A DCF gives one number from one set of assumptions, which looks more certain than it is. Four decisions with
Haavard. (1) Levers: a scenario shifts every year's operating margin and revenue growth, the same two levers as the
sliders and the margin-and-growth table; terminal growth and WACC stay as they are, because they are not what
the company's own results decide. (2) Sizes: bear -5 margin points and -2 growth points, bull +5 and +2, chosen after trying
Adobe, Coca-Cola and First Solar (Adobe's bear price is about the market's, Coca-Cola's bull price is still below it);
editable in a closed "Scenarios" box in the sidebar, limited to 20 points either way and to the right side of no change,
so a bear case cannot be better than the base and a bull case cannot be worse. The base case is always no shift, so it is the DCF
itself and a test checks that. (3) Probabilities: 25%, 50% and 25%, editable, and anything that does not add up to
100% gets a plain warning instead of prices, with a tolerance only for rounding noise in decimal arithmetic. (4) Placement: a
"Scenarios" section directly under "What the market price implies", because both ask what the market price is
assuming. Built Excel first: the `scenarios` sheet (inputs C6:E8, results C19:E22, one block per case below)
and `run_scenarios` in `valuation.py` reproduces its prices and weighted price exactly. Scenarios work on top of the
slider settings, so moving a slider moves all three prices. The weights are a judgment, not a fact, and the page says
so. No new files.

## 2026-11-20 — A normal tax rate for negative rates and an adjusted beta (one pull request)

Two inputs made low-beta companies' DCF prices look odd (Pfizer: DCF $96 against a market price of $28), and they are
one idea, making a company's inputs more realistic, so they went in one pull request, each built in Excel first
(`starting point` rows 68-73 and 75-84). Decisions with Haavard, after trying six real companies. (1) Tax: when last
year's rate is negative, the forecast uses 21% (the US federal rate), not zero (too kind) and not left alone. On its own the
change is small (flooring at zero moved Pfizer by $2); it matters because it also keeps the after-tax cost of debt
below the pre-tax cost. (2) Beta: two-thirds observed plus one-third of 1, for every company except Adobe, so Adobe's
hand-built $305.60 base case, the `scenarios` sheet and their tests are not disturbed; the price is that Adobe and the others are
treated a little differently, and the page says so by showing both betas for the others. (3) Display: the WACC table shows
"0.53 (observed 0.30)" and says where the number comes from. Result on live data: Pfizer's DCF goes from $96 to $65,
still well above its $28 market price, so these two changes are honest but do not explain the whole gap; the rest of
it comes from the starting point (one year's margin held flat) and is not solved. Tests that expected the observed beta
for other companies were updated, and the very-low-WACC tests now use an observed beta of -0.95, which the adjustment
turns into the -0.30 they need. `NORMAL_TAX_RATE`, `BETA_WEIGHT_ON_OBSERVED` and `MARKET_BETA` are in `assumptions.py`
with their Excel cells. No new files.

## 2026-11-20 — A cash flow check: warn when the model's cash flow is far above the reported one

Looking into why Pfizer's DCF price ($65) was more than twice its market price ($28) found no bug: the model starts from
operating profit, and about $7bn of costs sit between Pfizer's operating profit and its pre-tax income. The page already
quoted the model's and the reported free cash flow side by side but did not warn. Decisions with Haavard, after trying nine
real companies. (1) Compare the figures the page already has (the model's free cash flow for the last year against the
reported one), not the forecast's first year, which adds growth and a working capital fade to the comparison. (2) Warn only when
the model is above the reported figure, by more than 25% (`FREE_CASH_FLOW_RATIO_WARNING = 1.25`): below is normal because
reported free cash flow adds back share-based pay. Only Pfizer (1.83) warns today; Merck (1.13) does not. (3) Reported
free cash flow is not adjusted for interest, which it pays and the model does not; that is part of every ratio but too small
to matter for a 25% limit, and keeps the Excel check to one division. (4) The warning says what to do (check the annual report, or
use the one-off adjustment box) and is placed in the History section next to the numbers, above the table. Built Excel first
(`history` rows 37-49); `free_cash_flow_check` in `valuation.py` reproduces its ratio and its Warn/OK result. When the reader
adjusts operating income, the model's figure changes and the warning can go away, which is the point. No new files.


## 2026-11-20 — A company that cannot be valued still gets its overview and history

Ford lost money last year (operating profit -9.2bn, pre-tax profit -11.8bn), and the page showed only "A tax rate can't be worked out because the company made no pre-tax profit", with nothing below it, although a loss-maker is exactly where a history helps most. The reason is that `draw_page` had one `try` around loading the company, building the DCF and working out the overview, so any `ValueError` ended the page. Decisions with Haavard. (1) Split the `try`: loading the company (unknown ticker, no data, Yahoo down) still ends in the plain error page, because there is nothing to show; building the DCF is a second `try`, and when it fails the page draws the reason, then the Overview and History, then the footer. (2) Everything that needs a DCF is skipped, including the peer multiples table (it is built from the DCF run); drawing it for these companies would be more work and is left out on purpose. (3) The same path catches the other way a DCF can fail, a discount rate at or below terminal growth, which is better for the reader than an error alone. (4) A DCF is not forced on a loss-maker by swapping in a normal tax rate: Ford's operating margin is negative too, so any forecast that holds margins flat would be negative every year and mean nothing. No new maths, so no Excel step. `draw_dcf_unavailable` in `app.py` writes the message. No new files.

## 2026-11-20 — Price to sales (P/S) added to the multiples, and counted in the middle price

Haavard asked for forward P/E and P/S in the multiples and for both to count in the middle price. Done one at a time, P/S first, because forward P/E needs a new data field. Decisions. (1) P/S counts in the middle price (the median of four prices instead of three): Adobe's middle price goes from $420.52 to $377.05 and its gap to the DCF from -27.3% to -18.9%; Adobe's DCF ($305.60) is untouched. The alternative, showing P/S on its own beside an unchanged middle, was offered and not taken. (2) P/S has no net debt step: market value over sales is already an equity value, like P/E, so the price is revenue × peer median P/S ÷ shares. (3) Data: Yahoo's `priceToSalesTrailing12Months` (which equals market value ÷ revenue) and, for the backup, FMP's `priceToSalesRatioTTM`, checked live on Apple against Yahoo (10.396 on both). (4) Adobe's peers are frozen in the snapshot, so the four P/S figures are Yahoo's of 20 Nov 2026 while the other three columns are from April; the workbook says so in `Multiples` I7. Mixed dates are a small inconsistency, accepted rather than retyping all three columns. (5) A peer can also be flagged "P/S outlier" by the same 3-times rule, which is a Python screening rule with no cell in the workbook, like the other flags. (6) The company's own P/S (workbook C66) is in the peer table only, not an overview box. (7) No glossary text was written: that is Haavard's, noted under "open". Built Excel first; `Multiples` G7:G13, row 30, C35:C37 and C66. No new files.

## 2026-11-20 — Forward P/E added to the multiples, and counted in the middle price

The second half of Haavard's request (P/S was first). Decisions. (1) Forward P/E counts in the middle price, now the median of five prices (the middle one): Adobe's middle price goes from $377.05 to $390.59 and its gap to the DCF from -18.9% to -21.8%. (2) The price is next year's analyst EPS times the peers' median forward P/E, which is already per share: no net debt step, no division by shares. (3) Data: Yahoo gives both the peers' `forwardPE` and the company's `forwardEps` in the same lookup the page already makes, so it costs no Financial Modeling Prep requests. The forward EPS is in the currency the share trades in (checked on Novo Nordisk, price in dollars and reporting in kroner, and on Aker), so it converts at the share price's rate. (4) With Yahoo down the FMP backup gives no forward P/E: a third request per peer and one for the company would use up the free 250 a day quickly; the page then says "No estimate". (5) The estimate is the analysts' adjusted EPS (Adobe 27.41 against 17.91 GAAP), consistent only because the peers' forward P/E is on the same basis; the page says so under the table, and the model never compares forward with ordinary P/E. (6) A peer can be flagged "Forward P/E outlier" by the same 3-times rule (a Python screening rule, like the others). (7) Adobe's snapshot holds the peers' forward P/E and Adobe's EPS of 20 Nov 2026, as typed in the workbook; the live page keeps the snapshot EPS while using the live price, so over time they drift apart. (8) A company with no estimate, or one not above zero, shows "No estimate" and the middle uses the other prices. No glossary text written (Haavard's). Built Excel first: `Multiples` rows 68-77, row 31, C35:C37. No new files.

## 2026-11-20 — News and management on the page (roadmap #11, part 1 of 3)

Haavard wants a thesis page that also carries news about the company, management and the macro backdrop (all three, plus his own reasons boxes and a Markdown download, nothing saved on the server). Built as three pull requests, one idea each: this one, then macro, then the thesis page that gathers everything. Decisions. (1) Source: Yahoo Finance only, because its news feed and officer list come free in calls the page already knows how to make; there is no Financial Modeling Prep fallback, which would cost requests of the free daily limit for something optional. (2) Placement: at the end of the page, above the footer, since nothing in the valuation depends on it and it should not push the assumptions and charts down; it also shows for a company whose DCF cannot be built, where news matters most. (3) Size: 5 headlines and 5 officers (`NEWS_ITEMS_SHOWN`, `OFFICERS_SHOWN` in `assumptions.py`), remembered together for 15 minutes (`LIVE_DATA_CACHE_SECONDS`): one lookup rather than two caches. (4) Honest limits: Yahoo gives today's officers only, so "management changes" would need old lists stored, which we do not do; and it sometimes mixes general market stories into a company's news (Ford), so the page says so. (5) Safety: headlines and names are untrusted text from outside. Every character markdown could read as formatting (a dollar sign starts a maths formula in Streamlit, brackets and asterisks make links and bold) gets a backslash; only plain `https://` links are kept; a bracket inside an address is encoded. (6) Failure: each part may fail on its own and the other still shows; if neither can be had, or Yahoo said it was busy a moment ago (then it is left alone), the section says it is not available right now and the rest of the page is untouched. No maths, so no Excel step. No new files.

## 2026-11-20 — A design system: dark navy theme, one palette, card styling (redesign, Phase 1 of 5)

Haavard asked for the app to look much more professional, so that someone opening it understands the conclusion in five seconds (an analyst dashboard, not default Streamlit). Done in five phases, one pull request each, each merged before the next: design system, "answer first" header, charts, layout and tabs, polish. This is Phase 1, appearance only: no valuation logic, no text and no test of the old behaviour changed (all 756 earlier tests pass as they were). Decisions with Haavard. (1) Dark navy base, replacing the earlier "light theme, colours only" decision (CLAUDE.md "Already decided"; Haavard changes that line himself). (2) Six colours that each always mean something: navy (page), off-white (text), one blue accent (the company, anything interactive), mint green (up / above the market price), vermilion red (down / below it), grey (secondary: peers, history, captions); cards and borders are two tints of the navy, not extra colours. (3) Colour is never the only signal: green and red differ clearly in lightness (contrast ratio 1.7, checked), and from Phase 2 anything up or down also carries an arrow or sign. Every text colour is checked for 4.5 contrast (the web accessibility standard) on the page and on the cards, in `test_theme.py`. (4) Two files hold the palette because Streamlit reads its theme from `.streamlit/config.toml` and cannot import Python: `theme.py` holds the colours as Python constants for charts and cards, and a test fails if the two disagree. New file `theme.py` (and `test_theme.py`): the palette, the card CSS (rounded corners, thin border, soft shadow, a phone version), `readable_text_on` (off-white or navy, whichever reads better on a coloured cell), and `money_short` ($1.2B), which is for the new cards and charts only. (5) Existing number formats (`$23,769m`, `23.4%`) stay, so the existing tests still check what they always checked; only the new visuals use the short style. (6) Font: Inter, loaded by the reader's own browser from Google Fonts, with the browser's sans-serif as the fallback; nothing about the reader or the company is sent. (7) The card CSS is fixed text in `theme.py`, applied with `st.html`; nothing from a company or a reader goes into it (tested). (8) The heatmap tint moved from white-based to card-based: the market price keeps the card colour, and the strongest tint is capped at 0.4 because at 0.6 the text on the mid-green and red cells fell below 4.5 contrast; Phase 3 replaces this table with an interactive chart anyway. (9) Plotly is not added yet: it comes in Phase 3, with the reason given then (rule 7), and the Plotly template goes into `theme.py` at that point. (10) Language stays English. Checked by eye on desktop and phone width, locally; the big card numbers were made a little smaller (`metricValueFontSize`) after "$307.59" was cut off in a narrow window.

## 2026-11-20 — The "answer first" header: verdict, four cards, sparkline (redesign, Phase 2 of 5)

Phase 2 of Haavard's redesign: the top of the page gives the conclusion before any section, as an analyst dashboard does. Decisions with Haavard. (1) Verdict from the DCF upside alone (more than +15% undervalued, more than -15% overvalued, exactly the limit is fair, no DCF is NO VERDICT); the alternative, judging the average of the DCF and the multiples, would have been a new modelling choice and was not taken. The limit is `VERDICT_THRESHOLD` in `assumptions.py`, chosen as a common margin-of-safety rule of thumb; `valuation.verdict` is a screening rule with no workbook cell, like the peer flags. The badge says in words what it rests on and that it is not advice, because a one-word verdict from a learning project must not read as a recommendation. (2) Four cards: current price, DCF value per share, upside (an arrow, a sign and the up or down colour, so colour is never the only signal), and the middle of the multiples prices; a card with no number says "Not available" in small grey text, so a gap never looks like a result. (3) A ticker badge instead of a logo: Yahoo gives no logo, and the alternative, the company's website icon from Google's favicon service, would have told Google the company's website and been sometimes blurry. (4) Plotly 7.1.0 is a new pinned dependency (guard rail 7: Haavard agreed to it first). Why: Streamlit's built-in charts cannot hide axes or show a hover with a date, and Phase 3's football field, waterfall and heatmaps need it anyway. It was released on 15 Sep 2026 and is the version tested; it installs from `requirements.txt` on Streamlit Cloud. The shared Plotly look (transparent, off-white Inter text, hover in the card colours) is `theme.style_figure`. (5) The price history is Yahoo's daily closes for a year, converted at the share price's rate, remembered for 15 minutes (`LIVE_DATA_CACHE_SECONDS`), left alone while Yahoo is cooling down; if it cannot be had, the chart is simply left out and the rest of the header stays. (6) The header is HTML written by small functions in `theme.py`, and every piece of text from outside (the company name from Yahoo) is escaped first, tested with a name containing a script tag. The cards wrap on a phone (a 2 by 2 grid at 375 px). (7) The old line "Adobe Inc. (ADBE)" under the title is gone because the header shows the name; two assertions that looked for it now look in the header. The DCF section further down repeats the price, DCF price and upside as cards: left for Phase 5, which removes the duplicates. (8) On Haavard's request (a message while this phase was being built) the two sensitivity tables are redesigned in Phase 3. He chose to show the upside or downside in percent in each cell and to mark where today's market price sits, and wants them to look more professional. No valuation logic changed. No new files.

## 2026-11-20 — The football field and charts that explain the DCF (redesign, Phase 3a of 5)

Phase 3 of Haavard's redesign (the charts) is big, so it is two pull requests: this one (3a, the charts about the DCF and the valuation methods) and the next (3b, the two sensitivity tables as heatmaps and the peer charts). Decisions with Haavard. (1) The football field is the main chart, placed under the header before the DCF section: one bar per method, a tick at the middle, a dashed line at the market price, and a sentence that says what it shows (how many methods have a middle value above the price). (2) Each multiples bar covers the middle half of the peers (25th to 75th percentile), not the lowest to highest peer, so one extreme peer cannot stretch a bar across the chart; built Excel-first (`Multiples` rows 80-89, `QUARTILE`), and `statistics.quantiles` with the inclusive method reproduces Excel's numbers. Even so Synopsys's P/E of 82.6x lifts Adobe's P/E bar to $780, which is honest and shown. (3) The DCF bar covers the lowest to highest price in the WACC and terminal growth table, as in Haavard's brief, rather than the bear to bull scenarios; it is read from the same table the heatmap uses, so in 3b a wider WACC axis widens the bar. If the table cannot be worked out (a very low WACC) the bar is left out and the page says why, and when nothing at all is left to draw the section does not appear. (4) A 52-week row (the lowest and highest close of the year, from the price history already fetched for the header) was added as the usual first row of a football field; it is data, not a model, so it has no workbook cell. (5) Colours mean something: the DCF bar is the accent (the model's own answer), the peers' ranges and the 52-week range are grey (comparison and context), the white tick is the middle value; in the waterfall blue adds value, red takes it away and white bars are the totals; in the cash-flow chart grey is reported history, blue is the forecast and the white line is the operating margin; in the ring the terminal slice is blue and turns red above the existing 75% limit (`TERMINAL_VALUE_SHARE_WARNING`). (6) The two old Streamlit bar charts under "Behind the number" were replaced, not kept beside the new ones, so nothing is drawn twice; the section keeps its name and the caption under it. (7) The cash-flow chart puts reported free cash flow next to the model's, which are not built the same way (reported adds back share-based pay), and a caption says so. (8) The DCF row is labelled just "DCF" because the longer label was cut off on a phone; the caption explains what the blue bar covers. (9) Every chart gets one sentence that says what it shows, built from numbers the page already has (`football_field_headline`, `waterfall_headline`, `cash_flow_headline`); dollar signs in them are escaped so Streamlit does not read a formula. (10) No new dependency (Plotly came in Phase 2), no new file. Checked by eye in a browser on desktop (Adobe) and phone width.

## 2026-11-21 — The sensitivity heatmaps and the peer charts (redesign, Phase 3b of 5)

The second half of Phase 3. Haavard said the sensitivity tables were not much use as they were ("make them look different/better") and picked, from my list, showing the upside in percent in every cell and marking where the market price sits. Decisions with Haavard. (1) Each table is a heatmap: the price and the upside with an arrow and a sign in every cell, coloured around the market price (the card colour at it, green above, red below, capped at a 50% gap so the text stays readable), a dashed line along the combinations where the model equals the market price (what the market is pricing in), and a blue frame on the base case. A sentence above each says how many combinations are above the market price. (2) The exact prices stay available in a closed "Show the numbers as a table" box, so nothing is lost and the existing tests, which read those tables, keep checking the same figures. (3) The WACC axis is 7 rows, 3 points either way in 1-point steps, instead of the workbook's 5 rows of half a point, so a high-beta company (NVIDIA, 13.3%) can be seen at 10-11%. The extra rows are not in the workbook; they use the same function the workbook's table is checked against. (4) A pairing whose growth rate is at or above its WACC has no answer. A wider axis makes that likely (Pfizer's 6.4% less 3 points is below 3.5%), and failing the whole table would have been worse than before, so such cells stay blank and the rest is drawn (`blank_impossible`); the page only says "this table cannot be drawn" when no pairing has an answer. One test that expected the old all-or-nothing behaviour was rewritten on purpose to say what the page now does. (5) Correction to what I told Haavard: I said the football field's DCF bar would widen with the heatmap. Checked on real companies, with the wider axis it becomes absurd for a low-WACC one (Coca-Cola $24 to $450), so the bar keeps the workbook's range (the WACC a point either way, `FOOTBALL_FIELD_WACC_OFFSETS`), which also keeps it matching `Multiples` F87 and G87. (6) Peer bars: one multiple at a time chosen with a switch (EV/EBITDA to start), highest at the top, the company in the accent colour, the peers grey, a dashed median line, a sentence on whether the company is below or above the median; the alternative, five small charts, would be cramped on a phone. (7) Peer scatter: EV/EBITDA against operating margin, not against revenue growth as the brief asked, because every peer has a margin stored (Adobe's frozen peers and the Financial Modeling Prep backup have no growth); the sentence says whether the company is cheaper or dearer than the typical peer and more or less profitable, and the wording is about what the chart shows, not what to do. (8) No new dependency and no new file. Checked by eye in a browser on NVIDIA.

## 2026-11-21 — Tabs, a grouped overview, an Explanations tab and sidebar headings (redesign, Phase 4a of 5)

Phase 4 (layout) is two pull requests: this one (4a, the layout) and the next (4b, a ? help on every multiple and chart, which needs Haavard's own glossary wording for P/S and forward P/E). Decisions with Haavard. (1) The page keeps the answer-first header, the source note and any one-off adjustment note above the tabs, where they are always visible, and puts everything else in five tabs in the order of his brief: Overview (football field, overview numbers, history, news and management), DCF (the DCF cards, what the market implies, scenarios, assumptions, the WACC build, the charts behind the number), Multiples (price boxes, peer charts, peer table), Sensitivity (both heatmaps) and Explanations. The footer stays below the tabs. (2) A company whose DCF cannot be built gets only the Overview tab (with the reason on top) and the Explanations tab, since the other three have nothing to show. (3) The overview is grouped by what the numbers say, from Haavard's idea: what the market pays (EV/Sales, EV/EBITDA, P/E, P/S, forward P/E), growth and profitability (revenue growth, operating margin, ROIC) and cash, debt and shareholders (free cash flow yield, net debt over EBITDA, interest cover, cash conversion, share count change). P/S and forward P/E were already worked out for the peer table and are now shown here too. Rows have at most three cards: with five across the labels were cut off or broke in the middle of a word on a laptop-sized window. Metric labels may wrap onto a second line rather than end in dots. The help text of the two new cards is a plain placeholder from Claude until Haavard writes his glossary wording in 4b. (4) The Explanations tab lists every term of the glossary (`explanations.py`) once, under the section where it first appears, and any term that is in no section is added at the end under "More terms", so a new glossary entry can never be missing from the tab. The closed "What do these terms mean?" boxes stay for now and are removed in 4b, once every multiple and chart has its own ? (Haavard chose to remove them). (5) The sidebar has four headings, Company, Assumptions, Peers and One-off items; "Change the assumptions" became "Assumptions". (6) Tests: 13 tests found the peer table as the last table on the page, which depends on layout; they now find it by its columns. Two order checks were updated on purpose (the Overview tab comes before the DCF tab, and news is the last section of the Overview tab rather than of the whole page). Nothing else in the old tests changed, and a check that moves one section into the wrong tab confirms the new layout tests fail when they should. (7) Charts in tabs that are not open size correctly when the tab is opened (checked in a browser for the Sensitivity and DCF tabs); on a phone the tab bar scrolls sideways. The football field's first label was shortened to "52-week" because its first character was cut off on a phone. No valuation logic changed, no new dependency, no new file.

## 2026-11-21 — A ? on every multiple, card and chart; the old glossary boxes removed (redesign, Phase 4b of 5)

The second half of Phase 4. Haavard wanted to be able to check what any number or chart means, as he can on the overview. Decisions with Haavard. (1) A ? sits next to the label of every card and price box, on the headline of every chart, and on the price chart's caption. The header's cards and badge are custom HTML, so their ? shows the browser's own tooltip; everything else uses Streamlit's help. (2) One source for the text: `help_text(key)` in `explanations.py` gives the glossary's explanation when the key is a glossary term (so a ? shows Haavard's own wording, and the Explanations tab shows the same), and otherwise the text in `HELP_TEXTS`. A mistyped key is an error rather than an empty tooltip, tests check that every key the app asks for exists and that no help text is unused, and that none contains a dollar sign (Streamlit could read it as a formula). (3) P/S and forward P/E are in the glossary in Haavard's exact words, copied from his message into `docs/glossary.md` (the file his tests compare against); he can edit them there. The five overview multiples now show the glossary wording instead of the shorter notes they had. (4) The texts for cards and charts that have no glossary entry (how to read the football field, the waterfall, the heatmaps and the rest) were drafted by Claude from Haavard's own answers (for example his words for the dashed line, the frame and the scatter) and are for him to review; they are not glossary entries and are not checked against `docs/glossary.md`. The model's fixed limits they mention (the verdict's 15%, the ring's 75%, the football field's one point and 1.5% to 3.5%) are filled in from `assumptions.py`, so they cannot go stale. (5) The closed "What do these terms mean?" box under each section is removed, as Haavard chose, since the ? and the Explanations tab cover it; the Explanations tab gets a "Reading the page" section with the same help texts. (6) The ? beside the header's "Upside / downside" label wraps onto a line of its own in a narrow card; harmless, left as is. No valuation logic changed, no new dependency, no new file.

## 2026-11-21 — Polish: loading messages, a helpful not-found page, no doubled cards, History charts, sources (redesign, Phase 5 of 5)

The last phase of the redesign. It began with a review of the whole app, tab by tab, which found what was doubled (the DCF tab repeated three of the header's cards, "What the market price implies" repeated the market price, and the verdict explanation under the name repeated the badge's ?), what was unstyled (the two History charts, the not-found page), what was missing (any loading indicator, and where the numbers come from) and what was loud (the big yellow caveat). Decisions with Haavard. (1) Two loading messages: "Loading NVDA..." while the company and its suggested peers are fetched, and "Loading the history and the last twelve months..." under the header while those are; both only show when something is really being fetched, because the results are remembered. (2) The not-found page keeps its message exactly and adds a card of things to check (the ticker is the short code, not the name: Apple is AAPL; shares listed elsewhere need an exchange ending such as AKER.OL; a few tickers to try, `EXAMPLE_TICKERS`). When the problem is the data source and not the ticker (`SourceUnavailable`) it says so instead and tells the reader to wait; the text the reader typed is escaped. The alternative, keeping the message alone in a nicer layout, was not taken. (3) The DCF tab keeps the DCF price and the WACC, and gains the terminal growth rate in use; the market price and the upside are in the header only. The implied-figures section keeps its two cards and its sentences, which already name the market price. 11 old tests were repointed: eight read the "Market price" card (the header's "Current price" says the same), two unpacked the old warning box, one checked the old verdict wording; none was loosened. (4) The "Starting point, not a forecast" caveat stays above the tabs, where it is seen next to the verdict, but as a shorter, calmer blue note instead of the yellow warning (Haavard chose this over moving it into the DCF tab). (5) The two History charts are Plotly in the same style as the others (blue revenue and operating margin, grey reported free cash flow and free cash flow margin), each with a headline sentence built from the first and last years that have figures, and a ? whose text is in `HELP_TEXTS`. (6) Every page, including the not-found page and the one for a company with no DCF, ends with a sources line and then the not-advice note (`draw_footer`): Yahoo Finance with Financial Modeling Prep as a backup, Damodaran of 1 Nov 2026 for the risk-free rate and the equity risk premium (the WACC table says the same, and a test keeps the two in step), and Adobe's FY2025 10-K. (7) The browser tab has a small chart icon. (8) Left alone on purpose: the closed caption under the charts that repeats the enterprise value and the terminal value share in words (a test and a caution depend on it), and the native tables, which follow the theme. No valuation logic changed, no new dependency, no new file.

## 2026-11-21 — Searching for a company by name

Haavard's idea (20 Nov 2026), after seeing how Nordnet's search lists several matching companies as you type: he had just typed "appl" and got an error. Decisions with Haavard. (1) Two places: a "Search by company name" box in the sidebar under the ticker box (a name typed there lists the matches as buttons), and "Did you mean one of these?" on the not-found page for whatever was typed in the ticker box. The alternatives, only the error page or only the sidebar box, were not taken. (2) The matches come from Yahoo Finance's own free search, which already ranks them (typing "appl" puts Apple first). It also returns futures, funds and foreign copies of the same share, so only company shares are kept, a ticker appears once, and at most 6 are listed (`SEARCH_RESULTS_SHOWN`; 15 are asked for, `SEARCH_MATCHES_ASKED`, because many are dropped). Foreign listings stay, with their exchange shown next to the ticker, because the app already values them (Aker on Oslo, converted to dollars) and the exchange tells NASDAQ from Frankfurt; the alternative, US exchanges only, would have hidden them. A search needs at least 2 characters (`SEARCH_MIN_CHARACTERS`). (3) Each match shows the name, the ticker and the exchange, not a price or a day change as Nordnet does: a price for every match would cost one Yahoo request each, and Yahoo sometimes limits the app's shared server. (4) Clicking a match fills the ticker box and clears the search box, in a callback that runs before the page is drawn again (the one moment Streamlit lets a box's value be set); the ticker box therefore has a key and no longer a default value argument, and starts at Adobe through the session state. (5) The search behaves like every other Yahoo call: remembered for 15 minutes, left alone while Yahoo is cooling down, and if it fails the sidebar says "The search is not available right now. Type the ticker instead." and the not-found page simply shows no suggestions; it never stops the page. When the problem is the data source and not the ticker, the not-found page does not search. (6) Names, tickers and exchanges come from Yahoo, so they are shown as markdown-safe text (the same escaping as the news headlines), and what the reader typed is escaped in the "No company found" line. No valuation logic changed, no new dependency, no new file.

## 2026-11-21 — The analyst view: what other analysts say (instead of a thesis page)

Haavard stopped the thesis page (his own reasons boxes and a Markdown download) before any code was kept: if there is a thesis he wants someone else to write it, or a place that updates with analysts' views. Full written analyst reports are paid and copyrighted, so they cannot be pulled in; what Yahoo Finance gives for free, and updates, is the consensus: a rating, the number of analysts, how many give each rating, and price targets (low, mean, median, high). Decisions with Haavard. (1) A section "Analyst view" on the Overview tab, under the football field (the alternative, its own tab, would have made the football-field bar point at a tab to open): three cards (consensus rating with the number of analysts, mean price target with how far it is from today's price, the range of targets), a one-bar split of buy, hold and sell, and one sentence that says it and compares the model's DCF value with the target. (2) The mean target is used for the card and for the tick on the football field, as most sources quote it; the full range is the bar, and the median is available but not shown. (3) The split is three groups, not five: strong buy and buy together in the up colour, hold in grey, sell and strong sell together in the down colour, with the five exact counts on hover, and the words and numbers on the bar, so the page keeps its six colours and colour is never the only signal. (4) A new grey "Analysts" bar on the football field, between the 52-week range and the DCF. It is not counted as a valuation method in the headline ("trades below the middle value of N methods"): the analysts' targets are other people's opinions, not a way of valuing the company. (5) The targets are in the currency the share trades in, so they are converted to dollars at the same rate as the share price (checked on Aker in kroner and Shell in pence); the counts are not money and are not converted. (6) Coverage differs: a company with a few analysts works (Aker has 4), a company with none says "There is no analyst coverage of ... on Yahoo Finance.", a part Yahoo cannot give (the targets, say) leaves the others in place, and only when none of its three answers can be had does the section say it is not available right now; the page never stops. A company whose DCF cannot be built still gets the section, without the DCF sentence. The lookup is remembered for 15 minutes and leaves Yahoo alone while it is cooling down, like the others. (7) Honest wording: the section and the ? say these are other analysts' opinions, not this app's advice, that targets are set about a year ahead and tend to run optimistic, so they are a comparison for the model. (8) No Excel step: nothing here is a model of ours; like the 52-week range, the analysts' bar is data. (9) A card value with two dollar signs ("$140 to $373") was read by Streamlit as a maths formula, so the range is written with one ("$140 – 373": whole dollars from 100 up, cents below), and a test keeps every analyst card to one dollar sign at most. No new dependency, no new file.

## 2026-11-21 — Macro backdrop: three FRED numbers, context only

Haavard wanted the important macro factors on the page next to the news (roadmap #11 part 2). Decisions. (1) Source: FRED, the Federal Reserve Bank of St. Louis, which is free and official; it needs a free key, kept like the Financial Modeling Prep key (Secrets on Streamlit Cloud, git-ignored `.streamlit/secrets.toml`, copied into the environment by `bridge_fred_key`, never printed, never in an error message). Haavard put the key in Streamlit Cloud's Secrets only, so it was not tested against the real service on this computer; the code follows FRED's documented answer format and the first real check is the live app. (2) Which numbers: the 10-year Treasury yield (it is where the cost of equity starts), the Fed funds rate and US inflation over twelve months; three, because each has a plain link to a valuation and more would turn into a dashboard. No unemployment or oil for now. (3) Context only: nothing in the DCF uses them, and the WACC's risk-free rate is still typed in from Damodaran; a comparison of that with today's yield is listed as an idea in `docs/status.md`, not built. (4) Honest limits: all three are US numbers, so the page says a company living on another country's rates (Aker, Norway) is moved more by those; inflation is monthly, so it is dated by month. (5) Placement and failure: last on the Overview tab, also for a company whose DCF cannot be built; remembered for 6 hours; one number failing leaves the other two, and no key or no answer makes the section say so without touching the rest of the page. (6) Three existing layout tests that list the Overview tab's sections were updated on purpose, since it has one more. No new dependency (`requests` was already pinned), no new files. No maths, so no Excel step.

## 2026-11-21 — The big three, part 1: a shareable link

Haavard asked for one larger pull request with several additions (a live risk-free option, a Compare tab and a shareable link), built as one branch with one commit per idea so each can be reviewed, and dropped, alone. This is the first commit. Decisions. (1) No account and no database: the view lives in the page's address (`st.query_params`), so a link works for anyone and Phase 7's Supabase is not needed. (2) What it holds, as chosen with Haavard: the company, the two shift sliders, terminal growth, the typed-in WACC, the one-off amount and the peers; not the scenario boxes. (3) Only settings that differ from their usual value are written, so the default page has a clean address. (4) The address is read once per visit, before the boxes are drawn (a box's value may only be set then), and is rewritten after every run, so what a reader does later is never undone. (5) Safety: an address is typed by anyone, so every value is checked (plain number, inside the slider's range, snapped to its step; tickers and peer lists limited to letters, digits and a few symbols, with a length limit); anything else is ignored and that setting starts at its usual value. The limits are named in `assumptions.py` (`LINK_*`). Nothing from an address is drawn as HTML. (6) Known noise: a linked visit logs one line in the server log from Streamlit about setting a box's value and its default together; it does not reach the reader. The sliders and the WACC tick box now have keys (`GROWTH_KEY` and the others). No maths, so no Excel step. No new files, no new dependency.

## 2026-11-21 — The big three, part 2: a Compare tab

Second commit of the larger pull request. Decisions. (1) A new tab, "Compare" (before Explanations), as chosen with Haavard, instead of a section on the Overview: the existing tabs stay untouched. It only exists when the first company has a DCF, because the comparison leans on the first company's valuation. (2) Fairness: the same sliders, terminal growth and, when set, typed-in WACC apply to both companies, so a "what if growth is 1.5 points higher" is asked of both; a typed-in WACC applied to both is the reader's own choice, and the page says so. Each company keeps its own figures, beta, cost of debt and peers. The second company uses the peers Yahoo suggests (there is no sidebar box for it) and has no one-off adjustment. (3) The chart measures each method against its own company's market price, because dollar prices of a $60 and a $240 stock cannot sit on one axis; blue is the first company and off-white the second, with the numbers written on the bars. (4) Margin, growth, P/E, EV/EBITDA and free cash flow yield are from the last full fiscal year for both, so they are comparable even though the Overview shows the first company's last twelve months; the rows say "last year". (5) A second company that lost money still gets a column with "Not available" in the DCF rows and the reason under the table, instead of an error that hides the first company. (6) No new maths: everything is `run_full_dcf`, `run_multiples` and `stock_overview` from `valuation.py`, so there is no Excel step, and the tests check each column against the page that same company gets when typed in on its own. No new files, no new dependency.

## 2026-11-21 — The big three, part 3: an optional live risk-free rate

Third commit of the larger pull request. Haavard built the check in Excel first (the Excel-first rule): with `WACC!C8` typed as 4.50% the workbook gives WACC 10.1812% and a price of $336.1776, and Python reproduces both exactly, so the maths needed no new formula, only a different input. Decisions. (1) Opt-in, off by default: the page's headline numbers, the Excel match and every existing test stay on Damodaran's typed-in rate unless the reader ticks the box. (2) The rate is today's 10-year US Treasury yield from FRED, the macro backdrop's first number, so it adds no new data source or key. (3) It goes in as the company's risk-free rate before anything is built from it, so the DCF, scenarios, heatmaps, the WACC table and the Compare tab's second company all agree; a cost of debt that was itself estimated from the risk-free rate is redone with it, one from the debt notes is not. (4) Honest limits, shown in the sidebar when ticked: Damodaran's 4.41% equity risk premium was calculated with his own rate, so swapping only the risk-free rate is a little inconsistent (a consistent version would also need a new premium, which is not available free); and the rate is a US one for every company, as the typed-in one always was. (5) A typed-in WACC still replaces the WACC outright. (6) If FRED cannot give the yield, the sidebar says so and the model's own rate is used instead of stopping the page. (7) The tick box is part of the shareable link. (8) The macro section's caption no longer says the numbers are never an input, but "unless you tick" the box. No new files, no new dependency.


## 2026-11-23 — Cream on dark: the redesign's colours and type (step 5, pull request 1 of 6)

Haavard asked for a second, deeper redesign to make the site look like a premium financial product (trustworthy, sharp, calm; "a private bank or a luxury watch brand rather than a tech startup"), in six steps: understand the app, audit the UI, research the best fintech products, design it in Claude Design, build it, and never break the logic. Steps 1 to 4 ran on 23 Nov 2026 and Haavard approved the design canvas ("Valuation Lab redesign" in Claude Design) with the note that it "could look even more professional". The build is split into six pull requests, one idea each: colours and type (this one), header with the hero number and the slider strip, one number formatter and one chart template, the tabs, the empty and fallback states, and the phone layout. Decisions. (1) The navy palette is replaced by cream on dark brown: a warm near-black page (`CANVAS` #0F0D0B), cream text (#F3EDE2), a softer sand for body text, a warm taupe for labels (kept under the name `GREY` so `app.py` hardly changes), one brass accent (#D4B27A) that still means "this company, or something you can touch", a muted sage for up and a muted terracotta for down. Cards, hover, lines and peer bars are five tints of the same brown, getting lighter step by step, so nothing is a cold grey (tested: every tint has more red than green and more green than blue). (2) Two colours differ slightly from the mockup, to keep the existing accessibility checks rather than loosen them: the mockup's sage and terracotta were almost equally light (contrast 1.08 between them), so the sage was lifted to #9CC497 and the terracotta deepened to #D07D67 (1.58, the test asks for 1.5); and the card colour moved from #1A1612 to #1D1915 so cards still stand out from the page (1.11, the test asks for 1.1 to 1.5). Every text colour, the 11 px labels included, reads at 4.5 or more on the page, on a card and on a hovered row. (3) No shadows: one 1 px line around every card, and depth comes from the surface steps. The test that asked for a shadow now asks for the line and for no shadow. (4) Tabular figures on the whole page, so digits are all the same width and columns of numbers line up; Streamlit has no setting for this, so it is one CSS rule in `theme.py`. (5) Inter in two weights only, 400 and 500 (`headingFontWeights`, `metricValueFontWeight`, and only those two are downloaded); size and colour do the ranking, so nothing is bold. Small labels become 11 px capitals with wide spacing. (6) Corners: 6 px on boxes and buttons (`baseRadius`, new `INPUT_RADIUS`), 10 px on cards (`CARD_RADIUS`). (7) A 2 px brass ring shows keyboard focus and is never removed; colours change on hover in 120 ms. (8) The hover label of every chart sits on the raised surface with the strong line. (9) Help texts and captions that named the accent "blue" now say "gold", and "white" ticks and bars say "cream", so the words match the page; the one test that read "blue frame" now reads "gold frame". No valuation logic changed, no new dependency. One new file, `lessons.md` (see the next paragraph).

## 2026-11-23 — A lessons file for Haavard's feedback

Haavard's project rules ask for his feedback to be logged in `lessons.md`, and for a mistake that happens twice to become a rule or an automated check. It is a new file in the repository's root, next to `LEARNING.md`, because it belongs to the same family of notes but is written by Claude (`LEARNING.md` stays Haavard's alone). Each entry is dated and says what Haavard said, what it means for the work, and whether it has become a rule or a test. CLAUDE.md's folder table does not list it yet; that row is Haavard's to add.

## 2026-11-23 — One large number, and the sliders in a strip under it (step 5, pull request 2 of 6)

The second step of the redesign build: the top of the page. The research (step 3) found that the best financial products lead with one number and keep the rest quiet, and Haavard chose (23 Nov 2026) to move the sliders out of the sidebar into a strip under the header, as the design canvas shows. Decisions. (1) The header now has a thin top bar with the app's name and a small mark, then the company's name, ticker and verdict badge, then one large number, the DCF value per share at 56 px, with the upside or downside beside it, and the market price and the multiples value to the right as quieter numbers divided by thin lines. The four numbers are the same as before, only their sizes changed; the large one comes first in the page's order, so the two tests that read the cards' order were updated to the new order. A faint brass glow (8% opacity) sits behind the large number only. (2) `kpi_card_html` takes a `size` ("hero", "change", "stat") and `header_html` takes `side_cards`; without them both work as before. (3) The three sliders sit side by side in one bordered strip under the header; the WACC tick box, the WACC slider and the live risk-free tick box are behind a "WACC and rates" button (a Streamlit popover), because they are changed less often. The header is drawn into a space kept above the strip (`st.container`), because the sliders must be read before the numbers in the header can be worked out. (4) The slider labels are shorter ("Revenue growth, every year"); their ? still says exactly what they do. (5) The sidebar keeps the ticker box, the name search, Scenarios, Peers and One-off items for now; the tests that looked for the sliders and the WACC boxes in the sidebar now look for them on the page, and the sidebar headings test lists the headings left there. (6) On the "could not value" page the strip is hidden, not removed, so the sliders keep their settings for the next company. (7) Streamlit strips inline SVG from `st.html`, so the mark is drawn with CSS. (8) CLAUDE.md now says Claude merges a pull request once its tests pass on GitHub, as Haavard chose on 23 Nov 2026. No valuation logic changed, no new dependency, no new file.

## 2026-11-23 — True minus signs and one chart template (step 5, pull request 3 of 6)

The research (step 3) found that trustworthy financial products write every number by one rule, and that their charts share one quiet look. Decisions. (1) Negative numbers use the true minus sign (−, Unicode U+2212) instead of the short hyphen: it is as wide as a plus sign and the digits, so signed numbers line up in a column (with the tabular figures from pull request 1), and it is how finance is typeset. `theme.MINUS` and `theme.with_true_minus` hold it, and the page's shared formatters use them: `dollars`, `percent`, `precise_percent`, `points_text`, `millions_text`, the shift labels of the margin and growth table, `change_text` and `money_short`. Plotly's own axes and hovers already wrote it this way, so the charts and the text now agree. The tests that wrote out an expected negative number with a hyphen (29 strings in 19 tests of `test_app.py`, 4 in `test_theme.py`) now expect the true minus; the numbers they check are unchanged. Typed-in boxes and sliders keep the browser's own hyphen, since a reader types it. (2) One Plotly template (`theme.CHART_TEMPLATE`, applied by `style_figure`): 11 px axis labels in the label colour, thin gridlines in the line colour, a stronger axis line, no zero line, and a 12 px hover label on the raised surface. A chart's own settings still win, so a chart that turns its gridlines off keeps them off (tested). (3) Peers and history in charts (football-field bars, peer bars, the scatter's dots, reported free cash flow, the terminal ring's forecast slice) are bronze (`theme.COMPARISON`, #6E6253) instead of the label colour, so the company's brass is the one bright thing in each chart; bronze is 3.3 against the page, above the web standard of 3 for shapes. Lines, and bars with text on them (the analysts' Hold), keep the lighter label colour. The help texts call these bars "brown". The template also turns on `automargin`, so a tick label such as "$100B" is never cut off at the left edge. (4) The free cash flow chart's margin axis showed 37%, 37%, 38% because the margins sit close together and the ticks were rounded to whole percents; it now shows one decimal. No valuation logic changed, no new dependency, no new file.

## 2026-11-23 — The tabs: section labels, finding headlines, quieter tables (step 5, pull request 4 of 6)

The design canvas draws every section the same way: a small quiet label with the section's name, then a 20 px heading that says the finding ("Adobe Inc. trades below the middle value of every valuation method."), then the content, with 72 px between sections. The app already writes a finding sentence under most section names, so this is CSS in `theme.py`, not new text. Decisions. (1) Section names (Streamlit's subheaders, h3) become 13 px capitals in sand with wide spacing, 48 px above each; the paragraph straight after a section name becomes the 20 px heading in cream (a CSS rule that looks for "the element after a section name"); sections without a sentence simply start with their content. (2) Link icons beside headings are hidden. (3) Tabs are quiet in the label colour until chosen; the chosen one is cream with the brass line under it. (4) Plain tables (scenarios, the WACC build, the history) are 13 px with right-aligned numbers, quiet headers, thin lines between rows and a hovered row on the raised surface; the interactive tables (`st.dataframe`) are drawn by Streamlit on a canvas, so only their colours follow the theme. (5) In the waterfall, the totals are light sand instead of cream, so the two big totals no longer outshine the brass steps that build them; the help text says "light sand bars", and the test that reads the totals' colour now reads `SAND`. (6) The base case in the heatmaps' number tables is in the medium weight instead of bold, as the page uses two weights. (7) Closed boxes get a quiet header that lifts on hover, and long captions stay narrow enough to read in one go. No valuation logic changed, no new dependency, no new file.

## 2026-11-23 — Calm notes, empty states and the error page (step 5, pull request 5 of 6)

The design system's states (step 4): "A section with nothing in it is one quiet card with the reason", "the Yahoo fallback becomes a small note, not a yellow banner", and errors are calm. Decisions. (1) The note that says where the figures came from (live from Yahoo, the backup, or the frozen snapshot) and the notes about a company's starting point now sit right under the header, in a box (`SOURCE_NOTE_KEY`) whose notes are small outlined lines with a coloured dot: brass for a warning such as the frozen snapshot, sage for "live", taupe for information. The words are unchanged, so colour is never the only signal, and the tests that read those warnings and captions still find them. (2) Every other note on the page (a terminal-value caution, an estimate) is a calm card on the surface colour with one thin line, instead of Streamlit's bright yellow, blue or red background; only the small icon and the line take the colour of the kind of note, and an error keeps a terracotta line. (3) When a section has nothing to show (the analysts' view, the history, news or the macro numbers are not available), its one-line reason sits in a dashed card under the section's name, and that line is no longer styled as the big heading. Hiding such sections completely, as the canvas suggested, was not done: the reason tells a reader why a part is missing, and several tests check it. (4) The "could not value" page shows the same quiet top bar as every page (`theme.topbar_html`) instead of a large "Valuation Lab" title; a test checks there is no title. No valuation logic changed, no new dependency, no new file.

## 2026-11-23 — The phone layout (step 5, pull request 6 of 6)

The last step of the redesign build, checked at 390 px wide (a common phone width) with the page's own screenshots. Decisions. (1) A 16 px gutter, and 56 px above the content so the app's top bar is never hidden under Streamlit's own bar. (2) The large DCF number (40 px on a phone) and its upside stay side by side; the market price and the multiples value sit in two halves under them. (3) The three sliders stack inside the strip with small gaps, each the full width of the strip, and the "WACC and rates" button takes the full width under them. (4) Sections are 32 px apart instead of 48, and the tabs sit closer together (Streamlit lets them scroll sideways when they do not fit). (5) The faint glow behind the large number is clipped to the header, which had made the page 2 px wider than the screen; the page now never scrolls sideways (checked on the Overview, DCF and Sensitivity tabs). (6) Known limit: the heatmaps are Plotly charts with fixed 12 px text, so on a phone the cells are tight; the exact numbers are in the "Show the numbers as a table" box under each. Listed under "open" in `docs/status.md`. No valuation logic changed, no new dependency, no new file.

## 2026-11-24 — Clearer sensitivity heatmaps (polish A of 7)

Haavard said the live site looked good and asked whether the heatmaps and tables could look better; he chose to do both,
heatmaps first. Decisions. (1) The dashed line where the model equals the market price used to be a smooth contour that
ran straight across the numbers in some cells; it now runs along the cell edges between a price above the market price and
one below it, so every number stays readable (`break_even_edges` in app.py: it only compares the upsides that
`valuation.upside_grid` already worked out, so no valuation maths moved). (2) Each cell has two levels of type: the price
at 13 px in the medium weight and the upside at 11 px under it. The upside stays cream rather than green or red, because a
green or red number on the strongest tints fails the 4.5 contrast check the app holds every text to. (3) Laid out like a
banker's sensitivity table in Excel: the column labels on top, the row title in the top-left corner instead of turned on
its side, and the base case's row and column labels in the gold of its frame. (4) The tint grows with the gap to the power
1.5 (`HEATMAP_TINT_CURVE`), so cells near the market price stay almost the card colour and only the far-off ones stand out;
the strongest tint is unchanged, so the readability test still holds. (5) On a phone, long labels such as
"4.10% (−4 pts)" go on two lines and are never tilted, and the upside shrinks to 10 px so "+127%" fits in its cell. The
upside stays visible rather than moving to the hover, because a phone has no hover.

## 2026-11-24 — One calm style for every table (polish B of 7)

Decisions. (1) Every table is drawn the same way, through `draw_table` in app.py: Streamlit's plain table with lines
between the rows only (`TABLE_BORDER = "horizontal"`), no lines down the columns and no box, the way Stripe and Bloomberg
lay out data. (2) Numbers sit on the right so their decimals line up; the row names sit on the left in sand; headers are
small taupe capitals like the section labels. Streamlit writes its own left alignment into every cell, so theme.py's rules
use `!important`. (3) Colour only where it means something: the scenarios' "vs market price" now reads "▲ +21.5%" in sage
or "▼ −1.3%" in terracotta (the arrow and sign still say it without colour); the company's own row in the peer table is
gold, the colour that means "this company" everywhere; the WACC and the peer median sit under a taupe line in the medium
weight, like a total in a set of accounts. Those two tables sit in named boxes (`theme.WACC_TABLE_KEY`,
`theme.PEER_TABLE_KEY`) so the CSS can find their first and last rows; their last column is words and stays on the left.
(4) The four interactive grids (the assumptions, the two sensitivity number tables, the peers and the comparison) became
plain tables. The grid draws on a canvas, so it can take the page's colours but not its type, lines or alignment. Its one
extra, sorting by a column, did not work well here, because the figures are text ("26.2x") and sorted as words. Nothing
was lost: every figure is still on the page.

## 2026-11-24 — Less grey text: notes behind "How to read this" (polish C of 7)

Most sections ended in two or three grey paragraphs, so the page read like a report with charts in it. Decisions.
(1) A section keeps its finding in front (for example "To justify the market price of $251.47, the market is pricing in
an average operating margin of 30.2%", the WACC sentence, the enterprise value split) and moves its notes on method
(what the colours and lines mean, where the figures come from, what a number leaves out) into a small closed box labelled
"How to read this" (`reading_notes` in app.py, `READING_NOTES_LABEL`). Fifteen sections have one. (2) No text was removed
or reworded, so every explanation is still one click away and every test that reads a caption still finds it. (3) The box
is drawn quieter than the other closed boxes: no frame, a 13 px taupe label that turns sand on hover
(`theme.READING_NOTES_KEY_PREFIX`). (4) Kept in front on purpose: the source note, the footer, warnings and cautions,
"not available" messages, and the line that says the peers were suggested, because those are about trust, not method.

## 2026-11-24 — The multiples tab: answer first, then five even cards (polish D of 7)

The multiples tab showed its seven cards as 3, then 2, then 2, which looked unfinished. Claude had suggested turning the
five multiple prices into one table, but chose cards in the end. Decisions. (1) The answer comes first: "Middle of the five
prices" and "DCF vs multiples" in one row of two. (2) Then the five prices in one even row of five cards, in a named box
(`theme.MULTIPLE_PRICES_KEY`): slimmer padding, slightly tighter label spacing and a 24 px value, every card as tall as the
tallest, and the prices along one line at the bottom even where a label runs to two lines. On a phone they sit two to a
row. (3) Why cards and not a table: each card keeps its own "?" explanation, which was Haavard's idea from 20 Nov 2026 (a
table cell cannot hold one), and the peer table further down already shows the company's multiples against the peer
medians, so a second table would repeat it.

## 2026-11-24 — Search in the top bar, and no sidebar (polish E of 7)

The approved design put the search at the top, and a sidebar is what makes a Streamlit page look like a demo rather
than a product. Haavard said yes to this bigger change on 24 Nov 2026. Decisions. (1) One bar at the top of every page
(`draw_search_bar`, `theme.SEARCH_BAR_KEY`): the app's name and mark on the left, the "Company ticker" box and the
"Search by company name" box beside it, labels as small taupe capitals, one thin line under the row; the matching
companies appear as buttons under it. The app's name left the header, so it is not shown twice; error pages get it from
the bar too. On a phone the name sits on its own line and the two boxes share the next. (2) Scenarios, Peers and One-off
items became buttons beside "WACC and rates", in one row under the sliders (`TOOLS_KEY`); Peers and One-off items appear
only for companies other than Adobe, as before. Each opens a small box with exactly the inputs it had, with the same keys,
so links and saved settings still work. (3) The note on sharing the view (the address holds it) moved to the footer,
above the sources. (4) Every sentence that said "in the sidebar" now says where the box is ("under Peers, beside the
sliders"), and the README says the same. (5) The tests that looked in the sidebar now look on the page, and new tests
check that the sidebar is empty and which buttons are there. No valuation maths changed.

**24 Nov 2026 — Tabs as questions (polish G).** The six tabs had one-word names (Overview, DCF, Multiples, Sensitivity,
Compare, Explanations), which tell a finance reader where things are but not why to open them. They now read as the
questions a valuation answers, in the order an analyst asks them: "Where does the price sit?", "What is it worth?", "What
do peers say?", "How sure are we?", "How does it compare?" and "What do the terms mean?". The names live in one place,
`TAB_LABELS` in `app.py`, keyed by the old short names so the code and tests can still say "the DCF tab". Haavard said yes
to this on 24 Nov 2026. Nothing inside the tabs changed, and no valuation maths changed.

**24 Nov 2026 — Ask Yahoo less often.** On the live app Yahoo was turning the server away: the name search said it was
not available, and BORR fell back to Financial Modeling Prep, whose free plan does not cover it. Streamlit Cloud runs
many apps from shared servers, and Yahoo limits how often one server may ask. Haavard was offered three fixes (save
answers longer, free; a paid FMP plan; both) and chose the free one. Decisions. (1) The name search, the analysts' view,
the one-year price chart and the headlines and officers are remembered for `SLOW_DATA_CACHE_SECONDS` (6 hours) instead
of `LIVE_DATA_CACHE_SECONDS` (15 minutes): company names never change, analysts move their views every few weeks, a
year of daily closes hardly changes within a day, and five headlines a few hours old are fine. (2) The company itself
(its share price) and the peers' multiples keep 15 minutes, because they move with the market and feed the valuation.
(3) After Yahoo says it is busy, the page now leaves it alone for 15 minutes (`YAHOO_COOLDOWN_SECONDS`) instead of 5,
because asking again too soon tends to make the block last longer. This lowers how often Yahoo is asked but cannot
stop a block. A paid FMP plan remains the step after this one. No valuation maths changed.


**24 Nov 2026 — Comparable transactions: the deal figures and how they are used.** Haavard approved the plan on 23 Nov
2026 (five software takeovers, EV / revenue, a section at the bottom of the Multiples tab, Adobe only) and built the
`deals` sheet in the workbook himself. Decisions. (1) **The deals**: Salesforce-Tableau (10 Jun 2019), Salesforce-Slack
(1 Dec 2020), Adobe-Figma (15 Sep 2022, called off Dec 2023), Cisco-Splunk (21 Sep 2023), Synopsys-Ansys (16 Jan 2024).
Broadcom-VMware was left out (the plan's default). (2) **The price is the buyer's own announced figure**, because that is
what the buyer said it paid, including options and share awards that a basic share count misses. Four were announced as
enterprise values and used as they are; Splunk was announced as an equity value, so its debt is added and its cash taken
off (`valuation.deal_enterprise_value`). (3) **Revenue is the last twelve months before the deal**: last full year plus
the quarters reported so far that year minus the same quarters a year earlier, each from the target's own results
release and 10-Q. (4) **Figma** was private and published only its annual recurring revenue (more than $400m by the end
of 2022) and no balance sheet, so its $20bn is used as the enterprise value and its ARR as revenue, flagged
(`revenue_is_run_rate`). (5) **No control premium column**: only the Synopsys filing states a final premium (about 29%),
so the premium is explained with that one example instead of a column with four blanks. (6) The deals sit in
`data.PRECEDENT_DEALS`; all maths is in `valuation.run_precedent_deals`, which reuses the median, quartile and EV
multiple functions the peer multiples use. Sources: Tableau [Salesforce release](https://www.sec.gov/Archives/edgar/data/1108524/000119312519168525/d750397dex991.htm),
[Q4 2018 results](https://www.sec.gov/Archives/edgar/data/1303652/000130365219000004/a991-01q42018.htm),
[10-Q Q1 2019](https://www.sec.gov/Archives/edgar/data/1303652/000130365219000017/a10qq12019.htm); Slack
[Salesforce release](https://www.salesforce.com/news/?p=42879), [Q4 FY20 results](https://www.sec.gov/Archives/edgar/data/1764925/000176492520000250/pressreleaseq4fy20.htm),
[10-Q Q3 FY21](https://www.sec.gov/Archives/edgar/data/1764925/000176492520000652/work-20201031.htm); Figma
[Adobe Rule 425](https://www.sec.gov/Archives/edgar/data/796343/000114036122033504/ny20005310x4_425.htm); Splunk
[Cisco release](https://investor.cisco.com/news/news-details/2023/Cisco-to-Acquire-Splunk-to-Help-Make-Organizations-More-Secure-and-Resilient-in-an-AI-Powered-World/default.aspx),
[Q4 FY23 results](https://www.sec.gov/Archives/edgar/data/1353283/000135328323000007/a1312023ex-991.htm),
[10-Q Q2 FY24](https://www.sec.gov/Archives/edgar/data/1353283/000135328323000034/splk-20230731.htm); Ansys
[Synopsys Rule 425](https://www.sec.gov/Archives/edgar/data/883241/000119312524008603/d720113d425.htm),
[Q4 2022 results](https://www.sec.gov/Archives/edgar/data/1013462/000101346223000012/anssex991-pressrelease2022.htm),
[10-Q Q3 2023](https://www.sec.gov/Archives/edgar/data/1013462/000101346223000055/anss-20230930.htm). Nothing on the
page changes yet; the Multiples section is the next pull request.

**24 Nov 2026 — No precedent deals bar on the football field.** The plan had a "Precedent deals" bar on the Overview's
football field. The deals give Adobe $759 to $1,913 a share, three to seven times the market price, so the bar would
stretch the chart's axis and shrink every other bar to about a quarter of its width. Haavard chose to keep the chart as it
is; the "What buyers paid" section on the Multiples tab shows the deals and explains the gap.

**4 Dec 2026 — Peers are chosen in a box at the top of the peers tab.** Haavard said the peers were hidden: they sat in a
small "Peers" popover beside the sliders, and Adobe could not change its peers at all. Of three mockups he picked A: a
bordered box at the top of the "What do peers say?" tab with one removable tag per peer (`st.multiselect` with
`accept_new_options`, up to `MAX_TYPED_PEERS`), a "Back to suggested" button, and the peer table just below, inside the
box. Because the prices are worked out before the tabs are drawn, `choose_peers` reads the box's value from the session
first (the suggested peers the first time) and `draw_peer_box` draws the box later under the same key. Adobe's peers are
editable too (Haavard's choice): the box starts with the Excel model's four, and while they are unchanged their snapshot
figures are used, so every Excel test still holds. The page's address leaves Adobe's own four out and writes any other
peers as text, as before. The tags are outlined in brass, not filled, so a row of them stays calm. No valuation maths
changed, no new dependency, no new file.

**4 Dec 2026 — Fast growers get ten years and a margin target (step 1 of 2: the maths).** The starting point valued AMD
at about $58 against a market price of about $403: it faded 34% growth to 2.5% in five years and held a 10.7% margin
flat, while chip companies earn about 35% (Damodaran, Jan 2026). The planning thread offered three fixes; Haavard
picked B, a margin target plus a ten-year forecast, on 4 Dec 2026, and built it Excel-first (`starting point` rows
86-102, AMD). Decisions. (1) Only companies other than Adobe that grew more than 15% last year are affected, so Adobe
stays at $305.60 and slow growers keep their five-year starting point. (2) The target is the peers' median margin,
because the page already has it, capped by Damodaran's industry margin so one high-margin peer cannot set an
unrealistic goal. (3) "Raise only" (Haavard's pick, 4 Dec 2026): a fast grower already above its peers, such as
Nvidia, keeps its own margin, so the fix lifts undervalued growers without quietly cutting others. (4) The target is
reached in year 5 and held, the five-year span used by the planning thread. (5) Only Damodaran figures read word for
word from his page are used (Semiconductor 35.33%, Computers/Peripherals 22.48%); the software rows could not be read
reliably, so they are left out rather than guessed, and those companies get the peer median uncapped. (6) This pull
request is the maths only (`is_fast_grower`, `forecast_years`, `target_margin`, `fade_margins` and a margin target in
`starting_point_assumptions`); the page uses it in step 2. No new files, no new dependency.

**4 Dec 2026 — Fast growers get ten years and a margin target (step 2 of 2: the page).** The page now uses step 1's
maths. Decisions. (1) `fast_grower_plan` in `app.py` gathers what the forecast needs (growth, years, last margin, the
peers' median from the peers already on the page, the industry cap) and both the forecast and the note under the title
read it, so they cannot disagree. (2) The industry comes from Yahoo's company profile, which the About card already
fetches and remembers; it is only looked up for a fast grower, so other companies cost no extra request. If Yahoo cannot
give it, the target has no cap. (3) The note under the title says, for a fast grower, how much it grew, that growth now
fades over ten years instead of five, and where the margin goes and why (peers' median, capped at the industry's
Damodaran margin, or staying put when it is already above its peers or there are too few peers). (4) Every sentence and
chart that said "five years", "year 5" or "Years 1-5" now counts the forecast's own years: the price sentence, the
reverse DCF's margin line and its ? text, the waterfall and ring labels, the cash flow headline, the terminal value
caution, the assumptions caption and the table's year rows. The slider hint and the glossary's chart notes no longer
name year 5. (5) Adobe and slow growers are unchanged: Adobe still shows $305.60 against the workbook, and every earlier
test passes unchanged except one helper in `test_app.py` (`dcf_figures`), which now carries its five forecast years
because the caution counts them. (6) The heatmaps, scenarios, slider hints and reverse DCF already worked from the
forecast's own length, so they needed no change. Checked in a browser with a made-up 34%-grower (ten rows, Years 1-10,
"after year 10"), and that the ticker box and the page stay in step when a ticker is typed and changed back. No new
files, no new dependency.

**4 Dec 2026 — The industry cap also works when the figures come from Financial Modeling Prep.** On the live page AMD's
margin target was 57.9% (its peers' median) with "no industry figure to cap it", which gave $244.88. Cause: Yahoo was
blocked, so the figures came from Financial Modeling Prep, but the industry was only ever read from Yahoo's profile,
which failed too; with no industry, no cap applied. Fix: Financial Modeling Prep's profile, which `fetch_fmp_statements`
already fetches, names the industry ("Semiconductors" for AMD), so it now travels with the figures and costs no extra
request; Yahoo's profile is only asked when the figures have no industry. The cap lookup ignores capitals and spaces at
the ends, so the two providers' spellings both match. AMD's target is then 35.33%.

**4 Dec 2026 — A fast grower in an industry with no figure is capped at the highest known industry margin.** Before, such
a company's margin climbed to its peers' median with no cap, which on the live page gave AMD a 57.9% target while its
industry was missing. Haavard chose (decision card, 4 Dec 2026) to cap it at the highest margin in
`INDUSTRY_MARGIN_CAPS` (Damodaran's 35.33% for semiconductors today) rather than leaving it uncapped or holding the margin
flat: undervalued growers still get a lift, and every number on the page stays sourced. The note under the title says the
cap is not the company's own industry's. The workbook's C97 formula is unchanged; only which cap goes into it changes.

## 2026-12-07 — Stay on Streamlit Community Cloud, polish it, and pull the page's glue into one engine first

Haavard asked whether to stay on Streamlit or move to something more professional (a paid host, Reflex, or a FastAPI +
Next.js split), and how far the look can go towards an analyst tool. He chose (decision card, 7 Dec 2026) to stay on free
Streamlit Community Cloud, with the engine first. Why: `valuation.py` and `data.py` import no Streamlit, so the roughly 586
Excel-vs-Python tests survive any platform, while the 553 page and theme tests (`test_app.py`, `test_theme.py`) would have to be
rewritten for a new frontend; a React rewrite means a new language and about 4,100 lines of page code redone, which Haavard
could not yet explain in an interview; and the free option costs $0. Prices read 6-7 Dec 2026 for the alternatives: Fly.io
about $6.70 a month (1 GB), Railway $5 plus $10 per GB of memory, Render $7 (512 MB) or $25 (2 GB), Vercel Hobby $0, Reflex
Cloud custom domains only on Enterprise; Streamlit Community Cloud sleeps after 12 hours without visitors and has no custom
domain. Order agreed: (1) a new `engine.py` with one function that returns every number the page shows, moving the glue
(`apply_beta_choice`, `build_dcf_inputs`, `run_valuation`, `apply_ttm`, `apply_adjustment`, `run_checks`) out of `app.py`
without changing any maths, tested against the workbook ($316.66 with the industry beta, $305.60 with Yahoo's) and with every
page test unchanged; (2) the keep-awake job planned on 25 Nov 2026; (3) design upgrades one pull request at a time (snappier
sliders, home screen, pages instead of tabs, key numbers strip, price chart with ranges and the DCF line, compare up to four,
loading placeholders, terminal-style tables, phone layout, Excel download). A paid host (Fly.io or Railway) is the next step
only if the sleeping screen or Yahoo blocks still hurt; a FastAPI + Next.js frontend only if Haavard later wants to learn web
development, and the engine is its first step too. Not chosen: Reflex and Dash (a full page rewrite for little gain), free
tiers that sleep sooner than Streamlit (Render's free plan after 15 minutes), and count-up number animations. No code changed.

## 2026-12-07 — A new `engine.py` (and `test_engine.py`) between the data and the page

Guard rail 8 asks for a paragraph before any new file. `engine.py` holds the steps that turn a company's figures and the
page's settings into the numbers the page shows: picking the forecast assumptions (Adobe's hand-chosen ones or the
starting point, the fast-grower plan), the beta (industry or Yahoo's) and the cost of debt, gathering the DCF's inputs,
running the DCF, the multiples and the "Does it hold up?" checks through `valuation.py`, the overview and quality numbers,
the last twelve months and the one-off adjustment. These steps used to sit in `app.py` next to the drawing code. They
moved word for word, with no change to the maths: `valuation.py` still does every calculation (guard rail 5), and `engine.py`
only connects it. Why: it was step 1 of the platform decision above, because a file that imports no Streamlit can feed any
future page (a paid host, or a web frontend if Haavard ever wants one) and can be tested without running the page. The few
steps that need the company's industry from its Yahoo profile take the lookup as an argument (`profile_lookup`), so the page
passes in its own remembered lookup and the engine stays free of Streamlit. `app.py` imports the moved names, so the page
and its 477 tests work unchanged. `test_engine.py` checks Adobe's snapshot against the workbook: $316.66 with the industry
beta (WACC sheet C37), $305.60 with Yahoo's beta (valuation C26), the five multiples prices, and that the engine imports
nothing but `assumptions` and `valuation`. Next: one call, `value_company`, that returns everything for the page and the
Compare tab.

**7 Dec 2026 — `engine.py` part 2: one call for the page's numbers.** `value_company(company, sliders...)` returns the DCF
inputs, the DCF, the multiples, the model's own WACC, the reason when no DCF can be built, and the Overview numbers. It is
made of two halves, `value_dcf` and `overview_numbers`, because the page draws its header from the DCF before the history and
the last twelve months have loaded, and the Compare tab needs only the first half. Picking the peers, the one-off amount, the
beta tick box and today's Treasury rate stay in `app.py`, because they read the page's boxes. No maths changed.

**25 Nov 2026 — A GitHub job keeps the live app awake.** Streamlit Community Cloud puts an app to sleep after 12 hours
with no visitors, and the next visitor has to click "Yes, get this app back up!" and wait
([Streamlit docs, "App hibernation"](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)).
Haavard chose to stay on the free Streamlit hosting (plan of 25 Nov 2026), so a new file,
`.github/workflows/keep-awake.yml`, visits the app every 6 hours in a hidden browser and clicks the wake-up button if
it sees one. Why a browser and not a simple web request: the docs only say "simply visit your app", and the wake-up
button and the app itself are drawn by the page, which a plain request never runs. The browser tool, Playwright
(pinned to 1.65.2), is installed only inside the GitHub job, so it is not in `requirements.txt` and the app never loads
it. The job passes only when it finds the app's footer line, so a green run means the app really answered. It also runs
once on any pull request that changes the file, to test it before merging. Limit: GitHub switches off timed jobs in a
public repository after 60 days with no commits
([GitHub docs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows));
if that happens, the Actions tab has a button to switch it back on.

**7 Dec 2026 — Cyclical companies get a capped start, five years and their industry's margin.** Micron's DCF said
$447,722 a share against a market price of about $673, because a single boom year (+256% revenue, 74.6% margin) went
into the fast-grower path, which fades growth over ten years and never lowers a margin. Haavard picked option B (7 Dec
2026, 8/10 in the plan) over A (general guard rails on growth and margin) and C (only flag or hide the result): in a
boom-and-bust industry growth starts at no more than the 15% fast-grower line, fades over five years, and the margin
moves to the industry's Damodaran margin by year 5, up or down. The list of cyclical industries lives in
`assumptions.CYCLICAL_INDUSTRIES`, keyed by Yahoo industry, with a source for each; it starts with Semiconductors (Federal
Reserve FEDS 2006-44). An industry joins only once it has a Damodaran margin in `INDUSTRY_MARGIN_CAPS`. This first step
is the maths only (`is_cyclical`, `cap_starting_growth`, a `growth_ceiling` for `starting_point_assumptions`, and
`fade_margins` fixed for falling margins); the page uses it in the next pull request. The Python tests use values from
the formulas in the Excel steps for rows 104-120. Haavard built the rows (7 Dec 2026) and every cell matches the tests (C108, C109, C113, D119:H119, D120:H120 to 15 decimal places). The list covers every company Yahoo
calls "Semiconductors", not only memory makers (Haavard, decision card, 7 Dec 2026), so AMD and Nvidia change too: on live
data with the industry beta, Micron about $545, AMD about $90 (was $140) and Nvidia about $41 (was $373). Nvidia's own
operating margin fell from 37% to 16% in FY2023, so it has had a bust too.

**7 Dec 2026 — A backstop: a red row when the DCF price is below zero or more than 10 times the market.** Cyclical mode
fixes the one cause we found (Micron's boom year), but other unusual years can break the model too. Haavard chose
(decision card, 7 Dec 2026) to judge the answer rather than one input: below zero, or more than 10 times today's price,
is not a difference of opinion but a model that does not fit. Not chosen: a growth trigger (any forecast year above 50%),
which would miss Intel's negative price, and both together, which adds red rows for little gain. The price is still
shown, with the row saying not to use it, so the reader can see what went wrong.


**7 Dec 2026: Download as Excel, a new export.py and the openpyxl library.** Design upgrade 10 (Haavard: "sounds great",
7 Dec 2026). The workbook is written by a new file, `export.py`, with its tests in a new `test_export.py` (guard rail 8).
It sits apart from app.py because it imports no Streamlit and can be tested on its own, and apart from valuation.py
because it computes nothing the page shows: it writes the page's inputs as numbers and the rest as Excel formulas, so the
reader's Excel does the maths, and a last row checks Excel's price against the page's. It needs `openpyxl==3.1.5` (pinned,
guard rail 7), the standard Python library for writing .xlsx files; pandas would also use it underneath, and a CSV cannot
hold formulas. A test lets LibreOffice work the formulas out when it is installed and checks Adobe's $316.66.

**7 Dec 2026 — Cyclical mode only for chip makers that made a loss in recent years.** Covering every Yahoo
"Semiconductors" company pulled Nvidia's 60.4% margin down to 35.3% and its price to $40.76 against $130.87. Haavard asked
why, and chose (decision card, 7 Dec 2026) to require an operating loss in the company's own last four years of Yahoo
history (`valuation.has_loss_year`), over a 15-point margin swing (Nvidia went 20.7% to 62.4%, so it would still count) and
a typed list of memory makers (needs updating by hand). Live data: Micron $544.97, Nvidia $373.47, AMD $140.02. Known
limits: Nvidia's fast-grower price is 2.9 times its market price, and Micron's FY2023 loss leaves Yahoo's four-year window
in about a year, when it would drop out of cyclical mode unless the window grows.


**7 Dec 2026 — A full-market screener that runs on GitHub, and a first job to prove GitHub can reach Yahoo.** Haavard
asked for his oversold-but-healthy screen to run over the whole market every weekday, not by hand on a short list
(plan thread "Plan full-market stock screener", "go on, lets work on it. take your recomended order", 7 Dec 2026). The
plan is eight pull requests: a probe job, `screen.py` (the maths, no internet), fetching, a nightly job writing results
to a `screener-data` branch (not `main`, so the app does not redeploy every night), a Screener tab, a "Value it" button,
hit-rate maths and a hit-rate panel. Claude's picks, which Haavard's "go" accepted: banks, insurers and REITs are marked
"not tested" in the quality test (their debt and cash flow mean something else), US-listed ADRs are included, the picks
log moves into the repo as `screener/picks.csv`, and Haavard builds an Adobe F-score sheet in Excel before the maths.
This first step adds one new file outside the folder table, `.github/workflows/screener-probe.yml` (guard rail 8). It
runs by hand from the Actions tab and once on its own pull request, saves nothing, and fails if it finds fewer than
1,000 US or 20 Oslo companies, because that would mean a blocked reply rather than the real market. Its script lives
inside the workflow file so no Python file is added before the screen's maths exists. Not chosen: running the screen on
Streamlit's server (Yahoo blocks shared Streamlit servers at times, and a full pass takes about an hour) or a paid data
service (Haavard chose free sources, 7 Dec 2026).

**7 Dec 2026 — The screen's maths goes into valuation.py, not a new screen.py.** The plan named a new `screen.py` for
the price test, the five health checks and the F-score. Guard rail 5 says all maths lives in `valuation.py`, and the rules
win over the plan, so the four functions sit at the end of `valuation.py` and their tests at the end of
`test_valuation.py`. No new file. The F-score is shown beside the five checks but does not decide the pass (Claude's pick:
Haavard's brief lists it without a cut-off; Piotroski's own high group is 8-9 and low group 0-1).

**7 Dec 2026 — The nightly screen: run_screen.py, a weekday job, and a screener-data branch.** Screener step 4. Two new
files outside the folder table (guard rail 8). `run_screen.py` only connects the others: `data.py` fetches the list,
the dollar rate, prices and statements; `engine.screen_market` runs each stock through `valuation.py`'s tests; and
`export.screen_results_csv` writes the file. It is a separate file because the job has no page, and app.py must not
fetch the whole market. `.github/workflows/screener-nightly.yml` runs it at 11:15 UTC on weekdays (5:15 AM Chicago in
winter, 6:15 AM in summer, both before the 6:43 AM morning report) and saves `results.csv`, `summary.json` and
`history/results-<date>.csv` to a `screener-data` branch. Not `main`: a daily commit there would redeploy the app every
morning and bury Haavard's pull requests. Only stocks that pass the price test are saved, with every number, so the hit
rate can later judge the whole method. A pull request that changes the job runs it on 40 stocks and saves nothing.

**8 Dec 2026 — The picks log moves into the repo as screener/picks.csv, scored every weekday.** Screener step 8, as the
plan said (Haavard's "go", 7 Dec 2026). A new folder `screener/` with one file, `picks.csv` (guard rail 8): one line per
pick from the morning report, with its fund and the date and price the hit rate starts from. The four picks of 7 Dec
2026 are carried over from the project files' log (prices checked against Yahoo's closes). In the repo, every change is
a pull request Haavard can read, and the nightly job can read the file. The morning report adds the week's picks in one
small pull request a week, not every day, so `main` (and the live app) does not change daily. The weekday job scores
every pick against its own fund (`engine.score_picks`) and saves `hitrate.json` to `screener-data`; the Screener tab
shows it. Scoring every stock the screen passed, not only the picks, is left for later (see status, "open").

**10 Dec 2026 — One Damodaran table and a map from every Yahoo industry (analyst review fix, PRs 4-5 of the plan)**

The four small lists keyed by Yahoo industry (margin caps, cost of capital, unlevered beta, return on capital) covered
only four of Yahoo's 145 industries, so most companies fell back to their own beta and the WACC. They are replaced by
one table of Damodaran's 94 US industries (January 2026) and one map from each Yahoo industry to a row, both in
`assumptions.py`. Banks, brokers and insurers get no figures, as Damodaran warns their unlevered betas mean little (Visa
would otherwise get a beta of about 0.35). The close calls, chosen by Claude for Haavard to review: Internet Content &
Information to Software (Entertainment), where Damodaran's aggregates put Alphabet and Meta; Consumer Electronics to
Computers/Peripherals, where they put Apple; Travel Services to Hotel/Gaming; Oil & Gas Refining & Marketing to
Oil/Gas (Integrated); Financial Data & Stock Exchanges to Information Services. The "highest industry margin" a fast
grower with no industry gets is now Tobacco's 43.54%, by the same rule (Haavard, 4 Dec 2026). No new files.


**11 Dec 2026 — Nvidia and Meta replace Adobe and Alphabet as home screen examples (overshoot plan, option A)**

After the stable stage (#138) Adobe came out at about 2.2 times its market price and Alphabet at 1.8. The plan found no
fault in the model: the market prices both at about 12 times earnings, and a reverse DCF says Adobe's price needs revenue
to shrink about 9% a year, Alphabet's to grow about 1%, while analysts expect about +5% and +24%. Any global change that
pulls them down also pulls Coca-Cola and McDonald's away from their market prices. So the home screen, which should
show believable examples, offers Nvidia and Meta instead (both checked live, all checks green, within 5% of market),
and the next pull request explains such gaps on the company's own page. Haavard picked this, 11 Dec 2026. No new files.

**11 Dec 2026 — A "market vs model" line when the DCF is far from the market price (overshoot plan, option A)**

Some gaps between the model and the market are not errors to fix but disagreements to explain: Adobe's DCF is 2.2 times
its market price because the market fears AI will shrink it, not because a formula is wrong. Instead of bending the model,
the header now says, for any DCF outside 0.7-1.3 times the market price, what revenue growth today's price implies (the
reverse DCF the DCF tab already had) and where analysts' mean price target sits. The band is the "within about 30%" rule
already used for the home examples. The analyst target is labelled an opinion. The hover note sits in `app.py`, not
`explanations.py`, because every explanation there must match Haavard's own glossary wording. No new files.
