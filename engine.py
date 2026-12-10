"""The engine: turns a company's figures and the page's settings into every number the page shows.

It sits between data.py (which fetches) and app.py (which draws). It picks the forecast assumptions, the beta and
the cost of debt, gathers the DCF's inputs, runs the DCF, the multiples and the checks through valuation.py, and
puts together the overview numbers. It imports no Streamlit, so the same numbers could feed another page later
(docs/decisions.md, 7 Dec 2026). The maths itself stays in valuation.py (guard rail 5); this file only connects it.

A few steps need the company's industry from its Yahoo profile. The page passes in its own remembered lookup as
profile_lookup; without one, the industry is simply left out.
"""

import assumptions
import valuation


def is_base_case(company):
    """Say whether this is the company the hand-chosen assumptions were made for (Adobe)."""
    return company["ticker"] == assumptions.BASE_CASE_TICKER


def last_year_growth(company):
    """Return a company's revenue growth last year (last year's revenue over the year before's, minus one), or None
    when either year's revenue is missing or not above zero.
    """
    revenue, prior = company.get("revenue"), company.get("prior_year_revenue")
    if not revenue or not prior or revenue <= 0 or prior <= 0:
        return None
    return valuation.revenue_growth(revenue, prior)


def industry_key(industry):
    """Write an industry name the way the lookups compare it: no capitals, no spaces at the ends, and one kind of dash with
    a space either side, because Yahoo has written "Utilities—Regulated Electric" as well as "Utilities - Regulated Electric",
    and Financial Modeling Prep can differ slightly again.
    """
    plain = industry.replace("\u2014", "-").replace("\u2013", "-")
    return " - ".join(part.strip() for part in plain.split("-")).strip().casefold()


def damodaran_industry(industry):
    """Find the name of the Damodaran industry a Yahoo Finance industry uses (assumptions.YAHOO_TO_DAMODARAN), for example
    "Restaurant/Dining" for "Restaurants". Returns None for a missing industry or one the map does not know.
    """
    if not industry:
        return None
    wanted = industry_key(industry)
    for name, row in assumptions.YAHOO_TO_DAMODARAN.items():
        if industry_key(name) == wanted:
            return row
    return None


def damodaran_figures(industry):
    """Look up the Damodaran figures for a Yahoo Finance industry: its unlevered beta, cost of capital, return on capital
    and operating margin. Returns None when the industry is missing or unknown, and for banks, brokers and insurers,
    whose figures mean little (assumptions.DAMODARAN_FINANCIAL_INDUSTRIES).
    """
    name = damodaran_industry(industry)
    if name is None or name in assumptions.DAMODARAN_FINANCIAL_INDUSTRIES:
        return None
    unlevered_beta, cost_of_capital, return_on_capital, operating_margin = assumptions.DAMODARAN_INDUSTRIES[name]
    return {"name": name, "unlevered_beta": unlevered_beta, "cost_of_capital": cost_of_capital,
            "return_on_capital": return_on_capital, "operating_margin": operating_margin}


def industry_figure(industry, figure):
    """Return one of the industry's Damodaran figures (see damodaran_figures), or None when it has none."""
    figures = damodaran_figures(industry)
    return None if figures is None else figures[figure]


def industry_margin_cap(industry):
    """Return the industry's operating margin, the highest a fast grower's margin target may reach, or None for an
    industry with no figure."""
    return industry_figure(industry, "operating_margin")


def highest_industry_margin_cap():
    """Return the highest operating margin of any industry with figures, the cap a fast grower gets when its own industry
    has none (Haavard's choice, 4 Dec 2026)."""
    return max(
        row[3] for name, row in assumptions.DAMODARAN_INDUSTRIES.items()
        if name not in assumptions.DAMODARAN_FINANCIAL_INDUSTRIES
    )


def industry_unlevered_beta(industry):
    """Return the industry's unlevered beta, or None for an industry with no figure."""
    return industry_figure(industry, "unlevered_beta")


def industry_return_on_capital(industry):
    """Return the industry's return on capital, or None for an industry with no figure (including Damodaran's NA rows)."""
    return industry_figure(industry, "return_on_capital")


def add_return_on_capital(company, profile_lookup=None):
    """Add the company's industry and the industry's return on capital to its figures, whichever beta the reader picked,
    because the terminal value reinvests at that return (Haavard's option C, 7 Dec 2026). None means no industry
    figure, and the terminal value then uses the WACC.
    """
    industry = company_industry(company, profile_lookup)
    return dict(company, industry=industry, industry_return_on_capital=industry_return_on_capital(industry))


