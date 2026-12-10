"""Download as Excel: writes the valuation on the page as a workbook with live formulas.

The workbook is a small DCF model of its own: the inputs the page used (after the sliders) in blue cells, and every
other number as an Excel formula that works from them, in the same order as valuation.py (revenue, EBIT, NOPAT, free
cash flow, discount factors, terminal value, enterprise value, equity value, price). A last row puts the page's own
price next to the workbook's, so a reader can see the two agree. Change an input in Excel and the price follows.

This file only writes a file: it computes nothing that the page shows (guard rail 5), and it imports no Streamlit, so it
can be tested on its own. docs/decisions.md (7 Dec 2026) explains the new file and the openpyxl library it needs.
"""

import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# The look of the sheet: blue text for inputs, as banks' models mark them, black for formulas.
INPUT_FONT = Font(color="0000FF")
TITLE_FONT = Font(bold=True, size=14)
BOLD = Font(bold=True)
HEADER_FILL = PatternFill("solid", fgColor="F3EDE2")      # the site's cream, behind the year labels
MONEY = "#,##0"                     # $ millions, no decimals
PRICE = "$#,##0.00"
PERCENT = "0.00%"
FACTOR = "0.0000"

DISCLAIMER = "Valuation Lab is a learning project, not investment advice."

# Where the inputs sit (column B), so the formulas below can point at them.
INPUT_ROWS = {
    "base_revenue": 5,
    "tax_rate": 6,
    "wacc": 7,
    "terminal_growth_rate": 8,
    "debt": 9,
    "cash_and_investments": 10,
    "shares": 11,
    "share_price": 12,
}
INPUT_LABELS = {
    "base_revenue": ("Revenue, last fiscal year ($m)", MONEY),
    "tax_rate": ("Tax rate", PERCENT),
    "wacc": ("WACC (discount rate)", PERCENT),
    "terminal_growth_rate": ("Terminal growth", PERCENT),
    "debt": ("Debt ($m)", MONEY),
    "cash_and_investments": ("Cash and investments ($m)", MONEY),
    "shares": ("Shares (millions)", "#,##0.0"),
    "share_price": ("Market price ($)", PRICE),
}
# The yearly rows: first the inputs for each year, then the formulas.
YEAR_ROW = 14
YEARLY_INPUTS = [   # (row, label, key in the DCF inputs)
    (15, "Revenue growth", "growth_rates"),
    (16, "Operating margin", "operating_margins"),
    (17, "D&A, % of revenue", "da_pcts"),
    (18, "Capex, % of revenue", "capex_pcts"),
    (19, "Cash from working capital, % of revenue", "wc_pcts"),
]
REVENUE, EBIT, NOPAT, DA, CAPEX, WC, FCF, YEAR_NUMBER, FACTOR_ROW, PV = range(21, 31)
RESULTS_START = 32


