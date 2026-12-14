"""The forecast assumptions for the base case: the one named place they live (guard rail 6).

These are judgments, not facts, so they do not belong in data.py (which supplies facts such
as revenue and debt). Each one is Haavard's own call from the Excel model, and the comment
names the Excel cell it was copied from. The reasoning behind them is in docs/model.md.

This file only holds numbers; it never calculates. The five-year lists run FY2026 to FY2030,
in order. Rates are decimals (0.09 means 9%).
"""

# Revenue growth per year, FY2026-30. Excel: Projection H6:L6.
GROWTH_RATES = [0.09, 0.09, 0.08, 0.075, 0.07]

# Operating margin (EBIT / revenue) per year. Excel: Projection H9:L9.
OPERATING_MARGINS = [0.368, 0.3695, 0.375, 0.38, 0.39]

# Tax rate on operating profit, the same every year. Excel: Projection H10:L10.
TAX_RATE = 0.18

# Depreciation and amortisation as a share of revenue. Excel: Projection H13:L13.
DA_PCTS = [0.033, 0.032, 0.031, 0.03, 0.029]

# Capital spending as a share of revenue. Excel: Projection H15:L15.
CAPEX_PCTS = [0.009, 0.01, 0.01, 0.011, 0.012]

# Cash from working capital as a share of revenue; positive means cash comes in, because
# Adobe's customers pay up front. Excel: Projection H17:L17.
WC_PCTS = [0.01, 0.01, 0.01, 0.01, 0.01]

# Growth of free cash flow after year 5, forever. Roughly long-run inflation plus a little
# real growth (see docs/model.md, Terminal value). Excel: valuation C17.
TERMINAL_GROWTH_RATE = 0.025

# For a company other than Adobe: how many forecast years the starting point lasts, and so
# how many years revenue growth takes to fade to the terminal growth rate (see docs/model.md,
# Starting point for other companies). Excel: starting point C13.
STARTING_POINT_YEARS = 5

# Fast growers (see docs/model.md, "Fast growers: a longer forecast and a margin target"). A company other
# than Adobe whose revenue grew more than FAST_GROWER_THRESHOLD last year gets FAST_GROWER_YEARS of forecast
# instead of STARTING_POINT_YEARS, so its growth fades more gently, and its operating margin climbs to a target
# by year YEARS_TO_TARGET_MARGIN. All three chosen with Haavard (plan 25 Nov 2026, option B picked 4 Dec 2026).
# Excel: starting point C92 (threshold), C94 (years), C98 (years to the target).
FAST_GROWER_THRESHOLD = 0.15
FAST_GROWER_YEARS = 10
YEARS_TO_TARGET_MARGIN = 5

# The highest margin a fast grower's target may reach is its industry's pre-tax unadjusted operating margin in
# DAMODARAN_INDUSTRIES below (Semiconductor 35.33%, Excel: starting point C96). A company whose industry has no figure
# gets the highest margin in that table instead (Haavard's choice, 4 Dec 2026).

# Cyclical (boom-and-bust) companies (see docs/model.md, "Cyclical companies"). In these industries one year's profit
# can be far from normal, so a company here that would be a fast grower is not projected forward from its boom year:
# its growth starts no higher than CYCLICAL_GROWTH_CEILING, fades over the usual STARTING_POINT_YEARS, and its operating
# margin moves (up or down) to its industry's margin (DAMODARAN_INDUSTRIES) by YEARS_TO_TARGET_MARGIN. Option B,
# picked by Haavard on 7 Dec 2026 after Micron's DCF came out at $447,722 (Excel: starting point rows 104-120).
# Keyed by Yahoo Finance's industry name. Source for semiconductors: Aizcorbe, Oliner and Sichel, "Shifting Trends in
# Semiconductor Prices and the Pace of Technological Progress", Federal Reserve FEDS 2006-44 (Sept 2006), which finds
# "boom-bust cycles in the DRAM market" and two "cyclical declines" in Intel's markup over twenty years. Other cyclical
# industries (steel, mining, paper, chemicals: Koller, Goedhart and Wessels, McKinsey "How to value cyclical
# companies", Oct 2025) wait until each has a Damodaran margin read from his page.
# A company in the list only gets cyclical mode if its own recent history (Yahoo's last four years) shows an operating
# loss (valuation.has_loss_year; Haavard's rule, 7 Dec 2026): Micron lost money in FY2023, Nvidia and AMD did not.
CYCLICAL_INDUSTRIES = ("Semiconductors",)
CYCLICAL_GROWTH_CEILING = FAST_GROWER_THRESHOLD     # Excel: starting point C112 (=C92)

# The stable stage after the forecast (Haavard's fix B, picked 9 Dec 2026; see docs/model.md, "The stable stage"). Once
# the forecast ends, a company is treated as a mature one: its beta moves to the market's (STABLE_BETA), and its growth
# forever is the risk-free rate, because the equity risk premium the model uses (Damodaran's implied ERP, 1 Nov 2026) is
# worked out assuming the whole market's earnings grow at the risk-free rate forever. Damodaran, "Closure in Valuation:
# Estimating Terminal Value" (NYU Stern) and his ERP paper (2026 ed.): stable growth should not exceed the risk-free rate,
# and stable-growth firms have betas close to 1. Excel: checks C44 (beta) and C47 (growth = WACC C8).
STABLE_BETA = 1.0
STABLE_GROWTH_RATE = 0.0529     # the risk-free rate, the same Damodaran 1 Nov 2026 figure as data.RISK_FREE_RATE

# Size speed limit for fast growers (Haavard's option 2, 9 Dec 2026; see docs/model.md, "Fast growers"). A fast grower with
# revenue of SIZE_LIMIT_REVENUE or more ($ millions) cannot start its growth fade so high that its forecast's average
# growth is above SIZE_LIMIT_AVERAGE_GROWTH. Source: Mauboussin, Callahan and Majd, "The Base Rate Book", Credit Suisse,
# 26 Sep 2016, Exhibit 4 (1950-2015, 2015 dollars): of companies with sales above $25bn, 1.3% grew 15-20% a year in real
# terms over the next 10 years and 0.2% grew faster. So 15% real is the edge of what has been done; with the Fed's 2%
# long-run inflation it is (1.15 x 1.02) - 1 = 17.3% a year in dollars. Excel: starting point C155 and C156.
SIZE_LIMIT_REVENUE = 25000
SIZE_LIMIT_REAL_GROWTH = 0.15

# The fewest peers a multiple needs before the page uses it. Peers with a missing or meaningless
# multiple (no P/E, or a negative EBITDA) are left out of that one multiple, and with fewer than
# this many left, the middle of what remains is not a real peer median. Chosen with Haavard on
# 16 Nov 2026 (see docs/model.md, "Peers with a missing multiple"); the Multiples sheet's worked
# example uses two peers for its P/E.
MINIMUM_PEERS = 2