def industry_cost_of_capital(industry):
    """Return the industry's average cost of capital (WACC), or None for an industry with no figure."""
    return industry_figure(industry, "cost_of_capital")


def fast_grower_plan(company):
    """For a company other than Adobe that grew faster than the fast-grower threshold last year, say how its starting
    point differs: its growth last year, the number of forecast years, last year's margin, the peers' median margin
    (None with too few peers), the margin cap and whether it is the company's own industry's ("cap_is_own_industry": when
    the industry is not in the table, the highest industry margin in it is used instead, Haavard's choice 4 Dec 2026) and
    the margin it climbs to. Returns None for Adobe and for every company that is not a fast grower (see docs/model.md, "Fast growers").

    A fast grower in a boom-and-bust industry that made an operating loss in its recent history ("loss_year", see
    add_industry) is "cyclical": True (Haavard's option B and loss-year rule, 7 Dec 2026). It is not projected forward
    from its boom year: growth starts no higher than CYCLICAL_GROWTH_CEILING ("starting_growth"), the forecast keeps the
    usual five years, and the margin moves to its industry's margin, down as well as up (see docs/model.md, "Cyclical companies").

    Any other fast grower whose own industry has a Damodaran margin moves to that margin by the last forecast year, down
    as well as up, as competition catches up ("years_to_target"); and one with revenue of SIZE_LIMIT_REVENUE or more starts
    its growth no higher than the size speed limit ("starting_growth", "size_limited"). Option 2, 10 Dec 2026.
    """
    if is_base_case(company):
        return None
    growth = last_year_growth(company)
    if growth is None or not valuation.is_fast_grower(growth, assumptions.FAST_GROWER_THRESHOLD):
        return None
    margin = valuation.operating_margin(company["ebit"], company["revenue"])
    peer_median = valuation.median_of_available(company.get("peer_operating_margin") or [], assumptions.MINIMUM_PEERS)
    own_cap = industry_margin_cap(company.get("industry"))
    cap = own_cap if own_cap is not None else highest_industry_margin_cap()
    cyclical = (
        valuation.is_cyclical(company.get("industry"), assumptions.CYCLICAL_INDUSTRIES)
        and company.get("loss_year") is True and own_cap is not None
    )
    if cyclical:
        return {
            "growth": growth,
            "cyclical": True,
            "starting_growth": valuation.cap_starting_growth(growth, assumptions.CYCLICAL_GROWTH_CEILING),
            "years": assumptions.STARTING_POINT_YEARS,
            "last_margin": margin,
            "peer_median_margin": peer_median,
            "industry_margin_cap": cap,
            "cap_is_own_industry": True,
            "target_margin": own_cap,
            "size_limited": False,
            "years_to_target": assumptions.YEARS_TO_TARGET_MARGIN,
        }
    years = valuation.forecast_years(
        growth, assumptions.FAST_GROWER_THRESHOLD, assumptions.STARTING_POINT_YEARS, assumptions.FAST_GROWER_YEARS,
    )
    size_limited = company["revenue"] >= assumptions.SIZE_LIMIT_REVENUE
    starting_growth = growth
    if size_limited:
        ceiling = valuation.size_growth_ceiling(assumptions.SIZE_LIMIT_AVERAGE_GROWTH, assumptions.TERMINAL_GROWTH_RATE, years)
        starting_growth = valuation.cap_starting_growth(growth, ceiling)
    if own_cap is not None:
        target = own_cap
        years_to_target = years
    else:
        target = valuation.target_margin(margin, peer_median, cap)
        years_to_target = assumptions.YEARS_TO_TARGET_MARGIN
    return {
        "growth": growth,
        "cyclical": False,
        "starting_growth": starting_growth,
        "size_limited": size_limited and starting_growth < growth,
        "years": years,
        "last_margin": margin,
        "peer_median_margin": peer_median,
        "industry_margin_cap": cap,
        "cap_is_own_industry": own_cap is not None,
        "target_margin": target,
        "years_to_target": years_to_target,
    }


