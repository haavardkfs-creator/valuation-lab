"""Tests for assumptions.py.

The expected numbers below were typed in again from excel/valuation-lab.xlsx (the cell is
named in the comment), so these tests fail if assumptions.py ever drifts from the Excel
model. The last test feeds them, with the data.py snapshot, through valuation.py and expects
the Excel answer.
"""

import pytest

import assumptions as a
import data
import valuation as v


def test_growth_rates_match_projection_row_6():
    assert a.GROWTH_RATES == [0.09, 0.09, 0.08, 0.075, 0.07]            # Projection H6:L6


def test_operating_margins_match_projection_row_9():
    assert a.OPERATING_MARGINS == [0.368, 0.3695, 0.375, 0.38, 0.39]    # Projection H9:L9


def test_tax_rate_matches_projection_row_10():
    assert a.TAX_RATE == 0.18                                           # Projection H10:L10


def test_da_pcts_match_projection_row_13():
    assert a.DA_PCTS == [0.033, 0.032, 0.031, 0.03, 0.029]              # Projection H13:L13


def test_capex_pcts_match_projection_row_15():
    assert a.CAPEX_PCTS == [0.009, 0.01, 0.01, 0.011, 0.012]            # Projection H15:L15


def test_wc_pcts_match_projection_row_17():
    assert a.WC_PCTS == [0.01, 0.01, 0.01, 0.01, 0.01]                  # Projection H17:L17


def test_terminal_growth_rate_matches_valuation_c17():
    assert a.TERMINAL_GROWTH_RATE == 0.025                              # valuation C17


def test_every_forecast_list_covers_the_five_forecast_years():
    for years in (a.GROWTH_RATES, a.OPERATING_MARGINS, a.DA_PCTS, a.CAPEX_PCTS, a.WC_PCTS):
        assert len(years) == 5


def test_assumptions_and_snapshot_together_give_the_excel_price():
    company = data.get_company_data("ADBE")
    result = v.run_full_dcf(
        base_revenue=company["revenue"],
        growth_rates=a.GROWTH_RATES,
        operating_margins=a.OPERATING_MARGINS,
        tax_rate=a.TAX_RATE,
        da_pcts=a.DA_PCTS,
        capex_pcts=a.CAPEX_PCTS,
        wc_pcts=a.WC_PCTS,
        risk_free_rate=company["risk_free_rate"],
        beta=company["beta"],
        equity_risk_premium=company["equity_risk_premium"],
        pre_tax_cost_of_debt=company["pre_tax_cost_of_debt"],
        share_price=company["share_price"],
        shares=company["shares"],
        debt=company["debt"],
        cash_and_investments=company["cash_and_investments"],
        terminal_growth_rate=a.TERMINAL_GROWTH_RATE,
    )
    assert result["implied_share_price"] == pytest.approx(305.60, abs=0.005)   # valuation sheet


# ---------------------------------------------------------------------------
# Slider ranges (Phase 5). Not Excel cells; they check the ranges are sensible.
# ---------------------------------------------------------------------------

def test_every_slider_contains_its_base_case_starting_point():
    assert a.GROWTH_SHIFT_MIN <= 0 <= a.GROWTH_SHIFT_MAX          # shift of 0 = base case
    assert a.MARGIN_SHIFT_MIN <= 0 <= a.MARGIN_SHIFT_MAX
    assert a.TERMINAL_GROWTH_MIN <= a.TERMINAL_GROWTH_RATE <= a.TERMINAL_GROWTH_MAX


def test_every_slider_has_a_positive_step_smaller_than_its_range():
    for low, high, step in (
        (a.GROWTH_SHIFT_MIN, a.GROWTH_SHIFT_MAX, a.GROWTH_SHIFT_STEP),
        (a.MARGIN_SHIFT_MIN, a.MARGIN_SHIFT_MAX, a.MARGIN_SHIFT_STEP),
        (a.TERMINAL_GROWTH_MIN, a.TERMINAL_GROWTH_MAX, a.TERMINAL_GROWTH_STEP),
    ):
        assert 0 < step < high - low


