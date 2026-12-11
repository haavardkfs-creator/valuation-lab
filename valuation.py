"""All valuation maths for Valuation Lab.

Every formula here follows docs/model.md and is checked against excel/valuation-lab.xlsx
in test_valuation.py. Nothing in this file is hard-coded: every number a function needs
is handed to it, so the same functions work for any company.

Conventions: money is in $ millions, shares are in millions, and rates and percentages
are decimals (0.09 means 9%).
"""

import datetime
import math
import statistics


# ---------------------------------------------------------------------------
# Forecast (docs/model.md: "The forecast" and "Free cash flow")
# ---------------------------------------------------------------------------

def project_revenue(base_revenue, growth_rates):
    """Grow revenue year by year from the base year, one growth rate per forecast year.

    Returns a list with one revenue figure per forecast year.
    """
    revenues = []
    revenue = base_revenue
    for growth in growth_rates:
        revenue = revenue * (1 + growth)
        revenues.append(revenue)
    return revenues


def free_cash_flow_for_one_year(revenue, operating_margin, tax_rate, da_pct, capex_pct, wc_pct):
    """Work out one year's free cash flow: the cash left after tax and after paying for
    the investments the business needs.

    The working capital percentage is positive when the business collects cash (an inflow).
    """
    ebit = revenue * operating_margin
    nopat = ebit * (1 - tax_rate)
    depreciation_and_amortisation = revenue * da_pct
    capex = revenue * capex_pct
    cash_from_working_capital = revenue * wc_pct
    return nopat + depreciation_and_amortisation - capex + cash_from_working_capital


def free_cash_flows(revenues, operating_margins, tax_rate, da_pcts, capex_pcts, wc_pcts):
    """Work out free cash flow for every forecast year by repeating the one-year recipe.

    All the lists must have one entry per forecast year; the tax rate is the same each year.
    """
    lengths = {len(revenues), len(operating_margins), len(da_pcts), len(capex_pcts), len(wc_pcts)}
    if len(lengths) != 1:
        raise ValueError(
            "Revenues, margins, D&A %, capex % and working capital % must all have one "
            "entry per forecast year."
        )
    return [
        free_cash_flow_for_one_year(revenue, margin, tax_rate, da_pct, capex_pct, wc_pct)
        for revenue, margin, da_pct, capex_pct, wc_pct
        in zip(revenues, operating_margins, da_pcts, capex_pcts, wc_pcts)
    ]


def shift_rates(rates, shift):
    """Move every year's rate up or down by the same amount, for example +0.01 turns
    9% growth into 10%.

    Returns a new list and leaves the original untouched. A shift of 0 gives back the same
    numbers.
    """
    return [rate + shift for rate in rates]


def average_rate(rates):
    """Add up a list of yearly rates and divide by how many there are, for example 9%, 9%, 8%, 7.5% and 7% growth
    average 8.1%. The sentence under the price uses it to sum up five forecast years in one number.
    """
    return sum(rates) / len(rates)


# ---------------------------------------------------------------------------
# Discount rate (docs/model.md: "Discount rate (WACC)")
# ---------------------------------------------------------------------------

def cost_of_equity(risk_free_rate, beta, equity_risk_premium):
    """Estimate the return shareholders expect, using CAPM: the risk-free rate plus beta
    times the extra return investors demand for owning shares.
    """
    return risk_free_rate + beta * equity_risk_premium


def after_tax_cost_of_debt(pre_tax_cost_of_debt, tax_rate):
    """Work out what borrowing really costs after the tax saving, because interest is
    tax-deductible.
    """
    return pre_tax_cost_of_debt * (1 - tax_rate)


def estimate_pre_tax_cost_of_debt(interest_expense, debt):
    """Estimate what a company pays to borrow: its yearly interest expense divided by its
    debt. A shortcut for companies whose debt notes we do not have.

    Interest expense is passed as a positive amount. A company with no debt gets 0, which
    does no harm because debt then has no weight in the discount rate. Stops with a plain
    error if either figure is negative, which almost always means a sign got mixed up.
    """
    if interest_expense < 0 or debt < 0:
        raise ValueError("Interest expense and debt must both be positive amounts.")
    if debt == 0:
        return 0.0
    return interest_expense / debt


def fallback_pre_tax_cost_of_debt(risk_free_rate, credit_spread):
    """Estimate what a company pays to borrow when its interest expense is not available:
    the risk-free rate plus a credit spread, which is the extra a lender asks for lending to a
    company instead of to the government.
    """
    return risk_free_rate + credit_spread


def floored_cost_of_debt(estimate, floor):
    """Keep an estimated cost of debt from falling below a floor (workbook: `starting point` C139). Interest expense
    divided by debt can come out far too low, for example when interest is capitalised (ExxonMobil 1.6%) or debt was
    taken on late in the year (Aker BP 0.35%), and no company borrows cheaper than the floor.
    """
    return max(estimate, floor)


def keep_within(value, low, high):
    """Keep a number inside a range: the low end if it is below, the high end if it is above, otherwise the number
    itself (workbook: `starting point` C146, the beta range).
    """
    return min(max(value, low), high)


def capital_weights(share_price, shares, debt):
    """Work out how much of the company's funding is equity and how much is debt, each as a
    share of the two together, using market values: equity is the share price times the number
    of shares, debt is financial debt only. Returns the weight of equity and the weight of debt,
    which add up to 1.
    """
    market_value_of_equity = share_price * shares
    total_capital = market_value_of_equity + debt
    return market_value_of_equity / total_capital, debt / total_capital


def wacc(share_price, shares, debt, cost_of_equity_rate, after_tax_cost_of_debt_rate):
    """Blend the cost of equity and the after-tax cost of debt into one discount rate,
    weighting each by how much of the company's market value it funds.

    Equity is valued at share price times shares; debt is financial debt only. The result
    is not rounded.
    """
    weight_of_equity, weight_of_debt = capital_weights(share_price, shares, debt)
    return weight_of_equity * cost_of_equity_rate + weight_of_debt * after_tax_cost_of_debt_rate


def wacc_breakdown(
    share_price,
    shares,
    debt,
    risk_free_rate,
    beta,
    equity_risk_premium,
    pre_tax_cost_of_debt,
    tax_rate,
):
    """Lay out every step that leads to the WACC, so a page can show where the number comes
    from: the cost of equity, the after-tax cost of debt, the market value of equity and of
    debt, the weight of each, and the WACC itself.
    """
    cost_of_equity_rate = cost_of_equity(risk_free_rate, beta, equity_risk_premium)
    after_tax_rate = after_tax_cost_of_debt(pre_tax_cost_of_debt, tax_rate)
    weight_of_equity, weight_of_debt = capital_weights(share_price, shares, debt)
    return {
        "cost_of_equity": cost_of_equity_rate,
        "after_tax_cost_of_debt": after_tax_rate,
        "market_value_of_equity": share_price * shares,
        "debt": debt,
        "weight_of_equity": weight_of_equity,
        "weight_of_debt": weight_of_debt,
        "wacc": wacc(share_price, shares, debt, cost_of_equity_rate, after_tax_rate),
    }


# ---------------------------------------------------------------------------
# Enterprise value (docs/model.md: "Terminal value" and "From enterprise value...")
# ---------------------------------------------------------------------------

def discount_factor(discount_rate, year):
    """Say what one dollar received in a given year is worth today (year 1 is the first
    forecast year).

    This is a small helper shared by the two present-value functions below.
    """
    return 1 / (1 + discount_rate) ** year


def present_value_of_forecast(cash_flows, discount_rate):
    """Convert each forecast year's free cash flow into today's money and add them up."""
    return sum(
        cash_flow * discount_factor(discount_rate, year)
        for year, cash_flow in enumerate(cash_flows, start=1)
    )


def terminal_value(final_year_cash_flow, discount_rate, terminal_growth_rate):
    """Estimate what all cash flows after the forecast are worth at the end of the last
    forecast year, assuming they grow at a steady rate forever (the Gordon growth model).

    Stops with an error if the growth rate is not below the discount rate, because the
    formula gives nonsense in that case.
    """
    if terminal_growth_rate >= discount_rate:
        raise ValueError(
            "The terminal growth rate must be lower than the discount rate (WACC); "
            "otherwise the terminal value is meaningless."
        )
    next_year_cash_flow = final_year_cash_flow * (1 + terminal_growth_rate)
    return next_year_cash_flow / (discount_rate - terminal_growth_rate)


def return_on_new_capital_used(industry_return_on_capital, discount_rate):
    """Pick the return that money reinvested after the forecast is assumed to earn: the industry's return on capital,
    but never below the WACC, because new money can't be assumed to lose value. No industry figure means the WACC.
    """
    if industry_return_on_capital is None:
        return discount_rate
    return max(industry_return_on_capital, discount_rate)


def terminal_value_that_pays_for_growth(final_year_nopat, discount_rate, terminal_growth_rate, return_on_new_capital_rate):
    """Estimate the terminal value when growth has to be paid for: next year's after-tax operating profit (NOPAT),
    minus the share that must be reinvested to grow (growth divided by the return on new money), grown forever.

    This is the "value driver" formula (Koller, Goedhart and Wessels, Valuation, 7th ed., continuing value chapter).
    """
    if terminal_growth_rate >= discount_rate:
        raise ValueError(
            "The terminal growth rate must be lower than the discount rate (WACC); "
            "otherwise the terminal value is meaningless."
        )
    next_year_nopat = final_year_nopat * (1 + terminal_growth_rate)
    reinvestment_needed = terminal_growth_rate / return_on_new_capital_rate
    return next_year_nopat * (1 - reinvestment_needed) / (discount_rate - terminal_growth_rate)


def stable_stage_wacc(share_price, shares, debt, risk_free_rate, stable_beta, equity_risk_premium, after_tax_cost_of_debt_rate):
    """Work out the WACC for the years after the forecast, when the company has become an ordinary, mature one: the same
    mix of shares and debt, but a cost of equity with the stable beta (1, the market's) instead of today's beta
    (Damodaran, "Closure in Valuation: Estimating Terminal Value", stable growth firms have betas close to 1).
    """
    stable_equity_cost = cost_of_equity(risk_free_rate, stable_beta, equity_risk_premium)
    return wacc(share_price, shares, debt, stable_equity_cost, after_tax_cost_of_debt_rate)


def stable_wacc_after_override(wacc_override, model_wacc_rate, model_stable_wacc_rate):
    """When the reader types a WACC of their own, move the stable-stage WACC by the same amount, so the gap between the
    forecast years' rate and the stable years' rate stays as the model has it (a 1-point higher WACC is 1 point higher in
    both stages).
    """
    return wacc_override + (model_stable_wacc_rate - model_wacc_rate)


