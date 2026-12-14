"""Tests for engine.py: the steps that turn a company's figures into the page's numbers.

They use Adobe's frozen snapshot from data.py (the Excel model's figures), so each price can be matched against a
workbook cell. The steps themselves moved here from app.py on 7 Dec 2026 without any change to the maths, so the
same numbers must come out as before.
"""

import ast
from pathlib import Path

import pytest

import assumptions
import data
import engine
import valuation


def close(expected):
    """Match a number to the workbook's value, allowing only rounding noise."""
    return pytest.approx(expected, rel=1e-9)


def adobe(use_yahoo_beta):
    """Value Adobe's snapshot at the page's base case (no slider moved, the model's own WACC, terminal growth at the
    risk-free rate with the stable stage), with either beta."""
    company = engine.apply_beta_choice(data.snapshot_source("ADBE"), use_yahoo_beta)
    dcf_inputs = engine.build_dcf_inputs(company, 0.0, 0.0)
    dcf, multiples = engine.run_valuation(company, dcf_inputs, assumptions.STABLE_GROWTH_RATE)
    return company, dcf_inputs, dcf, multiples


def old_terminal_value_price(dcf_inputs):
    """The DCF price with the old terminal value (the last free cash flow grown forever, as the valuation sheet does)."""
    return valuation.run_full_dcf(
        **dict(dcf_inputs, pay_for_growth=False), terminal_growth_rate=assumptions.TERMINAL_GROWTH_RATE
    )["implied_share_price"]


def test_adobe_with_the_industry_beta_is_316_66_with_the_old_terminal_value():
    company, dcf_inputs, _, _ = adobe(use_yahoo_beta=False)
    assert company["industry"] == assumptions.ADOBE_INDUSTRY
    assert dcf_inputs["beta"] == close(1.311288533832686)          # WACC sheet C34, the relevered industry beta
    assert old_terminal_value_price(dcf_inputs) == close(316.66477745473156)   # WACC sheet C37


def test_adobe_with_the_industry_beta_pays_for_its_growth():
    _, dcf_inputs, dcf, _ = adobe(use_yahoo_beta=False)
    assert dcf_inputs["pay_for_growth"] is True
    assert dcf_inputs["industry_return_on_capital"] == 0.2932       # checks C31, Software (System & Application)
    assert dcf["return_on_new_capital"] == close(0.2932)
    assert dcf_inputs["stable_beta"] == 1.0                          # checks C44
    assert dcf["implied_share_price"] == close(441.5907632504752)   # Python: WACC C36 beta with checks rows 43-55
    assert round(dcf["implied_share_price"], 2) == 441.59


def test_adobe_with_yahoos_beta_is_the_excel_base_case_305_60_with_the_old_terminal_value():
    _, dcf_inputs, dcf, _ = adobe(use_yahoo_beta=True)
    assert dcf_inputs["beta"] == close(1.38)                         # the observed beta typed into the WACC sheet
    assert dcf["wacc"] == close(0.1092663186975655)                  # WACC 10.93%
    assert old_terminal_value_price(dcf_inputs) == close(305.60201673218938)   # valuation sheet C26


def test_adobe_with_yahoos_beta_is_checks_c55_436_42():
    _, _, dcf, _ = adobe(use_yahoo_beta=True)
    assert dcf["terminal_wacc"] == close(0.0934538071363916)          # checks C46
    assert dcf["terminal_value"] == close(238728.16644205526)         # checks C52
    assert dcf["implied_share_price"] == close(436.4197375317413)    # checks C55
    assert round(dcf["implied_share_price"], 2) == 436.42


def test_adobe_with_yahoos_beta_and_no_stable_stage_is_still_checks_c39_272_22():
    company, dcf_inputs, _, _ = adobe(use_yahoo_beta=True)
    dcf, _ = engine.run_valuation(company, dict(dcf_inputs, stable_beta=None), assumptions.TERMINAL_GROWTH_RATE)
    assert dcf["terminal_value"] == close(124831.1624559925)          # checks C36
    assert dcf["implied_share_price"] == close(272.21597040861394)   # checks C39