def test_terminal_growth_slider_stays_well_below_the_stable_wacc():
    stable_wacc_excel = 0.0934538071363916   # checks C46: Adobe's WACC after the forecast, beta 1
    assert a.TERMINAL_GROWTH_MAX < stable_wacc_excel - 0.03
    assert a.TERMINAL_GROWTH_MIN <= a.STABLE_GROWTH_RATE <= a.TERMINAL_GROWTH_MAX


def test_stable_growth_is_the_risk_free_rate():
    assert a.STABLE_GROWTH_RATE == data.RISK_FREE_RATE                 # checks C47 = WACC C8


def test_the_most_extreme_sliders_still_give_a_price():
    company = data.get_company_data("ADBE")
    for growth_shift in (a.GROWTH_SHIFT_MIN, a.GROWTH_SHIFT_MAX):
        for margin_shift in (a.MARGIN_SHIFT_MIN, a.MARGIN_SHIFT_MAX):
            for terminal_growth in (a.TERMINAL_GROWTH_MIN, a.TERMINAL_GROWTH_MAX):
                result = v.run_full_dcf(
                    base_revenue=company["revenue"],
                    growth_rates=v.shift_rates(a.GROWTH_RATES, growth_shift),
                    operating_margins=v.shift_rates(a.OPERATING_MARGINS, margin_shift),
                    tax_rate=a.TAX_RATE,
                    da_pcts=a.DA_PCTS,
                    capex_pcts=a.CAPEX_PCTS,
                    wc_pcts=a.WC_PCTS,
                    risk_free_rate=company["risk_free_rate"],
                    beta=company["beta"],
                    equity_risk_premium=company["equity_risk_premium"],
                    pre_tax_cost_of_debt=company["pre_tax_cost_of_debt"],
                    share_price=company["share_price"],
                    shares=company["shares"],
                    debt=company["debt"],
                    cash_and_investments=company["cash_and_investments"],
                    terminal_growth_rate=terminal_growth,
                )
                assert result["implied_share_price"] > 0


# ---------------------------------------------------------------------------
# WACC slider range (Phase 5). Not Excel cells; they check the range is sensible.
# ---------------------------------------------------------------------------

def test_wacc_slider_starts_inside_its_range_with_a_positive_step():
    assert a.WACC_SLIDER_MIN <= a.WACC_SLIDER_START <= a.WACC_SLIDER_MAX
    assert 0 < a.WACC_SLIDER_STEP < a.WACC_SLIDER_MAX - a.WACC_SLIDER_MIN


def test_wacc_slider_never_drops_to_the_terminal_growth_ceiling():
    assert a.WACC_SLIDER_MIN > a.TERMINAL_GROWTH_MAX


def test_the_most_extreme_wacc_and_terminal_growth_still_give_a_price():
    company = data.get_company_data("ADBE")
    for wacc_rate in (a.WACC_SLIDER_MIN, a.WACC_SLIDER_MAX):
        for terminal_growth in (a.TERMINAL_GROWTH_MIN, a.TERMINAL_GROWTH_MAX):
            result = v.run_full_dcf(
                base_revenue=company["revenue"],
                growth_rates=a.GROWTH_RATES,
                operating_margins=a.OPERATING_MARGINS,
                tax_rate=a.TAX_RATE,
                da_pcts=a.DA_PCTS,
                capex_pcts=a.CAPEX_PCTS,
                wc_pcts=a.WC_PCTS,
                risk_free_rate=company["risk_free_rate"],
                beta=company["beta"],
                equity_risk_premium=company["equity_risk_premium"],
                pre_tax_cost_of_debt=company["pre_tax_cost_of_debt"],
                share_price=company["share_price"],
                shares=company["shares"],
                debt=company["debt"],
                cash_and_investments=company["cash_and_investments"],
                terminal_growth_rate=terminal_growth,
                wacc_override=wacc_rate,
            )
            assert result["implied_share_price"] > 0


# ---------------------------------------------------------------------------
# Chart labels (Phase 5)
# ---------------------------------------------------------------------------

def test_there_is_one_year_label_for_every_forecast_year():
    assert len(a.FORECAST_YEAR_LABELS) == len(a.GROWTH_RATES) == 5
    assert a.FORECAST_YEAR_LABELS[0] == "FY2026"           # the year after the FY2025 base year
    assert a.FORECAST_YEAR_LABELS[-1] == "FY2030"          # Projection H:L, five forecast years


