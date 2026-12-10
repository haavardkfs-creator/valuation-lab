# The model

This file is the single source of truth for the finance in this project. The Excel
workbook and the Python code both have to match what is written here. No formula in this
file changes without Haavard saying so first.

Workbook: `excel/valuation-lab.xlsx`

## The company

Adobe Inc. (ADBE). Adobe sells creative software (Photoshop, Illustrator, Premiere) and
digital experience tools. Most revenue comes from subscriptions, which gives steady,
recurring cash flow. It was chosen because its financials are clean and predictable, and it
is not a bank or insurer, so a standard DCF fits.

## Where the numbers come from

Adobe Form 10-K filings, FY2021–FY2025. Page numbers refer to the FY2025 10-K.

- Income statement: 10-K page 48
- Balance sheet: 10-K page 47
- Cash flow statement: 10-K page 51
- Debt details (senior notes and their rates): Note 17, page 82
- Risk-free rate and equity risk premium: Damodaran, implied ERP, 1 Nov 2026
- Beta and share price: Yahoo Finance, 2 Nov 2026
- Peer multiples: Yahoo Finance, Statistics tab, 4 Nov 2026
- When Yahoo is not answering (see `docs/decisions.md`, 20 Nov 2026), the live figures for any company
  come from Financial Modeling Prep instead: the same statement lines, with the share count worked out as
  market value divided by price. Its free plan covers US companies only, and its peers are its own peer
  list, chosen by size, not Yahoo's, chosen by margin and growth. The page says which provider it used.

## The forecast

- Five forecast years: FY2026E to FY2030E. Base year: FY2025.
- Revenue = prior-year revenue × (1 + revenue growth)
- EBIT = revenue × operating margin
- D&A = revenue × D&A %
- Capex = revenue × capex %
- Cash from working capital = revenue × working capital % (positive = cash inflow)
- Tax rate is applied to EBIT (see Free cash flow).

## Free cash flow

- NOPAT = EBIT × (1 − tax rate)
- FCF = NOPAT + D&A − capex + cash from working capital
- Stock-based compensation is not added back. It is treated as a real cost, because it
  dilutes shareholders.

## Discount rate (WACC)

- Cost of equity = risk-free rate + beta × equity risk premium (CAPM)
- After-tax cost of debt = pre-tax cost of debt × (1 − tax rate)
- Market value of equity = share price × shares outstanding
- Debt = current portion of debt + long-term debt (financial debt only, leases excluded)
- Total capital = market value of equity + debt
- Weight of equity = market value of equity ÷ total capital
- Weight of debt = debt ÷ total capital
- WACC = weight of equity × cost of equity + weight of debt × after-tax cost of debt
- WACC is not rounded in the model (10.9266%).

Where each piece comes from:

- Risk-free rate 5.29%: Damodaran, the US Treasury rate used in his implied ERP, 1 Nov 2026
- Beta 1.38: Yahoo Finance, 5Y monthly
- Equity risk premium 4.41%: Damodaran, implied ERP (trailing 12 months, adjusted payout)
- Pre-tax cost of debt 4.16%: weighted average effective rate on the senior notes, FY2025
- Tax rate 18%: the forecast tax rate
- Shares 413m: FY2025 10-K cover page (year-end count, after buybacks)

## Terminal value

- Method: Gordon growth model.
- Discount factor = 1 ÷ (1 + WACC) ^ year number (year 1 = FY2026E … year 5 = FY2030E)
- PV of FCF = FCF × discount factor
- FCF in year 6 = year 5 FCF × (1 + terminal growth rate)
- Terminal value = FCF in year 6 ÷ (WACC − terminal growth rate)
- PV of terminal value = terminal value × year 5 discount factor
- Terminal growth 2.5%: roughly long-run inflation plus a little real growth. No company
  can outgrow the economy forever, and it must stay well below WACC.

Two checks on how far to trust the price (workbook: `valuation` rows 30-32, "Terminal value
checks"). They do not change the price; they say how much of it rests on the far future.
- Terminal value share of enterprise value = PV of terminal value ÷ enterprise value (C19 ÷ C20).
  Adobe: 70.0%.
- WACC minus terminal growth = WACC − terminal growth rate (C8 − C17). Adobe: 8.4 points.
- The page shows the first one under the "What the company is worth today" chart, and a
  yellow caution when the share is above 75% (a rule of thumb: above about that, the price is
  fragile) or the gap is below 4 points (the terminal value becomes very sensitive to small
  changes). The limits are rules of thumb, not part of the valuation maths.

## From enterprise value to a share price

- PV of forecast FCF = sum of PV of FCF, years 1–5
- Enterprise value = PV of forecast FCF + PV of terminal value
- Cash and investments = cash and cash equivalents + short-term investments
- Net debt = debt − cash and investments (negative = more cash than debt)
- Equity value = enterprise value − net debt
- Implied share price = equity value ÷ shares outstanding
- Upside = implied share price ÷ current share price − 1

## Multiples

Peers: Autodesk (ADSK), Intuit (INTU), Salesforce (CRM), Synopsys (SNPS). Multiples are
trailing twelve months, from Yahoo Finance. The peer median is used, not the average, so
one outlier (Synopsys P/E of 82.6x) cannot dominate.

- EBITDA = EBIT + D&A (FY2025)
- EV/Sales: enterprise value = FY2025 revenue × peer median EV/Sales
- EV/EBITDA: enterprise value = FY2025 EBITDA × peer median EV/EBITDA
- For both: equity value = enterprise value − net debt, price = equity value ÷ shares
- P/E: equity value = FY2025 net income × peer median P/E, price = equity value ÷ shares
- P/S (price to sales; workbook: `Multiples` G7:G13 and row 30): equity value = FY2025 revenue × peer
  median P/S, price = equity value ÷ shares. There is no net debt step, unlike EV/Sales: P/S is the
  market value of the shares over sales, so it already is an equity value, like P/E.
- Forward P/E (workbook: `Multiples` rows 68-77 and row 31): price = analysts' estimate of Adobe's earnings
  per share for the next fiscal year (C77, 27.41) × the peers' median forward P/E (D74, 14.25) = $390.59
  (H31). This is already a price per share, so there is no net debt step and no division by the shares.
  The estimate is the analysts' adjusted (non-GAAP) EPS, which leaves out things like share-based pay (Adobe's
  GAAP EPS is 17.91), and the peers' forward P/Es are on the same basis, so forward is only ever compared with
  forward, never with the ordinary P/E.
- The middle price (C35:C37, lowest, highest and median) is taken over all five prices, `H27:H31`. With an
  odd number of prices the median is the middle one; with an even number, the average of the two in the
  middle. P/S and forward P/E were added on 20 Nov 2026; their peer figures are Yahoo's of that day
  ("Price/Sales (ttm)" and "Forward P/E"), while the other three columns are older (11 Apr 2026), as the
  workbook's note in I7 says.
- DCF vs multiples = DCF share price ÷ median multiples share price − 1

Peers with a missing multiple (workbook: `Multiples` rows 41-49, a worked example with Coca-Cola's
peers PepsiCo, Keurig Dr Pepper and Mondelez). A peer does not always have all four multiples: a
loss-making peer has no P/E, and a negative EBITDA gives no real EV/EBITDA. The rule:
- A peer whose multiple is missing, zero or negative is left out of that one multiple only. It
  still counts in the others.
- The peer median is the median of the peers that are left. Excel's `MEDIAN` already skips blank
  cells. In the example Keurig's P/E is blank, so the P/E median is the middle of PepsiCo (18.51x)
  and Mondelez (21.38x), 19.94x (F46, and F48 proves it: F49 = 0).
- At least 2 peers must be left for a multiple to be used. With fewer, the middle of what remains
  is not a real peer median, so that multiple is skipped and the price from the others is shown.
- The middle of the five prices becomes the middle of the prices that exist. Adobe's four peers
  all have all five multiples. Adobe's median price went from $420.52 (three prices) to $377.05 (four, when
  P/S was added) to $390.59 (five, with forward P/E), and the DCF vs multiples gap from -27.3% to -18.9% to
  -21.8%.
- A company with no analyst estimate (or one not above zero) has no forward P/E price: the page says "No
  estimate" and the middle is taken over the other prices.

Suggesting peers (not in the workbook: a screening rule, not valuation maths). For a company
other than Adobe, the page suggests peers, which the reader can change:
- Take the company's industry from Yahoo Finance and look at the first 20 companies in its list
  (Yahoo lists the most important first). The company itself is left out.
- Keep only peers that trade in US dollars, because a market value in another currency cannot be
  compared with a dollar company's.
- Keep only peers within 10 times the company's market value, bigger or smaller: a peer a tenth
  of its size, or ten times its size, is the limit. A company twice as big and one half the size
  are both "2 away".