def add_industry(company, profile_lookup=None, history_lookup=None):
    """Add the company's industry to its figures when it is a fast grower, because its margin cap depends on it.
    Figures from Financial Modeling Prep already carry it; otherwise it is read from Yahoo's profile. Other companies
    are returned as they are, so they cost no extra request. If neither can give it, the margin target has no cap.

    For a fast grower in a cyclical industry it also adds "loss_year": whether its recent history (history_lookup) shows
    an operating loss, which decides cyclical mode (Haavard's rule, 7 Dec 2026). None when the history cannot be read.
    """
    if is_base_case(company):
        return company
    growth = last_year_growth(company)
    if growth is None or not valuation.is_fast_grower(growth, assumptions.FAST_GROWER_THRESHOLD):
        return company
    industry = company.get("industry")
    if not industry and profile_lookup is not None:
        try:
            industry = profile_lookup(company["ticker"])["industry"]
        except (ValueError, KeyError, TypeError):
            industry = None
    company = dict(company, industry=industry or None)
    if valuation.is_cyclical(industry, assumptions.CYCLICAL_INDUSTRIES) and "loss_year" not in company:
        loss_year = None
        if history_lookup is not None:
            try:
                loss_year = valuation.has_loss_year(history_lookup(company["ticker"])["operating_income"])
            except (ValueError, KeyError, TypeError):
                loss_year = None
        company = dict(company, loss_year=loss_year)
    return company


def company_industry(company, profile_lookup=None):
    """Find the company's industry: from its figures when they carry it, Adobe's from the Excel model, otherwise from its
    profile, which the "About" box has already fetched (so it costs no extra request). None when none has it.
    """
    if company.get("industry"):
        return company["industry"]
    if is_base_case(company):
        return assumptions.ADOBE_INDUSTRY
    if profile_lookup is None:
        return None
    try:
        return profile_lookup(company["ticker"])["industry"]
    except (ValueError, KeyError, TypeError):
        return None


def forecast_assumptions(company):
    """Pick the forecast assumptions for a company: Adobe's hand-chosen ones, or, for any
    other company, a starting point worked out from its own last reported year.

    Returns growth rates, operating margins, tax rate, D&A %, capex % and working capital %
    in the shapes the DCF takes. Stops with a plain error if the starting point cannot be
    worked out, for example when the company made no profit before tax.
    """
    if is_base_case(company):
        return dict(
            growth_rates=assumptions.GROWTH_RATES,
            operating_margins=assumptions.OPERATING_MARGINS,
            tax_rate=assumptions.TAX_RATE,
            da_pcts=assumptions.DA_PCTS,
            capex_pcts=assumptions.CAPEX_PCTS,
            wc_pcts=assumptions.WC_PCTS,
        )
    ratios = valuation.last_year_ratios(
        revenue=company["revenue"],
        prior_revenue=company["prior_year_revenue"],
        ebit=company["ebit"],
        income_tax=company["income_tax"],
        income_before_tax=company["income_before_tax"],
        depreciation_and_amortisation=company["depreciation_and_amortisation"],
        capex=company["capex"],
        cash_from_working_capital=company["cash_from_working_capital"],
    )
    plan = fast_grower_plan(company)
    ceiling = company_tax_ceiling(company)
    if plan is None:
        return valuation.starting_point_assumptions(
            ratios, assumptions.TERMINAL_GROWTH_RATE, assumptions.STARTING_POINT_YEARS,
            normal_tax_rate=assumptions.NORMAL_TAX_RATE, tax_ceiling=ceiling,
        )
    return valuation.starting_point_assumptions(
        ratios, assumptions.TERMINAL_GROWTH_RATE, plan["years"],
        normal_tax_rate=assumptions.NORMAL_TAX_RATE, tax_ceiling=ceiling,
        margin_target=plan["target_margin"], years_to_target=plan["years_to_target"],
        growth_ceiling=plan["starting_growth"],
    )


def company_tax_ceiling(company):
    """Find the highest tax rate the forecast may use for a company other than Adobe, from its country and industry
    in its figures and the ceilings in assumptions.py (see valuation.tax_ceiling).
    """
    return valuation.tax_ceiling(
        company.get("country"), company.get("industry"), assumptions.PETROLEUM_TAX_CEILINGS,
        assumptions.PETROLEUM_INDUSTRIES, assumptions.TAX_CEILING,
    )


def last_year_tax_rate(company):
    """Return last year's tax rate for a company other than Adobe (income tax divided by pre-tax income),
    or None for Adobe or when there was no pre-tax profit to divide by.
    """
    if is_base_case(company):
        return None
    return valuation.ratio_or_none(company["income_tax"], company["income_before_tax"])


