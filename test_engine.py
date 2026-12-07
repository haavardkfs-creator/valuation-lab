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


def close(expected):
    """Match a number to the workbook's value, allowing only rounding noise."""
    return pytest.approx(expected, rel=1e-9)


def adobe(use_yahoo_beta):
    """Value Adobe's snapshot at the base case (no slider moved, the model's own WACC), with either beta."""
    company = engine.apply_beta_choice(data.snapshot_source("ADBE"), use_yahoo_beta)
    dcf_inputs = engine.build_dcf_inputs(company, 0.0, 0.0)
    dcf, multiples = engine.run_valuation(company, dcf_inputs, assumptions.TERMINAL_GROWTH_RATE)
    return company, dcf_inputs, dcf, multiples


def test_adobe_with_the_industry_beta_is_316_66():
    company, dcf_inputs, dcf, _ = adobe(use_yahoo_beta=False)
    assert company["industry"] == assumptions.ADOBE_INDUSTRY
    assert dcf_inputs["beta"] == close(1.311288533832686)          # WACC sheet C34, the relevered industry beta
    assert dcf["implied_share_price"] == close(316.66477745473156)   # WACC sheet C37
    assert round(dcf["implied_share_price"], 2) == 316.66


def test_adobe_with_yahoos_beta_is_the_excel_base_case_305_60():
    _, dcf_inputs, dcf, _ = adobe(use_yahoo_beta=True)
    assert dcf_inputs["beta"] == close(1.38)                         # the observed beta typed into the WACC sheet
    assert dcf["wacc"] == close(0.1092663186975655)                  # WACC 10.93%
    assert dcf["implied_share_price"] == close(305.60201673218938)   # valuation sheet C26
    assert round(dcf["implied_share_price"], 2) == 305.60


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
    assert valued["dcf"]["implied_share_price"] == close(316.66477745473156)   # WACC sheet C37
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


def test_the_checks_carry_the_backstop_and_adobe_passes_it():
    company, dcf_inputs, dcf, multiples = adobe(use_yahoo_beta=True)
    checks, _ = engine.run_checks(company, dcf, dcf_inputs, multiples, assumptions.TERMINAL_GROWTH_RATE)
    backstop = checks["cannot_value"]
    assert backstop["reason"] is None                                  # $305.60 against $251.47
    assert backstop["times_market"] == close(305.60201673218938 / company["share_price"])
    assert backstop["limit"] == assumptions.CANNOT_VALUE_PRICE_MULTIPLE