def present_value_of_terminal_value(terminal_value_amount, discount_rate, forecast_years):
    """Convert the terminal value into today's money, using the discount factor of the
    last forecast year.
    """
    return terminal_value_amount * discount_factor(discount_rate, forecast_years)


def enterprise_value(pv_of_forecast, pv_of_terminal_value):
    """Add the present value of the forecast cash flows and of the terminal value to get
    the value of the whole business, before looking at debt and cash.
    """
    return pv_of_forecast + pv_of_terminal_value


def terminal_value_share(pv_of_terminal_value, enterprise_value_amount):
    """Work out how much of the company's value comes from after the forecast years, as a
    share of the whole: the higher it is, the more the price depends on the far future.
    """
    return pv_of_terminal_value / enterprise_value_amount


def wacc_minus_terminal_growth(wacc_rate, terminal_growth_rate):
    """Work out the gap between the discount rate and the terminal growth rate. A small gap
    makes the terminal value, and so the price, very sensitive to small changes.
    """
    return wacc_rate - terminal_growth_rate



# ---------------------------------------------------------------------------
# "Does it hold up?" sanity checks (Excel: the checks sheet)
# ---------------------------------------------------------------------------

def implied_exit_multiple(terminal_value_amount, final_year_ebitda):
    """Turn the terminal value into an EV/EBITDA multiple: how many times its last forecast year's EBITDA the DCF
    says the company is worth at the end of the forecast. None when EBITDA is zero or negative.
    """
    if final_year_ebitda <= 0:
        return None
    return terminal_value_amount / final_year_ebitda


def reinvestment_rate(nopat, free_cash_flow):
    """Work out what share of after-tax operating profit (NOPAT) the company puts back into the business: NOPAT
    minus free cash flow, divided by NOPAT. Zero or below means the forecast reinvests nothing at all.
    """
    return (nopat - free_cash_flow) / nopat


def return_on_new_capital(terminal_growth_rate, reinvestment_rate_value):
    """Work out the return each new dollar invested must earn for the growth to happen: growth divided by the
    reinvestment rate. None when nothing is reinvested, because then the growth is free, which no business can do.
    """
    if reinvestment_rate_value <= 0:
        return None
    return terminal_growth_rate / reinvestment_rate_value


def long_run_nominal_growth(real_growth, inflation):
    """Combine the economy's real growth and inflation into its growth in dollars: (1 + real) times
    (1 + inflation), minus 1.
    """
    return (1 + real_growth) * (1 + inflation) - 1


def model_cannot_value(implied_price, market_price, price_multiple_limit):
    """Say whether the DCF's answer is too far off to mean anything: a share price below zero, or more than
    price_multiple_limit times today's market price (Haavard's rule, 7 Dec 2026). Returns why ("below_zero" or
    "too_high") and how many times the market price the DCF price is, or None for the reason when the answer can be used.
    """
    times_market = implied_price / market_price if market_price > 0 else None
    if implied_price < 0:
        reason = "below_zero"
    elif times_market is not None and times_market > price_multiple_limit:
        reason = "too_high"
    else:
        reason = None
    return {"reason": reason, "times_market": times_market, "limit": price_multiple_limit}


def sanity_checks(
    dcf,
    operating_margins,
    tax_rate,
    da_pcts,
    terminal_growth_rate,
    peer_ev_ebitda_median,
    industry_cost_of_capital,
    long_run_growth,
    tv_share_limit,
    wacc_gap_limit,
    wacc_gap_floor=None,
):
    """Run the five "Does it hold up?" checks on a finished DCF and mark each one "green" or "yellow" ("none" when
    the comparison figure is missing). It reads the last forecast year, whether the forecast has five years or ten.
    Give wacc_gap_floor to make the terminal value check also turn yellow when WACC sits less than that above
    terminal growth (the second reason a price can rest too much on the far future); with a stable stage that is the
    stable WACC, the rate the terminal value itself uses. long_run_growth is the most terminal growth may be: the page
    gives the risk-free rate (fix B), the workbook's checks C24 the Fed's long-run growth.
    """
    final_revenue = dcf["revenues"][-1]
    final_margin = operating_margins[-1]
    final_ebitda = final_revenue * (final_margin + da_pcts[-1])
    final_nopat = final_revenue * final_margin * (1 - tax_rate)
    final_cash_flow = dcf["free_cash_flows"][-1]

    exit_multiple = implied_exit_multiple(dcf["terminal_value"], final_ebitda)
    if exit_multiple is None or peer_ev_ebitda_median is None:
        exit_status = "none"
    else:
        # A negative multiple (a negative terminal value) is not "cheaper than peers": it means the company is worth
        # less than nothing after the forecast, so it never passes.
        exit_status = "yellow" if exit_multiple > peer_ev_ebitda_median or exit_multiple < 0 else "green"

    rate = reinvestment_rate(final_nopat, final_cash_flow)
    new_capital_return = return_on_new_capital(terminal_growth_rate, rate)

    if industry_cost_of_capital is None:
        wacc_gap, wacc_status = None, "none"
    else:
        wacc_gap = dcf["wacc"] - industry_cost_of_capital
        wacc_status = "yellow" if abs(wacc_gap) > wacc_gap_limit else "green"

    share = terminal_value_share(dcf["pv_of_terminal_value"], dcf["enterprise_value"])
    gap_to_growth = wacc_minus_terminal_growth(dcf.get("terminal_wacc", dcf["wacc"]), terminal_growth_rate)
    too_close = wacc_gap_floor is not None and gap_to_growth < wacc_gap_floor

    return {
        "exit_multiple": {
            "status": exit_status,
            "years": len(dcf["free_cash_flows"]),
            "terminal_value": dcf["terminal_value"],
            "final_year_ebitda": final_ebitda,
            "implied_multiple": exit_multiple,
            "peer_median": peer_ev_ebitda_median,
            "share_of_peers": None if exit_status == "none" else exit_multiple / peer_ev_ebitda_median,
        },
        "reinvestment": {
            # When the terminal value pays for its growth (run_full_dcf with pay_for_growth), growth is never free
            # after the forecast, so the check is green whatever the last forecast year puts back.
            "status": "green" if dcf.get("terminal_reinvestment_rate") is not None or rate > 0 else "yellow",
            "terminal_reinvestment_rate": dcf.get("terminal_reinvestment_rate"),
            "terminal_return_on_new_capital": dcf.get("return_on_new_capital"),
            "terminal_wacc": dcf.get("terminal_wacc", dcf["wacc"]),
            "nopat": final_nopat,
            "free_cash_flow": final_cash_flow,
            "net_reinvestment": final_nopat - final_cash_flow,
            "reinvestment_rate": rate,
            "return_on_new_capital": new_capital_return,
            "rate_needed_at_wacc": terminal_growth_rate / dcf["wacc"],
        },
        "wacc_vs_industry": {
            "status": wacc_status,
            "wacc": dcf["wacc"],
            "industry": industry_cost_of_capital,
            "gap": wacc_gap,
        },
        "terminal_growth": {
            "status": "yellow" if terminal_growth_rate > long_run_growth else "green",
            "economy": long_run_growth,
            "terminal_growth": terminal_growth_rate,
            "room_left": long_run_growth - terminal_growth_rate,
        },
        "terminal_value_share": {
            "status": "yellow" if share > tv_share_limit or too_close else "green",
            "share": share,
            "limit": tv_share_limit,
            "share_too_high": share > tv_share_limit,
            "wacc_gap": gap_to_growth,
            "wacc_gap_too_small": too_close,
        },
    }

# ---------------------------------------------------------------------------
# From enterprise value to a share price
# ---------------------------------------------------------------------------

def convert_currency(amount, usd_per_unit):
    """Turn an amount in another currency into US dollars, given how many dollars one unit of
    that currency is worth (for example 0.106 dollars per Norwegian krone).
    """
    return amount * usd_per_unit


def financial_debt(current_debt, long_term_debt):
    """Add the current portion of debt to long-term debt to get financial debt, with
    leases left out (docs/model.md: "Discount rate (WACC)").
    """
    return current_debt + long_term_debt


def net_debt(debt, cash_and_investments):
    """Subtract cash and investments from debt; a negative answer means the company has
    more cash than debt.
    """
    return debt - cash_and_investments


# ---------------------------------------------------------------------------
# An overview of the stock (docs/model.md: "Overview of the stock"; workbook: Multiples rows 52-64)
# ---------------------------------------------------------------------------

def ratio_or_none(numerator, denominator):
    """Divide one number by another, or give None when the one underneath is zero or negative,
    because the answer would mean nothing (there is no P/E for a company that lost money).
    """
    if denominator is None or denominator <= 0:
        return None
    return numerator / denominator


def market_value(share_price, shares):
    """Work out what the market says the company's shares are worth in total: the share price
    times the number of shares.
    """
    return share_price * shares


def shares_from_market_value(market_value_amount, share_price):
    """Work out how many shares a company has from what the market says the shares are worth in
    total and the price of one share: market value divided by price. Used when a data source gives the
    market value and the price but not the share count.
    """
    return market_value_amount / share_price


def market_enterprise_value(market_value_amount, net_debt_amount):
    """Work out the value of the whole business at today's price: what the shares are worth,
    plus net debt (or minus the net cash).
    """
    return market_value_amount + net_debt_amount


def operating_margin(ebit, revenue):
    """Work out how much operating profit the company makes on each dollar of sales. Gives
    None if revenue is not above zero.
    """
    return ratio_or_none(ebit, revenue)


def revenue_growth(revenue, prior_revenue):
    """Work out how much revenue grew since the year before (0.10 means 10%). Gives None if
    the year before had no revenue.
    """
    growth = ratio_or_none(revenue, prior_revenue)
    return None if growth is None else growth - 1


def last_year_free_cash_flow(ebit, tax_rate, depreciation_and_amortisation, capex, cash_from_working_capital):
    """Work out the cash the business generated in its last year: operating profit after
    tax, plus depreciation and amortisation, minus capital spending, plus cash from working
    capital (the same build as the forecast's free cash flow). Capex is the amount spent.
    """
    return (
        ebit * (1 - tax_rate)
        + depreciation_and_amortisation
        - capex
        + cash_from_working_capital
    )