# The fewest past takeovers with a multiple needed before the "What buyers paid" section gives a median and a price
# (see docs/model.md, "Comparable transactions"). With one or two deals the middle is just those deals; three is the
# smallest group with a real middle. Adobe has five (data.PRECEDENT_DEALS). Chosen 24 Nov 2026.
MINIMUM_DEALS = 3

# Suggesting peers for another company (see docs/model.md, "Suggesting peers"). The page looks up
# the first PEER_CANDIDATES_TO_CHECK companies in the company's Yahoo industry, keeps those that
# are no more than PEER_BIGGEST_SIZE_GAP times bigger or smaller than it (a tenth to ten times
# its market value), and suggests the SUGGESTED_PEERS that look most like the company: the closest
# operating margin and revenue growth (changed from "closest in size" on 19 Nov 2026, which brought
# Snowflake, a loss-maker, into Adobe's peers). Chosen with Haavard on 16 Nov 2026; Yahoo's lists are
# ordered by importance, so the first 20 are enough and keep the first load to a few seconds.
PEER_CANDIDATES_TO_CHECK = 20

# When the industry gives fewer than MINIMUM_PEERS suitable peers (Apple, Microsoft), the page tops the
# list up from the wider sector (technology rather than consumer electronics), looking at this many
# companies of the sector's list (it is long, and Yahoo lists the most important first). It is only
# looked up in that case, which adds a few seconds to the first load. Chosen with Haavard on 19 Nov
# 2026 after trying Apple, Microsoft and First Solar.
PEER_SECTOR_CANDIDATES_TO_CHECK = 30
PEER_BIGGEST_SIZE_GAP = 10
SUGGESTED_PEERS = 5

# The most peers the page will use from the peer box, so the page stays quick (about 0.2 seconds
# a peer). Chosen with Haavard on 16 Nov 2026.
MAX_TYPED_PEERS = 8

# When the page warns that the peers may not be comparable (see docs/model.md, "Warnings about the
# peers"). All three are rules of thumb, chosen with Haavard on 18 Nov 2026 after trying real peer
# groups (First Solar, Coca-Cola, Adobe, Pfizer); they flag, and never remove, a peer.
# - PEER_MARGIN_GAP_WARNING: warn when the company's operating margin is more than this many
#   percentage points above or below its peers' median. EV/Sales especially compares badly between
#   companies with different margins. (First Solar's gap is 24 points, Coca-Cola's 13, Adobe's 12.)
# - DEPRESSED_PEER_MARGIN: flag a peer whose operating margin is below this, because its multiples
#   are inflated by depressed earnings (Enphase: margin 0.6%, EV/EBITDA 31.9x).
# - PEER_OUTLIER_FACTOR: flag a peer whose multiple is more than this many times above, or below one
#   over this many times, the median of all the peers' (often a one-off: Sunrun's P/E of 3.9x).
#   The median of all the peers, not of the others, because with few peers one outlier (Merck's
#   P/E of 139x) would drag the others' median around and make a normal peer look odd.
PEER_MARGIN_GAP_WARNING = 0.10
DEPRESSED_PEER_MARGIN = 0.05
PEER_OUTLIER_FACTOR = 3

# The reverse DCF (see docs/model.md, "What the market price implies"). The page looks for the shift
# in every year's operating margin, or in every year's revenue growth, that makes the DCF price equal
# the market price. It searches this far either way (0.5 is 50 percentage points) and stops when the
# search has narrowed to this tolerance in the shift (1e-9 is far below anything the page shows).
# Chosen on 18 Nov 2026; the search range is wide enough for any realistic answer and anything beyond it
# is reported as "no answer" instead.
REVERSE_DCF_SEARCH_RANGE = 0.5
REVERSE_DCF_TOLERANCE = 1e-9

# When the page warns that the latest year may be a peak or a bottom (see docs/model.md, "Is the
# latest year typical?"). Rules of thumb, chosen with Haavard on 18 Nov 2026 after trying eight real
# companies; they only warn, and change nothing in the valuation.
# - MARGIN_VS_HISTORY_WARNING: warn when the latest operating margin is more than this many
#   percentage points above ("may be a peak") or below ("may be a bottom") the average of the earlier
#   years. First Solar +14.2, Nvidia +14.6, Ford -8.2; Adobe, Coca-Cola and Apple within +/-2.3.
# - MARGIN_SWING_WARNING: warn when the best year's margin is more than this many points above the
#   worst year's, because one year is then a poor guide. First Solar 43.9, Pfizer 30.3; steady
#   companies under 10.
# - MINIMUM_HISTORY_YEARS: the fewest years of margins needed to make either check (the latest year and
#   at least two earlier ones), because an average of one earlier year is not a history.
MARGIN_VS_HISTORY_WARNING = 0.05
MARGIN_SWING_WARNING = 0.15
MINIMUM_HISTORY_YEARS = 3

# The tax rate a company other than Adobe gets when last year's rate was negative (a tax benefit, as Pfizer's
# -3.5% in FY2025). A negative rate cannot go on forever, and zero would be too kind, so the page uses the US
# federal statutory corporate rate. A rate of zero or more is used as it is. Chosen with Haavard on 20 Nov 2026;
# Excel: starting point C72.
NORMAL_TAX_RATE = 0.21

# The ceiling on the tax rate a company other than Adobe gets (analyst review fix, 10 Dec 2026; Excel: starting point
# rows 122-131). The starting point keeps last year's rate for ever, and a one-off year can be absurd: Aker BP paid
# 97.1% in FY2025, which put its DCF below zero. No country charges that for good, so the rate used is never above:
# - PETROLEUM_TAX_CEILINGS: for an oil or gas producer (PETROLEUM_INDUSTRIES, Yahoo's names) in a country listed here,
#   that country's combined marginal rate on petroleum profit. Norway: 22% company tax plus a 71.8% special tax,
#   set so the combined marginal rate is 78% (Norsk Petroleum, norskpetroleum.no/en/economy/petroleum-tax, read
#   9 Dec 2026).
# - TAX_CEILING: for every other company, the highest combined statutory corporate rate in the OECD, France's
#   36.13% (Tax Foundation, "Corporate Tax Rates around the World, 2025"). Big companies pay tax abroad too, so
#   their home country's rate is not a real ceiling; this one only removes rates no rich country charges.
PETROLEUM_TAX_CEILINGS = {"Norway": 0.78}
PETROLEUM_INDUSTRIES = ("Oil & Gas E&P", "Oil & Gas Integrated")
TAX_CEILING = 0.3613

# The adjusted beta, for companies other than Adobe: two-thirds of the observed beta plus one-third of the
# market's beta of 1 (the Blume adjustment, a standard analyst step), because extreme betas drift towards 1.
# Adobe keeps its observed beta so its hand-built base case still gives $305.60. Excel: starting point C77
# (the weight, typed as =2/3) and C78 (the market's beta).
BETA_WEIGHT_ON_OBSERVED = 2 / 3
MARKET_BETA = 1.0