def test_starting_point_years_match_the_starting_point_sheet():
    assert a.STARTING_POINT_YEARS == 5                                  # starting point C13
    assert a.STARTING_POINT_YEARS == len(a.GROWTH_RATES)                # same length as the Adobe forecast


def test_the_two_warning_thresholds_are_the_ones_agreed_with_haavard():
    # 75% share from the terminal value, and a gap of less than 4 points, chosen 16 Nov 2026.
    assert a.TERMINAL_VALUE_SHARE_WARNING == 0.75
    assert a.WACC_GAP_WARNING == 0.04


def test_the_minimum_number_of_peers_is_two():
    # Agreed with Haavard on 16 Nov 2026: the Multiples sheet's worked example has two P/Es left.
    assert a.MINIMUM_PEERS == 2


def test_the_peer_suggestion_settings_are_the_ones_agreed_with_haavard():
    # 16 Nov 2026: check the first 20 companies in the industry, keep those a tenth to ten times
    # the company's size, and suggest the 5 closest.
    assert (a.PEER_CANDIDATES_TO_CHECK, a.PEER_BIGGEST_SIZE_GAP, a.SUGGESTED_PEERS) == (20, 10, 5)


def test_the_peer_box_takes_at_most_eight_peers():
    assert a.MAX_TYPED_PEERS == 8        # agreed with Haavard on 16 Nov 2026


def test_stepping_a_shift_slider_up_from_its_minimum_lands_exactly_on_zero():
    # This is what used to show as "-0 %": with steps of 0.005 the sum came to -5e-18, not 0.
    for low, high, step in (
        (a.GROWTH_SHIFT_MIN_POINTS, a.GROWTH_SHIFT_MAX_POINTS, a.GROWTH_SHIFT_STEP_POINTS),
        (a.MARGIN_SHIFT_MIN_POINTS, a.MARGIN_SHIFT_MAX_POINTS, a.MARGIN_SHIFT_STEP_POINTS),
    ):
        by_adding, value = [], low
        while value <= high:
            by_adding.append(value)
            value += step
        by_multiplying = [low + number * step for number in range(round((high - low) / step) + 1)]
        for values in (by_adding, by_multiplying):
            assert 0.0 in values                                  # zero is one of the stops...
            assert all(value == 0 or abs(value) >= step for value in values)     # ...with nothing tiny beside it
            assert values[-1] == high


def test_the_decimal_shift_range_is_the_points_range_divided_by_100():
    assert (a.GROWTH_SHIFT_MIN, a.GROWTH_SHIFT_MAX, a.GROWTH_SHIFT_STEP) == (-0.05, 0.05, 0.005)
    assert (a.MARGIN_SHIFT_MIN, a.MARGIN_SHIFT_MAX, a.MARGIN_SHIFT_STEP) == (-0.05, 0.05, 0.005)


def test_the_peer_warning_limits_are_the_ones_agreed_with_haavard():
    # 18 Nov 2026: a margin gap over 10 points, a margin under 5%, and a multiple over 3 times
    # (or under a third of) the others' middle.
    assert (a.PEER_MARGIN_GAP_WARNING, a.DEPRESSED_PEER_MARGIN, a.PEER_OUTLIER_FACTOR) == (0.10, 0.05, 3)


def test_the_history_warning_limits_are_the_ones_agreed_with_haavard():
    # 18 Nov 2026: 5 points from the earlier average, 15 points between the best and worst year, and at
    # least 3 years of margins.
    assert (a.MARGIN_VS_HISTORY_WARNING, a.MARGIN_SWING_WARNING, a.MINIMUM_HISTORY_YEARS) == (0.05, 0.15, 3)


def test_the_reverse_dcf_search_settings():
    # Search 50 points either way and stop at a tolerance far below anything the page shows.
    assert a.REVERSE_DCF_SEARCH_RANGE == 0.5 and a.REVERSE_DCF_TOLERANCE == 1e-9


