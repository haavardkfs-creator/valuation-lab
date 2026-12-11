"""Tests for valuation.py.

Every expected number below was copied from excel/valuation-lab.xlsx (the cell is named
in the comment), so these tests fail if the Python ever drifts away from the Excel model.
"""

import pytest

import valuation as v


# ---------------------------------------------------------------------------
# Base case inputs: Adobe Inc., exactly as typed into the Excel model.
# $ millions unless stated; rates are decimals.
# ---------------------------------------------------------------------------

BASE_REVENUE = 23769                  # Inputs G11: FY2025 total revenue, 10-K p. 48
GROWTH_RATES = [0.09, 0.09, 0.08, 0.075, 0.07]              # Projection H6:L6
OPERATING_MARGINS = [0.368, 0.3695, 0.375, 0.38, 0.39]      # Projection H9:L9
TAX_RATE = 0.18                       # Projection H10:L10: forecast tax rate
DA_PCTS = [0.033, 0.032, 0.031, 0.03, 0.029]                # Projection H13:L13
CAPEX_PCTS = [0.009, 0.01, 0.01, 0.011, 0.012]              # Projection H15:L15
WC_PCTS = [0.01, 0.01, 0.01, 0.01, 0.01]                    # Projection H17:L17 (positive = inflow)

RISK_FREE_RATE = 0.0529               # WACC C8: Damodaran, US Treasury rate in implied ERP
BETA = 1.38                           # WACC C9: Yahoo Finance, 5Y monthly
EQUITY_RISK_PREMIUM = 0.0441          # WACC C10: Damodaran, implied ERP
PRE_TAX_COST_OF_DEBT = 0.041642276422764232   # Inputs G55 (exact, not the rounded 4.16%): weighted
                                              # average effective rate on the senior notes, 10-K p. 82
SHARE_PRICE = 251.47                  # WACC C19: Yahoo Finance, 2 Nov 2026
SHARES = 413                          # Inputs G52: FY2025 cover page, millions
DEBT = 6210                           # WACC C22: current portion 0 + long-term debt 6,210
CASH_AND_INVESTMENTS = 6595           # valuation C22: cash 5,431 + short-term investments 1,164
TERMINAL_GROWTH_RATE = 0.025          # valuation C17

# Peer multiples (Multiples sheet D8:G11): Autodesk, Intuit, Salesforce, Synopsys.
PEER_EV_SALES = [6.71, 4.35, 4.85, 10.19]
PEER_EV_EBITDA = [22.94, 13.45, 12.63, 26.18]
PEER_PE = [32.73, 20.72, 20.97, 82.62]
PEER_PS = [6.56, 3.30, 3.38, 8.06]    # G8:G11 (added 20 Nov 2026)
PEER_FORWARD_PE = [17.22, 10.05, 11.28, 21.20]    # Multiples D70:D73 (added 20 Nov 2026)
ADOBE_FORWARD_EPS = 27.41             # Multiples C77: analysts' adjusted EPS for next year
MINIMUM_PEERS = 2                     # assumptions.MINIMUM_PEERS: fewest peers a multiple needs

# Adobe FY2025 figures used by the multiples (Multiples sheet C17:C21).
ADOBE_EBIT = 8706
ADOBE_DA = 818
ADOBE_NET_INCOME = 7130


def close(expected):
    """Compare to an Excel value allowing only floating-point rounding noise."""
    return pytest.approx(expected, rel=1e-9)


# ---------------------------------------------------------------------------
# Forecast
# ---------------------------------------------------------------------------

def test_project_revenue_matches_projection_row_5():
    revenues = v.project_revenue(BASE_REVENUE, GROWTH_RATES)
    assert revenues == [
        close(25908.21),                # Projection H5
        close(28239.9489),              # I5
        close(30499.144812000010),      # J5
        close(32786.580672900011),      # K5
        close(35081.641320003015),      # L5
    ]


def test_free_cash_flow_for_one_year_matches_projection_h18():
    fcf = v.free_cash_flow_for_one_year(
        revenue=25908.21, operating_margin=0.368, tax_rate=TAX_RATE,
        da_pct=0.033, capex_pct=0.009, wc_pct=0.01,
    )
    assert fcf == close(8698.9405896000007)     # Projection H18


def test_free_cash_flows_match_projection_row_18():
    revenues = v.project_revenue(BASE_REVENUE, GROWTH_RATES)
    cash_flows = v.free_cash_flows(
        revenues, OPERATING_MARGINS, TAX_RATE, DA_PCTS, CAPEX_PCTS, WC_PCTS,
    )
    assert cash_flows == [
        close(8698.9405896000007),      # Projection H18
        close(9460.1004820110029),      # I18
        close(10323.960518862003),      # J18
        close(11167.109377189743),      # K18
        close(12166.313209777045),      # L18
    ]


def test_free_cash_flows_rejects_lists_of_different_length():
    with pytest.raises(ValueError):
        v.free_cash_flows([100, 200], [0.3], TAX_RATE, [0.03, 0.03], [0.01, 0.01], [0.01, 0.01])


# ---------------------------------------------------------------------------
# Discount rate
# ---------------------------------------------------------------------------

def test_cost_of_equity_matches_wacc_c11():
    assert v.cost_of_equity(RISK_FREE_RATE, BETA, EQUITY_RISK_PREMIUM) == close(0.113758)


def test_after_tax_cost_of_debt_matches_wacc_c16():
    assert v.after_tax_cost_of_debt(PRE_TAX_COST_OF_DEBT, TAX_RATE) == close(0.034146666666666672)


def test_wacc_matches_wacc_c29():
    result = v.wacc(SHARE_PRICE, SHARES, DEBT, 0.113758, 0.034146666666666672)
    assert result == close(0.10926631869756551)


# ---------------------------------------------------------------------------
# Enterprise value
# ---------------------------------------------------------------------------

WACC_EXACT = 0.10926631869756551        # WACC C29
FINAL_YEAR_FCF = 12166.313209777045     # valuation G12


def test_discount_factor_matches_valuation_row_14():
    assert v.discount_factor(WACC_EXACT, 1) == close(0.90149676695686609)    # C14
    assert v.discount_factor(WACC_EXACT, 5) == close(0.59541650305525207)    # G14


def test_present_value_of_forecast_matches_valuation_c16():
    cash_flows = [8698.9405896000007, 9460.1004820110029, 10323.960518862003,
                  11167.109377189743, 12166.313209777045]
    assert v.present_value_of_forecast(cash_flows, WACC_EXACT) == close(37713.66155688843)


def test_terminal_value_matches_valuation_c18():
    result = v.terminal_value(FINAL_YEAR_FCF, WACC_EXACT, TERMINAL_GROWTH_RATE)
    assert result == close(147988.79591237853)


def test_terminal_value_refuses_growth_at_or_above_wacc():
    with pytest.raises(ValueError):
        v.terminal_value(FINAL_YEAR_FCF, 0.05, 0.05)
    with pytest.raises(ValueError):
        v.terminal_value(FINAL_YEAR_FCF, 0.05, 0.06)


def test_present_value_of_terminal_value_matches_valuation_c19():
    result = v.present_value_of_terminal_value(147988.79591237853, WACC_EXACT, 5)
    assert result == close(88114.971353505796)


def test_enterprise_value_matches_valuation_c20():
    assert v.enterprise_value(37713.66155688843, 88114.971353505796) == close(125828.63291039423)


# ---------------------------------------------------------------------------
# From enterprise value to a share price
# ---------------------------------------------------------------------------

def test_net_debt_matches_valuation_c23():
    assert v.net_debt(DEBT, CASH_AND_INVESTMENTS) == -385


def test_implied_share_price_matches_valuation_c24_and_c26():
    equity_value, price = v.implied_share_price(125828.63291039423, -385, SHARES)
    assert equity_value == close(126213.63291039423)    # valuation C24
    assert price == close(305.60201673218938)           # valuation C26


def test_upside_matches_valuation_c28():
    assert v.upside(305.60201673218938, SHARE_PRICE) == close(0.2152623244609273)


# ---------------------------------------------------------------------------
# Multiples
# ---------------------------------------------------------------------------

def test_peer_median_matches_multiples_row_12():
    assert v.peer_median(PEER_EV_SALES) == close(5.78)       # D12
    assert v.peer_median(PEER_EV_EBITDA) == close(18.195)    # E12
    assert v.peer_median(PEER_PE) == close(26.85)            # F12


def test_peer_median_ignores_one_extreme_peer():
    assert v.peer_median([10, 11, 12, 1000]) == 11.5


def test_ebitda_matches_multiples_c20():
    assert v.ebitda(ADOBE_EBIT, ADOBE_DA) == 9524


def test_price_from_ev_sales_matches_multiples_h27():
    price = v.price_from_ev_multiple(BASE_REVENUE, 5.7799999999999994, -385, SHARES)
    assert price == close(333.58309927360767)


def test_price_from_ev_ebitda_matches_multiples_h28():
    price = v.price_from_ev_multiple(9524, 18.195, -385, SHARES)
    assert price == close(420.51859564164647)


def test_price_from_pe_matches_multiples_h29():
    assert v.price_from_pe(ADOBE_NET_INCOME, 26.849999999999998, SHARES) == close(463.53631961259072)


def test_dcf_vs_multiples_matches_multiples_c39():
    assert v.dcf_vs_multiples(305.60201673218938, 420.51859564164647) == close(-0.27327347732176299)


# ---------------------------------------------------------------------------
# The whole model
# ---------------------------------------------------------------------------

def run_base_case():
    return v.run_full_dcf(
        base_revenue=BASE_REVENUE,
        growth_rates=GROWTH_RATES,
        operating_margins=OPERATING_MARGINS,
        tax_rate=TAX_RATE,
        da_pcts=DA_PCTS,
        capex_pcts=CAPEX_PCTS,
        wc_pcts=WC_PCTS,
        risk_free_rate=RISK_FREE_RATE,
        beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM,
        pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
        share_price=SHARE_PRICE,
        shares=SHARES,
        debt=DEBT,
        cash_and_investments=CASH_AND_INVESTMENTS,
        terminal_growth_rate=TERMINAL_GROWTH_RATE,
    )


def test_full_dcf_base_case_matches_the_excel_model():
    result = run_base_case()
    assert result["wacc"] == close(0.10926631869756551)
    assert result["pv_of_forecast"] == close(37713.66155688843)
    assert result["terminal_value"] == close(147988.79591237853)
    assert result["pv_of_terminal_value"] == close(88114.971353505796)
    assert result["enterprise_value"] == close(125828.63291039423)
    assert result["net_debt"] == -385
    assert result["equity_value"] == close(126213.63291039423)
    assert result["implied_share_price"] == close(305.60201673218938)
    assert result["upside"] == close(0.2152623244609273)


def test_full_dcf_base_case_is_305_60_to_the_cent():
    assert round(run_base_case()["implied_share_price"], 2) == 305.60


def test_full_dcf_multiples_summary_matches_multiples_sheet():
    net_debt_amount = v.net_debt(DEBT, CASH_AND_INVESTMENTS)
    prices = [
        v.price_from_ev_multiple(BASE_REVENUE, v.peer_median(PEER_EV_SALES), net_debt_amount, SHARES),
        v.price_from_ev_multiple(
            v.ebitda(ADOBE_EBIT, ADOBE_DA), v.peer_median(PEER_EV_EBITDA), net_debt_amount, SHARES
        ),
        v.price_from_pe(ADOBE_NET_INCOME, v.peer_median(PEER_PE), SHARES),
        v.price_from_ps(BASE_REVENUE, v.peer_median(PEER_PS), SHARES),
        v.price_from_forward_pe(ADOBE_FORWARD_EPS, v.peer_median(PEER_FORWARD_PE)),
    ]
    assert prices == [
        close(333.58309927360767), close(420.51859564164647), close(463.53631961259072),
        close(286.03372881355932),                                       # H30
        close(390.59250000000003),                                       # H31
    ]
    assert min(prices) == close(286.03372881355932)                      # Multiples C35
    assert max(prices) == close(463.53631961259072)                      # Multiples C36
    assert v.peer_median(prices) == close(390.59250000000003)           # Multiples C37
    assert v.dcf_vs_multiples(run_base_case()["implied_share_price"], v.peer_median(prices)) == close(
        -0.21759374096484352
    )                                                                    # Multiples C39


def run_base_case_multiples():
    return v.run_multiples(
        revenue=BASE_REVENUE,
        ebit=ADOBE_EBIT,
        depreciation_and_amortisation=ADOBE_DA,
        net_income=ADOBE_NET_INCOME,
        net_debt_amount=v.net_debt(DEBT, CASH_AND_INVESTMENTS),
        shares=SHARES,
        peer_ev_sales=PEER_EV_SALES,
        peer_ev_ebitda=PEER_EV_EBITDA,
        peer_pe=PEER_PE,
        peer_ps=PEER_PS,
        forward_eps=ADOBE_FORWARD_EPS,
        peer_forward_pe=PEER_FORWARD_PE,
        dcf_price=run_base_case()["implied_share_price"],
        minimum_peers=MINIMUM_PEERS,
    )


def test_run_multiples_peer_medians_match_multiples_row_12():
    result = run_base_case_multiples()
    assert result["median_ev_sales"] == close(5.78)         # D12
    assert result["median_ev_ebitda"] == close(18.195)      # E12
    assert result["median_pe"] == close(26.85)              # F12
    assert result["median_ps"] == close(4.97)               # G12
    assert result["median_forward_pe"] == close(14.25)      # D74


def test_run_multiples_prices_match_multiples_h27_to_h31():
    result = run_base_case_multiples()
    assert result["price_ev_sales"] == close(333.58309927360767)     # H27
    assert result["price_ev_ebitda"] == close(420.51859564164647)    # H28
    assert result["price_pe"] == close(463.53631961259072)           # H29
    assert result["price_ps"] == close(286.03372881355932)           # H30
    assert result["price_forward_pe"] == close(390.59250000000003)   # H31


def test_run_multiples_median_price_and_gap_to_dcf_match_multiples_sheet():
    result = run_base_case_multiples()
    # With five prices the middle is the third one: 286.03, 333.58, 390.59, 420.52, 463.54.
    assert result["median_price"] == close(390.59250000000003)       # Multiples C37
    assert result["dcf_vs_multiples"] == close(-0.21759374096484352)  # Multiples C39


def test_the_price_to_sales_price_has_no_net_debt_step_unlike_ev_sales():
    # Adobe has net cash (net debt -385). EV/Sales adds it to the price; P/S does not touch it.
    same_multiple = [5.0, 5.0, 5.0, 5.0]
    result = v.run_multiples(
        revenue=BASE_REVENUE, ebit=ADOBE_EBIT, depreciation_and_amortisation=ADOBE_DA,
        net_income=ADOBE_NET_INCOME, net_debt_amount=-385, shares=SHARES,
        peer_ev_sales=same_multiple, peer_ev_ebitda=[None], peer_pe=[None], peer_ps=same_multiple,
        forward_eps=None, peer_forward_pe=[None],
        dcf_price=300, minimum_peers=MINIMUM_PEERS,
    )
    assert result["price_ps"] == close(5.0 * BASE_REVENUE / SHARES)
    assert result["price_ev_sales"] == close((5.0 * BASE_REVENUE + 385) / SHARES)


def test_the_forward_pe_price_is_just_next_years_eps_times_the_multiple():
    # Already a price per share: no net debt step (Adobe has net cash, -385) and no division by shares.
    result = run_base_case_multiples()
    assert result["price_forward_pe"] == close(ADOBE_FORWARD_EPS * 14.25)
    assert v.price_from_forward_pe(2.0, 15.0) == close(30.0)


@pytest.mark.parametrize("no_good_estimate", [None, 0, -1.5])
def test_no_forward_pe_price_without_a_positive_eps_estimate(no_good_estimate):
    result = multiples_with_peers(PEER_EV_SALES, PEER_EV_EBITDA, PEER_PE, forward_eps=no_good_estimate)
    assert result["price_forward_pe"] is None
    assert result["median_forward_pe"] == close(14.25)          # the peers' middle is still worked out
    assert result["median_price"] == close(377.05084745762707)  # the four other prices, as when only P/S was added


# ---------------------------------------------------------------------------
# Shifting a list of yearly rates (new in Phase 5; not a cell in the Excel model, so the
# expected numbers below are worked out by hand)
# ---------------------------------------------------------------------------

def test_shift_rates_adds_the_shift_to_every_year():
    shifted = v.shift_rates([0.09, 0.09, 0.08, 0.075, 0.07], 0.01)
    assert shifted == [close(0.10), close(0.10), close(0.09), close(0.085), close(0.08)]


def test_shift_rates_can_move_rates_down():
    assert v.shift_rates([0.09, 0.07], -0.02) == [close(0.07), close(0.05)]


def test_shift_rates_leaves_the_original_list_untouched():
    original = [0.09, 0.07]
    v.shift_rates(original, 0.01)
    assert original == [0.09, 0.07]


def test_the_average_of_adobes_growth_is_8_1_percent():
    # (9 + 9 + 8 + 7.5 + 7) / 5 = 40.5 / 5 = 8.1
    assert v.average_rate(GROWTH_RATES) == close(0.081)


def test_the_average_of_adobes_margin_is_37_65_percent():
    # (36.8 + 36.95 + 37.5 + 38 + 39) / 5 = 188.25 / 5 = 37.65
    assert v.average_rate(OPERATING_MARGINS) == close(0.3765)


def test_a_shift_moves_the_average_by_the_same_amount():
    assert v.average_rate(v.shift_rates(GROWTH_RATES, 0.01)) == close(0.091)


def test_a_shift_of_zero_still_gives_the_excel_price():
    result = v.run_full_dcf(
        base_revenue=BASE_REVENUE,
        growth_rates=v.shift_rates(GROWTH_RATES, 0),
        operating_margins=v.shift_rates(OPERATING_MARGINS, 0),
        tax_rate=TAX_RATE,
        da_pcts=DA_PCTS,
        capex_pcts=CAPEX_PCTS,
        wc_pcts=WC_PCTS,
        risk_free_rate=RISK_FREE_RATE,
        beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM,
        pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
        share_price=SHARE_PRICE,
        shares=SHARES,
        debt=DEBT,
        cash_and_investments=CASH_AND_INVESTMENTS,
        terminal_growth_rate=TERMINAL_GROWTH_RATE,
    )
    assert result["implied_share_price"] == close(305.60201673218938)


def test_higher_growth_and_margins_give_a_higher_price():
    def price_with(growth_shift, margin_shift):
        return v.run_full_dcf(
            base_revenue=BASE_REVENUE,
            growth_rates=v.shift_rates(GROWTH_RATES, growth_shift),
            operating_margins=v.shift_rates(OPERATING_MARGINS, margin_shift),
            tax_rate=TAX_RATE,
            da_pcts=DA_PCTS,
            capex_pcts=CAPEX_PCTS,
            wc_pcts=WC_PCTS,
            risk_free_rate=RISK_FREE_RATE,
            beta=BETA,
            equity_risk_premium=EQUITY_RISK_PREMIUM,
            pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
            share_price=SHARE_PRICE,
            shares=SHARES,
            debt=DEBT,
            cash_and_investments=CASH_AND_INVESTMENTS,
            terminal_growth_rate=TERMINAL_GROWTH_RATE,
        )["implied_share_price"]

    base = price_with(0, 0)
    assert price_with(0.01, 0) > base
    assert price_with(0, 0.01) > base
    assert price_with(-0.01, 0) < base
    assert price_with(0, -0.01) < base


# ---------------------------------------------------------------------------
# Using a WACC of your own (new in Phase 5): the workbook's sensitivity table
# ---------------------------------------------------------------------------

# valuation sheet D37:H41. Rows are the WACC in column C (rounded, as typed in the workbook),
# columns are the terminal growth rate in row 36. Each cell is the implied share price.
SENSITIVITY_TABLE = {
    # WACC 9.93% (valuation C37)
    (0.0993, 0.015): 315.66445331601653,    # D37
    (0.0993, 0.02): 330.75181395646274,    # E37
    (0.0993, 0.025): 347.8697749522851,    # F37
    (0.0993, 0.03): 367.45786018992914,    # G37
    (0.0993, 0.035): 390.09230394042595,    # H37
    # WACC 10.43% (valuation C38)
    (0.1043, 0.015): 297.3577483674705,    # D38
    (0.1043, 0.02): 310.5145892756557,    # E38
    (0.1043, 0.025): 325.3305526186687,    # F38
    (0.1043, 0.03): 342.14058908994735,    # G38
    (0.1043, 0.035): 361.3763162497221,    # H38
    # WACC 10.93% (valuation C39)
    (0.1093, 0.015): 281.0039574367139,    # D39
    (0.1093, 0.02): 292.55496163903973,    # E39
    (0.1093, 0.025): 305.47619172538987,    # F39
    (0.1093, 0.03): 320.02683291972875,    # G39
    (0.1093, 0.035): 336.5358376664685,    # H39
    # WACC 11.43% (valuation C40)
    (0.1143, 0.015): 266.3078209079082,    # D40
    (0.1143, 0.02): 276.51038853451223,    # E40
    (0.1143, 0.025): 287.85546093453206,    # F40
    (0.1143, 0.03): 300.5463307722768,    # G40
    (0.1143, 0.035): 314.83756250633235,    # H40
    # WACC 11.93% (valuation C41)
    (0.1193, 0.015): 253.03070350815184,    # D41
    (0.1193, 0.02): 262.0913539028656,    # E41
    (0.1193, 0.025): 272.11283678906545,    # F41
    (0.1193, 0.03): 283.25654620227533,    # G41
    (0.1193, 0.035): 295.72216657790625,    # H41
}


def run_base_case_with_wacc(wacc_override, terminal_growth_rate=TERMINAL_GROWTH_RATE):
    return v.run_full_dcf(
        base_revenue=BASE_REVENUE,
        growth_rates=GROWTH_RATES,
        operating_margins=OPERATING_MARGINS,
        tax_rate=TAX_RATE,
        da_pcts=DA_PCTS,
        capex_pcts=CAPEX_PCTS,
        wc_pcts=WC_PCTS,
        risk_free_rate=RISK_FREE_RATE,
        beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM,
        pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
        share_price=SHARE_PRICE,
        shares=SHARES,
        debt=DEBT,
        cash_and_investments=CASH_AND_INVESTMENTS,
        terminal_growth_rate=terminal_growth_rate,
        wacc_override=wacc_override,
    )