# The range a company's own (adjusted) beta is kept inside, for companies other than Adobe whose industry has no
# Damodaran beta in the model or whose reader ticked "Use Yahoo's beta" (analyst review fix, 10 Dec 2026; Excel:
# starting point C143-C146). The lowest and highest levered industry betas in Damodaran's US table, January 2026
# (pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/Betas.html): Utility (General) 0.24 and Software (Internet)
# 1.69. A whole industry's average is a fair limit for one company's measured beta: Equinor's Yahoo beta of -0.60
# (adjusted -0.07) would say its shares are safer than lending to the US government.
BETA_FLOOR = 0.24
BETA_CEILING = 1.69

# The floor under an estimated cost of debt (interest expense / debt) for companies other than Adobe: the risk-free
# rate plus the spread the best-rated companies pay, because no company borrows cheaper than an Aaa/AAA one (analyst
# review fix, 10 Dec 2026; Excel: starting point C137-C139). Interest / debt can come out far too low (Aker BP 0.35%,
# ExxonMobil 1.62%), and old low-coupon bonds understate what borrowing costs today. Damodaran, ratings.html, large
# non-financial firms, January 2026: Aaa/AAA 0.40% (the BBB spread in data.CREDIT_SPREAD, 1.11%, is from the same table).
LOWEST_CREDIT_SPREAD = 0.0040

# When the page warns that the model's free cash flow for the last year is far above the one the company
# reports (see docs/model.md, "Cash flow check"). Warn when the model's figure is more than this many times the
# reported one. Pfizer's is 1.83 times (about $7bn of costs sit between its operating profit and its pre-tax
# income, and the model ignores them); Merck 1.13, Nvidia 0.95, Apple 0.89, Coca-Cola 0.75, Microsoft 0.64. A
# ratio below 1 is normal and never warns. Chosen with Haavard on 20 Nov 2026; Excel: history C48.
FREE_CASH_FLOW_RATIO_WARNING = 1.25

# The company the hand-chosen forecast assumptions above were made for. The page uses them
# only for this company; any other ticker gets a starting point from its own last year.
BASE_CASE_TICKER = "ADBE"


# ---------------------------------------------------------------------------
# Slider ranges for the app (Phase 5). These are not forecasts, only how far each slider
# can move. All are decimals shown as percentages, and the starting position of every
# slider is the base case above (a shift of 0, and a terminal growth of 2.5%).
# ---------------------------------------------------------------------------

# How far the growth and margin sliders can shift every forecast year, up or down.
# Chosen for Phase 5 as wide enough to see a big effect: +/-5 percentage points.
# The sliders work in percentage points (+1.0 pts), in half-point steps. Half points are exactly
# representable in a computer's arithmetic, so stepping up from -5 lands on exactly 0, not on a
# tiny negative number that the page would show as "-0 %". The model then uses the same range
# as decimals (0.05 is 5 percentage points), derived from these.
GROWTH_SHIFT_MIN_POINTS = -5.0
GROWTH_SHIFT_MAX_POINTS = 5.0
GROWTH_SHIFT_STEP_POINTS = 0.5
MARGIN_SHIFT_MIN_POINTS = -5.0
MARGIN_SHIFT_MAX_POINTS = 5.0
MARGIN_SHIFT_STEP_POINTS = 0.5
GROWTH_SHIFT_MIN = GROWTH_SHIFT_MIN_POINTS / 100
GROWTH_SHIFT_MAX = GROWTH_SHIFT_MAX_POINTS / 100
GROWTH_SHIFT_STEP = GROWTH_SHIFT_STEP_POINTS / 100
MARGIN_SHIFT_MIN = MARGIN_SHIFT_MIN_POINTS / 100
MARGIN_SHIFT_MAX = MARGIN_SHIFT_MAX_POINTS / 100
MARGIN_SHIFT_STEP = MARGIN_SHIFT_STEP_POINTS / 100

# The step behind the hint under each slider ("+1 pt = about +$X a share"): one percentage point, the unit the sliders
# themselves move in. Chosen by Claude for first-visit upgrade 3 (24 Nov 2026).
SLIDER_HINT_POINT = 0.01

# Terminal growth slider. It starts at STABLE_GROWTH_RATE, the risk-free rate (fix B, 10 Dec 2026), and its top is 6%,
# a little above it, because the stable stage's growth must stay well below the stable WACC (Adobe: 9.35%). Phase 5
# capped it at 4% when the base case was 2.5%.
TERMINAL_GROWTH_MIN = 0.0
TERMINAL_GROWTH_MAX = 0.06
TERMINAL_GROWTH_STEP = 0.0025

# When to warn that a price rests mostly on the far future (the page shows a yellow note).
# Both are rules of thumb, not part of the Excel valuation: the Excel rows they check are
# valuation C31 and C32. Chosen with Haavard on 16 Nov 2026 after trying real companies
# (Coca-Cola: 88% and a gap of 3.6 points; Adobe: 70% and 8.4 points).
TERMINAL_VALUE_SHARE_WARNING = 0.75      # analysts' rule of thumb: above about 75% the price is fragile
WACC_GAP_WARNING = 0.04                  # below 4 points between WACC and terminal growth is too tight

# ---------------------------------------------------------------------------
# "Does it hold up?" sanity checks (see docs/model.md, "Does it hold up?"). Excel: the checks sheet.
# Rules chosen with Haavard on 4 Dec 2026. Each check turns yellow when its rule is broken.
# ---------------------------------------------------------------------------

# The industry's average cost of capital (WACC), beta, return on capital and margin all come from one table,
# DAMODARAN_INDUSTRIES, at the end of this file. Adobe's Yahoo industry uses its software row: cost of capital 9.34%
# (Excel: checks C19), unlevered beta 1.25 (WACC C32, the page's default beta since 6 Dec 2026) and return on capital
# 29.32% (checks C31; in the terminal value new money earns this, never less than the WACC, Haavard's option C, 7 Dec
# 2026). A company whose industry has no figure gets no industry check, its own beta and the WACC, and the page says so.

# How far our WACC may sit from the industry's, either way, before the check turns yellow. Damodaran's figure is an
# average of hundreds of firms, so a band of 2 percentage points flags real outliers rather than noise.
WACC_INDUSTRY_GAP_WARNING = 0.02

# The "Does it hold up?" backstop (see docs/model.md, "When the model can't value a company"): a DCF price below zero, or
# more than this many times today's market price, gets a red "this model can't value this company" row instead of
# being taken at face value. Micron's boom year once gave $447,722 against $673 (665 times). Haavard's pick on a
# decision card, 7 Dec 2026: judge the answer, not one input, so an absurd result is caught whatever caused it.
CANNOT_VALUE_PRICE_MULTIPLE = 10