def test_the_margin_and_growth_table_steps_are_the_ones_agreed_with_haavard():
    # 19 Nov 2026: margin -10, -5, 0, +5, +10 points; growth -4, -2, 0, +2, +4 points; 0 is the base case.
    assert a.MARGIN_GROWTH_TABLE_MARGIN_SHIFTS == [-0.10, -0.05, 0.0, 0.05, 0.10]
    assert a.MARGIN_GROWTH_TABLE_GROWTH_SHIFTS == [-0.04, -0.02, 0.0, 0.02, 0.04]
    assert 0.0 in a.MARGIN_GROWTH_TABLE_MARGIN_SHIFTS and 0.0 in a.MARGIN_GROWTH_TABLE_GROWTH_SHIFTS


def test_the_sector_top_up_looks_at_thirty_companies():
    # 19 Nov 2026: only used when the industry gives fewer than MINIMUM_PEERS suitable peers.
    assert a.PEER_SECTOR_CANDIDATES_TO_CHECK == 30


def test_the_football_field_dcf_bar_uses_the_workbooks_wacc_rows():
    # valuation C37:C41 are 9.93%, 10.43%, 10.93%, 11.43% and 11.93%: the model's WACC and 0.5 and 1 point either side.
    assert a.FOOTBALL_FIELD_WACC_OFFSETS == [-0.01, -0.005, 0.0, 0.005, 0.01]
    # The workbook's columns (valuation D36:H36) are 1.5% to 3.5% around its 2.5%; the page's are the same steps around
    # its own base case, the risk-free rate (fix B, 10 Dec 2026).
    assert a.HEATMAP_TERMINAL_GROWTH_RATES == [0.0429, 0.0479, 0.0529, 0.0579, 0.0629]


def test_the_heatmap_is_wider_than_the_football_field_but_has_the_same_base_row():
    assert 0.0 in a.HEATMAP_WACC_OFFSETS and 0.0 in a.FOOTBALL_FIELD_WACC_OFFSETS
    assert max(a.HEATMAP_WACC_OFFSETS) > max(a.FOOTBALL_FIELD_WACC_OFFSETS)
    assert min(a.HEATMAP_WACC_OFFSETS) < min(a.FOOTBALL_FIELD_WACC_OFFSETS)
    assert a.HEATMAP_WACC_OFFSETS == [-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03]


def test_fast_grower_settings_match_the_starting_point_sheet():
    assert a.FAST_GROWER_THRESHOLD == 0.15                              # starting point C92
    assert a.FAST_GROWER_YEARS == 10                                    # C94, the TRUE branch
    assert a.YEARS_TO_TARGET_MARGIN == 5                                # C98


def test_semiconductor_margin_cap_matches_damodaran_in_the_sheet():
    assert a.DAMODARAN_INDUSTRIES["Semiconductor"][3] == 0.3533                  # starting point C96
    assert a.DAMODARAN_INDUSTRIES["Computers/Peripherals"][3] == 0.2248
    assert all(-1 < row[3] < 1 for row in a.DAMODARAN_INDUSTRIES.values())


def test_cyclical_settings_match_the_starting_point_sheet():
    assert a.CYCLICAL_INDUSTRIES == ("Semiconductors",)                 # starting point C111
    assert a.CYCLICAL_GROWTH_CEILING == a.FAST_GROWER_THRESHOLD == 0.15  # C112 (=C92)
    # each needs a margin to move to: a Damodaran row that is not a financial one
    for name in a.CYCLICAL_INDUSTRIES:
        assert a.YAHOO_TO_DAMODARAN[name] in a.DAMODARAN_INDUSTRIES
        assert a.YAHOO_TO_DAMODARAN[name] not in a.DAMODARAN_FINANCIAL_INDUSTRIES


def test_sanity_check_inputs_match_the_checks_sheet():
    software = a.DAMODARAN_INDUSTRIES["Software (System & Application)"]
    assert software[1] == 0.0934                                             # checks C19
    assert a.YAHOO_TO_DAMODARAN["Software - Infrastructure"] == "Software (System & Application)"   # Adobe's Yahoo industry
    assert a.YAHOO_TO_DAMODARAN["Software - Application"] == "Software (System & Application)"      # same Damodaran row
    assert a.FED_LONG_RUN_REAL_GDP_GROWTH == 0.02                            # checks C22
    assert a.FED_LONG_RUN_INFLATION == 0.02                                  # checks C23
    assert all(0 < row[1] < 0.2 for row in a.DAMODARAN_INDUSTRIES.values())
    assert a.WACC_INDUSTRY_GAP_WARNING == 0.02                               # chosen with Haavard, 4 Dec 2026