@pytest.mark.parametrize("wacc_and_growth", SENSITIVITY_TABLE)
def test_wacc_override_matches_every_cell_of_the_excel_sensitivity_table(wacc_and_growth):
    wacc_rate, growth_rate = wacc_and_growth
    result = run_base_case_with_wacc(wacc_rate, growth_rate)
    assert result["implied_share_price"] == close(SENSITIVITY_TABLE[wacc_and_growth])


def test_wacc_override_is_the_rate_reported_back():
    assert run_base_case_with_wacc(0.1043)["wacc"] == 0.1043


def test_no_wacc_override_still_gives_the_excel_price_and_wacc():
    result = run_base_case_with_wacc(None)
    assert result["wacc"] == close(0.10926631869756551)
    assert result["implied_share_price"] == close(305.60201673218938)


def test_overriding_with_the_exact_wacc_gives_the_same_price_as_not_overriding():
    exact_wacc = run_base_case()["wacc"]
    assert run_base_case_with_wacc(exact_wacc)["implied_share_price"] == close(
        run_base_case()["implied_share_price"]
    )


def test_a_higher_wacc_gives_a_lower_price():
    assert run_base_case_with_wacc(0.12)["implied_share_price"] < run_base_case_with_wacc(0.10)["implied_share_price"]


# ---------------------------------------------------------------------------
# The sensitivity table function, checked against the same workbook table
# ---------------------------------------------------------------------------

BASE_DCF_INPUTS = dict(
    base_revenue=BASE_REVENUE,
    growth_rates=GROWTH_RATES,
    operating_margins=OPERATING_MARGINS,
    tax_rate=TAX_RATE,
    da_pcts=DA_PCTS,
    capex_pcts=CAPEX_PCTS,
    wc_pcts=WC_PCTS,
    risk_free_rate=RISK_FREE_RATE,
    beta=BETA,
    equity_risk_premium=EQUITY_RISK_PREMIUM,
    pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
    share_price=SHARE_PRICE,
    shares=SHARES,
    debt=DEBT,
    cash_and_investments=CASH_AND_INVESTMENTS,
)

WORKBOOK_WACC_OFFSETS = [-0.01, -0.005, 0.0, 0.005, 0.01]       # valuation C37:C41 around 10.93%
WORKBOOK_GROWTH_RATES = [0.015, 0.02, 0.025, 0.03, 0.035]       # valuation D36:H36


def test_sensitivity_table_matches_the_whole_excel_table():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    for row, wacc_rate in zip(table["prices"], table["wacc_rates"]):
        for price, growth_rate in zip(row, table["terminal_growth_rates"]):
            expected = SENSITIVITY_TABLE[(round(wacc_rate, 4), growth_rate)]
            assert price == close(expected)


def test_sensitivity_table_lists_the_waccs_and_growth_rates_it_used():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    assert table["wacc_rates"] == [close(0.0993), close(0.1043), close(0.1093), close(0.1143), close(0.1193)]
    assert table["terminal_growth_rates"] == WORKBOOK_GROWTH_RATES
    assert len(table["prices"]) == 5
    assert all(len(row) == 5 for row in table["prices"])


def test_sensitivity_table_centred_on_the_exact_wacc_gives_305_60_in_the_middle():
    exact_wacc = run_base_case()["wacc"]
    table = v.sensitivity_table(BASE_DCF_INPUTS, exact_wacc, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    assert table["prices"][2][2] == close(305.60201673218938)        # middle cell = the headline price


def test_sensitivity_table_prices_fall_as_wacc_rises_and_rise_with_growth():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    for row in table["prices"]:
        assert row == sorted(row)                                    # more growth, higher price
    for column in zip(*table["prices"]):
        assert list(column) == sorted(column, reverse=True)          # higher WACC, lower price


# ---------------------------------------------------------------------------
# Starting point for other companies
# Adobe FY2025 is the test case. The inputs are the 10-K figures in the workbook; the
# expected ratios and years are copied from the "starting point" sheet.
# ---------------------------------------------------------------------------

ADOBE_LAST_YEAR = dict(
    revenue=23769,                          # Inputs G11
    prior_revenue=21505,                    # Inputs F11
    ebit=8706,                              # Inputs G20
    income_tax=1604,                        # Inputs G25
    income_before_tax=8734,                 # Inputs G24
    depreciation_and_amortisation=818,      # Inputs G30
    capex=179,                              # Projection G14 (spending, positive)
    cash_from_working_capital=605,          # Projection G16 (inflow, positive)
)

STARTING_POINT_RATIOS = {
    "revenue_growth": 0.10527784236224136,      # starting point C5
    "operating_margin": 0.36627540073204595,    # C6
    "tax_rate": 0.18365010304556903,            # C7
    "da_pct": 0.034414573604274475,             # C8
    "capex_pct": 0.007530817451302116,          # C9
    "wc_pct": 0.025453321553283687,             # C10
}

STARTING_POINT_GROWTH = [                       # starting point D17:H17
    0.08922227388979309,
    0.07316670541734482,
    0.05711113694489655,
    0.041055568472448276,
    0.025,
]


@pytest.mark.parametrize("name, expected", list(STARTING_POINT_RATIOS.items()))
def test_last_year_ratios_match_the_starting_point_sheet(name, expected):
    assert v.last_year_ratios(**ADOBE_LAST_YEAR)[name] == close(expected)


def test_last_year_ratios_on_simple_numbers_keep_the_signs():
    ratios = v.last_year_ratios(
        revenue=200, prior_revenue=160, ebit=40, income_tax=10, income_before_tax=50,
        depreciation_and_amortisation=10, capex=8, cash_from_working_capital=-4,
    )
    assert ratios == {
        "revenue_growth": close(0.25),
        "operating_margin": close(0.2),
        "tax_rate": close(0.2),
        "da_pct": close(0.05),
        "capex_pct": close(0.04),
        "wc_pct": close(-0.02),         # cash going out stays negative
    }


@pytest.mark.parametrize("pre_tax_profit", [0, -300])
def test_last_year_ratios_refuse_a_company_with_no_pre_tax_profit(pre_tax_profit):
    inputs = dict(ADOBE_LAST_YEAR, income_before_tax=pre_tax_profit)
    with pytest.raises(ValueError, match="no pre-tax profit"):
        v.last_year_ratios(**inputs)


@pytest.mark.parametrize("field", ["revenue", "prior_revenue"])
def test_last_year_ratios_refuse_zero_revenue(field):
    with pytest.raises(ValueError, match="Revenue must be above zero"):
        v.last_year_ratios(**dict(ADOBE_LAST_YEAR, **{field: 0}))


def test_fade_growth_rates_match_the_starting_point_sheet():
    rates = v.fade_growth_rates(STARTING_POINT_RATIOS["revenue_growth"], TERMINAL_GROWTH_RATE, 5)
    assert rates == [close(expected) for expected in STARTING_POINT_GROWTH]


def test_fade_growth_rates_reach_terminal_growth_in_the_last_year():
    for years in (1, 3, 5, 10):
        assert v.fade_growth_rates(0.12, 0.025, years)[-1] == close(0.025)


def test_fade_growth_rates_steps_are_equal_and_longer_fades_are_slower():
    five = v.fade_growth_rates(0.10, 0.02, 5)
    ten = v.fade_growth_rates(0.10, 0.02, 10)
    assert len(five) == 5 and len(ten) == 10
    assert [a - b for a, b in zip([0.10] + five, five)] == [close(0.016)] * 5      # 0.08 / 5
    assert 0.10 - ten[0] == close(0.008)                                          # 0.08 / 10


def test_fade_growth_rates_step_up_when_growth_was_below_terminal():
    assert v.fade_growth_rates(0.01, 0.025, 5) == [
        close(0.013), close(0.016), close(0.019), close(0.022), close(0.025),
    ]


def test_fade_growth_rates_need_at_least_one_year():
    with pytest.raises(ValueError, match="at least one year"):
        v.fade_growth_rates(0.10, 0.025, 0)


WORKING_CAPITAL_FADE = [                        # starting point D22:H22
    0.02036265724262695,
    0.015271992931970211,
    0.010181328621313473,
    0.0050906643106567355,
    0.0,
]


def test_starting_point_assumptions_match_the_sheets_rows_17_to_22():
    result = v.starting_point_assumptions(STARTING_POINT_RATIOS, TERMINAL_GROWTH_RATE, 5)
    assert result["growth_rates"] == [close(expected) for expected in STARTING_POINT_GROWTH]
    assert result["operating_margins"] == [close(0.36627540073204595)] * 5     # starting point D18:H18
    assert result["tax_rate"] == close(0.18365010304556903)                    # D19:H19
    assert result["da_pcts"] == [close(0.034414573604274475)] * 5              # D20:H20
    assert result["capex_pcts"] == [close(0.007530817451302116)] * 5           # D21:H21
    assert result["wc_pcts"] == [pytest.approx(x, abs=1e-12) for x in WORKING_CAPITAL_FADE]     # D22:H22


def test_starting_point_assumptions_fit_straight_into_run_full_dcf():
    # The workbook has no DCF price for this starting point, so this only checks that the
    # shapes fit and the whole chain runs from Adobe's raw 10-K figures to a price.
    ratios = v.last_year_ratios(**ADOBE_LAST_YEAR)
    assumptions = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5)
    result = v.run_full_dcf(**dict(BASE_DCF_INPUTS, **assumptions), terminal_growth_rate=TERMINAL_GROWTH_RATE)
    assert result["implied_share_price"] > 0
    assert len(result["revenues"]) == 5


# ---------------------------------------------------------------------------
# Fast growers: a longer forecast and a margin target (starting point sheet, rows 86-102, AMD FY2025)
# ---------------------------------------------------------------------------

AMD_REVENUE = 34639                 # starting point C87: AMD Q4 and FY2025 results, 3 Feb 2026
AMD_PRIOR_REVENUE = 25785           # C88: AMD 10-K FY2024
AMD_EBIT = 3694                     # C89: GAAP operating income FY2025
AMD_GROWTH = 0.3433779329067288     # C90
AMD_MARGIN = 0.10664280146655504    # C91
FAST_GROWER_THRESHOLD = 0.15        # C92
AMD_PEER_MEDIAN_MARGIN = 0.25       # C95: typed for the example
SEMICONDUCTOR_MARGIN_CAP = 0.3533   # C96: Damodaran, Jan 2026

AMD_GROWTH_TEN_YEARS = [            # starting point D101:M101
    0.3115401396160559, 0.27970234632538304, 0.24786455303471017, 0.2160267597440373, 0.1841889664533644,
    0.15235117316269153, 0.12051337987201866, 0.08867558658134578, 0.0568377932906729, 0.025000000000000022,
]
AMD_MARGINS_TEN_YEARS = [           # starting point D102:M102
    0.13531424117324403, 0.16398568087993304, 0.19265712058662204, 0.22132856029331105, 0.25,
    0.25, 0.25, 0.25, 0.25, 0.25,
]


def test_amd_growth_and_margin_match_the_sheet():
    assert AMD_REVENUE / AMD_PRIOR_REVENUE - 1 == close(AMD_GROWTH)
    assert v.operating_margin(AMD_EBIT, AMD_REVENUE) == close(AMD_MARGIN)


def test_amd_is_a_fast_grower_and_gets_ten_years():
    assert v.is_fast_grower(AMD_GROWTH, FAST_GROWER_THRESHOLD) is True                  # C93
    assert v.forecast_years(AMD_GROWTH, FAST_GROWER_THRESHOLD, 5, 10) == 10             # C94


def test_growth_at_the_threshold_or_below_keeps_five_years():
    assert v.forecast_years(0.15, FAST_GROWER_THRESHOLD, 5, 10) == 5                    # "more than", not "at least"
    assert v.forecast_years(STARTING_POINT_RATIOS["revenue_growth"], FAST_GROWER_THRESHOLD, 5, 10) == 5   # Adobe


def test_amd_target_margin_matches_the_sheet():
    assert v.target_margin(AMD_MARGIN, AMD_PEER_MEDIAN_MARGIN, SEMICONDUCTOR_MARGIN_CAP) == close(0.25)   # C97


def test_target_margin_is_capped_by_the_industry():
    assert v.target_margin(0.10, 0.50, SEMICONDUCTOR_MARGIN_CAP) == close(0.3533)


def test_target_margin_never_lowers_a_margin_raise_only():
    # Haavard's choice (4 Dec 2026): a company already above its peers keeps its own margin.
    assert v.target_margin(0.60, 0.25, SEMICONDUCTOR_MARGIN_CAP) == close(0.60)


def test_target_margin_without_peers_or_cap():
    assert v.target_margin(0.10, None, 0.3533) == close(0.10)       # nothing to move towards
    assert v.target_margin(0.10, 0.40, None) == close(0.40)         # no industry cap known


def test_amd_ten_year_growth_fade_matches_row_101():
    assert v.fade_growth_rates(AMD_GROWTH, TERMINAL_GROWTH_RATE, 10) == [close(x) for x in AMD_GROWTH_TEN_YEARS]


def test_amd_margin_fade_matches_row_102():
    assert v.fade_margins(AMD_MARGIN, 0.25, 5, 10) == [close(x) for x in AMD_MARGINS_TEN_YEARS]


def test_a_margin_already_at_its_target_stays_flat():
    assert v.fade_margins(0.30, 0.30, 5, 10) == [close(0.30)] * 10


def test_fade_margins_need_at_least_one_year_to_the_target():
    with pytest.raises(ValueError, match="at least one year"):
        v.fade_margins(0.10, 0.25, 0, 10)


def test_starting_point_with_a_margin_target_gives_ten_years_of_amd_rows():
    ratios = dict(STARTING_POINT_RATIOS, revenue_growth=AMD_GROWTH, operating_margin=AMD_MARGIN)
    result = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 10, margin_target=0.25, years_to_target=5)
    assert result["growth_rates"] == [close(x) for x in AMD_GROWTH_TEN_YEARS]
    assert result["operating_margins"] == [close(x) for x in AMD_MARGINS_TEN_YEARS]
    for key in ("da_pcts", "capex_pcts", "wc_pcts"):
        assert len(result[key]) == 10
    assert result["wc_pcts"][-1] == pytest.approx(0.0, abs=1e-12)    # working capital still reaches zero in the last year


def test_ten_forecast_years_run_through_the_whole_dcf():
    ratios = dict(STARTING_POINT_RATIOS, revenue_growth=AMD_GROWTH, operating_margin=AMD_MARGIN)
    ten = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 10, margin_target=0.25, years_to_target=5)
    five = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5)
    inputs = dict(BASE_DCF_INPUTS, base_revenue=AMD_REVENUE)
    long_run = v.run_full_dcf(**dict(inputs, **ten), terminal_growth_rate=TERMINAL_GROWTH_RATE)
    short_run = v.run_full_dcf(**dict(inputs, **five), terminal_growth_rate=TERMINAL_GROWTH_RATE)
    assert len(long_run["revenues"]) == 10
    assert long_run["implied_share_price"] > short_run["implied_share_price"]


# ---------------------------------------------------------------------------
# Cyclical companies: no boom year projected forward (starting point sheet, rows 104-120, Micron FY2026)
# ---------------------------------------------------------------------------

MU_REVENUE = 133188                 # starting point C105: Micron 10-K, year ended 3 Sep 2026 (accn 0000723125-26-000023)
MU_PRIOR_REVENUE = 37378            # C106: same 10-K, year before
MU_EBIT = 99340                     # C107: operating income, same 10-K
MU_GROWTH = 2.563272513243084       # C108: +256.3%
MU_MARGIN = 0.7458629906598192      # C109: 74.6%
CYCLICAL_GROWTH_CEILING = 0.15      # C112 (= C92)

MU_GROWTH_FIVE_YEARS = [0.125, 0.10, 0.075, 0.05, 0.025]           # starting point D119:H119
MU_MARGINS_FIVE_YEARS = [                                           # starting point D120:H120
    0.6673503925278553, 0.5888377943958916, 0.5103251962639277, 0.4318125981319638, 0.3533,
]


def test_micron_growth_and_margin_match_the_sheet():
    assert MU_REVENUE / MU_PRIOR_REVENUE - 1 == close(MU_GROWTH)
    assert v.operating_margin(MU_EBIT, MU_REVENUE) == close(MU_MARGIN)


def test_semiconductors_are_cyclical_whatever_the_capitals():
    assert v.is_cyclical("Semiconductors", ["Semiconductors"]) is True                 # C111
    assert v.is_cyclical("  semiconductors ", ["Semiconductors"]) is True
    assert v.is_cyclical("Software - Infrastructure", ["Semiconductors"]) is False      # Adobe's industry
    assert v.is_cyclical(None, ["Semiconductors"]) is False
    assert v.is_cyclical("", ["Semiconductors"]) is False


def test_a_loss_year_in_the_history_marks_a_bust():
    assert v.has_loss_year([-5745, 1304, 9771, 99340]) is True        # Micron-like FY2023-26 with a loss, C117
    assert v.has_loss_year([5641, 32972, 81453, 130387]) is False     # made-up Nvidia-like years: no loss
    assert v.has_loss_year([None, 100, 0]) is False                   # zero is not a loss; a gap is skipped
    assert v.has_loss_year([]) is False


def test_cyclical_growth_starts_no_higher_than_the_ceiling():
    assert v.cap_starting_growth(MU_GROWTH, CYCLICAL_GROWTH_CEILING) == close(0.15)    # C113
    assert v.cap_starting_growth(0.08, CYCLICAL_GROWTH_CEILING) == close(0.08)          # below it: kept
    assert v.cap_starting_growth(-0.20, CYCLICAL_GROWTH_CEILING) == close(-0.20)        # a fall: kept


def test_micron_margin_falls_to_the_industry_margin_matching_row_120():
    assert v.fade_margins(MU_MARGIN, SEMICONDUCTOR_MARGIN_CAP, 5, 5) == [close(x) for x in MU_MARGINS_FIVE_YEARS]


def test_a_falling_margin_stops_at_its_target_and_never_goes_below_it():
    # The old fade_margins snapped a falling margin to the target in year 1 and then kept falling below zero.
    margins = v.fade_margins(MU_MARGIN, SEMICONDUCTOR_MARGIN_CAP, 5, 10)
    assert margins[4:] == [close(SEMICONDUCTOR_MARGIN_CAP)] * 6
    assert all(later < earlier for earlier, later in zip(margins[:5], margins[1:5]))
    assert min(margins) == close(SEMICONDUCTOR_MARGIN_CAP)


def test_micron_starting_point_with_the_ceiling_and_margin_target():
    ratios = dict(STARTING_POINT_RATIOS, revenue_growth=MU_GROWTH, operating_margin=MU_MARGIN)
    result = v.starting_point_assumptions(
        ratios, TERMINAL_GROWTH_RATE, 5, margin_target=SEMICONDUCTOR_MARGIN_CAP, years_to_target=5,
        growth_ceiling=CYCLICAL_GROWTH_CEILING,
    )
    assert result["growth_rates"] == [close(x) for x in MU_GROWTH_FIVE_YEARS]          # row 119
    assert result["operating_margins"] == [close(x) for x in MU_MARGINS_FIVE_YEARS]    # row 120


def test_no_growth_ceiling_keeps_last_years_growth():
    ratios = dict(STARTING_POINT_RATIOS, revenue_growth=0.30)
    result = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5)
    assert result["growth_rates"][0] == close(0.30 + (TERMINAL_GROWTH_RATE - 0.30) / 5)


def test_micron_boom_year_is_no_longer_projected_forward():
    # Known example: the fast-grower path turned $133bn of revenue into about $161 trillion by year 10.
    ratios = dict(STARTING_POINT_RATIOS, revenue_growth=MU_GROWTH, operating_margin=MU_MARGIN)
    boom = v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 10, margin_target=MU_MARGIN, years_to_target=5)
    cyclical = v.starting_point_assumptions(
        ratios, TERMINAL_GROWTH_RATE, 5, margin_target=SEMICONDUCTOR_MARGIN_CAP, years_to_target=5,
        growth_ceiling=CYCLICAL_GROWTH_CEILING,
    )
    boom_revenue = v.project_revenue(MU_REVENUE, boom["growth_rates"])[-1]
    cyclical_revenue = v.project_revenue(MU_REVENUE, cyclical["growth_rates"])[-1]
    assert boom_revenue == pytest.approx(161e6, rel=0.01)          # about $161 trillion, in $ millions
    assert cyclical_revenue == pytest.approx(MU_REVENUE * 1.125 * 1.10 * 1.075 * 1.05 * 1.025)
    assert cyclical_revenue < 2 * MU_REVENUE


def test_starting_point_without_a_target_is_unchanged():
    # Adobe-style call with no margin target: the margin stays flat, exactly as before this change.
    result = v.starting_point_assumptions(STARTING_POINT_RATIOS, TERMINAL_GROWTH_RATE, 5)
    assert result["operating_margins"] == [close(0.36627540073204595)] * 5


# ---------------------------------------------------------------------------
# Cost of debt for other companies (starting point sheet, rows 24-27)
# ---------------------------------------------------------------------------

def test_estimated_cost_of_debt_matches_the_starting_point_sheet():
    # Interest expense 263 (starting point C25) over debt 6,210 (C26) gives C27.
    assert v.estimate_pre_tax_cost_of_debt(263, 6210) == close(0.04235104669887278)


def test_estimated_cost_of_debt_on_simple_numbers():
    assert v.estimate_pre_tax_cost_of_debt(50, 1000) == close(0.05)


def test_a_company_with_no_debt_gets_a_zero_cost_of_debt_that_does_not_move_the_wacc():
    assert v.estimate_pre_tax_cost_of_debt(0, 0) == 0.0
    assert v.estimate_pre_tax_cost_of_debt(10, 0) == 0.0
    # With no debt the WACC is just the cost of equity, whatever cost of debt is passed in.
    assert v.wacc(100, 50, 0, 0.09, 0.0) == close(0.09)


@pytest.mark.parametrize("interest_expense, debt", [(-263, 6210), (263, -6210)])
def test_estimated_cost_of_debt_refuses_a_negative_amount(interest_expense, debt):
    with pytest.raises(ValueError, match="must both be positive"):
        v.estimate_pre_tax_cost_of_debt(interest_expense, debt)


# ---------------------------------------------------------------------------
# Fallback cost of debt (starting point sheet, rows 34-37 and the Apple example, rows 39-58)
# ---------------------------------------------------------------------------