def free_cash_flow_check(model_free_cash_flow, reported_free_cash_flow, limit):
    """Compare the cash the model says the business made last year with the cash the company reports
    (workbook: `history` rows 45-49). The ratio is the model's over the reported figure; it is a warning
    when it is above `limit`, which means the model is much more generous than the company's own cash
    flow. A ratio below 1 is normal (reported free cash flow adds back share-based pay) and never warns.
    Returns None when either figure is missing, or when the reported figure is zero or negative, because
    the ratio would then mean nothing.
    """
    ratio = None
    if model_free_cash_flow is not None and reported_free_cash_flow is not None:
        ratio = ratio_or_none(model_free_cash_flow, reported_free_cash_flow)
    if ratio is None:
        return None
    return {"ratio": ratio, "warn": ratio > limit}


def margin_gap(company_margin, peer_margins, minimum_peers):
    """Work out how far the company's operating margin is above (positive) or below (negative)
    the middle of its peers' margins, in decimals (0.10 is ten percentage points). Gives None if
    the company has no margin or fewer than minimum_peers peers have one.
    """
    peer_median_margin = median_of_available(peer_margins, minimum_peers)
    if company_margin is None or peer_median_margin is None:
        return None
    return company_margin - peer_median_margin


def is_outlier(multiple, middle_of_peers, outlier_factor):
    """Say whether a peer's multiple is far from the rest: more than outlier_factor times above,
    or less than one over outlier_factor times, the middle of the peers' multiples. A multiple
    that is not usable, or with nothing to compare it with, is not called an outlier.
    """
    if middle_of_peers is None or not usable_multiples([multiple]):
        return False
    return multiple > outlier_factor * middle_of_peers or multiple < middle_of_peers / outlier_factor


def flag_peers(peers, depressed_margin, outlier_factor, minimum_peers):
    """Find the peers whose figures may distort the comparison. For each peer, in order, return a
    list of reasons (empty if none): "low_margin" when its operating margin is below
    depressed_margin (depressed earnings inflate its multiples), and "ev_sales", "ev_ebitda", "pe",
    "ps" or "forward_pe" when that multiple is far from the middle of all the peers' (see is_outlier),
    the same middle the page's prices use. `peers` holds the lists peer_tickers, peer_ev_sales,
    peer_ev_ebitda, peer_pe, peer_ps, peer_forward_pe and peer_operating_margin; a multiple needs at
    least minimum_peers usable peers to be judged.
    """
    columns = {
        "ev_sales": peers["peer_ev_sales"],
        "ev_ebitda": peers["peer_ev_ebitda"],
        "pe": peers["peer_pe"],
        "ps": peers["peer_ps"],
        "forward_pe": peers["peer_forward_pe"],
    }
    middles = {name: median_of_usable_multiples(values, minimum_peers) for name, values in columns.items()}
    flags = []
    for position, margin in enumerate(peers["peer_operating_margin"]):
        reasons = []
        if margin is not None and not math.isnan(margin) and margin < depressed_margin:
            reasons.append("low_margin")
        for name, values in columns.items():
            if is_outlier(values[position], middles[name], outlier_factor):
                reasons.append(name)
        flags.append(reasons)
    return flags


def yearly_growth(values):
    """Work out how much each year's figure grew on the year before (0.10 means 10%), oldest
    year first. The first year has nothing to compare with, and a year is None if either figure
    is missing or the year before was not above zero.
    """
    growth = [None]
    for before, now in zip(values, values[1:]):
        if before is None or now is None:
            growth.append(None)
        else:
            change = ratio_or_none(now, before)
            growth.append(None if change is None else change - 1)
    return growth


def ratios_by_year(numerators, denominators):
    """Divide one list of yearly figures by another, year by year (operating income over revenue
    gives the operating margin). A year is None if either figure is missing or the bottom one is
    not above zero.
    """
    return [
        None if top is None or bottom is None else ratio_or_none(top, bottom)
        for top, bottom in zip(numerators, denominators)
    ]


def history_check(yearly_values, minimum_years):
    """Compare the latest year of a yearly figure (such as the operating margin, oldest year
    first) with the years before it, to see whether the latest year looks typical.

    Returns the latest value, the average of the earlier years, the gap between them (latest minus
    average, a decimal: 0.05 is five percentage points), and the swing (the best year minus the
    worst). Years with no figure are ignored. Gives None if the latest year has no figure, or fewer
    than minimum_years years have one, because an average of one earlier year is not a history.
    """
    if not yearly_values or yearly_values[-1] is None:
        return None
    available = [value for value in yearly_values if value is not None]
    if len(available) < minimum_years:
        return None
    latest = available[-1]
    earlier_average = sum(available[:-1]) / len(available[:-1])
    return {
        "latest": latest,
        "earlier_average": earlier_average,
        "gap": latest - earlier_average,
        "swing": max(available) - min(available),
    }


def trailing_total(quarterly_values):
    """Add up the latest four quarters of a figure (revenue, operating income, ...) to get its
    trailing twelve months. The quarters are given newest first; only the first four are used.
    Gives None if there are fewer than four, or any of the four is missing.
    """
    latest_four = list(quarterly_values[:4])
    if len(latest_four) < 4 or any(value is None for value in latest_four):
        return None
    return sum(latest_four)


def ttm_overview(
    share_price,
    shares,
    debt,
    cash_and_investments,
    revenue,
    operating_income,
    depreciation_and_amortisation,
    net_income,
):
    """Work out the numbers a reader compares with peers, on the last twelve months (workbook:
    `ttm` sheet): EV/Sales, EV/EBITDA, P/E, P/S and the operating margin, with the market value and the
    enterprise value behind them. The flows (revenue, operating income, D&A, net income) are the
    trailing twelve months; debt and cash are from the latest quarter's balance sheet. A number
    that would mean nothing, or that needs a missing figure (D&A for EV/EBITDA), comes back as
    None, as in stock_overview.
    """
    market_value_amount = market_value(share_price, shares)
    enterprise_value_amount = market_enterprise_value(market_value_amount, net_debt(debt, cash_and_investments))
    ebitda_amount = (
        None if depreciation_and_amortisation is None else ebitda(operating_income, depreciation_and_amortisation)
    )
    return {
        "market_value": market_value_amount,
        "enterprise_value": enterprise_value_amount,
        "ebitda": ebitda_amount,
        "ev_sales": ratio_or_none(enterprise_value_amount, revenue),
        "ev_ebitda": None if ebitda_amount is None else ratio_or_none(enterprise_value_amount, ebitda_amount),
        "pe": ratio_or_none(market_value_amount, net_income),
        "ps": ratio_or_none(market_value_amount, revenue),          # the same sum as in stock_overview, on the last twelve months
        "operating_margin": operating_margin(operating_income, revenue),
    }


def cash_conversion(free_cash_flow, net_income):
    """Work out how much of its profit a company turns into cash: free cash flow divided by net
    income. Above 1 means more cash than profit. Gives None if there is no free cash flow figure, or
    net income is not above zero (the ratio would mean nothing).
    """
    if free_cash_flow is None:
        return None
    return ratio_or_none(free_cash_flow, net_income)


def invested_capital(debt, equity, cash_and_investments):
    """Work out the money put into the operating business: debt plus equity, less cash and
    investments (the same net debt idea used elsewhere). Gives None if equity is missing.
    """
    if equity is None:
        return None
    return debt + equity - cash_and_investments


def return_on_invested_capital(ebit, tax_rate, invested_capital_amount):
    """Work out how much the business earns on the money put into it: operating profit after tax
    (EBIT times one minus the tax rate) divided by invested capital. A tax rate below zero (a tax
    benefit, which does not last) is counted as zero. Gives None if the tax rate or the invested
    capital is missing, or the invested capital is not above zero (negative equity after buybacks).
    """
    if tax_rate is None or invested_capital_amount is None:
        return None
    return ratio_or_none(ebit * (1 - max(tax_rate, 0)), invested_capital_amount)


def interest_cover(ebit, interest_expense):
    """Work out how many times operating profit covers the interest bill: EBIT divided by interest
    expense. Gives None if the interest expense is missing or not above zero (no interest to cover).
    """
    if interest_expense is None:
        return None
    return ratio_or_none(ebit, interest_expense)


def share_count_change(shares_by_year):
    """Work out how much a company's share count changed over the years given (oldest first): the
    latest year's count divided by the first, minus 1. A fall (negative) means buybacks. Returns the
    change and the number of years it covers, or None if fewer than two years have a count.
    """
    known = [(position, shares) for position, shares in enumerate(shares_by_year) if shares is not None]
    if len(known) < 2:
        return None
    (first_position, first), (last_position, last) = known[0], known[-1]
    change = ratio_or_none(last, first)
    return None if change is None else (change - 1, last_position - first_position)


def quality_numbers(
    ebit,
    income_tax,
    income_before_tax,
    debt,
    equity,
    cash_and_investments,
    free_cash_flow,
    net_income,
    interest_expense,
    shares_by_year,
):
    """Work out four numbers that help tell a good business from a cheap one, for the last fiscal
    year (workbook: `history` sheet, rows 24-35): the return on invested capital, cash conversion,
    interest cover, and the change in the share count over the history. A number that would mean
    nothing comes back as None.
    """
    tax_rate = ratio_or_none(income_tax, income_before_tax)           # none if no pre-tax profit
    shares = share_count_change(shares_by_year)
    return {
        "invested_capital": invested_capital(debt, equity, cash_and_investments),
        "roic": return_on_invested_capital(ebit, tax_rate, invested_capital(debt, equity, cash_and_investments)),
        "cash_conversion": cash_conversion(free_cash_flow, net_income),
        "interest_cover": interest_cover(ebit, interest_expense),
        "share_count_change": None if shares is None else shares[0],
        "share_count_years": None if shares is None else shares[1],
    }


def median_of_available(values, minimum_peers):
    """Find the middle value of the figures that exist, ignoring blanks. Unlike a multiple,
    a negative figure counts (a peer that loses money on its sales is real information).
    Gives None when fewer than minimum_peers figures exist.
    """
    available = [value for value in values if value is not None and not math.isnan(value)]
    if len(available) < minimum_peers:
        return None
    return peer_median(available)