def test_an_industry_without_a_return_on_capital_reinvests_at_the_wacc():
    company = dict(data.snapshot_source("ADBE"), ticker="XYZ", industry="Banks - Regional")   # NA in Damodaran's table
    company = engine.add_return_on_capital(company)
    assert company["industry_return_on_capital"] is None
    dcf_inputs = engine.build_dcf_inputs(company, 0.0, 0.0)
    dcf, _ = engine.run_valuation(company, dcf_inputs, assumptions.TERMINAL_GROWTH_RATE)
    assert dcf["return_on_new_capital"] == close(dcf["terminal_wacc"])     # the stable stage's WACC
    assert dcf["terminal_reinvestment_rate"] == close(assumptions.TERMINAL_GROWTH_RATE / dcf["terminal_wacc"])


def test_the_return_on_capital_lookup_ignores_capitals_and_spaces():
    assert engine.industry_return_on_capital("  semiconductors ") == 0.2723
    assert engine.industry_return_on_capital(None) is None
    assert engine.industry_return_on_capital("Banks - Regional") is None
    assert engine.industry_return_on_capital("Utilities\u2014Regulated Electric") == 0.0692        # Yahoo's older dash: Power
    assert engine.industry_return_on_capital("Widgets") is None


def test_every_yahoo_industry_finds_its_damodaran_row():
    for industry, row in assumptions.YAHOO_TO_DAMODARAN.items():
        assert engine.damodaran_industry(industry) == row
        assert engine.damodaran_industry(industry.upper()) == row
    assert engine.damodaran_industry(None) is None and engine.damodaran_industry("Widgets") is None


def test_mcdonalds_gets_damodarans_restaurant_row():
    assert engine.damodaran_figures("Restaurants") == {
        "name": "Restaurant/Dining", "unlevered_beta": 0.78, "cost_of_capital": 0.0716,
        "return_on_capital": 0.1836, "operating_margin": 0.1579,
    }
    company = engine.apply_beta_choice(dict(data.snapshot_source("ADBE"), ticker="MCD", industry="Restaurants"), False)
    assert company["industry_unlevered_beta"] == 0.78
    assert engine.add_return_on_capital(company)["industry_return_on_capital"] == 0.1836


def test_banks_and_insurers_get_no_industry_figures():
    for industry in ("Banks - Diversified", "Credit Services", "Insurance - Life", "Capital Markets", "Asset Management"):
        assert engine.damodaran_industry(industry) in assumptions.DAMODARAN_FINANCIAL_INDUSTRIES
        assert engine.damodaran_figures(industry) is None
        assert engine.industry_unlevered_beta(industry) is None
        assert engine.industry_cost_of_capital(industry) is None


def test_the_highest_margin_cap_is_tobaccos_and_leaves_out_financial_rows():
    assert engine.highest_industry_margin_cap() == 0.4354                    # Damodaran, Tobacco, January 2026


def test_adobes_multiples_match_the_multiples_sheet():
    _, _, _, multiples = adobe(use_yahoo_beta=True)
    assert multiples["price_ev_sales"] == close(333.5830992736077)
    assert multiples["price_ev_ebitda"] == close(420.51859564164647)
    assert multiples["price_pe"] == close(463.5363196125907)
    assert multiples["price_ps"] == close(286.0337288135593)
    assert multiples["price_forward_pe"] == close(390.5925)
    assert multiples["median_price"] == close(390.5925)              # the middle of the five prices


def test_the_model_wacc_ignores_a_wacc_typed_in_by_the_reader():
    company, dcf_inputs, _, _ = adobe(use_yahoo_beta=True)
    dcf, _ = engine.run_valuation(company, dcf_inputs, assumptions.TERMINAL_GROWTH_RATE, wacc_override=0.09)
    assert dcf["wacc"] == close(0.09)
    assert engine.model_wacc(dcf_inputs) == close(0.1092663186975655)


def test_without_a_profile_lookup_the_industry_is_left_out():
    fast = dict(data.snapshot_source("ADBE"), ticker="FAST", revenue=200.0, prior_year_revenue=100.0)
    assert engine.add_industry(fast)["industry"] is None
    assert engine.company_industry(fast) is None
    assert engine.add_industry(fast, lambda ticker: {"industry": "Semiconductors"})["industry"] == "Semiconductors"