def test_fallback_cost_of_debt_matches_the_starting_point_sheet():
    # Risk-free rate (starting point C35, which links to WACC C8) plus the BBB credit spread
    # (C36) gives C37.
    assert v.fallback_pre_tax_cost_of_debt(0.0529, 0.0111) == close(0.064)


def test_fallback_cost_of_debt_on_simple_numbers():
    assert v.fallback_pre_tax_cost_of_debt(0.04, 0.01) == close(0.05)


def test_apples_wacc_with_the_fallback_matches_the_sheet_and_barely_moves():
    # Apple's figures from starting point C40:C52. Debt is 1.85% of its capital, so swapping
    # Apple's own rating (AA, spread 0.55%, D55) for the BBB fallback moves the WACC by only
    # 0.0087 points (C58).
    share_price, shares = 355.02, 14776.352999999999           # C40, C41
    debt = 98657                                               # C45
    cost_of_equity_rate = v.cost_of_equity(0.0529, 1.09, 0.0441)   # C50
    assert cost_of_equity_rate == close(0.100969)

    def apple_wacc(pre_tax_cost_of_debt):
        after_tax = v.after_tax_cost_of_debt(pre_tax_cost_of_debt, 0.156)       # C51
        return v.wacc(share_price, shares, debt, cost_of_equity_rate, after_tax)

    with_fallback = apple_wacc(v.fallback_pre_tax_cost_of_debt(0.0529, 0.0111))
    with_own_rating = apple_wacc(v.fallback_pre_tax_cost_of_debt(0.0529, 0.0055))   # D55
    assert with_fallback == close(0.10010227869996172)          # C57
    assert with_own_rating == close(0.10001503248454416)        # D57
    assert with_fallback - with_own_rating == close(8.7246215417557949e-05)     # C58


def test_financial_debt_matches_wacc_c22():
    assert v.financial_debt(0, 6210) == 6210                  # Inputs G47 (0) + G48 (6,210)


def test_financial_debt_adds_the_two_lines():
    assert v.financial_debt(9227, 31067) == 40294


# ---------------------------------------------------------------------------
# Capex fades down to D&A (starting point sheet, row 21 and the example in rows 29-32)
# ---------------------------------------------------------------------------

CAPEX_FADE_EXAMPLE = [0.304, 0.258, 0.212, 0.166, 0.12]        # starting point D32:H32


def test_capex_fade_matches_the_sheets_worked_example():
    # Capex 35% (starting point C30) and D&A 12% (C31): equal steps of 4.6 points down to 12%.
    assert v.fade_capex_pcts(0.35, 0.12, 5) == [close(x) for x in CAPEX_FADE_EXAMPLE]


def test_capex_already_below_da_stays_flat_like_adobes_row_21():
    adobe = STARTING_POINT_RATIOS
    result = v.fade_capex_pcts(adobe["capex_pct"], adobe["da_pct"], 5)       # 0.75% against D&A 3.44%
    assert result == [adobe["capex_pct"]] * 5                                # starting point D21:H21


def test_capex_equal_to_da_stays_flat():
    assert v.fade_capex_pcts(0.05, 0.05, 5) == [0.05] * 5


def test_capex_fade_reaches_da_in_the_last_year_whatever_the_length():
    for years in (1, 3, 10):
        assert v.fade_capex_pcts(0.40, 0.10, years)[-1] == close(0.10)


def test_starting_point_fades_a_high_capex_and_still_holds_margin_tax_and_da():
    heavy = dict(STARTING_POINT_RATIOS, capex_pct=0.35, da_pct=0.12)         # the sheet's example
    result = v.starting_point_assumptions(heavy, TERMINAL_GROWTH_RATE, 5)
    assert result["capex_pcts"] == [close(x) for x in CAPEX_FADE_EXAMPLE]
    assert result["da_pcts"] == [close(0.12)] * 5                            # D&A is still held flat
    assert result["operating_margins"] == [close(heavy["operating_margin"])] * 5
    assert result["wc_pcts"] == [pytest.approx(x, abs=1e-12) for x in WORKING_CAPITAL_FADE]


def test_convert_currency_multiplies_by_the_rate():
    assert v.convert_currency(1000, 0.10564258) == close(105.64258)     # 1,000 NOK at a rate of 0.1056
    assert v.convert_currency(1000, 1.0) == 1000                        # dollars stay dollars
    assert v.convert_currency(-50, 0.5) == -25                          # signs are kept


# ---------------------------------------------------------------------------
# Working capital fades to zero (starting point sheet, row 22)
# ---------------------------------------------------------------------------

def test_working_capital_fade_matches_the_starting_point_sheet():
    rates = v.fade_working_capital_pcts(STARTING_POINT_RATIOS["wc_pct"], 5)
    assert rates == [pytest.approx(x, abs=1e-12) for x in WORKING_CAPITAL_FADE]     # D22:H22


def test_an_inflow_and_an_outflow_both_fade_to_zero():
    assert v.fade_working_capital_pcts(0.10, 5) == [close(0.08), close(0.06), close(0.04), close(0.02), pytest.approx(0, abs=1e-12)]
    assert v.fade_working_capital_pcts(-0.15, 5) == [close(-0.12), close(-0.09), close(-0.06), close(-0.03), pytest.approx(0, abs=1e-12)]


def test_working_capital_of_zero_stays_zero():
    assert v.fade_working_capital_pcts(0.0, 5) == [0.0] * 5


def test_working_capital_reaches_zero_in_the_last_year_whatever_the_length():
    for years in (1, 3, 10):
        assert v.fade_working_capital_pcts(-0.15, years)[-1] == pytest.approx(0, abs=1e-12)


# ---------------------------------------------------------------------------
# Terminal value checks (valuation sheet, rows 30-32)
# ---------------------------------------------------------------------------

def test_terminal_value_share_matches_the_valuation_sheet():
    # PV of terminal value (valuation C19) over enterprise value (C20) gives C31 (70.0%).
    assert v.terminal_value_share(88114.971353505796, 125828.63291039423) == close(0.70027758639207904)


def test_wacc_minus_terminal_growth_matches_the_valuation_sheet():
    # WACC (valuation C8) minus terminal growth (C17) gives C32 (8.4 points).
    assert v.wacc_minus_terminal_growth(0.10926631869756551, 0.025) == close(0.084266318697565512)


def test_the_two_checks_agree_with_the_full_base_case_dcf():
    result = run_base_case()
    assert v.terminal_value_share(result["pv_of_terminal_value"], result["enterprise_value"]) == close(
        0.70027758639207904                                   # valuation C31
    )
    assert v.wacc_minus_terminal_growth(result["wacc"], TERMINAL_GROWTH_RATE) == close(
        0.084266318697565512                                  # valuation C32
    )


# ---------------------------------------------------------------------------
# Peers with a missing multiple (Multiples sheet, worked example rows 41-49: Coca-Cola's
# peers PepsiCo, Keurig Dr Pepper and Mondelez, with Keurig's P/E left blank on purpose)
# ---------------------------------------------------------------------------

COCA_COLA_EV_SALES = [2.434, 3.854, 2.663]              # D43:D45
COCA_COLA_EV_EBITDA = [12.472, 16.631, 14.749]          # E43:E45
COCA_COLA_PE = [18.50692, None, 21.381702]              # F43:F45 (F44 is blank)


def test_median_of_usable_multiples_matches_the_multiples_sheet_example():
    assert v.median_of_usable_multiples(COCA_COLA_EV_SALES, MINIMUM_PEERS) == close(2.663)       # D46
    assert v.median_of_usable_multiples(COCA_COLA_EV_EBITDA, MINIMUM_PEERS) == close(14.749)     # E46
    # The blank P/E is skipped: the median of PepsiCo and Mondelez only (F46, and F48 proves it).
    assert v.median_of_usable_multiples(COCA_COLA_PE, MINIMUM_PEERS) == close(19.944310999999999)


def test_the_count_of_usable_pes_matches_the_multiples_sheet_example():
    assert len(v.usable_multiples(COCA_COLA_PE)) == 2       # F47


def test_with_every_peer_usable_the_median_is_the_plain_median():
    # Adobe's peers: nothing is left out, so the answer is the old peer_median (Multiples D12:F12).
    assert v.median_of_usable_multiples(PEER_EV_SALES, MINIMUM_PEERS) == close(5.78)
    assert v.median_of_usable_multiples(PEER_PE, MINIMUM_PEERS) == close(26.85)


@pytest.mark.parametrize("unusable", [None, float("nan"), 0, -3.5])
def test_a_missing_zero_or_negative_multiple_is_left_out(unusable):
    assert v.usable_multiples([10, unusable, 12]) == [10, 12]


def test_fewer_peers_than_the_minimum_gives_no_median():
    assert v.median_of_usable_multiples([18.5, None, None], MINIMUM_PEERS) is None
    assert v.median_of_usable_multiples([None, None], MINIMUM_PEERS) is None
    assert v.median_of_usable_multiples([], MINIMUM_PEERS) is None


def test_exactly_the_minimum_number_of_peers_is_enough():
    assert v.median_of_usable_multiples([10, None, 12], MINIMUM_PEERS) == close(11)


def multiples_with_peers(
    ev_sales, ev_ebitda, pe, ps=PEER_PS, forward_pe=PEER_FORWARD_PE, forward_eps=ADOBE_FORWARD_EPS
):
    """Run the multiples for Adobe's own figures against the given peer multiples (P/S and forward P/E
    are Adobe's own columns, and its forward EPS, unless given)."""
    return v.run_multiples(
        revenue=BASE_REVENUE,
        ebit=ADOBE_EBIT,
        depreciation_and_amortisation=ADOBE_DA,
        net_income=ADOBE_NET_INCOME,
        net_debt_amount=v.net_debt(DEBT, CASH_AND_INVESTMENTS),
        shares=SHARES,
        peer_ev_sales=ev_sales,
        peer_ev_ebitda=ev_ebitda,
        peer_pe=pe,
        peer_ps=ps,
        forward_eps=forward_eps,
        peer_forward_pe=forward_pe,
        dcf_price=run_base_case()["implied_share_price"],
        minimum_peers=MINIMUM_PEERS,
    )


def test_run_multiples_skips_a_multiple_that_has_too_few_peers_and_uses_the_rest():
    result = multiples_with_peers(PEER_EV_SALES, PEER_EV_EBITDA, [26.85, None, None, None])
    assert result["median_pe"] is None and result["price_pe"] is None
    assert result["price_ev_sales"] == close(333.58309927360767)         # unchanged (H27)
    assert result["price_ev_ebitda"] == close(420.51859564164647)        # unchanged (H28)
    assert result["price_ps"] == close(286.03372881355932)               # unchanged (H30)
    assert result["price_forward_pe"] == close(390.59250000000003)       # unchanged (H31)
    # Four prices are left (286.03, 333.58, 390.59, 420.52): the middle is the average of the two in the middle.
    assert result["median_price"] == close((333.58309927360767 + 390.59250000000003) / 2)
    assert result["dcf_vs_multiples"] is not None


def test_run_multiples_with_only_two_prices_left_gives_their_average():
    result = multiples_with_peers(
        PEER_EV_SALES, PEER_EV_EBITDA, [26.85, None, None, None], ps=[None] * 4, forward_pe=[None] * 4
    )
    assert result["price_ps"] is None and result["median_ps"] is None and result["price_forward_pe"] is None
    assert result["median_price"] == close((333.58309927360767 + 420.51859564164647) / 2)


def test_a_multiple_with_too_few_ps_peers_is_left_out_but_the_other_three_prices_stay():
    result = multiples_with_peers(PEER_EV_SALES, PEER_EV_EBITDA, PEER_PE, ps=[6.56, None, None, None])
    assert result["price_ps"] is None
    # Prices left: 333.58, 390.59, 420.52, 463.54: the average of the two in the middle.
    assert result["median_price"] == close((390.59250000000003 + 420.51859564164647) / 2)


def test_run_multiples_with_no_usable_peers_at_all_gives_nothing_to_compare():
    result = multiples_with_peers([None, None], [None, -2.0], [0, None], ps=[None, 0], forward_pe=[None, -3.0])
    assert result["median_price"] is None and result["dcf_vs_multiples"] is None
    assert result["price_ev_sales"] is None and result["price_ev_ebitda"] is None and result["price_ps"] is None
    assert result["price_forward_pe"] is None


def test_a_peer_dropped_from_one_multiple_still_counts_in_the_others():
    # Keurig has no P/E here, but its EV/Sales and EV/EBITDA still count.
    result = multiples_with_peers(COCA_COLA_EV_SALES, COCA_COLA_EV_EBITDA, COCA_COLA_PE)
    assert result["median_ev_sales"] == close(2.663) and result["median_ev_ebitda"] == close(14.749)
    assert result["median_pe"] == close(19.944310999999999)


# ---------------------------------------------------------------------------
# Picking peers by size (not a cell in the Excel model: a screening rule, so the expected
# numbers are worked out by hand; see docs/model.md, "Suggesting peers")
# ---------------------------------------------------------------------------

def test_size_gap_is_the_same_whether_the_other_company_is_bigger_or_smaller():
    assert v.size_gap(100, 200) == close(2)
    assert v.size_gap(100, 50) == close(2)
    assert v.size_gap(100, 100) == close(1)


# Like Coca-Cola ($427bn) and some Yahoo candidates, market values in $ millions.
CANDIDATES = [
    {"ticker": "PEP", "market_cap": 200_000},       # 2.1 times smaller
    {"ticker": "MNST", "market_cap": 90_000},       # 4.7 times smaller
    {"ticker": "KDP", "market_cap": 49_000},        # 8.7 times smaller
    {"ticker": "COKE", "market_cap": 14_000},       # 30 times smaller: too small
    {"ticker": "GIANT", "market_cap": 5_000_000},   # 11.7 times bigger: too big
    {"ticker": "NONE", "market_cap": None},         # no market value at all
]


def test_closest_peers_keeps_only_those_within_the_size_gap_closest_first():
    chosen = v.closest_peers(427_000, CANDIDATES, biggest_size_gap=10, how_many=5)
    assert [peer["ticker"] for peer in chosen] == ["PEP", "MNST", "KDP"]


def test_closest_peers_returns_no_more_than_asked_for():
    chosen = v.closest_peers(427_000, CANDIDATES, biggest_size_gap=10, how_many=2)
    assert [peer["ticker"] for peer in chosen] == ["PEP", "MNST"]


def test_closest_peers_orders_by_how_many_times_bigger_or_smaller_not_by_which_side():
    # 70 is 1.43 times smaller than 100, but 130 is only 1.3 times bigger: the bigger one is closer.
    candidates = [{"ticker": "SMALL", "market_cap": 70}, {"ticker": "BIG", "market_cap": 130}]
    assert [peer["ticker"] for peer in v.closest_peers(100, candidates, 10, 5)] == ["BIG", "SMALL"]


def test_a_candidate_exactly_at_the_size_gap_is_still_included():
    assert v.closest_peers(100, [{"ticker": "EDGE", "market_cap": 1000}], 10, 5) == [
        {"ticker": "EDGE", "market_cap": 1000}
    ]


def test_closest_peers_with_nothing_suitable_gives_an_empty_list():
    assert v.closest_peers(5_000_000, [{"ticker": "TINY", "market_cap": 100}], 10, 5) == []
    assert v.closest_peers(100, [], 10, 5) == []


# ---------------------------------------------------------------------------
# An overview of the stock (Multiples sheet, "Adobe's overview", rows 52-64; the peers' margin
# median is G46 in the Coca-Cola worked example)
# ---------------------------------------------------------------------------

PRIOR_YEAR_REVENUE = 21505            # Inputs F11
INCOME_TAX = 1604                     # Inputs G25
INCOME_BEFORE_TAX = 8734              # Inputs G24
CAPEX = 179                           # Projection G14
CASH_FROM_WORKING_CAPITAL = 605       # Projection G16


def adobe_overview():
    return v.stock_overview(
        share_price=SHARE_PRICE, shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS,
        revenue=BASE_REVENUE, prior_year_revenue=PRIOR_YEAR_REVENUE, ebit=ADOBE_EBIT,
        depreciation_and_amortisation=ADOBE_DA, net_income=ADOBE_NET_INCOME,
        income_tax=INCOME_TAX, income_before_tax=INCOME_BEFORE_TAX, capex=CAPEX,
        cash_from_working_capital=CASH_FROM_WORKING_CAPITAL,
    )


def test_market_value_and_enterprise_value_match_the_multiples_sheet():
    assert v.market_value(SHARE_PRICE, SHARES) == close(103857.11)                          # C54
    net_debt_amount = v.net_debt(DEBT, CASH_AND_INVESTMENTS)
    assert v.market_enterprise_value(103857.11, net_debt_amount) == close(103472.11)        # C55


def test_operating_margin_and_revenue_growth_match_the_multiples_sheet():
    assert v.operating_margin(ADOBE_EBIT, BASE_REVENUE) == close(0.36627540073204595)       # C59
    assert v.revenue_growth(BASE_REVENUE, PRIOR_YEAR_REVENUE) == close(0.10527784236224136)  # C60


def test_last_year_free_cash_flow_matches_the_multiples_sheet_and_the_projection():
    tax_rate = INCOME_TAX / INCOME_BEFORE_TAX                                  # starting point C7
    assert v.last_year_free_cash_flow(ADOBE_EBIT, tax_rate, ADOBE_DA, CAPEX, CASH_FROM_WORKING_CAPITAL) == close(
        8351.1422028852758                                                     # C61, and Projection G18
    )


def test_the_whole_adobe_overview_matches_the_multiples_sheet():
    got = adobe_overview()
    assert got["market_value"] == close(103857.11)                              # C54
    assert got["enterprise_value"] == close(103472.11)                          # C55
    assert got["ev_sales"] == close(4.3532378307880011)                         # C56
    assert got["ev_ebitda"] == close(10.864354262914741)                        # C57
    assert got["pe"] == close(14.56621458625526)                                # C58
    assert got["ps"] == close(4.3694353990491814)                               # C66
    assert got["operating_margin"] == close(0.36627540073204595)                # C59
    assert got["revenue_growth"] == close(0.10527784236224136)                  # C60
    assert got["free_cash_flow"] == close(8351.1422028852758)                   # C61
    assert got["free_cash_flow_yield"] == close(0.080409922853478935)           # C62
    assert got["net_debt_to_ebitda"] == close(-0.040424191516169675)            # C63 (net cash)


def test_the_companys_own_forward_pe_is_the_share_price_over_next_years_eps():
    # Not a cell in the workbook (D75 there is Yahoo's own figure at today's price), so worked out by hand.
    with_estimate = v.stock_overview(
        share_price=SHARE_PRICE, shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS,
        revenue=BASE_REVENUE, prior_year_revenue=PRIOR_YEAR_REVENUE, ebit=ADOBE_EBIT,
        depreciation_and_amortisation=ADOBE_DA, net_income=ADOBE_NET_INCOME,
        income_tax=INCOME_TAX, income_before_tax=INCOME_BEFORE_TAX, capex=CAPEX,
        cash_from_working_capital=CASH_FROM_WORKING_CAPITAL, forward_eps=ADOBE_FORWARD_EPS,
    )
    assert with_estimate["forward_pe"] == close(251.47 / 27.41)
    assert adobe_overview()["forward_pe"] is None                 # no estimate given: nothing to divide by


def test_ratio_or_none_gives_none_when_the_bottom_is_zero_or_negative():
    assert v.ratio_or_none(10, 4) == close(2.5)
    assert v.ratio_or_none(10, 0) is None
    assert v.ratio_or_none(10, -3) is None
    assert v.ratio_or_none(10, None) is None


def test_a_loss_making_company_has_no_pe_and_no_ev_ebitda_but_still_a_margin():
    got = v.stock_overview(
        share_price=10, shares=100, debt=200, cash_and_investments=50, revenue=1000,
        prior_year_revenue=800, ebit=-90, depreciation_and_amortisation=30, net_income=-120,
        income_tax=0, income_before_tax=-130, capex=40, cash_from_working_capital=10,
    )
    assert got["pe"] is None                                    # net income below zero
    assert got["ev_ebitda"] is None                             # EBITDA is -60
    assert got["net_debt_to_ebitda"] is None
    assert got["free_cash_flow"] is None and got["free_cash_flow_yield"] is None   # no pre-tax profit, no tax rate
    assert got["operating_margin"] == close(-0.09)              # a loss still shows as a negative margin
    assert got["revenue_growth"] == close(0.25)
    assert got["ev_sales"] == close((1000 + 150) / 1000)        # enterprise value 1,150


def test_median_of_available_counts_negative_figures_and_skips_blanks():
    # The Coca-Cola peers' operating margins (Multiples G43:G45): median G46.
    assert v.median_of_available([0.16046, 0.18255, 0.14567], 2) == close(0.16046)
    assert v.median_of_available([0.16046, None, 0.14567], 2) == close(0.153065)
    assert v.median_of_available([0.2, -0.2, 0.1], 2) == close(0.1)           # the loss-maker counts
    assert v.median_of_available([float("nan"), 0.2, 0.1], 2) == close(0.15)


def test_median_of_available_gives_none_with_too_few_figures():
    assert v.median_of_available([0.16, None, None], 2) is None
    assert v.median_of_available([], 2) is None


# ---------------------------------------------------------------------------
# Every step of the WACC (WACC sheet, rows 8-29)
# ---------------------------------------------------------------------------

def adobe_wacc_breakdown():
    return v.wacc_breakdown(
        share_price=SHARE_PRICE, shares=SHARES, debt=DEBT, risk_free_rate=RISK_FREE_RATE, beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, tax_rate=TAX_RATE,
    )


def test_capital_weights_match_the_wacc_sheet():
    weight_of_equity, weight_of_debt = v.capital_weights(SHARE_PRICE, SHARES, DEBT)
    assert weight_of_equity == close(0.94357987595022708)         # WACC C24
    assert weight_of_debt == close(0.056420124049772903)          # WACC C25
    assert weight_of_equity + weight_of_debt == close(1)          # WACC C26 (the check cell)


def test_a_company_with_no_debt_is_all_equity():
    assert v.capital_weights(100, 50, 0) == (1.0, 0.0)


def test_the_wacc_breakdown_matches_every_step_of_the_wacc_sheet():
    got = adobe_wacc_breakdown()
    assert got["cost_of_equity"] == close(0.113758)                       # C11
    assert got["after_tax_cost_of_debt"] == close(0.034146666666666672)   # C16
    assert got["market_value_of_equity"] == close(103857.11)              # C21
    assert got["debt"] == 6210                                            # C22
    assert got["weight_of_equity"] == close(0.94357987595022708)          # C24
    assert got["weight_of_debt"] == close(0.056420124049772903)           # C25
    assert got["wacc"] == close(0.10926631869756551)                      # C29


