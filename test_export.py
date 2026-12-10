"""Tests for export.py: the "Download as Excel" workbook.

They write Adobe's snapshot (the Excel model's figures) at the base case with Yahoo's beta and a terminal value that
pays for its growth, whose price the checks sheet gives as $272.22 (cell C39), and check that the workbook holds the inputs and formulas that lead there. When
LibreOffice is installed, one test also lets it work the formulas out and checks the workbook's own price.
"""

import io
import shutil
import subprocess

import pytest
from openpyxl import load_workbook

import assumptions
import data
import engine
import export

AS_OF = "7 Dec 2026, 3:00 PM Chicago time"


def adobe_workbook():
    """Write Adobe's base case (Yahoo's beta, no slider moved) as a workbook and return the file and the page's numbers."""
    company = engine.add_return_on_capital(engine.apply_beta_choice(data.snapshot_source("ADBE"), True))
    dcf_inputs = engine.build_dcf_inputs(company, 0.0, 0.0)
    dcf, _ = engine.run_valuation(company, dcf_inputs, assumptions.STABLE_GROWTH_RATE)
    labels = [f"Year {n}" for n in range(1, len(dcf_inputs["growth_rates"]) + 1)]
    content = export.valuation_workbook(company, dcf_inputs, dcf, assumptions.STABLE_GROWTH_RATE, labels, AS_OF)
    return content, company, dcf_inputs, dcf


def test_the_workbook_opens_and_names_the_company_time_and_disclaimer():
    content, company, _, _ = adobe_workbook()
    sheet = load_workbook(io.BytesIO(content))["DCF"]
    assert company["ticker"] in sheet["A1"].value
    assert AS_OF in sheet["A2"].value
    assert export.DISCLAIMER in sheet["A2"].value


def test_the_inputs_are_the_ones_the_page_used_in_blue():
    content, _, dcf_inputs, dcf = adobe_workbook()
    sheet = load_workbook(io.BytesIO(content))["DCF"]
    rows = export.INPUT_ROWS
    assert sheet.cell(rows["base_revenue"], 2).value == pytest.approx(dcf_inputs["base_revenue"])
    assert sheet.cell(rows["wacc"], 2).value == pytest.approx(dcf["wacc"])
    assert sheet.cell(rows["terminal_growth_rate"], 2).value == pytest.approx(assumptions.STABLE_GROWTH_RATE)
    assert sheet.cell(rows["shares"], 2).value == pytest.approx(dcf_inputs["shares"])
    assert sheet.cell(rows["wacc"], 2).font.color.rgb.endswith("0000FF")
    for row, _, key in export.YEARLY_INPUTS:
        assert [sheet.cell(row, 2 + n).value for n in range(len(dcf_inputs[key]))] == pytest.approx(dcf_inputs[key])


def test_the_price_is_a_formula_that_divides_equity_value_by_shares():
    content, _, _, _ = adobe_workbook()
    sheet = load_workbook(io.BytesIO(content))["DCF"]
    formula = sheet.cell(export.price_row(), 2).value
    assert formula.startswith("=")
    assert f"$B${export.INPUT_ROWS['shares']}" in formula


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed")
def test_libreoffice_works_the_formulas_out_to_the_pages_436_42(tmp_path):
    content, _, _, dcf = adobe_workbook()
    source = tmp_path / "in" / "adobe.xlsx"
    source.parent.mkdir()
    source.write_bytes(content)
    out = tmp_path / "out"
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
        check=True, capture_output=True, timeout=120,
    )
    sheet = load_workbook(out / "adobe.xlsx", data_only=True)["DCF"]
    price = sheet.cell(export.price_row(), 2).value
    assert price == pytest.approx(dcf["implied_share_price"], rel=1e-9)
    assert round(price, 2) == 436.42                                     # checks C55


def test_screen_results_csv_has_the_columns_and_blank_gaps():
    row = {"ticker": "ADBE", "name": "Adobe Inc.", "price": 214.91, "quality": "passed", "f_score": 7,
           "gap_3m": None, "debt_manageable": True}
    lines = export.screen_results_csv([row]).splitlines()
    assert lines[0].split(",") == export.SCREEN_COLUMNS
    values = dict(zip(export.SCREEN_COLUMNS, lines[1].split(",")))
    assert values["ticker"] == "ADBE" and values["price"] == "214.91" and values["f_score"] == "7"
    assert values["gap_3m"] == "" and values["exchange"] == ""          # missing numbers are left blank
    assert values["debt_manageable"] == "True"


def test_the_terminal_value_reinvests_at_the_return_on_new_money_in_blue():
    content, _, _, dcf = adobe_workbook()
    sheet = load_workbook(io.BytesIO(content))["DCF"]
    start = export.RESULTS_START
    assert sheet.cell(start, 2).value == pytest.approx(0.2932)                   # checks C32
    assert sheet.cell(start, 2).font.color.rgb.endswith("0000FF")
    assert sheet.cell(start + 1, 2).value == f"=$B${export.INPUT_ROWS['terminal_growth_rate']}/B{start}"   # checks C33
    assert sheet.cell(start + 2, 2).value == pytest.approx(0.0934538071363916)   # checks C46, the stable WACC
    assert sheet.cell(start + 2, 2).font.color.rgb.endswith("0000FF")
    terminal = sheet.cell(start + 4, 2).value
    assert f"{export.NOPAT}*" in terminal and f"(B{start + 2}-" in terminal     # NOPAT, over stable WACC minus growth