def valuation_workbook(company, dcf_inputs, dcf, terminal_growth_rate, year_labels, as_of):
    """Write the page's valuation of one company as an Excel workbook and return the file's bytes. `dcf_inputs` and `dcf`
    are what the engine gave the page, `year_labels` names the forecast years and `as_of` says when (Chicago time)."""
    book = Workbook()
    sheet = book.active
    sheet.title = "DCF"
    years = len(dcf_inputs["growth_rates"])
    last = get_column_letter(1 + years)                  # the column of the last forecast year (B is year 1)

    sheet["A1"] = f"{company['company_name']} ({company['ticker']}): discounted cash flow"
    sheet["A1"].font = TITLE_FONT
    sheet["A2"] = f"From Valuation Lab, {as_of}. Amounts in US dollars. {DISCLAIMER}"
    sheet["A4"] = "Inputs (blue: change them and every formula follows)"
    sheet["A4"].font = BOLD

    values = {
        "base_revenue": dcf_inputs["base_revenue"],
        "tax_rate": dcf_inputs["tax_rate"],
        "wacc": dcf["wacc"],
        "terminal_growth_rate": terminal_growth_rate,
        "debt": dcf_inputs["debt"],
        "cash_and_investments": dcf_inputs["cash_and_investments"],
        "shares": dcf_inputs["shares"],
        "share_price": dcf_inputs["share_price"],
    }
    for key, row in INPUT_ROWS.items():
        label, number_format = INPUT_LABELS[key]
        sheet.cell(row, 1, label)
        cell = sheet.cell(row, 2, values[key])
        cell.font, cell.number_format = INPUT_FONT, number_format

    def ref(key):
        return f"$B${INPUT_ROWS[key]}"

    sheet.cell(YEAR_ROW - 1, 1, "Forecast").font = BOLD
    for column, label in enumerate(year_labels, start=2):
        cell = sheet.cell(YEAR_ROW, column, label)
        cell.font, cell.fill = BOLD, HEADER_FILL
    for row, label, key in YEARLY_INPUTS:
        sheet.cell(row, 1, label)
        for column, rate in enumerate(dcf_inputs[key], start=2):
            cell = sheet.cell(row, column, rate)
            cell.font, cell.number_format = INPUT_FONT, PERCENT

    labels = {
        REVENUE: "Revenue ($m)", EBIT: "Operating income, EBIT ($m)", NOPAT: "NOPAT, EBIT after tax ($m)",
        DA: "D&A ($m)", CAPEX: "Capex ($m)", WC: "Cash from working capital ($m)", FCF: "Free cash flow ($m)",
        YEAR_NUMBER: "Year number", FACTOR_ROW: "Discount factor", PV: "Present value of free cash flow ($m)",
    }
    for row, label in labels.items():
        sheet.cell(row, 1, label)
    for column in range(2, 2 + years):
        c = get_column_letter(column)
        before = f"{get_column_letter(column - 1)}{REVENUE}" if column > 2 else ref("base_revenue")
        formulas = {
            REVENUE: (f"={before}*(1+{c}15)", MONEY),
            EBIT: (f"={c}{REVENUE}*{c}16", MONEY),
            NOPAT: (f"={c}{EBIT}*(1-{ref('tax_rate')})", MONEY),
            DA: (f"={c}{REVENUE}*{c}17", MONEY),
            CAPEX: (f"={c}{REVENUE}*{c}18", MONEY),
            WC: (f"={c}{REVENUE}*{c}19", MONEY),
            FCF: (f"={c}{NOPAT}+{c}{DA}-{c}{CAPEX}+{c}{WC}", MONEY),
            YEAR_NUMBER: (column - 1, "0"),
            FACTOR_ROW: (f"=1/(1+{ref('wacc')})^{c}{YEAR_NUMBER}", FACTOR),
            PV: (f"={c}{FCF}*{c}{FACTOR_ROW}", MONEY),
        }
        for row, (formula, number_format) in formulas.items():
            cell = sheet.cell(row, column, formula)
            cell.number_format = number_format
    sheet.cell(FCF, 1).font = BOLD

    sheet.cell(RESULTS_START - 1, 1, "Value").font = BOLD
    r = RESULTS_START
    growth, wacc_ref = ref("terminal_growth_rate"), ref("wacc")
    terminal_formula = f"={last}{FCF}*(1+{growth})/({wacc_ref}-{growth})"
    if dcf.get("return_on_new_capital") is not None:
        # The terminal value pays for its growth: it reinvests growth / return on new money of next year's NOPAT.
        sheet.cell(r, 1, "Return on new money after the forecast (industry's, never below WACC)")
        cell = sheet.cell(r, 2, dcf["return_on_new_capital"])
        cell.font, cell.number_format = INPUT_FONT, PERCENT
        sheet.cell(r + 1, 1, "Share of profit put back to grow, after the forecast")
        sheet.cell(r + 1, 2, f"={growth}/B{r}").number_format = PERCENT
        terminal_formula = f"={last}{NOPAT}*(1+{growth})*(1-B{r + 1})/({wacc_ref}-{growth})"
        if dcf.get("terminal_wacc") is not None:
            # The stable stage (fix B): the years after the forecast have their own WACC, with a beta of 1. The terminal
            # value uses it; the discount factor that brings it back to today stays the forecast years' WACC.
            sheet.cell(r + 2, 1, "WACC after the forecast (stable stage, beta 1)")
            cell = sheet.cell(r + 2, 2, dcf["terminal_wacc"])
            cell.font, cell.number_format = INPUT_FONT, PERCENT
            terminal_formula = f"={last}{NOPAT}*(1+{growth})*(1-B{r + 1})/(B{r + 2}-{growth})"
            r += 1
        r += 2
    results = [
        ("Present value of the forecast years ($m)", f"=SUM(B{PV}:{last}{PV})", MONEY),
        ("Terminal value, at the end of the last year ($m)", terminal_formula, MONEY),
        ("Present value of the terminal value ($m)", f"=B{r + 1}*{last}{FACTOR_ROW}", MONEY),
        ("Enterprise value ($m)", f"=B{r}+B{r + 2}", MONEY),
        ("Net debt ($m; negative is net cash)", f"={ref('debt')}-{ref('cash_and_investments')}", MONEY),
        ("Equity value ($m)", f"=B{r + 3}-B{r + 4}", MONEY),
        ("Implied price per share ($)", f"=B{r + 5}/{ref('shares')}", PRICE),
        ("Upside / downside against the market price", f"=B{r + 6}/{ref('share_price')}-1", PERCENT),
        ("The page's DCF value per share ($)", dcf["implied_share_price"], PRICE),
        ("Difference, workbook minus page ($)", f"=B{r + 6}-B{r + 8}", PRICE),
    ]
    for offset, (label, formula, number_format) in enumerate(results):
        sheet.cell(r + offset, 1, label)
        cell = sheet.cell(r + offset, 2, formula)
        cell.number_format = number_format
    sheet.cell(r + 6, 1).font = sheet.cell(r + 6, 2).font = BOLD

    sheet.column_dimensions["A"].width = 46
    for column in range(2, 2 + years):
        sheet.column_dimensions[get_column_letter(column)].width = 13
    sheet.freeze_panes = "B15"
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def price_row(pays_for_growth=True, stable_stage=True):
    """The row of the workbook's implied price per share, for the tests and for anyone checking the file. A terminal
    value that pays for its growth (the page's way) adds two rows above the results, and the stable stage's WACC one more."""
    return RESULTS_START + 6 + (2 if pays_for_growth else 0) + (1 if pays_for_growth and stable_stage else 0)


# ---------------------------------------------------------------------------
# The nightly screen's results file (screener step 4)
# ---------------------------------------------------------------------------

# The columns of results.csv, in order. Prices are in the currency the stock trades in, with price_usd beside them;
# returns, gaps and the fall from the high are fractions (-0.20 is 20% down).
SCREEN_COLUMNS = [
    "ticker", "name", "market", "exchange", "sector", "currency", "price", "price_usd", "high_52_weeks",
    "market_cap_usd_millions", "below_high", "benchmark", "return_3m", "benchmark_return_3m", "gap_3m",
    "return_1m", "benchmark_return_1m", "gap_1m", "quality", "f_score", "free_cash_flow_positive",
    "operating_profit_positive", "debt_manageable", "revenue_holding_up", "margin_holding_up", "year_end",
]


def screen_results_csv(rows):
    """Write the screen's rows as CSV text with SCREEN_COLUMNS, one line per stock. A missing number is left blank."""
    import csv

    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=SCREEN_COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({column: "" if row.get(column) is None else row[column] for column in SCREEN_COLUMNS})
    return text.getvalue()