def test_the_breakdowns_wacc_is_the_wacc_the_dcf_uses():
    assert adobe_wacc_breakdown()["wacc"] == close(run_base_case()["wacc"])


# ---------------------------------------------------------------------------
# Warnings about the peers (not cells in the Excel model: screening rules, so the expected numbers
# are worked out by hand; see docs/model.md, "Warnings about the peers")
# ---------------------------------------------------------------------------

# Three peers like First Solar's, as Yahoo showed them on 18 Nov 2026 (NXT, ENPH, RUN).
SOLAR_PEERS = {
    "peer_tickers": ["NXT", "ENPH", "RUN"],
    "peer_ev_sales": [2.8, 2.2, 4.7],
    "peer_ev_ebitda": [14.3, 31.9, 18.0],
    "peer_pe": [19.8, 34.3, 3.9],
    "peer_ps": [3.0, 2.5, 3.5],           # made-up values, close together, so P/S flags nothing in these tests
    "peer_forward_pe": [15.0, 14.0, 16.0],    # likewise for the forward P/E
    "peer_operating_margin": [0.186, 0.006, 0.063],
}
DEPRESSED_MARGIN = 0.05               # assumptions.DEPRESSED_PEER_MARGIN
OUTLIER_FACTOR = 3                    # assumptions.PEER_OUTLIER_FACTOR


def test_margin_gap_is_the_company_margin_minus_the_peer_median():
    # Peers' margins 18.6%, 0.6%, 6.3% have a median of 6.3%; First Solar's 30.6% is 24.3 points above.
    assert v.margin_gap(0.306, SOLAR_PEERS["peer_operating_margin"], 2) == close(0.243)


def test_margin_gap_is_negative_when_the_company_earns_less_than_its_peers():
    assert v.margin_gap(0.278, [0.382, 0.324, 0.341, 0.352, 0.366], 2) == close(0.278 - 0.352)    # like Pfizer


def test_margin_gap_gives_none_without_a_company_margin_or_enough_peer_margins():
    assert v.margin_gap(None, [0.1, 0.2], 2) is None
    assert v.margin_gap(0.3, [0.1, None], 2) is None
    assert v.margin_gap(0.3, [], 2) is None


def test_a_multiple_far_above_or_below_the_rest_is_an_outlier():
    assert v.is_outlier(139.2, 37.8, OUTLIER_FACTOR)                  # like Merck's P/E: over 3 times
    assert v.is_outlier(3.9, 19.8, OUTLIER_FACTOR)                    # like Sunrun's P/E: under a third
    assert not v.is_outlier(31.9, 18.0, OUTLIER_FACTOR)               # Enphase's EV/EBITDA is not 3 times


def test_exactly_the_outlier_factor_is_not_an_outlier():
    assert not v.is_outlier(30, 10, 3) and not v.is_outlier(10 / 3, 10, 3)
    assert v.is_outlier(30.01, 10, 3) and v.is_outlier(3.3, 10, 3)


def test_a_multiple_that_cannot_be_judged_is_not_an_outlier():
    assert not v.is_outlier(None, 20, OUTLIER_FACTOR)
    assert not v.is_outlier(-5, 20, OUTLIER_FACTOR)
    assert not v.is_outlier(100, None, OUTLIER_FACTOR)                # nothing to compare with


def test_flag_peers_finds_the_distorted_solar_peers():
    flags = v.flag_peers(SOLAR_PEERS, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2)
    # Enphase: margin 0.6% is under 5%. Sunrun: P/E of 3.9 is under a third of the peers' middle, 19.8.
    assert flags == [[], ["low_margin"], ["pe"]]


def test_flag_peers_finds_synopsys_in_adobes_peers_and_nothing_else():
    flags = v.flag_peers(
        {
            "peer_tickers": ["ADSK", "INTU", "CRM", "SNPS"], "peer_ev_sales": [6.71, 4.35, 4.85, 10.19],
            "peer_ev_ebitda": [22.94, 13.45, 12.63, 26.18], "peer_pe": [32.73, 20.72, 20.97, 82.62],
            "peer_ps": PEER_PS, "peer_forward_pe": PEER_FORWARD_PE,
            "peer_operating_margin": [0.281, 0.288, 0.215, 0.110],
        },
        DEPRESSED_MARGIN, OUTLIER_FACTOR, 2,
    )
    assert flags == [[], [], [], ["pe"]]            # Synopsys's 82.6x is 3.9 times the others' 21.0


def test_a_margin_of_exactly_the_depressed_level_is_not_flagged_and_a_loss_is():
    peers = dict(SOLAR_PEERS, peer_operating_margin=[0.05, -0.25, None])
    flags = v.flag_peers(peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2)
    assert "low_margin" not in flags[0]               # exactly 5%
    assert "low_margin" in flags[1]                   # a loss is depressed earnings
    assert "low_margin" not in flags[2]               # no margin: nothing to say


def test_a_peer_can_be_flagged_for_several_reasons():
    peers = {
        "peer_tickers": ["A", "B", "C"], "peer_ev_sales": [2.0, 2.0, 2.0], "peer_ev_ebitda": [10.0, 10.0, 90.0],
        "peer_pe": [20.0, 20.0, 200.0], "peer_ps": [3.0, 3.0, 3.0], "peer_forward_pe": [15.0, 15.0, 15.0],
        "peer_operating_margin": [0.2, 0.2, 0.01],
    }
    assert v.flag_peers(peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2)[2] == ["low_margin", "ev_ebitda", "pe"]


def test_one_extreme_peer_does_not_make_a_normal_peer_look_odd():
    # Pfizer's peers on 18 Nov 2026. Against the middle of the OTHERS, Bristol-Myers's P/E of 13.2 looked
    # far below 49.1, because Merck's 139.2 had dragged that middle up. Against the middle of all the
    # peers (37.8) only Merck is an outlier.
    pfizers_peers = {
        "peer_tickers": ["GILD", "BMY", "AMGN", "MRK", "ABBV"], "peer_ev_sales": [7.4, 3.1, 7.2, 5.7, 8.7],
        "peer_ev_ebitda": [15.5, 8.4, 15.9, 13.0, 18.1], "peer_pe": [None, 13.2, 26.5, 139.2, 49.1],
        "peer_ps": [6.0, 3.0, 5.5, 4.5, 5.0],           # made-up values, close together
        "peer_forward_pe": [12.0, 10.0, 14.0, 13.0, 15.0],
        "peer_operating_margin": [0.382, 0.324, 0.341, 0.352, 0.366],
    }
    flags = v.flag_peers(pfizers_peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2)
    assert flags == [[], [], [], ["pe"], []]


def test_a_peer_with_a_price_to_sales_far_from_the_rest_is_flagged_ps():
    peers = dict(SOLAR_PEERS, peer_ps=[3.0, 3.0, 12.0])               # 12 is 4 times the middle, 3
    assert v.flag_peers(peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2) == [[], ["low_margin"], ["pe", "ps"]]


def test_a_peer_with_a_forward_pe_far_from_the_rest_is_flagged_forward_pe():
    peers = dict(SOLAR_PEERS, peer_forward_pe=[15.0, 14.0, 60.0])     # 60 is over 3 times the middle, 15
    assert v.flag_peers(peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2) == [[], ["low_margin"], ["pe", "forward_pe"]]


def test_a_multiple_with_too_few_usable_peers_is_not_judged():
    peers = dict(SOLAR_PEERS, peer_pe=[None, None, 3.9])               # only one usable P/E: no middle to compare with
    assert "pe" not in v.flag_peers(peers, DEPRESSED_MARGIN, OUTLIER_FACTOR, 2)[2]


# ---------------------------------------------------------------------------
# Year-by-year ratios for the history (workbook: `history` sheet, rows 8-18, Adobe FY2022-FY2025)
# ---------------------------------------------------------------------------

HISTORY_REVENUE = [17606, 19409, 21505, 23769]          # history C8:F8
HISTORY_OPERATING_INCOME = [6098, 6650, 7741, 8706]     # C9:F9
HISTORY_FREE_CASH_FLOW = [7396, 6942, 7873, 9852]       # C11:F11
HISTORY_SHARES = [471, 459, 450, 427]                   # C12:F12


def test_yearly_revenue_growth_matches_the_history_sheet():
    got = v.yearly_growth(HISTORY_REVENUE)
    assert got[0] is None                                  # C15: n/a, no year before
    assert got[1:] == [close(0.10240826990798602), close(0.10799113813179462), close(0.10527784236224136)]   # D15:F15


def test_the_operating_margin_by_year_matches_the_history_sheet():
    assert v.ratios_by_year(HISTORY_OPERATING_INCOME, HISTORY_REVENUE) == [
        close(0.34635919572872886), close(0.3426245556185275), close(0.35996279934898862), close(0.36627540073204595),
    ]                                                      # C16:F16


def test_the_free_cash_flow_margin_by_year_matches_the_history_sheet():
    assert v.ratios_by_year(HISTORY_FREE_CASH_FLOW, HISTORY_REVENUE) == [
        close(0.42008406225150519), close(0.35766912257200267), close(0.36610090676586843), close(0.41448946106272877),
    ]                                                      # C17:F17


def test_the_yearly_change_in_shares_matches_the_history_sheet():
    got = v.yearly_growth(HISTORY_SHARES)
    assert got[0] is None                                  # C18: n/a
    assert got[1:] == [close(-0.025477707006369421), close(-0.019607843137254943), close(-0.051111111111111107)]   # D18:F18


def test_a_missing_year_gives_none_for_that_year_and_the_next_growth():
    assert v.yearly_growth([100, None, 120, 132]) == [None, None, None, close(0.1)]


def test_growth_from_a_year_with_no_revenue_is_none():
    assert v.yearly_growth([0, 50, 60]) == [None, None, close(0.2)]
    assert v.yearly_growth([-10, 50]) == [None, None]


def test_a_loss_is_a_negative_margin_but_no_revenue_gives_none():
    # First Solar's FY2022: an operating loss on revenue is a negative margin, which is real information.
    assert v.ratios_by_year([-281, 886], [2619, 3319]) == [close(-281 / 2619), close(886 / 3319)]
    assert v.ratios_by_year([5, None, 7], [10, 20, 0]) == [close(0.5), None, None]


# ---------------------------------------------------------------------------
# Is the latest year typical? (workbook: `history` sheet, C20:C22, Adobe)
# ---------------------------------------------------------------------------

ADOBE_OPERATING_MARGINS = [0.34635919572872886, 0.3426245556185275, 0.35996279934898862, 0.36627540073204595]    # history C16:F16
MINIMUM_HISTORY_YEARS = 3             # assumptions.MINIMUM_HISTORY_YEARS


def test_the_history_check_matches_the_history_sheet():
    got = v.history_check(ADOBE_OPERATING_MARGINS, MINIMUM_HISTORY_YEARS)
    assert got["latest"] == close(0.36627540073204595)                         # F16
    assert got["earlier_average"] == close(0.34964885023208164)                # C20
    assert got["gap"] * 100 == close(1.662655049996431)                        # C21, in points
    assert got["swing"] * 100 == close(2.3650845113518448)                     # C22, in points


def test_the_history_check_for_first_solar_by_hand():
    got = v.history_check([-0.107, 0.267, 0.331, 0.306], MINIMUM_HISTORY_YEARS)
    assert got["earlier_average"] == close((-0.107 + 0.267 + 0.331) / 3)       # 16.37%
    assert got["gap"] == close(0.306 - (-0.107 + 0.267 + 0.331) / 3)           # 14.2 points above
    assert got["swing"] == close(0.331 - (-0.107))                             # 43.8 points


def test_the_history_check_gives_a_negative_gap_when_the_latest_year_is_below_the_rest():
    assert v.history_check([0.04, 0.031, 0.028, -0.049], MINIMUM_HISTORY_YEARS)["gap"] == close(-0.049 - 0.033)


def test_years_without_a_figure_are_ignored():
    got = v.history_check([0.10, None, 0.20, 0.30], MINIMUM_HISTORY_YEARS)
    assert got["earlier_average"] == close(0.15) and got["gap"] == close(0.15)


def test_the_history_check_needs_the_minimum_number_of_years():
    assert v.history_check([0.1, 0.2], MINIMUM_HISTORY_YEARS) is None           # two years: too few
    assert v.history_check([0.1, 0.2, 0.3], MINIMUM_HISTORY_YEARS) is not None  # exactly three is enough
    assert v.history_check([0.1, None, None, 0.3], MINIMUM_HISTORY_YEARS) is None


def test_the_history_check_needs_a_latest_figure():
    assert v.history_check([0.1, 0.2, 0.3, None], MINIMUM_HISTORY_YEARS) is None
    assert v.history_check([], MINIMUM_HISTORY_YEARS) is None


# ---------------------------------------------------------------------------
# The reverse DCF (workbook: `reverse dcf` sheet; Goal Seek results in C41:D42)
# ---------------------------------------------------------------------------

SEARCH_RANGE = 0.5                    # assumptions.REVERSE_DCF_SEARCH_RANGE
SEARCH_TOLERANCE = 1e-9               # assumptions.REVERSE_DCF_TOLERANCE


def adobe_dcf_inputs():
    """The inputs of the base-case DCF as the page builds them, in the shape run_full_dcf takes."""
    return dict(
        base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS,
        tax_rate=TAX_RATE, da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS,
        risk_free_rate=RISK_FREE_RATE, beta=BETA, equity_risk_premium=EQUITY_RISK_PREMIUM,
        pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, share_price=SHARE_PRICE, shares=SHARES, debt=DEBT,
        cash_and_investments=CASH_AND_INVESTMENTS,
    )


def adobe_reverse_dcf(market_price=SHARE_PRICE, wacc_override=None):
    return v.reverse_dcf(
        adobe_dcf_inputs(), market_price, TERMINAL_GROWTH_RATE, wacc_override, SEARCH_RANGE, SEARCH_TOLERANCE
    )


def test_the_solver_finds_where_a_rising_function_reaches_the_target():
    assert v.solve_for_target(lambda x: 2 * x + 1, 7, -10, 10, 1e-9) == pytest.approx(3.0, abs=1e-8)


def test_the_solver_also_works_for_a_falling_function():
    assert v.solve_for_target(lambda x: 10 - x, 4, -10, 10, 1e-9) == pytest.approx(6.0, abs=1e-8)


def test_the_solver_gives_none_when_the_target_is_out_of_reach():
    assert v.solve_for_target(lambda x: x, 50, -10, 10, 1e-9) is None          # too high
    assert v.solve_for_target(lambda x: x, -50, -10, 10, 1e-9) is None         # too low


def test_the_solver_finds_a_target_at_the_edge_of_the_range():
    assert v.solve_for_target(lambda x: x, 10, -10, 10, 1e-9) == pytest.approx(10, abs=1e-8)


def test_the_reverse_dcf_margin_matches_the_reverse_dcf_sheets_goal_seek():
    margin = adobe_reverse_dcf()["margin"]
    assert margin["shift"] * 100 == pytest.approx(-7.463986711549321, abs=1e-5)                # C41, in points
    assert margin["model_average"] == pytest.approx(0.37650000000000006)                       # C38
    assert margin["implied_average"] == pytest.approx(0.30186013288450703, abs=1e-7)           # D41


def test_the_reverse_dcf_growth_matches_the_reverse_dcf_sheets_goal_seek():
    growth = adobe_reverse_dcf()["growth"]
    assert growth["shift"] * 100 == pytest.approx(-4.752290554834703, abs=1e-5)                # C42, in points
    assert growth["model_average"] == pytest.approx(0.081)                                     # D38
    assert growth["implied_average"] == pytest.approx(0.033477094451653, abs=1e-7)             # D42


def test_the_price_at_the_implied_shift_is_the_market_price():
    answers = adobe_reverse_dcf()
    for inputs_key, name in (("operating_margins", "margin"), ("growth_rates", "growth")):
        changed = dict(adobe_dcf_inputs())
        changed[inputs_key] = v.shift_rates(changed[inputs_key], answers[name]["shift"])
        price = v.run_full_dcf(**changed, terminal_growth_rate=TERMINAL_GROWTH_RATE)["implied_share_price"]
        assert price == pytest.approx(SHARE_PRICE, abs=1e-5)


def test_at_the_dcf_price_the_implied_shift_is_zero():
    # The market price equal to the model's own price (valuation C26) needs no shift at all.
    answers = adobe_reverse_dcf(market_price=305.60201673218938)
    assert answers["margin"]["shift"] == pytest.approx(0, abs=1e-7)
    assert answers["growth"]["shift"] == pytest.approx(0, abs=1e-7)


def test_a_market_price_above_the_dcf_implies_a_higher_margin_and_growth():
    answers = adobe_reverse_dcf(market_price=400)
    assert answers["margin"]["shift"] > 0 and answers["growth"]["shift"] > 0
    assert answers["margin"]["implied_average"] > answers["margin"]["model_average"]


def test_a_price_no_margin_or_growth_can_reach_gives_no_answer():
    answers = adobe_reverse_dcf(market_price=1e9)
    assert answers["margin"] is None and answers["growth"] is None


def test_the_reverse_dcf_uses_a_wacc_the_reader_set():
    own = adobe_reverse_dcf()["margin"]["shift"]
    higher = adobe_reverse_dcf(wacc_override=0.13)["margin"]["shift"]     # a higher discount rate needs a higher margin
    assert higher > own
    changed = dict(adobe_dcf_inputs())
    changed["operating_margins"] = v.shift_rates(changed["operating_margins"], higher)
    price = v.run_full_dcf(**changed, terminal_growth_rate=TERMINAL_GROWTH_RATE, wacc_override=0.13)["implied_share_price"]
    assert price == pytest.approx(SHARE_PRICE, abs=1e-5)


# ---------------------------------------------------------------------------
# Price at different margins and growth (workbook: `reverse dcf` sheet, spot check in C55:E60)
# ---------------------------------------------------------------------------

MARGIN_SHIFTS = [-0.10, -0.05, 0.0, 0.05, 0.10]       # assumptions.MARGIN_GROWTH_TABLE_MARGIN_SHIFTS
GROWTH_SHIFTS = [-0.04, -0.02, 0.0, 0.02, 0.04]       # assumptions.MARGIN_GROWTH_TABLE_GROWTH_SHIFTS


def adobe_margin_growth_table(wacc_override=None):
    return v.margin_growth_table(adobe_dcf_inputs(), TERMINAL_GROWTH_RATE, wacc_override, MARGIN_SHIFTS, GROWTH_SHIFTS)


def price_in_table(table, margin_shift, growth_shift):
    return table["prices"][table["margin_shifts"].index(margin_shift)][table["growth_shifts"].index(growth_shift)]


def test_the_table_matches_the_six_spot_checks_read_from_the_reverse_dcf_sheet():
    table = adobe_margin_growth_table()
    # (margin shift, growth shift, price read from C36 at those shifts), reverse dcf C55:E60.
    for margin, growth, excel_price in (
        (0.0, 0.0, 305.60201673218899),         # row 55: the base case
        (-0.10, -0.04, 197.87449572381999),     # row 56
        (-0.10, 0.04, 273.484977798768),        # row 57
        (0.10, -0.04, 321.01922006390203),      # row 58
        (0.10, 0.04, 443.66697615246102),       # row 59
        (0.05, 0.02, 370.48811419488402),       # row 60
    ):
        assert price_in_table(table, margin, growth) == pytest.approx(excel_price, abs=1e-6)


def test_the_middle_of_the_table_is_the_dcfs_own_price():
    assert price_in_table(adobe_margin_growth_table(), 0.0, 0.0) == close(run_base_case()["implied_share_price"])


def test_the_table_has_a_row_per_margin_shift_and_a_column_per_growth_shift():
    table = adobe_margin_growth_table()
    assert len(table["prices"]) == 5 and all(len(row) == 5 for row in table["prices"])
    assert table["margin_shifts"] == MARGIN_SHIFTS and table["growth_shifts"] == GROWTH_SHIFTS


def test_the_prices_rise_with_the_margin_down_a_column_and_with_growth_along_a_row():
    prices = adobe_margin_growth_table()["prices"]
    for row in prices:
        assert row == sorted(row)                                   # more growth, higher price
    for column in zip(*prices):
        assert list(column) == sorted(column)                       # more margin, higher price


def test_the_averages_are_the_models_plus_each_shift():
    table = adobe_margin_growth_table()
    assert table["margin_averages"] == [close(0.3765 + shift) for shift in MARGIN_SHIFTS]         # reverse dcf C38 plus the shift
    assert table["growth_averages"] == [close(0.081 + shift) for shift in GROWTH_SHIFTS]          # D38 plus the shift


def test_the_table_uses_a_wacc_the_reader_set():
    own = price_in_table(adobe_margin_growth_table(), 0.0, 0.0)
    set_by_reader = price_in_table(adobe_margin_growth_table(wacc_override=0.13), 0.0, 0.0)
    assert set_by_reader < own                                     # a higher discount rate gives a lower price
    assert set_by_reader == close(
        v.run_full_dcf(**adobe_dcf_inputs(), terminal_growth_rate=TERMINAL_GROWTH_RATE, wacc_override=0.13)["implied_share_price"]
    )


def test_the_table_leaves_the_inputs_it_was_given_alone():
    inputs = adobe_dcf_inputs()
    before = (list(inputs["operating_margins"]), list(inputs["growth_rates"]))
    v.margin_growth_table(inputs, TERMINAL_GROWTH_RATE, None, MARGIN_SHIFTS, GROWTH_SHIFTS)
    assert (inputs["operating_margins"], inputs["growth_rates"]) == before


# ---------------------------------------------------------------------------
# Scenarios (workbook: `scenarios` sheet, Adobe: bear -5 / -2 pts, base 0 / 0, bull +5 / +2, weights 25/50/25)
# ---------------------------------------------------------------------------

SCENARIO_TOLERANCE = 1e-9                       # assumptions.SCENARIO_PROBABILITY_TOLERANCE


def adobe_scenarios(
    margin_shifts=(-0.05, 0.0, 0.05), growth_shifts=(-0.02, 0.0, 0.02), probabilities=(0.25, 0.5, 0.25),
    wacc_override=None, market_price=SHARE_PRICE,
):
    return v.run_scenarios(
        adobe_dcf_inputs(), TERMINAL_GROWTH_RATE, wacc_override, list(margin_shifts), list(growth_shifts),
        list(probabilities), market_price, SCENARIO_TOLERANCE,
    )


