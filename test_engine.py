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