def test_a_profile_that_cannot_be_read_counts_as_no_industry():
    def broken(ticker):
        raise ValueError("Yahoo is not answering")
    company = dict(data.snapshot_source("ADBE"), ticker="OTHER")
    assert engine.company_industry(company, broken) is None


def test_a_one_off_adjustment_moves_only_operating_income():
    company = data.snapshot_source("ADBE")
    adjusted = engine.apply_adjustment(company, -500.0)
    assert adjusted["ebit"] == company["ebit"] - 500.0
    assert adjusted["net_income"] == company["net_income"]
    assert engine.apply_adjustment_to_ttm(None, -500.0) is None
    assert engine.apply_adjustment_to_ttm({"operating_income": 1000.0}, -500.0) == {"operating_income": 500.0}


def test_the_engine_does_not_use_streamlit():
    # The point of engine.py is that its numbers do not depend on the page's framework (docs/decisions.md, 7 Dec 2026).
    tree = ast.parse(Path(engine.__file__).read_text())
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert "streamlit" not in imported
    assert imported <= {"assumptions", "valuation"}


def test_value_company_gives_every_number_for_adobe_in_one_call():
    company = engine.apply_beta_choice(data.snapshot_source("ADBE"), False)
    valued = engine.value_company(company)
    assert valued["dcf_error"] is None
    assert valued["dcf"]["implied_share_price"] == close(441.5907632504752)    # industry beta, stable stage
    assert valued["base_wacc"] == close(valued["dcf"]["wacc"])                 # no WACC typed in, so the two agree
    assert valued["multiples"]["median_price"] == close(390.5925)
    assert valued["overview"]["ttm_period_end"] is None                        # no last twelve months given
    assert valued["overview"]["ev_sales"] == close(engine.company_overview(company)["ev_sales"])


def test_value_company_follows_the_sliders_and_a_typed_in_wacc():
    company = engine.apply_beta_choice(data.snapshot_source("ADBE"), True)
    moved = engine.value_company(company, growth_shift=0.01, margin_shift=0.01, wacc_override=0.09)
    assert moved["dcf"]["wacc"] == close(0.09)
    assert moved["base_wacc"] == close(0.1092663186975655)          # the heatmap stays centred on the model's WACC
    assert moved["dcf"]["implied_share_price"] > 305.60


def test_a_company_whose_dcf_cannot_be_built_still_gets_its_overview():
    loss = dict(data.snapshot_source("ADBE"), ticker="LOSS", ebit=-900.0, income_before_tax=-1000.0, income_tax=50.0,
                net_income=-1050.0)
    valued = engine.value_company(loss)
    assert isinstance(valued["dcf_error"], ValueError)
    assert valued["dcf"] is None and valued["multiples"] is None and valued["base_wacc"] is None
    assert valued["overview"]["ev_sales"] is not None


def test_the_overview_moves_onto_the_last_twelve_months_with_the_adjustment():
    company = data.snapshot_source("ADBE")
    ttm = {"debt": 6000.0, "cash_and_investments": 7000.0, "revenue": 24000.0, "operating_income": 9000.0,
           "depreciation_and_amortisation": 800.0, "net_income": 7000.0, "period_end": "2026-08-31"}
    overview = engine.overview_numbers(company, ttm=ttm, adjustment=-500.0)
    assert overview["ttm_period_end"] == "2026-08-31"
    assert overview["operating_margin"] == close(8500.0 / 24000.0)      # 9,000 minus the 500 adjustment, over revenue


def test_an_estimated_cost_of_debt_never_falls_below_the_floor():
    company = {"risk_free_rate": 0.0529, "interest_expense": 30.2, "debt": 8665.8}         # Aker BP, FY2025
    assert engine.cost_of_debt(company) == close(0.0569)
    assert engine.cost_of_debt(dict(company, interest_expense=700.0)) == close(700 / 8665.8)   # above it: kept
    assert engine.cost_of_debt(dict(company, risk_free_rate=0.045)) == close(0.049)       # follows today's rate