def limited_inputs(company):
    """List the WACC and forecast inputs that hit one of the model's limits (analyst review fix, 10 Dec 2026), so the
    page can say so: for each, which input ("tax_rate", "cost_of_debt" or "beta"), the figure from the data, the figure
    used, and which limit ("petroleum", "oecd", "aaa_floor", "beta_floor" or "beta_ceiling"). Adobe's inputs are the
    Excel model's own and never limited. An empty list when nothing hit a limit.
    """
    if is_base_case(company):
        return []
    limited = []
    rate = last_year_tax_rate(company)
    ceiling = company_tax_ceiling(company)
    if rate is not None and rate > ceiling:
        kind = "oecd" if ceiling == assumptions.TAX_CEILING else "petroleum"
        limited.append({"input": "tax_rate", "reported": rate, "used": ceiling, "limit": kind})
    if "pre_tax_cost_of_debt" not in company:
        estimate = valuation.estimate_pre_tax_cost_of_debt(company["interest_expense"], company["debt"])
        floor = cost_of_debt_floor(company)
        if estimate < floor:
            limited.append({"input": "cost_of_debt", "reported": estimate, "used": floor, "limit": "aaa_floor"})
    if company.get("industry_unlevered_beta") is None:
        adjusted = valuation.adjusted_beta(company["beta"], assumptions.BETA_WEIGHT_ON_OBSERVED, assumptions.MARKET_BETA)
        used = valuation.keep_within(adjusted, assumptions.BETA_FLOOR, assumptions.BETA_CEILING)
        if used != adjusted:
            kind = "beta_floor" if used == assumptions.BETA_FLOOR else "beta_ceiling"
            limited.append({"input": "beta", "reported": company["beta"], "adjusted": adjusted, "used": used, "limit": kind})
    return limited


def tax_rate_was_replaced(company):
    """Say whether the forecast uses the normal tax rate because last year's was negative."""
    rate = last_year_tax_rate(company)
    return rate is not None and rate < 0


def model_beta(company, tax_rate):
    """Return the beta the model uses. By default it is the industry's beta from Damodaran, relevered for this company's
    own debt (Haavard's choice, 6 Dec 2026). When the industry has no figure, or the reader ticked "Use Yahoo's beta",
    it is Adobe's observed beta as it is, and for every other company the adjusted beta, pulled part of the way towards
    the market's beta of 1 and kept inside the range of Damodaran's industry betas (BETA_FLOOR to BETA_CEILING).
    """
    unlevered = company.get("industry_unlevered_beta")
    if unlevered is not None:
        ratio = valuation.debt_to_equity(company["debt"], valuation.market_value(company["share_price"], company["shares"]))
        return valuation.relevered_beta(unlevered, tax_rate, ratio)
    if is_base_case(company):
        return company["beta"]
    adjusted = valuation.adjusted_beta(company["beta"], assumptions.BETA_WEIGHT_ON_OBSERVED, assumptions.MARKET_BETA)
    return valuation.keep_within(adjusted, assumptions.BETA_FLOOR, assumptions.BETA_CEILING)


def apply_beta_choice(company, use_yahoo_beta, profile_lookup=None):
    """Mark a company to use its industry's beta (the default) by adding its industry and the industry's unlevered
    beta to its figures. Nothing changes when the reader ticked "Use Yahoo's beta" or the industry has no figure.
    """
    if use_yahoo_beta:
        return company
    industry = company_industry(company, profile_lookup)
    unlevered = industry_unlevered_beta(industry)
    if unlevered is None:
        return company
    return dict(company, industry=industry, industry_unlevered_beta=unlevered)


def cost_of_debt(company):
    """Use the cost of debt from the company's debt notes if its figures have one (Adobe), otherwise estimate it from
    interest expense and debt, never below the risk-free rate plus the best-rated companies' spread (see cost_of_debt_floor).
    """
    if "pre_tax_cost_of_debt" in company:
        return company["pre_tax_cost_of_debt"]
    estimate = valuation.estimate_pre_tax_cost_of_debt(company["interest_expense"], company["debt"])
    return valuation.floored_cost_of_debt(estimate, cost_of_debt_floor(company))


def cost_of_debt_floor(company):
    """The lowest cost of debt the model accepts for an estimate: the company's risk-free rate plus the spread an
    Aaa/AAA company pays, because no company borrows cheaper than the best-rated ones (analyst review fix, 10 Dec 2026).
    """
    return valuation.fallback_pre_tax_cost_of_debt(company["risk_free_rate"], assumptions.LOWEST_CREDIT_SPREAD)