def test_the_three_scenario_prices_match_the_scenarios_sheet():
    bear, base, bull = adobe_scenarios()["prices"]
    assert bear == pytest.approx(248.28867196312052, abs=1e-6)          # scenarios C19
    assert base == pytest.approx(305.60201673218938, abs=1e-6)          # D19
    assert bull == pytest.approx(370.48811419488419, abs=1e-6)          # E19


def test_the_upsides_match_the_scenarios_sheet():
    bear, base, bull = adobe_scenarios()["upsides"]
    assert bear == pytest.approx(-0.012650924710221778, abs=1e-9)       # C20
    assert base == pytest.approx(0.2152623244609273, abs=1e-9)          # D20
    assert bull == pytest.approx(0.47328951443466094, abs=1e-9)         # E20


def test_the_probability_weighted_price_matches_the_scenarios_sheet():
    result = adobe_scenarios()
    assert result["weighted_price"] == pytest.approx(307.49520490559587, abs=1e-6)       # C21
    assert result["weighted_vs_market"] == pytest.approx(0.22279080966157339, abs=1e-9)  # C22


def test_the_base_scenario_is_the_dcfs_own_price():
    assert adobe_scenarios()["prices"][1] == close(run_base_case()["implied_share_price"])     # the sheet's check C24


def test_the_scenario_prices_agree_with_the_margin_and_growth_table():
    table = adobe_margin_growth_table()
    bear, base, bull = adobe_scenarios()["prices"]
    assert bear == close(price_in_table(table, -0.05, -0.02))
    assert bull == close(price_in_table(table, 0.05, 0.02))


def test_the_weighted_price_is_the_probabilities_times_the_prices():
    result = adobe_scenarios(probabilities=(0.2, 0.5, 0.3))
    bear, base, bull = result["prices"]
    assert result["weighted_price"] == close(0.2 * bear + 0.5 * base + 0.3 * bull)


def test_all_the_weight_on_one_scenario_gives_that_scenarios_price():
    result = adobe_scenarios(probabilities=(0.0, 0.0, 1.0))
    assert result["weighted_price"] == close(result["prices"][2])


def test_probabilities_that_do_not_add_to_one_are_refused_in_plain_words():
    with pytest.raises(ValueError, match="add up to 100%, not 90.0%"):
        adobe_scenarios(probabilities=(0.25, 0.4, 0.25))


def test_probabilities_that_only_differ_by_rounding_noise_are_accepted():
    assert 0.06 + 0.57 + 0.37 != 1                                     # the computer's arithmetic is not exact
    adobe_scenarios(probabilities=(0.06, 0.57, 0.37))


def test_scenarios_need_one_of_each_input_per_scenario():
    with pytest.raises(ValueError, match="Every scenario needs"):
        adobe_scenarios(margin_shifts=(-0.05, 0.0), probabilities=(0.25, 0.5, 0.25))


def test_scenarios_use_a_wacc_the_reader_set():
    own = adobe_scenarios()["weighted_price"]
    higher = adobe_scenarios(wacc_override=0.13)["weighted_price"]
    assert higher < own


def test_the_scenarios_leave_the_inputs_they_were_given_alone():
    inputs = adobe_dcf_inputs()
    before = (list(inputs["operating_margins"]), list(inputs["growth_rates"]))
    v.run_scenarios(inputs, TERMINAL_GROWTH_RATE, None, [-0.05, 0, 0.05], [-0.02, 0, 0.02], [0.25, 0.5, 0.25], SHARE_PRICE, SCENARIO_TOLERANCE)
    assert (inputs["operating_margins"], inputs["growth_rates"]) == before


# ---------------------------------------------------------------------------
# The tax rate used and the adjusted beta (workbook: `starting point` rows 68-84, Pfizer FY2025)
# ---------------------------------------------------------------------------

NORMAL_TAX_RATE = 0.21                          # starting point C72; assumptions.NORMAL_TAX_RATE
BETA_WEIGHT_ON_OBSERVED = 2 / 3                 # starting point C77
MARKET_BETA = 1.0                               # starting point C78


def test_a_negative_tax_rate_is_replaced_by_the_normal_rate_as_in_the_sheet():
    last_year = -266 / 7520                                                   # C71: -3.54%, Pfizer
    assert v.tax_rate_used(last_year, NORMAL_TAX_RATE) == close(0.21)         # C73
    assert last_year == close(-0.035372340425531917)


def test_a_positive_tax_rate_is_used_as_it_is_as_in_the_sheet():
    assert v.tax_rate_used(1200 / 6000, NORMAL_TAX_RATE) == close(0.2)        # D73


def test_a_tax_rate_of_exactly_zero_is_used_as_it_is():
    assert v.tax_rate_used(0.0, NORMAL_TAX_RATE) == 0.0


# The tax ceiling (workbook: `starting point` rows 122-131; analyst review fix, 10 Dec 2026). Aker BP and Intel, FY2025.
PETROLEUM_TAX_CEILINGS = {"Norway": 0.78}                                       # C127
PETROLEUM_INDUSTRIES = ("Oil & Gas E&P", "Oil & Gas Integrated")
TAX_CEILING = 0.3613                                                            # C128


def test_the_ceiling_values_match_assumptions():
    import assumptions
    assert assumptions.PETROLEUM_TAX_CEILINGS == PETROLEUM_TAX_CEILINGS
    assert assumptions.PETROLEUM_INDUSTRIES == PETROLEUM_INDUSTRIES
    assert assumptions.TAX_CEILING == TAX_CEILING


def ceiling_for(country, industry):
    return v.tax_ceiling(country, industry, PETROLEUM_TAX_CEILINGS, PETROLEUM_INDUSTRIES, TAX_CEILING)


def test_aker_bps_97_percent_tax_rate_is_capped_at_norways_petroleum_rate_as_in_the_sheet():
    last_year = 4474.8 / 4607.1                                                 # C125: 97.13%
    assert last_year == close(0.9712834537995702)
    ceiling = ceiling_for("Norway", "Oil & Gas E&P")                            # C130
    assert ceiling == 0.78
    assert v.tax_rate_used(last_year, NORMAL_TAX_RATE, ceiling) == close(0.78)  # C131


def test_intels_98_percent_tax_rate_is_capped_at_the_highest_oecd_rate_as_in_the_sheet():
    last_year = 1531 / 1557                                                     # D125: 98.33%
    ceiling = ceiling_for("United States", "Semiconductors")                    # D130
    assert v.tax_rate_used(last_year, NORMAL_TAX_RATE, ceiling) == close(0.3613)  # D131


def test_a_rate_under_the_ceiling_is_used_as_it_is_as_in_the_sheets_first_check():
    rate = v.tax_rate_used(1200 / 4607.1, NORMAL_TAX_RATE, 0.78)
    assert rate == close(1200 / 4607.1) and round(rate, 4) == 0.2605


def test_a_negative_rate_still_becomes_the_normal_rate_under_a_ceiling_as_in_the_sheets_second_check():
    assert v.tax_rate_used(-50 / 1557, NORMAL_TAX_RATE, TAX_CEILING) == close(0.21)


@pytest.mark.parametrize("country, industry, expected", [
    ("Norway", "Oil & Gas E&P", 0.78),
    ("Norway", "Oil & Gas Integrated", 0.78),           # Equinor
    ("Norway", "Packaged Foods", TAX_CEILING),          # Orkla: Norway's petroleum tax is for oil and gas only
    ("United States", "Oil & Gas Integrated", TAX_CEILING),   # Chevron: no US petroleum tax in the table
    (None, None, TAX_CEILING),                          # nothing known: the general ceiling
])
def test_the_ceiling_depends_on_country_and_industry(country, industry, expected):
    assert ceiling_for(country, industry) == expected


def test_without_a_ceiling_the_tax_rate_is_as_before():
    assert v.tax_rate_used(0.9713, NORMAL_TAX_RATE) == 0.9713


# The cost of debt floor and the beta range (workbook: `starting point` rows 133-146; analyst review fix, 10 Dec 2026).
LOWEST_CREDIT_SPREAD = 0.0040                     # C137, Damodaran Aaa/AAA, Jan 2026
BETA_FLOOR, BETA_CEILING = 0.24, 1.69             # C144, C145, Damodaran Utility (General) and Software (Internet)
RISK_FREE_RATE = 0.0529                           # C35


def test_the_debt_and_beta_limits_match_assumptions():
    import assumptions
    assert assumptions.LOWEST_CREDIT_SPREAD == LOWEST_CREDIT_SPREAD
    assert (assumptions.BETA_FLOOR, assumptions.BETA_CEILING) == (BETA_FLOOR, BETA_CEILING)


def test_aker_bps_cost_of_debt_is_lifted_to_the_floor_as_in_the_sheet():
    estimate = v.estimate_pre_tax_cost_of_debt(30.2, 8665.8)                  # C136: 0.35%
    assert round(estimate, 4) == 0.0035
    floor = v.fallback_pre_tax_cost_of_debt(RISK_FREE_RATE, LOWEST_CREDIT_SPREAD)   # C138
    assert floor == close(0.0569)
    assert v.floored_cost_of_debt(estimate, floor) == close(0.0569)           # C139


def test_coca_colas_old_low_coupons_are_lifted_to_the_floor_as_in_the_sheet():
    estimate = v.estimate_pre_tax_cost_of_debt(1654, 45492)                   # D136: 3.64%
    assert round(estimate, 4) == 0.0364
    assert v.floored_cost_of_debt(estimate, 0.0569) == close(0.0569)          # D139


def test_a_cost_of_debt_above_the_floor_is_kept_as_in_the_sheets_first_check():
    assert round(v.floored_cost_of_debt(700 / 8665.8, 0.0569), 4) == 0.0808


def test_equinors_negative_beta_is_held_at_the_lowest_industry_beta_as_in_the_sheet():
    adjusted = v.adjusted_beta(-0.597, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA)  # C143
    assert round(adjusted, 4) == -0.0647
    assert v.keep_within(adjusted, BETA_FLOOR, BETA_CEILING) == 0.24          # C146


def test_nvidias_high_beta_is_held_at_the_highest_industry_beta_as_in_the_sheet():
    adjusted = v.adjusted_beta(2.318, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA)   # D143
    assert round(adjusted, 4) == 1.8787
    assert v.keep_within(adjusted, BETA_FLOOR, BETA_CEILING) == 1.69          # D146


def test_a_beta_inside_the_range_is_kept_as_in_the_sheets_second_check():
    adjusted = v.adjusted_beta(1.2, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA)
    assert v.keep_within(adjusted, BETA_FLOOR, BETA_CEILING) == close(1.1333333333333333)


def test_the_adjusted_beta_matches_the_sheet():
    assert v.adjusted_beta(0.297, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA) == close(0.53133333333333332)       # C79


def test_the_cost_of_equity_with_each_beta_matches_the_sheet():
    risk_free, premium = 0.0529, 0.0441                                       # C80, C81
    observed = v.cost_of_equity(risk_free, 0.297, premium)
    adjusted = v.cost_of_equity(risk_free, v.adjusted_beta(0.297, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA), premium)
    assert observed == close(0.065997700000000006)                            # C82
    assert adjusted == close(0.076331800000000005)                            # C83
    assert (adjusted - observed) * 100 == close(1.0334099999999999)           # C84


def test_a_beta_of_one_is_not_changed_and_other_betas_move_towards_it():
    assert v.adjusted_beta(1.0, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA) == 1.0
    assert 0.3 < v.adjusted_beta(0.3, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA) < 1.0
    assert 1.0 < v.adjusted_beta(2.0, BETA_WEIGHT_ON_OBSERVED, MARKET_BETA) < 2.0


def test_all_the_weight_on_the_observed_beta_leaves_it_alone():
    assert v.adjusted_beta(0.297, 1.0, MARKET_BETA) == 0.297


def test_the_starting_point_uses_the_normal_tax_rate_when_last_years_was_negative():
    ratios = dict(STARTING_POINT_RATIOS, tax_rate=-0.0354)
    assert v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5, normal_tax_rate=0.21)["tax_rate"] == 0.21


def test_the_starting_point_keeps_a_positive_tax_rate_even_with_a_normal_rate_given():
    ratios = dict(STARTING_POINT_RATIOS, tax_rate=0.17)
    assert v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5, normal_tax_rate=0.21)["tax_rate"] == 0.17


def test_the_starting_point_without_a_normal_rate_is_unchanged():
    ratios = dict(STARTING_POINT_RATIOS, tax_rate=-0.0354)
    assert v.starting_point_assumptions(ratios, TERMINAL_GROWTH_RATE, 5)["tax_rate"] == -0.0354


# ---------------------------------------------------------------------------
# The cash flow check (workbook: `history` rows 37-49, Pfizer FY2025)
# ---------------------------------------------------------------------------

CASH_FLOW_RATIO_LIMIT = 1.25                    # history C48; assumptions.FREE_CASH_FLOW_RATIO_WARNING


def pfizers_model_free_cash_flow():
    """Pfizer's last year the way the model builds it: history C38:C45."""
    tax_rate = -266 / 7520                      # C41
    return v.last_year_free_cash_flow(17407, tax_rate, 6592, 2629, -5354)


def test_the_models_free_cash_flow_for_pfizer_matches_the_sheet():
    assert pfizers_model_free_cash_flow() == close(16631.726329787234)            # C45


def test_the_cash_flow_ratio_and_the_warning_match_the_sheet_for_pfizer():
    check = v.free_cash_flow_check(pfizers_model_free_cash_flow(), 9075, CASH_FLOW_RATIO_LIMIT)
    assert check["ratio"] == close(1.8326971162299983)                            # C47
    assert check["warn"] is True                                                  # C49: "Warn"


def test_the_made_up_example_in_the_sheet_does_not_warn():
    check = v.free_cash_flow_check(pfizers_model_free_cash_flow(), 14000, CASH_FLOW_RATIO_LIMIT)
    assert check["ratio"] == close(1.1879804521276596)                            # D47
    assert check["warn"] is False                                                 # D49: "OK"


def test_a_model_cash_flow_below_the_reported_one_never_warns():
    check = v.free_cash_flow_check(5000, 9000, CASH_FLOW_RATIO_LIMIT)
    assert check["ratio"] < 1 and check["warn"] is False


def test_a_ratio_exactly_at_the_limit_does_not_warn():
    assert v.free_cash_flow_check(12500, 10000, 1.25)["warn"] is False            # the sheet's rule is "above the limit"


def test_there_is_no_check_without_both_figures_or_with_reported_cash_flow_at_or_below_zero():
    assert v.free_cash_flow_check(None, 9075, CASH_FLOW_RATIO_LIMIT) is None
    assert v.free_cash_flow_check(16000, None, CASH_FLOW_RATIO_LIMIT) is None
    assert v.free_cash_flow_check(16000, 0, CASH_FLOW_RATIO_LIMIT) is None
    assert v.free_cash_flow_check(16000, -500, CASH_FLOW_RATIO_LIMIT) is None


def test_a_loss_making_company_with_a_model_loss_is_not_checked():
    assert v.free_cash_flow_check(-4687, -4949, CASH_FLOW_RATIO_LIMIT) is None   # Intel's two negatives: no ratio


# ---------------------------------------------------------------------------
# Trailing twelve months (workbook: `ttm` sheet, Adobe, the four quarters to 31 Aug 2026)
# ---------------------------------------------------------------------------

TTM_REVENUE = [6760, 6618, 6398, 6194]                # ttm F6, E6, D6, C6 (newest first)
TTM_OPERATING_INCOME = [2354, 2238, 2418, 2261]       # F7, E7, D7, C7
TTM_NET_INCOME = [1827, 1712, 1889, 1856]             # F8, E8, D8, C8
TTM_DA = [215, 193, 174, 184]                         # F9, E9, D9, C9


def adobe_ttm_overview():
    return v.ttm_overview(
        share_price=SHARE_PRICE, shares=SHARES,
        debt=v.financial_debt(1597, 4766),            # current debt C13 + long-term debt C12 = C14
        cash_and_investments=5639,                    # C15
        revenue=v.trailing_total(TTM_REVENUE), operating_income=v.trailing_total(TTM_OPERATING_INCOME),
        depreciation_and_amortisation=v.trailing_total(TTM_DA), net_income=v.trailing_total(TTM_NET_INCOME),
    )


def test_trailing_totals_match_the_ttm_sheet():
    assert v.trailing_total(TTM_REVENUE) == 25970                  # G6
    assert v.trailing_total(TTM_OPERATING_INCOME) == 9271          # G7
    assert v.trailing_total(TTM_NET_INCOME) == 7284                # G8
    assert v.trailing_total(TTM_DA) == 766                         # G9


def test_trailing_total_uses_only_the_latest_four_quarters():
    assert v.trailing_total([10, 20, 30, 40, 1000, 2000]) == 100   # newest first: the older quarters are ignored


def test_trailing_total_needs_four_quarters_with_a_figure_each():
    assert v.trailing_total([10, 20, 30]) is None
    assert v.trailing_total([10, None, 30, 40]) is None
    assert v.trailing_total([10, 20, 30, 40, None]) == 100         # a missing fifth quarter does not matter
    assert v.trailing_total([]) is None


def test_the_ttm_overview_matches_the_ttm_sheet():
    got = adobe_ttm_overview()
    assert got["market_value"] == close(103857.11)                 # C19
    assert got["enterprise_value"] == close(104581.11)             # C20 (net debt of 724 from the latest quarter)
    assert got["ebitda"] == 10037                                  # C21
    assert got["ev_sales"] == close(4.0269969195225261)            # C22
    assert got["ev_ebitda"] == close(10.419558633057687)           # C23
    assert got["pe"] == close(14.258252333882481)                  # C24
    assert got["operating_margin"] == close(0.3569888332691567)    # C25


def test_a_loss_over_the_last_twelve_months_has_no_pe_or_ev_ebitda():
    got = v.ttm_overview(
        share_price=10, shares=100, debt=200, cash_and_investments=50, revenue=1000, operating_income=-90,
        depreciation_and_amortisation=30, net_income=-120,
    )
    assert got["pe"] is None and got["ev_ebitda"] is None          # EBITDA is -60
    assert got["operating_margin"] == close(-0.09)                 # a loss is still a negative margin
    assert got["ev_sales"] == close((1000 + 150) / 1000)           # enterprise value is 1,150


# ---------------------------------------------------------------------------
# Peers by business profile (margin and growth), not only by size (hand-worked: a screening rule)
# ---------------------------------------------------------------------------

def test_profile_distance_is_the_margin_gap_plus_the_growth_gap():
    # Adobe (margin 36%, growth 13%) against Intuit (29%, 14%): 7 points + 1 point.
    assert v.profile_distance(0.36, 0.13, 0.29, 0.14) == close(0.08)
    assert v.profile_distance(0.36, 0.13, 0.36, 0.13) == 0                 # identical profiles


def test_profile_distance_counts_a_gap_above_and_below_alike():
    assert v.profile_distance(0.30, 0.10, 0.40, 0.10) == close(v.profile_distance(0.30, 0.10, 0.20, 0.10))


def test_profile_distance_is_none_when_any_figure_is_missing():
    assert v.profile_distance(None, 0.1, 0.2, 0.1) is None
    assert v.profile_distance(0.3, 0.1, None, 0.1) is None
    assert v.profile_distance(0.3, 0.1, 0.2, float("nan")) is None


# Adobe-like candidates (market values in $ millions; Adobe is worth about 94,000).
ADOBE_LIKE_CANDIDATES = [
    {"ticker": "CDNS", "market_cap": 85_000, "operating_margin": 0.30, "revenue_growth": 0.22},
    {"ticker": "INTU", "market_cap": 93_000, "operating_margin": 0.29, "revenue_growth": 0.14},
    {"ticker": "SNOW", "market_cap": 99_000, "operating_margin": -0.22, "revenue_growth": 0.35},
    {"ticker": "PAYX", "market_cap": 40_000, "operating_margin": 0.40, "revenue_growth": 0.05},
    {"ticker": "ADSK", "market_cap": 60_000, "operating_margin": 0.28, "revenue_growth": 0.16},
]


def test_peers_are_ranked_by_margin_and_growth_not_by_size():
    chosen = v.closest_peers(94_000, ADOBE_LIKE_CANDIDATES, 10, 5, company_margin=0.36, company_growth=0.13)
    # Distances from Adobe (36%, 13%): INTU 0.07 + 0.01 = 0.08, ADSK 0.08 + 0.03 = 0.11,
    # PAYX 0.04 + 0.08 = 0.12, CDNS 0.06 + 0.09 = 0.15, SNOW 0.58 + 0.22 = 0.80.
    assert [peer["ticker"] for peer in chosen] == ["INTU", "ADSK", "PAYX", "CDNS", "SNOW"]
    # By size alone Snowflake (99k against Adobe's 94k) would have come second: the loss-maker is the least like Adobe.


def test_the_size_filter_still_applies_when_ranking_by_profile():
    giant = {"ticker": "GIANT", "market_cap": 5_000_000, "operating_margin": 0.36, "revenue_growth": 0.13}   # a perfect profile, 53 times the size
    chosen = v.closest_peers(94_000, ADOBE_LIKE_CANDIDATES + [giant], 10, 5, company_margin=0.36, company_growth=0.13)
    assert "GIANT" not in [peer["ticker"] for peer in chosen]


def test_candidates_without_a_margin_or_growth_come_after_those_with_one_ordered_by_size():
    unknown_near = {"ticker": "NEAR", "market_cap": 95_000}                    # no profile, almost the same size
    unknown_far = {"ticker": "FAR", "market_cap": 20_000}                      # no profile, much smaller
    chosen = v.closest_peers(94_000, [unknown_far, unknown_near] + ADOBE_LIKE_CANDIDATES, 10, 7, company_margin=0.36, company_growth=0.13)
    tickers = [peer["ticker"] for peer in chosen]
    assert tickers[-2:] == ["NEAR", "FAR"]                                     # after every candidate with a profile
    assert set(tickers[:5]) == {"CDNS", "INTU", "SNOW", "PAYX", "ADSK"}