def test_adobes_cost_of_debt_from_its_10k_is_not_floored():
    # 4.16% from the debt notes is below the 5.69% floor, but it is a real rate, not an estimate: $305.60 must stay.
    company = data.snapshot_source("ADBE")
    assert engine.cost_of_debt(company) == company["pre_tax_cost_of_debt"] < 0.0569


def test_a_companys_own_beta_is_kept_inside_the_industry_range_but_adobes_and_industry_betas_are_not():
    other = {"ticker": "EQNR.OL", "beta": -0.597}
    assert engine.model_beta(other, 0.78) == assumptions.BETA_FLOOR
    assert engine.model_beta(dict(other, beta=2.318), 0.2) == assumptions.BETA_CEILING
    assert engine.model_beta(dict(other, beta=1.2), 0.2) == close(1.1333333333333333)
    adobe_company, *_ = adobe(use_yahoo_beta=True)
    assert engine.model_beta(adobe_company, 0.18) == adobe_company["beta"]                 # the Excel model's own


def aker_bp_like():
    """Aker BP's FY2025 tax, interest and debt (Yahoo, $ millions), with Equinor's beta, so every limit is hit."""
    return {"ticker": "AKRBP.OL", "country": "Norway", "industry": "Oil & Gas E&P", "income_tax": 4474.8,
            "income_before_tax": 4607.1, "interest_expense": 30.2, "debt": 8665.8, "risk_free_rate": 0.0529,
            "beta": -0.597}


def test_every_input_that_hit_a_limit_is_listed_with_the_figure_from_the_data_and_the_one_used():
    tax, debt, beta = engine.limited_inputs(aker_bp_like())
    assert tax == {"input": "tax_rate", "reported": close(4474.8 / 4607.1), "used": 0.78, "limit": "petroleum"}
    assert debt == {"input": "cost_of_debt", "reported": close(30.2 / 8665.8), "used": close(0.0569), "limit": "aaa_floor"}
    assert beta["limit"] == "beta_floor" and beta["used"] == 0.24 and beta["adjusted"] == close(-0.0646666666666667)


def test_a_us_company_over_the_oecd_ceiling_and_a_high_beta_say_which_limit():
    intel_like = dict(aker_bp_like(), country="United States", industry="Semiconductors", income_tax=1531.0,
                      income_before_tax=1557.0, interest_expense=1000.0, beta=2.318)
    tax, beta = engine.limited_inputs(intel_like)
    assert tax["limit"] == "oecd" and tax["used"] == 0.3613
    assert beta["limit"] == "beta_ceiling" and beta["used"] == 1.69


def test_nothing_is_listed_for_adobe_or_for_inputs_inside_the_limits():
    company, *_ = adobe(use_yahoo_beta=True)
    assert engine.limited_inputs(company) == []
    ordinary = dict(aker_bp_like(), income_tax=1200.0, interest_expense=700.0, beta=1.0)
    assert engine.limited_inputs(ordinary) == []


def test_an_industry_beta_is_never_listed_as_limited():
    with_industry_beta = dict(aker_bp_like(), industry_unlevered_beta=1.2)
    assert [item["input"] for item in engine.limited_inputs(with_industry_beta)] == ["tax_rate", "cost_of_debt"]


def test_the_checks_carry_the_backstop_and_adobe_passes_it():
    company, dcf_inputs, dcf, multiples = adobe(use_yahoo_beta=True)
    checks, _ = engine.run_checks(company, dcf, dcf_inputs, multiples, assumptions.STABLE_GROWTH_RATE)
    backstop = checks["cannot_value"]
    assert backstop["reason"] is None                                  # $436.42 against $251.47
    assert backstop["times_market"] == close(436.4197375317413 / company["share_price"])   # checks C55
    assert backstop["limit"] == assumptions.CANNOT_VALUE_PRICE_MULTIPLE