def build_dcf_inputs(company, growth_shift, margin_shift):
    """Gather every input the DCF needs except the terminal growth rate and the WACC.

    The growth and margin shifts move every forecast year by the same amount (0 means the
    base case). The same inputs feed both the headline DCF and the heatmap. The terminal value pays for its growth at
    the industry's return on capital (see add_return_on_capital), never below the WACC.
    """
    base = forecast_assumptions(company)
    if "industry_return_on_capital" in company:
        return_on_capital = company["industry_return_on_capital"]
    else:
        return_on_capital = industry_return_on_capital(company_industry(company))
    return dict(
        base_revenue=company["revenue"],
        growth_rates=valuation.shift_rates(base["growth_rates"], growth_shift),
        operating_margins=valuation.shift_rates(base["operating_margins"], margin_shift),
        tax_rate=base["tax_rate"],
        da_pcts=base["da_pcts"],
        capex_pcts=base["capex_pcts"],
        wc_pcts=base["wc_pcts"],
        risk_free_rate=company["risk_free_rate"],
        beta=model_beta(company, base["tax_rate"]),
        equity_risk_premium=company["equity_risk_premium"],
        pre_tax_cost_of_debt=cost_of_debt(company),
        share_price=company["share_price"],
        shares=company["shares"],
        debt=company["debt"],
        cash_and_investments=company["cash_and_investments"],
        pay_for_growth=True,
        industry_return_on_capital=return_on_capital,
        stable_beta=assumptions.STABLE_BETA,
    )


def run_valuation(company, dcf_inputs, terminal_growth_rate, wacc_override=None):
    """Run the DCF and the multiples comparison for one company's figures.

    Leave wacc_override out to use the model's own WACC, or give a rate to use that instead.
    Returns the DCF results and the multiples results, each as a dictionary of named
    numbers; the multiples are None for a company without peer figures. The multiples need
    the DCF's net debt and implied price, so the DCF runs first.
    """
    dcf = valuation.run_full_dcf(
        **dcf_inputs, terminal_growth_rate=terminal_growth_rate, wacc_override=wacc_override
    )
    if "peer_ev_sales" not in company:
        return dcf, None
    multiples = valuation.run_multiples(
        revenue=company["revenue"],
        ebit=company["ebit"],
        depreciation_and_amortisation=company["depreciation_and_amortisation"],
        net_income=company["net_income"],
        net_debt_amount=dcf["net_debt"],
        shares=company["shares"],
        peer_ev_sales=company["peer_ev_sales"],
        peer_ev_ebitda=company["peer_ev_ebitda"],
        peer_pe=company["peer_pe"],
        peer_ps=company["peer_ps"],
        forward_eps=company.get("forward_eps"),
        peer_forward_pe=company["peer_forward_pe"],
        dcf_price=dcf["implied_share_price"],
        minimum_peers=assumptions.MINIMUM_PEERS,
    )
    return dcf, multiples


def model_wacc(dcf_inputs):
    """Find the model's own WACC, worked out from the company's figures, ignoring any WACC
    the user has set with the slider. The heatmap stays centred on this one.
    """
    return valuation.run_full_dcf(
        **dcf_inputs, terminal_growth_rate=assumptions.TERMINAL_GROWTH_RATE
    )["wacc"]


def company_overview(company):
    """Work out the eight overview numbers for a company from its last full year and today's
    share price (see valuation.stock_overview).
    """
    return valuation.stock_overview(
        share_price=company["share_price"],
        shares=company["shares"],
        debt=company["debt"],
        cash_and_investments=company["cash_and_investments"],
        revenue=company["revenue"],
        prior_year_revenue=company["prior_year_revenue"],
        ebit=company["ebit"],
        depreciation_and_amortisation=company["depreciation_and_amortisation"],
        net_income=company["net_income"],
        income_tax=company["income_tax"],
        income_before_tax=company["income_before_tax"],
        capex=company["capex"],
        cash_from_working_capital=company["cash_from_working_capital"],
        forward_eps=company.get("forward_eps"),
    )


def apply_ttm(overview, company, ttm, ttm_error=None):
    """Put the numbers a reader compares with peers (EV/Sales, EV/EBITDA, P/E and the operating
    margin) on the company's last twelve months, like the peers', and leave the rest on its last
    fiscal year. Adds "ttm_period_end" (when the latest quarter ended; None if the last twelve
    months are not available, and then every number stays on the fiscal year) and "ttm_error".
    """
    if ttm is None:
        return dict(overview, ttm_period_end=None, ttm_error=ttm_error)
    recent = valuation.ttm_overview(
        share_price=company["share_price"],
        shares=company["shares"],
        debt=ttm["debt"],
        cash_and_investments=ttm["cash_and_investments"],
        revenue=ttm["revenue"],
        operating_income=ttm["operating_income"],
        depreciation_and_amortisation=ttm["depreciation_and_amortisation"],
        net_income=ttm["net_income"],
    )
    return dict(
        overview,
        ev_sales=recent["ev_sales"],
        ev_ebitda=recent["ev_ebitda"],
        pe=recent["pe"],
        ps=recent["ps"],
        operating_margin=recent["operating_margin"],
        ttm_period_end=ttm["period_end"],
        ttm_error=None,
    )