def stock_overview(
    share_price,
    shares,
    debt,
    cash_and_investments,
    revenue,
    prior_year_revenue,
    ebit,
    depreciation_and_amortisation,
    net_income,
    income_tax,
    income_before_tax,
    capex,
    cash_from_working_capital,
    forward_eps=None,
):
    """Work out eight numbers that give a quick picture of a company: how fast it is growing
    (revenue growth), what it earns on its sales (operating margin), how much cash it makes
    for its price (free cash flow yield), how heavy its debt is (net debt over EBITDA), and what
    the market pays for it (EV/Sales, EV/EBITDA and P/E), plus the market value and enterprise
    value behind them.

    Uses the last full year's figures and today's share price. A number that would mean nothing
    (no P/E for a loss, no free cash flow without a tax rate) comes back as None.
    """
    market_value_amount = market_value(share_price, shares)
    net_debt_amount = net_debt(debt, cash_and_investments)
    enterprise_value_amount = market_enterprise_value(market_value_amount, net_debt_amount)
    ebitda_amount = ebitda(ebit, depreciation_and_amortisation)

    tax_rate = ratio_or_none(income_tax, income_before_tax)         # none if no pre-tax profit
    free_cash_flow = None
    if tax_rate is not None:
        free_cash_flow = last_year_free_cash_flow(
            ebit, tax_rate, depreciation_and_amortisation, capex, cash_from_working_capital
        )

    return {
        "market_value": market_value_amount,
        "enterprise_value": enterprise_value_amount,
        "ev_sales": ratio_or_none(enterprise_value_amount, revenue),
        "ev_ebitda": ratio_or_none(enterprise_value_amount, ebitda_amount),
        "pe": ratio_or_none(market_value_amount, net_income),
        "ps": ratio_or_none(market_value_amount, revenue),          # workbook: Multiples C66
        "forward_pe": ratio_or_none(share_price, forward_eps),      # price over next year's EPS; None without one
        "operating_margin": operating_margin(ebit, revenue),
        "revenue_growth": revenue_growth(revenue, prior_year_revenue),
        "free_cash_flow": free_cash_flow,
        "free_cash_flow_yield": (
            None if free_cash_flow is None else free_cash_flow / market_value_amount
        ),
        "net_debt_to_ebitda": (
            None if ebitda_amount <= 0 else net_debt_amount / ebitda_amount
        ),
    }


def implied_share_price(enterprise_value_amount, net_debt_amount, shares):
    """Turn enterprise value into a value per share: take off net debt to get equity
    value, then divide by the number of shares.

    Returns two numbers, the equity value and then the price per share.
    """
    equity_value = enterprise_value_amount - net_debt_amount
    return equity_value, equity_value / shares


def upside(implied_price, current_price):
    """Say how far the implied price is above (positive) or below (negative) the price
    the market is paying now, as a decimal.
    """
    return implied_price / current_price - 1


# ---------------------------------------------------------------------------
# Multiples (docs/model.md: "Multiples")
# ---------------------------------------------------------------------------

def quartile_range(multiples, minimum_peers):
    """Find the middle half of the peers' multiples: the 25th and the 75th percentile of the ones that are
    usable (workbook: `Multiples` rows 82-86, Excel's QUARTILE), as (low, high). Unlike the lowest and highest
    peer, one extreme peer cannot stretch it far. Gives None when fewer than minimum_peers (and at least two)
    usable peers are left, because a range from one number would mean nothing.
    """
    usable = usable_multiples(multiples)
    if len(usable) < max(minimum_peers, 2):
        return None
    low, _middle, high = statistics.quantiles(usable, n=4, method="inclusive")
    return low, high


def peer_median(multiples):
    """Find the middle value of the peers' multiples, so one extreme peer cannot pull the
    answer up or down the way an average would.
    """
    return statistics.median(multiples)


def usable_multiples(multiples):
    """Keep only the peer multiples that mean something: a missing one, or one that is zero
    or negative (a loss-making peer has no real P/E, and a negative EBITDA gives no real
    EV/EBITDA), is left out.
    """
    return [
        multiple
        for multiple in multiples
        if multiple is not None and not math.isnan(multiple) and multiple > 0
    ]


def median_of_usable_multiples(multiples, minimum_peers):
    """Find the middle value of the peers' multiples after leaving out the ones that are
    missing or not meaningful. Returns None when fewer than minimum_peers are left, because
    the middle of one number is not a real peer median.
    """
    usable = usable_multiples(multiples)
    if len(usable) < minimum_peers:
        return None
    return peer_median(usable)


def size_gap(company_value, other_value):
    """Say how many times bigger or smaller one company is than another, always as a number of
    1 or more: a company twice as big and a company half the size are both 2 away.
    """
    ratio = other_value / company_value
    return max(ratio, 1 / ratio)


def profile_distance(company_margin, company_growth, peer_margin, peer_growth):
    """Say how different a peer's business looks from the company's: the gap in operating margin
    plus the gap in revenue growth, in decimals (0.10 is ten percentage points), counting both
    equally. A rough stand-in for "a similar business". Gives None if any of the four figures is
    missing.
    """
    figures = (company_margin, company_growth, peer_margin, peer_growth)
    if any(figure is None or figure != figure for figure in figures):         # figure != figure: not a number
        return None
    return abs(peer_margin - company_margin) + abs(peer_growth - company_growth)


def closest_peers(company_value, candidates, biggest_size_gap, how_many, company_margin=None, company_growth=None):
    """From the candidate peers, pick the ones that look most like the company.

    Each candidate is a dictionary with a "market_cap", and an "operating_margin" and a
    "revenue_growth" if known. A candidate with no market value, or one more than biggest_size_gap
    times bigger or smaller than the company, is left out. The rest are ordered by profile_distance
    (closest margin and growth first); candidates without a distance, and every candidate if the
    company's own margin or growth is not given, come after those that have one, ordered by how
    close they are in size. The first how_many are returned, unchanged.
    """
    in_range = [
        candidate
        for candidate in candidates
        if candidate.get("market_cap")
        and candidate["market_cap"] > 0
        and size_gap(company_value, candidate["market_cap"]) <= biggest_size_gap
    ]

    def ranking(candidate):
        distance = profile_distance(
            company_margin, company_growth, candidate.get("operating_margin"), candidate.get("revenue_growth")
        )
        return (distance is None, distance or 0, size_gap(company_value, candidate["market_cap"]))

    in_range.sort(key=ranking)
    return in_range[:how_many]


def ebitda(ebit, depreciation_and_amortisation):
    """Work out earnings before interest, tax, depreciation and amortisation: operating
    profit plus D&A.
    """
    return ebit + depreciation_and_amortisation


def price_from_ev_multiple(metric, multiple, net_debt_amount, shares):
    """Value a company from an enterprise-value multiple such as EV/Sales or EV/EBITDA:
    metric times multiple gives enterprise value, then net debt comes off and the rest is
    split across the shares.
    """
    enterprise_value_amount = metric * multiple
    equity_value = enterprise_value_amount - net_debt_amount
    return equity_value / shares


def price_from_pe(net_income, pe_multiple, shares):
    """Value a company from the price-to-earnings multiple: net income times the multiple
    is already equity value, so it only needs splitting across the shares.
    """
    return net_income * pe_multiple / shares


def price_from_forward_pe(forward_eps, forward_pe_multiple):
    """Value a company from the forward price-to-earnings multiple (workbook: `Multiples` H31): analysts'
    estimate of next year's earnings per share times the peers' forward P/E is already a price per
    share, so there is no net debt step and no division by the shares.
    """
    return forward_eps * forward_pe_multiple


def price_from_ps(revenue, ps_multiple, shares):
    """Value a company from the price-to-sales multiple (workbook: `Multiples` G30 and H30): revenue
    times the multiple is already equity value, like net income times P/E, so it only needs
    splitting across the shares. There is no net debt step, unlike EV/Sales.
    """
    return revenue * ps_multiple / shares


def table_range(prices):
    """Find the lowest and the highest price in a table of prices (a list of rows), as (low, high): the
    range the DCF bar on the football field covers (workbook: `Multiples` F87 and G87). A blank cell (None)
    is skipped, and a table with no price at all gives None.
    """
    flat = [price for row in prices for price in row if price is not None]
    return (min(flat), max(flat)) if flat else None


def upside_grid(prices, share_price):
    """Turn a table of prices into a table of upsides against the market price (0.2 means 20% above it), cell
    by cell, keeping a blank cell (None) blank. The colour and the percentage on each heatmap cell come from it.
    """
    return [[None if price is None else upside(price, share_price) for price in row] for row in prices]


def cells_above_price(prices, share_price):
    """Count how many cells of a table of prices are above the market price, as (above, cells that have a
    price): the figure behind the sentence under a sensitivity heatmap. A blank cell (None) is not counted.
    """
    priced = [price for row in prices for price in row if price is not None]
    return sum(1 for price in priced if price > share_price), len(priced)


def trading_range(closes):
    """Find the lowest and the highest closing price in a list of closing prices, as (low, high), or None when
    there are none. With a year of prices this is the 52-week range.
    """
    return (min(closes), max(closes)) if closes else None


# The methods on the football field, in the order they are drawn after the DCF: the label, the key in
# run_multiples' "price_ranges", and the key of its middle price.
FOOTBALL_FIELD_MULTIPLES = [
    ("EV/Sales", "ev_sales", "price_ev_sales"),
    ("EV/EBITDA", "ev_ebitda", "price_ev_ebitda"),
    ("P/E", "pe", "price_pe"),
    ("P/S", "ps", "price_ps"),
    ("Forward P/E", "forward_pe", "price_forward_pe"),
]


def football_field(dcf_range, dcf_price, multiples, share_price_range=None, analyst_targets=None):
    """List the rows of the football field, top to bottom, each {"label", "kind", "low", "middle", "high"}: the
    52-week trading range first (kind "trading", no middle; only when a range is given), then the analysts' price
    targets (kind "analysts": the lowest and highest target, with the mean as the middle; only when `analyst_targets`
    is given as a (low, mean, high) triple), then the DCF (kind
    "dcf": its range and the base price as the middle), then each multiple that has both a middle price and a
    range (kind "multiple": the middle half of the peers, and the median price). `multiples` is run_multiples'
    result, or None for a company with no peers (then only the DCF and the trading range remain).
    """
    rows = []
    if share_price_range is not None:
        rows.append({"label": "52-week", "kind": "trading",
                     "low": share_price_range[0], "middle": None, "high": share_price_range[1]})
    if analyst_targets is not None:
        low, mean, high = analyst_targets
        rows.append({"label": "Analysts", "kind": "analysts", "low": low, "middle": mean, "high": high})
    if dcf_range is not None and dcf_price is not None:
        rows.append({"label": "DCF", "kind": "dcf",
                     "low": dcf_range[0], "middle": dcf_price, "high": dcf_range[1]})
    if multiples is not None:
        for label, range_key, price_key in FOOTBALL_FIELD_MULTIPLES:
            price_range = multiples["price_ranges"][range_key]
            if price_range is not None and multiples[price_key] is not None:
                rows.append({"label": label, "kind": "multiple",
                             "low": price_range[0], "middle": multiples[price_key], "high": price_range[1]})
    return rows