def test_the_backstop_rejects_a_price_far_above_the_market_and_has_nothing_to_say_without_a_dcf():
    company = {"share_price": 20.0}
    assert engine.backstop(company, None) is None
    assert engine.backstop(company, {"implied_share_price": 272.22})["reason"] == "too_high"     # 13.6 times
    assert engine.backstop(company, {"implied_share_price": -15.25})["reason"] == "below_zero"
    assert engine.backstop(company, {"implied_share_price": 25.0})["reason"] is None


# ---------------------------------------------------------------------------
# The nightly screen (screener step 4). Made-up prices; Adobe's statements are its 10-K figures (f-score sheet).
# ---------------------------------------------------------------------------

ADOBE_STOCK = {"ticker": "ADBE", "name": "Adobe Inc.", "market": "US", "exchange": "NMS", "sector": "Technology",
               "currency": "USD", "price": 214.91, "high_52_weeks": 362.71, "market_cap_usd_millions": 83643}
ADOBE_FIGURES = {
    "year_end": "2025-11-30",
    "year": {"net_income": 7130, "total_assets": 29496, "cash_from_operations": 10031, "long_term_debt": 6210,
             "current_assets": 10163, "current_liabilities": 10200, "shares_outstanding": 413, "revenue": 23769,
             "gross_profit": 21218, "operating_income": 8706, "capex": 179, "depreciation_and_amortisation": 818,
             "debt": 6210, "cash": 6595},
    "last_year": {"net_income": 5560, "total_assets": 30230, "cash_from_operations": 8056, "long_term_debt": 4129,
                  "current_assets": 11232, "current_liabilities": 10521, "shares_outstanding": 441, "revenue": 21505,
                  "gross_profit": 19147, "operating_income": 7741},
    "assets_two_years_ago": 29779,
}


def flat_then(last, days=64, start=100.0):
    """Made-up closes: flat at start, then one last close, so the 3-month and 1-month returns are both last/start - 1."""
    return [start] * (days - 1) + [last]


def test_adobe_passes_the_screen_with_its_f_score():
    closes = {"ADBE": flat_then(92.0), "XLK": flat_then(106.0)}      # down 8% while its fund rose 6%
    row = engine.screen_stock(ADOBE_STOCK, closes, lambda ticker: ADOBE_FIGURES, nok_per_usd=9.8886)
    assert row["benchmark"] == "XLK"
    assert row["below_high"] == pytest.approx(214.91 / 362.71 - 1)
    assert row["gap_3m"] == pytest.approx(-0.14)
    assert row["gap_1m"] == pytest.approx(-0.14)
    assert row["price_usd"] == 214.91
    assert row["quality"] == "passed"
    assert row["f_score"] == 7                                        # f-score F25
    assert row["year_end"] == "2025-11-30"


def test_a_stock_near_its_high_and_level_with_its_sector_is_left_out():
    stock = dict(ADOBE_STOCK, price=350.0)                           # 3.5% below the high
    closes = {"ADBE": flat_then(100.0), "XLK": flat_then(100.0)}
    assert engine.screen_stock(stock, closes, lambda ticker: ADOBE_FIGURES, 9.8886) is None


def test_oslo_stock_is_compared_with_obx_and_shown_in_dollars():
    equinor = {"ticker": "EQNR.OL", "name": "Equinor ASA", "market": "Oslo", "exchange": "OSL", "sector": "Energy",
               "currency": "NOK", "price": 300.0, "high_52_weeks": 454.6, "market_cap_usd_millions": 70000}
    row = engine.screen_stock(equinor, {}, lambda ticker: ADOBE_FIGURES, nok_per_usd=9.8886)
    assert row["benchmark"] == "OBX.OL"
    assert row["price_usd"] == pytest.approx(300.0 / 9.8886)
    assert row["return_3m"] is None and row["gap_3m"] is None        # no prices: passes on the fall from its high alone


def test_banks_skip_the_statements_and_broken_statements_are_data_missing():
    bank = dict(ADOBE_STOCK, ticker="JPM", sector="Financial Services")

    def must_not_be_called(ticker):
        raise AssertionError("a bank's statements should not be fetched")

    assert engine.screen_stock(bank, {}, must_not_be_called, 9.8886)["quality"] == "not tested"

    def broken(ticker):
        raise KeyError("Yahoo sent nothing")

    row = engine.screen_stock(ADOBE_STOCK, {}, broken, 9.8886)
    assert row["quality"] == "data missing"
    assert row["f_score"] is None