def apply_quality(overview, company, history):
    """Add the four quality numbers to the overview, for the last fiscal year: the return on invested
    capital, cash conversion (reported free cash flow over net income, from the history), interest
    cover, and the change in the share count over the history. A number that cannot be worked out is
    None. The interest expense itself is kept too, because "no interest" and "not known" read
    differently.
    """
    reported_free_cash_flow = None if history is None else history["free_cash_flow"][-1]
    shares_by_year = [] if history is None else history["diluted_shares"]
    quality = valuation.quality_numbers(
        ebit=company["ebit"],
        income_tax=company["income_tax"],
        income_before_tax=company["income_before_tax"],
        debt=company["debt"],
        equity=company.get("stockholders_equity"),
        cash_and_investments=company["cash_and_investments"],
        free_cash_flow=reported_free_cash_flow,
        net_income=company["net_income"],
        interest_expense=company.get("interest_expense"),
        shares_by_year=shares_by_year,
    )
    return dict(
        overview,
        roic=quality["roic"],
        cash_conversion=quality["cash_conversion"],
        interest_cover=quality["interest_cover"],
        interest_expense=company.get("interest_expense"),
        share_count_change=quality["share_count_change"],
        share_count_years=quality["share_count_years"],
    )


def apply_adjustment(company, amount):
    """Return the company's figures with the last fiscal year's operating income (EBIT) adjusted by
    the amount. Everything worked out from EBIT afterwards, such as the starting point's margin, uses
    the adjusted figure; net income, income tax and the tax rate stay as reported.
    """
    return dict(company, ebit=company["ebit"] + amount)


def apply_adjustment_to_ttm(ttm, amount):
    """Return the last twelve months with operating income adjusted by the same yearly amount, or
    None if the last twelve months are not available.
    """
    return None if ttm is None else dict(ttm, operating_income=ttm["operating_income"] + amount)


def run_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate, profile_lookup=None):
    """Run the "Does it hold up?" checks for the DCF the page shows, with the peers' EV/EBITDA median, the company's
    industry and the risk-free rate (the most terminal growth may be, fix B), plus the backstop that says when the DCF price is too far off to use
    ("cannot_value"). Returns the checks and the industry they used.
    """
    industry = company_industry(company, profile_lookup)
    checks = valuation.sanity_checks(
        dcf,
        dcf_inputs["operating_margins"],
        dcf_inputs["tax_rate"],
        dcf_inputs["da_pcts"],
        terminal_growth_rate,
        None if multiples is None else multiples["median_ev_ebitda"],
        industry_cost_of_capital(industry),
        dcf_inputs["risk_free_rate"],
        assumptions.TERMINAL_VALUE_SHARE_WARNING,
        assumptions.WACC_INDUSTRY_GAP_WARNING,
        wacc_gap_floor=assumptions.WACC_GAP_WARNING,
    )
    checks["cannot_value"] = backstop(company, dcf)
    return checks, industry


def backstop(company, dcf):
    """Say whether the DCF price is too far off to use (below zero, or more than the limit times today's market price),
    with the limit from assumptions.py, so the header badge and the "Does it hold up?" tab always agree. A missing DCF
    gives None.
    """
    if dcf is None:
        return None
    return valuation.model_cannot_value(
        dcf["implied_share_price"], company["share_price"], assumptions.CANNOT_VALUE_PRICE_MULTIPLE,
    )


def value_dcf(company, growth_shift=0.0, margin_shift=0.0, terminal_growth_rate=assumptions.STABLE_GROWTH_RATE,
              wacc_override=None):
    """Value a company with the page's settings: its DCF inputs, the DCF, the multiples and the model's own WACC (which the
    heatmap is centred on). When a DCF cannot be built, for example for a company that lost money, those four are None and
    "dcf_error" holds the reason; otherwise "dcf_error" is None.
    """
    try:
        dcf_inputs = build_dcf_inputs(company, growth_shift, margin_shift)
        dcf, multiples = run_valuation(company, dcf_inputs, terminal_growth_rate, wacc_override)
        base_wacc = model_wacc(dcf_inputs)
    except ValueError as error:
        return {"dcf_inputs": None, "dcf": None, "multiples": None, "base_wacc": None, "dcf_error": error}
    return {"dcf_inputs": dcf_inputs, "dcf": dcf, "multiples": multiples, "base_wacc": base_wacc, "dcf_error": None}