def methods_above_price(rows, share_price):
    """Count how many of the valuation methods on the football field (the DCF and the multiples, not the
    trading range and not the analysts' targets, which are other people's opinions) have a middle value above the
    market price, as (above, total).
    """
    middles = [row["middle"] for row in rows if row["kind"] not in ("trading", "analysts")]
    return sum(1 for middle in middles if middle > share_price), len(middles)


def verdict(upside, threshold, cannot_value=False):
    """Say in one word what the DCF price says about the market price: "undervalued" when the DCF price is
    more than `threshold` above it (an upside of 0.15 or more than 15%), "overvalued" when it is more than
    `threshold` below it, and "fair" in between, limits included. A missing upside gives None (no verdict), and a
    DCF price the backstop rejects (`cannot_value`, see model_cannot_value) gives "cannot_value" instead of a verdict.
    This is a screening rule, not a cell in the workbook: it only names a number the page already shows.
    """
    if upside is None:
        return None
    if cannot_value:
        return "cannot_value"
    if upside > threshold:
        return "undervalued"
    if upside < -threshold:
        return "overvalued"
    return "fair"


def market_gap(dcf_price, market_price, low, high):
    """Say how many times the market price the DCF price is (2.0 is twice the market price), but only when that is
    below `low` or above `high`; inside that band, or without a positive market price, the answer is None. A screening
    rule for the "market vs model" line, not a cell in the workbook.
    """
    if dcf_price is None or not market_price or market_price <= 0:
        return None
    times = dcf_price / market_price
    return times if times < low or times > high else None


def dcf_vs_multiples(dcf_price, multiples_price):
    """Say how far the DCF price is above (positive) or below (negative) the price the
    multiples give, as a decimal.
    """
    return dcf_price / multiples_price - 1


# ---------------------------------------------------------------------------
# The whole DCF in one go
# ---------------------------------------------------------------------------

def run_full_dcf(
    base_revenue,
    growth_rates,
    operating_margins,
    tax_rate,
    da_pcts,
    capex_pcts,
    wc_pcts,
    risk_free_rate,
    beta,
    equity_risk_premium,
    pre_tax_cost_of_debt,
    share_price,
    shares,
    debt,
    cash_and_investments,
    terminal_growth_rate,
    wacc_override=None,
    pay_for_growth=False,
    industry_return_on_capital=None,
    stable_beta=None,
):
    """Run every step of the DCF in order, from revenue forecast to implied share price.

    Normally the discount rate (WACC) is worked out from the company's cost of equity and
    cost of debt. Pass wacc_override to use a rate of your own instead, for example to see
    how the price changes at a different WACC. Returns a dictionary holding every
    intermediate number as well as the final answer, so a page can show any of them; its
    "wacc" entry is the rate that was actually used.

    With pay_for_growth, the terminal value reinvests enough of the last year's profit to pay for its growth, at the
    industry's return on capital (never below the WACC; no figure means the WACC). Without it, the terminal value
    grows the last free cash flow, as the Excel valuation sheet does.

    With a stable_beta as well (the stable stage, Haavard's fix B, 9 Dec 2026), the years after the forecast get their own
    WACC: the cost of equity uses the stable beta, and the return on new money is floored at that stable WACC. The
    terminal value is then brought back to today at the forecast years' WACC, as before (workbook: checks rows 43-55).
    """
    revenues = project_revenue(base_revenue, growth_rates)
    cash_flows = free_cash_flows(revenues, operating_margins, tax_rate, da_pcts, capex_pcts, wc_pcts)

    equity_cost = cost_of_equity(risk_free_rate, beta, equity_risk_premium)
    debt_cost = after_tax_cost_of_debt(pre_tax_cost_of_debt, tax_rate)
    if wacc_override is None:
        discount_rate = wacc(share_price, shares, debt, equity_cost, debt_cost)
    else:
        discount_rate = wacc_override

    terminal_rate = discount_rate
    if pay_for_growth and stable_beta is not None:
        model_rate = wacc(share_price, shares, debt, equity_cost, debt_cost)
        terminal_rate = stable_stage_wacc(
            share_price, shares, debt, risk_free_rate, stable_beta, equity_risk_premium, debt_cost
        )
        if wacc_override is not None:
            terminal_rate = stable_wacc_after_override(wacc_override, model_rate, terminal_rate)

    pv_of_forecast = present_value_of_forecast(cash_flows, discount_rate)
    final_year_nopat = revenues[-1] * operating_margins[-1] * (1 - tax_rate)
    if pay_for_growth:
        new_capital_return = return_on_new_capital_used(industry_return_on_capital, terminal_rate)
        terminal = terminal_value_that_pays_for_growth(
            final_year_nopat, terminal_rate, terminal_growth_rate, new_capital_return
        )
        terminal_reinvestment = terminal_growth_rate / new_capital_return
    else:
        terminal = terminal_value(cash_flows[-1], discount_rate, terminal_growth_rate)
        new_capital_return = None
        terminal_reinvestment = None
    pv_of_terminal = present_value_of_terminal_value(terminal, discount_rate, len(cash_flows))
    enterprise = enterprise_value(pv_of_forecast, pv_of_terminal)

    net_debt_amount = net_debt(debt, cash_and_investments)
    equity, price = implied_share_price(enterprise, net_debt_amount, shares)

    return {
        "revenues": revenues,
        "free_cash_flows": cash_flows,
        "cost_of_equity": equity_cost,
        "after_tax_cost_of_debt": debt_cost,
        "wacc": discount_rate,
        "terminal_wacc": terminal_rate,
        "pv_of_forecast": pv_of_forecast,
        "final_year_nopat": final_year_nopat,
        "return_on_new_capital": new_capital_return,
        "terminal_reinvestment_rate": terminal_reinvestment,
        "terminal_value": terminal,
        "pv_of_terminal_value": pv_of_terminal,
        "enterprise_value": enterprise,
        "net_debt": net_debt_amount,
        "equity_value": equity,
        "implied_share_price": price,
        "upside": upside(price, share_price),
    }


# ---------------------------------------------------------------------------
# The whole multiples comparison in one go
# ---------------------------------------------------------------------------

def run_multiples(
    revenue,
    ebit,
    depreciation_and_amortisation,
    net_income,
    net_debt_amount,
    shares,
    peer_ev_sales,
    peer_ev_ebitda,
    peer_pe,
    peer_ps,
    forward_eps,
    peer_forward_pe,
    dcf_price,
    minimum_peers,
):
    """Value the company from its peers' multiples, then compare with the DCF price.

    Peers with a missing or meaningless multiple are left out of that one multiple, and a
    multiple with fewer than minimum_peers peers left is not used: its median and price come
    back as None. `forward_eps` is analysts' estimate of next year's earnings per share, or None when
    there is none (or it is not above zero, when a forward P/E would mean nothing); then the forward P/E
    price is None too. Returns a dictionary holding the peer medians, the five prices (EV/Sales,
    EV/EBITDA, P/E, P/S and forward P/E), the middle of the prices that exist (None if none do; with an
    even number of prices it is the average of the two in the middle), how far the DCF price is above
    or below it, and for each multiple the price range from the middle half of the peers ("price_ranges": a
    (low, high) pair, or None when it cannot be worked out), so a page can show any of them.
    """
    median_ev_sales = median_of_usable_multiples(peer_ev_sales, minimum_peers)
    median_ev_ebitda = median_of_usable_multiples(peer_ev_ebitda, minimum_peers)
    median_pe = median_of_usable_multiples(peer_pe, minimum_peers)
    median_ps = median_of_usable_multiples(peer_ps, minimum_peers)
    median_forward_pe = median_of_usable_multiples(peer_forward_pe, minimum_peers)

    price_ev_sales = (
        None
        if median_ev_sales is None
        else price_from_ev_multiple(revenue, median_ev_sales, net_debt_amount, shares)
    )
    price_ev_ebitda = (
        None
        if median_ev_ebitda is None
        else price_from_ev_multiple(
            ebitda(ebit, depreciation_and_amortisation), median_ev_ebitda, net_debt_amount, shares
        )
    )
    price_pe = None if median_pe is None else price_from_pe(net_income, median_pe, shares)
    price_ps = None if median_ps is None else price_from_ps(revenue, median_ps, shares)
    price_forward_pe = (
        None
        if median_forward_pe is None or forward_eps is None or forward_eps <= 0
        else price_from_forward_pe(forward_eps, median_forward_pe)
    )

    def price_range(peer_multiples, price_at):
        """The prices at the 25th and the 75th percentile of the peers' multiples, lower one first, or None."""
        quartiles = quartile_range(peer_multiples, minimum_peers)
        if quartiles is None:
            return None
        return tuple(sorted(price_at(multiple) for multiple in quartiles))

    ranges = {
        "ev_sales": price_range(
            peer_ev_sales, lambda multiple: price_from_ev_multiple(revenue, multiple, net_debt_amount, shares)
        ),
        "ev_ebitda": price_range(
            peer_ev_ebitda,
            lambda multiple: price_from_ev_multiple(
                ebitda(ebit, depreciation_and_amortisation), multiple, net_debt_amount, shares
            ),
        ),
        "pe": price_range(peer_pe, lambda multiple: price_from_pe(net_income, multiple, shares)),
        "ps": price_range(peer_ps, lambda multiple: price_from_ps(revenue, multiple, shares)),
        "forward_pe": (
            None
            if forward_eps is None or forward_eps <= 0
            else price_range(peer_forward_pe, lambda multiple: price_from_forward_pe(forward_eps, multiple))
        ),
    }

    prices = [
        price
        for price in (price_ev_sales, price_ev_ebitda, price_pe, price_ps, price_forward_pe)
        if price is not None
    ]
    median_price = peer_median(prices) if prices else None

    return {
        "median_ev_sales": median_ev_sales,
        "median_ev_ebitda": median_ev_ebitda,
        "median_pe": median_pe,
        "median_ps": median_ps,
        "median_forward_pe": median_forward_pe,
        "price_ev_sales": price_ev_sales,
        "price_ev_ebitda": price_ev_ebitda,
        "price_pe": price_pe,
        "price_ps": price_ps,
        "price_forward_pe": price_forward_pe,
        "price_ranges": ranges,
        "median_price": median_price,
        "dcf_vs_multiples": None if median_price is None else dcf_vs_multiples(dcf_price, median_price),
    }