def test_without_the_companys_own_margin_or_growth_the_ranking_is_by_size_as_before():
    chosen = v.closest_peers(94_000, ADOBE_LIKE_CANDIDATES, 10, 5)
    assert [peer["ticker"] for peer in chosen] == ["INTU", "SNOW", "CDNS", "ADSK", "PAYX"]     # 93k, 99k, 85k, 60k, 40k by closeness to 94k
    assert v.closest_peers(94_000, ADOBE_LIKE_CANDIDATES, 10, 5, company_margin=0.36) == chosen    # growth missing too


def test_the_first_how_many_by_profile_are_returned():
    chosen = v.closest_peers(94_000, ADOBE_LIKE_CANDIDATES, 10, 2, company_margin=0.36, company_growth=0.13)
    assert [peer["ticker"] for peer in chosen] == ["INTU", "ADSK"]


# ---------------------------------------------------------------------------
# Quality numbers (workbook: `history` sheet, rows 24-35, Adobe, last fiscal year)
# ---------------------------------------------------------------------------

ADOBE_EQUITY = 11623                  # history C26 (Yahoo Finance, 19 Nov 2026)
ADOBE_INTEREST_EXPENSE = 263          # history C33 (starting point C25)


def adobe_quality():
    return v.quality_numbers(
        ebit=ADOBE_EBIT, income_tax=INCOME_TAX, income_before_tax=INCOME_BEFORE_TAX, debt=DEBT, equity=ADOBE_EQUITY,
        cash_and_investments=CASH_AND_INVESTMENTS, free_cash_flow=9852, net_income=ADOBE_NET_INCOME,
        interest_expense=ADOBE_INTEREST_EXPENSE, shares_by_year=HISTORY_SHARES,
    )


def test_the_quality_numbers_match_the_history_sheet():
    got = adobe_quality()
    assert got["invested_capital"] == 11238                                          # C29
    assert got["roic"] == close(0.63242055551568566)                                 # C32
    assert got["cash_conversion"] == close(1.3817671809256662)                       # F25
    assert got["interest_cover"] == close(33.102661596958178)                        # C34
    assert got["share_count_change"] == close(-0.093418259023354544)                 # C35
    assert got["share_count_years"] == 3


def test_cash_conversion_by_year_matches_the_history_sheet():
    net_income = [4756, 5428, 5560, 7130]                                            # history C10:F10
    assert [v.cash_conversion(f, n) for f, n in zip(HISTORY_FREE_CASH_FLOW, net_income)] == [
        close(1.5550883095037846), close(1.2789240972733973), close(1.4160071942446044), close(1.3817671809256662),
    ]                                                                                # C25:F25


def test_the_nopat_behind_roic_matches_the_history_sheet():
    assert ADOBE_EBIT * (1 - INCOME_TAX / INCOME_BEFORE_TAX) == close(7107.1422028852758)     # C31


def test_a_tax_benefit_is_counted_as_no_tax_in_roic():
    # Pfizer's last-year tax rate was -3.5%: a benefit that does not last, so NOPAT is the full EBIT.
    assert v.return_on_invested_capital(100, -0.035, 500) == close(0.20)
    assert v.return_on_invested_capital(100, 0.0, 500) == close(0.20)
    assert v.return_on_invested_capital(100, 0.25, 500) == close(0.15)


def test_roic_is_none_without_positive_invested_capital_or_a_tax_rate():
    assert v.return_on_invested_capital(100, 0.2, 0) is None
    assert v.return_on_invested_capital(100, 0.2, -50) is None                       # negative equity after buybacks
    assert v.return_on_invested_capital(100, 0.2, None) is None
    assert v.return_on_invested_capital(100, None, 500) is None
    assert v.invested_capital(200, None, 50) is None                                 # no equity figure


def test_a_loss_makers_roic_and_cash_conversion_are_not_meaningful_and_its_cover_is_negative():
    got = v.quality_numbers(
        ebit=-90, income_tax=0, income_before_tax=-130, debt=200, equity=300, cash_and_investments=50,
        free_cash_flow=-40, net_income=-120, interest_expense=10, shares_by_year=[10.0, 10.0],
    )
    assert got["roic"] is None                                                       # no pre-tax profit, so no tax rate
    assert got["cash_conversion"] is None                                            # net income below zero
    assert got["interest_cover"] == close(-9.0)                                      # a loss does not cover the interest: a negative cover


def test_interest_cover_follows_the_sheet_and_is_none_without_interest():
    assert v.interest_cover(8706, 263) == close(33.102661596958178)                  # C34
    assert v.interest_cover(8706, 0) is None and v.interest_cover(8706, None) is None
    assert v.interest_cover(-90, 10) == close(-9.0)                                  # a loss shows as a negative cover


def test_cash_conversion_without_a_cash_flow_figure_is_none():
    assert v.cash_conversion(None, 100) is None
    assert v.cash_conversion(50, 100) == close(0.5) and v.cash_conversion(150, 100) == close(1.5)


def test_the_share_count_change_covers_the_first_to_the_last_known_year():
    assert v.share_count_change([471, 459, 450, 427]) == (close(-0.093418259023354544), 3)
    assert v.share_count_change([None, 459, None, 427]) == (close(427 / 459 - 1), 2)          # between the known years
    assert v.share_count_change([100, 110]) == (close(0.10), 1)                      # new shares: a rise


def test_the_share_count_change_needs_two_years_with_a_count():
    assert v.share_count_change([None, 450, None]) is None and v.share_count_change([]) is None
    assert v.share_count_change([0, 100]) is None                                    # nothing to divide by


# ---------------------------------------------------------------------------
# A one-off adjustment to operating income (workbook: `starting point` rows 60-66 and `ttm` rows 27-33)
# ---------------------------------------------------------------------------

EBIT_ADJUSTMENT = -1000               # starting point C63: one yearly amount, also used on the ttm sheet (C28)


def adobes_last_year_ratios(ebit):
    return v.last_year_ratios(
        revenue=BASE_REVENUE, prior_revenue=PRIOR_YEAR_REVENUE, ebit=ebit, income_tax=INCOME_TAX,
        income_before_tax=INCOME_BEFORE_TAX, depreciation_and_amortisation=ADOBE_DA, capex=CAPEX,
        cash_from_working_capital=CASH_FROM_WORKING_CAPITAL,
    )


def test_the_adjusted_fiscal_year_margin_matches_the_starting_point_sheet():
    assert adobes_last_year_ratios(ADOBE_EBIT)["operating_margin"] == close(0.36627540073204595)                 # C66, reported
    assert adobes_last_year_ratios(ADOBE_EBIT + EBIT_ADJUSTMENT)["operating_margin"] == close(0.32420379485884976)   # C65, adjusted


def test_the_adjustment_leaves_the_other_last_year_ratios_alone():
    reported = adobes_last_year_ratios(ADOBE_EBIT)
    adjusted = adobes_last_year_ratios(ADOBE_EBIT + EBIT_ADJUSTMENT)
    for name in ("revenue_growth", "tax_rate", "da_pct", "capex_pct", "wc_pct"):
        assert adjusted[name] == reported[name], name


def test_the_adjusted_ttm_figures_match_the_ttm_sheet():
    def ttm_with(operating_income):
        return v.ttm_overview(
            share_price=SHARE_PRICE, shares=SHARES, debt=v.financial_debt(1597, 4766), cash_and_investments=5639,
            revenue=25970, operating_income=operating_income, depreciation_and_amortisation=766, net_income=7284,
        )

    adjusted = ttm_with(9271 + EBIT_ADJUSTMENT)
    assert adjusted["operating_margin"] == close(0.31848286484405081)              # ttm C30
    assert adjusted["ebitda"] == 9037                                              # C31
    assert adjusted["ev_ebitda"] == close(11.572547305521743)                      # C32
    assert ttm_with(9271)["ev_ebitda"] == close(10.419558633057687)                # C33, reported
    assert adjusted["pe"] == ttm_with(9271)["pe"]                                  # net income, and so the P/E, are as reported
    assert adjusted["ev_sales"] == ttm_with(9271)["ev_sales"]                      # revenue is not touched


def test_shares_from_market_value_is_market_value_over_price():
    assert v.shares_from_market_value(100_000, 250) == pytest.approx(400)       # $100bn at $250 a share: 400 million shares


# ---------------------------------------------------------------------------
# The verdict badge (a screening rule, not a cell in the workbook: it only names the upside the page shows)
# ---------------------------------------------------------------------------

VERDICT_THRESHOLD = 0.15              # assumptions.VERDICT_THRESHOLD


@pytest.mark.parametrize("upside, expected", [
    (0.413, "undervalued"),           # Adobe on 20 Nov 2026: DCF $307.59 against $217.71
    (0.1501, "undervalued"),
    (0.15, "fair"),                   # exactly the limit is still fair
    (0.0, "fair"),
    (-0.15, "fair"),
    (-0.1501, "overvalued"),
    (-0.60, "overvalued"),
    (None, None),                     # no DCF, no verdict
])
def test_the_verdict_names_what_the_upside_says(upside, expected):
    assert v.verdict(upside, VERDICT_THRESHOLD) == expected


@pytest.mark.parametrize("upside", [-1.46, 0.0, 12.5])
def test_a_price_the_backstop_rejects_gets_no_verdict_whatever_its_upside(upside):
    # Aker BP, 9 Dec 2026: a DCF of -$15.25 against $32.37 is -147%, which is not "overvalued", it is unusable.
    assert v.verdict(upside, VERDICT_THRESHOLD, cannot_value=True) == "cannot_value"


def test_without_a_dcf_there_is_still_no_verdict_even_if_the_backstop_is_set():
    assert v.verdict(None, VERDICT_THRESHOLD, cannot_value=True) is None


def test_the_verdict_follows_the_limit_it_is_given():
    assert v.verdict(0.10, 0.05) == "undervalued" and v.verdict(0.10, 0.25) == "fair"


def test_adobes_base_case_upside_is_undervalued():
    # The workbook's base case: DCF $305.60 against its $251.47 market price is +21.5%.
    assert v.verdict(run_base_case()["upside"], VERDICT_THRESHOLD) == "undervalued"


# ---------------------------------------------------------------------------
# The football field (workbook: `Multiples` rows 80-89: the middle half of the peers, and the DCF range)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("peer_multiples, low, high", [
    (PEER_EV_SALES, 4.725, 7.58),                       # D82, E82
    (PEER_EV_EBITDA, 13.245, 23.75),                    # D83, E83
    (PEER_PE, 20.9075, 45.2025),                        # D84, E84
    (PEER_PS, 3.36, 6.935),                             # D85, E85
    (PEER_FORWARD_PE, 10.9725, 18.215),                 # D86, E86
])
def test_the_middle_half_of_the_peers_matches_excels_quartile(peer_multiples, low, high):
    got_low, got_high = v.quartile_range(peer_multiples, MINIMUM_PEERS)
    assert got_low == close(low) and got_high == close(high)


def test_the_range_leaves_out_a_peer_without_a_usable_multiple():
    # Keurig's blank P/E: the 25th and 75th percentile of PepsiCo's and Mondelez's two P/Es (Excel skips blanks).
    low, high = v.quartile_range(COCA_COLA_PE, MINIMUM_PEERS)
    assert low == close(18.50692 + 0.25 * (21.381702 - 18.50692))
    assert high == close(18.50692 + 0.75 * (21.381702 - 18.50692))
    assert v.quartile_range([10.0, None, float("nan"), -3.0, 20.0], MINIMUM_PEERS) == (close(12.5), close(17.5))


def test_one_extreme_peer_stretches_the_middle_half_far_less_than_the_lowest_to_highest_range():
    low, high = v.quartile_range(PEER_PE, MINIMUM_PEERS)
    assert high < max(PEER_PE) / 1.5 and low > min(PEER_PE)       # 45.2 against Synopsys's 82.6


@pytest.mark.parametrize("too_few", [[], [None], [12.0], [12.0, None, -5.0], [None, None]])
def test_no_range_without_at_least_two_usable_peers(too_few):
    assert v.quartile_range(too_few, MINIMUM_PEERS) is None


def test_the_price_ranges_match_the_workbooks_football_field_rows_82_to_86():
    ranges = run_base_case_multiples()["price_ranges"]
    assert ranges["ev_sales"] == (close(272.86567796610166), close(437.176803874092))               # F82, G82
    assert ranges["ev_ebitda"] == (close(306.36895883777237), close(548.61985472154959))            # F83, G83
    assert ranges["pe"] == (close(360.94546004842618), close(780.37245762711871))                   # F84, G84
    assert ranges["ps"] == (close(193.37491525423727), close(399.12352300242128))                   # F85, G85
    assert ranges["forward_pe"] == (close(300.75622500000003), close(499.27314999999999))           # F86, G86


def test_every_low_is_at_or_below_its_median_and_every_median_at_or_below_its_high_like_the_workbook_check():
    result = run_base_case_multiples()
    for range_key, price_key in [("ev_sales", "price_ev_sales"), ("ev_ebitda", "price_ev_ebitda"),
                                 ("pe", "price_pe"), ("ps", "price_ps"), ("forward_pe", "price_forward_pe")]:
        low, high = result["price_ranges"][range_key]
        assert low <= result[price_key] <= high                  # C89 = 1


def test_a_multiple_that_cannot_be_priced_has_no_range():
    result = multiples_with_peers(PEER_EV_SALES, PEER_EV_EBITDA, [26.85, None, None, None], forward_eps=None)
    assert result["price_ranges"]["pe"] is None and result["price_ranges"]["forward_pe"] is None
    assert result["price_ranges"]["ev_sales"] is not None


@pytest.mark.parametrize("no_good_estimate", [None, 0, -1.5])
def test_no_forward_pe_range_without_a_positive_eps_estimate(no_good_estimate):
    assert multiples_with_peers(
        PEER_EV_SALES, PEER_EV_EBITDA, PEER_PE, forward_eps=no_good_estimate
    )["price_ranges"]["forward_pe"] is None


def test_a_range_is_always_written_lowest_price_first():
    # A negative EBITDA turns the price around (a higher multiple gives a lower price): the pair is still low, high.
    result = v.run_multiples(
        revenue=BASE_REVENUE, ebit=-5000, depreciation_and_amortisation=800, net_income=ADOBE_NET_INCOME,
        net_debt_amount=-385, shares=SHARES, peer_ev_sales=PEER_EV_SALES, peer_ev_ebitda=PEER_EV_EBITDA,
        peer_pe=PEER_PE, peer_ps=PEER_PS, forward_eps=ADOBE_FORWARD_EPS, peer_forward_pe=PEER_FORWARD_PE,
        dcf_price=300, minimum_peers=MINIMUM_PEERS,
    )
    low, high = result["price_ranges"]["ev_ebitda"]
    assert low <= high


def test_the_dcf_range_matches_the_workbooks_lowest_and_highest_table_price():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    low, high = v.table_range(table["prices"])
    assert low == close(253.03070350815184) and high == close(390.09230394042595)       # F87, G87
    assert (low, high) == (min(table["prices"][-1]), max(table["prices"][0]))             # the corners: highest WACC, lowest growth


def test_the_trading_range_is_the_lowest_and_highest_close():
    assert v.trading_range([210.0, 324.19, 217.71, 199.5]) == (199.5, 324.19)
    assert v.trading_range([50.0]) == (50.0, 50.0)
    assert v.trading_range([]) is None


def football_field_for_adobe(share_price_range=(199.5, 324.19)):
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    return v.football_field(
        v.table_range(table["prices"]), 305.60201673218938, run_base_case_multiples(), share_price_range
    )


def test_the_football_field_lists_the_trading_range_then_the_dcf_then_each_multiple():
    rows = football_field_for_adobe()
    assert [row["label"] for row in rows] == [
        "52-week", "DCF", "EV/Sales", "EV/EBITDA", "P/E", "P/S", "Forward P/E",
    ]
    assert [row["kind"] for row in rows] == ["trading", "dcf", "multiple", "multiple", "multiple", "multiple", "multiple"]
    assert rows[0]["middle"] is None and rows[0]["low"] == 199.5 and rows[0]["high"] == 324.19
    assert (rows[1]["low"], rows[1]["middle"], rows[1]["high"]) == (
        close(253.03070350815184), close(305.60201673218938), close(390.09230394042595)
    )
    assert (rows[2]["low"], rows[2]["middle"], rows[2]["high"]) == (
        close(272.86567796610166), close(333.58309927360767), close(437.176803874092)
    )
    assert all(row["low"] <= row["high"] for row in rows)
    assert all(row["low"] <= row["middle"] <= row["high"] for row in rows[1:])


def test_a_company_with_no_peers_has_only_the_dcf_and_the_trading_range():
    rows = v.football_field((250.0, 390.0), 305.6, None, (199.5, 324.19))
    assert [row["kind"] for row in rows] == ["trading", "dcf"]


def test_without_a_dcf_or_a_trading_range_those_rows_are_left_out():
    rows = v.football_field(None, None, run_base_case_multiples(), None)
    assert [row["kind"] for row in rows] == ["multiple"] * 5
    assert v.football_field(None, None, None, None) == []


def test_a_multiple_without_a_range_or_a_middle_price_is_left_off_the_field():
    result = multiples_with_peers(PEER_EV_SALES, PEER_EV_EBITDA, [26.85, None, None, None], forward_eps=None)
    labels = [row["label"] for row in v.football_field((250.0, 390.0), 305.6, result)]
    assert "P/E" not in labels and "Forward P/E" not in labels and "EV/Sales" in labels


def test_the_headline_counts_the_methods_whose_middle_value_is_above_the_market_price():
    rows = football_field_for_adobe()
    # Adobe on 20 Nov 2026 at $217.71: every method's middle (DCF 305.6, multiples 286 to 463) is above it.
    assert v.methods_above_price(rows, 217.71) == (6, 6)
    assert v.methods_above_price(rows, 400.0) == (2, 6)           # only P/E (463.5) and EV/EBITDA (420.5) are above
    assert v.methods_above_price(rows, 1000.0) == (0, 6)
    assert v.methods_above_price([], 100.0) == (0, 0)


def test_the_trading_range_is_not_counted_as_a_valuation_method():
    rows = [{"label": "52-week", "kind": "trading", "low": 1.0, "middle": None, "high": 9.0}]
    assert v.methods_above_price(rows, 5.0) == (0, 0)


# ---------------------------------------------------------------------------
# Sensitivity tables with blank cells, and the upside grid behind the heatmaps (not Excel cells: the prices come
# from the same function the workbook's table is checked against; the rest is counting)
# ---------------------------------------------------------------------------

def test_a_table_with_blank_cells_allowed_gives_the_same_prices_when_every_cell_has_an_answer():
    plain = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    blanks_allowed = v.sensitivity_table(
        BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES, blank_impossible=True
    )
    assert blanks_allowed == plain                                  # and so still every cell of the workbook's table


def test_by_default_a_pairing_without_an_answer_stops_the_whole_table():
    with pytest.raises(ValueError, match="terminal growth rate must be lower"):
        v.sensitivity_table(BASE_DCF_INPUTS, 0.04, [0.0], [0.03, 0.05])          # a WACC of 4% and a growth rate of 5%


def test_with_blank_cells_allowed_only_the_impossible_pairings_are_blank():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.04, [-0.01, 0.0, 0.01], [0.02, 0.03, 0.05], blank_impossible=True)
    prices = table["prices"]
    # WACC 3%: growth 2% works; 3% and 5% are at or above the WACC. WACC 4%: 2% and 3% work. WACC 5%: 2% and 3% work.
    assert [price is None for price in prices[0]] == [False, True, True]
    assert [price is None for price in prices[1]] == [False, False, True]
    assert [price is None for price in prices[2]] == [False, False, True]
    assert prices[1][0] == close(
        v.run_full_dcf(**BASE_DCF_INPUTS, terminal_growth_rate=0.02, wacc_override=0.04)["implied_share_price"]
    )


def test_a_growth_rate_equal_to_the_wacc_has_no_answer_either():
    # The terminal value divides by the gap between the WACC and the growth rate, so equal is as impossible as above.
    with pytest.raises(ValueError):
        v.sensitivity_table(BASE_DCF_INPUTS, 0.05, [0.0], [0.05])
    blank = v.sensitivity_table(BASE_DCF_INPUTS, 0.05, [0.0, 0.01], [0.05], blank_impossible=True)
    assert blank["prices"][0] == [None] and blank["prices"][1][0] is not None


def test_when_no_pairing_has_an_answer_even_a_table_with_blanks_allowed_stops():
    with pytest.raises(ValueError, match="No pairing"):
        v.sensitivity_table(BASE_DCF_INPUTS, 0.02, [0.0, -0.005], [0.03, 0.04], blank_impossible=True)


def test_the_range_of_a_table_skips_blank_cells_and_is_none_when_all_are_blank():
    assert v.table_range([[None, 120.0], [90.0, None]]) == (90.0, 120.0)
    assert v.table_range([[None, None]]) is None
    assert v.table_range([[105.0]]) == (105.0, 105.0)


def test_the_upside_grid_is_each_price_against_the_market_price_with_blanks_kept():
    grid = v.upside_grid([[110.0, 80.0], [None, 100.0]], 100.0)
    assert grid == [[close(0.10), close(-0.20)], [None, close(0.0)]]
    assert grid[0][0] == close(v.upside(110.0, 100.0))


def test_the_upside_grid_of_the_workbook_table_has_the_base_case_at_the_dcf_upside():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    grid = v.upside_grid(table["prices"], SHARE_PRICE)
    assert grid[2][2] == close(305.47619172538987 / SHARE_PRICE - 1)           # the workbook's middle cell F39


def test_the_cells_above_the_market_price_are_counted_without_the_blanks():
    assert v.cells_above_price([[110.0, 80.0], [None, 100.0]], 100.0) == (1, 3)      # equal to the price is not above
    assert v.cells_above_price([[None, None]], 100.0) == (0, 0)
    assert v.cells_above_price([[120.0, 130.0]], 100.0) == (2, 2)


# ---------------------------------------------------------------------------
# The analysts' price targets on the football field (other people's opinions: not a cell in the workbook)
# ---------------------------------------------------------------------------

def test_the_football_field_puts_the_analysts_between_the_trading_range_and_the_dcf():
    table = v.sensitivity_table(BASE_DCF_INPUTS, 0.1093, WORKBOOK_WACC_OFFSETS, WORKBOOK_GROWTH_RATES)
    rows = v.football_field(
        v.table_range(table["prices"]), 305.6, run_base_case_multiples(), (199.5, 324.19), analyst_targets=(140.0, 266.91, 373.0)
    )
    assert [row["label"] for row in rows[:3]] == ["52-week", "Analysts", "DCF"]
    assert rows[1] == {"label": "Analysts", "kind": "analysts", "low": 140.0, "middle": 266.91, "high": 373.0}