# The economy's long-run growth: the Federal Reserve's Summary of Economic Projections, 16 Sep 2026, Table 1,
# "Longer run" medians (federalreserve.gov/monetarypolicy/fomcprojtabl20260916.htm). Real GDP growth 2.0% and PCE
# inflation 2.0% (Excel: checks C22 and C23), about 4.04% a year in dollars. Terminal growth above that would mean the
# company outgrows the whole economy forever.
FED_LONG_RUN_REAL_GDP_GROWTH = 0.02
FED_LONG_RUN_INFLATION = 0.02

# The size speed limit's average growth in dollars: 15% real plus the Fed's long-run inflation (about 17.3%).
SIZE_LIMIT_AVERAGE_GROWTH = (1 + SIZE_LIMIT_REAL_GROWTH) * (1 + FED_LONG_RUN_INFLATION) - 1


# ---------------------------------------------------------------------------
# The sensitivity heatmap (Phase 5)
# ---------------------------------------------------------------------------

# How far above and below the model's own WACC each row of the heatmap sits: 3 points either way in 1-point steps.
# The workbook's table (valuation C37:C41) has half-point steps and 1 point either way; the wider axis is for a
# company whose WACC the reader doubts, a high-beta one such as NVIDIA at 13.3%, which the narrow table could not show
# at 10-11%. Chosen with Haavard on 21 Nov 2026. The rows that do not come from the workbook are not checked against
# Excel (they use the same function).
HEATMAP_WACC_OFFSETS = [-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03]

# The WACC rows the football field's DCF bar covers: the workbook's own table, half a point a row and 1 point either
# way (valuation C37:C41; `Multiples` F87 and G87 are its lowest and highest price). It stays narrow on purpose: with the
# heatmap's 3 points either way a low-WACC company's lowest row sits next to its highest growth rate and the bar would run
# from $24 to $450 for Coca-Cola. Chosen with Haavard on 21 Nov 2026.
FOOTBALL_FIELD_WACC_OFFSETS = [-0.01, -0.005, 0.0, 0.005, 0.01]

# The terminal growth rate of each column of the heatmap: the page's base case (STABLE_GROWTH_RATE) in the middle, half a
# point and one point either side. The workbook's table (valuation D36:H36) is centred on its own 2.5%.
HEATMAP_TERMINAL_GROWTH_RATES = [round(STABLE_GROWTH_RATE + offset, 4) for offset in (-0.01, -0.005, 0.0, 0.005, 0.01)]


# ---------------------------------------------------------------------------
# The second sensitivity table: price at different operating margins and revenue growth (see
# docs/model.md, "Sensitivity to margin and growth"). Each row shifts every forecast year's operating
# margin by this many percentage points, each column shifts every year's revenue growth, and 0 is
# the page's current setting. WACC and terminal growth are not the biggest risks; the margin and
# growth are. Chosen with Haavard on 19 Nov 2026 after trying Adobe and First Solar: a 10-point cut in
# margin costs Adobe $73 a share, a 4-point cut in growth $47.
MARGIN_GROWTH_TABLE_MARGIN_SHIFTS = [-0.10, -0.05, 0.0, 0.05, 0.10]
MARGIN_GROWTH_TABLE_GROWTH_SHIFTS = [-0.04, -0.02, 0.0, 0.02, 0.04]

# ---------------------------------------------------------------------------
# Scenarios: bear, base and bull (see docs/model.md, "Scenarios"). Each scenario shifts every forecast
# year's operating margin and revenue growth, in percentage points, on top of the page's current settings;
# the base case is always the page's own DCF (no shift). Chosen with Haavard on 20 Nov 2026 after trying
# Adobe, Coca-Cola and First Solar: Adobe's bear price ($248) is about the market's, Coca-Cola's bull price
# ($90) is still below it. Excel: scenarios C6:E8. The weights are a judgment, not a fact; the page lets
# the reader change all of them.
# ---------------------------------------------------------------------------
SCENARIO_BEAR_MARGIN_POINTS = -5.0
SCENARIO_BEAR_GROWTH_POINTS = -2.0
SCENARIO_BULL_MARGIN_POINTS = 5.0
SCENARIO_BULL_GROWTH_POINTS = 2.0

# The probabilities as whole percentages, in the order bear, base, bull. They must add up to 100.
SCENARIO_PROBABILITIES_PERCENT = [25, 50, 25]

# How far the boxes on the page let a scenario move the margin or the growth (bear down to minus this,
# bull up to this), and the step of the boxes. Wide enough for a real downturn, narrow enough to keep a
# bear case below the base and a bull case above it.
SCENARIO_SHIFT_LIMIT_POINTS = 20.0
SCENARIO_SHIFT_STEP_POINTS = 0.5

# How far the probabilities may be from adding up to exactly 100% before the page refuses them. It only
# covers the tiny rounding of decimal arithmetic (6% + 57% + 37% as decimals comes to 0.9999999999999999).
SCENARIO_PROBABILITY_TOLERANCE = 1e-9


# The WACC slider (Phase 5). Only used when the box "Set the WACC myself" is ticked; unticked,
# the model works out its own WACC (10.9266%).
# ---------------------------------------------------------------------------

# Range of the WACC slider. The bottom is 7% so it always stays above the top of the terminal
# growth slider (6% since fix B, 10 Dec 2026), because the Gordon growth formula breaks down when terminal growth
# reaches the WACC. Chosen for Phase 5 (6% then, under a 4% top).
WACC_SLIDER_MIN = 0.07
WACC_SLIDER_MAX = 0.14
WACC_SLIDER_STEP = 0.0025

# Where the slider starts when first ticked: close to the model's own 10.93%.
WACC_SLIDER_START = 0.11


# ---------------------------------------------------------------------------
# Chart labels (Phase 5)
# ---------------------------------------------------------------------------

# The name of each forecast year, in the same order as the five-year lists above. The base
# year is FY2025 (Adobe's last reported year, 10-K), so the forecast runs FY2026-FY2030.
FORECAST_YEAR_LABELS = ["FY2026", "FY2027", "FY2028", "FY2029", "FY2030"]

# Other companies have other fiscal year-ends, so their forecast years are simply numbered.
GENERIC_YEAR_LABELS = [f"Year {number}" for number in range(1, STARTING_POINT_YEARS + 1)]


# ---------------------------------------------------------------------------
# News and management (roadmap #11, first part)
# ---------------------------------------------------------------------------

# How many of Yahoo's recent headlines the page shows. Yahoo sends about 10; five is enough to see what
# is going on without a wall of links. Chosen with Haavard on 20 Nov 2026.
NEWS_ITEMS_SHOWN = 5

# How many sentences of Yahoo's description of the company the "About" card shows. Yahoo's text runs to ten or more
# sentences; the first two say what the company does and how it is split up, which is enough for a first visit.
# Chosen by Claude for first-visit upgrade 2 (24 Nov 2026); Haavard can change it.
ABOUT_SUMMARY_SENTENCES = 2

# How many top officers the page shows. Yahoo lists the chairman, CEO and CFO first and then the
# executive vice presidents, so the first five are the people who run the company. Chosen with Haavard
# on 20 Nov 2026.
OFFICERS_SHOWN = 5