# ---------------------------------------------------------------------------
# Comparable transactions: what buyers paid for whole companies (workbook: `Deals` sheet)
# ---------------------------------------------------------------------------

def deal_enterprise_value(headline_value, headline_kind, debt, cash_and_investments):
    """Turn the price a buyer announced into the deal's enterprise value (workbook: `Deals` J6:J10). A price
    given as equity value (what the shares cost) gets the target's debt added and its cash taken off; a price
    already given as enterprise value is used as it is.
    """
    if headline_kind == "equity":
        return headline_value + debt - cash_and_investments
    return headline_value


def last_twelve_months_revenue(last_full_year, this_year_so_far, same_period_last_year):
    """Find a company's revenue over the last twelve months (workbook: `Deals` K6:K10): the last full year,
    plus the quarters reported so far this year, minus the same quarters a year earlier.
    """
    return last_full_year + this_year_so_far - same_period_last_year


def run_precedent_deals(deals, revenue, net_debt_amount, shares, minimum_deals):
    """Value the company from what buyers paid for similar companies (workbook: `Deals` sheet). Each deal gets
    its enterprise value, its last twelve months of revenue and its EV / revenue multiple; then the median and
    the middle half (25th to 75th percentile) of the multiples are applied to the company's revenue and turned
    into prices per share. Returns the deals with the three figures added, the median, the (low, high)
    multiples, the price at the median and the (low, high) price range; the medians and prices are None when
    fewer than minimum_deals deals have a multiple.
    """
    rows = []
    for deal in deals:
        enterprise_value_amount = deal_enterprise_value(
            deal["headline_value"], deal["headline_kind"], deal["debt"], deal["cash_and_investments"]
        )
        ltm_revenue = last_twelve_months_revenue(
            deal["last_full_year_revenue"], deal["revenue_this_year_so_far"], deal["revenue_same_period_last_year"]
        )
        rows.append({
            **deal,
            "deal_enterprise_value": enterprise_value_amount,
            "ltm_revenue": ltm_revenue,
            "ev_revenue": ratio_or_none(enterprise_value_amount, ltm_revenue),
        })

    multiples = [row["ev_revenue"] for row in rows]
    median_multiple = median_of_usable_multiples(multiples, minimum_deals)
    multiple_range = quartile_range(multiples, minimum_deals)

    def price_at(multiple):
        """The company's price per share at one deal multiple."""
        return price_from_ev_multiple(revenue, multiple, net_debt_amount, shares)

    return {
        "deals": rows,
        "median_ev_revenue": median_multiple,
        "ev_revenue_range": multiple_range,
        "price_median": None if median_multiple is None else price_at(median_multiple),
        "price_range": None if multiple_range is None else tuple(sorted(price_at(m) for m in multiple_range)),
    }


# ---------------------------------------------------------------------------
# The reverse DCF: what does the market price imply? (workbook: `reverse dcf` sheet)
# ---------------------------------------------------------------------------

def solve_for_target(value_at, target, lowest, highest, tolerance):
    """Find the input, between lowest and highest, at which value_at(input) equals the target, by
    repeatedly halving the range. value_at must rise (or fall) steadily as the input rises. Returns
    None if the target is not reached anywhere in the range.
    """
    value_low, value_high = value_at(lowest), value_at(highest)
    if (value_low - target) * (value_high - target) > 0:       # both on the same side: no answer here
        return None
    rising = value_high >= value_low
    low, high = lowest, highest
    while high - low > tolerance:
        middle = (low + high) / 2
        if (value_at(middle) < target) == rising:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def reverse_dcf(dcf_inputs, market_price, terminal_growth_rate, wacc_override, search_range, tolerance):
    """Work out what the market price implies, in two ways. First, the shift in every year's
    operating margin that makes the DCF price equal the market price, holding revenue growth as
    given. Second, the shift in every year's revenue growth that does it, holding the margin as given.
    The WACC and terminal growth are the ones the DCF uses (wacc_override is None for the model's own).

    Each answer is a dictionary with the shift (a decimal: 0.05 is five points), the model's average
    over the forecast years, and the average the market price implies (the model's plus the shift); it
    is None if no shift within search_range, up or down, reaches the market price.
    """
    answers = {}
    for name, inputs_key in (("margin", "operating_margins"), ("growth", "growth_rates")):
        def price_at(shift, inputs_key=inputs_key):
            changed = dict(dcf_inputs)
            changed[inputs_key] = shift_rates(dcf_inputs[inputs_key], shift)
            return run_full_dcf(
                **changed, terminal_growth_rate=terminal_growth_rate, wacc_override=wacc_override
            )["implied_share_price"]

        shift = solve_for_target(price_at, market_price, -search_range, search_range, tolerance)
        model_average = sum(dcf_inputs[inputs_key]) / len(dcf_inputs[inputs_key])
        answers[name] = None if shift is None else {
            "shift": shift,
            "model_average": model_average,
            "implied_average": model_average + shift,
        }
    return answers


# ---------------------------------------------------------------------------
# The sensitivity table: price at many WACCs and terminal growth rates
# ---------------------------------------------------------------------------

def sensitivity_table(dcf_inputs, base_wacc, wacc_offsets, terminal_growth_rates, blank_impossible=False):
    """Work out the implied share price for every pairing of a WACC and a terminal growth rate.

    dcf_inputs holds every input run_full_dcf needs except the terminal growth rate and the
    WACC. The WACCs tried are the base WACC plus each offset (an offset of 0 is the base
    WACC itself). Returns the WACCs, the growth rates and the prices, one row of prices
    per WACC and one column per growth rate.

    A pairing whose growth rate is not below its WACC has no answer (the terminal value formula divides by
    their gap). Normally that stops the whole table with an error. With blank_impossible the price of such a
    pairing is None instead and the rest of the table is worked out; the error comes back only when no
    pairing at all has an answer.
    """
    wacc_rates = [base_wacc + offset for offset in wacc_offsets]

    def price_at(growth_rate, wacc_rate):
        try:
            return run_full_dcf(
                **dcf_inputs, terminal_growth_rate=growth_rate, wacc_override=wacc_rate
            )["implied_share_price"]
        except ValueError:
            if blank_impossible:
                return None
            raise

    prices = [[price_at(growth_rate, wacc_rate) for growth_rate in terminal_growth_rates] for wacc_rate in wacc_rates]
    if blank_impossible and all(price is None for row in prices for price in row):
        raise ValueError("No pairing of these discount rates and growth rates has an answer: every growth rate is at or above its WACC.")
    return {
        "wacc_rates": wacc_rates,
        "terminal_growth_rates": list(terminal_growth_rates),
        "prices": prices,
    }


def margin_growth_table(dcf_inputs, terminal_growth_rate, wacc_override, margin_shifts, growth_shifts):
    """Work out the implied share price for every pairing of a shift in operating margin and a shift
    in revenue growth (workbook: `reverse dcf` sheet, shifts in C7 and C8).

    Each shift is a decimal added to every forecast year (0.05 is five percentage points). The WACC
    and terminal growth are the ones the DCF uses (wacc_override is None for the model's own), so the
    price at no shift is the DCF's own. Returns the shifts, the average margin and the average growth
    each shift gives over the forecast years, and the prices, one row per margin shift and one column
    per growth shift.
    """
    def price_at(margin_shift, growth_shift):
        changed = dict(dcf_inputs)
        changed["operating_margins"] = shift_rates(dcf_inputs["operating_margins"], margin_shift)
        changed["growth_rates"] = shift_rates(dcf_inputs["growth_rates"], growth_shift)
        return run_full_dcf(
            **changed, terminal_growth_rate=terminal_growth_rate, wacc_override=wacc_override
        )["implied_share_price"]

    average_margin = sum(dcf_inputs["operating_margins"]) / len(dcf_inputs["operating_margins"])
    average_growth = sum(dcf_inputs["growth_rates"]) / len(dcf_inputs["growth_rates"])
    return {
        "margin_shifts": list(margin_shifts),
        "growth_shifts": list(growth_shifts),
        "margin_averages": [average_margin + shift for shift in margin_shifts],
        "growth_averages": [average_growth + shift for shift in growth_shifts],
        "prices": [[price_at(margin, growth) for growth in growth_shifts] for margin in margin_shifts],
    }


def price_change_per_point(dcf_inputs, terminal_growth_rate, wacc_override, input_name, point):
    """Say how many dollars the share price moves when one input goes up by `point` (0.01 is one percentage point), with
    everything else as it is. `input_name` is "growth_rates" or "operating_margins" (every forecast year moves), or
    "terminal_growth_rate". The page shows it under each slider, for example "+1 pt = about +$12 a share". Stops with a
    ValueError if the raised terminal growth would reach the WACC.
    """
    def price(inputs, terminal):
        return run_full_dcf(**inputs, terminal_growth_rate=terminal, wacc_override=wacc_override)["implied_share_price"]

    before = price(dcf_inputs, terminal_growth_rate)
    if input_name == "terminal_growth_rate":
        return price(dcf_inputs, terminal_growth_rate + point) - before
    changed = dict(dcf_inputs)
    changed[input_name] = shift_rates(dcf_inputs[input_name], point)
    return price(changed, terminal_growth_rate) - before


def run_scenarios(
    dcf_inputs, terminal_growth_rate, wacc_override, margin_shifts, growth_shifts, probabilities,
    market_price, tolerance,
):
    """Value the company in several scenarios and weight the prices by how likely each is (workbook:
    `scenarios` sheet, rows 5-24).

    Each scenario is a shift in every forecast year's operating margin and another in every year's
    revenue growth (decimals: 0.05 is five percentage points), added to the inputs the DCF uses. The
    WACC and terminal growth are the same in all of them, so a scenario with no shifts is the DCF's own
    price. `margin_shifts`, `growth_shifts` and `probabilities` are lists of the same length, one entry
    per scenario (bear, base, bull). The probabilities are decimals and must add up to 1, to within
    `tolerance`, or this stops with a plain error. Returns each scenario's price and its gap to the
    market price, and the probability-weighted price and its gap to the market price.
    """
    if not len(margin_shifts) == len(growth_shifts) == len(probabilities):
        raise ValueError("Every scenario needs a margin shift, a growth shift and a probability.")
    if abs(sum(probabilities) - 1) > tolerance:
        raise ValueError("The scenario probabilities must add up to 100%%, not %.1f%%." % (sum(probabilities) * 100))

    def price_in(margin_shift, growth_shift):
        changed = dict(dcf_inputs)
        changed["operating_margins"] = shift_rates(dcf_inputs["operating_margins"], margin_shift)
        changed["growth_rates"] = shift_rates(dcf_inputs["growth_rates"], growth_shift)
        return run_full_dcf(
            **changed, terminal_growth_rate=terminal_growth_rate, wacc_override=wacc_override
        )["implied_share_price"]

    prices = [price_in(margin, growth) for margin, growth in zip(margin_shifts, growth_shifts)]
    weighted_price = sum(probability * price for probability, price in zip(probabilities, prices))
    return {
        "prices": prices,
        "upsides": [price / market_price - 1 for price in prices],
        "probabilities": list(probabilities),
        "weighted_price": weighted_price,
        "weighted_vs_market": weighted_price / market_price - 1,
    }