- Suggest the 5 that look most like the company: the closest operating margin and revenue growth.
  The profile distance of a peer = the gap in operating margin + the gap in revenue growth, counted
  equally (Adobe, with 36% and 13%, is 0.08 away from Intuit's 29% and 14%). A peer without a margin or
  growth comes after those with one, ordered by size; if the company's own margin or growth is not
  known, all are ordered by size. (Until 19 Nov 2026 the 5 were the closest in size, which brought
  Snowflake, a loss-maker with a margin of -22%, into Adobe's peers.) Revenue growth is Yahoo's latest
  quarter against a year earlier, so it is noisy; the score is only a rough sign of a similar business.
- If the industry gives fewer than 2 suitable peers (Apple, Microsoft), the list is topped up from the
  first 30 companies of the company's wider sector (technology rather than consumer electronics), under
  the same rules, and the page says so and asks the reader to check them. A sector is only looked up in
  that case; a company whose industry has enough peers (First Solar, with 3) is not topped up, because a
  sector list can be far off (First Solar's would give Seagate, ADP and Accenture). A company with no
  suitable peers anywhere gets none, and types its own.
- The peers' EV/Sales, EV/EBITDA, P/E, P/S and forward P/E come from the same Yahoo lookup (the first four
  trailing twelve months; P/S is Yahoo's `priceToSalesTrailing12Months`, which is market value ÷ revenue, and
  Financial Modeling Prep's `priceToSalesRatioTTM` when the backup is used; forward P/E is Yahoo's `forwardPE`,
  the share price over `forwardEps`). The company's own next-year EPS is Yahoo's `forwardEps`, in the currency
  the share trades in (checked on Novo Nordisk and Aker), so it is converted to dollars at the share price's
  exchange rate. Financial Modeling Prep's backup has no forward P/E and no estimate: they would cost more
  requests of the free daily limit, so with Yahoo down the forward P/E price says "No estimate".
  A peer with no usable multiple is dealt with by the rule above.
- On real data (19 Nov 2026): Coca-Cola gets Monster, PepsiCo and Keurig Dr Pepper; Pfizer gets Johnson &
  Johnson, Bristol-Myers, Merck, Amgen and Gilead; First Solar gets Enphase, Nextracker and Sunrun; Apple
  gets Microsoft, AMD, Broadcom, Nvidia and SK Hynix, and Microsoft gets Palantir, Apple, Cisco, AMD and
  Broadcom (both from the sector); Adobe keeps its hand-chosen peers.

How the page uses them (companies other than Adobe; Adobe keeps its four peers and has no box):
- The sidebar has a "Peer tickers" box, filled in with the suggestions the first time a company
  is shown. The reader can change it: tickers are separated by commas or spaces, capitals or
  not, repeats and the company's own ticker are dropped, and at most 8 are used.
- The page fetches each peer's five multiples and applies the rules above: a multiple needs
  at least 2 usable peers, otherwise its price says "Not enough peers" and the middle of the
  prices is taken over the ones that exist.
- A table under the prices lists every peer's multiples, with a dash where a figure is missing,
  zero or negative, so the reader can see exactly what the medians use.
- Where no suitable peers are found (Apple), the box starts empty and the section says to type
  at least 2. If Yahoo cannot be reached, the page warns and the DCF is still shown.

## Base case inputs

| Input | Value |
|---|---|
| Revenue FY2025 | 23,769 ($m) |
| Revenue growth FY2026–30 | 9% / 9% / 8% / 7.5% / 7% |
| Operating margin FY2026–30 | 36.8% / 36.95% / 37.5% / 38% / 39% |
| Tax rate | 18% |
| D&A % of revenue | 3.3% / 3.2% / 3.1% / 3.0% / 2.9% |
| Capex % of revenue | 0.9% / 1.0% / 1.0% / 1.1% / 1.2% |
| Working capital % of revenue | 1% each year (cash inflow) |
| Risk-free rate / beta / ERP | 5.29% / 1.38 / 4.41% |
| Pre-tax cost of debt | 4.16% |
| Share price (for WACC weights) | $251.47 |
| Debt | 6,210 ($m) |
| Cash and investments | 6,595 ($m) |
| Net debt | −385 ($m) |
| Shares | 413m |
| WACC | 10.93% (10.9266% unrounded) |
| Terminal growth | 2.5% |
| Enterprise value | ≈ 125,829 ($m) |
| Equity value | ≈ 126,214 ($m) |
| **Implied share price** | **$305.60** |
| Peer medians EV/Sales / EV/EBITDA / P/E / P/S / forward P/E | 5.78x / 18.20x / 26.85x / 4.97x / 14.25x |
| Multiples prices EV/Sales / EV/EBITDA / P/E / P/S / forward P/E | $333.58 / $420.52 / $463.54 / $286.03 / $390.59 |
| Middle of the five multiples prices (`Multiples` C37) | $390.59 |
| DCF vs multiples (`Multiples` C39) | −21.8% |

## Warnings about the peers

Three screening rules tell the reader when the peer comparison may mislead. They are rules of
thumb, not valuation maths, so they have no cell in the workbook. They flag, and never remove, a
peer: a flagged peer still counts in the medians, and the reader can leave it out by removing it
from the peer box at the top of the peers tab.
- **Margins far apart.** If the company's operating margin is more than 10 percentage points above
  or below the middle of its peers' margins, a yellow warning says so. Multiples, EV/Sales most of
  all, compare badly between companies with different margins, so lean more on EV/EBITDA and P/E.
  On 18 Nov 2026: First Solar 30.6% against 6.3% (24.3 points), Coca-Cola 31.1% against 18.3% (12.8),
  Adobe 36.6% against 24.8% (11.8). Pfizer, 7.4 points below, is within the limit.
- **Depressed earnings.** A peer whose operating margin is below 5% (a loss counts) is flagged
  "Low margin": its earnings are depressed, so its multiples look inflated (Enphase: margin 0.6%,
  EV/EBITDA 31.9x).
- **A multiple far from the rest.** A peer whose EV/Sales, EV/EBITDA, P/E, P/S or forward P/E is more than 3 times
  above, or less than a third of, the middle of all the peers' (the same middle the page uses for
  the price) is flagged "outlier": often a one-off gain or loss (Sunrun's P/E of 3.9x, Merck's
  139x, Synopsys's 82.6x). The middle of all the peers is used, not of the others, because with
  few peers one outlier would drag the others' middle around and make a normal peer look odd.
  A multiple needs at least 2 usable peers to be judged.
- **The middle price.** With five prices the page says "Middle of the five prices"; with four, "Middle of
  the four prices" (the average of the two in the middle); with three, "Middle of the three prices". With two it
  says "Average of two prices" and warns that two numbers have no middle; with one it says "The
  only price".
The peers table has a "Flag" column and a line under it explains each flagged peer.

## Sensitivity to margin and growth

A second sensitivity table sits under the WACC table, because WACC and terminal growth are not the
biggest risks: the margin and the growth are (workbook: sheet `reverse dcf`, shifts in C7 and C8).
- Each row shifts every forecast year's operating margin, and each column every year's revenue growth,
  by the points shown: margin -10, -5, 0, +5, +10 points and growth -4, -2, 0, +2, +4 points. The labels
  show the five-year average each shift gives (for example 27.65% for -10 points), as two decimals like
  "What the model assumes".
- The table is centred on the page's current settings, so the bold middle cell is the DCF price above.
  Unlike the WACC table, it uses the WACC in use (the model's own, or the one the reader set), because
  it is the margin and growth that vary here.
- Adobe on the workbook's price: the middle is $305.60; -10 points of margin with -4 of growth gives
  $197.87, and +10 with +4 gives $443.67. Cutting the margin by 10 points costs $73 a share; cutting
  growth by 4 points costs $47. The workbook checks six points by reading the price in `reverse dcf`
  C36 at those shifts (C55:E60): the base case, the four corners and (+5, +2) = $370.49. Excel's Data
  Table, which would fill all 25 cells at once, could not be made to work in Haavard's Excel, so the six
  readings are the check; every cell is the same calculation at another pair of shifts.
- Cells are coloured against the market price, green above and red below, like the WACC table.

## Scenarios

A bear, a base and a bull case, and a probability-weighted price (workbook: sheet `scenarios`, built by
Haavard on 20 Nov 2026). The DCF gives one price from one set of assumptions; scenarios show how much it
moves when the two biggest assumptions are wrong.
- Each scenario shifts every forecast year's operating margin and every year's revenue growth by a number
  of percentage points (the `reverse dcf` sheet's shifts, applied to all years). The bear case is -5 points of
  margin and -2 of growth, the bull case +5 and +2, and the base case is no shift, so it is the DCF itself
  (the sheet's check C24 is the base price minus `valuation` C26, and must be 0). WACC and terminal growth
  are the same in all three.
- The probabilities are typed and default to 25%, 50% and 25%; they must add up to 100% (C9 is the sum minus
  1, and must be 0).
- Probability-weighted price = bear probability x bear price + base probability x base price + bull
  probability x bull price (C21), and its gap to the market price is price divided by market price minus 1
  (C22).
- Adobe on the workbook's figures: bear $248.29 (-1.3% against the market price of $251.47), base $305.60
  (+21.5%), bull $370.49 (+47.3%), weighted $307.50 (+22.3%). The page applies the scenarios on top of
  whatever the sliders are set to, so its base case always equals the DCF price above it.
- Tried on Coca-Cola (bear $50, base $69, bull $90 against a market price of $97) and First Solar (bear
  $175, base $221, bull $274 against $145): scenarios show when even the bull case does not reach the market
  price, and when even the bear case is above it.

## What the market price implies (the reverse DCF)

Instead of asking what the company is worth, this asks what the market is already assuming
(workbook: sheet `reverse dcf`, a copy of the DCF with a margin shift and a growth shift). It finds the
shift in every year's operating margin that makes the DCF price equal today's market price, and
separately the shift in every year's revenue growth that does it. Each answer changes one thing and
holds the other as modelled.
- Margin shift = the number of percentage points added to every forecast year's operating margin at
  which the DCF price equals the market price. The page quotes the average margin over the five
  forecast years: the model's average plus the shift.
- Growth shift: the same for revenue growth. The page quotes the average growth a year.
- Adobe on the workbook's $251.47 (model $305.60): the margin shift is -7.46 points, an average margin of
  30.19% against 37.65% (`reverse dcf` C41, D41); the growth shift is -4.75 points, an average growth of
  3.35% against 8.10% (C42, D42). Excel finds them with Goal Seek; Python finds them by repeatedly
  halving a search range (50 points either way) and matches to within 0.00001 points.
- Both answers use the page's current WACC, terminal growth and sliders, so they move when the reader
  moves those. If no shift within 50 points reaches the price, the page says "No answer".
- Each answer is set against the company's own history: whether the implied margin or growth is above
  its best year, below its worst, or within the range it has had. On 18 Nov 2026: First Solar's price
  implies a 20.3% margin against 30.6% in the model, within its history of -10.7% to 33.1%; Coca-Cola's
  implies 42.6%, above its best year of 31.1%; Nvidia's implies 94.7%, far above its best year.

## The last twelve months (trailing twelve months, TTM)

Yahoo's peer multiples and margins are for the last twelve months, so the company's own numbers that
are compared with them are put on the same footing (workbook: sheet `ttm`, Adobe, the four quarters to
31 Aug 2026).
- TTM figure = the sum of the latest four quarters of revenue, operating income, net income and
  depreciation and amortisation (D&A). Quarters that have just ended but have no figures yet are
  skipped, so the four are the latest four that were reported.
- Debt and cash come from the latest quarter's balance sheet. Net debt = debt - cash (Adobe: $724m).
- Enterprise value = market value + net debt (Adobe on the workbook price: $103,857m + $724m = $104,581m).
- EV/Sales = EV ÷ TTM revenue (4.03x). EV/EBITDA = EV ÷ (TTM operating income + TTM D&A) (10.42x).
  P/E = market value ÷ TTM net income (14.26x). Operating margin = TTM operating income ÷ TTM revenue
  (35.7%).
- Only these four numbers, in the Overview and in the peers table's own row, are on TTM, because they are
  what the peers table compares. The margin warning against peers (see "Warnings about the peers") uses the
  TTM margin too. Free cash flow yield, net debt ÷ EBITDA, revenue growth, the History and the DCF itself
  stay on the last fiscal year (TTM growth would need 8 quarters and Yahoo has 7; changing the DCF's base
  is a bigger model decision), and the page says which is which.
- Why it matters (18-19 Nov 2026): First Solar's operating margin is 30.6% for its fiscal year but 37.7%
  over the last twelve months, so against its peers' 6.3% the gap is 31.4 points, not 24.3. Adobe's
  revenue is $23,769m for the fiscal year and $25,970m over the last twelve months.
- If Yahoo has no TTM figures (fewer than four quarters of revenue, operating income or net income, or no
  latest debt and cash), the page keeps the fiscal-year numbers and says so. A missing D&A only leaves
  the EV/EBITDA out. A missing "Long Term Debt" line counts as zero when the balance sheet shows a total
  debt figure (First Solar: total debt of $325m less leases of $217m is its current debt of $108m).

## Overview of the stock

Eight numbers for a quick picture of a company, shown on the page under the DCF section
(workbook: `Multiples` rows 52-64, "Adobe's overview"). They use the company's last full year
and today's share price, and every one is linked to cells that already exist.
- Market value = share price × shares. Enterprise value = market value + net debt.
- EV/Sales = enterprise value ÷ revenue. EV/EBITDA = enterprise value ÷ EBITDA. P/E = market
  value ÷ net income. What the market pays per dollar of sales, operating profit and earnings.
  P/S = market value ÷ revenue (workbook: `Multiples` C66, 4.37x for Adobe on $251.47); it is used for
  the company's own row in the peer table, not as a box in the overview. The company's own forward P/E
  (also only in the peer table) = share price ÷ next year's EPS estimate, "–" when there is no usable
  estimate.
- Operating margin = EBIT ÷ revenue. Revenue growth = revenue ÷ the year before's revenue − 1.
- Free cash flow, last year = EBIT × (1 − tax rate) + D&A − capex + cash from working capital,
  the same build as the forecast's free cash flow (it ties to `Projection` G18, check cell C64 = 0).
  The tax rate is income tax ÷ income before tax.
- Free cash flow yield = free cash flow ÷ market value. The cash return at today's price.
- Net debt ÷ EBITDA. Years of operating profit needed to pay off the net debt; below 0 means net cash.
- A number that would mean nothing is shown as "Not meaningful": no P/E or EV/EBITDA when
  net income or EBITDA is zero or negative, no free cash flow yield when there is no pre-tax profit
  (no tax rate), no margin or growth when revenue is zero.
- Adobe on the workbook's $251.47 price: EV/Sales 4.35x, EV/EBITDA 10.86x, P/E 14.57x, operating
  margin 36.6%, revenue growth 10.5%, free cash flow $8,351m (8.0% yield), net debt ÷ EBITDA -0.04x.

The peers table also carries each peer's operating margin (Yahoo, trailing twelve months), the
company's own row first, and a "Peer median" row last. The median margin is the middle of the
margins that exist: a negative margin counts (a peer that loses money on its sales is real
information) and only a missing one is skipped, with at least 2 needed. Workbook: `Multiples`
G43:G46, where the Coca-Cola peers' margins (16.05%, 18.26%, 14.57%) have a median of 16.05%.
The company's own figures come from its last full year, the peers' from Yahoo's trailing twelve
months, so small differences between them are expected.

## History

The page shows the last few years of the main figures under the Overview (workbook: sheet
`history`, Adobe FY2022-FY2025), because one year can be a peak or a bottom and the DCF's starting
point is built from only one. Yahoo gives 4 or 5 years; Adobe's income statement has 4 (FY2022 to
FY2025), so the table shows as many as exist, oldest first, with a dash where a figure is missing.
- Rows: revenue, revenue growth, operating income, operating margin, net income, free cash flow
  (reported), free cash flow margin, diluted average shares and the yearly change in shares.
- Revenue growth = this year ÷ last year − 1 (the first year has none). Operating margin = operating
  income ÷ revenue. Free cash flow margin = free cash flow ÷ revenue. Yearly change in shares = this
  year's shares ÷ last year's − 1; a fall means buybacks.
- Adobe: revenue growth 10.2%, 10.8%, 10.5%; operating margin 34.6%, 34.3%, 36.0%, 36.6%; free cash
  flow margin 42.0%, 35.8%, 36.6%, 41.4%; change in shares -2.5%, -2.0%, -5.1%.
- Free cash flow here is as the company reports it: cash from operations minus capital spending
  (Adobe FY2025: $9,852m). The model builds its own differently (EBIT after tax + D&A - capex + working
  capital: $8,351m, see "Overview of the stock"), because reported cash from operations includes
  things the simpler build does not, such as stock-based compensation added back. The page quotes
  both for the last year.
- The share count is the diluted average over each year (Adobe FY2025: 427m), not the shares
  outstanding the valuation uses (413m): an average over a year is not a count on one day.
- A loss is a negative amount and a negative margin, not a dash: it is real information (First Solar's
  FY2022 operating margin was -10.7%, then 26.7%, 33.1% and 30.6%).
- A company that reports in another currency is converted to US dollars at today's rate, as
  elsewhere; the shares are not converted. Two charts show revenue and free cash flow, and the
  operating and free cash flow margins.

## One-off adjustments to operating income

Reported operating income can include things that will not recur, or that flatter it: First Solar's 45X tax
credits sit inside its operating income. A box in the sidebar ("One-off items", for every company except Adobe,
whose DCF uses hand-chosen assumptions) takes one yearly amount in US dollars millions, default 0: negative to
take a gain out, positive to add a one-off cost back (workbook: `starting point` rows 60-66 and `ttm` rows 27-33).
- Adjusted EBIT = reported EBIT + the adjustment. Adobe's last year: 8,706 − 1,000 = 7,706, so the operating
  margin is 7,706 ÷ 23,769 = 32.42% instead of 36.63% (`starting point` C64, C65).
- The same yearly amount is applied to the last twelve months: adjusted TTM operating income 9,271 − 1,000 =
  8,271, a margin of 31.85%, an adjusted EBITDA of 9,037 and an EV/EBITDA of 11.57x instead of 10.42x (`ttm` C29 to
  C32). A recurring distortion such as a tax credit is in both periods, so the two agree.
- What uses the adjusted figure: the DCF's starting margin (and so the DCF price, the reverse DCF and both
  sensitivity tables), the Overview's margin, EV/EBITDA, net debt ÷ EBITDA and free cash flow yield, and the
  quality row's ROIC and interest cover, and the margin warning against peers.
- What stays as reported: net income and so the P/E and the cash conversion (a one-time gain in net income, like
  the one behind Sunrun's 3.6x P/E, is a different adjustment, not built), revenue and its growth, the History,
  and the peers' figures. The tax rate also stays as reported (income tax ÷ pre-tax income). A yellow note says
  so whenever an adjustment is active.
- First Solar on 20 Nov 2026 (price $152): an adjustment of −$500m takes the DCF from $221 to $156, the starting
  margin from 30.6% to 21.0%, the twelve-month margin from 37.7% to 27.7% and the ROIC from 21.5% to 14.8%; −$1,000m
  gives $91. The reverse DCF then says the market prices in a 20.4% margin against the adjusted model's 21.0%.
  The amounts are the reader's own judgement: the page does not know what is one-off.

## Quality numbers

Four numbers help separate a good business from a cheap one (workbook: `history` sheet, rows 24-35, Adobe,
last fiscal year). They are the last row of the Overview, and cash conversion is also a row of the History.
- **Return on invested capital (ROIC)** = operating profit after tax ÷ invested capital. Operating profit
  after tax (NOPAT) = EBIT × (1 − tax rate). Invested capital = debt + equity − cash and investments, the same
  net debt idea used elsewhere; Yahoo's own invested capital does not subtract cash, so it gives a lower ROIC
  (Adobe 40% against 63%). Adobe: NOPAT $7,107m ÷ $11,238m = 63.2%.
- A tax rate below zero (a tax benefit, which does not last) is counted as zero in ROIC. Where there is no
  pre-tax profit, no tax rate can be worked out and ROIC is not meaningful. Where invested capital is not above
  zero (negative equity after buybacks), ROIC is not meaningful. Buybacks that shrink equity push ROIC up
  (Apple 97%, Nvidia 107%).
- **Cash conversion** = free cash flow as the company reports it (cash from operations minus capital spending)
  ÷ net income. Above 1.00x means more cash than profit. Adobe FY2025: 9,852 ÷ 7,130 = 1.38x; each year
  1.56x, 1.28x, 1.42x, 1.38x. Coca-Cola's last year is 0.40x: much of its profit did not arrive as cash.
- **Interest cover** = EBIT ÷ interest expense (Adobe: 8,706 ÷ 263 = 33.1x). "No interest" when a company pays
  none; "Not available" when Yahoo has no interest figure (Apple); a loss gives a negative cover.
- **Share count change** = the diluted average shares of the latest year ÷ the first year of the history − 1
  (Adobe: 427 ÷ 471 − 1 = -9.3% over 3 years). A fall means buybacks.
- The equity is Yahoo's stockholders' equity for the last fiscal year, converted to US dollars for a company
  that reports in another currency; for Adobe it is typed into the snapshot ($11,623m, `history` C26).

## Cash flow check

(workbook: sheet `history`, rows 37-49, Pfizer FY2025.) The History section already quoted two free cash flow
figures for the last year: the one the company reports (cash from operations minus capital spending) and the
model's own (operating profit after tax, plus depreciation, minus capex, plus working capital). This check turns the
gap into a warning when it is large.
- Ratio = the model's free cash flow / the reported one. Pfizer: 16,631.73 / 9,075 = 1.83 (C47). The model's figure
  uses last year's tax rate as reported, here -3.54%.
- The page warns when the ratio is above 1.25 (C48 and C49: "Warn" above the limit, "OK" at or below it). A made-up
  reported figure of 14,000 gives 1.19, so no warning (D47, D49).
- A ratio below 1 never warns: the reported figure adds back share-based pay, which the model does not, so the model
  is usually the lower one (Coca-Cola 0.75, Apple 0.89, Microsoft 0.64).
- No check when either figure is missing or the reported one is zero or negative, because the ratio would mean
  nothing.
- What a warning means: something between operating profit and cash is left out of the model. For Pfizer, about $7bn
  of costs sit between its operating profit ($17.4bn) and its pre-tax income ($7.5bn), beyond $2.7bn of interest, and the
  model ignores them. The reader is told to check the annual report or to adjust operating income in the sidebar (an
  adjustment of -$7,000m takes Pfizer's DCF from $65 to $42 against a market price of $28).
- On live data (20 Nov 2026) only Pfizer warns: Merck 1.13, Nvidia 0.95, Apple 0.89, Coca-Cola 0.75, Microsoft 0.64,
  Exxon 0.61, First Solar 0.94 do not.

## Is the latest year typical?

The DCF's starting point for another company is built from its last year alone, and one year can be a
peak or a bottom. Two warnings in the History section compare the latest operating margin with the years
before it (workbook: `history` sheet, C20:C22). They are rules of thumb: they only warn, and change
nothing in the valuation.
- Earlier average = the average operating margin of the years before the latest one. Gap = latest margin
  minus that average. Adobe: 35.0% and +1.7 points (C20, C21).
- Swing = the best year's margin minus the worst year's. Adobe: 2.4 points (C22).
- If the gap is more than 5 points above the average, the page says this year "may be a peak, so a
  forecast that holds it flat could be too optimistic"; more than 5 points below, "may be a bottom".
- If the swing is more than 15 points, the page says one year is a poor guide for a margin like that.
- At least 3 years of margins are needed (the latest and two earlier ones); years without a figure are
  ignored.
- On real data (18 Nov 2026): First Solar's latest margin of 30.6% is 14.2 points above its earlier
  average of 16.4% and its swing is 43.9 points (both warnings); Nvidia +14.6; Ford -8.2 (a loss
  year); Pfizer's gap is 5.0 (just inside the limit) but its swing is 30.3; Adobe, Coca-Cola and Apple
  are within 2.3 points and under a 4-point swing, so they get no warning.

## What the model assumes, and the sliders

The page shows the assumptions the DCF really uses, so a slider is never mistaken for the
assumption itself. Under the Overview, "What the model assumes" has one row per forecast year:
revenue growth, operating margin, tax rate, D&A, capex and working capital (as a share of revenue;
working capital is positive when it brings cash in). They are the figures after the sliders have
moved them. A line below says the terminal growth rate, the WACC (the model's own, or the one
the reader set) and how many points the sliders are adding to growth and margin.
- For Adobe they are the hand-chosen assumptions on the `Projection` sheet (H6:L6 growth, H9:L9
  margin, H10:L10 tax, H13:L13 D&A, H15:L15 capex, H17:L17 working capital).
- For any other company they are the starting point worked out from its last year (see below).
- The growth and margin sliders are changes, in percentage points: "+1.0 pts" adds one point to
  every year. At +0.0 pts the table is the base case. Their range is ±5 points in half-point steps.
  Half points are exact in a computer's arithmetic, so the slider lands on exactly zero; the old
  decimal steps of 0.005 landed on -5e-18, which the page showed as "-0 %".

## How the WACC is built, as the page shows it

Under "What the model assumes" the page has "How the WACC is built": every step of the WACC sheet
(rows 8-29) as a row, with where each input comes from, and a sentence under it. For Adobe on the
workbook's price:
- Risk-free rate 5.29%, beta 1.38, equity risk premium 4.41% give a cost of equity of 11.38%
  (risk-free rate + beta × premium).
- Pre-tax cost of debt 4.16% and a tax rate of 18.00% give a cost of debt after tax of 3.41%.
- Market value of equity $103,857m and debt $6,210m give weights of 94.36% and 5.64% (each
  divided by the two together).
- WACC = weight of equity × cost of equity + weight of debt × cost of debt after tax = 10.93%.
The "where it comes from" column says which inputs are typed in by hand (the risk-free rate and
equity risk premium, from Damodaran on a stated date), which come from Yahoo Finance today (beta,
share price, and for other companies the debt and tax rate), which come from the 10-K (Adobe's debt
and cost of debt), and which are estimates (a cost of debt from interest expense divided by debt, or
from the risk-free rate plus a credit spread). If the reader sets their own WACC with the slider,
the table still shows the model's own build and a line says the DCF uses the reader's figure.

## Starting point for other companies

Adobe's forecast assumptions are judgments made for Adobe. For any other company, the model
starts from that company's own last reported year instead. This is a starting point, not a
forecast: it shows what the next five years look like if nothing changes. The sliders are
there to change it. It suits stable, cash-generating companies, and is a poor fit for banks,
loss-making companies and early-stage companies.

Workbook: sheet `starting point` (Adobe FY2025 is the test case).

Last year's ratios:
- Revenue growth = last year's revenue ÷ the year before's revenue − 1
- Operating margin = EBIT ÷ revenue
- Tax rate = income tax ÷ income before taxes
- D&A % = D&A ÷ revenue
- Capex % = capex ÷ revenue
- Working capital % = cash from working capital ÷ revenue

Revenue growth fades in equal steps to the terminal growth rate:
- Step = (terminal growth − last year's growth) ÷ years in the forecast
- Growth in year t = growth in year t−1 + step
- Years in the forecast = 5. It is the only number typed by hand. With five years, growth
  reaches the terminal growth rate in the last forecast year.
- Adobe test case: 10.53%, 8.92%, 7.32%, 5.71%, 4.11%, 2.50%.

Held at last year's level in every forecast year:
- Operating margin, tax rate, D&A % of revenue, capex % of revenue, working capital % of revenue.
- Working capital as a percentage of revenue fades gradually to 0% over the forecast period. This avoids carrying unusual one-year cash inflows or outflows forward forever.
For Yahoo-sourced companies, all financial figures and the share price are converted to US dollars using current exchange rates before valuation.

Cost of debt is estimated as interest expense divided by total debt. This gives the company's implied pre-tax borrowing rate based on its most recent financials.
If a company has no debt, the cost of debt is set to 0 because there are no borrowing costs to estimate.

### Fast growers: a longer forecast and a margin target

(workbook: `starting point` rows 86-102, AMD FY2025.) Fading 34% growth to 2.5% in five years, with the margin held at
last year's level, made AMD look worth about $58 against a market price of about $403. A fast grower's growth usually
slows over many years, and a young company's margin usually rises towards its industry's. So for any company except
Adobe that grew faster than the threshold last year:

- Fast grower = last year's revenue growth > 15% (`FAST_GROWER_THRESHOLD`, C92, C93). Exactly 15% is not a fast grower.
- Years in the forecast = 10 for a fast grower, otherwise the usual 5 (`FAST_GROWER_YEARS`, C94). Growth fades in
  equal steps to terminal growth over all ten years, with the same formula as above; capex and working capital fade
  over ten years too.
- Target margin = MAX(last year's margin, MIN(peers' median operating margin, industry margin)) (C97). The industry
  margin is Damodaran's pre-tax unadjusted operating margin, January 2026 data (Semiconductor 35.33%, C96;
  `INDUSTRY_MARGIN_CAPS`). The MAX is "raise only" (Haavard, 4 Dec 2026): a margin already above the target stays
  where it is. No peer median: the margin stays flat. Industry not in the table (or not known): the highest industry margin in the table is the cap (Haavard, 4 Dec 2026), so a noisy peer group cannot set a target like 58%. The industry comes with Financial Modeling Prep's figures, or from Yahoo's profile.
- Margin in year t = MIN(margin in year t−1 + (target − last year's margin) ÷ 5, target) (row 102). It reaches the
  target in year 5 (`YEARS_TO_TARGET_MARGIN`, C98) and holds it to year 10.
- AMD test case: growth 34.34%, 31.15%, 27.97% … 2.50% (row 101); margin 10.66%, 13.53%, 16.40%, 19.27%, 22.13%,
  then 25.00% from year 5 (row 102, with a typed peer median of 25%).

### Fast growers meet competition and their size (option 2)

(workbook: `starting point` rows 148-160, Nvidia FY2026.) Nvidia grew 65.5% last year at a 60.4% margin. Fading that
growth over ten years and holding the margin ("raise only") gave year-10 revenue of $2.88 trillion, more than the whole
world chip market, and a price of $353 against about $126. Two rules, picked by Haavard on 9 Dec 2026, fix it:

- **Competition.** When the company's own industry has a Damodaran margin, its margin moves to that industry margin in
  equal steps by the last forecast year, down as well as up (C152 = C151). Nvidia: 60.4% → 35.33% by year 10. The plan
  said MIN(peers' median, industry margin), but on 10 Dec 2026 Yahoo's peer medians were too noisy for that (Microsoft's
  peers 25.3%, Oracle's 14.5%, dragging Microsoft to $241 and Oracle to $18), so the build uses the industry margin alone.
  A company whose industry has no figure keeps the "raise only" rule above.
- **Size speed limit.** A fast grower with revenue of $25bn or more (`SIZE_LIMIT_REVENUE`, C155) starts its growth fade
  no higher than the rate whose straight-line fade averages 17.3% a year (`SIZE_LIMIT_AVERAGE_GROWTH`, C156). Source:
  Mauboussin, Callahan and Majd, "The Base Rate Book" (Credit Suisse, 26 Sep 2016), Exhibit 4: of companies with sales
  above $25bn, 1.3% grew 15-20% a year after inflation over ten years and 0.2% grew faster. 15% real with the Fed's 2%
  inflation is (1.15 × 1.02) − 1 = 17.3%. A straight fade from s to terminal growth g over n years averages
  s × (1 − k) + g × k, with k = (n + 1) ÷ (2n), so the ceiling = (17.3% − k × g) ÷ (1 − k)
  (`valuation.size_growth_ceiling`, C158). Ten years, g 2.5%: (17.3% − 0.55 × 2.5%) ÷ 0.45 = 35.39%. Nvidia starts at
  35.39% instead of 65.5%.

### Cyclical companies: no boom year projected forward

(workbook: `starting point` rows 104-120, Micron FY2026.) Micron's revenue rose 256% to $133,188m in the year to
3 Sep 2026, with a 74.6% operating margin (10-K, accession 0000723125-26-000023), at the top of a memory-chip boom. Its
margins over FY2017-26 were 28.9, 49.3, 31.5, 14.0, 22.7, 31.5, -37.0, 5.2, 26.1 and 74.6%. The fast-grower path faded
256% growth to 2.5% over ten years (about $161 trillion of revenue in year 10) and "raise only" kept the 74.6% margin,
so the DCF said $447,722 a share. In a boom-and-bust industry one year's figures are not normal. So for a company
except Adobe whose Yahoo industry is in `CYCLICAL_INDUSTRIES` and that would otherwise be a fast grower (Haavard's
option B, 7 Dec 2026):

- Cyclical = Yahoo industry in the list (C110, C111) **and** an operating loss in the company's own recent history
  (Yahoo's last four years; C117; Haavard's rule, 7 Dec 2026, after Nvidia came out at $40.76). Micron lost money in
  FY2023 (−34.8%), so it qualifies; Nvidia (20.7, 54.1, 62.4, 60.4%) and AMD (5.4, 1.8, 8.1, 10.7%) did not, so they keep
  the fast-grower path (Nvidia about $373, AMD about $140). No history: not cyclical. Today only "Semiconductors". Source: Aizcorbe, Oliner and
  Sichel, Federal Reserve FEDS 2006-44 (Sept 2006): "boom-bust cycles in the DRAM market", and two "cyclical declines"
  in Intel's markup over twenty years.
- Starting growth = MIN(last year's growth, 15%) (C112 = C92, C113; `CYCLICAL_GROWTH_CEILING`). It fades to terminal
  growth over the usual 5 years (C114), not 10.
- Target margin = the industry's Damodaran margin (C115 = C96, 35.33% for semiconductors), up or down. No "raise only".
- Margin in year t = last year's margin + (target − last year's margin) ÷ 5 × t up to year 5, then the target
  (row 120, `IF(year < C116, …, C115)`). This works in either direction. The old row-102 formula, `MIN(…, target)`,
  only works for a rising margin: a falling one snapped to the target in year 1 and then kept falling below it.
  `fade_margins` now uses the either-direction rule for fast growers too; AMD's row 102 is unchanged.
- Micron test case: growth 15% start, then 12.5, 10.0, 7.5, 5.0, 2.5% (row 119); margin 74.59, then 66.74, 58.88,
  51.03, 43.18, 35.33% (row 120). Year-5 revenue about $192,000m instead of $161 trillion by year 10.
- On the page, the note under the title says the industry goes through booms and busts, so one year is not projected
  forward, and gives the starting growth and where the margin goes. AMD's margin rises to 35.33% the same way (its
  peers' median no longer sets the target). Live data, 7 Dec 2026, industry beta: Micron about $545 against about $674.

Fallback when there is no interest expense (workbook: `starting point` rows 34-37). Some
companies, Apple for one, have no interest expense line that the data source can read, so the
estimate above cannot be made. The fallback is a market-based estimate:
- Fallback pre-tax cost of debt = risk-free rate + credit spread
- Risk-free rate = 5.29% (linked to WACC C8). Credit spread = 1.11%, the Damodaran synthetic
  rating spread for a BBB (Baa2) company, Jan 2026. BBB is a middle-of-the-road choice. Result: 6.40%.
- The after-tax cost of debt and the WACC are then worked out as usual.

How much it matters (workbook rows 39-58, Apple): debt is only 1.85% of Apple's capital, so
the WACC is 10.010% with the fallback and 10.002% with Apple's own AA spread (0.55%). The
difference is 0.009 percentage points. The fallback is least accurate for companies with a lot
of debt, where the cost of debt carries more weight.

### A normal tax rate when last year's was negative

(workbook: `starting point` rows 68-73, Pfizer FY2025.) The starting point holds last year's tax rate flat. A
negative rate means the company got a tax benefit that year, which cannot go on forever, and keeping it makes
the forecast cash flows too high and the after-tax cost of debt higher than the pre-tax one.
- Last year's rate = income tax / pre-tax income. Pfizer: -266 / 7,520 = -3.54%.
- Tax rate used = the normal rate if last year's rate is below zero, otherwise last year's rate.
- The normal rate is 21%, the US federal statutory corporate rate. Zero would be too kind, because it assumes
  the benefit lasts forever. A rate of zero or more is used as it is (a made-up company with 1,200 tax on 6,000
  pre-tax income keeps its 20.00%).
- It applies to every company except Adobe, whose forecast tax rate is hand-chosen (18%), and it feeds both the
  forecast cash flows and the after-tax cost of debt. The ROIC keeps its own rule (a tax benefit counts as no tax)
  and the free cash flow yield uses the reported rate.
- The page says when it replaced a rate, and the WACC table says where the tax rate comes from.

### A ceiling on the tax rate

(workbook: `starting point` rows 122-131, Aker BP and Intel FY2025; analyst review fix, 10 Dec 2026.) A one-off
year can also be absurdly high: Aker BP paid 4,474.8 of tax on 4,607.1 of pre-tax profit (97.13%), so the starting
point kept 2.9 cents of every dollar for ever and the DCF came out at −$15.25. No country charges that for good.
- Ceiling = 78% for an oil or gas producer (Yahoo industry "Oil & Gas E&P" or "Oil & Gas Integrated") based in
  Norway: 22% company tax plus a 71.8% special tax, set so the combined marginal rate is 78% (Norsk Petroleum,
  norskpetroleum.no/en/economy/petroleum-tax).
- Ceiling = 36.13% for every other company: the highest combined statutory corporate rate in the OECD, France's
  (Tax Foundation, "Corporate Tax Rates around the World, 2025"). Haavard's pick on a decision card, 9 Dec 2026
  (Chicago): a home-country cap (US 25.57%) would also cut real foreign taxes, such as Chevron's 36.8%.
- Tax rate used = the smaller of the ceiling and the rate from the rule above. Aker BP 78.00%, Intel (1,531 /
  1,557 = 98.33%) 36.13%. A normal year is untouched (1,200 / 4,607.1 = 26.05%).
- `assumptions.PETROLEUM_TAX_CEILINGS`, `PETROLEUM_INDUSTRIES`, `TAX_CEILING`; `valuation.tax_ceiling`,
  `valuation.tax_rate_used`. The country and industry come with Yahoo's figures (Financial Modeling Prep's "US"
  becomes "United States").
- Live result, 9 Dec 2026: Aker BP −$15.25 → $18.85 against $32.32. Intel stays below zero (−$3.17), so the
  backstop still says the model can't value it.
- Not the full textbook method: Damodaran moves every company to its marginal rate over the forecast and uses the
  marginal rate in the terminal value. This ceiling only removes rates nobody could pay for good.

### The adjusted beta

(workbook: `starting point` rows 75-84, Pfizer.) A beta measured over five years can be extreme by chance, and
extreme betas tend to drift towards the market's beta of 1. The common analyst adjustment (the Blume
adjustment) takes two-thirds of the observed beta and one-third of 1.
- Adjusted beta = 2/3 x observed beta + 1/3 x 1. Pfizer: 0.297 becomes 0.5313.
- Its effect on the cost of equity (risk-free rate 5.29%, equity risk premium 4.41%): 6.60% with the observed
  beta, 7.63% with the adjusted one, a difference of 1.03 points.
- It applies to every company except Adobe, whose observed beta (1.38) is kept so its hand-built base case still
  gives $305.60. The WACC table shows both, for example "0.53 (observed 0.30)".
- On live data (20 Nov 2026), the DCF price moves from $96 to $65 for Pfizer (market price $28), $69 to $52 for
  Coca-Cola, $276 to $193 for Merck, and $96 to $114 for Nvidia, whose high beta falls.
  A low-beta company's WACC stays low (Pfizer 6.4%): the adjustment helps, it does not cure.

### Limits on the cost of debt and beta

(workbook: `starting point` rows 133-146; analyst review fix, 10 Dec 2026.) Two WACC inputs that come straight from
Yahoo can be nonsense, and then every discounted cash flow is too.
- **Cost of debt floor.** Interest expense / debt is never below the risk-free rate plus 0.40%, the spread
  Aaa/AAA companies pay (Damodaran, ratings.html, large non-financial firms, January 2026), because no company
  borrows cheaper than the best-rated ones, and a DCF needs what borrowing costs today, not old coupons. Aker BP
  30.2 / 8,665.8 = 0.35% → 5.69%; Coca-Cola 1,654 / 45,492 = 3.64% → 5.69%. The floor moves with the risk-free rate
  (FRED's live yield when ticked). Adobe keeps its 10-K rate (4.16%), because that is a real rate, not an estimate,
  and a company with no interest expense keeps the BBB fallback (6.40%). `assumptions.LOWEST_CREDIT_SPREAD`,
  `engine.cost_of_debt_floor`, `valuation.floored_cost_of_debt`.
- **Beta range.** A company's own adjusted beta is kept between 0.24 and 1.69, the lowest and highest levered
  industry betas in Damodaran's US table, January 2026 (Utility (General), Software (Internet)). Equinor −0.597 →
  adjusted −0.0647 → 0.24; Nvidia 2.318 → 1.8787 → 1.69. It only matters when the company's own beta is used (no
  industry beta in the model, or "Use Yahoo's beta" ticked); an industry beta and Adobe's observed beta are left as
  they are. `assumptions.BETA_FLOOR`, `BETA_CEILING`, `valuation.keep_within`.
- Live results, 9 Dec 2026 (with the tax ceiling): Aker BP $18.84 → $16.23 (market $32.34), Equinor $64.24 →
  $48.79 ($39.74), ExxonMobil $74.62 → $72.76 ($163.31), Coca-Cola $34.70 → $33.65 ($96.08), McDonald's $163.04 →
  $156.07 ($282.30). The four home screen examples move by under 2%.
- The page says so (analyst review fix, PR 3): under the checks in "Does it hold up?", an "Inputs the model limited"
  block has one line per input that hit a limit, with the figure from the data, the figure used and why, and a
  caption naming the sources. Nothing is shown when every input was inside the limits, and never for Adobe.
  `engine.limited_inputs`, `app.limit_sentence`.
- The plan said a BBB floor (6.40%). Claude chose AAA instead: a BBB floor would charge A-rated companies like
  Coca-Cola more than they really pay; a floor should only remove what is impossible.


## News and management

Not finance maths, so there is no workbook cell and no formula: the section shows what Yahoo Finance gives
for a company, as context next to the valuation. Nothing in the valuation depends on it.
- **Recent headlines.** The first 5 (`NEWS_ITEMS_SHOWN`) of the 10 or so Yahoo sends, newest first, each with its
  publisher and date and, when Yahoo gives a plain `https://` address, a link to it. Yahoo sometimes mixes general
  market stories in with a company's own news (Ford, 20 Nov 2026, got a story on the trade deficit), and the page
  says so.
- **Top officers.** The first 5 (`OFFICERS_SHOWN`) of Yahoo's list of officers, in Yahoo's order (chairman, CEO and
  CFO first), with their titles. It is the team today: Yahoo does not say when anyone changed, so the page cannot
  show management changes without storing old lists.
- **Safe to show.** Headlines and names come from outside, so every character that markdown could read as formatting
  (a dollar sign, brackets, asterisks) gets a backslash and is shown as written; a link that is not `https://` is
  shown as plain text; a bracket inside a link address is encoded so it cannot end the link early.
- **When it fails.** The headlines and the officers are fetched together and remembered for 15 minutes. If one part
  cannot be fetched the section says so and shows the other; if Yahoo said it was busy a moment ago it is left
  alone and the section says it is not available right now. There is no Financial Modeling Prep fallback (it
  would cost requests of the free daily limit for something optional).
- **Where.** At the end of the page, just above the footer, for every company that loads, including one whose DCF
  cannot be built (Ford); a ticker that cannot be found gets only the error.

## Macro backdrop

Not a formula in the workbook: three US numbers looked up from FRED (the Federal Reserve Bank of St. Louis), shown last on the
Overview tab, under the news. Each has its date and a ? saying what it means for a valuation.

- **10-year Treasury yield** (FRED series `DGS10`, percent, daily). What the US government pays to borrow for ten years, the
  usual risk-free return. It is where the cost of equity in the WACC starts.
- **Fed funds rate** (`DFF`, percent, daily). The rate the US central bank steers for overnight lending between banks.
- **US inflation, last 12 months** (`CPIAUCSL` asked with FRED's `units=pc1`, "percent change from a year ago"; monthly, so its
  date is shown as a month). How much consumer prices rose over the last year.

The newest real reading is used; FRED marks a day with no reading (a bank holiday) with a ".", which is skipped
(`FRED_READINGS_ASKED` newest are fetched). The numbers are background, not an input: they change nothing in the DCF, and
the WACC's risk-free rate is still typed in from Damodaran (its gap to today's 10-year yield is not shown yet). They are
US numbers, so the page says a company living on another country's rates is moved more by those. They are remembered for
6 hours (`SLOW_DATA_CACHE_SECONDS`). The key is read from `FRED_API_KEY` (Secrets on Streamlit Cloud, `.streamlit/secrets.toml`
here), is never shown, and never appears in an error message. One number failing leaves the other two; no key or no answer
makes the whole section say it is not available right now and leaves the rest of the page alone.

## An optional live risk-free rate

The workbook's risk-free rate is one typed-in cell (`WACC!C8`, 5.29%, Damodaran, 1 Nov 2026). A sidebar tick box, "Use today's
10-year Treasury yield as the risk-free rate" (off by default), swaps it for today's 10-year US Treasury yield from FRED
(the macro backdrop's first number, as a decimal). Nothing else in the model changes, so there is no new formula: the
rate goes into the same cost of equity, risk-free rate + beta × equity risk premium. A company whose cost of debt was
estimated as the risk-free rate plus a credit spread (`cost_of_debt_is_fallback`) gets that estimate redone with the new
rate; one whose cost of debt comes from the 10-K's debt notes (Adobe) does not change.

Checked against the workbook with `WACC!C8` typed as 4.50% (20 Nov 2026; 5.29% put back, file not saved): WACC C29 gives
10.1812% (10.93% before) and valuation C26 gives $336.1776 ($305.60 before). Python gives the same, and the page, on the
snapshot with a 4.50% yield, shows $336.18 (`test_valuation.py`, `test_app.py`).

The rate applies to the page's company and to the second company in Compare, the DCF tab, scenarios and heatmaps (they all
share the DCF inputs). A typed-in WACC still replaces the WACC outright, so with one set the risk-free rate no longer
matters. Limits the page says: Damodaran's 4.41% equity risk premium was worked out with his own rate, so mixing it with
another rate is a little inconsistent; and it is a US rate used for every company, as the typed-in one always was. If FRED
cannot give the yield the sidebar says so and the model's own rate is used. The WACC table's "Where it comes from" names
the yield and its date. The tick box is part of the shareable link (`live_rf=1`).

## Compare: a second company next to the first

Not a formula in the workbook: the Compare tab (after Sensitivity) takes a second ticker and puts the two companies side by
side. It shows only for a company whose DCF can be built. The second company is valued by the same code as the first
(`app.value_for_compare`): the same growth and margin sliders, the same terminal growth and, if the reader set one, the same
typed-in WACC are applied to both; each company keeps its own figures, its own beta and cost of debt, and its own peers (Adobe
its hand-chosen ones, any other company the ones Yahoo suggests; the first company's peers are the ones in the sidebar box).
There is no one-off adjustment on the second company. A second company that lost money still gets a column, with the DCF rows
"Not available" and the reason underneath.

- **The table.** One column per company, named by ticker. Rows: current price, DCF value per share, DCF upside / downside,
  verdict (the same 15% rule as the header badge), multiples value (the middle of the multiples prices) and its upside,
  WACC, the terminal value's share of the DCF, market value, then operating margin, revenue growth, P/E, EV/EBITDA and
  free cash flow yield. The last five are from the last full fiscal year (`valuation.stock_overview`), not the last twelve months.
- **The chart.** For each way of valuing (the DCF and the five multiples) a bar for each company: how far that method's price
  is above (right) or below (left) the company's own market price. Measured against its own price, a $60 stock and a $240
  stock can be compared. The first company is blue, the second off-white; the figures are written on the bars and the exact
  prices are in the hover, so colour is never the only signal.
- **The link.** The second ticker is part of the shareable link (`compare`).

## The shareable link

Not a formula in the workbook: the page's address holds the view, so sending the address sends the view. The address is
rewritten after every change (`write_link`) and read once when a visit begins (`load_link`), so a reader's later changes are
never undone. It remembers: the company (`ticker`), the growth and margin shifts in points (`growth`, `margin`), terminal growth
and the typed-in WACC as percentages (`terminal_growth`, `wacc`; the WACC only while its box is ticked), the one-off amount in
$ millions (`oneoff`) and the peer tickers (`peers`), the last two being those of the company in the ticker box. It does not
remember the scenario boxes. Only a setting that differs from its usual value is written, so the plain page has a plain address.

An address can be typed by anyone, so what is read from it is checked: a value that is not a plain number, lies outside what
its slider can show, or has odd characters (a ticker or peer list with anything but letters, digits and `. ^ = -`, over
`LINK_TICKER_MAX_CHARACTERS` / `LINK_PEERS_MAX_CHARACTERS` characters) is ignored, and that setting starts at its usual value.
A number between two steps of a slider moves to the nearest step. Nothing from the address is ever shown as HTML.

## The verdict badge

Not a formula in the workbook: a rule that only names a number the page already shows, the DCF's upside against the market
price. The badge at the top of the page says UNDERVALUED when the upside is more than 15% (`VERDICT_THRESHOLD`), OVERVALUED
when it is more than 15% below zero, and FAIRLY VALUED in between, limits included (exactly +15% is still fair). With no DCF
(a company that lost money) it says NO VERDICT. 15% is a common rule of thumb for a margin of safety, not a result of the
model, and the page says the verdict is the model's output, not investment advice. Adobe's base case (+21.5%) is undervalued;
on 20 Nov 2026's live data, with Adobe at $217.71 and a DCF of $307.59 (+41.3%), it is too. The header's four cards repeat
numbers the page already works out (the market price, the DCF price, the upside, the middle of the multiples prices) and the
verdict follows the sliders, because it is worked out from the same DCF.

## The football field and the charts behind the number

The football field (workbook: `Multiples` rows 80-89) puts every way the page has of valuing a company side by side, as a
price range against today's market price. One bar per method, each from a low price to a high price, with a tick at its middle:
- **EV/Sales, EV/EBITDA, P/E, P/S and forward P/E.** The bar covers the middle half of the peers: the 25th to the 75th
  percentile of the peers' multiples (Excel's `QUARTILE`; in Python `statistics.quantiles` with the inclusive method, which
  gives the same numbers). The price at each end is worked out exactly like the median price: revenue (or EBITDA) times the
  multiple, less net debt for the two EV multiples, divided by the shares; net income or revenue times the multiple divided by the
  shares for P/E and P/S; next year's EPS times the multiple for forward P/E. The tick is the median price (`H27:H31`). Peers
  with a missing or non-positive multiple are left out, and fewer than 2 usable peers (the page's `MINIMUM_PEERS`) gives no bar.
  The middle half is used instead of the lowest to highest peer because one extreme peer (Synopsys's P/E of 82.6x) would stretch
  a bar across the chart; even so it lifts Adobe's P/E bar to $780.
- **DCF.** The bar runs from the lowest to the highest price in the WACC and terminal growth table (`valuation` D37:H41 in
  the workbook; the page's own table uses the exact WACC, so its corners differ a little from the workbook's rounded one). The tick
  is the base DCF price. If the table cannot be worked out (a WACC within a point of the terminal growth rates) the DCF bar is
  left out and the page says so.
- **52-week range.** The lowest and highest close in the last year, from Yahoo's prices. Not a model, so not in the workbook;
  it has no tick.
- Adobe on the workbook's numbers (low, median, high): EV/Sales $272.87 / $333.58 / $437.18; EV/EBITDA $306.37 / $420.52 /
  $548.62; P/E $360.95 / $463.54 / $780.37; P/S $193.37 / $286.03 / $399.12; forward P/E $300.76 / $390.59 / $499.27; DCF
  $253.03 / $305.60 / $390.09. Check cell C89 is 1 when every low is at or below its median and every median at or below
  its high.
- **The headline.** "X trades below the middle value of every valuation method" (or above, or "of n of m"): it counts the DCF
  and the multiples whose middle value is above the market price. The 52-week range is not a method and is not counted.

The charts under "Behind the number" show numbers the DCF already works out; nothing new is calculated:
- **Waterfall.** The present value of years 1-5 plus the present value of the terminal value is the enterprise value;
  net cash adds to it (or net debt takes away); the result is the equity value, and dividing by the shares gives the price.
- **Free cash flow.** The company's reported figures for each year of history (grey), the model's forecast (blue) and the
  operating margin (a line, right-hand axis). Reported free cash flow and the model's are not built the same way, and the page says so.
- **Terminal value ring.** The terminal value's share of the enterprise value; the slice turns red above
  `TERMINAL_VALUE_SHARE_WARNING` (75%), the limit the caution under the charts already used.

## The sensitivity heatmaps and the peer charts

The two sensitivity tables are drawn as heatmaps. The numbers are the same functions as before (`sensitivity_table`, checked against
the workbook's table `valuation` C36:H41 with the workbook's rounded WACC, and `margin_growth_table`); what changed is how they are shown
and one range:
- **Each cell** shows its price and its upside against the market price with an arrow and a sign ("$308, ▲ +41%"), coloured the card colour
  at the market price, greener above and redder below, up to a gap of 50%. The upside is the existing `upside(price, share_price)`.
- **A dashed line** runs through the combinations where the model equals the market price: where the cells change from green to red.
  It is the answer to "what is priced in". If every cell is on one side the line is missing and the sentence above the chart says so.
- **A blue frame** marks the base case, and hovering names the row, the column, the price and the upside.
- **The WACC axis is now 7 rows, 3 points either way in 1-point steps** (it was 5 rows, 1 point either way in half-point steps, the
  workbook's). The rows beyond the workbook's are not checked against Excel (same function). Terminal growth stays 1.5% to 3.5%.
- **A pairing whose growth rate is at or above its WACC has no answer** (the terminal value divides by their gap). It stays blank, and
  the rest of the table is drawn; only when no pairing at all has an answer does the page say the table cannot be drawn.
- The exact prices are in a closed "Show the numbers as a table" box under each heatmap (the old tables).
- **The football field's DCF bar keeps the workbook's range**: the WACC a point either way and terminal growth 1.5% to 3.5%
  (`FOOTBALL_FIELD_WACC_OFFSETS`, `Multiples` F87 and G87). With the heatmap's wider axis the bar for a low-WACC company would be absurd
  (Coca-Cola, WACC 7.1%: $24 to $450 instead of $35 to $96, because the lowest row is next to the highest growth rate).

The peer charts sit under the price boxes, above the peer table, each under a sentence that says what it shows:
- **Bars.** One multiple at a time (EV/Sales, EV/EBITDA, P/E, P/S or forward P/E, EV/EBITDA to start), the highest at the top, the company
  in the accent colour, the peers in grey, a dashed line at the peers' median. A peer's figure that is missing, zero or negative is left
  off; a company without a real multiple (a loss) is said to be left off.
- **Scatter.** Each peer as a dot, EV/EBITDA up and operating margin across, with dashed lines at the peers' median of each; the company in
  the accent colour. A dot low on the chart is cheap for its profitability. The sentence says whether the company is cheaper or dearer than
  the typical peer and more or less profitable. Operating margin is used because every peer has one (even Adobe's peers and the backup
  source); revenue growth, which the brief asked for, is not stored for the peers.
- On 20 Nov 2026 NVIDIA: EV/EBITDA 14.9x against the peers' median of 28.5x, with a margin of 65.2% against 61.7%: cheaper than the typical
  peer while more profitable. Its WACC heatmap (13.3% WACC) shows 13 of 35 combinations above the market price of $125.53; the
  margin and growth heatmap 6 of 25.

## Comparable transactions (precedent deals)

Workbook: `deals` sheet. Adobe only, because the five deals were picked as Adobe's comparable transactions.

The Multiples section asks what the stock market pays for similar companies. This section asks what a buyer paid to
take over a whole similar company. Buyers usually pay more than the share price for control (the **control premium**:
Synopsys paid about 29% over Ansys's closing price on 21 Dec 2023), so deal multiples are a rough ceiling, not a fair value.

The five deals, with every figure taken from the filings (in the `deals` sheet, `PRECEDENT_DEALS` in `data.py`, and
the 24 Nov 2026 entry in `decisions.md`): Salesforce-Tableau (2019), Salesforce-Slack (2020), Adobe-Figma (2022, called
off Dec 2023), Cisco-Splunk (2023) and Synopsys-Ansys (2024).

For each deal ($ millions):
- **Deal enterprise value** (`deals` J6:J10). If the buyer announced an equity value (what the shares cost), add the
  target's debt and take off its cash and short-term investments. If it announced an enterprise value, use it as it is.
  Only Splunk was announced as an equity value: 28,000 + 3,879.386 − 2,448.988 = 29,430.4.
- **Last twelve months of revenue** (`deals` K6:K10) = the last full year + the quarters reported so far this year −
  the same quarters a year earlier. Tableau: 1,155.352 + 282.460 − 246.207 = 1,191.6. Figma was private and gave only its
  annual recurring revenue (ARR, a yearly run rate of subscriptions), $400m, which is used as its revenue and flagged.
- **EV / revenue** (`deals` L6:L10) = deal enterprise value ÷ last twelve months of revenue. Revenue is used, not EBITDA,
  because Figma and Slack lost money, so a profit multiple would mean nothing.

Then for Adobe (`deals` C13:F15):
- The **median** and the **25th and 75th percentile** (Excel's QUARTILE.INC) of the five multiples: 16.2x, 13.2x and 33.2x.
- Each becomes a price the same way as EV/Sales in Multiples: multiple × Adobe's revenue (23,769), minus net debt (−385,
  so +385), ÷ shares (413). Median: $933.94. Range: $759.21 to $1,912.63, against $251.47 in the market.

The result is far above every other method. Growth explains part of it: from the same filings, revenue so far that
year grew 45% at Slack (652.0 vs 448.5), 15% at Tableau and 13% at Splunk, against 10.5% at Adobe (23,769 vs 21,505).
It does not explain all of it: Ansys grew 7% (1,464.8 vs 1,371.4) and still sold for 16.2x, because a buyer also pays for
what it expects to gain by combining the two companies. A small sample (five deals), deals from different years and
interest-rate conditions, and Figma's run-rate revenue all hold the result down.

## The stable stage after the forecast (fix B)

(workbook: `checks` rows 43-55, Adobe.) Terminal value is 70-80% of a steady company's price, and it had two faults: the
cost of equity uses Damodaran's implied equity risk premium (4.41% on a 5.29% risk-free rate), which assumes the whole
market grows at the risk-free rate forever, while the model gave every company 2.5%; and a beta above or below 1 was kept
forever. Fix B (Haavard, 9 Dec 2026) treats every company as a mature, average-risk one once the forecast ends
(Damodaran, "Closure in Valuation: Estimating Terminal Value": stable growth no higher than the risk-free rate, and a
beta close to 1):

- Stable beta = 1 (`STABLE_BETA`, C44). Stable cost of equity = risk-free + 1 × ERP = 5.29% + 4.41% = 9.70% (C45).
- Stable WACC = today's weights × (stable cost of equity, today's after-tax cost of debt) (C46). Adobe: 9.35%, against
  10.93% for the forecast years.
- Stable growth = the risk-free rate, 5.29% (C47).
- Return on new money = MAX(industry return on capital, stable WACC) (C48), reinvestment = growth ÷ that (C49).
  Adobe: 5.29% ÷ 29.32% = 18.0%.
- Terminal value = year-5 NOPAT × (1 + g) × (1 − reinvestment) ÷ (stable WACC − g) (C50:C52), brought back to today at
  the forecast years' WACC (C53). Adobe: 11,812.6 × 0.820 ÷ (9.35% − 5.29%) = 238,728; price $436.42 (C55), against
  $272.22 with the old terminal value (C39). The forecast years are unchanged.
- A WACC typed by the reader moves the stable WACC by the same amount (`valuation.stable_wacc_after_override`).
- The forecast's growth still fades to 2.5% (`TERMINAL_GROWTH_RATE`); only the years after it grow at the risk-free rate.
- On the page (10 Dec 2026): the terminal growth slider starts at the risk-free rate (`STABLE_GROWTH_RATE`, 5.29%) and
  goes up to 6%; the WACC slider starts at 7%; the heatmap's columns are 4.29% to 6.29%; the "terminal growth" check
  compares terminal growth with the risk-free rate instead of the Fed's 4.04%; the "far future" check compares the stable
  WACC with terminal growth; the Excel download has a blue "WACC after the forecast" row. Adobe on the page: $441.59
  (industry beta), $436.42 with Yahoo's beta (checks C55). Its terminal value is now 79% of its value, so that check is
  yellow.

## Does it hold up? (sanity checks)

A DCF can give a precise price from assumptions that do not fit together. Five checks, each in the `checks` sheet and in
`valuation.sanity_checks`, test the assumptions against each other and against outside figures. Each check is green or
yellow (grey when the outside figure is missing). Rules chosen with Haavard on 4 Dec 2026. The checks read the last
forecast year, so they work for five-year and ten-year forecasts alike.

1. **Exit multiple** (`checks` C5:C9). Terminal value ÷ last forecast year's EBITDA (EBIT + D&A) gives the EV/EBITDA
   multiple the DCF quietly assumes at the end of the forecast. Adobe: 147,989 ÷ 14,699 = 10.07x, against a peer median
   of 18.20x today (Multiples E12), 55% of it. Yellow when it is above the peer median: a mature company in year 5
   should not be worth more per dollar of EBITDA than its peers are today.
   A negative multiple (negative terminal value, as for Intel on 7 Dec 2026) is yellow too: it is not cheaper than
   peers, it says the company is worth less than nothing after the forecast.
2. **Is growth paid for?** (`checks` C11:C17). A company can only grow by putting money back into the business. Net
   reinvestment = NOPAT − free cash flow; the reinvestment rate is that ÷ NOPAT; the return each new dollar must earn is
   terminal growth ÷ reinvestment rate. Adobe year 5: NOPAT 11,219, free cash flow 12,166, so net reinvestment is −947
   (−8.4%): the model grows 2.5% a year forever while putting nothing back ("growth for free"), because capex (1.2% of
   revenue) is below D&A (2.9%) and working capital adds 1%. If new money earned the WACC, the company would need to
   reinvest 2.5% ÷ 10.93% = 22.9% of NOPAT. Yellow when the reinvestment rate is zero or below.
3. **WACC vs industry** (`checks` C19:C20). Our WACC minus the industry's average cost of capital from Damodaran
   ("Cost of Equity and Capital (US)", data as of January 2026). Adobe: 10.93% − 9.34% (Software, System & Application)
   = +1.59 points. Yellow when more than 2 points away either way (`WACC_INDUSTRY_GAP_WARNING`).
4. **Terminal growth vs the economy** (`checks` C22:C26). The Federal Reserve's longer-run medians (Summary of Economic
   Projections, 16 Sep 2026): real GDP growth 2.0% and PCE inflation 2.0%, so (1.02 × 1.02) − 1 = 4.04% a year in
   dollars. Adobe's 2.5% leaves 1.54 points. Yellow when terminal growth is above it: no company can outgrow the whole
   economy forever.
5. **Terminal value share** (`checks` C28 = valuation C31). Adobe: 70.0%. Yellow above 75%
   (`TERMINAL_VALUE_SHARE_WARNING`), the same limit as the existing caution.

Adobe's base case: four green, one yellow (growth for free).

On the page these are the "Does it hold up?" tab. Row five also turns yellow when the WACC is less than 4 points above
terminal growth (`WACC_GAP_WARNING`, valuation C32), so both terminal value cautions live in one place.

### When the model can't value a company

A backstop over the five checks (Haavard's rule, decision card, 7 Dec 2026). It judges the answer, not one input, so an
absurd result is caught whatever caused it:
- Red, "This model can't value this company", when the DCF price is below $0, or more than 10 times today's market
  price (`CANNOT_VALUE_PRICE_MULTIPLE`; exactly 10 times passes). `valuation.model_cannot_value`.
- The row comes first in "Does it hold up?" and the headline starts with the same words. It is not counted in "N of 5
  checks pass". With a usable price nothing is added.
- Known examples: Micron before cyclical mode, $447,722.96 against $673.08 (665 times): red. Intel on 7 Dec 2026,
  −$3.20: red. Micron with cyclical mode ($544.97 against $672.08) and Adobe ($305.60 against $251.47): no row.
- The header agrees with the row (analyst review fix, 10 Dec 2026): when the backstop trips, the verdict badge says a
  grey "Can't value with a DCF" instead of undervalued, fair or overvalued, the upside card says "Not meaningful", the
  DCF price stays but is greyed out, the line under the name says why and points to "Does it hold up?", and there is
  no "the model says one share is worth" sentence or DCF line on the price chart. The Compare table follows the same
  rule. Example: Aker BP on 9 Dec 2026, −$15.25 against $32.37, showed a red OVERVALUED badge before this fix.
  `engine.backstop` is the one place both the header and the checks tab ask.

## Industry (bottom-up) beta

One company's beta from Yahoo comes from five years of monthly prices, only 60 data points, so it is noisy. A bottom-up
beta starts from the average beta of the whole industry with the effect of debt (and cash) taken out, the unlevered
beta, and adds back this company's own debt (`WACC` rows 32-38, `valuation.debt_to_equity` and
`valuation.relevered_beta`):

- Industry unlevered beta: Damodaran, "Betas by Sector (US)", unlevered beta corrected for cash, January 2026. Software
  (System & Application) 1.25 (WACC C32).
- Debt-to-equity = debt ÷ market value of equity = 6,210 ÷ (251.47 × 413) = 5.98% (C33).
- Relevered beta = unlevered × (1 + (1 − tax) × D/E) = 1.25 × (1 + 0.82 × 5.98%) = 1.311 (C34, the Hamada formula).
- Cost of equity 5.29% + 1.311 × 4.41% = 11.07% (C35), WACC 10.64% (C36), implied price $316.66 (C37), against $305.60
  with Yahoo's 1.38. C38 runs the same price formula at the old WACC and gives $305.60, as a check.

The workbook's base case keeps Yahoo's beta in C9, so every earlier figure still matches. The website uses the industry
beta by default (Haavard, 6 Dec 2026), with a tick box to use Yahoo's beta instead.

## Industry figures from Damodaran (the industry map)

Four numbers in the model are borrowed from a company's whole industry rather than from the company itself, because an
average over many firms is less noisy than one firm's own history: the unlevered beta (see above), the industry's cost
of capital (the "WACC against the industry" check), its return on capital (what new money earns in the terminal value)
and its operating margin (the highest a fast grower's margin target may reach).

All four come from one table, `assumptions.DAMODARAN_INDUSTRIES`: Damodaran's 94 US industries, data as of January
2026, from his pages Betas.html, wacc.html, EVA.html and margin.html. A second table, `assumptions.YAHOO_TO_DAMODARAN`,
says which of his rows each of Yahoo Finance's 145 industries uses (`engine.damodaran_figures`). A test fails if Yahoo's
list (as of 10 Dec 2026) has an industry the map leaves out.

Example, McDonald's (Yahoo: Restaurants, Damodaran: Restaurant/Dining): unlevered beta 0.78, cost of capital 7.16%,
return on capital 18.36%, operating margin 15.79%. Before the map it had none of these: its own beta, and new money
in the terminal value earning only the WACC, so growth added nothing.

Two rules:

- Banks, brokers and insurers (Damodaran's nine financial industries) get no figures. For them debt is raw material,
  so an unlevered beta, a return on capital and an operating margin mean little. They keep their own (limited) beta,
  as before.
- Where Damodaran's return on capital is NA, or below the WACC, new money earns the WACC (Haavard's option C).

The software, semiconductor and computer rows are the ones already in the Excel model (WACC C32, checks C19 and C31,
starting point C96), so Adobe's figures do not change.

## The stock screen: oversold, but still healthy

Haavard's screen (7 Dec 2026) looks for stocks whose price fell much more than their business did. The limits are in
`assumptions.py`; the maths is `price_test`, `quality_checks`, `f_score` and `quality_verdict` in `valuation.py`.

- **Oversold (price test).** Price at least 20% below its 52-week high, or at least 12 percentage points behind its sector
  fund over three months. Adobe on 7 Dec 2026: $214.91 against a $362.71 high is 40.7% below, so it passes.
- **Healthy (five checks).** Free cash flow (cash from operations minus capex) above zero; operating profit above zero;
  net debt (debt minus cash) under 2.5 times EBITDA (operating profit plus D&A), and always a pass with more cash than
  debt; revenue not down more than 5%; operating margin not down more than 5 points. All five must pass. Banks, insurers
  and property trusts (Yahoo sectors "Financial Services" and "Real Estate") are "not tested", and a missing figure gives
  "data missing", never a guess.
- **F-score (the `f-score` sheet, built by Haavard 7 Dec 2026).** Piotroski's nine yes/no tests on two years of results
  (Piotroski 2000, *Journal of Accounting Research* 38, Supplement): ROA above zero, cash from operations above zero,
  ROA up, cash from operations ÷ assets above ROA, long-term debt ÷ average assets down, current ratio up, shares not up,
  gross margin up, asset turnover up. Ratios use assets at the start of the year. Adobe FY2025 scores 7 (F25): debt rose
  and the current ratio fell to 0.996. The score is shown beside the five checks, not part of the pass.
- **The limit of a screen.** Micron's boom year (FY2026) passes all five checks and scores 8: a screen cannot tell a
  peak from a healthy business, so the news test and cyclical mode in the DCF still matter. Its bust year (FY2023) fails
  four of the five.
- **Where the numbers come from (step 3).** Yahoo's screener lists the stocks (one sector at a time, so each has its
  sector), Yahoo's yearly statements give the checks' figures, and Yahoo's dividend-adjusted closes give the 3-month
  return (63 trading days, `valuation.period_return`). Each US sector is compared with its Select Sector SPDR fund
  (Technology with XLK, and so on); every Oslo stock with the OBX index. Oslo market values are turned into dollars at
  Norges Bank's official rate for the day. The checks are ratios, so statements stay in the currency the company reports
  in (Equinor, for one, reports in dollars although its shares trade in kroner).
- **The hit rate (step 7).** A pick "hits" when it beats its own sector fund (OBX for Oslo, both in kroner, so the
  currency does not decide it) over the same trading days, dividends included: excess return = the pick's return minus
  the fund's. Judged after 21, 63 and 126 trading days (1, 3 and 6 months). Example (plan doc): the pick goes from $100
  to $105 (+5%) while XLK goes +8%, so its excess return is −3 points, a miss. A pick that is bought out or delisted
  keeps its last price. The rate is always shown with its count (`valuation.hit_rate`): about 30 picks are needed
  before it says much.