def test_without_analyst_targets_there_is_no_analysts_row():
    rows = v.football_field((250.0, 390.0), 305.6, None, (199.5, 324.19))
    assert [row["kind"] for row in rows] == ["trading", "dcf"]
    assert [row["kind"] for row in v.football_field((250.0, 390.0), 305.6, None, None, analyst_targets=(1.0, 2.0, 3.0))] == ["analysts", "dcf"]


def test_the_analysts_are_not_counted_as_a_valuation_method_in_the_headline():
    rows = [
        {"label": "Analysts", "kind": "analysts", "low": 100.0, "middle": 400.0, "high": 900.0},
        {"label": "DCF", "kind": "dcf", "low": 200.0, "middle": 300.0, "high": 400.0},
    ]
    assert v.methods_above_price(rows, 250.0) == (1, 1)                     # only the DCF counts, though the analysts' mean is above too
    assert v.methods_above_price(rows[:1], 250.0) == (0, 0)


def test_a_lower_risk_free_rate_matches_the_excel_model_with_wacc_c8_typed_as_4_50_percent():
    """Haavard typed 4.50% into WACC!C8 on 20 Nov 2026 (and put 5.29% back): WACC C29 gave 10.1812% and valuation C26 gave $336.1776."""
    result = v.run_full_dcf(
        base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS, tax_rate=TAX_RATE,
        da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS, risk_free_rate=0.045, beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, share_price=SHARE_PRICE,
        shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS, terminal_growth_rate=TERMINAL_GROWTH_RATE,
    )
    assert result["wacc"] == pytest.approx(0.101812, abs=5e-7)             # the workbook shows 10.1812 % in full
    assert result["implied_share_price"] == pytest.approx(336.1776, abs=5e-5)
    assert result["wacc"] < run_base_case()["wacc"] and result["implied_share_price"] > run_base_case()["implied_share_price"]



# ---------------------------------------------------------------------------
# The hint under each slider: dollars per percentage point
# ---------------------------------------------------------------------------

def test_one_margin_point_matches_the_reverse_dcf_sheet():
    # The price is a straight line in the margin, so one point is the gap between two of the sheet's spot checks
    # divided by the 20 points between them: margin -10 and +10, both at growth -4 (reverse dcf C56 and C58).
    excel_per_point = (321.01922006390203 - 197.87449572381999) / 20
    slower = dict(adobe_dcf_inputs(), growth_rates=v.shift_rates(GROWTH_RATES, -0.04))
    got = v.price_change_per_point(slower, TERMINAL_GROWTH_RATE, None, "operating_margins", 0.01)
    assert got == pytest.approx(excel_per_point, abs=1e-6)


def test_one_margin_point_on_adobes_base_case_is_about_7_dollars_and_25_cents():
    # By hand: 1% of FY2026 revenue ($25.9bn) is $259m of operating profit, $212m after the 18% tax. Five years of
    # that plus the terminal value, discounted, is about $3.0bn; over 413m shares that is about $7.25.
    got = v.price_change_per_point(adobe_dcf_inputs(), TERMINAL_GROWTH_RATE, None, "operating_margins", 0.01)
    assert got == pytest.approx(7.25, abs=0.01)


def test_one_growth_point_is_the_price_with_every_year_one_point_faster_minus_the_price_now():
    base = run_base_case()["implied_share_price"]
    faster = v.run_full_dcf(
        **dict(adobe_dcf_inputs(), growth_rates=v.shift_rates(GROWTH_RATES, 0.01)),
        terminal_growth_rate=TERMINAL_GROWTH_RATE, wacc_override=None,
    )["implied_share_price"]
    got = v.price_change_per_point(adobe_dcf_inputs(), TERMINAL_GROWTH_RATE, None, "growth_rates", 0.01)
    assert got == close(faster - base)
    assert got > 0


def test_one_terminal_growth_point_raises_the_price_and_a_step_to_the_wacc_is_refused():
    assert v.price_change_per_point(adobe_dcf_inputs(), TERMINAL_GROWTH_RATE, None, "terminal_growth_rate", 0.01) > 0
    with pytest.raises(ValueError):
        v.price_change_per_point(adobe_dcf_inputs(), 0.03, 0.035, "terminal_growth_rate", 0.01)   # 4% growth, 3.5% WACC


# ---------------------------------------------------------------------------
# Comparable transactions (workbook: `deals` sheet). Inputs are the sheet's yellow cells C6:I10; every
# expected value is the sheet's cached result, copied from excel/valuation-lab.xlsx.
# ---------------------------------------------------------------------------

DEALS_SHEET = [
    # target, headline (C), kind (D), debt (E), cash (F), last full year (G), this year (H), same period last year (I)
    ("Tableau", 15700, "enterprise", 0, 1055.098, 1155.352, 282.46, 246.207),
    ("Slack", 27700, "enterprise", 640.767, 1575.497, 630.422, 652.012, 448.519),
    ("Figma", 20000, "enterprise", 0, 0, 400, 0, 0),
    ("Splunk", 28000, "equity", 3879.386, 2448.988, 3653.708, 1662.093, 1472.834),
    ("Ansys", 35000, "enterprise", 753.812, 639.513, 2065.553, 1464.841, 1371.438),
]

# deals J6:J10, K6:K10, L6:L10
DEALS_EXPECTED = {
    "Tableau": (15700, 1191.605, 13.175506984277508),
    "Slack": (27700, 833.915, 33.21681466336497),
    "Figma": (20000, 400, 50),
    "Splunk": (29430.397999999997, 3842.9670000000006, 7.658248951916577),
    "Ansys": (35000, 2158.9559999999997, 16.211539281022866),
}


def _deal_dicts():
    """The deals sheet's inputs in the shape data.PRECEDENT_DEALS uses."""
    return [
        {"target": target, "headline_value": headline, "headline_kind": kind, "debt": debt,
         "cash_and_investments": cash, "last_full_year_revenue": full_year,
         "revenue_this_year_so_far": so_far, "revenue_same_period_last_year": last_year}
        for target, headline, kind, debt, cash, full_year, so_far, last_year in DEALS_SHEET
    ]


def test_an_equity_value_gets_debt_added_and_cash_taken_off():
    # deals J9: Splunk, announced as $28bn of equity value
    assert v.deal_enterprise_value(28000, "equity", 3879.386, 2448.988) == pytest.approx(29430.397999999997)


def test_an_enterprise_value_is_used_as_it_is():
    # deals J10: Ansys, announced as $35bn of enterprise value; its debt and cash must not be counted twice
    assert v.deal_enterprise_value(35000, "enterprise", 753.812, 639.513) == 35000


def test_last_twelve_months_revenue_matches_the_deals_sheet():
    # deals K6: Tableau, FY2018 + Q1 2019 - Q1 2018
    assert v.last_twelve_months_revenue(1155.352, 282.46, 246.207) == pytest.approx(1191.605)


def test_each_deal_matches_the_deals_sheet():
    result = v.run_precedent_deals(_deal_dicts(), BASE_REVENUE, -385, SHARES, minimum_deals=2)
    for row in result["deals"]:
        ev, ltm, multiple = DEALS_EXPECTED[row["target"]]
        assert row["deal_enterprise_value"] == pytest.approx(ev)
        assert row["ltm_revenue"] == pytest.approx(ltm)
        assert row["ev_revenue"] == pytest.approx(multiple)


def test_precedent_deals_median_quartiles_and_prices_match_the_deals_sheet():
    result = v.run_precedent_deals(_deal_dicts(), BASE_REVENUE, -385, SHARES, minimum_deals=2)
    assert result["median_ev_revenue"] == pytest.approx(16.211539281022866)          # deals C14
    assert result["ev_revenue_range"] == pytest.approx((13.175506984277508, 33.21681466336497))  # C13, C15
    assert result["price_median"] == pytest.approx(933.9396541661804)                 # deals F14
    assert result["price_range"] == pytest.approx((759.2097469958645, 1912.6282511707552))  # F13, F15


def test_precedent_deals_keep_the_input_figures():
    result = v.run_precedent_deals(_deal_dicts(), BASE_REVENUE, -385, SHARES, minimum_deals=2)
    assert [row["target"] for row in result["deals"]] == ["Tableau", "Slack", "Figma", "Splunk", "Ansys"]
    assert result["deals"][3]["headline_value"] == 28000


def test_too_few_deals_give_no_median_or_price():
    result = v.run_precedent_deals(_deal_dicts()[:1], BASE_REVENUE, -385, SHARES, minimum_deals=2)
    assert result["median_ev_revenue"] is None
    assert result["ev_revenue_range"] is None
    assert result["price_median"] is None
    assert result["price_range"] is None
    assert result["deals"][0]["ev_revenue"] == pytest.approx(13.175506984277508)


# ---------------------------------------------------------------------------
# "Does it hold up?" sanity checks: every number below is from the checks sheet
# ---------------------------------------------------------------------------

PEER_EV_EBITDA_MEDIAN = 18.195          # checks C8 = Multiples E12
INDUSTRY_COST_OF_CAPITAL = 0.0934       # checks C19: Damodaran, Software (System & Application), Jan 2026
LONG_RUN_GROWTH = 0.0404                # checks C24: (1 + 2%) x (1 + 2%) - 1


def run_base_checks(peer_median=PEER_EV_EBITDA_MEDIAN, industry=INDUSTRY_COST_OF_CAPITAL):
    return v.sanity_checks(
        run_base_case(), OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE,
        peer_median, industry, LONG_RUN_GROWTH, tv_share_limit=0.75, wacc_gap_limit=0.02,
    )


def test_long_run_nominal_growth_matches_checks_c24():
    assert v.long_run_nominal_growth(0.02, 0.02) == close(0.0404)


def test_exit_multiple_check_matches_checks_c5_to_c9():
    check = run_base_checks()["exit_multiple"]
    assert check["terminal_value"] == close(147988.79591237853)        # C5
    assert check["final_year_ebitda"] == close(14699.207713081263)     # C6
    assert check["implied_multiple"] == close(10.067807653379772)      # C7
    assert check["share_of_peers"] == close(0.5533282579488745)        # C9
    assert check["status"] == "green"


def test_reinvestment_check_matches_checks_c11_to_c17():
    check = run_base_checks()["reinvestment"]
    assert check["nopat"] == close(11219.108894136965)                 # C11
    assert check["free_cash_flow"] == close(12166.313209777045)        # C12
    assert check["net_reinvestment"] == close(-947.2043156400796)      # C13
    assert check["reinvestment_rate"] == close(-0.08442776735459645)   # C14
    assert check["return_on_new_capital"] is None                      # C15: "growth for free"
    assert check["rate_needed_at_wacc"] == close(0.22879877621938233)  # C17
    assert check["status"] == "yellow"


def test_wacc_vs_industry_check_matches_checks_c20():
    check = run_base_checks()["wacc_vs_industry"]
    assert check["gap"] == close(0.01586631869756551)                  # C20
    assert check["status"] == "green"


def test_terminal_growth_check_matches_checks_c26():
    check = run_base_checks()["terminal_growth"]
    assert check["room_left"] == close(0.0154)                         # C26
    assert check["status"] == "green"


def test_terminal_value_share_check_matches_checks_c28():
    check = run_base_checks()["terminal_value_share"]
    assert check["share"] == close(0.700277586392079)                  # C28
    assert check["status"] == "green"


def test_return_on_new_capital_when_the_company_does_reinvest():
    # Reinvesting 25% of NOPAT to grow 2.5% means each new dollar earns 10%.
    assert v.return_on_new_capital(0.025, 0.25) == close(0.10)


def test_missing_peers_or_industry_give_no_colour():
    checks = run_base_checks(peer_median=None, industry=None)
    assert checks["exit_multiple"]["status"] == "none"
    assert checks["exit_multiple"]["share_of_peers"] is None
    assert checks["wacc_vs_industry"]["status"] == "none"
    assert checks["wacc_vs_industry"]["gap"] is None


def test_checks_turn_yellow_when_their_rule_is_broken():
    checks = v.sanity_checks(
        run_base_case(), OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE,
        peer_ev_ebitda_median=8.0, industry_cost_of_capital=0.08, long_run_growth=0.02,
        tv_share_limit=0.60, wacc_gap_limit=0.02,
    )
    assert checks["exit_multiple"]["status"] == "yellow"      # 10.1x is above peers at 8x
    assert checks["wacc_vs_industry"]["status"] == "yellow"   # 10.9% is 2.9 points above 8%
    assert checks["terminal_growth"]["status"] == "yellow"    # 2.5% is above an economy growing 2%
    assert checks["terminal_value_share"]["status"] == "yellow"  # 70% is above a 60% limit


def test_checks_read_the_last_year_of_a_ten_year_forecast():
    years = 10
    dcf = v.run_full_dcf(
        base_revenue=1000, growth_rates=[0.05] * years, operating_margins=[0.20] * years, tax_rate=0.20,
        da_pcts=[0.03] * years, capex_pcts=[0.05] * years, wc_pcts=[0.0] * years,
        risk_free_rate=RISK_FREE_RATE, beta=1.0, equity_risk_premium=EQUITY_RISK_PREMIUM,
        pre_tax_cost_of_debt=0.05, share_price=50, shares=100, debt=0, cash_and_investments=0,
        terminal_growth_rate=0.025,
    )
    checks = v.sanity_checks(dcf, [0.20] * years, 0.20, [0.03] * years, 0.025, None, None, 0.0404, 0.75, 0.02)
    year_ten_revenue = 1000 * 1.05 ** 10
    assert checks["exit_multiple"]["final_year_ebitda"] == close(year_ten_revenue * 0.23)
    # NOPAT 16% of revenue, free cash flow 16% + 3% - 5% = 14%, so 2/16 = 12.5% is reinvested
    assert checks["reinvestment"]["reinvestment_rate"] == close(0.125)
    assert checks["reinvestment"]["return_on_new_capital"] == close(0.20)
    assert checks["reinvestment"]["status"] == "green"


def test_terminal_value_check_also_turns_yellow_when_wacc_is_too_close_to_growth():
    # Adobe: WACC 10.93% is 8.43 points above 2.5%, so a 4-point floor is fine; a 9-point floor is not.
    fine = v.sanity_checks(run_base_case(), OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE,
                           None, None, LONG_RUN_GROWTH, 0.75, 0.02, wacc_gap_floor=0.04)["terminal_value_share"]
    assert fine["status"] == "green" and fine["wacc_gap"] == close(0.1092663186975655 - 0.025)
    tight = v.sanity_checks(run_base_case(), OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE,
                            None, None, LONG_RUN_GROWTH, 0.75, 0.02, wacc_gap_floor=0.09)["terminal_value_share"]
    assert tight["status"] == "yellow" and tight["wacc_gap_too_small"] and not tight["share_too_high"]


# ---------------------------------------------------------------------------
# Industry (bottom-up) beta: every number below is from the WACC sheet, rows 32-38
# ---------------------------------------------------------------------------

INDUSTRY_UNLEVERED_BETA = 1.25          # WACC C32: Damodaran, Software (System & Application), Jan 2026


def test_debt_to_equity_matches_wacc_c33():
    assert v.debt_to_equity(DEBT, SHARE_PRICE * SHARES) == close(0.05979369154408398)


def test_relevered_beta_matches_wacc_c34():
    ratio = v.debt_to_equity(DEBT, SHARE_PRICE * SHARES)
    assert v.relevered_beta(INDUSTRY_UNLEVERED_BETA, TAX_RATE, ratio) == close(1.311288533832686)


def test_a_company_with_no_debt_keeps_the_industry_beta():
    assert v.relevered_beta(1.5, 0.21, 0.0) == close(1.5)


def test_industry_beta_dcf_matches_wacc_c35_to_c37():
    beta = v.relevered_beta(INDUSTRY_UNLEVERED_BETA, TAX_RATE, v.debt_to_equity(DEBT, SHARE_PRICE * SHARES))
    result = v.run_full_dcf(
        base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS, tax_rate=TAX_RATE,
        da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS, risk_free_rate=RISK_FREE_RATE, beta=beta,
        equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, share_price=SHARE_PRICE,
        shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS, terminal_growth_rate=TERMINAL_GROWTH_RATE,
    )
    assert result["cost_of_equity"] == close(0.11072782434202146)          # C35
    assert result["wacc"] == close(0.10640710592610271)                    # C36
    assert result["implied_share_price"] == close(316.66477745473156)      # C37


# ---------------------------------------------------------------------------
# The backstop: when the model can't value a company (Haavard's rule, 7 Dec 2026)
# ---------------------------------------------------------------------------

def test_micron_old_price_is_flagged_as_too_high():
    result = v.model_cannot_value(447722.96, 673.08, 10)       # the live page before cyclical mode
    assert result["reason"] == "too_high"
    assert result["times_market"] == pytest.approx(665.19, abs=0.01)


def test_a_negative_price_is_flagged():
    assert v.model_cannot_value(-3.20, 55.34, 10)["reason"] == "below_zero"    # Intel on 7 Dec 2026


def test_ordinary_prices_pass_the_backstop():
    assert v.model_cannot_value(SHARE_PRICE * 1.2154, SHARE_PRICE, 10)["reason"] is None   # Adobe-like
    assert v.model_cannot_value(545.0, 674.25, 10)["reason"] is None                       # Micron with cyclical mode
    assert v.model_cannot_value(0.0, 50.0, 10)["reason"] is None                           # zero is not below zero


def test_exactly_ten_times_market_passes_and_just_above_fails():
    assert v.model_cannot_value(1000.0, 100.0, 10)["reason"] is None          # "more than", not "at least"
    assert v.model_cannot_value(1000.01, 100.0, 10)["reason"] == "too_high"


def test_no_market_price_cannot_say_too_high():
    result = v.model_cannot_value(50.0, 0, 10)
    assert result["reason"] is None and result["times_market"] is None


def test_a_negative_terminal_value_never_passes_the_exit_multiple_check():
    # Intel on 7 Dec 2026 showed "Passes" with a -0.0x exit multiple against peers' 24.6x.
    dcf = dict(run_base_case(), terminal_value=-500.0)
    checks = v.sanity_checks(dcf, OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE, 18.2, 0.0934, 0.0404,
                             0.75, 0.02)
    assert checks["exit_multiple"]["implied_multiple"] < 0
    assert checks["exit_multiple"]["status"] == "yellow"



# ---------------------------------------------------------------------------
# The stock screen (Haavard's brief, 7 Dec 2026). The F-score matches the `f-score` sheet built by Haavard on
# 7 Dec 2026; Adobe's five health checks use cells already in the workbook. Micron is the boom-and-bust example
# (lessons.md, 7 Dec 2026): figures from its 10-Ks on SEC EDGAR (companyfacts, read 7 Dec 2026).
# ---------------------------------------------------------------------------

import assumptions as a

ADOBE_FY2025 = {                       # f-score C5:C13
    "net_income": 7130, "total_assets": 29496, "cash_from_operations": 10031, "long_term_debt": 6210,
    "current_assets": 10163, "current_liabilities": 10200, "shares_outstanding": 413, "revenue": 23769,
    "gross_profit": 21218,
}
ADOBE_FY2024 = {                       # f-score D5:D13
    "net_income": 5560, "total_assets": 30230, "cash_from_operations": 8056, "long_term_debt": 4129,
    "current_assets": 11232, "current_liabilities": 10521, "shares_outstanding": 441, "revenue": 21505,
    "gross_profit": 19147,
}
ADOBE_FY2023_ASSETS = 29779            # f-score E6


def test_adobe_f_score_matches_the_sheet():
    result = v.f_score(ADOBE_FY2025, ADOBE_FY2024, ADOBE_FY2023_ASSETS)
    tests = result["tests"]
    assert tests["profitable"]["this_year"] == pytest.approx(0.23585841878928218)                  # C16
    assert tests["more_profitable"]["compared_with"] == pytest.approx(0.18670875449142013)         # D18
    assert tests["profit_backed_by_cash"]["this_year"] == pytest.approx(0.3318226926893814)        # C19
    assert tests["less_debt"]["this_year"] == pytest.approx(0.20794963667414526)                   # C20
    assert tests["less_debt"]["compared_with"] == pytest.approx(0.13761269142961888)               # D20
    assert tests["better_able_to_pay_bills"]["this_year"] == pytest.approx(0.9963725490196078)     # C21
    assert tests["better_able_to_pay_bills"]["compared_with"] == pytest.approx(1.067579127459367)  # D21
    assert tests["better_margin"]["this_year"] == pytest.approx(0.8926753334174765)                # C23
    assert tests["better_margin"]["compared_with"] == pytest.approx(0.89035108114392)              # D23
    assert tests["using_assets_better"]["this_year"] == pytest.approx(0.7862719153159113)          # C24
    assert tests["using_assets_better"]["compared_with"] == pytest.approx(0.7221531952046745)      # D24
    assert [tests[name]["point"] for name in v.F_SCORE_TESTS] == [1, 1, 1, 1, 0, 0, 1, 1, 1]       # F16:F24
    assert result["total"] == 7                                                                    # F25


def test_f_score_is_missing_when_a_figure_is_missing():
    gap = dict(ADOBE_FY2025, gross_profit=None)
    result = v.f_score(gap, ADOBE_FY2024, ADOBE_FY2023_ASSETS)
    assert result["tests"]["better_margin"]["point"] is None
    assert result["total"] is None


def test_f_score_treats_a_zero_bottom_as_missing():
    result = v.f_score(dict(ADOBE_FY2025, current_liabilities=0), ADOBE_FY2024, ADOBE_FY2023_ASSETS)
    assert result["tests"]["better_able_to_pay_bills"]["point"] is None


MU_FY2026 = {                          # Micron 10-K, year ended 3 Sep 2026: the boom year
    "net_income": 84969, "total_assets": 195888, "cash_from_operations": 89675, "long_term_debt": 2792,
    "current_assets": 91070, "current_liabilities": 27482, "shares_outstanding": 1131.423212, "revenue": 133188,
    "gross_profit": 107504, "operating_income": 99340, "capex": 30712, "depreciation_and_amortisation": 9503,
    "debt": 2792 + 491, "cash": 38364,
}
MU_FY2025 = {                          # Micron 10-K, year ended 28 Aug 2025
    "net_income": 8539, "total_assets": 82798, "cash_from_operations": 17525, "long_term_debt": 11533,
    "current_assets": 28841, "current_liabilities": 11454, "shares_outstanding": 1122.466035, "revenue": 37378,
    "gross_profit": 14873, "operating_income": 9770,
}
MU_FY2024_ASSETS = 69416
MU_FY2023 = {                          # Micron 10-K, year ended 31 Aug 2023: the bust year
    "revenue": 15540, "operating_income": -5745, "cash_from_operations": 1559, "capex": 7676,
    "depreciation_and_amortisation": 7756, "debt": 12049 + 278, "cash": 8577,
}
MU_FY2022 = {"revenue": 30758, "operating_income": 9702}