def test_adobes_industry_gets_the_software_cost_of_capital_from_the_checks_sheet():
    assert a.DAMODARAN_INDUSTRIES[a.YAHOO_TO_DAMODARAN[a.ADOBE_INDUSTRY]][1] == 0.0934      # checks C19


def test_industry_unlevered_betas_match_the_wacc_sheet():
    assert a.DAMODARAN_INDUSTRIES[a.YAHOO_TO_DAMODARAN[a.ADOBE_INDUSTRY]][0] == 1.25       # WACC C32
    assert a.DAMODARAN_INDUSTRIES["Semiconductor"][0] == 1.50
    assert a.DAMODARAN_INDUSTRIES["Computers/Peripherals"][0] == 1.32
    assert all(0.1 < row[0] < 2.0 for row in a.DAMODARAN_INDUSTRIES.values())


def test_cannot_value_limit_is_haavards_ten_times():
    assert a.CANNOT_VALUE_PRICE_MULTIPLE == 10                      # decision card, 7 Dec 2026



def test_industry_return_on_capital_matches_damodaran_and_the_checks_sheet():
    assert a.DAMODARAN_INDUSTRIES[a.YAHOO_TO_DAMODARAN[a.ADOBE_INDUSTRY]][2] == 0.2932     # checks C31
    assert a.DAMODARAN_INDUSTRIES["Semiconductor"][2] == 0.2723
    assert a.DAMODARAN_INDUSTRIES["Computers/Peripherals"][2] == 0.4476
    assert a.DAMODARAN_INDUSTRIES["Software (Internet)"][2] == 0.0343
    # NA in Damodaran's EVA table only for banks, brokers and non-bank financial services
    assert {name for name, row in a.DAMODARAN_INDUSTRIES.items() if row[2] is None} == {
        "Bank (Money Center)", "Banks (Regional)", "Brokerage & Investment Banking", "Financial Svcs. (Non-bank & Insurance)"}