# ---------------------------------------------------------------------------
# Starting point for other companies (docs/model.md: "Starting point for other companies")
# ---------------------------------------------------------------------------

def last_year_ratios(
    revenue,
    prior_revenue,
    ebit,
    income_tax,
    income_before_tax,
    depreciation_and_amortisation,
    capex,
    cash_from_working_capital,
):
    """Work out a company's six ratios for its last reported year: revenue growth,
    operating margin, tax rate, D&A %, capex % and working capital %.

    Capex is the amount spent, as a positive number; cash from working capital is positive
    when cash comes in. Stops with a plain error if revenue is zero in either year, or if
    the company made no profit before tax, because the ratios would mean nothing.
    """
    if revenue <= 0 or prior_revenue <= 0:
        raise ValueError("Revenue must be above zero in both years to work out growth and margins.")
    if income_before_tax <= 0:
        raise ValueError("A tax rate can't be worked out because the company made no pre-tax profit.")
    return {
        "revenue_growth": revenue / prior_revenue - 1,
        "operating_margin": ebit / revenue,
        "tax_rate": income_tax / income_before_tax,
        "da_pct": depreciation_and_amortisation / revenue,
        "capex_pct": capex / revenue,
        "wc_pct": cash_from_working_capital / revenue,
    }


def fade_growth_rates(last_year_growth, terminal_growth_rate, years):
    """Step revenue growth from last year's rate down (or up) to the terminal growth rate in
    equal steps, reaching it in the last forecast year.

    Returns a list with one growth rate per forecast year.
    """
    if years < 1:
        raise ValueError("The forecast needs at least one year.")
    step = (terminal_growth_rate - last_year_growth) / years
    rates = []
    growth = last_year_growth
    for _ in range(years):
        growth = growth + step
        rates.append(growth)
    return rates


def fade_capex_pcts(last_year_capex_pct, da_pct, years):
    """Step capex as a share of revenue down from last year's level to the D&A level in equal
    steps, reaching it in the last forecast year. In the long run a company cannot spend far
    more than it depreciates.

    Capex that is already at or below D&A stays where it is: it is never pushed up. Returns a
    list with one capex % per forecast year.
    """
    target = min(last_year_capex_pct, da_pct)
    return fade_growth_rates(last_year_capex_pct, target, years)


def fade_working_capital_pcts(last_year_wc_pct, years):
    """Step cash from working capital, as a share of revenue, from last year's level to zero in
    equal steps, reaching zero in the last forecast year. A company cannot keep gaining or
    losing a large share of its revenue in working capital year after year, whether last
    year's figure was an inflow or an outflow.

    Returns a list with one working capital % per forecast year.
    """
    return fade_growth_rates(last_year_wc_pct, 0.0, years)


def is_fast_grower(last_year_growth, threshold):
    """Say whether a company grew fast enough last year to get the longer forecast: growth above
    the threshold (workbook: `starting point` C93).
    """
    return last_year_growth > threshold


def forecast_years(last_year_growth, threshold, usual_years, fast_grower_years):
    """Pick how many years the starting point forecasts: the longer number for a fast grower, so
    its growth fades more gently, and the usual number for everyone else (workbook: `starting
    point` C94).
    """
    return fast_grower_years if is_fast_grower(last_year_growth, threshold) else usual_years


def target_margin(last_year_margin, peer_median_margin, industry_margin_cap):
    """Pick the operating margin a fast grower moves towards: its peers' median margin, but never
    above the industry's margin, and never below its own margin from last year, so a margin only
    ever rises (workbook: `starting point` C97, Haavard's "raise only" choice, 4 Dec 2026).

    With no peer median there is nothing to move towards, so last year's margin is kept. With no
    industry margin the peer median is used without a cap.
    """
    if peer_median_margin is None:
        return last_year_margin
    target = peer_median_margin
    if industry_margin_cap is not None:
        target = min(target, industry_margin_cap)
    return max(last_year_margin, target)


def fade_margins(last_year_margin, target, years_to_target, years):
    """Step the operating margin from last year's level to the target in equal steps, reaching it
    in year years_to_target and holding it there for the rest of the forecast (workbook: `starting
    point` rows 102 and 120). The margin can climb (a fast grower) or fall (a cyclical company at a
    peak) the same way. Returns a list with one margin per forecast year.
    """
    if years_to_target < 1:
        raise ValueError("The margin needs at least one year to reach its target.")
    step = (target - last_year_margin) / years_to_target
    return [
        last_year_margin + step * year if year < years_to_target else target
        for year in range(1, years + 1)
    ]


def size_growth_ceiling(average_growth_limit, terminal_growth_rate, years):
    """Find the highest growth a large company's forecast may start at, so that growth fading in a straight line to the
    terminal rate over the forecast averages no more than the limit (workbook: `starting point` C158). The average of
    such a fade is starting growth x (1 - k) + terminal growth x k, with k = (years + 1) / (2 x years); this solves it
    for the starting growth. Over 10 years: (limit - 0.55 x terminal) / 0.45.
    """
    if years < 2:
        raise ValueError("A speed limit needs a forecast of at least two years.")
    weight_on_terminal = (years + 1) / (2 * years)
    return (average_growth_limit - weight_on_terminal * terminal_growth_rate) / (1 - weight_on_terminal)


def is_cyclical(industry, cyclical_industries):
    """Say whether a company's industry is a boom-and-bust (cyclical) one, where one year's profit can be far from
    normal: its Yahoo Finance industry name is in the list, ignoring capitals and spaces at the ends (workbook:
    `starting point` C111). A missing industry is not cyclical.
    """
    if not industry:
        return False
    wanted = industry.strip().casefold()
    return any(name.casefold() == wanted for name in cyclical_industries)


def has_loss_year(operating_incomes):
    """Say whether a company made an operating loss in any of the years given (its recent history), which is the clearest
    sign it has been through a bust. Years with no figure are skipped (workbook: `starting point` C117). Haavard's rule,
    7 Dec 2026: a chip maker only gets cyclical mode if it had such a year, so Micron does and Nvidia does not.
    """
    return any(income is not None and income < 0 for income in operating_incomes)


def cap_starting_growth(last_year_growth, ceiling):
    """Start a cyclical company's growth fade no higher than the ceiling, because one boom year's growth (Micron's
    +256%) cannot be projected forward (workbook: `starting point` C113). Growth at or below it, or a fall, is kept.
    """
    return min(last_year_growth, ceiling)


def tax_rate_used(last_year_tax_rate, normal_tax_rate, ceiling=None):
    """Pick the tax rate for a forecast: last year's rate, unless it was negative (the company got a tax
    benefit that year, which cannot go on forever), and then a normal rate instead (workbook: `starting
    point` C73, the IF in that cell). With a ceiling, the rate is never above it (workbook: `starting point`
    C131), because a one-off year such as Aker BP's 97.1% cannot be paid for ever.
    """
    rate = normal_tax_rate if last_year_tax_rate < 0 else last_year_tax_rate
    return rate if ceiling is None else min(rate, ceiling)


def tax_ceiling(country, industry, petroleum_ceilings, petroleum_industries, general_ceiling):
    """Find the highest tax rate a company could pay for good: its country's petroleum rate when it is an oil or gas
    producer in a country with a petroleum tax (Norway's 78%), otherwise the general ceiling (workbook: `starting
    point` C130). A missing country or industry gets the general ceiling.
    """
    if industry in petroleum_industries and country in petroleum_ceilings:
        return petroleum_ceilings[country]
    return general_ceiling


def adjusted_beta(observed_beta, weight_on_observed, market_beta):
    """Pull a company's observed beta part of the way towards the market's beta of 1, because extreme
    betas tend to drift towards 1 over time (workbook: `starting point` C79). With the usual weights it is
    two-thirds of the observed beta plus one-third of the market's.
    """
    return weight_on_observed * observed_beta + (1 - weight_on_observed) * market_beta


def debt_to_equity(debt, market_value_of_equity):
    """Divide debt by the market value of the shares: how much the company borrows for every dollar its shares are
    worth (workbook: WACC C33).
    """
    return debt / market_value_of_equity


def relevered_beta(unlevered_beta, tax_rate, debt_to_equity_ratio):
    """Turn an industry's beta without debt (unlevered) into one for this company, by adding back the extra risk its
    own borrowing gives its shareholders: unlevered x (1 + (1 - tax) x debt-to-equity), the Hamada formula
    (workbook: WACC C34).
    """
    return unlevered_beta * (1 + (1 - tax_rate) * debt_to_equity_ratio)


def starting_point_assumptions(
    ratios, terminal_growth_rate, years, normal_tax_rate=None, margin_target=None, years_to_target=None,
    growth_ceiling=None, tax_ceiling=None,
):
    """Turn last year's ratios into a starting forecast: growth fades to the terminal rate,
    capex fades down to the D&A level if it was above it, working capital fades to zero, and
    the operating margin, tax rate and D&A % stay at last year's level. If a normal tax rate is given and
    last year's rate was negative, the normal rate is used instead, and if a tax ceiling is given the rate is never
    above it (see tax_rate_used). If a margin
    target is given (a fast grower or a cyclical company), the margin moves to it by year years_to_target instead
    of staying flat, up or down. If a growth ceiling is given (a cyclical company), growth fades from last year's
    rate or the ceiling, whichever is lower (see cap_starting_growth).

    Returns the assumptions in the same shapes run_full_dcf takes, so they can be passed
    straight in. This is a starting point, not a forecast.
    """
    starting_growth = ratios["revenue_growth"]
    if growth_ceiling is not None:
        starting_growth = cap_starting_growth(starting_growth, growth_ceiling)
    tax_rate = ratios["tax_rate"]
    if normal_tax_rate is not None:
        tax_rate = tax_rate_used(tax_rate, normal_tax_rate, tax_ceiling)
    return {
        "growth_rates": fade_growth_rates(starting_growth, terminal_growth_rate, years),
        "operating_margins": (
            [ratios["operating_margin"]] * years if margin_target is None
            else fade_margins(ratios["operating_margin"], margin_target, years_to_target, years)
        ),
        "tax_rate": tax_rate,
        "da_pcts": [ratios["da_pct"]] * years,
        "capex_pcts": fade_capex_pcts(ratios["capex_pct"], ratios["da_pct"], years),
        "wc_pcts": fade_working_capital_pcts(ratios["wc_pct"], years),
    }