def test_screen_market_keeps_only_the_stocks_that_pass_the_price_test():
    near_high = dict(ADOBE_STOCK, ticker="NEAR", price=350.0)
    rows = engine.screen_market([ADOBE_STOCK, near_high], {}, lambda ticker: ADOBE_FIGURES, 9.8886)
    assert [row["ticker"] for row in rows] == ["ADBE"]


# ---------------------------------------------------------------------------
# Scoring the picks (screener step 8). Made-up dated closes with answers worked out by hand.
# ---------------------------------------------------------------------------

def trading_days(start, count):
    """Made-up trading dates: count weekdays from start ("2026-12-04"), as text."""
    import datetime

    day, days = datetime.date.fromisoformat(start), []
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day.isoformat())
        day += datetime.timedelta(days=1)
    return days


def dated(days, closes):
    return list(zip(days, closes))


def test_score_picks_one_hit_one_miss_and_a_delisted_pick():
    days = trading_days("2026-12-04", 22)                        # the pick day plus 21 trading days
    picks = [
        {"ticker": "WIN", "benchmark": "XLK", "price_date": days[0], "pick_date": days[0], "news_class": "NOISE"},
        {"ticker": "LOSE", "benchmark": "XLK", "price_date": days[0], "pick_date": days[0], "news_class": "MIXED"},
        {"ticker": "GONE", "benchmark": "XLK", "price_date": days[0], "pick_date": days[0], "news_class": "MIXED"},
    ]
    closes = {
        "XLK": dated(days, [100.0] * 21 + [108.0]),             # the fund: +8%
        "WIN": dated(days, [50.0] * 21 + [55.0]),               # +10%: beats it by 2 points
        "LOSE": dated(days, [100.0] * 21 + [105.0]),            # +5%: trails by 3 points (the plan's example)
        "GONE": dated(days[:3], [20.0, 18.0, 10.0]),            # stopped trading after 3 days at -50%
    }
    scored = engine.score_picks(picks, closes)
    by_ticker = {pick["ticker"]: pick for pick in scored["picks"]}
    assert by_ticker["WIN"]["excess"]["1 month"] == pytest.approx(0.02)
    assert by_ticker["LOSE"]["excess"]["1 month"] == pytest.approx(-0.03)
    assert by_ticker["GONE"]["stopped_trading"] is True
    assert by_ticker["GONE"]["excess"]["1 month"] == pytest.approx(-0.58)          # kept at its last price
    assert by_ticker["WIN"]["excess"]["3 months"] is None                          # too soon
    assert by_ticker["WIN"]["trading_days_so_far"] == 21
    assert scored["hit_rate"]["1 month"] == {
        "hits": 1, "count": 3, "rate": pytest.approx(1 / 3), "average_excess": pytest.approx((0.02 - 0.03 - 0.58) / 3),
    }
    assert scored["hit_rate"]["3 months"]["count"] == 0


def test_score_picks_starts_on_the_price_date_and_shows_so_far():
    days = trading_days("2026-11-27", 6)
    pick = {"ticker": "AKRBP.OL", "benchmark": "OBX.OL", "price_date": days[0], "pick_date": "2026-12-07",
            "news_class": "MIXED"}
    closes = {   # Yahoo's closes, 27 Nov to 4 Dec 2026, in kroner
        "AKRBP.OL": dated(days, [310.5, 315.2, 320.0, 324.2, 321.3, 316.6]),
        "OBX.OL": dated(days, [1987.21, 1996.02, 2018.90, 2050.67, 2037.98, 2039.98]),
    }
    scored = engine.score_picks([pick], closes)["picks"][0]
    assert scored["trading_days_so_far"] == 5
    assert scored["stopped_trading"] is False
    assert scored["excess_so_far"] == pytest.approx(316.6 / 310.5 - 2039.98 / 1987.21)    # about -0.7 points
    assert scored["excess"]["1 month"] is None