def overview_numbers(company, ttm=None, history=None, ttm_error=None, adjustment=0.0):
    """Work out the Overview's numbers: the last fiscal year's, with the ones compared with peers moved onto the last
    twelve months when they are available, and the quality numbers from the history. The one-off adjustment is applied to
    the last twelve months here; the company's own figures should already carry it (see apply_adjustment).
    """
    overview = company_overview(company)
    overview = apply_ttm(overview, company, apply_adjustment_to_ttm(ttm, adjustment), ttm_error)
    return apply_quality(overview, company, history)


def value_company(company, growth_shift=0.0, margin_shift=0.0, terminal_growth_rate=assumptions.STABLE_GROWTH_RATE,
                  wacc_override=None, ttm=None, history=None, ttm_error=None, adjustment=0.0):
    """Return every number the page shows for one company in one call: the DCF and multiples from value_dcf, plus the
    Overview's numbers under "overview". With no settings given it is the base case (no slider moved, the model's own WACC).
    """
    return dict(
        value_dcf(company, growth_shift, margin_shift, terminal_growth_rate, wacc_override),
        overview=overview_numbers(company, ttm, history, ttm_error, adjustment),
    )


# ---------------------------------------------------------------------------
# The nightly stock screen (screener step 4): connects data.py's lists and statements to valuation.py's tests
# ---------------------------------------------------------------------------

def benchmark_for(stock):
    """Name the fund a stock is compared with: OBX for Oslo, its sector's SPDR fund for the US, None if unknown."""
    if stock["market"] == "Oslo":
        return assumptions.SCREEN_OSLO_BENCHMARK
    return assumptions.SCREEN_SECTOR_FUNDS.get(stock["sector"])


def gap_or_none(stock_return, fund_return):
    """The stock's return minus its fund's (both fractions), or None when either is missing."""
    return None if stock_return is None or fund_return is None else stock_return - fund_return


def latest_quote_day(universe, market):
    """The day most of a market's live quotes are from ("US" or "Oslo"), as "2026-12-09", or None with no quotes. The
    most common day, not the latest, so one odd quote cannot make every fund look out of date."""
    days = [stock.get("quote_date") for stock in universe if stock["market"] == market and stock.get("quote_date")]
    return max(sorted(set(days)), key=days.count) if days else None


def stale_prices(universe, last_close_dates):
    """Find the shares whose price history stops before their live quote: a stock whose last close is older than its
    own quote's day, and a fund whose last close is older than its market's quote day (the SPDR funds follow the US,
    OBX follows Oslo). Their 1- and 3-month returns would be yesterday's. Returns {"funds": [...], "stocks": [...]}.
    Dates are "2026-12-09", so comparing the text compares the days. A share with no prices at all is not counted here:
    it already gets "data missing".
    """
    def behind(ticker, day):
        last = last_close_dates.get(ticker)
        return last is not None and day is not None and last < day

    us_day, oslo_day = latest_quote_day(universe, "US"), latest_quote_day(universe, "Oslo")
    funds = [fund for fund in assumptions.SCREEN_SECTOR_FUNDS.values() if behind(fund, us_day)]
    funds += [assumptions.SCREEN_OSLO_BENCHMARK] if behind(assumptions.SCREEN_OSLO_BENCHMARK, oslo_day) else []
    stocks = [stock["ticker"] for stock in universe if behind(stock["ticker"], stock.get("quote_date"))]
    return {"funds": funds, "stocks": stocks}


def prices_are_fresh(stale, stock_count):
    """Say whether the price history is up to date enough to publish return gaps: no sector fund behind, and no more
    than assumptions.SCREEN_MAX_STALE_STOCK_SHARE of the stocks behind (a few odd listings, not a whole-market lag)."""
    return not stale["funds"] and len(stale["stocks"]) <= assumptions.SCREEN_MAX_STALE_STOCK_SHARE * stock_count