# ---------------------------------------------------------------------------
# The stock screen: oversold, but still a healthy business (Haavard's brief, 7 Dec 2026)
# ---------------------------------------------------------------------------

def safe_ratio(top, bottom):
    """Divide one number by another, or give None when either is missing or the bottom is zero, so one gap in Yahoo's
    data marks a stock "data missing" instead of stopping the whole screen.
    """
    if top is None or bottom is None or bottom == 0:
        return None
    return top / bottom


def price_test(price, high_52_weeks, stock_return_3m, sector_return_3m, min_below_high, min_sector_gap):
    """Say whether a stock's price has fallen enough to look oversold: at least min_below_high under its 52-week high,
    or at least min_sector_gap behind its sector fund over three months. Returns both measures and the answer.
    The fall from the high is a negative fraction (-0.20 is 20% below); so is the gap when the stock lags.
    """
    below_high = None if safe_ratio(price, high_52_weeks) is None else price / high_52_weeks - 1
    sector_gap = None
    if stock_return_3m is not None and sector_return_3m is not None:
        sector_gap = stock_return_3m - sector_return_3m
    # Compared as prices (80 <= 100 x 0.8), not as the fraction, so a stock exactly on the line passes despite rounding.
    passed = (below_high is not None and price <= high_52_weeks * (1 - min_below_high)) or (
        sector_gap is not None and sector_gap <= -min_sector_gap
    )
    return {"below_high": below_high, "sector_gap": sector_gap, "passed": passed}


def quality_checks(year, last_year, max_net_debt_to_ebitda, max_revenue_fall, max_margin_fall):
    """Run the five health checks on a company's last two years: free cash flow above zero, operating profit above zero,
    net debt under max_net_debt_to_ebitda times EBITDA, revenue not down more than max_revenue_fall, and operating
    margin not down more than max_margin_fall (in points). Each answer is True, False, or None when a figure is missing.

    Each year is a dictionary of $ millions: revenue, operating_income, cash_from_operations, capex (a positive amount),
    depreciation_and_amortisation, debt and cash. last_year needs only revenue and operating_income.
    """
    free_cash_flow = None
    if year.get("cash_from_operations") is not None and year.get("capex") is not None:
        free_cash_flow = year["cash_from_operations"] - year["capex"]
    operating_income = year.get("operating_income")

    debt_check = None
    figures = [year.get(name) for name in ("debt", "cash", "operating_income", "depreciation_and_amortisation")]
    if None not in figures:
        net_debt = year["debt"] - year["cash"]
        ebitda = year["operating_income"] + year["depreciation_and_amortisation"]
        if net_debt <= 0:
            debt_check = True                  # more cash than debt: nothing to pay down
        elif ebitda <= 0:
            debt_check = False                 # debt, and no operating cash earnings to pay it from
        else:
            debt_check = net_debt / ebitda < max_net_debt_to_ebitda

    revenue_change = safe_ratio(year.get("revenue"), last_year.get("revenue"))
    margin = safe_ratio(operating_income, year.get("revenue"))
    last_margin = safe_ratio(last_year.get("operating_income"), last_year.get("revenue"))

    return {
        "free_cash_flow_positive": None if free_cash_flow is None else free_cash_flow > 0,
        "operating_profit_positive": None if operating_income is None else operating_income > 0,
        "debt_manageable": debt_check,
        "revenue_holding_up": None if revenue_change is None else year["revenue"] >= last_year["revenue"] * (1 - max_revenue_fall),
        "margin_holding_up": None if margin is None or last_margin is None else margin - last_margin >= -max_margin_fall,
    }


F_SCORE_TESTS = [
    "profitable", "cash_coming_in", "more_profitable", "profit_backed_by_cash", "less_debt",
    "better_able_to_pay_bills", "no_new_shares", "better_margin", "using_assets_better",
]


def f_score(year, last_year, assets_two_years_ago):
    """Work out the Piotroski F-score: nine yes/no tests on two years of results, one point for each yes, 0 to 9
    (Piotroski 2000, Journal of Accounting Research 38; workbook: `f-score` sheet). Ratios use the assets at the start of
    each year, so the year before last's assets are needed too. Returns each test's ratios and point, and the total;
    the total is None when a figure is missing.

    Each year is a dictionary of $ millions (shares in millions): net_income, total_assets, cash_from_operations,
    long_term_debt, current_assets, current_liabilities, shares_outstanding, revenue and gross_profit.
    """
    start_assets, last_start_assets = last_year.get("total_assets"), assets_two_years_ago

    def average(a, b):
        return None if a is None or b is None else (a + b) / 2

    roa = safe_ratio(year.get("net_income"), start_assets)
    last_roa = safe_ratio(last_year.get("net_income"), last_start_assets)
    cash_return = safe_ratio(year.get("cash_from_operations"), start_assets)
    leverage = safe_ratio(year.get("long_term_debt"), average(start_assets, year.get("total_assets")))
    last_leverage = safe_ratio(last_year.get("long_term_debt"), average(last_start_assets, start_assets))
    current_ratio = safe_ratio(year.get("current_assets"), year.get("current_liabilities"))
    last_current_ratio = safe_ratio(last_year.get("current_assets"), last_year.get("current_liabilities"))
    gross_margin = safe_ratio(year.get("gross_profit"), year.get("revenue"))
    last_gross_margin = safe_ratio(last_year.get("gross_profit"), last_year.get("revenue"))
    turnover = safe_ratio(year.get("revenue"), start_assets)
    last_turnover = safe_ratio(last_year.get("revenue"), last_start_assets)
    shares, last_shares = year.get("shares_outstanding"), last_year.get("shares_outstanding")
    cash_from_operations = year.get("cash_from_operations")

    def point(this, that, rule):
        return None if this is None or that is None else int(rule(this, that))

    tests = {
        "profitable": (roa, None, point(roa, 0, lambda a, b: a > b)),                                  # F16
        "cash_coming_in": (cash_from_operations, None, point(cash_from_operations, 0, lambda a, b: a > b)),  # F17
        "more_profitable": (roa, last_roa, point(roa, last_roa, lambda a, b: a > b)),                  # F18
        "profit_backed_by_cash": (cash_return, roa, point(cash_return, roa, lambda a, b: a > b)),       # F19
        "less_debt": (leverage, last_leverage, point(leverage, last_leverage, lambda a, b: a < b)),     # F20
        "better_able_to_pay_bills": (
            current_ratio, last_current_ratio, point(current_ratio, last_current_ratio, lambda a, b: a > b)),  # F21
        "no_new_shares": (shares, last_shares, point(shares, last_shares, lambda a, b: a <= b)),        # F22
        "better_margin": (gross_margin, last_gross_margin, point(gross_margin, last_gross_margin, lambda a, b: a > b)),  # F23
        "using_assets_better": (turnover, last_turnover, point(turnover, last_turnover, lambda a, b: a > b)),  # F24
    }
    points = [tests[name][2] for name in F_SCORE_TESTS]
    return {
        "tests": {name: {"this_year": tests[name][0], "compared_with": tests[name][1], "point": tests[name][2]}
                  for name in F_SCORE_TESTS},
        "total": None if None in points else sum(points),                                               # F25
    }


def quality_verdict(sector, checks, not_tested_sectors):
    """Give one word for the health test: "not tested" for banks, insurers and property trusts (their debt and cash flow
    mean something else), "data missing" if any check has no answer, otherwise "passed" (all five) or "failed".
    """
    if sector in not_tested_sectors:
        return "not tested"
    answers = list(checks.values())
    if None in answers:
        return "data missing"
    return "passed" if all(answers) else "failed"


def period_return(closes, trading_days):
    """Work out how much a price rose or fell over the last trading_days days, as a fraction (0.05 is up 5%), from
    closing prices oldest first. Uses dividend-adjusted closes, so dividends count. None if there are too few prices.
    """
    if closes is None or len(closes) <= trading_days or not closes[-1 - trading_days]:
        return None
    return closes[-1] / closes[-1 - trading_days] - 1


def in_usd(amount, local_per_usd):
    """Turn an amount in another currency into US dollars, given how many units of that currency one dollar buys
    (9.8886 kroner per dollar on 7 Dec 2026). None if either is missing.
    """
    if amount is None or not local_per_usd:
        return None
    return amount / local_per_usd


# ---------------------------------------------------------------------------
# The hit rate (screener step 7): did the picks beat their own sector fund?
# ---------------------------------------------------------------------------

def return_after(closes, trading_days, stopped_trading=False):
    """Work out the return from the first close (the day of the pick) to the close trading_days later, as a fraction,
    from dividend-adjusted closes. None until that many days have passed. A share that stopped trading (bought out or
    delisted) keeps its last price instead of dropping out, so the results never look better than they were.
    """
    if not closes or not closes[0]:
        return None
    if len(closes) > trading_days:
        return closes[trading_days] / closes[0] - 1
    return closes[-1] / closes[0] - 1 if stopped_trading else None


def excess_return(stock_closes, fund_closes, trading_days, stopped_trading=False):
    """The pick's return minus its fund's over the same trading days (both from the day of the pick), as a fraction.
    -0.03 means it trailed its fund by 3 points. None until the fund has that many days.
    """
    fund = return_after(fund_closes, trading_days)
    stock = return_after(stock_closes, trading_days, stopped_trading)
    return None if fund is None or stock is None else stock - fund


def hit_rate(excess_returns):
    """Count how many picks beat their fund (an excess return above zero) out of those old enough to judge, and the
    average excess return. Always reports the count beside the rate, so 3 out of 4 never looks like proof.
    Returns {"hits", "count", "rate", "average_excess"}; rate and average are None with no picks to judge.
    """
    judged = [value for value in excess_returns if value is not None]
    hits = sum(value > 0 for value in judged)
    return {
        "hits": hits,
        "count": len(judged),
        "rate": hits / len(judged) if judged else None,
        "average_excess": sum(judged) / len(judged) if judged else None,
    }


def days_between(earlier, later):
    """Count the calendar days from one date to another, both written "2026-12-04"."""
    return (datetime.date.fromisoformat(later) - datetime.date.fromisoformat(earlier)).days