# ---------------------------------------------------------------------------
# The verdict badge in the page header (redesign, Phase 2)
# ---------------------------------------------------------------------------

# The DCF price must be more than this far above the market price for the badge to say UNDERVALUED, or more
# than this far below it for OVERVALUED; anything in between is FAIRLY VALUED. 15% is a common rule of thumb
# for a margin of safety, not a result from the model. Chosen with Haavard on 20 Nov 2026.
VERDICT_THRESHOLD = 0.15

# When the DCF price is below MARKET_GAP_LOW or above MARKET_GAP_HIGH times the market price, the header adds a "market
# vs model" line: what growth the market price implies (the reverse DCF) and the analysts' mean target. 0.7 and 1.3 are
# the "within about 30% of the market price" rule used to pick the home examples (lessons.md, 9 Dec 2026), chosen by
# Haavard as option A of the overshoot plan on 11 Dec 2026. A judgement, not a figure from a source.
MARKET_GAP_LOW = 0.7
MARKET_GAP_HIGH = 1.3


# ---------------------------------------------------------------------------
# Searching for a company by name
# ---------------------------------------------------------------------------

# How many matches the page lists. Yahoo sends about five to eight, mixed with futures, funds and foreign copies of the
# same share; after those are dropped, six is enough to find the one you mean. Chosen with Haavard on 21 Nov 2026.
SEARCH_RESULTS_SHOWN = 6

# The fewest characters a search needs: one letter would match half the market.
SEARCH_MIN_CHARACTERS = 2

# How many matches to ask Yahoo for, more than are shown, because many of them are dropped (only company shares are kept).
SEARCH_MATCHES_ASKED = 15

# The shareable link (chosen with Haavard on 21 Nov 2026): the page's address carries the company and the settings, so a
# link opens exactly the same view. The address can be typed by anyone, so what is read from it is checked against these
# limits, and anything outside them is ignored.
LINK_TICKER_MAX_CHARACTERS = 15         # the longest ticker accepted from a link (real tickers are 1 to 10 characters)
LINK_PEERS_MAX_CHARACTERS = 200         # the longest list of peer tickers accepted (8 peers of 10 characters, with commas)
LINK_ONE_OFF_LIMIT_MILLIONS = 1_000_000     # a one-off adjustment above $1 trillion a year is a typing slip, not a number


# ---------------------------------------------------------------------------
# The stock screen: oversold, but still a healthy business
# ---------------------------------------------------------------------------
# All from Haavard's screen brief (thread "Find oversold stocks with healthy businesses", 7 Dec 2026).

# Oversold: at least 20% below the 52-week high, or at least 12 percentage points behind the sector fund over 3 months.
SCREEN_MIN_BELOW_HIGH = 0.20
SCREEN_MIN_SECTOR_GAP = 0.12

# Healthy: net debt under 2.5 times EBITDA, revenue not down more than 5%, operating margin not down more than 5 points.
QUALITY_MAX_NET_DEBT_TO_EBITDA = 2.5
QUALITY_MAX_REVENUE_FALL = 0.05
QUALITY_MAX_MARGIN_FALL = 0.05

# Yahoo's sectors for banks, insurers and property trusts, which get "not tested" instead of the health checks: for a bank
# debt is the raw material, and property trusts must pay most profit out (plan doc, Claude's pick, accepted 7 Dec 2026).
QUALITY_NOT_TESTED_SECTORS = ("Financial Services", "Real Estate")

# Which stocks the screen looks at: US and Oslo companies worth more than $2 billion (Haavard's brief, 7 Dec 2026),
# in $ millions like the rest of the lab.
SCREEN_MIN_MARKET_CAP_USD_MILLIONS = 2_000

# Yahoo's codes for the main US exchanges: Nasdaq (NMS, NGM, NCM), NYSE (NYQ) and NYSE American (ASE). Yahoo also lists
# over-the-counter lines (PNK and others) as "us"; they are mostly foreign shares already counted at home, so they are
# left out (plan doc, 7 Dec 2026).
SCREEN_US_EXCHANGES = ("NMS", "NGM", "NCM", "NYQ", "ASE")

# Each Yahoo sector and the fund it is compared with: the eleven Select Sector SPDR funds, one per S&P 500 sector
# (State Street, ssga.com). Oslo stocks are compared with the OBX index of Oslo's 25 most traded shares (Euronext).
SCREEN_SECTOR_FUNDS = {
    "Basic Materials": "XLB",
    "Communication Services": "XLC",
    "Consumer Cyclical": "XLY",
    "Consumer Defensive": "XLP",
    "Energy": "XLE",
    "Financial Services": "XLF",
    "Healthcare": "XLV",
    "Industrials": "XLI",
    "Real Estate": "XLRE",
    "Technology": "XLK",
    "Utilities": "XLU",
}
SCREEN_OSLO_BENCHMARK = "OBX.OL"

# Three months in trading days: about 252 trading days a year, so 63 a quarter.
SCREEN_RETURN_TRADING_DAYS = 63

# One month in trading days (252 a year / 12), for the timing column: has the fall stopped against the sector?
SCREEN_TIMING_TRADING_DAYS = 21

# Fresh prices (lessons.md, 10 Dec 2026). On 9 Dec 2026 Yahoo's price history still ended on 8 Dec when the nightly job
# ran, so every 1- and 3-month return gap was yesterday's. Now the job compares each share's last close with the date of
# its live quote. If any sector fund is behind, it waits 10 minutes and asks again, 3 times in all, and then stops
# without saving rather than publish old gaps for a whole sector (three 10-minute waits fit easily in the 90-minute job).
# A stock that is behind only affects itself: it gets blank returns, never yesterday's, is listed by ticker in
# summary.json, and the rest are saved (Haavard's pick, 14 Dec 2026, after a 2% limit on lagging stocks stopped the
# runs of 11 and 12 Dec over 42 stocks).
SCREEN_FRESH_PRICE_TRIES = 3
SCREEN_FRESH_PRICE_WAIT_SECONDS = 600

# ---------------------------------------------------------------------------
# The hit rate: did the screen's picks beat their own sector fund?
# ---------------------------------------------------------------------------
# Plan doc (7 Dec 2026, Haavard's "go"): each pick is compared with its own sector fund (OBX for Oslo, both in kroner)
# after 1, 3 and 6 months, counted in trading days (about 21 a month).
HIT_RATE_HORIZONS_TRADING_DAYS = {"1 month": 21, "3 months": 63, "6 months": 126}

# A pick counts as stopped trading (bought out or delisted) when its last price is more than 7 calendar days older than
# its fund's, about five trading days: longer than any normal exchange holiday.
STOPPED_TRADING_DAYS = 7


# ---------------------------------------------------------------------------
# Damodaran's industry averages (the industry map, analyst review fix, 10 Dec 2026). See docs/model.md, "Industry
# figures from Damodaran".
# ---------------------------------------------------------------------------