def screen_stock(stock, closes, fetch_statements, nok_per_usd):
    """Run one stock through the screen: the price test against its fund, and, if it passes, the five health checks,
    the verdict and the F-score from its statements. Returns one row of results, or None when the price test fails.
    A stock whose statements cannot be read gets "data missing", never a guess.
    """
    fund = benchmark_for(stock)
    stock_closes, fund_closes = closes.get(stock["ticker"], []), closes.get(fund, [])
    months_3 = assumptions.SCREEN_RETURN_TRADING_DAYS
    stock_3m, fund_3m = valuation.period_return(stock_closes, months_3), valuation.period_return(fund_closes, months_3)
    price = valuation.price_test(stock["price"], stock["high_52_weeks"], stock_3m, fund_3m,
                                 assumptions.SCREEN_MIN_BELOW_HIGH, assumptions.SCREEN_MIN_SECTOR_GAP)
    if not price["passed"]:
        return None
    month = assumptions.SCREEN_TIMING_TRADING_DAYS
    stock_1m, fund_1m = valuation.period_return(stock_closes, month), valuation.period_return(fund_closes, month)
    local_per_usd = nok_per_usd if stock["currency"] == "NOK" else 1.0
    row = dict(stock, price_usd=valuation.in_usd(stock["price"], local_per_usd), benchmark=fund,
               below_high=price["below_high"], return_3m=stock_3m, benchmark_return_3m=fund_3m,
               gap_3m=price["sector_gap"], return_1m=stock_1m, benchmark_return_1m=fund_1m,
               gap_1m=gap_or_none(stock_1m, fund_1m), year_end=None, f_score=None)
    checks = dict.fromkeys(["free_cash_flow_positive", "operating_profit_positive", "debt_manageable",
                            "revenue_holding_up", "margin_holding_up"])
    if stock["sector"] in assumptions.QUALITY_NOT_TESTED_SECTORS:
        row.update(checks, quality="not tested")
        return row
    try:
        figures = fetch_statements(stock["ticker"])
    except Exception:                       # one company's broken statements must not stop the other 2,000
        row.update(checks, quality="data missing")
        return row
    checks = valuation.quality_checks(figures["year"], figures["last_year"], assumptions.QUALITY_MAX_NET_DEBT_TO_EBITDA,
                                      assumptions.QUALITY_MAX_REVENUE_FALL, assumptions.QUALITY_MAX_MARGIN_FALL)
    score = valuation.f_score(figures["year"], figures["last_year"], figures["assets_two_years_ago"])
    row.update(checks, year_end=figures["year_end"], f_score=score["total"],
               quality=valuation.quality_verdict(stock["sector"], checks, assumptions.QUALITY_NOT_TESTED_SECTORS))
    return row


def screen_market(universe, closes, fetch_statements, nok_per_usd):
    """Run every stock in the list through the screen and keep the ones that pass the price test, each with all its
    numbers, so the hit rate can later judge the whole method and not only the picks.
    """
    rows = [screen_stock(stock, closes, fetch_statements, nok_per_usd) for stock in universe]
    return [row for row in rows if row is not None]


# ---------------------------------------------------------------------------
# Scoring the picks (screener step 8): the nightly job asks how each logged pick has done against its fund
# ---------------------------------------------------------------------------

def from_date(dated_closes, start_date):
    """Keep the closes on or after start_date, without their dates, oldest first."""
    return [close for day, close in dated_closes if day >= start_date]


def has_stopped_trading(stock_closes, fund_closes):
    """Say whether a share stopped trading: its last close is more than assumptions.STOPPED_TRADING_DAYS older than its
    fund's (dates as "2026-12-04")."""
    if not stock_closes or not fund_closes:
        return False
    return valuation.days_between(stock_closes[-1][0], fund_closes[-1][0]) > assumptions.STOPPED_TRADING_DAYS


def score_picks(picks, closes):
    """Work out each pick's excess return over its fund at each horizon (1, 3 and 6 months), from the day its price was
    taken, its excess return so far (shown, not counted), and the hit rate at each horizon with its count. `closes` holds dated closes for every pick and fund.
    Oslo picks are compared with OBX in kroner, so the currency does not decide the result."""
    rows = []
    for pick in picks:
        stock, fund = closes.get(pick["ticker"], []), closes.get(pick["benchmark"], [])
        stopped = has_stopped_trading(stock, fund)
        stock_from, fund_from = from_date(stock, pick["price_date"]), from_date(fund, pick["price_date"])
        excess = {name: valuation.excess_return(stock_from, fund_from, days, stopped)
                  for name, days in assumptions.HIT_RATE_HORIZONS_TRADING_DAYS.items()}
        days_so_far = max(len(fund_from) - 1, 0)
        so_far = valuation.excess_return(stock_from, fund_from, days_so_far, stopped) if days_so_far else None
        rows.append(dict(pick, stopped_trading=stopped, trading_days_so_far=days_so_far, excess=excess,
                         excess_so_far=so_far))
    totals = {name: valuation.hit_rate([row["excess"][name] for row in rows])
              for name in assumptions.HIT_RATE_HORIZONS_TRADING_DAYS}
    return {"picks": rows, "hit_rate": totals}