def test_a_share_counts_as_stopped_only_after_more_than_seven_days():
    fund = [("2026-12-14", 1.0)]
    assert engine.has_stopped_trading([("2026-12-07", 1.0)], fund) is False      # exactly 7 days
    assert engine.has_stopped_trading([("2026-12-04", 1.0)], fund) is True
    assert engine.has_stopped_trading([], fund) is False


# ---------------------------------------------------------------------------
# Fresh prices: the 9 Dec 2026 run published 8 Dec's return gaps (lessons.md, 10 Dec 2026)
# ---------------------------------------------------------------------------

# Adobe's and XLK's dividend-adjusted closes from 6 Nov to 9 Dec 2026 (Yahoo Finance, fetched 10 Dec 2026), 23 trading
# days, so both a 21-day return ending 8 Dec and one ending 9 Dec can be worked out.
ADBE_CLOSES = [239.30, 237.32, 236.70, 237.60, 238.54, 243.08, 246.00, 235.55, 226.20, 221.68, 217.71, 223.98,
               232.08, 232.83, 234.79, 226.43, 223.14, 222.81, 217.81, 218.60, 214.91, 220.58, 208.10]
XLK_CLOSES = [164.74, 170.88, 168.91, 174.36, 173.77, 170.28, 164.76, 163.26, 163.81, 160.69, 149.01, 162.38,
              157.09, 155.79, 160.15, 161.85, 165.54, 164.07, 167.09, 160.81, 157.23, 159.55, 160.87]


def screen_universe_on(day):
    """A small US and Oslo list whose live quotes are all from `day`."""
    return [{"ticker": "ADBE", "market": "US", "quote_date": day}, {"ticker": "BKNG", "market": "US", "quote_date": day},
            {"ticker": "EQNR.OL", "market": "Oslo", "quote_date": day}]


def all_closes_through(day):
    """Every fund's and stock's last close on `day`."""
    tickers = list(assumptions.SCREEN_SECTOR_FUNDS.values()) + [assumptions.SCREEN_OSLO_BENCHMARK, "ADBE", "BKNG", "EQNR.OL"]
    return dict.fromkeys(tickers, day)


def test_a_one_day_old_history_changes_adobes_return_gap():
    # Why this matters: the 9 Dec file showed Adobe 4.7 points behind tech over a month; it was really 6.5 behind.
    month = assumptions.SCREEN_TIMING_TRADING_DAYS
    stale = valuation.period_return(ADBE_CLOSES[:-1], month) - valuation.period_return(XLK_CLOSES[:-1], month)
    fresh = valuation.period_return(ADBE_CLOSES, month) - valuation.period_return(XLK_CLOSES, month)
    assert stale == pytest.approx(-0.046724, abs=1e-6)          # what the 9 Dec 2026 file says (and the 8 Dec one)
    assert fresh == pytest.approx(-0.064546, abs=1e-6)          # what the 10 Dec morning report worked out by hand


def test_history_ending_the_day_before_the_quotes_is_caught():
    # The 9 Dec 2026 run: live quotes from 9 Dec, every close ending 8 Dec.
    stale = engine.stale_prices(screen_universe_on("2026-12-09"), all_closes_through("2026-12-08"))
    assert set(stale["funds"]) == set(assumptions.SCREEN_SECTOR_FUNDS.values()) | {assumptions.SCREEN_OSLO_BENCHMARK}
    assert stale["stocks"] == ["ADBE", "BKNG", "EQNR.OL"]
    assert engine.prices_are_fresh(stale) is False


def test_history_that_reaches_the_quote_day_is_fresh():
    stale = engine.stale_prices(screen_universe_on("2026-12-09"), all_closes_through("2026-12-09"))
    assert stale == {"funds": [], "stocks": []}
    assert engine.prices_are_fresh(stale) is True