# Aswath Damodaran's (NYU Stern) averages for 94 US industries, data as of January 2026, one row per industry, in his
# order and his exact spelling (his "Heathcare" and "Rubber& Tires" included). Each row holds four numbers, from four of
# his pages (pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/...), all "Last Updated in January 2026":
#   1. unlevered beta corrected for cash, "Betas by Sector (US)", Betas.html
#   2. cost of capital (the industry's WACC), "Cost of Equity and Capital (US)", wacc.html
#   3. return on capital (ROC), "Economic Value Added (EVA) by Sector (US)", EVA.html; None where his table says NA
#      (banks and brokers, whose debt is raw material rather than capital)
#   4. pre-tax unadjusted operating margin, "Operating and Net Margins by Industry (US)", margin.html
# The software, semiconductor and computer rows are the ones already typed into the Excel model (WACC C32, checks C19
# and C31, starting point C96); the rest were read from the same four pages on 10 Dec 2026.
DAMODARAN_INDUSTRIES = {
    "Advertising":                              (1.01, 0.0781, 0.2772, 0.1007),
    "Aerospace/Defense":                        (0.87, 0.0760, 0.1601, 0.0865),
    "Air Transport":                            (0.76, 0.0672, 0.0793, 0.0532),
    "Apparel":                                  (0.79, 0.0713, 0.1577, 0.0911),
    "Auto & Truck":                             (1.31, 0.0938, 0.0225, 0.0232),
    "Auto Parts":                               (1.13, 0.0818, 0.0898, 0.0567),
    "Bank (Money Center)":                      (0.44, 0.0498, None, 0.0000),
    "Banks (Regional)":                         (0.37, 0.0498, None, 0.0000),
    "Beverage (Alcoholic)":                     (0.63, 0.0648, 0.1574, 0.2276),
    "Beverage (Soft)":                          (0.58, 0.0633, 0.2903, 0.2053),
    "Broadcasting":                             (0.32, 0.0509, 0.1457, 0.1233),
    "Brokerage & Investment Banking":           (0.68, 0.0608, None, 0.0000),
    "Building Materials":                       (0.96, 0.0785, 0.2016, 0.1264),
    "Business & Consumer Services":             (0.81, 0.0723, 0.2830, 0.1227),
    "Cable TV":                                 (0.36, 0.0520, 0.1206, 0.1849),
    "Chemical (Basic)":                         (0.64, 0.0622, 0.0372, 0.0267),
    "Chemical (Diversified)":                   (0.41, 0.0523, 0.0405, 0.0329),
    "Chemical (Specialty)":                     (0.82, 0.0725, 0.1095, 0.1217),
    "Coal & Related Energy":                    (1.18, 0.0841, -0.0476, -0.0402),
    "Computer Services":                        (0.96, 0.0783, 0.2635, 0.0741),
    "Computers/Peripherals":                    (1.32, 0.0971, 0.4476, 0.2248),
    "Construction Supplies":                    (1.05, 0.0829, 0.1671, 0.1523),
    "Diversified":                              (0.84, 0.0730, 0.1482, 0.2273),
    "Drugs (Biotechnology)":                    (1.08, 0.0849, 0.0353, 0.0897),
    "Drugs (Pharmaceutical)":                   (0.92, 0.0785, 0.1695, 0.2954),
    "Education":                                (0.72, 0.0675, 0.1594, 0.1401),
    "Electrical Equipment":                     (1.19, 0.0899, 0.1560, 0.0953),
    "Electronics (Consumer & Office)":          (0.93, 0.0763, -0.0835, -0.0449),
    "Electronics (General)":                    (0.94, 0.0785, 0.1791, 0.1042),
    "Engineering/Construction":                 (1.14, 0.0869, 0.2532, 0.0649),
    "Entertainment":                            (0.76, 0.0713, 0.1242, 0.1060),
    "Environmental & Waste Services":           (0.82, 0.0743, 0.3175, 0.1461),
    "Farming/Agriculture":                      (0.85, 0.0727, 0.0728, 0.0545),
    "Financial Svcs. (Non-bank & Insurance)":   (0.33, 0.0500, None, 0.1848),
    "Food Processing":                          (0.47, 0.0579, 0.1595, 0.1063),
    "Food Wholesalers":                         (0.65, 0.0653, 0.1784, 0.0261),
    "Furn/Home Furnishings":                    (0.65, 0.0653, 0.1059, 0.0659),
    "Green & Renewable Energy":                 (0.47, 0.0604, 0.0364, 0.1987),
    "Healthcare Products":                      (0.86, 0.0754, 0.1698, 0.1534),
    "Healthcare Support Services":              (0.74, 0.0683, 0.3119, 0.0300),
    "Heathcare Information and Technology":     (1.02, 0.0822, 0.1372, 0.1471),
    "Homebuilding":                             (0.85, 0.0727, 0.1491, 0.1257),
    "Hospitals/Healthcare Facilities":          (0.56, 0.0619, 0.2216, 0.1336),
    "Hotel/Gaming":                             (0.88, 0.0736, 0.1458, 0.1939),
    "Household Products":                       (0.74, 0.0703, 0.3442, 0.1862),
    "Information Services":                     (0.76, 0.0700, 0.2217, 0.1189),
    "Insurance (General)":                      (0.58, 0.0634, 0.4451, 0.2131),
    "Insurance (Life)":                         (0.53, 0.0560, 0.1077, 0.1061),
    "Insurance (Prop/Cas.)":                    (0.46, 0.0578, 0.1849, 0.1525),
    "Investments & Asset Management":           (0.59, 0.0613, 0.1425, 0.2550),
    "Machinery":                                (0.89, 0.0770, 0.2441, 0.1586),
    "Metals & Mining":                          (1.01, 0.0820, 0.2704, 0.2385),
    "Office Equipment & Services":              (1.04, 0.0792, 0.1826, 0.1073),
    "Oil/Gas (Integrated)":                     (0.28, 0.0507, 0.0845, 0.1125),
    "Oil/Gas (Production and Exploration)":     (0.58, 0.0625, 0.1373, 0.2542),
    "Oil/Gas Distribution":                     (0.47, 0.0578, 0.1235, 0.2578),
    "Oilfield Svcs/Equip.":                     (0.79, 0.0704, 0.1194, 0.0465),
    "Packaging & Container":                    (0.75, 0.0675, 0.1482, 0.0958),
    "Paper/Forest Products":                    (0.77, 0.0693, 0.1041, 0.0634),
    "Power":                                    (0.31, 0.0501, 0.0692, 0.2147),
    "Precious Metals":                          (0.83, 0.0747, 0.2545, 0.4039),
    "Publishing & Newspapers":                  (0.51, 0.0595, 0.1763, 0.0998),
    "R.E.I.T.":                                 (0.40, 0.0532, 0.0320, 0.2464),
    "Real Estate (Development)":                (0.56, 0.0582, 0.0704, 0.2153),
    "Real Estate (General/Diversified)":        (0.63, 0.0625, 0.0519, 0.2145),
    "Real Estate (Operations & Services)":      (0.86, 0.0741, 0.0594, 0.0285),
    "Recreation":                               (0.74, 0.0676, 0.0802, 0.0969),
    "Reinsurance":                              (0.58, 0.0564, 0.1014, 0.0721),
    "Restaurant/Dining":                        (0.78, 0.0716, 0.1836, 0.1579),
    "Retail (Automotive)":                      (0.71, 0.0678, 0.1219, 0.0624),
    "Retail (Building Supply)":                 (1.32, 0.0951, 0.3495, 0.1194),
    "Retail (Distributors)":                    (0.80, 0.0722, 0.1611, 0.1010),
    "Retail (General)":                         (0.78, 0.0727, 0.1359, 0.0680),
    "Retail (Grocery and Food)":                (0.85, 0.0724, 0.0676, 0.0229),
    "Retail (REITs)":                           (0.44, 0.0557, 0.0516, 0.4025),
    "Retail (Special Lines)":                   (1.00, 0.0801, 0.2154, 0.0773),
    "Rubber& Tires":                            (0.15, 0.0448, 0.0317, 0.0224),
    "Semiconductor":                            (1.50, 0.1055, 0.2723, 0.3533),
    "Semiconductor Equip":                      (1.39, 0.0989, 0.2840, 0.2617),
    "Shipbuilding & Marine":                    (0.66, 0.0669, 0.1199, 0.1260),
    "Shoe":                                     (1.00, 0.0801, 0.2093, 0.0903),
    "Software (Entertainment)":                 (1.02, 0.0844, 0.2702, 0.3385),
    "Software (Internet)":                      (1.59, 0.1066, 0.0343, 0.0369),
    "Software (System & Application)":          (1.25, 0.0934, 0.2932, 0.3298),
    "Steel":                                    (0.94, 0.0776, 0.0672, 0.0410),
    "Telecom (Wireless)":                       (0.39, 0.0548, 0.1037, 0.2098),
    "Telecom. Equipment":                       (0.89, 0.0772, 0.2547, 0.2070),
    "Telecom. Services":                        (0.38, 0.0539, 0.1204, 0.2047),
    "Tobacco":                                  (0.69, 0.0694, 0.6308, 0.4354),
    "Transportation":                           (0.71, 0.0672, 0.1300, 0.0757),
    "Transportation (Railroads)":               (0.81, 0.0727, 0.1424, 0.3741),
    "Trucking":                                 (0.87, 0.0752, 0.0930, 0.0689),
    "Utility (General)":                        (0.15, 0.0436, 0.0599, 0.2349),
    "Utility (Water)":                          (0.28, 0.0493, 0.0896, 0.3372),
}