def run_quality(year, last_year):
    return v.quality_checks(year, last_year, a.QUALITY_MAX_NET_DEBT_TO_EBITDA, a.QUALITY_MAX_REVENUE_FALL,
                            a.QUALITY_MAX_MARGIN_FALL)


def test_micron_boom_year_scores_8_because_it_issued_shares():
    result = v.f_score(MU_FY2026, MU_FY2025, MU_FY2024_ASSETS)
    assert result["tests"]["profitable"]["this_year"] == pytest.approx(84969 / 82798)    # ROA above 100% in a boom
    assert result["tests"]["no_new_shares"]["point"] == 0
    assert result["total"] == 8


def test_micron_boom_year_passes_every_health_check():
    # The screen alone cannot tell a peak from a healthy business: a boom year passes everything. This is why the
    # morning report still reads the news, and why the DCF uses cyclical mode for Micron.
    checks = run_quality(MU_FY2026, MU_FY2025)
    assert all(checks.values())
    assert v.quality_verdict("Technology", checks, a.QUALITY_NOT_TESTED_SECTORS) == "passed"


def test_micron_bust_year_fails_four_health_checks():
    checks = run_quality(MU_FY2023, MU_FY2022)
    assert checks == {
        "free_cash_flow_positive": False,      # 1,559 - 7,676 = -6,117
        "operating_profit_positive": False,    # -5,745
        "debt_manageable": True,               # net debt 3,750 / EBITDA 2,011 = 1.86x, under 2.5x
        "revenue_holding_up": False,           # down 49.5%
        "margin_holding_up": False,            # -37.0% against 31.5%
    }
    assert v.quality_verdict("Technology", checks, a.QUALITY_NOT_TESTED_SECTORS) == "failed"


ADOBE_QUALITY_FY2025 = {
    "revenue": 23769,                          # history F8
    "operating_income": 8706,                  # history F9
    "cash_from_operations": 10031,             # f-score C7
    "capex": 179,                              # Projection: data.ADOBE_SNAPSHOT capex, 10-K p. 51
    "depreciation_and_amortisation": 818,      # data.ADOBE_SNAPSHOT, 10-K p. 51
    "debt": 6210,                              # f-score C8
    "cash": 6595,                              # data.ADOBE_SNAPSHOT cash and short-term investments, 10-K p. 47
}
ADOBE_QUALITY_FY2024 = {"revenue": 21505, "operating_income": 7741}      # history E8, E9


def test_adobe_passes_the_health_checks():
    checks = run_quality(ADOBE_QUALITY_FY2025, ADOBE_QUALITY_FY2024)
    assert all(checks.values())
    assert v.quality_verdict("Technology", checks, a.QUALITY_NOT_TESTED_SECTORS) == "passed"


def test_debt_check_with_net_cash_and_with_no_earnings():
    with_net_cash = dict(ADOBE_QUALITY_FY2025)              # Multiples C63: net debt / EBITDA is -0.04, net cash
    assert run_quality(with_net_cash, ADOBE_QUALITY_FY2024)["debt_manageable"] is True
    debt_no_earnings = dict(ADOBE_QUALITY_FY2025, cash=0, operating_income=-900, depreciation_and_amortisation=818)
    assert run_quality(debt_no_earnings, ADOBE_QUALITY_FY2024)["debt_manageable"] is False
    just_over = dict(ADOBE_QUALITY_FY2025, cash=0, debt=2.5 * (8706 + 818))            # exactly 2.5x is not under
    assert run_quality(just_over, ADOBE_QUALITY_FY2024)["debt_manageable"] is False


def test_revenue_and_margin_limits_sit_at_five():
    last = {"revenue": 100.0, "operating_income": 30.0}
    base = dict(ADOBE_QUALITY_FY2025)
    on_the_line = dict(base, revenue=95.0, operating_income=95.0 * 0.25)       # down 5% exactly, margin down 5 points
    assert run_quality(on_the_line, last)["revenue_holding_up"] is True
    assert run_quality(on_the_line, last)["margin_holding_up"] is True
    worse = dict(base, revenue=94.0, operating_income=94.0 * 0.24)
    assert run_quality(worse, last)["revenue_holding_up"] is False
    assert run_quality(worse, last)["margin_holding_up"] is False


def test_banks_and_property_trusts_are_not_tested_and_gaps_are_marked():
    checks = run_quality(ADOBE_QUALITY_FY2025, ADOBE_QUALITY_FY2024)
    assert v.quality_verdict("Financial Services", checks, a.QUALITY_NOT_TESTED_SECTORS) == "not tested"
    assert v.quality_verdict("Real Estate", checks, a.QUALITY_NOT_TESTED_SECTORS) == "not tested"
    gap = run_quality(dict(ADOBE_QUALITY_FY2025, capex=None), ADOBE_QUALITY_FY2024)
    assert gap["free_cash_flow_positive"] is None
    assert v.quality_verdict("Technology", gap, a.QUALITY_NOT_TESTED_SECTORS) == "data missing"


def run_price(price, high, stock_3m, sector_3m):
    return v.price_test(price, high, stock_3m, sector_3m, a.SCREEN_MIN_BELOW_HIGH, a.SCREEN_MIN_SECTOR_GAP)


def test_adobe_price_is_oversold_on_the_fall_from_its_high():
    # Plan doc example, Yahoo 7 Dec 2026: price $214.91, 52-week high $362.71, so 40.7% below the high.
    result = run_price(214.91, 362.71, None, None)
    assert result["below_high"] == pytest.approx(214.91 / 362.71 - 1)
    assert result["below_high"] == pytest.approx(-0.4075, abs=1e-4)
    assert result["passed"] is True


def test_price_test_on_the_sector_gap_alone():
    # Plan doc example: tech up 6% in 3 months, the stock down 8%, so 14 points behind; only 10% below its high.
    result = run_price(90, 100, -0.08, 0.06)
    assert result["sector_gap"] == pytest.approx(-0.14)
    assert result["passed"] is True
    assert run_price(90, 100, -0.05, 0.06)["passed"] is False                   # 11 points behind, 10% below high


def test_price_test_limits_are_inclusive_and_gaps_do_not_pass():
    assert run_price(80, 100, None, None)["passed"] is True                     # exactly 20% below
    assert run_price(100, 100, 0.0, 0.12)["passed"] is True                     # exactly 12 points behind
    assert run_price(None, 100, None, None) == {"below_high": None, "sector_gap": None, "passed": False}


def test_period_return_over_63_trading_days():
    closes = [100.0] + [101.0] * 62 + [92.0]                     # 64 closes: the first is 63 trading days before the last
    assert v.period_return(closes, a.SCREEN_RETURN_TRADING_DAYS) == pytest.approx(-0.08)
    assert v.period_return(closes[1:], a.SCREEN_RETURN_TRADING_DAYS) is None        # one day too short
    assert v.period_return(None, a.SCREEN_RETURN_TRADING_DAYS) is None


def test_in_usd_turns_kroner_into_dollars():
    assert v.in_usd(394.7, 9.8886) == pytest.approx(39.915, abs=1e-3)      # Equinor, Norges Bank rate 7 Dec 2026
    assert v.in_usd(None, 9.8886) is None
    assert v.in_usd(100.0, None) is None


# ---------------------------------------------------------------------------
# The hit rate (screener step 7). Made-up prices with answers worked out by hand.
# ---------------------------------------------------------------------------

def test_plan_example_is_a_miss_by_three_points():
    # Plan doc: a pick goes from $100 to $105 (+5%) while XLK goes +8%, so its excess return is -3 points.
    days = a.HIT_RATE_HORIZONS_TRADING_DAYS["1 month"]
    stock = [100.0] + [101.0] * (days - 1) + [105.0]
    fund = [50.0] + [51.0] * (days - 1) + [54.0]
    assert v.return_after(stock, days) == pytest.approx(0.05)
    assert v.excess_return(stock, fund, days) == pytest.approx(-0.03)


def test_too_soon_to_judge_until_the_days_have_passed():
    days = a.HIT_RATE_HORIZONS_TRADING_DAYS["3 months"]
    assert v.return_after([100.0] * days, days) is None                   # 63 closes: day 63 has not come yet
    assert v.excess_return([100.0] * 100, [50.0] * days, days) is None
    assert v.return_after([], days) is None


def test_a_delisted_pick_keeps_its_last_price():
    days = a.HIT_RATE_HORIZONS_TRADING_DAYS["1 month"]
    stopped = [100.0, 90.0, 60.0]                                          # stopped trading after two days
    assert v.return_after(stopped, days) is None
    assert v.return_after(stopped, days, stopped_trading=True) == pytest.approx(-0.40)
    fund = [10.0] * days + [11.0]
    assert v.excess_return(stopped, fund, days, stopped_trading=True) == pytest.approx(-0.50)


def test_hit_rate_counts_only_picks_old_enough_and_shows_the_count():
    result = v.hit_rate([0.04, -0.03, 0.01, None, 0.0])
    assert result["hits"] == 2                              # 0.0 is level with the fund, not a hit
    assert result["count"] == 4
    assert result["rate"] == pytest.approx(0.5)
    assert result["average_excess"] == pytest.approx(0.005)
    assert v.hit_rate([None, None]) == {"hits": 0, "count": 0, "rate": None, "average_excess": None}


def test_hit_rate_horizons_are_one_three_and_six_months():
    assert list(a.HIT_RATE_HORIZONS_TRADING_DAYS.values()) == [21, 63, 126]


def test_days_between_counts_calendar_days():
    assert v.days_between("2026-12-04", "2026-12-14") == 10
    assert v.days_between("2026-12-31", "2027-01-07") == 7


# A terminal value that pays for its growth (option C): checks sheet, rows 30-41
# ---------------------------------------------------------------------------

INDUSTRY_RETURN_ON_CAPITAL = 0.2932     # checks C31: Damodaran EVA.html, Software (System & Application), Jan 2026


def run_base_case_paying_for_growth(industry_return_on_capital=INDUSTRY_RETURN_ON_CAPITAL, terminal_growth=None):
    return v.run_full_dcf(
        base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS, tax_rate=TAX_RATE,
        da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS, risk_free_rate=RISK_FREE_RATE, beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, share_price=SHARE_PRICE,
        shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS,
        terminal_growth_rate=TERMINAL_GROWTH_RATE if terminal_growth is None else terminal_growth,
        pay_for_growth=True, industry_return_on_capital=industry_return_on_capital,
    )


def test_return_on_new_capital_is_the_industry_figure_floored_at_the_wacc():
    assert v.return_on_new_capital_used(0.2932, 0.1093) == 0.2932      # checks C32
    assert v.return_on_new_capital_used(0.0343, 0.1093) == 0.1093      # below the WACC: use the WACC
    assert v.return_on_new_capital_used(None, 0.1093) == 0.1093        # no industry figure: use the WACC


def test_terminal_value_that_pays_for_growth_refuses_growth_at_or_above_the_wacc():
    with pytest.raises(ValueError):
        v.terminal_value_that_pays_for_growth(1000, 0.08, 0.08, 0.2)


def test_paying_for_growth_matches_checks_c32_to_c41():
    result = run_base_case_paying_for_growth()
    assert result["return_on_new_capital"] == close(0.2932)                     # C32
    assert result["terminal_reinvestment_rate"] == close(0.08526603001364257)   # C33
    assert result["final_year_nopat"] * (1 + TERMINAL_GROWTH_RATE) == close(11499.586616490389)   # C34
    assert result["terminal_value"] == close(124831.1624559925)                 # C36
    assert result["implied_share_price"] == close(272.21597040861394)           # C39
    assert result["implied_share_price"] / 305.60201673218938 - 1 == close(-0.109246812833807)    # C40
    next_year_fcf = result["final_year_nopat"] * (1 + TERMINAL_GROWTH_RATE) * (1 - result["terminal_reinvestment_rate"])
    assert next_year_fcf == close(10519.062518904238)                            # C35
    assert result["pv_of_terminal_value"] == close(74326.53422186912)           # C37
    assert result["enterprise_value"] == close(112040.19577875755)              # C38
    final_ebitda = result["revenues"][-1] * (OPERATING_MARGINS[-1] + DA_PCTS[-1])
    assert v.implied_exit_multiple(result["terminal_value"], final_ebitda) == close(8.492373527377366)   # C41


def test_paying_for_growth_leaves_the_forecast_years_alone():
    old, new = run_base_case(), run_base_case_paying_for_growth()
    assert new["pv_of_forecast"] == close(old["pv_of_forecast"])
    assert new["wacc"] == close(old["wacc"])


def test_the_old_terminal_value_is_still_the_default():
    result = run_base_case()
    assert result["return_on_new_capital"] is None
    assert result["implied_share_price"] == close(305.60201673218938)           # valuation C26 is unchanged


def test_unknown_industry_earns_the_wacc_like_check_one():
    # Excel check 1: type the WACC into C31 and C39 falls to about $243.98 (option A).
    assert run_base_case_paying_for_growth(None)["implied_share_price"] == close(243.9769246208877)


def test_terminal_growth_barely_matters_when_new_money_earns_the_wacc():
    # Excel check 2: at RONIC = WACC, terminal growth 2.5% -> 3.5% moves the price by only ~$1.48.
    at_25 = run_base_case_paying_for_growth(None)["implied_share_price"]
    at_35 = run_base_case_paying_for_growth(None, terminal_growth=0.035)["implied_share_price"]
    assert abs(at_35 - at_25) < 2


def test_the_growth_check_is_green_when_the_terminal_value_pays_for_its_growth():
    result = run_base_case_paying_for_growth()
    checks = v.sanity_checks(result, OPERATING_MARGINS, TAX_RATE, DA_PCTS, TERMINAL_GROWTH_RATE, 18.2, 0.0934, 0.0404,
                             0.75, 0.02)
    reinvest = checks["reinvestment"]
    assert reinvest["status"] == "green"
    assert reinvest["reinvestment_rate"] < 0                                   # year 5 itself still puts nothing back
    assert reinvest["terminal_reinvestment_rate"] == close(0.08526603001364257)   # checks C33
    assert reinvest["terminal_return_on_new_capital"] == close(0.2932)            # checks C32
    assert checks["exit_multiple"]["implied_multiple"] == close(8.492373527377366)  # checks C41


# The stable stage after the forecast (Haavard's fix B, 9 Dec 2026): checks sheet, rows 43-55
# ---------------------------------------------------------------------------

STABLE_BETA = 1.0          # checks C44: the market's beta


def run_base_case_with_stable_stage(wacc_override=None, industry_return_on_capital=INDUSTRY_RETURN_ON_CAPITAL):
    return v.run_full_dcf(
        base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS, tax_rate=TAX_RATE,
        da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS, risk_free_rate=RISK_FREE_RATE, beta=BETA,
        equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT, share_price=SHARE_PRICE,
        shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS,
        terminal_growth_rate=RISK_FREE_RATE,                                   # checks C47: stable growth = the risk-free rate, WACC C8
        wacc_override=wacc_override, pay_for_growth=True, industry_return_on_capital=industry_return_on_capital,
        stable_beta=STABLE_BETA,
    )


def test_stable_stage_wacc_uses_a_beta_of_one():
    debt_cost = v.after_tax_cost_of_debt(PRE_TAX_COST_OF_DEBT, TAX_RATE)
    rate = v.stable_stage_wacc(SHARE_PRICE, SHARES, DEBT, RISK_FREE_RATE, STABLE_BETA, EQUITY_RISK_PREMIUM, debt_cost)
    assert v.cost_of_equity(RISK_FREE_RATE, STABLE_BETA, EQUITY_RISK_PREMIUM) == close(0.097)    # checks C45: 9.70%
    assert rate == close(0.0934538071363916)                                                   # checks C46


def test_stable_stage_matches_checks_c46_to_c55():
    result = run_base_case_with_stable_stage()
    assert result["wacc"] == close(0.1092663186975655)                       # the forecast years keep WACC C29
    assert result["terminal_wacc"] == close(0.0934538071363916)              # C46
    assert result["return_on_new_capital"] == close(0.2932)                  # C48: industry ROC is above the stable WACC
    assert result["terminal_reinvestment_rate"] == close(0.18042291950886766)   # C49: 5.29% / 29.32%
    assert result["final_year_nopat"] * (1 + RISK_FREE_RATE) == close(11812.59975463681)   # C50
    assert result["terminal_value"] == close(238728.16644205526)              # C52
    assert result["pv_of_terminal_value"] == close(142142.69004372074)       # C53: discounted at the forecast WACC
    assert result["enterprise_value"] == close(179856.35160060917)           # C54
    assert result["implied_share_price"] == close(436.4197375317413)         # C55


def test_stable_stage_leaves_the_forecast_years_alone():
    old, new = run_base_case_paying_for_growth(), run_base_case_with_stable_stage()
    assert new["pv_of_forecast"] == close(old["pv_of_forecast"])


def test_without_a_stable_beta_the_terminal_wacc_is_the_forecast_wacc():
    result = run_base_case_paying_for_growth()
    assert result["terminal_wacc"] == close(result["wacc"])
    assert result["implied_share_price"] == close(272.21597040861394)       # checks C39 is unchanged


def test_a_typed_in_wacc_moves_the_stable_wacc_by_the_same_amount():
    result = run_base_case_with_stable_stage(wacc_override=0.12)
    assert result["wacc"] == 0.12
    assert result["terminal_wacc"] == close(0.12 + 0.0934538071363916 - 0.1092663186975655)
    assert v.stable_wacc_after_override(0.12, 0.11, 0.09) == close(0.10)


def test_stable_stage_floors_new_money_at_the_stable_wacc():
    result = run_base_case_with_stable_stage(industry_return_on_capital=None)
    assert result["return_on_new_capital"] == close(0.0934538071363916)


def test_stable_growth_at_or_above_the_stable_wacc_is_refused():
    with pytest.raises(ValueError):
        v.run_full_dcf(
            base_revenue=BASE_REVENUE, growth_rates=GROWTH_RATES, operating_margins=OPERATING_MARGINS,
            tax_rate=TAX_RATE, da_pcts=DA_PCTS, capex_pcts=CAPEX_PCTS, wc_pcts=WC_PCTS, risk_free_rate=RISK_FREE_RATE,
            beta=BETA, equity_risk_premium=EQUITY_RISK_PREMIUM, pre_tax_cost_of_debt=PRE_TAX_COST_OF_DEBT,
            share_price=SHARE_PRICE, shares=SHARES, debt=DEBT, cash_and_investments=CASH_AND_INVESTMENTS,
            terminal_growth_rate=0.095, pay_for_growth=True, industry_return_on_capital=0.2932, stable_beta=1.0,
        )


# Fast growers meet competition and their size (Haavard's option 2, 9 Dec 2026): starting point rows 148-160 (Nvidia)
# ---------------------------------------------------------------------------

def test_size_speed_limit_matches_the_ten_year_formula():
    assert v.size_growth_ceiling(0.173, 0.025, 10) == close(0.35388888888888886)   # C158: (17.3% - 0.55 x 2.5%) / 0.45
    assert v.size_growth_ceiling(0.173, 0.0529, 10) == close((0.173 - 0.55 * 0.0529) / 0.45)   # 31.98%


def test_a_growth_fade_from_the_ceiling_averages_the_limit():
    ceiling = v.size_growth_ceiling(0.173, 0.025, 10)
    assert v.average_rate(v.fade_growth_rates(ceiling, 0.025, 10)) == close(0.173)


def test_size_speed_limit_needs_two_years():
    with pytest.raises(ValueError):
        v.size_growth_ceiling(0.173, 0.025, 1)


def test_stable_stage_and_size_limit_constants_match_their_sources():
    assert a.STABLE_BETA == 1.0                                       # checks C44
    assert a.SIZE_LIMIT_REVENUE == 25000                              # starting point C155: $25bn (Base Rate Book bucket)
    assert a.SIZE_LIMIT_AVERAGE_GROWTH == close(0.173)                # C156: 15% real x Fed 2% inflation


# ---------------------------------------------------------------------------
# Market vs model: when the DCF price is far from the market price (11 Dec 2026)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("dcf_price, market_price, expected", [
    (448.49, 206.53, 448.49 / 206.53),     # Adobe, live Yahoo 11 Dec 2026: 2.17 times
    (477.17, 267.92, 477.17 / 267.92),     # Alphabet, live Yahoo 11 Dec 2026: 1.78 times
    (50.0, 95.0, 50.0 / 95.0),             # below the band: 0.53 times
    (661.24, 686.93, None),                # Meta, 0.96 times: inside the band
    (130.0, 100.0, None),                  # exactly 1.3: the limits count as inside
    (70.0, 100.0, None),                   # exactly 0.7
    (100.0, 0.0, None),                    # no market price
    (None, 100.0, None),                   # no DCF price
])
def test_the_market_gap_is_given_only_outside_the_band(dcf_price, market_price, expected):
    answer = v.market_gap(dcf_price, market_price, 0.7, 1.3)
    assert answer == (None if expected is None else pytest.approx(expected))


def test_adobe_at_its_11_dec_price_needs_revenue_to_shrink_about_nine_percent_a_year():
    # The Excel model's Adobe (snapshot, industry beta, stable stage) at Yahoo's 11 Dec 2026 price of $206.53. Live Yahoo
    # figures that day gave -9.17% a year (the overshoot plan's "about -9%"); the snapshot's slightly different inputs give -8.87%.
    import data, engine
    company = engine.apply_beta_choice(data.snapshot_source("ADBE"), use_yahoo_beta=False)
    inputs = engine.value_dcf(company)["dcf_inputs"]
    growth = v.reverse_dcf(
        inputs, 206.53, a.STABLE_GROWTH_RATE, None, a.REVERSE_DCF_SEARCH_RANGE, a.REVERSE_DCF_TOLERANCE,
    )["growth"]
    assert growth["model_average"] == pytest.approx(0.081)
    assert growth["implied_average"] == pytest.approx(-0.0887, abs=0.0005)