def test_lagging_stocks_never_stop_the_job_but_one_stale_fund_does():
    # The runs of 11 and 12 Dec 2026: 42 of about 1,982 stocks behind, every fund on time, and the old 2% limit stopped
    # both runs. Now only a fund behind stops the job; lagging stocks are blanked and the rest saved.
    universe = [{"ticker": f"S{i}", "market": "US", "quote_date": "2026-12-11"} for i in range(1982)]
    last = all_closes_through("2026-12-11") | {f"S{i}": "2026-12-11" for i in range(1982)}
    last |= {f"S{i}": "2026-12-10" for i in range(42)}
    stale = engine.stale_prices(universe, last)
    assert stale["funds"] == [] and len(stale["stocks"]) == 42
    assert engine.prices_are_fresh(stale) is True                   # save the other 1,940
    stale = engine.stale_prices(universe, last | {"XLK": "2026-12-10"})
    assert engine.prices_are_fresh(stale) is False                  # every tech gap would be off


def test_the_nightly_job_waits_for_fresh_prices_and_stops_if_they_never_come(monkeypatch):
    import run_screen

    universe = screen_universe_on("2026-12-09")
    tickers = list(all_closes_through("2026-12-09"))
    waits = []
    monkeypatch.setattr(run_screen.time, "sleep", waits.append)
    replies = iter([all_closes_through("2026-12-08"), all_closes_through("2026-12-09")])
    monkeypatch.setattr(run_screen, "fetch_closes", lambda tickers: ({}, next(replies)))
    closes, last_dates, stale = run_screen.fresh_closes(universe, tickers)
    assert waits == [assumptions.SCREEN_FRESH_PRICE_WAIT_SECONDS]   # behind once, waited, then fresh
    assert last_dates["XLK"] == "2026-12-09"

    waits.clear()
    monkeypatch.setattr(run_screen, "fetch_closes", lambda tickers: ({}, all_closes_through("2026-12-08")))
    with pytest.raises(SystemExit):
        run_screen.fresh_closes(universe, tickers)                  # never fresh: stop, save nothing
    assert len(waits) == assumptions.SCREEN_FRESH_PRICE_TRIES - 1


def test_the_nightly_job_saves_with_lagging_stocks_blanked(monkeypatch, tmp_path):
    import run_screen

    universe = [{"ticker": "ADBE", "market": "US", "quote_date": "2026-12-11", "sector": "Technology", "price": 208.10,
                 "high_52_weeks": 400.0, "currency": "USD"},
                {"ticker": "BKNG", "market": "US", "quote_date": "2026-12-11", "sector": "Technology", "price": 155.42,
                 "high_52_weeks": 400.0, "currency": "USD"}]
    last = all_closes_through("2026-12-11") | {"ADBE": "2026-12-11", "BKNG": "2026-12-10"}
    closes = {ticker: XLK_CLOSES for ticker in last} | {"ADBE": ADBE_CLOSES, "BKNG": ADBE_CLOSES}
    monkeypatch.setattr(run_screen, "fetch_closes", lambda tickers: (dict(closes), last))
    monkeypatch.setattr(run_screen.time, "sleep", lambda seconds: pytest.fail("no wait when only a stock lags"))
    monkeypatch.setattr(run_screen.data, "fetch_norges_bank_usd_nok", lambda: {"nok_per_usd": 9.84, "date": "2026-12-11"})
    monkeypatch.setattr(run_screen.data, "screen_universe", lambda *args: universe)
    monkeypatch.setattr(run_screen.data, "screen_statements", lambda ticker: (_ for _ in ()).throw(RuntimeError()))
    monkeypatch.setattr(run_screen, "score_picks", lambda: {"picks": [], "hit_rate": {}})
    summary = run_screen.run(str(tmp_path))
    assert summary["stale_price_tickers"] == ["BKNG"] and summary["stocks_with_stale_prices"] == 1
    rows = (tmp_path / "results.csv").read_text().splitlines()
    adbe = next(row for row in rows if row.startswith("ADBE,"))
    bkng = next(row for row in rows if row.startswith("BKNG,"))
    assert "-0.123" in adbe                                          # Adobe's fresh 1-month return is there
    header = rows[0].split(",")
    assert bkng.split(",")[header.index("return_1m")] == ""          # BKNG's is blank, not yesterday's