# Damodaran's financial industries: the ones his "Total Market (without financials)" row leaves out. For a bank,
# broker or insurer, debt is raw material rather than a way of paying for the business, so an "unlevered" beta, a
# return on capital and an operating margin mean little (Damodaran, "Investment Valuation", 3rd ed., ch. 21). These
# rows give the model no figures: such a company keeps its own (limited) beta, reinvests at the WACC and gets no
# industry WACC check, as before. Without this, Visa (Yahoo: "Credit Services") would get a beta of about 0.35.
DAMODARAN_FINANCIAL_INDUSTRIES = (
    "Bank (Money Center)", "Banks (Regional)", "Brokerage & Investment Banking",
    "Financial Svcs. (Non-bank & Insurance)", "Insurance (General)", "Insurance (Life)", "Insurance (Prop/Cas.)",
    "Investments & Asset Management", "Reinsurance",
)

# Which Damodaran row each Yahoo Finance industry uses: all 145 industries in Yahoo's 11 sectors, as Yahoo listed them
# on 10 Dec 2026 (yfinance Sector(...).industries), sector by sector. Most are the obvious match. The close calls,
# chosen by Claude on 10 Dec 2026 for Haavard to review (docs/decisions.md):
# - Internet Content & Information and Electronic Gaming & Multimedia: Software (Entertainment). Damodaran's aggregates
#   (DollarUS.html, January 2026) give that row $617bn of revenue and a $5.56tn market value, which only fits with
#   Alphabet and Meta in it; his "Software (Internet)" row is 29 small firms with $36bn of revenue between them.
# - Consumer Electronics: Computers/Peripherals, where Damodaran's aggregates put Apple ($674bn of revenue); his
#   "Electronics (Consumer & Office)" row is 8 small firms with $2.5bn of revenue and a return on capital of -8.35%.
# - Travel Services (Booking, Expedia, cruise lines): Hotel/Gaming, the travel row Damodaran has.
# - Oil & Gas Refining & Marketing: Oil/Gas (Integrated); refining and selling fuel is the downstream half of an
#   integrated oil company, and Damodaran has no refining row.
# - Financial Data & Stock Exchanges (S&P Global, Moody's, MSCI): Information Services, a non-financial row.
# - Utilities: Regulated Electric and Independent Power Producers use Power (46 firms, the big electric utilities);
#   Diversified and Regulated Gas use Utility (General).
YAHOO_TO_DAMODARAN = {
    # Basic Materials
    "Specialty Chemicals": "Chemical (Specialty)",
    "Gold": "Precious Metals",
    "Copper": "Metals & Mining",
    "Building Materials": "Building Materials",
    "Steel": "Steel",
    "Agricultural Inputs": "Chemical (Basic)",
    "Chemicals": "Chemical (Basic)",
    "Other Industrial Metals & Mining": "Metals & Mining",
    "Silver": "Precious Metals",
    "Lumber & Wood Production": "Paper/Forest Products",
    "Aluminum": "Metals & Mining",
    "Other Precious Metals & Mining": "Precious Metals",
    "Coking Coal": "Coal & Related Energy",
    "Paper & Paper Products": "Paper/Forest Products",
    # Communication Services
    "Internet Content & Information": "Software (Entertainment)",
    "Telecom Services": "Telecom. Services",
    "Entertainment": "Entertainment",
    "Advertising Agencies": "Advertising",
    "Electronic Gaming & Multimedia": "Software (Entertainment)",
    "Publishing": "Publishing & Newspapers",
    "Broadcasting": "Broadcasting",
    # Consumer Cyclical
    "Internet Retail": "Retail (General)",
    "Auto Manufacturers": "Auto & Truck",
    "Restaurants": "Restaurant/Dining",
    "Home Improvement Retail": "Retail (Building Supply)",
    "Travel Services": "Hotel/Gaming",
    "Apparel Retail": "Retail (Special Lines)",
    "Auto Parts": "Auto Parts",
    "Lodging": "Hotel/Gaming",
    "Specialty Retail": "Retail (Special Lines)",
    "Packaging & Containers": "Packaging & Container",
    "Auto & Truck Dealerships": "Retail (Automotive)",
    "Residential Construction": "Homebuilding",
    "Footwear & Accessories": "Shoe",
    "Furnishings, Fixtures & Appliances": "Furn/Home Furnishings",
    "Leisure": "Recreation",
    "Resorts & Casinos": "Hotel/Gaming",
    "Apparel Manufacturing": "Apparel",
    "Gambling": "Hotel/Gaming",
    "Personal Services": "Business & Consumer Services",
    "Luxury Goods": "Apparel",
    "Recreational Vehicles": "Recreation",
    "Department Stores": "Retail (General)",
    "Textile Manufacturing": "Apparel",
    # Consumer Defensive
    "Discount Stores": "Retail (General)",
    "Beverages - Non-Alcoholic": "Beverage (Soft)",
    "Household & Personal Products": "Household Products",
    "Tobacco": "Tobacco",
    "Packaged Foods": "Food Processing",
    "Confectioners": "Food Processing",
    "Food Distribution": "Food Wholesalers",
    "Farm Products": "Farming/Agriculture",
    "Grocery Stores": "Retail (Grocery and Food)",
    "Beverages - Brewers": "Beverage (Alcoholic)",
    "Education & Training Services": "Education",
    "Beverages - Wineries & Distilleries": "Beverage (Alcoholic)",
    # Energy
    "Oil & Gas Integrated": "Oil/Gas (Integrated)",
    "Oil & Gas Midstream": "Oil/Gas Distribution",
    "Oil & Gas E&P": "Oil/Gas (Production and Exploration)",
    "Oil & Gas Refining & Marketing": "Oil/Gas (Integrated)",
    "Oil & Gas Equipment & Services": "Oilfield Svcs/Equip.",
    "Uranium": "Coal & Related Energy",
    "Oil & Gas Drilling": "Oilfield Svcs/Equip.",
    "Thermal Coal": "Coal & Related Energy",
    # Financial Services
    "Banks - Diversified": "Bank (Money Center)",
    "Credit Services": "Financial Svcs. (Non-bank & Insurance)",
    "Insurance - Diversified": "Insurance (General)",
    "Asset Management": "Investments & Asset Management",
    "Capital Markets": "Brokerage & Investment Banking",
    "Banks - Regional": "Banks (Regional)",
    "Insurance - Property & Casualty": "Insurance (Prop/Cas.)",
    "Financial Data & Stock Exchanges": "Information Services",
    "Insurance Brokers": "Insurance (General)",
    "Insurance - Life": "Insurance (Life)",
    "Shell Companies": "Financial Svcs. (Non-bank & Insurance)",
    "Insurance - Specialty": "Insurance (Prop/Cas.)",
    "Insurance - Reinsurance": "Reinsurance",
    "Mortgage Finance": "Financial Svcs. (Non-bank & Insurance)",
    "Financial Conglomerates": "Financial Svcs. (Non-bank & Insurance)",
    # Healthcare
    "Drug Manufacturers - General": "Drugs (Pharmaceutical)",
    "Biotechnology": "Drugs (Biotechnology)",
    "Diagnostics & Research": "Healthcare Products",
    "Medical Devices": "Healthcare Products",
    "Healthcare Plans": "Healthcare Support Services",
    "Medical Instruments & Supplies": "Healthcare Products",
    "Medical Distribution": "Healthcare Support Services",
    "Medical Care Facilities": "Hospitals/Healthcare Facilities",
    "Drug Manufacturers - Specialty & Generic": "Drugs (Pharmaceutical)",
    "Health Information Services": "Heathcare Information and Technology",
    "Pharmaceutical Retailers": "Retail (Special Lines)",
    # Industrials
    "Aerospace & Defense": "Aerospace/Defense",
    "Specialty Industrial Machinery": "Machinery",
    "Railroads": "Transportation (Railroads)",
    "Farm & Heavy Construction Machinery": "Machinery",
    "Engineering & Construction": "Engineering/Construction",
    "Building Products & Equipment": "Building Materials",
    "Specialty Business Services": "Business & Consumer Services",
    "Industrial Distribution": "Retail (Distributors)",
    "Integrated Freight & Logistics": "Transportation",
    "Waste Management": "Environmental & Waste Services",
    "Electrical Equipment & Parts": "Electrical Equipment",
    "Conglomerates": "Diversified",
    "Rental & Leasing Services": "Business & Consumer Services",
    "Airlines": "Air Transport",
    "Trucking": "Trucking",
    "Tools & Accessories": "Machinery",
    "Consulting Services": "Business & Consumer Services",
    "Metal Fabrication": "Machinery",
    "Security & Protection Services": "Business & Consumer Services",
    "Marine Shipping": "Shipbuilding & Marine",
    "Pollution & Treatment Controls": "Environmental & Waste Services",
    "Staffing & Employment Services": "Business & Consumer Services",
    "Airports & Air Services": "Transportation",
    "Business Equipment & Supplies": "Office Equipment & Services",
    "Infrastructure Operations": "Engineering/Construction",
    # Real Estate
    "REIT - Specialty": "R.E.I.T.",
    "REIT - Healthcare Facilities": "R.E.I.T.",
    "REIT - Industrial": "R.E.I.T.",
    "REIT - Retail": "Retail (REITs)",
    "REIT - Residential": "R.E.I.T.",
    "Real Estate Services": "Real Estate (Operations & Services)",
    "REIT - Diversified": "R.E.I.T.",
    "REIT - Hotel & Motel": "R.E.I.T.",
    "REIT - Mortgage": "R.E.I.T.",
    "REIT - Office": "R.E.I.T.",
    "Real Estate - Development": "Real Estate (Development)",
    "Real Estate - Diversified": "Real Estate (General/Diversified)",
    # Technology
    "Semiconductors": "Semiconductor",
    "Software - Infrastructure": "Software (System & Application)",
    "Consumer Electronics": "Computers/Peripherals",
    "Software - Application": "Software (System & Application)",
    "Computer Hardware": "Computers/Peripherals",
    "Communication Equipment": "Telecom. Equipment",
    "Semiconductor Equipment & Materials": "Semiconductor Equip",
    "Information Technology Services": "Computer Services",
    "Electronic Components": "Electronics (General)",
    "Scientific & Technical Instruments": "Electronics (General)",
    "Electronics & Computer Distribution": "Retail (Distributors)",
    "Solar": "Green & Renewable Energy",
    # Utilities
    "Utilities - Regulated Electric": "Power",
    "Utilities - Independent Power Producers": "Power",
    "Utilities - Diversified": "Utility (General)",
    "Utilities - Regulated Gas": "Utility (General)",
    "Utilities - Renewable": "Green & Renewable Energy",
    "Utilities - Regulated Water": "Utility (Water)",
}

# Adobe's industry as Yahoo Finance names it. The Excel model compares Adobe with Damodaran's software row (checks C19),
# so Adobe's page uses this even when Yahoo's profile cannot be reached.
ADOBE_INDUSTRY = "Software - Infrastructure"