# Every industry in Yahoo Finance's 11 sectors, as Yahoo listed them on 10 Dec 2026 (yfinance Sector(...).industries).
YAHOO_INDUSTRIES_10_DEC_2026 = (
    "Specialty Chemicals", "Gold", "Copper", "Building Materials", "Steel", "Agricultural Inputs", "Chemicals",
    "Other Industrial Metals & Mining", "Silver", "Lumber & Wood Production", "Aluminum", "Other Precious Metals & Mining",
    "Coking Coal", "Paper & Paper Products",
    "Internet Content & Information", "Telecom Services", "Entertainment", "Advertising Agencies",
    "Electronic Gaming & Multimedia", "Publishing", "Broadcasting",
    "Internet Retail", "Auto Manufacturers", "Restaurants", "Home Improvement Retail", "Travel Services", "Apparel Retail",
    "Auto Parts", "Lodging", "Specialty Retail", "Packaging & Containers", "Auto & Truck Dealerships",
    "Residential Construction", "Footwear & Accessories", "Furnishings, Fixtures & Appliances", "Leisure",
    "Resorts & Casinos", "Apparel Manufacturing", "Gambling", "Personal Services", "Luxury Goods", "Recreational Vehicles",
    "Department Stores", "Textile Manufacturing",
    "Discount Stores", "Beverages - Non-Alcoholic", "Household & Personal Products", "Tobacco", "Packaged Foods",
    "Confectioners", "Food Distribution", "Farm Products", "Grocery Stores", "Beverages - Brewers",
    "Education & Training Services", "Beverages - Wineries & Distilleries",
    "Oil & Gas Integrated", "Oil & Gas Midstream", "Oil & Gas E&P", "Oil & Gas Refining & Marketing",
    "Oil & Gas Equipment & Services", "Uranium", "Oil & Gas Drilling", "Thermal Coal",
    "Banks - Diversified", "Credit Services", "Insurance - Diversified", "Asset Management", "Capital Markets",
    "Banks - Regional", "Insurance - Property & Casualty", "Financial Data & Stock Exchanges", "Insurance Brokers",
    "Insurance - Life", "Shell Companies", "Insurance - Specialty", "Insurance - Reinsurance", "Mortgage Finance",
    "Financial Conglomerates",
    "Drug Manufacturers - General", "Biotechnology", "Diagnostics & Research", "Medical Devices", "Healthcare Plans",
    "Medical Instruments & Supplies", "Medical Distribution", "Medical Care Facilities",
    "Drug Manufacturers - Specialty & Generic", "Health Information Services", "Pharmaceutical Retailers",
    "Aerospace & Defense", "Specialty Industrial Machinery", "Railroads", "Farm & Heavy Construction Machinery",
    "Engineering & Construction", "Building Products & Equipment", "Specialty Business Services",
    "Industrial Distribution", "Integrated Freight & Logistics", "Waste Management", "Electrical Equipment & Parts",
    "Conglomerates", "Rental & Leasing Services", "Airlines", "Trucking", "Tools & Accessories", "Consulting Services",
    "Metal Fabrication", "Security & Protection Services", "Marine Shipping", "Pollution & Treatment Controls",
    "Staffing & Employment Services", "Airports & Air Services", "Business Equipment & Supplies",
    "Infrastructure Operations",
    "REIT - Specialty", "REIT - Healthcare Facilities", "REIT - Industrial", "REIT - Retail", "REIT - Residential",
    "Real Estate Services", "REIT - Diversified", "REIT - Hotel & Motel", "REIT - Mortgage", "REIT - Office",
    "Real Estate - Development", "Real Estate - Diversified",
    "Semiconductors", "Software - Infrastructure", "Consumer Electronics", "Software - Application", "Computer Hardware",
    "Communication Equipment", "Semiconductor Equipment & Materials", "Information Technology Services",
    "Electronic Components", "Scientific & Technical Instruments", "Electronics & Computer Distribution", "Solar",
    "Utilities - Regulated Electric", "Utilities - Independent Power Producers", "Utilities - Diversified",
    "Utilities - Regulated Gas", "Utilities - Renewable", "Utilities - Regulated Water",
)


def test_damodarans_table_has_all_94_industries():
    assert len(a.DAMODARAN_INDUSTRIES) == 94
    assert all(len(row) == 4 for row in a.DAMODARAN_INDUSTRIES.values())
    assert set(a.DAMODARAN_FINANCIAL_INDUSTRIES) <= set(a.DAMODARAN_INDUSTRIES)
    assert len(a.DAMODARAN_FINANCIAL_INDUSTRIES) == 9


def test_no_yahoo_industry_is_left_unmapped():
    assert len(YAHOO_INDUSTRIES_10_DEC_2026) == 145
    assert set(a.YAHOO_TO_DAMODARAN) == set(YAHOO_INDUSTRIES_10_DEC_2026)
    assert all(row in a.DAMODARAN_INDUSTRIES for row in a.YAHOO_TO_DAMODARAN.values())


def test_the_close_calls_in_the_map_are_the_ones_written_down():
    assert a.YAHOO_TO_DAMODARAN["Restaurants"] == "Restaurant/Dining"                         # McDonald's
    assert a.YAHOO_TO_DAMODARAN["Consumer Electronics"] == "Computers/Peripherals"            # Apple, not the 8-firm row
    assert a.YAHOO_TO_DAMODARAN["Internet Content & Information"] == "Software (Entertainment)"  # Alphabet, Meta
    assert a.YAHOO_TO_DAMODARAN["Travel Services"] == "Hotel/Gaming"                          # Booking
    assert a.YAHOO_TO_DAMODARAN["Packaged Foods"] == "Food Processing"                        # Orkla
    assert a.YAHOO_TO_DAMODARAN["Credit Services"] in a.DAMODARAN_FINANCIAL_INDUSTRIES        # Visa keeps its own beta


def test_the_market_gap_band_is_the_home_examples_thirty_percent_rule():
    # Haavard's option A of the overshoot plan, 11 Dec 2026: the "market vs model" line shows outside 0.7-1.3 times.
    assert a.MARKET_GAP_LOW == 0.7
    assert a.MARKET_GAP_HIGH == 1.3
