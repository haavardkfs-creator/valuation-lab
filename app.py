"""The Valuation Lab page: shows a company's DCF and its peer multiples.

This file only draws. It fetches the figures with data.py, hands them to engine.py, which
works out every number through valuation.py, and puts what comes back on the page (guard
rail 5). Run it with: streamlit run app.py
"""

import datetime
import math
import os
import re
import textwrap
import zoneinfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import assumptions
import data
import engine
import explanations
import export
import theme
import valuation
# The steps that turn a company's figures into the page's numbers live in engine.py since 7 Dec 2026; their names are
# brought in here so the page (and its tests, which call some that the page itself no longer needs) can keep calling them as before.
from engine import (
    apply_adjustment,
    apply_adjustment_to_ttm,
    apply_quality,
    apply_ttm,
    build_dcf_inputs,
    company_overview,
    cost_of_debt,
    damodaran_industry,
    fast_grower_plan,
    forecast_assumptions,
    industry_cost_of_capital,
    industry_margin_cap,
    is_base_case,
    last_year_tax_rate,
    model_beta,
    model_wacc,
    run_valuation,
    tax_rate_was_replaced,
)

# The company the page opens on, and the only one with hand-chosen assumptions and peer multiples.
DEFAULT_TICKER = assumptions.BASE_CASE_TICKER

# How far a heatmap cell moves from the card colour towards green (above the market price) or red (below it).
# A price at the market price keeps the card colour; prices 50% or more away get the strongest tint. The colours
# themselves are theme.UP and theme.DOWN.
HEATMAP_FULL_TINT_GAP = 0.5
HEATMAP_STRONGEST_TINT = 0.4        # low enough that the text stays readable on every cell (4.5 contrast, checked in test_theme.py)
# The tint grows slowly near the market price and faster further away (the gap to the power 1.5), so cells close to
# the market price stay almost the card colour and only the far-off cells stand out (polish, 24 Nov 2026).
HEATMAP_TINT_CURVE = 1.5
HEATMAP_SCALE_STEPS = 10            # colour stops on each side of the market price, so Plotly's scale follows that curve
# The two lines of type in a heatmap cell: the price, larger and in the medium weight, and its upside, smaller and in the
# regular weight. Both are the cream text, because a green or red number fails the 4.5 contrast check on the strongest tints.
HEATMAP_PRICE_SIZE = 13             # px, the "table" step of the type scale
HEATMAP_UPSIDE_SIZE = 11            # px, the "label" step of the type scale
# Room on the left of a heatmap for its row labels and the row title in the corner above them: about 7 px for each
# character of the 11 px axis labels, plus a little space before the cells. The corner title wraps to the width of the
# longest row label, so it never needs more room than the labels themselves.
HEATMAP_LABEL_CHARACTER_WIDTH = 7   # px
HEATMAP_LABEL_GAP = 16              # px
HEATMAP_KEY_PREFIX = theme.HEATMAP_KEY_PREFIX   # the boxes round the two heatmaps, so theme.py's phone CSS can find them

# Every table is a plain st.table with lines between the rows only: no lines down the columns and no box round it, the
# way the best finance products lay out data (polish, 24 Nov 2026). theme.py's CSS does the type and the alignment.
TABLE_BORDER = "horizontal"

# The label of the small closed box that holds a section's notes on method (polish C, 24 Nov 2026).
READING_NOTES_LABEL = "How to read this"

# The six figures that make up a company's peers in a data package.
PEER_KEYS = ["peer_tickers", "peer_ev_sales", "peer_ev_ebitda", "peer_pe", "peer_ps", "peer_forward_pe"]

# Adobe's four peers from the Excel model (data.py's snapshot): the peer box starts with them, and while they are left
# unchanged their figures come from the snapshot, so Adobe's prices still match the workbook.
ADOBE_PEERS = list(data.ADOBE_SNAPSHOT["peer_tickers"])

# Guard rail 13: the footer every page of the app must show.
FOOTER_TEXT = "Valuation Lab is a learning project, not investment advice."

# Where the numbers come from, shown just above the footer line. The risk-free rate and the equity risk premium are the
# figures typed in by hand in data.py (the WACC table says the same), Adobe's base case is its own hand-checked set.
SOURCES_TEXT = (
    "Sources: share prices, financial statements, peers and news from Yahoo Finance (Financial Modeling Prep as a "
    "backup when Yahoo is not answering); risk-free rate and equity risk premium from Damodaran, 1 Nov 2026; interest-rate and inflation numbers from FRED; "
    "Adobe's base case from its FY2025 10-K."
)

# A few tickers to suggest when a company cannot be found.
EXAMPLE_TICKERS = ["ADBE", "AAPL", "MSFT", "KO", "NVDA"]

# How long the page remembers Yahoo's answer. Streamlit reruns the whole page on every
# slider move, so without this each move would ask Yahoo again. 15 minutes is a judgment
# call agreed with Haavard, not a rule from Yahoo.
LIVE_DATA_CACHE_SECONDS = 15 * 60

# How long the page remembers what changes only when a company reports, or hardly ever: the history, the
# last twelve months, and the suggested peers (which cost the most requests: up to 50 lookups for one
# company). Remembering them for hours instead of minutes means far fewer requests to Yahoo, which
# sometimes limits the app's shared server. Chosen with Haavard on 20 Nov 2026. Since 24 Nov 2026 (Haavard chose
# "save answers longer") the name search, the analysts' view, the one-year price chart and the news use it too.
# The share price and the peers' multiples, which move with the market, keep the shorter time above.
SLOW_DATA_CACHE_SECONDS = 6 * 60 * 60


def dollars(amount):
    """Write a number as a dollar price with two decimals, for example $305.60, and a negative one as −$12.50
    (the true minus sign in front of the dollar sign)."""
    return f"{theme.MINUS}${-amount:,.2f}" if amount < 0 else f"${amount:,.2f}"


def percent(rate):
    """Write a decimal rate as a percentage with one decimal, for example 0.215 as 21.5%. A rate
    too small to show is written 0.0%, never -0.0%.
    """
    text = f"{rate:.1%}"
    return "0.0%" if text == "-0.0%" else theme.with_true_minus(text)


def precise_percent(rate):
    """Write a decimal rate as a percentage with two decimals, for example 0.1093 as 10.93%. A rate
    too small to show is written 0.00%, never -0.00%.
    """
    text = f"{rate:.2%}"
    return "0.00%" if text == "-0.00%" else theme.with_true_minus(text)


def shift_from_points(points):
    """Turn a slider's percentage points into the decimal the model uses (1.5 points is 0.015),
    making sure a zero is a plain zero and never a negative one.
    """
    return points / 100 + 0.0



def number_word(number):
    """Write a small whole number as a word, for example 5 as "five" and 10 as "ten", for sentences about forecast years."""
    words = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
    return words.get(number, str(number))


def forecast_year_labels(company, years):
    """Name the forecast years: Adobe's fiscal years (FY2026 to FY2030), and for any other company "Year 1", "Year 2" and
    so on, as many as its forecast has (five, or ten for a fast grower).
    """
    if is_base_case(company):
        return assumptions.FORECAST_YEAR_LABELS
    return [f"Year {number}" for number in range(1, years + 1)]


# ---------------------------------------------------------------------------
# The shareable link: the page's address holds the company and the settings, so a link opens the same view
# ---------------------------------------------------------------------------

# The keys of the boxes that the link remembers (the ticker box's key is TICKER_BOX_KEY, further down). The peers and
# the one-off amount have one box per company, whose key is the name below with the ticker after it.
GROWTH_KEY = "growth_shift"
MARGIN_KEY = "margin_shift"
TERMINAL_GROWTH_KEY = "terminal_growth"
WACC_TICK_KEY = "wacc_tick"
WACC_KEY = "wacc_value"
PEERS_KEY_START = "peers_"
ONE_OFF_KEY_START = "oneoff_"
LINK_LOADED_KEY = "link_loaded"
COMPARE_KEY = "compare_ticker"          # the box in the Compare tab where the second company is typed
TAB_KEY = "open_tab"                    # which tab is open (its question, from TAB_LABELS); the link holds its short name
PEER_CHART_KEY = "peer_chart_multiple"  # the switch above the peer bar chart (Multiples tab)
# Only the open tab is drawn, and Streamlit forgets a box that is not drawn. These boxes sit inside a tab, so their
# settings are handed back to Streamlit on every redraw (keep_tab_settings) and survive a visit to another tab.
KEPT_TAB_SETTINGS = (PEERS_KEY_START, COMPARE_KEY, PEER_CHART_KEY)
# The page tests set this to check every tab's content in one run, as before tabs were drawn only when open. The page
# itself never sets it, so a reader always gets the lazy tabs.
DRAW_EVERY_TAB_KEY = "draw_every_tab"
SOURCE_NOTE_KEY = "source_note"        # the box under the header that says where the figures came from (CSS class st-key-source_note)
ABOUT_KEY = "about_company"          # the closed "About" box under the header (see draw_company_profile)
STORY_KEY = "price_story"            # the box under the headline cards with the plain sentence (see price_story)
MARKET_GAP_KEY = "market_gap"      # the "market vs model" line under that sentence (see market_gap_sentence)
# The hover note on that line. Written here, not in explanations.py, which holds only Haavard's own glossary wording.
MARKET_GAP_HELP = (
    "Shown when the DCF price is below 0.7 or above 1.3 times the market price. It runs the DCF backwards (the reverse "
    "DCF on the DCF tab): the average revenue growth a year, with the margin as modelled, at which the DCF equals "
    "today's price. The analysts' mean price target is from Yahoo Finance and is their opinion about the next twelve "
    "months, not a fact. A wide gap is a question to look into, not a buy or sell signal."
)
STRIP_KEY = "assumption_strip"          # the bordered strip of sliders under the header (its CSS class is st-key-assumption_strip)
SEARCH_BAR_KEY = theme.SEARCH_BAR_KEY   # the app's name, the ticker box and the name search, side by side at the top
PRESETS_KEY = "strip_presets"           # the "Try this" row of buttons under the tools (see draw_presets)
TOOLS_KEY = "strip_tools"               # the row of buttons under the sliders: WACC and rates, Scenarios, One-off items
YAHOO_BETA_KEY = "yahoo_beta"            # the tick box that swaps the industry beta for Yahoo's own
LIVE_RF_KEY = "live_risk_free"          # the tick box that swaps in today's 10-year Treasury yield
LAST_TICKER_KEY = "last_ticker"         # the company the page last drew, so the loading placeholder shows only for a new one
HOME_KEY = "on_home"                    # True while the home screen is showing (a first visit with no link), see draw_home

LINK_TICKER_PATTERN = re.compile(r"[A-Za-z0-9.^=\-]+")
COMPARE_MAX_OTHERS = 3                  # the Compare tab puts up to three companies next to the one on the page (four in all)
LINK_PEERS_PATTERN = re.compile(r"[A-Za-z0-9.^=\-, ]+")


def number_from_link(text, low, high, step):
    """Read a number from the address and make it fit a slider: None when it is not a plain number or lies outside
    low..high, otherwise the number moved to the nearest step the slider has.
    """
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value) or not low - 1e-9 <= value <= high + 1e-9:
        return None
    return round(round(value / step) * step, 6)


def settings_from_link(params):
    """Turn the words after the ? in the page's address (a dictionary of text) into the settings it holds: "ticker", "compare"
    (up to three more companies, separated by commas), "live_rf" (True when today's 10-year yield is used as the risk-free rate), "yahoo_beta" (True when Yahoo's beta is used instead of the industry's), "growth" and "margin" (in points), "terminal_growth" and "wacc" (decimals), "oneoff" ($ millions a year) and "peers" (text). The
    address is typed by anyone, so a setting that is missing, is not a number, lies outside what the sliders can show or has
    odd characters in it is simply left out, and the page starts that setting at its usual value.
    """
    settings = {}
    ticker = params.get("ticker", "")
    if ticker and len(ticker) <= assumptions.LINK_TICKER_MAX_CHARACTERS and LINK_TICKER_PATTERN.fullmatch(ticker):
        settings["ticker"] = ticker.upper()
    # The Compare box holds up to COMPARE_MAX_OTHERS tickers separated by commas; each must be a sensible ticker.
    compare = [part.strip() for part in params.get("compare", "").split(",") if part.strip()]
    if compare and len(compare) <= COMPARE_MAX_OTHERS and all(
        len(part) <= assumptions.LINK_TICKER_MAX_CHARACTERS and LINK_TICKER_PATTERN.fullmatch(part) for part in compare
    ):
        settings["compare"] = ",".join(part.upper() for part in compare)
    for name, low, high, step in (
        ("growth", assumptions.GROWTH_SHIFT_MIN_POINTS, assumptions.GROWTH_SHIFT_MAX_POINTS, assumptions.GROWTH_SHIFT_STEP_POINTS),
        ("margin", assumptions.MARGIN_SHIFT_MIN_POINTS, assumptions.MARGIN_SHIFT_MAX_POINTS, assumptions.MARGIN_SHIFT_STEP_POINTS),
    ):
        value = number_from_link(params.get(name), low, high, step)
        if value is not None:
            settings[name] = value
    for name, low, high, step in (
        ("terminal_growth", assumptions.TERMINAL_GROWTH_MIN, assumptions.TERMINAL_GROWTH_MAX, assumptions.TERMINAL_GROWTH_STEP),
        ("wacc", assumptions.WACC_SLIDER_MIN, assumptions.WACC_SLIDER_MAX, assumptions.WACC_SLIDER_STEP),
    ):
        # In the address these are percentages ("2.5"); the sliders hold decimals (0.025).
        try:
            decimal = float(params.get(name)) / 100
        except (TypeError, ValueError):
            continue
        value = number_from_link(decimal, low, high, step)
        if value is not None:
            settings[name] = value
    if params.get("live_rf") == "1":
        settings["live_rf"] = True
    if params.get("yahoo_beta") == "1":
        settings["yahoo_beta"] = True
    limit = assumptions.LINK_ONE_OFF_LIMIT_MILLIONS
    one_off = number_from_link(params.get("oneoff"), -limit, limit, 1)
    if one_off is not None:
        settings["oneoff"] = one_off
    peers = params.get("peers", "")
    if peers and len(peers) <= assumptions.LINK_PEERS_MAX_CHARACTERS and LINK_PEERS_PATTERN.fullmatch(peers):
        settings["peers"] = peers
    tab = params.get("tab", "")
    if tab in TAB_LINK_NAMES:
        settings["tab"] = TAB_LINK_NAMES[tab]
    return settings


def link_from_state(state):
    """Write the settings in `state` (the page's boxes, by key) as the words for the address, as text. Only a setting that
    differs from its usual value is written, so the plain page has a plain address. The peers and the one-off amount are
    those of the company in the ticker box.
    """
    def number(value):
        return f"{value:g}"

    ticker = str(state.get(TICKER_BOX_KEY, "")).strip().upper() or DEFAULT_TICKER
    params = {}
    if ticker != DEFAULT_TICKER:
        params["ticker"] = ticker
    compare = [part.strip().upper() for part in str(state.get(COMPARE_KEY, "")).split(",") if part.strip()]
    if compare:
        params["compare"] = ",".join(compare)
    if state.get(LIVE_RF_KEY):
        params["live_rf"] = "1"
    if state.get(YAHOO_BETA_KEY):
        params["yahoo_beta"] = "1"
    for name, key in (("growth", GROWTH_KEY), ("margin", MARGIN_KEY)):
        if state.get(key, 0.0) != 0.0:
            params[name] = number(state[key])
    if state.get(TERMINAL_GROWTH_KEY, assumptions.STABLE_GROWTH_RATE) != assumptions.STABLE_GROWTH_RATE:
        params["terminal_growth"] = number(round(state[TERMINAL_GROWTH_KEY] * 100, 4))
    if state.get(WACC_TICK_KEY) and WACC_KEY in state:
        params["wacc"] = number(round(state[WACC_KEY] * 100, 4))
    if state.get(ONE_OFF_KEY_START + ticker, 0.0) != 0.0:
        params["oneoff"] = number(state[ONE_OFF_KEY_START + ticker])
    peers = list(state.get(PEERS_KEY_START + ticker) or [])
    if peers and not (ticker == DEFAULT_TICKER and peers == ADOBE_PEERS):      # Adobe's own Excel peers need no mention
        params["peers"] = ", ".join(peers)
    tab = state.get(TAB_KEY, PAGE_TABS[0])
    if tab != PAGE_TABS[0]:                                                   # the Overview, the first tab, needs no mention
        params["tab"] = next(name for name, label in TAB_LINK_NAMES.items() if label == tab)
    return params


def load_link():
    """When a visit begins (and only then, so a reader's later changes are never undone), put the settings held in the page's
    address into the boxes. It runs before the boxes are drawn, which is the one moment a box's value may be set.
    """
    if st.session_state.get(LINK_LOADED_KEY):
        return
    st.session_state[LINK_LOADED_KEY] = True
    # A visit with nothing in the address starts on the home screen; a shared link opens straight on its view.
    st.session_state.setdefault(HOME_KEY, not dict(st.query_params))
    settings = settings_from_link(dict(st.query_params))
    ticker = settings.get("ticker", DEFAULT_TICKER)
    if "ticker" in settings:
        st.session_state[TICKER_BOX_KEY] = ticker
    if "compare" in settings:
        st.session_state[COMPARE_KEY] = settings["compare"]
    if "live_rf" in settings:
        st.session_state[LIVE_RF_KEY] = True
    if "yahoo_beta" in settings:
        st.session_state[YAHOO_BETA_KEY] = True
    for name, key in (
        ("growth", GROWTH_KEY), ("margin", MARGIN_KEY), ("terminal_growth", TERMINAL_GROWTH_KEY), ("wacc", WACC_KEY),
    ):
        if name in settings:
            st.session_state[key] = settings[name]
    if "wacc" in settings:
        st.session_state[WACC_TICK_KEY] = True
    if "oneoff" in settings:
        st.session_state[ONE_OFF_KEY_START + ticker] = settings["oneoff"]
    if "peers" in settings:
        # The peer box holds a list of tickers; the address holds them as text, separated by commas.
        st.session_state[PEERS_KEY_START + ticker] = parse_peer_tickers(settings["peers"], ticker, assumptions.MAX_TYPED_PEERS)[0]
    if "tab" in settings:
        st.session_state[TAB_KEY] = settings["tab"]


def keep_tab_settings():
    """Hand the settings of the boxes inside tabs (the peers, the Compare box, the peer chart switch) back to Streamlit at
    the start of every redraw, so they are kept while another tab is open and the box is not drawn."""
    for key in list(st.session_state):
        if str(key).startswith(KEPT_TAB_SETTINGS):
            st.session_state[key] = st.session_state[key]


def write_link():
    """Write the page's current settings into its address, so copying the address from the browser shares this view."""
    params = {} if st.session_state.get(HOME_KEY) else link_from_state(st.session_state)     # the home screen's address is bare
    if dict(st.query_params) != params:
        st.query_params.from_dict(params)


LINK_NOTE = "To share this view, copy the page's address from your browser: it holds the company and every setting on the page."


# The short hint under each slider: what it means in plain words. The page adds how much one point moves the price
# (see slider_hint), once the valuation has run.
SLIDER_HINTS = {
    "growth_rates": "Faster growth means more cash in every later year.",
    "operating_margins": "More profit kept from each dollar of sales.",
    "terminal_growth_rate": "Growth forever after the last forecast year. Small moves matter a lot.",
}


def slider_hint(input_name, change):
    """Write the hint under a slider: what it means, then how many dollars one more percentage point moves the share
    price, for example "More profit kept from each dollar of sales. +1 pt ≈ +$7.25 a share." `change` is None when it
    cannot be worked out, and then only the first part is written.
    """
    if change is None:
        return SLIDER_HINTS[input_name]
    sign = "+" if change >= 0 else theme.MINUS
    point = f"{assumptions.SLIDER_HINT_POINT * 100:+.0f} pt"
    return f"{SLIDER_HINTS[input_name]} {point} ≈ {sign}{dollars(abs(change))} a share."


def fill_slider_hints(hint_boxes, dcf_inputs, terminal_growth_rate, wacc_override):
    """Write the hint under each slider (see slider_hint), now that the valuation has run. A step the model cannot take
    (terminal growth raised to the WACC) leaves out the dollar figure.
    """
    for input_name, box in hint_boxes.items():
        try:
            change = valuation.price_change_per_point(
                dcf_inputs, terminal_growth_rate, wacc_override, input_name, assumptions.SLIDER_HINT_POINT,
            )
        except ValueError:
            change = None
        box.caption(dollar_text_for_markdown(slider_hint(input_name, change)))


# The "Try this" buttons under the sliders: a label and what each one sets the sliders to. The bear and bull cases use
# the same shifts as the Scenarios box (assumptions.py), so the price after a click matches the scenarios table there.
PRESETS = {
    "bear": ("Bear case", {
        "growth": assumptions.SCENARIO_BEAR_GROWTH_POINTS, "margin": assumptions.SCENARIO_BEAR_MARGIN_POINTS,
    }),
    "bull": ("Bull case", {
        "growth": assumptions.SCENARIO_BULL_GROWTH_POINTS, "margin": assumptions.SCENARIO_BULL_MARGIN_POINTS,
    }),
    "base": ("Back to base", {
        "growth": 0.0, "margin": 0.0, "terminal_growth": assumptions.STABLE_GROWTH_RATE, "wacc_tick": False,
    }),
}
PRESET_KEYS = {"growth": GROWTH_KEY, "margin": MARGIN_KEY, "terminal_growth": TERMINAL_GROWTH_KEY, "wacc_tick": WACC_TICK_KEY}


def apply_preset(name):
    """Move the sliders to one of the PRESETS. It runs when its button is clicked, before the page is drawn again, so
    the sliders show the new values.
    """
    for setting, value in PRESETS[name][1].items():
        st.session_state[PRESET_KEYS[setting]] = value


def draw_presets(box):
    """Draw the "Try this" row in `box` (the space draw_sliders kept for it): one button for each of the PRESETS, which
    moves the sliders for the reader. Drawn only once a company has loaded, so a not-found page has no extra buttons.
    """
    row = box.container(horizontal=True, vertical_alignment="center", key=PRESETS_KEY)
    row.markdown("Try this:")
    for name, (label, _settings) in PRESETS.items():
        row.button(label, key=f"preset_{name}", on_click=apply_preset, args=(name,))


def draw_sliders():
    """Draw the assumption strip under the header and return what it is set to: the growth shift, the margin shift, the
    terminal growth rate, the WACC the user chose (None when the box is unticked, meaning the model uses its own) and
    today's risk-free rate when that box is ticked (None otherwise). Three sliders sit side by side, each with an empty
    space under it for its hint (filled by fill_slider_hints once the valuation has run); the WACC and the
    risk-free rate are behind a "WACC and rates" button, because they are changed less often. Each starts at the base case.
    Also returns the row of buttons under the sliders, where the Scenarios and One-off items buttons go too, the
    hint spaces, and an empty space under that row for the "Try this" buttons (see draw_presets).
    """
    strip = st.container(border=True, key=STRIP_KEY)
    growth_column, margin_column, terminal_column = strip.columns(3, gap="large", vertical_alignment="top")
    growth_points = growth_column.slider(
        "Revenue growth, every year",
        min_value=assumptions.GROWTH_SHIFT_MIN_POINTS,
        max_value=assumptions.GROWTH_SHIFT_MAX_POINTS,
        value=0.0,
        step=assumptions.GROWTH_SHIFT_STEP_POINTS,
        key=GROWTH_KEY,
        format="%+.1f pts",
        help="Adds this many percentage points to every forecast year's growth. 0 is the base case; the table 'What the model assumes' shows the result.",
    )
    margin_points = margin_column.slider(
        "Operating margin, every year",
        min_value=assumptions.MARGIN_SHIFT_MIN_POINTS,
        max_value=assumptions.MARGIN_SHIFT_MAX_POINTS,
        value=0.0,
        step=assumptions.MARGIN_SHIFT_STEP_POINTS,
        key=MARGIN_KEY,
        format="%+.1f pts",
        help="Adds this many percentage points to every forecast year's operating margin. 0 is the base case; the table 'What the model assumes' shows the result.",
    )
    terminal_growth_rate = terminal_column.slider(
        "Terminal growth",
        min_value=assumptions.TERMINAL_GROWTH_MIN,
        max_value=assumptions.TERMINAL_GROWTH_MAX,
        value=assumptions.STABLE_GROWTH_RATE,
        step=assumptions.TERMINAL_GROWTH_STEP,
        key=TERMINAL_GROWTH_KEY,
        format="percent",
        help="How fast cash flow is assumed to grow forever after the last forecast year (year 5, or year 10 for a fast grower). The base case is the risk-free rate, 5.29%, because a mature company is assumed to grow with the whole market.",
    )
    hint_boxes = {
        "growth_rates": growth_column.empty(),
        "operating_margins": margin_column.empty(),
        "terminal_growth_rate": terminal_column.empty(),
    }
    tools = strip.container(horizontal=True, key=TOOLS_KEY)
    rates = tools.popover("WACC and rates")
    wacc_override = None
    if rates.checkbox(
        "Set the WACC myself",
        key=WACC_TICK_KEY,
        help="Unticked, the model works out its own WACC from the company's figures. Ticked, the slider sets it.",
    ):
        wacc_override = rates.slider(
            "WACC",
            min_value=assumptions.WACC_SLIDER_MIN,
            max_value=assumptions.WACC_SLIDER_MAX,
            value=assumptions.WACC_SLIDER_START,
            step=assumptions.WACC_SLIDER_STEP,
            key=WACC_KEY,
            format="percent",
            help="The rate that cash flows are discounted at. Higher means a lower price.",
        )
    rates.checkbox(
        "Use Yahoo's beta instead of the industry's", key=YAHOO_BETA_KEY,
        help=explanations.help_text("yahoo_beta"),
    )
    live_risk_free = draw_live_risk_free(rates)
    presets_box = strip.container()
    return (
        shift_from_points(growth_points), shift_from_points(margin_points), terminal_growth_rate, wacc_override, live_risk_free,
        tools, hint_boxes, presets_box,
    )


def draw_live_risk_free(box):
    """Draw, in `box`, the tick box "Use today's 10-year Treasury yield as the risk-free rate" under the WACC controls and return what to
    use: {"rate", "date"} when it is ticked and FRED answered, otherwise None (the model's own typed-in rate stays). When ticked
    it says what changes, and that Damodaran's equity risk premium was worked out with the older rate. When FRED cannot give
    the yield it says so and the model's own rate is used.
    """
    ticked = box.checkbox(
        "Use today's 10-year Treasury yield as the risk-free rate", key=LIVE_RF_KEY,
        help=explanations.help_text("live_risk_free"),
    )
    if not ticked:
        return None
    try:
        live = data.risk_free_from_macro(load_macro_backdrop())
    except ValueError as error:
        box.warning(f"Today's yield is not available ({error}) so the model's own risk-free rate is used.")
        return None
    box.caption(
        f"Risk-free rate {precise_percent(live['rate'])} (the 10-year yield on {day_text(live['date'])}, "
        f"from FRED) instead of {precise_percent(data.RISK_FREE_RATE)} (Damodaran). His {precise_percent(data.EQUITY_RISK_PREMIUM)} equity risk "
        "premium was worked out with the older rate, so the two do not quite fit together."
    )
    return live


def apply_live_risk_free(company, live):
    """Put today's 10-year yield into a company's figures as its risk-free rate (nothing changes when `live` is None). A company
    whose cost of debt was estimated as the risk-free rate plus a credit spread gets that estimate redone with the new rate.
    Marks the company so the WACC table can say where the rate came from.
    """
    if live is None:
        return company
    changed = dict(company, risk_free_rate=live["rate"], risk_free_is_live=True, risk_free_date=live["date"])
    if company.get("cost_of_debt_is_fallback"):
        changed["pre_tax_cost_of_debt"] = valuation.fallback_pre_tax_cost_of_debt(live["rate"], data.CREDIT_SPREAD)
    return changed


# The Explanations tab groups the glossary by where its terms appear on the page: the heading and the section of
# explanations.SECTION_TERMS it takes its terms from.
EXPLANATION_TOPICS = [
    ("The DCF", "dcf"),
    ("Behind the number", "behind_the_number"),
    ("Sensitivity", "sensitivity"),
    ("Multiples", "multiples"),
]


def draw_explanations_tab():
    """Draw the Explanations tab: every term in the glossary (explanations.py), in plain language, grouped by where
    it is used on the page. A term that belongs to several sections is shown once, under the first. Any term that is
    in no section is added at the end, so nothing in the glossary is ever left out of the tab.
    """
    st.subheader("Explanations")
    st.caption("Every term the page uses, in plain language, grouped by where it appears.")
    shown = []
    for heading, section in EXPLANATION_TOPICS:
        terms = [term for term in explanations.SECTION_TERMS[section] if term not in shown]
        if not terms:
            continue
        st.markdown(f"##### {heading}")
        for term in terms:
            title, text = explanations.EXPLANATIONS[term]
            st.markdown(f"**{title}**  \n{text}")
            shown.append(term)
    others = [term for term in explanations.EXPLANATIONS if term not in shown]
    if others:
        st.markdown("##### More terms")
        for term in others:
            title, text = explanations.EXPLANATIONS[term]
            st.markdown(f"**{title}**  \n{text}")
    st.markdown("##### Reading the page")
    st.caption("What the cards, price boxes and charts show: the same texts as the ? next to them.")
    for key, (title, _text) in explanations.HELP_TEXTS.items():
        st.markdown(f"**{title}**  \n{explanations.help_text(key)}")


def draw_dcf(company, dcf, wacc_is_set_by_user, terminal_growth_rate):
    """Draw the top of the DCF tab: the DCF price, the WACC (labelled as the user's own when it comes from the slider)
    and the terminal growth rate in use. The market price and the upside are in the header and are not repeated.
    """
    st.subheader("Discounted cash flow (DCF)")
    price_column, wacc_column, growth_column = st.columns(3)
    price_column.metric(
        "DCF implied price", dollars(dcf["implied_share_price"]), help=explanations.help_text("implied_share_price")
    )
    wacc_column.metric(
        "WACC (your setting)" if wacc_is_set_by_user else "WACC", percent(dcf["wacc"]),
        help=explanations.help_text("wacc"),
    )
    growth_column.metric(
        "Terminal growth", precise_percent(terminal_growth_rate), help=explanations.help_text("terminal_growth_rate")
    )


# The time zone the project states every time in (project instructions: Chicago time).
CHICAGO = "America/Chicago"


def chicago_now_text():
    """Say what the time is now in Chicago, for example "7 Dec 2026, 3:20 PM Chicago time", for the downloaded workbook."""
    from zoneinfo import ZoneInfo

    now = datetime.datetime.now(ZoneInfo(CHICAGO))
    return f"{now.day} {now:%b %Y}, {now.hour % 12 or 12}:{now:%M} {now:%p} Chicago time"


def draw_excel_download(company, dcf_inputs, dcf, terminal_growth_rate, year_labels):
    """Draw the "Download as Excel" button under the DCF numbers. The workbook (see export.py) is written only when the
    button is clicked, so it costs nothing on a slider move, and the click does not redraw the page."""
    st.download_button(
        "Download as Excel",
        data=lambda: export.valuation_workbook(company, dcf_inputs, dcf, terminal_growth_rate, year_labels, chicago_now_text()),
        file_name=f"{company['ticker']}-valuation-lab.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="excel_download", on_click="ignore", icon=":material/download:",
        help="This DCF as a workbook with live formulas: the inputs the page used (after your sliders) in blue, and every "
        "other number worked out from them in Excel, ending in the same price as the page.",
    )


def heat_colour(gap):
    """Work out the colour of a heatmap cell from how far its price is above (positive) or below (negative) the
    market price, as red, green and blue numbers: the card colour at the market price, moving towards green above it
    and red below it (slowly at first, see HEATMAP_TINT_CURVE), as far as HEATMAP_STRONGEST_TINT when the gap reaches
    HEATMAP_FULL_TINT_GAP.
    """
    strength = min(abs(gap) / HEATMAP_FULL_TINT_GAP, 1) ** HEATMAP_TINT_CURVE * HEATMAP_STRONGEST_TINT
    start = theme.hex_to_rgb(theme.SURFACE)
    target = theme.hex_to_rgb(theme.UP if gap >= 0 else theme.DOWN)
    return tuple(round(begin + (end - begin) * strength) for begin, end in zip(start, target))


def tint(price, market_price):
    """Pick a background colour for one heatmap cell: the card colour at the market price, greener the
    further above it, redder the further below it, with whichever text colour reads best on top.
    """
    red, green, blue = heat_colour((price - market_price) / market_price)
    text_colour = theme.readable_text_on(f"#{red:02X}{green:02X}{blue:02X}")
    return f"background-color: rgb({red}, {green}, {blue}); color: {text_colour}"


def heatmap_colourscale():
    """The colours of a heatmap as Plotly wants them: red-tinted at the lowest gap it shows, the card colour at the
    market price and green-tinted at the highest, with enough steps in between to follow the same curve as the
    tables (see heat_colour).
    """
    steps = 2 * HEATMAP_SCALE_STEPS
    positions = [step / steps for step in range(steps + 1)]
    return [[position, f"rgb{heat_colour((2 * position - 1) * HEATMAP_FULL_TINT_GAP)}"] for position in positions]


def heatmap_cell_text(price, gap):
    """The text inside one heatmap cell: the price on top, larger and in the medium weight, and its upside with an
    arrow underneath, smaller. A blank cell (no answer) stays empty.
    """
    if price is None:
        return ""
    return (
        f"<span style='font-size:{HEATMAP_PRICE_SIZE}px;font-weight:{theme.WEIGHT_MEDIUM}'>${price:,.0f}</span><br>"
        f"<span style='font-size:{HEATMAP_UPSIDE_SIZE}px'>{theme.change_text(gap, digits=0)}</span>"
    )


def break_even_edges(upsides):
    """Find the cell edges that separate a price above the market price from one below it, as the x and y points of a
    line Plotly can draw (None breaks the line between edges). The line then runs between cells, never across their
    numbers. A blank cell has no side, so no edge is drawn next to it.
    """
    xs, ys = [], []

    def above(row, column):
        """Whether a cell's price is at or above the market price (None for a blank cell)."""
        gap = upsides[row][column]
        return None if gap is None else gap >= 0

    for row in range(len(upsides)):
        for column in range(len(upsides[row])):
            here = above(row, column)
            if here is None:
                continue
            if column + 1 < len(upsides[row]) and above(row, column + 1) not in (None, here):
                xs += [column + 0.5, column + 0.5, None]
                ys += [row - 0.5, row + 0.5, None]
            if row + 1 < len(upsides) and above(row + 1, column) not in (None, here):
                xs += [column - 0.5, column + 0.5, None]
                ys += [row + 0.5, row + 0.5, None]
    return xs, ys


def base_label(label):
    """A row or column label in the gold of the base-case frame, so the base case can be found from the edges too."""
    return f"<span style='color:{theme.ACCENT}'>{label}</span>"


def sensitivity_headline(prices, share_price):
    """Say in one sentence how many of the combinations in a sensitivity table give a price above today's market price,
    and what the dashed line means. Blank cells are not counted.
    """
    above, total = valuation.cells_above_price(prices, share_price)
    if above == total:
        return f"All {total} combinations give a price above today's market price, so no assumption in this table brings the model down to it."
    if above == 0:
        return f"None of the {total} combinations reaches today's market price."
    return f"{above} of {total} combinations give a price above today's market price; the dashed line shows where the model equals it."


def sensitivity_heatmap(row_labels, column_labels, prices, share_price, base_cell, row_title, column_title):
    """Draw a sensitivity table as a heatmap laid out like a banker's spreadsheet: the column labels along the top,
    the row title in the top-left corner, and the base case's row and column labels in gold. Every cell shows its
    price and, smaller, its upside against the market price (with an arrow and a sign), tinted green above the
    market price and red below it. A dashed line runs along the cell edges where the price crosses the market price,
    and a gold frame marks the base case. A blank cell (no answer) stays empty. `base_cell` is the (row, column)
    position of the base case.
    """
    upsides = valuation.upside_grid(prices, share_price)
    rows, columns = range(len(row_labels)), range(len(column_labels))
    base_row, base_column = base_cell
    # A long label such as "4.10% (−4 pts)" goes on two lines, so the column labels fit side by side even on a phone
    # and the row labels leave more room for the cells.
    column_lines = [label.replace(" (", "<br>(") for label in column_labels]
    row_lines = [label.replace(" (", "<br>(") for label in row_labels]
    text = [[heatmap_cell_text(price, gap) for price, gap in zip(price_row, gap_row)] for price_row, gap_row in zip(prices, upsides)]
    customdata = [
        [[price, gap, row_labels[row], column_labels[column]] for column, (price, gap) in enumerate(zip(price_row, gap_row))]
        for row, (price_row, gap_row) in enumerate(zip(prices, upsides))
    ]
    figure = go.Figure(go.Heatmap(
        z=upsides, x=list(columns), y=list(rows),
        zmin=-HEATMAP_FULL_TINT_GAP, zmax=HEATMAP_FULL_TINT_GAP, colorscale=heatmap_colourscale(), showscale=False,
        text=text, texttemplate="%{text}", textfont={"color": theme.TEXT, "size": HEATMAP_PRICE_SIZE},
        customdata=customdata, hoverongaps=False, xgap=2, ygap=2,
        hovertemplate=(
            f"{row_title}: %{{customdata[2]}}<br>{column_title}: %{{customdata[3]}}<br>"
            "Price $%{customdata[0]:,.2f}<br>%{customdata[1]:+.1%} against the market price<extra></extra>"
        ),
    ))
    edge_xs, edge_ys = break_even_edges(upsides)
    figure.add_trace(go.Scatter(
        x=edge_xs, y=edge_ys, mode="lines", hoverinfo="skip", connectgaps=False,
        line={"color": theme.TEXT, "width": 2, "dash": "dash"},
    ))
    figure.add_shape(
        type="rect", x0=base_column - 0.5, x1=base_column + 0.5, y0=base_row - 0.5, y1=base_row + 0.5,
        line={"color": theme.ACCENT, "width": 2},
    )
    figure.update_xaxes(
        tickvals=list(columns), side="top", showgrid=False, zeroline=False,
        ticktext=[base_label(label) if column == base_column else label for column, label in enumerate(column_lines)],
        tickangle=0,
        title={"text": column_title, "font": {"size": HEATMAP_UPSIDE_SIZE, "color": theme.GREY}},
    )
    figure.update_yaxes(
        tickvals=list(rows), showgrid=False, zeroline=False, autorange="reversed", automargin=True,
        ticktext=[base_label(label) if row == base_row else label for row, label in enumerate(row_lines)],
    )
    # The row title sits in the top-left corner, beside the column labels, instead of turned on its side.
    label_texts = [line for label in row_lines for line in label.split("<br>")] + row_title.split()
    label_length = max(len(text) for text in label_texts)
    figure.add_annotation(
        text="<br>".join(textwrap.wrap(row_title, label_length)), xref="paper", yref="paper", x=0, y=1, xanchor="right", yanchor="bottom", showarrow=False,
        xshift=-8, align="right", font={"size": HEATMAP_UPSIDE_SIZE, "color": theme.GREY},
    )
    theme.style_figure(figure, height=110 + 56 * len(row_labels))
    figure.update_layout(margin={"l": label_length * HEATMAP_LABEL_CHARACTER_WIDTH + HEATMAP_LABEL_GAP, "r": 0, "t": 0, "b": 0})
    return figure


NOT_MEANINGFUL = "Not meaningful"       # shown when a number would mean nothing (no P/E for a loss)


def interest_cover_text(overview):
    """Write the interest cover: a multiple such as 33.1x, "No interest" for a company that pays
    none, or "Not available" when Yahoo has no interest figure.
    """
    if overview.get("interest_expense") is None:
        return "Not available"
    if overview["interest_expense"] == 0:
        return "No interest"
    return multiple_or_note(overview["interest_cover"], 1)


def share_count_text(overview):
    """Write the change in the share count as a value and a note under it: for example -9.3% and
    "over 3 years". The value is "Not available", with no note, when the history has too few years of
    share counts.
    """
    if overview.get("share_count_change") is None:
        return "Not available", None
    years = overview["share_count_years"]
    return percent(overview["share_count_change"]), f"over {years} year{'' if years == 1 else 's'}"


def percent_or_note(rate):
    """Write a rate as a percentage, or say it is not meaningful when it could not be worked out."""
    return NOT_MEANINGFUL if rate is None else percent(rate)


def multiple_or_note(multiple, decimals=1):
    """Write a multiple such as 14.6x, or say it is not meaningful when it could not be worked out."""
    return NOT_MEANINGFUL if multiple is None else f"{multiple:.{decimals}f}x"


def history_range_clause(label, implied, values):
    """Set an implied figure against the company's own history: say what range the figure had over
    the years and whether the implied one is above the best year, below the worst, or within the
    range. Returns an empty string when the history has no figure to compare with.
    """
    known = [value for value in values if value is not None]
    if not known:
        return ""
    best, worst = max(known), min(known)
    if implied > best:
        verdict = "above its best year"
    elif implied < worst:
        verdict = "below its worst year"
    else:
        verdict = "within that range"
    return (
        f" In its history {label} ranged from {percent(worst)} to {percent(best)}, so the implied "
        f"figure is {verdict}."
    )


def implied_margin_sentence(market_price, answer, history, years=5):
    """Say what operating margin the market price implies: the average over the forecast
    years against the model's, with revenue growth as modelled, and how that compares with the
    company's history. Says so plainly when no margin within the search range reaches the price.
    """
    if answer is None:
        return (
            f"No operating margin within {assumptions.REVERSE_DCF_SEARCH_RANGE * 100:.0f} points of the "
            f"model's makes the DCF equal the market price of {dollars(market_price)}."
        )
    sentence = (
        f"To justify the market price of {dollars(market_price)}, the market is pricing in an average "
        f"operating margin of {percent(answer['implied_average'])} over the {number_word(years)} forecast years, against "
        f"{percent(answer['model_average'])} in the model, with revenue growth as modelled."
    )
    if history is not None:
        margins = valuation.ratios_by_year(history["operating_income"], history["revenue"])
        sentence += history_range_clause("the operating margin", answer["implied_average"], margins)
    return sentence


def implied_growth_sentence(market_price, answer, history):
    """Say what revenue growth the market price implies: the average a year over the forecast
    years against the model's, with the margin as modelled, and how that compares with the
    company's history. Says so plainly when no growth within the search range reaches the price.
    """
    if answer is None:
        return (
            f"No revenue growth within {assumptions.REVERSE_DCF_SEARCH_RANGE * 100:.0f} points of the "
            f"model's makes the DCF equal the market price of {dollars(market_price)}."
        )
    sentence = (
        f"Or, holding the margin as modelled, an average revenue growth of {percent(answer['implied_average'])} "
        f"a year, against {percent(answer['model_average'])} in the model."
    )
    if history is not None:
        sentence += history_range_clause("revenue growth", answer["implied_average"], valuation.yearly_growth(history["revenue"]))
    return sentence


def draw_reverse_dcf(company, dcf_inputs, terminal_growth_rate, wacc_override, history):
    """Draw "What the market price implies": the operating margin, and separately the revenue
    growth, that would make the DCF equal today's market price, each against the model's and the
    company's history. It uses the page's current sliders, terminal growth and WACC.
    """
    st.subheader("What the market price implies")
    answers = valuation.reverse_dcf(
        dcf_inputs, company["share_price"], terminal_growth_rate, wacc_override,
        assumptions.REVERSE_DCF_SEARCH_RANGE, assumptions.REVERSE_DCF_TOLERANCE,
    )
    years = number_word(len(dcf_inputs["growth_rates"]))
    margin_column, growth_column = st.columns(2)
    margin_column.metric(
        "Operating margin it implies",
        "No answer" if answers["margin"] is None else percent(answers["margin"]["implied_average"]),
        help=f"The average operating margin over the {years} forecast years at which the DCF equals the market price, holding revenue growth as modelled.",
    )
    growth_column.metric(
        "Revenue growth it implies",
        "No answer" if answers["growth"] is None else percent(answers["growth"]["implied_average"]),
        help=f"The average revenue growth a year over the {years} forecast years at which the DCF equals the market price, holding the margin as modelled.",
    )
    # Each dollar sign is escaped with a backslash, because Streamlit reads text between two
    # unescaped dollar signs as a maths formula.
    count = len(dcf_inputs["growth_rates"])
    st.caption(implied_margin_sentence(company["share_price"], answers["margin"], history, count).replace("$", "\\$"))
    st.caption(implied_growth_sentence(company["share_price"], answers["growth"], history).replace("$", "\\$"))
    with reading_notes("reverse_dcf"):
        st.caption(
            "Each answer changes one thing and holds the other as modelled. They use the page's current "
            "settings (the sliders, the terminal growth and the WACC), so they move when you move those."
        )


def draw_scenario_boxes(tools):
    """Draw the scenario boxes behind a "Scenarios" button in `tools` (the row under the sliders) and return what they
    are set to: for the
    bear, base and bull cases, the shift in every year's operating margin and in every year's revenue
    growth (decimals; the base case is always no shift, so it is the DCF itself) and the probability
    of each (decimals). The boxes start at the defaults in assumptions.py.
    """
    limit = assumptions.SCENARIO_SHIFT_LIMIT_POINTS

    def shift_box(label, key, start, low, high):
        return st.number_input(
            label, min_value=low, max_value=high, value=start, step=assumptions.SCENARIO_SHIFT_STEP_POINTS,
            format="%+.1f", key=key,
        )

    def chance_box(label, key, start):
        return st.number_input(label, min_value=0, max_value=100, value=start, step=5, key=key)

    with tools.popover("Scenarios"):
        # Plain text rather than a caption: on an error page the strip is hidden but still drawn after the footer,
        # and the footer must stay the page's last caption.
        st.markdown(
            "Each scenario moves every forecast year's operating margin and revenue growth, in percentage "
            "points, on top of the sliders. The base case is the DCF itself."
        )
        bear_margin = shift_box("Bear: operating margin (points)", "scenario_bear_margin", assumptions.SCENARIO_BEAR_MARGIN_POINTS, -limit, 0.0)
        bear_growth = shift_box("Bear: revenue growth (points)", "scenario_bear_growth", assumptions.SCENARIO_BEAR_GROWTH_POINTS, -limit, 0.0)
        bull_margin = shift_box("Bull: operating margin (points)", "scenario_bull_margin", assumptions.SCENARIO_BULL_MARGIN_POINTS, 0.0, limit)
        bull_growth = shift_box("Bull: revenue growth (points)", "scenario_bull_growth", assumptions.SCENARIO_BULL_GROWTH_POINTS, 0.0, limit)
        bear_chance, base_chance, bull_chance = (
            chance_box(f"{name} probability (%)", f"scenario_{name.lower()}_chance", start)
            for name, start in zip(("Bear", "Base", "Bull"), assumptions.SCENARIO_PROBABILITIES_PERCENT)
        )
    return {
        "margin_shifts": [bear_margin / 100, 0.0, bull_margin / 100],
        "growth_shifts": [bear_growth / 100, 0.0, bull_growth / 100],
        "probabilities": [bear_chance / 100, base_chance / 100, bull_chance / 100],
    }


def reading_notes(name):
    """A small closed "How to read this" box under a section, holding the notes on method (what the colours mean, where
    the figures come from), so the numbers stay in front and the explanations are one click away. `name` keeps each
    box apart.
    """
    return st.expander(READING_NOTES_LABEL, key=f"{theme.READING_NOTES_KEY_PREFIX}{name}")


def draw_table(table, key=None):
    """Draw a table of figures in the page's one table style: lines between the rows only, numbers on the right. A
    `key` (theme.WACC_TABLE_KEY or theme.PEER_TABLE_KEY) puts it in a named box, so theme.py can mark its total row.
    """
    if key is None:
        st.table(table, border=TABLE_BORDER)
        return
    with st.container(key=key):
        st.table(table, border=TABLE_BORDER)


def change_colour(text):
    """The text colour for a change written with its arrow: sage for "▲" (up), terracotta for "▼" (down), nothing
    for no change. The arrow and the sign still say it without colour."""
    if text.startswith("▲"):
        return f"color: {theme.UP}"
    if text.startswith("▼"):
        return f"color: {theme.DOWN}"
    return ""


def scenario_table(scenarios, settings):
    """Lay the scenarios out as a table, one row each for bear, base and bull: how far the margin and
    growth move, how likely it is, the price it gives and how far that is from the market price.
    """
    rows = {}
    for number, name in enumerate(("Bear", "Base", "Bull")):
        rows[name] = {
            "Operating margin": points_text(settings["margin_shifts"][number]),
            "Revenue growth": points_text(settings["growth_shifts"][number]),
            "Probability": f"{settings['probabilities'][number]:.0%}",
            "Price": dollars(scenarios["prices"][number]),
            "vs market price": theme.change_text(scenarios["upsides"][number]),
        }
    return pd.DataFrame(rows).T


def draw_scenarios(company, dcf_inputs, terminal_growth_rate, wacc_override, settings):
    """Draw "Scenarios": the price in a bear, base and bull case and the probability-weighted price
    against today's market price. The cases and weights come from the Scenarios button under the sliders; the
    probabilities must add up to 100%, or the section says so instead of showing prices.
    """
    st.subheader("Scenarios")
    try:
        scenarios = valuation.run_scenarios(
            dcf_inputs, terminal_growth_rate, wacc_override, settings["margin_shifts"],
            settings["growth_shifts"], settings["probabilities"], company["share_price"],
            assumptions.SCENARIO_PROBABILITY_TOLERANCE,
        )
    except ValueError as error:
        st.warning(f"{error} Change the probabilities under Scenarios, beside the sliders.")
        return
    table = scenario_table(scenarios, settings)
    draw_table(table.style.map(change_colour, subset=["vs market price"]))
    weighted_column, gap_column = st.columns(2)
    weighted_column.metric(
        "Probability-weighted price", dollars(scenarios["weighted_price"]),
        help="Each scenario's price times its probability, added up.",
    )
    gap_column.metric(
        "Weighted price vs market", percent(scenarios["weighted_vs_market"]),
        help="The weighted price divided by today's market price, minus 1. Above 0% means the weighted price is higher than the market's.",
    )
    with reading_notes("scenarios"):
        st.caption(
            "Each scenario moves every year's operating margin and revenue growth by the amounts shown, "
            "on top of the sliders; the WACC and terminal growth are the same in all three. The weights are "
            "your judgment, not a fact: change them under Scenarios, beside the sliders."
        )


def draw_overview(overview):
    """Draw the overview: how fast the company is growing, what it earns, how much cash it
    makes for its price and how heavy its debt is, then what the market pays for it.
    """
    st.subheader("Overview")
    st.markdown("**What the market pays**")
    sales, ebitda, pe = st.columns(3)
    ps, forward_pe, _spare = st.columns(3)
    sales.metric("EV/Sales", multiple_or_note(overview["ev_sales"]), help=explanations.help_text("ev_sales"))
    ebitda.metric("EV/EBITDA", multiple_or_note(overview["ev_ebitda"]), help=explanations.help_text("ev_ebitda"))
    pe.metric("P/E", multiple_or_note(overview["pe"]), help=explanations.help_text("pe"))
    ps.metric("P/S", multiple_or_note(overview["ps"]), help=explanations.help_text("ps"))
    forward_pe.metric(
        "Forward P/E", multiple_or_note(overview["forward_pe"]), help=explanations.help_text("forward_pe"),
    )
    st.markdown("**Growth and profitability**")
    growth, margin, roic = st.columns(3)
    growth.metric("Revenue growth", percent_or_note(overview["revenue_growth"]), help="Last full year's revenue compared with the year before.")
    margin.metric("Operating margin", percent_or_note(overview["operating_margin"]), help="Operating profit (EBIT) as a share of revenue, last full year.")
    roic.metric(
        "ROIC", percent_or_note(overview.get("roic")),
        help="Return on invested capital: operating profit after tax divided by the money put into the business (debt plus equity, less cash), last fiscal year.",
    )
    st.markdown("**Cash, debt and shareholders**")
    cash_yield, leverage, cover = st.columns(3)
    conversion, shares_changed, _spare = st.columns(3)
    cash_yield.metric("Free cash flow yield", percent_or_note(overview["free_cash_flow_yield"]), help="Last full year's free cash flow divided by what the market says the company is worth.")
    leverage.metric("Net debt ÷ EBITDA", multiple_or_note(overview["net_debt_to_ebitda"], 2), help="Years of operating profit (before depreciation) needed to pay off net debt. Below 0 means more cash than debt.")
    cover.metric(
        "Interest cover", interest_cover_text(overview),
        help="Operating profit (EBIT) divided by the interest expense, last fiscal year: how many times profit pays the interest.",
    )
    conversion.metric(
        "Cash conversion", multiple_or_note(overview.get("cash_conversion"), 2),
        help="Free cash flow as the company reports it divided by net income, last fiscal year. Above 1.00x means more cash than profit.",
    )
    share_value, share_note = share_count_text(overview)
    shares_changed.metric(
        "Share count change", share_value, delta=share_note, delta_color="off", delta_arrow="off",
        help="The change in the diluted average number of shares over the years in the history. A fall means buybacks.",
    )
    if overview.get("ttm_period_end"):
        basis = (
            f"EV/Sales, EV/EBITDA, P/E, P/S and the operating margin are for the last twelve months (the four "
            f"quarters to {overview['ttm_period_end']}), like the peers'; the others are for the last fiscal "
            "year. All use today's share price."
        )
    elif overview.get("ttm_error"):
        basis = (
            f"Worked out from the last fiscal year and today's share price: the last twelve months are "
            f"not available ({overview['ttm_error']})."
        )
    else:
        basis = "Worked out from the last fiscal year and today's share price."
    st.caption(f"{basis} A number that would mean nothing (no P/E for a company that lost money) says so.")
    with reading_notes("overview"):
        st.caption(
            "Return on invested capital, cash conversion, interest cover and the share count change are for the last "
            "fiscal year. Return on invested capital counts a tax benefit as no tax, and is pushed up by buybacks that "
            "shrink equity; where equity is negative it is not meaningful. Cash conversion uses the free cash flow the "
            "company reports."
        )


def assumptions_table(dcf_inputs, year_labels):
    """Make the table of the assumptions the DCF really uses, one row per forecast year: revenue
    growth, operating margin, tax rate, and D&A, capex and working capital as a share of revenue
    (working capital is positive when it brings cash in). They are the figures after the sliders
    have moved them, as text with two decimals.
    """
    years = len(year_labels)
    return pd.DataFrame(
        {
            "Revenue growth": [precise_percent(rate) for rate in dcf_inputs["growth_rates"]],
            "Operating margin": [precise_percent(rate) for rate in dcf_inputs["operating_margins"]],
            "Tax rate": [precise_percent(dcf_inputs["tax_rate"])] * years,
            "D&A % of revenue": [precise_percent(rate) for rate in dcf_inputs["da_pcts"]],
            "Capex % of revenue": [precise_percent(rate) for rate in dcf_inputs["capex_pcts"]],
            "Working capital % of revenue": [precise_percent(rate) for rate in dcf_inputs["wc_pcts"]],
        },
        index=pd.Index(year_labels, name="Year"),
    )


def points_text(shift):
    """Write a decimal shift as percentage points with a sign, for example 0.015 as +1.5 points
    and 0 as +0.0 points.
    """
    return theme.with_true_minus(f"{shift * 100 + 0.0:+.1f} points")


def draw_assumptions(company, dcf_inputs, year_labels, dcf, terminal_growth_rate, wacc_is_set_by_user, growth_shift, margin_shift):
    """Draw "What the model assumes": the table of the numbers the DCF really uses, then one line
    with the terminal growth rate, the WACC and what the sliders are changing, so a slider's
    value is never mistaken for the assumption itself.
    """
    st.subheader("What the model assumes")
    draw_table(assumptions_table(dcf_inputs, year_labels))
    if is_base_case(company):
        where_from = "Adobe's assumptions are hand-chosen (the Projection sheet in the Excel model)."
    else:
        where_from = (
            "These are a starting point worked out from the company's own last reported year, "
            "not a forecast (see the note under the title)."
        )
    whose_wacc = "the WACC you set" if wacc_is_set_by_user else "the model's own WACC"
    with reading_notes("assumptions"):
        st.caption(
            f"{where_from} After year {len(dcf['free_cash_flows'])}, cash flow grows {precise_percent(terminal_growth_rate)} a "
            f"year for ever, discounted at {precise_percent(dcf['wacc'])} ({whose_wacc}). The sliders "
            f"are changing growth by {points_text(growth_shift)} and operating margin by "
            f"{points_text(margin_shift)} in every year; at +0.0 points the table is the base case."
        )


def provider_name(source_used):
    """Name the provider behind a source: "yahoo" and "live" are Yahoo Finance, "fmp" and "live_fmp"
    are Financial Modeling Prep. The frozen snapshot has no provider, so it gets Yahoo Finance, whose
    figures it was copied from.
    """
    return data.FMP_NAME if source_used in ("fmp", "live_fmp") else "Yahoo Finance"


def bridge_fmp_key():
    """Copy the Financial Modeling Prep key from Streamlit's private settings (the secrets file on
    this computer, or the Secrets box on Streamlit Cloud) into the environment, where data.py looks
    for it. With no key the backup is simply switched off. The key is never shown or stored here.
    """
    try:
        key = st.secrets["FMP_API_KEY"]
    except Exception:           # no secrets at all, or no such key: the backup stays off
        return
    if key:
        os.environ.setdefault("FMP_API_KEY", str(key))


def bridge_fred_key():
    """Copy the FRED key from Streamlit's private settings (the secrets file on this computer, or the Secrets box on
    Streamlit Cloud) into the environment, where data.py looks for it. With no key the macro section says it is
    not available. The key is never shown or stored here.
    """
    try:
        key = st.secrets["FRED_API_KEY"]
    except Exception:           # no secrets at all, or no such key: the macro section stays off
        return
    if key:
        os.environ.setdefault("FRED_API_KEY", str(key))


def wacc_sources(company, source_used):
    """Say, in plain words, where each input to the WACC comes from: typed in by hand, from
    Yahoo Finance today, from the frozen snapshot of the Excel model, or estimated. Returns a
    dictionary with one entry per input that has a source.
    """
    live = source_used != data.FALLBACK_SOURCE            # a provider today, not the snapshot
    provider = provider_name(source_used)
    snapshot_note = "Frozen snapshot of the Excel model"
    if company.get("cost_of_debt_is_fallback"):
        cost_of_debt = f"Estimate: the risk-free rate plus a typical credit spread ({provider} has no interest expense)"
    elif "pre_tax_cost_of_debt" in company:
        cost_of_debt = "The weighted average interest rate in the 10-K's debt notes"
    else:
        cost_of_debt = (
            "Estimate: last year's interest expense divided by debt, never below the risk-free rate plus "
            f"{precise_percent(assumptions.LOWEST_CREDIT_SPREAD)} (what the best-rated companies pay)"
        )
    return {
        "risk_free_rate": (
            f"Today's 10-year US Treasury yield from FRED, {day_text(company['risk_free_date'])}"
            if company.get("risk_free_is_live") else f"{data.MARKET_FIGURES_SOURCE} (typed in by hand)"
        ),
        "beta": (
            f"{DAMODARAN_BETA_SOURCE}, {industry_label(company['industry'])}, relevered for this company's debt: "
            "industry beta × (1 + (1 − tax) × debt ÷ equity)"
        ) if company.get("industry_unlevered_beta") is not None else (
            f"{provider}, 5-year monthly" if live else f"{snapshot_note} (Yahoo Finance, 5-year monthly)"
        ) + ("" if is_base_case(company) else ", adjusted: two-thirds of the observed beta plus one-third of the market's beta of 1"),
        "equity_risk_premium": f"{data.MARKET_FIGURES_SOURCE} (typed in by hand)",
        "pre_tax_cost_of_debt": cost_of_debt,
        "tax_rate": (
            "The forecast tax rate (the Projection sheet)" if is_base_case(company)
            else f"The normal US rate, because last year's was negative ({precise_percent(last_year_tax_rate(company))})"
            if tax_rate_was_replaced(company)
            else "Last year's rate: income tax divided by pre-tax income"
        ),
        "market_value_of_equity": (
            f"Today's share price from {provider}, times shares" if live
            else f"{snapshot_note}: share price times shares"
        ),
        "debt": (
            "The 10-K: current plus long-term debt" if is_base_case(company)
            else f"{provider}: current plus long-term debt"
        ),
    }


def beta_text(company, beta_used):
    """Write the beta the model uses: the industry beta with the industry's unlevered one and Yahoo's, for example
    1.31 (industry 1.25 without debt; Yahoo 1.38); for a company whose Yahoo beta was adjusted, add the observed one,
    for example 0.53 (observed 0.30).
    """
    if company.get("industry_unlevered_beta") is not None:
        return f"{beta_used:.2f} (industry {company['industry_unlevered_beta']:.2f} without debt; Yahoo {company['beta']:.2f})"
    if is_base_case(company):
        return f"{beta_used:.2f}"
    return f"{beta_used:.2f} (observed {company['beta']:.2f})"


def wacc_table(company, dcf_inputs, source_used):
    """Make the table that shows how the WACC is built, one step per row: the three inputs of
    the cost of equity, the cost of equity itself, the cost of debt and tax rate, the cost of
    debt after tax, the market values and weights of equity and debt, and the WACC. Returns the
    table and the breakdown behind it.
    """
    build = valuation.wacc_breakdown(
        share_price=dcf_inputs["share_price"],
        shares=dcf_inputs["shares"],
        debt=dcf_inputs["debt"],
        risk_free_rate=dcf_inputs["risk_free_rate"],
        beta=dcf_inputs["beta"],
        equity_risk_premium=dcf_inputs["equity_risk_premium"],
        pre_tax_cost_of_debt=dcf_inputs["pre_tax_cost_of_debt"],
        tax_rate=dcf_inputs["tax_rate"],
    )
    source = wacc_sources(company, source_used)
    rows = [
        ("Risk-free rate", precise_percent(dcf_inputs["risk_free_rate"]), source["risk_free_rate"]),
        ("Beta", beta_text(company, dcf_inputs["beta"]), source["beta"]),
        ("Equity risk premium", precise_percent(dcf_inputs["equity_risk_premium"]), source["equity_risk_premium"]),
        ("Cost of equity", precise_percent(build["cost_of_equity"]), "Risk-free rate + beta × equity risk premium"),
        ("Pre-tax cost of debt", precise_percent(dcf_inputs["pre_tax_cost_of_debt"]), source["pre_tax_cost_of_debt"]),
        ("Tax rate", precise_percent(dcf_inputs["tax_rate"]), source["tax_rate"]),
        ("Cost of debt after tax", precise_percent(build["after_tax_cost_of_debt"]), "Pre-tax cost of debt × (1 − tax rate)"),
        ("Market value of equity", f"${build['market_value_of_equity']:,.0f}m", source["market_value_of_equity"]),
        ("Debt", f"${build['debt']:,.0f}m", source["debt"]),
        ("Weight of equity", precise_percent(build["weight_of_equity"]), "Equity ÷ (equity + debt)"),
        ("Weight of debt", precise_percent(build["weight_of_debt"]), "Debt ÷ (equity + debt)"),
        ("WACC", precise_percent(build["wacc"]), "Weight of equity × cost of equity + weight of debt × cost of debt after tax"),
    ]
    table = pd.DataFrame(rows, columns=["Step", "Value", "Where it comes from"]).set_index("Step")
    return table, build


def wacc_explanation(build, used_wacc, wacc_is_set_by_user):
    """Say in one or two sentences why the WACC is what it is: how much of the funding is equity
    and what it costs, how much is debt and what it costs after tax, and the blend. If the reader
    set their own WACC, say that the DCF uses that instead.
    """
    if build["weight_of_debt"] == 0:
        sentence = (
            f"The company has no debt, so the WACC is just its cost of equity, "
            f"{precise_percent(build['cost_of_equity'])}."
        )
    else:
        sentence = (
            f"{build['weight_of_equity']:.0%} of the funding is equity, costing "
            f"{precise_percent(build['cost_of_equity'])}; {build['weight_of_debt']:.0%} is debt, costing "
            f"{precise_percent(build['after_tax_cost_of_debt'])} after tax. Blended, that is "
            f"{precise_percent(build['wacc'])}."
        )
    if wacc_is_set_by_user:
        sentence += (
            f" You have set the WACC to {precise_percent(used_wacc)}, so the DCF uses that instead "
            f"of the model's own {precise_percent(build['wacc'])}."
        )
    return sentence


def draw_wacc_build(company, dcf_inputs, source_used, dcf, wacc_is_set_by_user):
    """Draw "How the WACC is built": the table of steps with where each input comes from, and
    a sentence that says why the number is what it is.
    """
    st.subheader("How the WACC is built")
    table, build = wacc_table(company, dcf_inputs, source_used)
    draw_table(table, key=theme.WACC_TABLE_KEY)
    st.caption(wacc_explanation(build, dcf["wacc"], wacc_is_set_by_user))


def millions_text(amount):
    """Write a dollar amount in millions, for example $23,769m or −$281m, or a dash if missing."""
    if amount is None:
        return "–"
    return f"{theme.MINUS}${-amount:,.0f}m" if amount < 0 else f"${amount:,.0f}m"


def rate_text(rate):
    """Write a rate as a percentage, or a dash if it is missing."""
    return "–" if rate is None else percent(rate)


def multiple_or_dash(multiple):
    """Write a multiple with two decimals such as 1.38x, or a dash if it is missing."""
    return "–" if multiple is None else f"{multiple:.2f}x"


def history_ratios(history):
    """Work out the history's year-by-year ratios: revenue growth, operating margin, free cash
    flow margin, cash conversion (free cash flow over net income) and the yearly change in diluted
    shares (a fall means buybacks).
    """
    return {
        "revenue_growth": valuation.yearly_growth(history["revenue"]),
        "operating_margin": valuation.ratios_by_year(history["operating_income"], history["revenue"]),
        "fcf_margin": valuation.ratios_by_year(history["free_cash_flow"], history["revenue"]),
        "cash_conversion": [
            valuation.cash_conversion(free_cash_flow, net_income)
            for free_cash_flow, net_income in zip(history["free_cash_flow"], history["net_income"])
        ],
        "share_change": valuation.yearly_growth(history["diluted_shares"]),
    }


def history_table(history):
    """Make the history table, one column per year (oldest first) and one row per figure, as
    text, with a dash where Yahoo has no figure.
    """
    ratios = history_ratios(history)
    rows = {
        "Revenue": [millions_text(amount) for amount in history["revenue"]],
        "Revenue growth": [rate_text(rate) for rate in ratios["revenue_growth"]],
        "Operating income": [millions_text(amount) for amount in history["operating_income"]],
        "Operating margin": [rate_text(rate) for rate in ratios["operating_margin"]],
        "Net income": [millions_text(amount) for amount in history["net_income"]],
        "Free cash flow (reported)": [millions_text(amount) for amount in history["free_cash_flow"]],
        "Free cash flow margin": [rate_text(rate) for rate in ratios["fcf_margin"]],
        "Cash conversion (FCF ÷ net income)": [multiple_or_dash(value) for value in ratios["cash_conversion"]],
        "Diluted average shares": [
            "–" if shares is None else f"{shares:,.0f}m" for shares in history["diluted_shares"]
        ],
        "Yearly change in shares": [rate_text(rate) for rate in ratios["share_change"]],
    }
    return pd.DataFrame(rows, index=pd.Index(history["years"], name="Year")).T


def history_chart_data(history):
    """Make the data for the two history charts: revenue and reported free cash flow in $
    millions, and the operating margin and free cash flow margin ("FCF margin", short so the
    chart's legend fits) in percent of revenue. Years with no figure are left blank.
    """
    ratios = history_ratios(history)
    index = pd.Index(history["years"], name="Year")
    amounts = pd.DataFrame(
        {"Revenue": history["revenue"], "Free cash flow (reported)": history["free_cash_flow"]},
        index=index, dtype=float,
    )
    margins = pd.DataFrame(
        {
            "Operating margin": [None if rate is None else rate * 100 for rate in ratios["operating_margin"]],
            "FCF margin": [None if rate is None else rate * 100 for rate in ratios["fcf_margin"]],
        },
        index=index, dtype=float,
    )
    return amounts, margins


def first_and_last(values):
    """Find the positions of the first and the last figure that is not missing in a list, as (first, last), or None when
    fewer than two figures exist (there is no movement to describe).
    """
    positions = [position for position, value in enumerate(values) if value is not None and value == value]
    return (positions[0], positions[-1]) if len(positions) >= 2 else None


def history_amounts_headline(history):
    """Say in one sentence how revenue and reported free cash flow moved over the years in the history, from the first
    year that has a figure to the last. None when neither has two years of figures.
    """
    parts = []
    for name, key in (("Revenue", "revenue"), ("reported free cash flow", "free_cash_flow")):
        span = first_and_last(history[key])
        if span:
            first, last = span
            parts.append(
                f"{name} went from {theme.money_short(history[key][first])} in {history['years'][first]} to "
                f"{theme.money_short(history[key][last])} in {history['years'][last]}"
            )
    return "; ".join(parts) + "." if parts else None


def history_margins_headline(history):
    """Say in one sentence how the operating margin and the free cash flow margin moved over the history. None when
    neither has two years of figures.
    """
    ratios = history_ratios(history)
    parts = []
    for name, key in (("The operating margin", "operating_margin"), ("the free cash flow margin", "fcf_margin")):
        span = first_and_last(ratios[key])
        if span:
            first, last = span
            parts.append(
                f"{name} went from {ratios[key][first]:.1%} in {history['years'][first]} to {ratios[key][last]:.1%} "
                f"in {history['years'][last]}"
            )
    return "; ".join(parts) + "." if parts else None


def history_amounts_figure(history):
    """Draw revenue (the accent colour) and reported free cash flow (brown) for each year of the history, as bars in
    $ billions, in the same style as the other charts.
    """
    amounts, _margins = history_chart_data(history)
    figure = go.Figure([
        go.Bar(
            x=list(amounts.index), y=[None if value != value else value / 1000 for value in amounts[column]],
            name=name, marker={"color": colour},
            hovertemplate=f"<b>%{{x}}</b><br>{name} $%{{y:,.1f}} billion<extra></extra>",
        )
        for column, name, colour in (
            ("Revenue", "Revenue", theme.ACCENT), ("Free cash flow (reported)", "Reported free cash flow", theme.COMPARISON),
        )
    ])
    figure.update_yaxes(tickprefix="$", ticksuffix="B", tickformat=",.0f", gridcolor=theme.BORDER, zeroline=False)
    figure.update_xaxes(showgrid=False)
    theme.style_figure(figure, height=300)
    figure.update_layout(
        barmode="group", showlegend=True, legend={"orientation": "h", "y": 1.15, "x": 0},
        margin={"l": 0, "r": 0, "t": 30, "b": 0},
    )
    return figure


def history_margins_figure(history):
    """Draw the operating margin (the accent colour) and the free cash flow margin (grey) for each year of the history
    as lines, in percent of revenue, in the same style as the other charts.
    """
    _amounts, margins = history_chart_data(history)
    figure = go.Figure([
        go.Scatter(
            x=list(margins.index), y=[None if value != value else value for value in margins[column]],
            name=name, mode="lines+markers", line={"color": colour, "width": 2}, marker={"size": 6},
            hovertemplate=f"<b>%{{x}}</b><br>{name} %{{y:.1f}}%<extra></extra>",
        )
        for column, name, colour in (
            ("Operating margin", "Operating margin", theme.ACCENT), ("FCF margin", "Free cash flow margin", theme.GREY),
        )
    ])
    figure.update_yaxes(ticksuffix="%", gridcolor=theme.BORDER, zeroline=False, rangemode="tozero")
    figure.update_xaxes(showgrid=False)
    theme.style_figure(figure, height=300)
    figure.update_layout(
        showlegend=True, legend={"orientation": "h", "y": 1.15, "x": 0}, margin={"l": 0, "r": 0, "t": 30, "b": 0},
    )
    return figure


def free_cash_flow_note(history, overview, company_name):
    """Explain how the history's free cash flow (as the company reports it: cash from operations
    minus capital spending) differs from the model's, which is built from operating profit after
    tax, depreciation, capex and working capital. When both are known for the last year, quote them.
    """
    note = (
        "Free cash flow here is as the company reports it: cash from operations minus capital "
        "spending. The model builds its own free cash flow differently (operating profit after tax, "
        "plus depreciation, minus capex, plus working capital), so the two differ"
    )
    reported = history["free_cash_flow"][-1]
    modelled = overview["free_cash_flow"]
    if reported is not None and modelled is not None:
        note += f": for {company_name}'s last year, {millions_text(reported)} reported against {millions_text(modelled)} in the model."
    else:
        note += "."
    return note


def free_cash_flow_warning(history, overview, company_name):
    """Warn, in plain words, when the model's free cash flow for the last year is much higher than the
    one the company reports, which means something between operating profit and cash (interest, one-off
    costs) is left out of the model. Returns the sentence, or None when there is nothing to warn about.
    """
    check = valuation.free_cash_flow_check(
        overview["free_cash_flow"], history["free_cash_flow"][-1], assumptions.FREE_CASH_FLOW_RATIO_WARNING
    )
    if check is None or not check["warn"]:
        return None
    return (
        f"The model's free cash flow for {company_name}'s last year ({millions_text(overview['free_cash_flow'])}) "
        f"is {(check['ratio'] - 1) * 100:.0f}% above what the company reports "
        f"({millions_text(history['free_cash_flow'][-1])}). The model starts from operating profit, so costs "
        "between operating profit and cash (interest, one-off charges) may be missing from it: check them in the "
        "company's annual report before trusting the price, or adjust operating income under One-off items, beside the sliders."
    )


def margin_history_warnings(history, company_name):
    """Warn, in plain words, when the latest year's operating margin may not be typical: when it
    is far above or below the average of the earlier years (it may be a peak or a bottom), and when
    the margin has swung widely between its best and worst year (one year is a poor guide).
    Returns a list of sentences, empty when the margin looks steady or there are too few years.
    """
    margins = history_ratios(history)["operating_margin"]
    check = valuation.history_check(margins, assumptions.MINIMUM_HISTORY_YEARS)
    if check is None:
        return []
    warnings = []
    if abs(check["gap"]) > assumptions.MARGIN_VS_HISTORY_WARNING:
        above = check["gap"] > 0
        warnings.append(
            f"{company_name}'s latest operating margin ({percent(check['latest'])}) is "
            f"{abs(check['gap']) * 100:.1f} points {'above' if above else 'below'} the average of the earlier "
            f"years ({percent(check['earlier_average'])}). This year may be a {'peak' if above else 'bottom'}, so a "
            f"forecast that holds it flat could be too {'optimistic' if above else 'pessimistic'}."
        )
    if check["swing"] > assumptions.MARGIN_SWING_WARNING:
        known = [margin for margin in margins if margin is not None]
        warnings.append(
            f"The operating margin has swung by {check['swing'] * 100:.1f} points between its best "
            f"({percent(max(known))}) and worst ({percent(min(known))}) year. One year is a poor guide "
            "for a margin like that, so look at the whole history."
        )
    return warnings


def draw_history(history, error, overview, company_name):
    """Draw the history: yellow warnings when the latest margin may be a peak or a bottom, a table of
    the last few years (as many as Yahoo has, 4 or 5), two small charts, and notes on what the free
    cash flow and the share count mean here. If the history
    could not be fetched, say why instead; the rest of the page does not depend on it.
    """
    st.subheader("History")
    if history is None:
        st.caption(f"The history is not available right now. {error}")
        return
    for warning in margin_history_warnings(history, company_name):
        st.warning(warning)
    cash_flow_warning = free_cash_flow_warning(history, overview, company_name)
    if cash_flow_warning:
        # Each dollar sign is escaped with a backslash, because Streamlit reads text between two
        # unescaped dollar signs as a maths formula.
        st.warning(cash_flow_warning.replace("$", "\\$"))
    draw_table(history_table(history))
    amounts_column, margins_column = st.columns(2)
    amounts_headline = history_amounts_headline(history)
    if amounts_headline:
        amounts_column.markdown(
            f"**{dollar_text_for_markdown(amounts_headline)}**", help=explanations.help_text("history_amounts")
        )
    amounts_column.plotly_chart(history_amounts_figure(history), width="stretch", config=CHART_CONFIG)
    margins_headline = history_margins_headline(history)
    if margins_headline:
        margins_column.markdown(f"**{margins_headline}**", help=explanations.help_text("history_margins"))
    margins_column.plotly_chart(history_margins_figure(history), width="stretch", config=CHART_CONFIG)
    # Each dollar sign is escaped with a backslash, because Streamlit reads text between two
    # unescaped dollar signs as a maths formula.
    st.caption(free_cash_flow_note(history, overview, company_name).replace("$", "\\$"))
    with reading_notes("history"):
        st.caption(
            f"{provider_name(history.get('source'))} gives {len(history['years'])} years of figures for this company. Shares are "
            "the diluted average over each year, not the number outstanding that the valuation uses; a "
            "fall means buybacks. One year can be a peak or a bottom, so look at the direction, not "
            "just the latest number."
        )


def terminal_value_cautions(dcf, terminal_growth_rate):
    """List, in plain words, the reasons to treat this price with care because it rests mostly
    on the far future. Returns an empty list when neither check (the terminal value's share of
    enterprise value, and the gap between WACC and terminal growth) is past its limit.
    """
    cautions = []
    share = valuation.terminal_value_share(dcf["pv_of_terminal_value"], dcf["enterprise_value"])
    if share > assumptions.TERMINAL_VALUE_SHARE_WARNING:
        cautions.append(
            f"{share:.0%} of this company's value comes from after year {len(dcf['free_cash_flows'])} (the terminal value). "
            "The more a price rests on the far future, the less it can be trusted: small changes "
            "in the assumptions can move it a lot."
        )
    terminal_wacc = dcf.get("terminal_wacc", dcf["wacc"])
    gap = valuation.wacc_minus_terminal_growth(terminal_wacc, terminal_growth_rate)
    if gap < assumptions.WACC_GAP_WARNING:
        cautions.append(
            f"The WACC after the forecast ({precise_percent(terminal_wacc)}) is only {gap * 100:.1f} points above "
            f"terminal growth ({precise_percent(terminal_growth_rate)}). With a gap this small the "
            "terminal value is very sensitive: a small change in either number can move the price a lot."
        )
    return cautions


FED_ECONOMY_GROWTH = valuation.long_run_nominal_growth(
    assumptions.FED_LONG_RUN_REAL_GDP_GROWTH, assumptions.FED_LONG_RUN_INFLATION
)

CHECK_STATUS_WORDS = {"green": "Passes", "yellow": "Worth a second look", "none": "Not checked", "red": "Don't use this price"}
def industry_label(industry):
    """Name an industry the way the page shows it: Damodaran's row with Yahoo's name after it, for example
    "Restaurant/Dining, which Yahoo calls Restaurants", so a reader can find the row on his page. Just Yahoo's name when the map
    does not know it, or when both names are the same.
    """
    row = damodaran_industry(industry)
    if row is None or row == industry:
        return plain_text_for_markdown(industry)
    return plain_text_for_markdown(f"{row}, which Yahoo calls {industry}")


DAMODARAN_BETA_SOURCE = "Damodaran, Betas by Sector (US), unlevered beta corrected for cash, January 2026"
DAMODARAN_WACC_SOURCE = "Damodaran, Cost of Equity and Capital (US), data as of January 2026"
DAMODARAN_ROC_SOURCE = "Damodaran, Economic Value Added (EVA) by Sector (US), return on capital, January 2026"
FED_SOURCE = "Federal Reserve, Summary of Economic Projections, 16 Sep 2026, longer-run medians"


def check_rows(checks, industry, terminal_cautions):
    """Turn the five checks from valuation.sanity_checks into rows the tab shows: each with its status ("green",
    "yellow" or "none"), a title, one plain sentence with the numbers, the key of its ? text and where the outside
    figure comes from. `terminal_cautions` are the sentences terminal_value_cautions gives, used when row five is yellow.
    """
    exit_check = checks["exit_multiple"]
    years = exit_check["years"]
    if exit_check["implied_multiple"] is None:
        exit_sentence = f"Year {years} EBITDA is zero or negative, so there is no exit multiple to compare."
    elif exit_check["peer_median"] is None:
        exit_sentence = (
            f"The terminal value is {exit_check['implied_multiple']:.1f}x year {years} EBITDA, but there are too few peers "
            "with an EV/EBITDA to compare it with."
        )
    else:
        exit_sentence = (
            f"The terminal value is {exit_check['implied_multiple']:.1f}x year {years} EBITDA, against "
            f"{exit_check['peer_median']:.1f}x for peers today ({exit_check['share_of_peers']:.0%} of it)."
        )
        if exit_check["implied_multiple"] < 0:
            exit_sentence = (
                f"The terminal value is negative ({exit_check['implied_multiple']:.1f}x year {years} EBITDA): after the "
                "forecast, the model says the company is worth less than nothing, because its free cash flow is below zero."
            )
        elif exit_check["status"] == "yellow":
            exit_sentence += " The DCF values the company more richly in the future than peers are valued now."

    reinvest = checks["reinvestment"]
    money = rf"free cash flow \${reinvest['free_cash_flow']:,.0f}m against after-tax operating profit \${reinvest['nopat']:,.0f}m"
    reinvest_source = "From the model's own forecast."
    if reinvest["terminal_reinvestment_rate"] is not None:
        new_return = reinvest["terminal_return_on_new_capital"]
        wacc_used = reinvest.get("terminal_wacc", checks["wacc_vs_industry"]["wacc"])
        if new_return > wacc_used + 1e-12:
            earns = f"{percent(new_return)}, the industry's return on capital ({industry_label(industry)})"
            reinvest_source = DAMODARAN_ROC_SOURCE + "."
        else:
            earns = (
                f"{precise_percent(new_return)}, the WACC after the forecast (there is no higher industry figure to use)"
            )
        reinvest_sentence = (
            f"Yes. After year {years}, the model puts back {reinvest['terminal_reinvestment_rate']:.1%} of profit every year "
            f"to grow {precise_percent(checks['terminal_growth']['terminal_growth'])} a year forever, because new money is "
            f"assumed to earn {earns}."
        )
        if reinvest["reinvestment_rate"] <= 0:
            reinvest_sentence += (
                f" Year {years} itself puts nothing back ({money}); the terminal value no longer assumes that lasts."
            )
    elif reinvest["status"] == "yellow":
        reinvest_sentence = (
            f"Growth for free: in year {years} the company puts nothing back into the business ({money}), yet the model "
            f"grows it {precise_percent(checks['terminal_growth']['terminal_growth'])} a year forever. If new money earned only the "
            f"WACC, it would need to put back {reinvest['rate_needed_at_wacc']:.0%} of its profit."
        )
    else:
        reinvest_sentence = (
            f"In year {years} the company puts back {reinvest['reinvestment_rate']:.0%} of its profit ({money}), so each new "
            f"dollar must earn {percent(reinvest['return_on_new_capital'])}, against a WACC of "
            f"{precise_percent(checks['wacc_vs_industry']['wacc'])}."
        )

    wacc_check = checks["wacc_vs_industry"]
    if wacc_check["industry"] is None and damodaran_industry(industry) in assumptions.DAMODARAN_FINANCIAL_INDUSTRIES:
        wacc_sentence = (
            f"Damodaran's figures for banks, brokers and insurers ({industry_label(industry)}) are not used: their debt is "
            "raw material, not a way of paying for the business, so this check is left out."
        )
    elif wacc_check["industry"] is None:
        name = plain_text_for_markdown(industry) if industry else "this company's industry"
        wacc_sentence = f"There is no industry figure for {name} yet, so this check is left out."
    else:
        direction = "above" if wacc_check["gap"] >= 0 else "below"
        wacc_sentence = (
            f"Our WACC of {precise_percent(wacc_check['wacc'])} is {abs(wacc_check['gap']) * 100:.1f} points {direction} the "
            f"industry's {precise_percent(wacc_check['industry'])} ({industry_label(industry)})."
        )

    growth = checks["terminal_growth"]
    growth_sentence = (
        f"Terminal growth of {precise_percent(growth['terminal_growth'])} against the risk-free rate of "
        f"{precise_percent(growth['economy'])}, the growth our equity risk premium assumes for the whole market forever "
        f"(Damodaran). The Fed's long-run view is about {percent(FED_ECONOMY_GROWTH)} a year in dollars."
    )
    if growth["status"] == "yellow":
        growth_sentence += " No company can outgrow the market forever."

    share = checks["terminal_value_share"]
    if share["status"] == "yellow":
        share_sentence = " ".join(terminal_cautions)
    else:
        share_sentence = (
            f"{share['share']:.0%} of the value comes from after year {years}, under the {share['limit']:.0%} limit, and "
            f"the WACC is {share['wacc_gap'] * 100:.1f} points above terminal growth."
        )

    backstop = []
    cannot = checks.get("cannot_value") or {}
    if cannot.get("reason") == "too_high":
        backstop = [{"key": "cannot_value", "status": "red", "title": "This model can't value this company",
                     "sentence": (
                         f"The DCF price is {cannot['times_market']:,.0f} times today's market price, more than the "
                         f"{cannot['limit']:g} times limit. That is not a difference of opinion: one or more inputs, often "
                         "one unusual year, is far from normal, so the price means nothing."),
                     "help": explanations.help_text("check_cannot_value"),
                     "source": "From the model's own DCF and today's share price."}]
    elif cannot.get("reason") == "below_zero":
        backstop = [{"key": "cannot_value", "status": "red", "title": "This model can't value this company",
                     "sentence": (
                         "The DCF price is below zero. A share cannot be worth less than nothing: the forecast cash flows "
                         "are too low, often because the company lost money last year, and a DCF does not suit loss-makers."),
                     "help": explanations.help_text("check_cannot_value"),
                     "source": "From the model's own DCF and today's share price."}]

    return backstop + [
        {"key": "exit", "status": exit_check["status"], "title": "Exit multiple against peers",
         "sentence": exit_sentence, "help": explanations.help_text("check_exit_multiple"),
         "source": "Peers' EV/EBITDA from the peers tab."},
        {"key": "reinvestment", "status": reinvest["status"], "title": "Is growth paid for?",
         "sentence": reinvest_sentence, "help": explanations.help_text("check_reinvestment"),
         "source": reinvest_source},
        {"key": "wacc", "status": wacc_check["status"], "title": "WACC against the industry",
         "sentence": wacc_sentence, "help": explanations.help_text("check_wacc_industry"),
         "source": DAMODARAN_WACC_SOURCE + "."},
        {"key": "growth", "status": growth["status"], "title": "Terminal growth against the risk-free rate",
         "sentence": growth_sentence, "help": explanations.help_text("check_terminal_growth"),
         "source": FED_SOURCE + "."},
        {"key": "share", "status": share["status"], "title": "How much rests on the far future",
         "sentence": share_sentence, "help": explanations.help_text("check_terminal_value_share"),
         "source": "From the model's own DCF."},
    ]


def checks_headline(rows):
    """Say in one sentence how many checks pass, out of those that could be run. When the backstop is red, say first
    that the model can't value the company; it is not counted as one of the checks.
    """
    cannot = any(row["status"] == "red" for row in rows)
    rows = [row for row in rows if row["status"] != "red"]
    ran = [row for row in rows if row["status"] != "none"]
    passed = sum(row["status"] == "green" for row in ran)
    headline = f"{passed} of {len(ran)} checks pass."
    left_out = len(rows) - len(ran)
    if left_out:
        headline += f" {left_out} could not be run."
    if cannot:
        headline = "This model can't value this company. " + headline
    return headline


# What the page says about each limit an input can hit (see engine.limited_inputs), and where the limit comes from.
LIMIT_REASONS = {
    "petroleum": ("the highest rate Norway charges on oil and gas profit (22% company tax plus 71.8% special tax)",
                  "Norsk Petroleum, the petroleum tax system"),
    "oecd": ("the highest combined corporate tax rate in any OECD country (France)",
             "Tax Foundation, Corporate Tax Rates around the World, 2025"),
    "aaa_floor": ("the risk-free rate plus what the best-rated (AAA) companies pay, because nobody borrows cheaper",
                  "Damodaran, rating spreads for large non-financial firms, January 2026"),
    "beta_floor": ("the lowest beta of any whole industry (Utility, General)", "Damodaran, betas by industry, January 2026"),
    "beta_ceiling": ("the highest beta of any whole industry (Software, Internet)", "Damodaran, betas by industry, January 2026"),
}


def limit_sentence(limited):
    """Say in one sentence what one limited input was in the data, what the model used instead, and why, for example
    "Tax rate: 97.13% last year, so the forecast uses 78.00%, the highest rate Norway charges on oil and gas profit".
    """
    reason, _ = LIMIT_REASONS[limited["limit"]]
    if limited["input"] == "tax_rate":
        return (f"**Tax rate:** {precise_percent(limited['reported'])} last year, so the forecast uses "
                f"{precise_percent(limited['used'])}, {reason}.")
    if limited["input"] == "cost_of_debt":
        return (f"**Cost of debt:** interest divided by debt gives {precise_percent(limited['reported'])}, so the WACC uses "
                f"{precise_percent(limited['used'])}, {reason}.")
    return (f"**Beta:** {limited['reported']:.2f} measured ({limited['adjusted']:.2f} after the usual pull towards 1), so "
            f"the WACC uses {limited['used']:.2f}, {reason}.")


def draw_limited_inputs(company):
    """Draw, under the checks, one line for each input from the data that was outside the model's limits and what the
    model used instead (see engine.limited_inputs). Nothing is drawn when every input was inside them.
    """
    limited = engine.limited_inputs(company)
    if not limited:
        return
    st.markdown("**Inputs the model limited**")
    for item in limited:
        st.markdown(limit_sentence(item))
    sources = dict.fromkeys(LIMIT_REASONS[item["limit"]][1] for item in limited)
    st.caption("A figure this far from normal is usually one unusual year, not a lasting one. Limits from: "
               + "; ".join(sources) + ".")


def draw_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate):
    """Draw the "Does it hold up?" tab: a headline saying how many checks pass, then one row per check with its
    verdict in words, one sentence with the numbers, a ? with the idea and where the outside figure comes from.
    """
    checks, industry = run_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate)
    rows = check_rows(checks, industry, terminal_value_cautions(dcf, terminal_growth_rate))
    st.subheader("Does it hold up?")
    st.markdown(f"**{checks_headline(rows)}**")
    st.caption(
        "Five tests of whether the DCF's assumptions fit together and with the world outside it. A check worth a second "
        "look does not make the price wrong; it says which assumption to question first."
    )
    for row in rows:
        with st.container(key=f"{theme.CHECK_KEY_PREFIX}{row['status']}_{row['key']}"):
            st.markdown(f"**{CHECK_STATUS_WORDS[row['status']]}: {row['title']}**", help=row["help"])
            st.markdown(row["sentence"])
            st.caption(row["source"])
    draw_limited_inputs(company)


def football_field_headline(company_name, above, total):
    """Say in one sentence what the football field shows: how many valuation methods have a middle value above
    today's market price. None when there are no methods to count.
    """
    if total == 0:
        return None
    if above == total:
        return f"{company_name} trades below the middle value of every valuation method."
    if above == 0:
        return f"{company_name} trades above the middle value of every valuation method."
    return f"{company_name} trades below the middle value of {above} of {total} valuation methods."


def football_field_figure(rows, share_price):
    """Draw the football field: one horizontal bar per method from its low to its high price (the DCF in the
    accent colour, everything else in brown), a tick at its middle value, and a dashed vertical line at today's
    market price. `rows` is what valuation.football_field gives, top row first.
    """
    figure = go.Figure(go.Bar(
        y=[row["label"] for row in rows],
        x=[row["high"] - row["low"] for row in rows],
        base=[row["low"] for row in rows],
        orientation="h",
        width=0.5,
        marker={"color": [theme.ACCENT if row["kind"] == "dcf" else theme.COMPARISON for row in rows]},
        customdata=[[row["low"], row["high"]] for row in rows],
        hovertemplate="<b>%{y}</b><br>$%{customdata[0]:,.2f} to $%{customdata[1]:,.2f}<extra></extra>",
    ))
    with_middle = [row for row in rows if row["middle"] is not None]
    figure.add_trace(go.Scatter(
        x=[row["middle"] for row in with_middle],
        y=[row["label"] for row in with_middle],
        mode="markers",
        marker={"symbol": "line-ns", "size": 24, "color": theme.TEXT, "line": {"width": 3, "color": theme.TEXT}},
        hovertemplate="<b>%{y}</b><br>Middle value $%{x:,.2f}<extra></extra>",
    ))
    figure.add_vline(x=share_price, line={"color": theme.TEXT, "width": 2, "dash": "dash"})
    figure.add_annotation(
        x=share_price, y=1, yref="paper", yanchor="bottom", showarrow=False,
        text=f"Market price ${share_price:,.2f}", font={"color": theme.TEXT, "size": 12},
    )
    everything = [row["low"] for row in rows] + [row["high"] for row in rows] + [share_price]
    figure.update_xaxes(
        range=[min(everything) * 0.9, max(everything) * 1.05], tickprefix="$", tickformat=",.0f",
        gridcolor=theme.BORDER, zeroline=False,
    )
    figure.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    theme.style_figure(figure, height=90 + 48 * len(rows))
    figure.update_layout(margin={"l": 0, "r": 10, "t": 30, "b": 0})
    return figure


def draw_football_field(company, dcf, multiples, dcf_inputs, base_wacc, prices, analysts=None):
    """Draw the football field, the main chart: every way the page has of valuing the company, as a price range,
    against today's market price, with a sentence that says what it shows. The DCF bar covers the prices that have an
    answer when the WACC is moved 1 point either way and the terminal growth runs from 1.5% to 3.5% (the workbook's table, not
    the wider heatmap); each multiples bar covers the middle half of the peers. The 52-week range is included when the price history is there,
    and the analysts' price targets when `analysts` (see data.get_analyst_view) has them.
    """
    try:
        table = valuation.sensitivity_table(
            dcf_inputs, base_wacc, assumptions.FOOTBALL_FIELD_WACC_OFFSETS, assumptions.HEATMAP_TERMINAL_GROWTH_RATES,
            blank_impossible=True,
        )
        dcf_range = valuation.table_range(table["prices"])
    except ValueError:
        dcf_range = None            # no combination in the table has an answer at all: see draw_heatmap
    trading = None if prices is None else valuation.trading_range([price["close"] for price in prices])
    targets = None if analysts is None or analysts["targets"] is None else (
        analysts["targets"]["low"], analysts["targets"]["mean"], analysts["targets"]["high"]
    )
    rows = valuation.football_field(dcf_range, dcf["implied_share_price"], multiples, trading, targets)
    if not rows:
        return
    st.subheader("Where the price sits")
    if dcf_range is None:
        st.caption(
            f"The DCF bar is left out: this company's WACC ({percent(base_wacc)}) is too close to the terminal growth "
            "rates in the table for any of its prices to be worked out."
        )
    headline = football_field_headline(company["company_name"], *valuation.methods_above_price(rows, company["share_price"]))
    if headline:
        st.markdown(f"**{headline}**", help=explanations.help_text("football_field"))
    st.plotly_chart(football_field_figure(rows, company["share_price"]), width="stretch", config=CHART_CONFIG)
    with reading_notes("football_field"):
        st.caption(
            "Each bar is a way of valuing the company: the gold bar is the DCF with the WACC a point either way and terminal growth from 1.5% to 3.5%, "
            "the brown bars cover the middle half of the peers' multiples (25th to 75th percentile), the analysts' price "
            "targets (when Yahoo Finance has them) and the share's own 52-week range. The cream tick is the middle value "
            "(the mean, for the analysts), and the dashed line is today's market price."
        )


def analyst_headline(company_name, view, share_price, dcf_price):
    """Say in one sentence what analysts think: the consensus rating and how many analysts, and where their mean price
    target is against today's market price, then (when there is a DCF) whether the model's DCF value is above or below
    that target. Gives only the parts Yahoo has, and None when it has neither a rating nor a target.
    """
    parts = []
    rating = view["rating"]
    if rating:
        count = f" ({view['analysts']} analysts)" if view["analysts"] else ""
        parts.append(f"Analysts rate {company_name} {rating.lower()}{count}")
    targets = view["targets"]
    if targets:
        gap = targets["mean"] / share_price - 1
        direction = "above" if gap > 0 else "below" if gap < 0 else "the same as"
        target = f"their mean price target of {dollars(targets['mean'])} is {percent(abs(gap)) + ' ' if gap else ''}{direction} today's price"
        parts.append(target if parts else f"Analysts' mean price target for {company_name} of {dollars(targets['mean'])} is {percent(abs(gap)) + ' ' if gap else ''}{direction} today's price")
    if not parts:
        return None
    sentence = "; ".join(parts) + "."
    if targets and dcf_price is not None:
        relation = "above" if dcf_price > targets["mean"] else "below" if dcf_price < targets["mean"] else "the same as"
        sentence += f" The model's DCF value of {dollars(dcf_price)} is {relation} that target."
    return sentence


def target_range_text(low, high):
    """Write the range of the analysts' price targets in the space of a small card, for example "$140 – 373": whole dollars
    from 100 up, cents below that (where they matter), and one dollar sign only, because Streamlit reads text between
    two unescaped dollar signs as a maths formula.
    """
    decimals = 0 if high >= 100 else 2
    return f"{dollars(low) if decimals else f'${low:,.0f}'} – {high:,.{decimals}f}"


def analyst_split_figure(counts):
    """Draw how analysts split as one stacked bar: Buy (strong buy and buy, green), Hold (grey) and Sell (sell and strong sell,
    red), each labelled with its number. Hovering gives the exact counts of the five ratings. The words and the
    numbers say it too, so the colours are never the only signal.
    """
    groups = [
        ("Buy", counts["strong_buy"] + counts["buy"], theme.UP, f"Strong buy {counts['strong_buy']}, buy {counts['buy']}"),
        ("Hold", counts["hold"], theme.GREY, f"Hold {counts['hold']}"),
        ("Sell", counts["sell"] + counts["strong_sell"], theme.DOWN, f"Sell {counts['sell']}, strong sell {counts['strong_sell']}"),
    ]
    figure = go.Figure([
        go.Bar(
            y=[""], x=[number], name=name, orientation="h", marker={"color": colour},
            text=[f"{name} {number}" if number else ""], textposition="inside", insidetextanchor="middle",
            textfont={"color": theme.CANVAS},
            hovertemplate=f"<b>{name}</b><br>{detail}<extra></extra>",
        )
        for name, number, colour, detail in groups
    ])
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    theme.style_figure(figure, height=90)
    figure.update_layout(barmode="stack", showlegend=False, margin={"l": 0, "r": 0, "t": 0, "b": 0})
    return figure


def draw_analyst_view(company, analysts, dcf_price):
    """Draw "Analyst view": what other analysts say, from Yahoo Finance: the consensus rating, the mean price target against
    today's price, the range of targets, how the analysts split, and a sentence that says it, with the model's DCF value
    beside it. A company with no coverage, or a search that could not be made, says so. These are other people's opinions,
    and the section says that.
    """
    st.subheader("Analyst view")
    if analysts is None:
        st.caption("The analysts' view is not available right now.")
        return
    if not data.has_analyst_coverage(analysts):
        st.caption(f"There is no analyst coverage of {company['company_name']} on Yahoo Finance.")
        return
    rating_column, target_column, range_column = st.columns(3)
    rating_column.metric(
        "Consensus rating", analysts["rating"] or "No consensus",
        delta=f"{analysts['analysts']} analysts" if analysts["analysts"] else None, delta_color="off", delta_arrow="off",
        help=explanations.help_text("analyst_rating"),
    )
    targets = analysts["targets"]
    if targets:
        target_column.metric(
            "Mean price target", dollars(targets["mean"]),
            delta=theme.change_text(targets["mean"] / company["share_price"] - 1),
            delta_color="off", delta_arrow="off", help=explanations.help_text("analyst_target"),
        )
        range_column.metric(
            "Target range", target_range_text(targets["low"], targets["high"]),
            delta="lowest to highest", delta_color="off", delta_arrow="off", help=explanations.help_text("analyst_range"),
        )
    else:
        target_column.metric("Mean price target", NOT_AVAILABLE, help=explanations.help_text("analyst_target"))
    headline = analyst_headline(company["company_name"], analysts, company["share_price"], dcf_price)
    if headline:
        st.markdown(f"**{dollar_text_for_markdown(headline)}**", help=explanations.help_text("analyst_split"))
    if analysts["counts"]:
        st.plotly_chart(analyst_split_figure(analysts["counts"]), width="stretch", config=CHART_CONFIG)
    with reading_notes("analysts"):
        st.caption(
            "Other analysts' opinions, from Yahoo Finance, not this app's advice. Price targets are set for about a year ahead "
            "and tend to run optimistic, so they are a comparison for the model, not a prediction."
        )


def waterfall_headline(dcf):
    """Say in one sentence how the enterprise value becomes a price per share: the net debt (or net cash) comes
    off (or on), and what is left is split across the shares.
    """
    net_debt = dcf["net_debt"]
    sentence = (
        f"{theme.money_short(dcf['enterprise_value'])} of enterprise value "
        f"{'plus' if net_debt < 0 else 'less'} {theme.money_short(abs(net_debt))} of net "
        f"{'cash' if net_debt < 0 else 'debt'} is {theme.money_short(dcf['equity_value'])} of equity, "
        f"or {dollars(dcf['implied_share_price'])} a share."
    )
    return sentence


def valuation_waterfall(dcf):
    """Draw how the DCF value is built: the present value of the forecast years (five, or ten for a fast grower) and of the terminal value
    add up to the enterprise value, net cash adds (or net debt takes away) and what is left is the equity value.
    Bars are in $ billions; the gold steps add, the red one subtracts, and the light sand bars are the totals.
    """
    net_debt = dcf["net_debt"]
    steps = [
        (f"Years 1-{len(dcf['free_cash_flows'])}", dcf["pv_of_forecast"], "relative"),
        ("Terminal value", dcf["pv_of_terminal_value"], "relative"),
        ("Enterprise value", dcf["enterprise_value"], "total"),
        ("Net cash" if net_debt < 0 else "Net debt", -net_debt, "relative"),
        ("Equity value", dcf["equity_value"], "total"),
    ]
    figure = go.Figure(go.Waterfall(
        x=[label for label, _amount, _kind in steps],
        y=[amount / 1000 for _label, amount, _kind in steps],
        measure=[kind for _label, _amount, kind in steps],
        text=[theme.money_short(amount) for _label, amount, _kind in steps],
        textposition="outside",
        textfont={"color": theme.TEXT},
        increasing={"marker": {"color": theme.ACCENT}},
        decreasing={"marker": {"color": theme.DOWN}},
        totals={"marker": {"color": theme.SAND}},
        connector={"line": {"color": theme.GREY, "width": 1}},
        hovertemplate="<b>%{x}</b><br>$%{y:,.1f} billion<extra></extra>",
    ))
    figure.update_yaxes(tickprefix="$", ticksuffix="B", tickformat=",.0f", gridcolor=theme.BORDER, zeroline=False)
    figure.update_xaxes(showgrid=False)
    theme.style_figure(figure, height=320)
    figure.update_layout(margin={"l": 0, "r": 0, "t": 20, "b": 0})
    return figure


def cash_flow_headline(dcf, history):
    """Say in one sentence where free cash flow is forecast to go: from the last year the company reported (when
    the history is there and has it) to the last forecast year (year 5, or year 10 for a fast grower).
    """
    last_reported = None if history is None else history["free_cash_flow"][-1]
    final = theme.money_short(dcf["free_cash_flows"][-1])
    last_year = len(dcf["free_cash_flows"])
    if last_reported is None:
        return f"Free cash flow is forecast to reach {final} in year {last_year}."
    direction = "grow" if dcf["free_cash_flows"][-1] > last_reported else "fall"
    return (
        f"Free cash flow is forecast to {direction} from {theme.money_short(last_reported)} "
        f"(last reported year) to {final} in year {last_year}."
    )


def cash_flow_figure(year_labels, dcf, operating_margins, history):
    """Draw free cash flow year by year: the company's reported figures in brown, the model's forecast in the
    accent colour (bars, in $ billions), and the operating margin as a line on the right-hand axis. With no
    history only the forecast is drawn.
    """
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    history_labels = [] if history is None else list(history["years"])
    if history is not None:
        figure.add_trace(go.Bar(
            x=history_labels,
            y=[None if value is None else value / 1000 for value in history["free_cash_flow"]],
            name="Reported free cash flow", marker={"color": theme.COMPARISON},
            hovertemplate="<b>%{x}</b><br>Reported free cash flow $%{y:,.1f} billion<extra></extra>",
        ), secondary_y=False)
    figure.add_trace(go.Bar(
        x=list(year_labels), y=[value / 1000 for value in dcf["free_cash_flows"]],
        name="Forecast free cash flow", marker={"color": theme.ACCENT},
        hovertemplate="<b>%{x}</b><br>Forecast free cash flow $%{y:,.1f} billion<extra></extra>",
    ), secondary_y=False)
    margins = ([] if history is None else history_ratios(history)["operating_margin"]) + list(operating_margins)
    figure.add_trace(go.Scatter(
        x=history_labels + list(year_labels), y=margins, mode="lines+markers", name="Operating margin",
        line={"color": theme.TEXT, "width": 2}, marker={"size": 6},
        hovertemplate="<b>%{x}</b><br>Operating margin %{y:.1%}<extra></extra>",
    ), secondary_y=True)
    figure.update_yaxes(tickprefix="$", ticksuffix="B", tickformat=",.0f", gridcolor=theme.BORDER, zeroline=False,
                        secondary_y=False)
    figure.update_yaxes(tickformat=".1%", showgrid=False, secondary_y=True)     # margins sit close together: 37.0%, 37.5%, never 37%, 37%
    figure.update_xaxes(showgrid=False)
    theme.style_figure(figure, height=320)
    figure.update_layout(
        showlegend=True, legend={"orientation": "h", "y": 1.15, "x": 0}, margin={"l": 0, "r": 0, "t": 30, "b": 0},
        barmode="group",
    )
    return figure


def terminal_value_donut(dcf):
    """Draw how much of the enterprise value comes from the terminal value (everything after the last forecast year)
    against the forecast years: a ring with the percentage in the middle. The terminal slice turns red above
    TERMINAL_VALUE_SHARE_WARNING, the same limit the caution under the charts uses.
    """
    share = valuation.terminal_value_share(dcf["pv_of_terminal_value"], dcf["enterprise_value"])
    figure = go.Figure(go.Pie(
        labels=[f"Years 1-{len(dcf['free_cash_flows'])}", "Terminal value"],
        values=[dcf["pv_of_forecast"], dcf["pv_of_terminal_value"]],
        hole=0.65,
        sort=False,
        direction="clockwise",
        marker={"colors": [theme.COMPARISON, theme.DOWN if share > assumptions.TERMINAL_VALUE_SHARE_WARNING else theme.ACCENT],
                "line": {"color": theme.CANVAS, "width": 2}},
        textinfo="none",
        hovertemplate="<b>%{label}</b><br>$%{value:,.0f} million (%{percent})<extra></extra>",
    ))
    figure.add_annotation(
        text=f"<b>{share:.0%}</b><br>terminal value", x=0.5, y=0.5, showarrow=False,
        font={"color": theme.TEXT, "size": 16},
    )
    theme.style_figure(figure, height=320)
    figure.update_layout(showlegend=True, legend={"orientation": "h", "y": -0.05, "x": 0.1})
    return figure


def draw_charts(dcf, year_labels, operating_margins, history):
    """Draw the charts behind the headline price, each under a sentence that says what it shows: how the DCF value
    is built (a waterfall from the forecast years and the terminal value to the equity value), how free cash
    flow is forecast to move from the reported years, and how much of the value is the terminal value. The cautions
    for a price that rests mostly on the far future are in the "Does it hold up?" tab.
    """
    st.subheader("Behind the number")
    st.markdown(f"**{dollar_text_for_markdown(waterfall_headline(dcf))}**", help=explanations.help_text("waterfall"))
    st.plotly_chart(valuation_waterfall(dcf), width="stretch", config=CHART_CONFIG)
    cash_flow_column, donut_column = st.columns([3, 2])
    cash_flow_column.markdown(
        f"**{dollar_text_for_markdown(cash_flow_headline(dcf, history))}**", help=explanations.help_text("cash_flow_chart")
    )
    cash_flow_column.plotly_chart(
        cash_flow_figure(year_labels, dcf, operating_margins, history), width="stretch", config=CHART_CONFIG
    )
    share = valuation.terminal_value_share(dcf["pv_of_terminal_value"], dcf["enterprise_value"])
    donut_column.markdown(
        f"**{share:.0%} of the value comes from after year {len(dcf['free_cash_flows'])}.**", help=explanations.help_text("terminal_value_ring")
    )
    donut_column.plotly_chart(terminal_value_donut(dcf), width="stretch", config=CHART_CONFIG)
    with reading_notes("forecast_charts"):
        st.caption(
            "Brown bars are free cash flow as the company reports it; gold bars are the model's forecast, which starts from "
            "operating profit, so the two are not built the same way."
        )
    # Each dollar sign is escaped with a backslash, because Streamlit reads text between two
    # unescaped dollar signs as a maths formula.
    st.caption(
        f"Enterprise value of \\${dcf['enterprise_value']:,.0f} million is the {number_word(len(dcf['free_cash_flows']))} forecast "
        f"years (\\${dcf['pv_of_forecast']:,.0f} million) plus everything after year {len(dcf['free_cash_flows'])}, the "
        f"terminal value (\\${dcf['pv_of_terminal_value']:,.0f} million), both discounted to today. "
        f"The terminal value is "
        f"{valuation.terminal_value_share(dcf['pv_of_terminal_value'], dcf['enterprise_value']):.0%} "
        "of the enterprise value."
        + terminal_reinvestment_note(dcf)
    )


def terminal_reinvestment_note(dcf):
    """One sentence on what the terminal value puts back to pay for its growth, or nothing when the DCF grows the last
    free cash flow without reinvesting (the Excel valuation sheet's way)."""
    if dcf.get("terminal_reinvestment_rate") is None:
        return ""
    return (
        f" To keep growing after year {len(dcf['free_cash_flows'])}, the company puts back "
        f"{dcf['terminal_reinvestment_rate']:.1%} of its after-tax operating profit every year: terminal growth divided "
        f"by the {percent(dcf['return_on_new_capital'])} that new money is assumed to earn."
    )


def draw_sensitivity_numbers(prices_frame, share_price, base_cell):
    """Under a sensitivity heatmap, a closed box with the same prices as a plain table, so the exact figures are
    always there to read or copy. Cells are tinted like the heatmap and the base case is in the medium weight; a blank cell
    (no answer) shows a dash.
    """
    base_row, base_column = base_cell

    def style_cells(values):
        """Colour every cell and put the base case in the medium weight (the page uses no bold)."""
        styles = values.map(lambda price: "" if pd.isna(price) else tint(price, share_price))
        styles.iloc[base_row, base_column] += f"; font-weight: {theme.WEIGHT_MEDIUM}"
        return styles

    with st.expander("Show the numbers as a table"):
        draw_table(prices_frame.style.apply(style_cells, axis=None).format(dollars, na_rep="–"))


def draw_heatmap(company, dcf_inputs, base_wacc):
    """Draw the sensitivity heatmap: the implied share price (and its upside) at different WACCs (down the
    side) and terminal growth rates (along the top), coloured against the market price, with a dashed line where
    the model equals it. A pairing whose growth rate is not below its WACC has no answer and stays blank.
    """
    st.subheader("Sensitivity: price at different WACC and terminal growth")
    try:
        table = valuation.sensitivity_table(
            dcf_inputs,
            base_wacc,
            assumptions.HEATMAP_WACC_OFFSETS,
            assumptions.HEATMAP_TERMINAL_GROWTH_RATES,
            blank_impossible=True,
        )
    except ValueError:
        # A very low WACC can sit below every terminal growth rate in the table, where the formula has no
        # answer anywhere. The headline DCF is fine.
        st.caption(
            f"This table cannot be drawn: this company's WACC ({percent(base_wacc)}) is too close to "
            "the terminal growth rates in the table for the formula to give an answer."
        )
        return
    row_labels = [precise_percent(rate) for rate in table["wacc_rates"]]
    column_labels = [percent(rate) for rate in table["terminal_growth_rates"]]
    base_cell = (
        assumptions.HEATMAP_WACC_OFFSETS.index(0.0),
        assumptions.HEATMAP_TERMINAL_GROWTH_RATES.index(assumptions.STABLE_GROWTH_RATE),
    )
    st.markdown(
        f"**{sensitivity_headline(table['prices'], company['share_price'])}**", help=explanations.help_text("heatmap_wacc")
    )
    with st.container(key=f"{HEATMAP_KEY_PREFIX}wacc"):
        st.plotly_chart(
            sensitivity_heatmap(
                row_labels, column_labels, table["prices"], company["share_price"], base_cell, "WACC", "Terminal growth"
            ),
            width="stretch", config=CHART_CONFIG,
        )
    prices = pd.DataFrame(
        table["prices"],
        index=pd.Index(row_labels, name="WACC"),
        columns=pd.Index(column_labels, name="Terminal growth"),
    )
    draw_sensitivity_numbers(prices, company["share_price"], base_cell)
    blank_note = (
        " A blank cell has no answer: its growth rate is at or above its WACC."
        if any(price is None for row in table["prices"] for price in row) else ""
    )
    with reading_notes("heatmap_wacc"):
        st.caption(
            f"Each cell shows the price and how far it is above (▲, green) or below (▼, red) today's market price of "
            f"{dollars(company['share_price'])}. The dashed line runs where the model equals the market price, and the gold frame is "
            "the base case. The growth and margin sliders move the whole table.".replace("$", "\\$") + blank_note
        )


def shift_label(average, shift):
    """Label one row or column of the margin and growth table: the average the shift gives, with two
    decimals like the "What the model assumes" table, and the shift beside it, or "base" when there
    is no shift (for example 27.65% (-10 pts), or 37.65% (base)).
    """
    if shift == 0:
        return f"{precise_percent(average)} (base)"
    return f"{precise_percent(average)} ({theme.with_true_minus(f'{shift * 100:+.0f}')} pts)"


def draw_margin_growth_table(company, dcf_inputs, dcf, terminal_growth_rate, wacc_override):
    """Draw the second sensitivity table: the implied share price at different operating margins
    (down the side) and revenue growth (along the top), coloured against the market price like
    the WACC table. It uses the WACC the DCF uses, so the middle cell is the DCF price above.
    """
    st.subheader("Sensitivity: price at different margins and growth")
    table = valuation.margin_growth_table(
        dcf_inputs,
        terminal_growth_rate,
        wacc_override,
        assumptions.MARGIN_GROWTH_TABLE_MARGIN_SHIFTS,
        assumptions.MARGIN_GROWTH_TABLE_GROWTH_SHIFTS,
    )
    row_labels = [shift_label(average, shift) for average, shift in zip(table["margin_averages"], table["margin_shifts"])]
    column_labels = [shift_label(average, shift) for average, shift in zip(table["growth_averages"], table["growth_shifts"])]
    base_cell = (
        assumptions.MARGIN_GROWTH_TABLE_MARGIN_SHIFTS.index(0.0),
        assumptions.MARGIN_GROWTH_TABLE_GROWTH_SHIFTS.index(0.0),
    )
    st.markdown(
        f"**{sensitivity_headline(table['prices'], company['share_price'])}**", help=explanations.help_text("heatmap_margin")
    )
    with st.container(key=f"{HEATMAP_KEY_PREFIX}margin"):
        st.plotly_chart(
            sensitivity_heatmap(
                row_labels, column_labels, table["prices"], company["share_price"], base_cell,
                "Average operating margin", "Average revenue growth",
            ),
            width="stretch", config=CHART_CONFIG,
        )
    prices = pd.DataFrame(
        table["prices"],
        index=pd.Index(row_labels, name="Average operating margin"),
        columns=pd.Index(column_labels, name="Average revenue growth"),
    )
    draw_sensitivity_numbers(prices, company["share_price"], base_cell)
    # Each dollar sign is escaped with a backslash, because Streamlit reads text between two
    # unescaped dollar signs as a maths formula.
    with reading_notes("heatmap_margin"):
        st.caption(
            (
                f"Each cell moves the operating margin and the revenue growth of every forecast year by the "
                f"points shown, and shows the price and how far it is above (▲, green) or below (▼, red) today's market "
                f"price of {dollars(company['share_price'])}. The dashed line runs where the model equals the market price, "
                f"and the gold frame is the base case, {dollars(dcf['implied_share_price'])}, the DCF above. The "
                "table uses the WACC and terminal growth in use, and the sliders move it."
            ).replace("$", "\\$")
        )


def forward_price_text(price, company_forward_pe):
    """Write the forward P/E price: in dollars, "No estimate" when the company has no usable analyst
    estimate of next year's earnings (none given, or not above zero), or "Not enough peers" when it has
    one but too few peers have a forward P/E.
    """
    if price is None and company_forward_pe is None:
        return "No estimate"
    return price_or_note(price)


def price_or_note(price):
    """Write a price in dollars, or say there were not enough peers to work one out."""
    return "Not enough peers" if price is None else dollars(price)


FLAG_NAMES = {
    "low_margin": "Low margin",
    "ev_sales": "EV/Sales outlier",
    "ev_ebitda": "EV/EBITDA outlier",
    "pe": "P/E outlier",
    "ps": "P/S outlier",
    "forward_pe": "Forward P/E outlier",
}


def peer_flags(peers):
    """For each peer, in order, list the reasons its figures may distort the comparison (see
    valuation.flag_peers), using the page's agreed limits.
    """
    return valuation.flag_peers(
        peers,
        assumptions.DEPRESSED_PEER_MARGIN,
        assumptions.PEER_OUTLIER_FACTOR,
        assumptions.MINIMUM_PEERS,
    )


def flag_text(reasons):
    """Write a peer's reasons as short text for the table, for example "⚠ Low margin, P/E outlier",
    or nothing if the peer has none.
    """
    return "⚠ " + ", ".join(FLAG_NAMES[reason] for reason in reasons) if reasons else ""


def flag_explanations(peers):
    """Explain, one sentence per flagged peer, why it was flagged: depressed earnings inflate its
    multiples, or a multiple is far from the other peers' middle (often a one-off). Returns an
    empty list when no peer is flagged.
    """
    columns = {"ev_sales": ("EV/Sales", "peer_ev_sales"), "ev_ebitda": ("EV/EBITDA", "peer_ev_ebitda"), "pe": ("P/E", "peer_pe"), "ps": ("P/S", "peer_ps"), "forward_pe": ("forward P/E", "peer_forward_pe")}
    sentences = []
    for position, reasons in enumerate(peer_flags(peers)):
        ticker = peers["peer_tickers"][position]
        parts = []
        if "low_margin" in reasons:
            margin = peers["peer_operating_margin"][position]
            parts.append(
                f"its operating margin ({percent(margin)}) is below {assumptions.DEPRESSED_PEER_MARGIN:.0%}, "
                "so its earnings are depressed and its multiples look inflated"
            )
        for reason in ("ev_sales", "ev_ebitda", "pe", "ps", "forward_pe"):
            if reason in reasons:
                label, key = columns[reason]
                middle = valuation.median_of_usable_multiples(peers[key], assumptions.MINIMUM_PEERS)
                parts.append(
                    f"its {label} of {peers[key][position]:.1f}x is far from the peers' middle "
                    f"({middle:.1f}x), which is often a one-off gain or loss"
                )
        if parts:
            sentences.append(f"{ticker}: " + "; ".join(parts) + ".")
    return sentences


def margin_gap_warning(company_name, company_margin, peers):
    """Warn, in one sentence, when the company's operating margin is far from its peers' middle
    margin, because multiples (EV/Sales most of all) do not compare well between companies with
    different margins. Returns None when the gap is within the limit or cannot be worked out.
    """
    gap = valuation.margin_gap(company_margin, peers["peer_operating_margin"], assumptions.MINIMUM_PEERS)
    if gap is None or abs(gap) <= assumptions.PEER_MARGIN_GAP_WARNING:
        return None
    middle = company_margin - gap
    direction = "above" if gap > 0 else "below"
    return (
        f"{company_name}'s operating margin ({percent(company_margin)}) is {abs(gap) * 100:.1f} points "
        f"{direction} its peers' middle ({percent(middle)}). Multiples, EV/Sales most of all, compare "
        "badly between companies with different margins, so lean more on EV/EBITDA and P/E."
    )


def middle_price_label(multiples):
    """Name the middle price honestly: with five, four or three prices it is a middle (with four, the
    average of the two in the middle), with two it is only their average, with one it is just that price.
    """
    prices = [
        multiples[key]
        for key in ("price_ev_sales", "price_ev_ebitda", "price_pe", "price_ps", "price_forward_pe")
        if multiples[key] is not None
    ]
    return {
        5: "Middle of the five prices",
        4: "Middle of the four prices",
        3: "Middle of the three prices",
        2: "Average of two prices",
        1: "The only price",
    }.get(len(prices), "Middle of the prices")


def peer_table(peers, own_label, overview, multiples):
    """Make the table of the peers and what each one has: five multiples and an operating
    margin, as text. The company itself comes first, so it can be compared at a glance, and the
    peer medians come last.

    A peer multiple that is missing, or zero or negative, shows as a dash because it is left out
    of the median; an operating margin shows as a dash only when it is missing, since a negative
    margin is real information. A last column flags peers whose figures may distort the comparison
    (see flag_explanations). `multiples` is the result of run_multiples, which holds the medians.
    """
    def show_multiple(multiple):
        return f"{multiple:.1f}x" if valuation.usable_multiples([multiple]) else "–"

    def show_margin(margin):
        return "–" if margin is None or margin != margin else f"{margin:.1%}"      # margin != margin: NaN

    median_margin = valuation.median_of_available(peers["peer_operating_margin"], assumptions.MINIMUM_PEERS)
    rows = (
        [own_label]
        + list(peers["peer_tickers"])
        + ["Peer median"]
    )
    return pd.DataFrame(
        {
            "EV/Sales": (
                [show_multiple(overview["ev_sales"])]
                + [show_multiple(multiple) for multiple in peers["peer_ev_sales"]]
                + [show_multiple(multiples["median_ev_sales"])]
            ),
            "EV/EBITDA": (
                [show_multiple(overview["ev_ebitda"])]
                + [show_multiple(multiple) for multiple in peers["peer_ev_ebitda"]]
                + [show_multiple(multiples["median_ev_ebitda"])]
            ),
            "P/E": (
                [show_multiple(overview["pe"])]
                + [show_multiple(multiple) for multiple in peers["peer_pe"]]
                + [show_multiple(multiples["median_pe"])]
            ),
            "P/S": (
                [show_multiple(overview["ps"])]
                + [show_multiple(multiple) for multiple in peers["peer_ps"]]
                + [show_multiple(multiples["median_ps"])]
            ),
            "Forward P/E": (
                [show_multiple(overview["forward_pe"])]
                + [show_multiple(multiple) for multiple in peers["peer_forward_pe"]]
                + [show_multiple(multiples["median_forward_pe"])]
            ),
            "Op. margin": (
                [show_margin(overview["operating_margin"])]
                + [show_margin(margin) for margin in peers["peer_operating_margin"]]
                + [show_margin(median_margin)]
            ),
            "Flag": [""] + [flag_text(reasons) for reasons in peer_flags(peers)] + [""],
        },
        index=pd.Index(rows, name="Company"),
    )


# The multiples the peer bar chart can show: the label, where each peer's figure is in the peers, where the company's own
# is in the overview, and where the peers' median is in run_multiples' result.
PEER_CHART_MULTIPLES = [
    ("EV/Sales", "peer_ev_sales", "ev_sales", "median_ev_sales"),
    ("EV/EBITDA", "peer_ev_ebitda", "ev_ebitda", "median_ev_ebitda"),
    ("P/E", "peer_pe", "pe", "median_pe"),
    ("P/S", "peer_ps", "ps", "median_ps"),
    ("Forward P/E", "peer_forward_pe", "forward_pe", "median_forward_pe"),
]


def peer_bar_headline(label, company_name, company_value, median):
    """Say in one sentence how the company's multiple compares with the peers' middle one, or why it cannot be
    compared (the company has no usable figure, or too few peers do).
    """
    if not valuation.usable_multiples([company_value]):
        return f"{company_name} has no usable {label} (a loss or a missing figure), so it is left off the chart."
    if median is None:
        return f"Too few peers have a usable {label} to give a middle value to compare {company_name} with."
    if company_value < median:
        relation = "below"
    elif company_value > median:
        relation = "above"
    else:
        return f"{company_name}'s {label} of {company_value:.1f}x is the same as the peer median."
    return f"{company_name}'s {label} of {company_value:.1f}x is {relation} the peer median of {median:.1f}x."


def peer_bar_figure(label, company_label, company_value, tickers, peer_values, median):
    """Draw one multiple as horizontal bars, highest at the top: the company in the accent colour, the peers in
    brown, and a dashed line at the peers' median. A figure that is missing, or zero or negative (no real multiple), is
    left off.
    """
    bars = [(company_label, company_value, True)] + [(ticker, value, False) for ticker, value in zip(tickers, peer_values)]
    bars = sorted((bar for bar in bars if valuation.usable_multiples([bar[1]])), key=lambda bar: bar[1], reverse=True)
    figure = go.Figure(go.Bar(
        y=[name for name, _value, _own in bars],
        x=[value for _name, value, _own in bars],
        orientation="h",
        marker={"color": [theme.ACCENT if own else theme.COMPARISON for _name, _value, own in bars]},
        text=[f"{value:.1f}x" for _name, value, _own in bars],
        textposition="outside",
        textfont={"color": theme.TEXT},
        cliponaxis=False,
        hovertemplate=f"<b>%{{y}}</b><br>{label} %{{x:.1f}}x<extra></extra>",
    ))
    if median is not None:
        figure.add_vline(x=median, line={"color": theme.TEXT, "width": 2, "dash": "dash"})
        figure.add_annotation(
            x=median, y=1, yref="paper", yanchor="bottom", showarrow=False, text=f"Peer median {median:.1f}x",
            font={"color": theme.TEXT, "size": 12},
        )
    longest = max([value for _name, value, _own in bars] + [median or 0], default=1)
    figure.update_xaxes(ticksuffix="x", gridcolor=theme.BORDER, zeroline=False, range=[0, longest * 1.15])    # room for the label on the longest bar
    figure.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    theme.style_figure(figure, height=90 + 38 * len(bars))
    figure.update_layout(margin={"l": 0, "r": 20, "t": 30, "b": 0})
    return figure


def peer_scatter_headline(company_name, company_multiple, company_margin, median_multiple, median_margin):
    """Say in one sentence where the company sits among its peers on price (EV/EBITDA) and on profitability
    (operating margin): cheaper or dearer than the typical peer, and with a higher or lower margin. None when any of the four
    figures is missing.
    """
    if None in (company_multiple, company_margin, median_multiple, median_margin) or not valuation.usable_multiples([company_multiple]):
        return None
    cheaper, richer = company_multiple < median_multiple, company_margin > median_margin
    facts = (
        f"{company_name} trades at {company_multiple:.1f}x EBITDA against the peers' {median_multiple:.1f}x, "
        f"with an operating margin of {company_margin:.1%} against {median_margin:.1%}"
    )
    if cheaper and richer:
        return f"{facts}: cheaper than the typical peer while more profitable."
    if cheaper:
        return f"{facts}: cheaper than the typical peer, but less profitable, so the discount may be deserved."
    if richer:
        return f"{facts}: dearer than the typical peer, but more profitable, so the premium has some support."
    return f"{facts}: dearer than the typical peer while less profitable."


def peer_scatter_figure(company_label, company_multiple, company_margin, tickers, peer_multiples, peer_margins,
                        median_multiple, median_margin):
    """Draw the peers as dots, EV/EBITDA up and operating margin across: the company in the accent colour (bigger), the
    peers in brown with their tickers, and dashed lines at the peers' median of each. A dot far below the middle of the
    cloud is cheap for its profitability. A peer missing either figure, or without a real multiple, is left off.
    """
    dots = [
        (ticker, margin, multiple)
        for ticker, margin, multiple in zip(tickers, peer_margins, peer_multiples)
        if margin is not None and margin == margin and valuation.usable_multiples([multiple])
    ]
    figure = go.Figure(go.Scatter(
        x=[margin for _t, margin, _m in dots], y=[multiple for _t, _x, multiple in dots],
        text=[ticker for ticker, _x, _m in dots], mode="markers+text", textposition="top center",
        textfont={"color": theme.TEXT, "size": 12}, marker={"color": theme.COMPARISON, "size": 12},
        hovertemplate="<b>%{text}</b><br>Operating margin %{x:.1%}<br>EV/EBITDA %{y:.1f}x<extra></extra>",
    ))
    if company_margin is not None and valuation.usable_multiples([company_multiple]):
        figure.add_trace(go.Scatter(
            x=[company_margin], y=[company_multiple], text=[company_label], mode="markers+text", textposition="top center",
            textfont={"color": theme.ACCENT, "size": 13}, marker={"color": theme.ACCENT, "size": 18},
            hovertemplate="<b>%{text}</b><br>Operating margin %{x:.1%}<br>EV/EBITDA %{y:.1f}x<extra></extra>",
        ))
    if median_multiple is not None:
        figure.add_hline(y=median_multiple, line={"color": theme.GREY, "width": 1, "dash": "dash"})
    if median_margin is not None:
        figure.add_vline(x=median_margin, line={"color": theme.GREY, "width": 1, "dash": "dash"})
    figure.update_xaxes(title="Operating margin", tickformat=".0%", gridcolor=theme.BORDER, zeroline=False)
    figure.update_yaxes(title="EV/EBITDA", ticksuffix="x", gridcolor=theme.BORDER, zeroline=False, rangemode="tozero")
    theme.style_figure(figure, height=380)
    figure.update_layout(margin={"l": 0, "r": 10, "t": 20, "b": 0})
    return figure


def draw_peer_charts(multiples, peers, own_label, overview, company_name):
    """Draw the two peer charts under the price boxes: one multiple at a time as sorted bars (chosen with a switch,
    EV/EBITDA to start) and a scatter of EV/EBITDA against operating margin, each under a sentence that says what it
    shows.
    """
    labels = [label for label, _peer, _own, _median in PEER_CHART_MULTIPLES]
    start = {} if PEER_CHART_KEY in st.session_state else {"index": labels.index("EV/EBITDA")}     # only the first time
    chosen = st.radio("Compare one multiple", labels, horizontal=True, key=PEER_CHART_KEY, **start)
    label, peer_key, own_key, median_key = next(entry for entry in PEER_CHART_MULTIPLES if entry[0] == chosen)
    st.markdown(
        f"**{peer_bar_headline(label, company_name, overview[own_key], multiples[median_key])}**",
        help=explanations.help_text("peer_bars"),
    )
    st.plotly_chart(
        peer_bar_figure(
            label, own_label, overview[own_key], peers["peer_tickers"], peers[peer_key], multiples[median_key]
        ),
        width="stretch", config=CHART_CONFIG,
    )
    median_margin = valuation.median_of_available(peers["peer_operating_margin"], assumptions.MINIMUM_PEERS)
    headline = peer_scatter_headline(
        company_name, overview["ev_ebitda"], overview["operating_margin"], multiples["median_ev_ebitda"], median_margin
    )
    if headline:
        st.markdown(f"**{headline}**", help=explanations.help_text("peer_scatter"))
    st.plotly_chart(
        peer_scatter_figure(
            own_label, overview["ev_ebitda"], overview["operating_margin"], peers["peer_tickers"],
            peers["peer_ev_ebitda"], peers["peer_operating_margin"], multiples["median_ev_ebitda"], median_margin,
        ),
        width="stretch", config=CHART_CONFIG,
    )
    with reading_notes("peer_charts"):
        st.caption(
            "Gold is this company, brown the peers, and dashed lines the peers' middle values. In the scatter, a dot low on "
            "the chart is cheap for its profitability, and one far to the right earns a high margin."
        )


def draw_multiples(company, suggested_peers, multiples, peers, notes, own_label, overview, company_name):
    """Draw the multiples section: first the peer box, where the reader sees and changes who the
    company is compared with, with the table of those peers inside it; then the price each peer
    multiple gives, their middle value, how far the DCF price is from it, and the charts.

    `multiples` is None when there are no peers to compare with, and then the section says how
    to add some. A price that could not be worked out (too few peers with that multiple) says
    so. `notes` are the messages from choose_peers. A note says the peers were suggested by
    Yahoo's industry list while they still are the suggested ones (never for Adobe's Excel peers). `own_label`, `company_name`
    and `overview` put the company itself in the table and in the margin warning. A yellow
    warning says when the company's margin is far from its peers', or when the "middle" price is
    only the average of two; peers whose figures may distort the comparison are flagged.
    """
    st.subheader("Peer multiples")
    box = draw_peer_box(company, suggested_peers)
    if multiples is not None:
        with box:
            draw_table(peer_table(peers, own_label, overview, multiples), key=theme.PEER_TABLE_KEY)
    for kind, text in notes:
        (st.warning if kind == "warning" else st.caption)(text)
    if multiples is None:
        return
    peers_are_suggested = not is_base_case(company) and list(peers["peer_tickers"]) == list(suggested_peers)
    margin_warning = margin_gap_warning(company_name, overview["operating_margin"], peers)
    if margin_warning:
        st.warning(margin_warning)
    # The answer first: the middle of the five prices and how far the DCF is from it, then the five prices behind it
    # in one even row (on a phone, Streamlit stacks them).
    median_column, gap_column = st.columns(2)
    median_column.metric(
        middle_price_label(multiples), price_or_note(multiples["median_price"]), help=explanations.help_text("middle_price")
    )
    gap = multiples["dcf_vs_multiples"]
    gap_column.metric(
        "DCF vs multiples", "Not available" if gap is None else percent(gap), help=explanations.help_text("dcf_vs_multiples")
    )
    with st.container(key=theme.MULTIPLE_PRICES_KEY):
        sales_column, ebitda_column, pe_column, ps_column, forward_pe_column = st.columns(5)
    sales_column.metric(
        "EV/Sales price", price_or_note(multiples["price_ev_sales"]), help=explanations.help_text("ev_sales_price")
    )
    ebitda_column.metric(
        "EV/EBITDA price", price_or_note(multiples["price_ev_ebitda"]), help=explanations.help_text("ev_ebitda_price")
    )
    pe_column.metric("P/E price", price_or_note(multiples["price_pe"]), help=explanations.help_text("pe_price"))
    ps_column.metric("P/S price", price_or_note(multiples["price_ps"]), help=explanations.help_text("ps_price"))
    forward_pe_column.metric(
        "Forward P/E price", forward_price_text(multiples["price_forward_pe"], overview["forward_pe"]),
        help=explanations.help_text("forward_pe_price"),
    )
    if middle_price_label(multiples) == "Average of two prices":
        st.warning(
            "Only two of the five multiples gave a price, so this is their average, not a middle: "
            "two numbers have no middle. Treat it with care, and see the table for which peers are missing."
        )
    draw_peer_charts(multiples, peers, own_label, overview, company_name)
    with reading_notes("multiples"):
        st.caption(
            f"Each multiple needs at least {assumptions.MINIMUM_PEERS} peers with a usable figure; "
            "a peer with no figure (a dash) is left out of that multiple only. A negative operating "
            "margin counts, because a loss is real information. The forward P/E uses analysts' estimate of next "
            "year's adjusted earnings per share (it leaves out things like share-based pay), so it is only "
            "compared with the peers' forward P/E, never with the ordinary P/E. "
            + (
                f"The company's own row is its last twelve months (to {overview['ttm_period_end']}) at "
                f"today's price, like the peers' figures from {provider_name(peers.get('peer_data_source'))}, so the two are like for like."
                if overview.get("ttm_period_end")
                else "The company's own row comes from its last fiscal year and today's price; the peers' "
                f"figures are {provider_name(peers.get('peer_data_source'))}'s trailing twelve months, so small differences are expected."
            )
        )
    for sentence in flag_explanations(peers):
        st.caption(f"⚠ {sentence}")
    if flag_explanations(peers):
        st.caption(
            "Flagged peers still count in the medians. To leave one out, click its × in the "
            "peer box at the top of this tab."
        )
    if peers_are_suggested:
        st.caption(
            (
                "Peers suggested from Financial Modeling Prep's peer list: the ones closest to the company in "
                "size, within a tenth to ten times. Size is only a rough sign of a similar business, so "
                "change them in the peer box at the top of this tab if you know better."
                if peers.get("peer_data_source") == "fmp"
                else "Peers suggested from Yahoo's industry list: those whose operating margin and revenue "
                "growth are closest to the company's, within a tenth to ten times its size. Similar margins "
                "and growth are only a rough sign of a similar business, so change them in the peer box at the top of "
                "this tab if you know better."
            )
        )


def deal_month(iso_date):
    """Write a deal's announcement date as month and year, for example "Jun 2019"."""
    return datetime.date.fromisoformat(iso_date).strftime("%b %Y")


def precedent_deals_headline(company_name, result, share_price):
    """The sentence above the deal table: the median multiple buyers paid, and the price per share it would give the
    company, next to the market price.
    """
    return (
        f"Buyers paid a median of {result['median_ev_revenue']:.1f}x revenue in {len(result['deals'])} software "
        f"takeovers. At that multiple {company_name} would be worth {dollars(result['price_median'])} a share, "
        f"against {dollars(share_price)} in the market."
    )


def precedent_deals_table(result):
    """Make the table of the past takeovers, oldest first: when, who bought whom, whether it closed, the deal's
    enterprise value, the target's revenue over the last twelve months and the multiple, with the median last.
    Figma's revenue is marked as a yearly run rate (ARR), because it was private and gave no reported revenue.
    """
    deals = result["deals"]
    return pd.DataFrame(
        {
            "Announced": [deal_month(deal["announced"]) for deal in deals] + [""],
            "Status": [deal["status"] for deal in deals] + [""],
            "Deal EV": [millions_text(deal["deal_enterprise_value"]) for deal in deals] + [""],
            "Revenue, last 12 months": [
                millions_text(deal["ltm_revenue"]) + (" (ARR)" if deal["revenue_is_run_rate"] else "") for deal in deals
            ] + [""],
            "EV / revenue": [multiple_or_note(deal["ev_revenue"]) for deal in deals]
            + [multiple_or_note(result["median_ev_revenue"])],
        },
        index=pd.Index([f"{deal['buyer']} → {deal['target']}" for deal in deals] + ["Median"], name="Deal"),
    )


def draw_precedent_deals(company, overview):
    """Draw the "What buyers paid" section at the bottom of the Multiples tab: what buyers paid per dollar of revenue
    in past software takeovers, and what that would make the company worth. Only Adobe has a list of deals, so for
    any other company nothing is drawn.
    """
    deals = data.get_precedent_deals(company["ticker"])
    if deals is None:
        return
    result = valuation.run_precedent_deals(
        deals, company["revenue"], valuation.net_debt(company["debt"], company["cash_and_investments"]),
        company["shares"], assumptions.MINIMUM_DEALS,
    )
    st.subheader("What buyers paid")
    if result["price_median"] is None:
        st.caption(f"Fewer than {assumptions.MINIMUM_DEALS} deals have a revenue multiple, so there is no middle to use.")
        return
    st.markdown(
        f"**{dollar_text_for_markdown(precedent_deals_headline(company['company_name'], result, company['share_price']))}**",
        help=explanations.help_text("precedent_deals"),
    )
    low, high = result["price_range"]
    st.caption(dollar_text_for_markdown(
        f"The middle half of the deals gives {dollars(low)} to {dollars(high)}. {company['company_name']} itself trades "
        f"at {multiple_or_note(overview['ev_sales'])} revenue. A takeover price includes extra for control, so this is "
        "a rough ceiling, not a fair value."
    ))
    draw_table(precedent_deals_table(result))
    with reading_notes("precedent_deals"):
        st.caption(
            "Deal EV is the price the buyer announced. Four were announced as enterprise values; Cisco gave Splunk's as "
            "an equity value (about 28 billion dollars), so Splunk's debt is added and its cash taken off. Revenue is the "
            "last full year plus the quarters reported so far that year, minus the same quarters a year earlier, from "
            "each company's own filings. Figma was private and gave only its annual recurring revenue (ARR), a yearly run "
            "rate of subscriptions, and the deal was called off in December 2023 after regulators objected; a buyer "
            "was still willing to pay that price, so it counts."
        )
        st.caption(
            "Why so far above the other methods? Part of it is growth: in the filings, revenue so far that year was "
            "up 45% at Slack, 15% at Tableau and 13% at Splunk, against about 10% for Adobe's last year. Part of it is control: "
            "Synopsys paid about 29% more than Ansys's share price before the news, and Ansys's revenue was up only 7%. "
            "Five deals from different years is a small sample, so read the range, not the exact number."
        )
        st.caption(
            "Sources: "
            + "; ".join(f"[{deal['buyer']} → {deal['target']}]({deal['source']})" for deal in deals)
            + "."
        )


@st.cache_data(ttl=LIVE_DATA_CACHE_SECONDS, show_spinner=False)
def load_company(ticker):
    """Fetch a company's figures and remember them for LIVE_DATA_CACHE_SECONDS, so moving a
    slider does not ask Yahoo again.

    Adobe comes from Yahoo's live quote, then Financial Modeling Prep's, then the snapshot. Any other
    company comes from Yahoo's statements, or Financial Modeling Prep's if Yahoo is not answering, with
    no snapshot to fall back on. Returns the package of figures and the name of the source that
    supplied it; stops with a plain error if it cannot.
    """
    if ticker == assumptions.BASE_CASE_TICKER:
        return data.get_company_data_with_fallback(ticker)
    return data.get_other_company_data(ticker)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_suggested_peers(ticker, market_value):
    """Ask Yahoo for suggested peers for a company and remember the answer for
    SLOW_DATA_CACHE_SECONDS. The market value is in $ millions. Stops with a plain error if
    Yahoo cannot be reached.
    """
    return data.suggest_peers_any(
        ticker,
        market_value,
        assumptions.PEER_CANDIDATES_TO_CHECK,
        assumptions.PEER_BIGGEST_SIZE_GAP,
        assumptions.SUGGESTED_PEERS,
        assumptions.PEER_SECTOR_CANDIDATES_TO_CHECK,
        assumptions.MINIMUM_PEERS,
    )


@st.cache_data(ttl=LIVE_DATA_CACHE_SECONDS, show_spinner=False)
def load_peer_multiples(tickers):
    """Fetch the multiples of the peers in the box (a tuple of tickers) and remember them for
    LIVE_DATA_CACHE_SECONDS. Stops with a plain error if Yahoo cannot be reached.
    """
    return data.peer_multiples_any(list(tickers))


def load_adobe_peer_margins(tickers):
    """Get the operating margins of Adobe's hand-chosen peers from Yahoo (its snapshot of the
    Excel model has none). Returns a list in the same order, or all blanks if Yahoo cannot be
    reached, so the table still draws.
    """
    try:
        return load_peer_multiples(tuple(tickers))["peer_operating_margin"]
    except ValueError:
        return [None] * len(tickers)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_analyst_view(ticker, usd_per_unit):
    """Fetch the analysts' consensus rating and price targets (in US dollars) and remember them for
    SLOW_DATA_CACHE_SECONDS (analysts change their views every few weeks, not every few minutes). Stops with a plain error if Yahoo is busy or could not be asked.
    """
    return data.get_analyst_view(ticker, usd_per_unit)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_company_matches(query):
    """Search Yahoo Finance for the companies matching a name and remember the answer for SLOW_DATA_CACHE_SECONDS (company names do not change). Stops
    with a plain error if Yahoo is busy or cannot be reached.
    """
    return data.search_companies(
        query, assumptions.SEARCH_RESULTS_SHOWN, assumptions.SEARCH_MIN_CHARACTERS, assumptions.SEARCH_MATCHES_ASKED
    )


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_price_history(ticker, usd_per_unit):
    """Fetch a share's closing prices over the last five years (in US dollars) and remember them for
    SLOW_DATA_CACHE_SECONDS (a year of daily closes hardly changes within a day; the price itself stays fresh). Stops with a plain error if Yahoo is busy or has none.
    """
    return data.get_price_history(ticker, usd_per_unit)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_company_context(ticker):
    """Fetch a company's recent headlines and top officers and remember them for SLOW_DATA_CACHE_SECONDS
    (a few hours late is fine for five headlines, and it saves requests). Stops with a plain error if Yahoo is busy or gave neither.
    """
    return data.get_company_context(ticker)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_company_profile(ticker):
    """Fetch a company's profile (sector, industry, what it does, employees, headquarters) and remember it for
    SLOW_DATA_CACHE_SECONDS, because it hardly ever changes and every request to Yahoo counts. Stops with a plain error
    if Yahoo is busy or has nothing.
    """
    return data.get_company_profile(ticker)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_macro_backdrop():
    """Fetch the macro numbers (they change once a day at most) and remember them for SLOW_DATA_CACHE_SECONDS.
    Stops with a plain error if FRED has no key or could not be reached.
    """
    return data.get_macro_backdrop()


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_history(ticker, usd_per_unit):
    """Fetch a company's yearly history (in US dollars) and remember it for
    SLOW_DATA_CACHE_SECONDS. Stops with a plain error if Yahoo cannot be reached or has none.
    """
    return data.get_history_any(ticker, usd_per_unit)


@st.cache_data(ttl=SLOW_DATA_CACHE_SECONDS, show_spinner=False)
def load_ttm(ticker, usd_per_unit):
    """Fetch a company's last twelve months (in US dollars) and remember them for
    SLOW_DATA_CACHE_SECONDS. Stops with a plain error if Yahoo cannot be reached or lacks them.
    """
    return data.get_ttm_any(ticker, usd_per_unit)


def add_industry(company):
    """Add a fast grower's industry to its figures (see engine.add_industry), reading it from the remembered Yahoo profile,
    and, for a chip maker, whether its remembered history shows a loss year."""
    usd_per_unit = company.get("usd_per_statement_unit", 1.0)
    return engine.add_industry(company, load_company_profile, lambda ticker: load_history(ticker, usd_per_unit))


def company_industry(company):
    """Find the company's industry (see engine.company_industry), reading it from the remembered Yahoo profile if needed."""
    return engine.company_industry(company, load_company_profile)


def apply_beta_choice(company, use_yahoo_beta):
    """Use the industry's beta unless the reader ticked "Use Yahoo's beta" (see engine.apply_beta_choice), and add the
    industry's return on capital, which the terminal value reinvests at (see engine.add_return_on_capital)."""
    company = engine.apply_beta_choice(company, use_yahoo_beta, load_company_profile)
    return engine.add_return_on_capital(company, load_company_profile)


def run_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate):
    """Run the "Does it hold up?" checks (see engine.run_checks), with the industry from the remembered Yahoo profile."""
    return engine.run_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate, load_company_profile)


def parse_peer_tickers(text, own_ticker, how_many):
    """Turn what was typed in the peer box into a list of tickers: split at commas and spaces,
    in capitals, no repeats, without the company's own ticker, and no more than how_many.

    Returns the tickers, and whether some were left out for being more than how_many.
    """
    tickers = []
    for word in text.replace(",", " ").split():
        ticker = word.upper()
        if ticker != own_ticker and ticker not in tickers:
            tickers.append(ticker)
    return tickers[:how_many], len(tickers) > how_many


def draw_adjustment_box(company, tools):
    """Draw the one-off adjustment box behind a "One-off items" button in `tools` (the row under the sliders) and
    return the amount typed in, in $ millions
    a year (0 when left alone; negative to take out a gain such as a tax credit, positive to add back
    a one-off cost). There is one box per company, so an amount is not carried over.
    """
    return float(
        tools.popover("One-off items").number_input(
            "Adjust operating income by ($ millions a year)",
            value=0.0,
            step=100.0,
            format="%.0f",
            key=ONE_OFF_KEY_START + company["ticker"],
            help=(
                "Add or take off a yearly amount from operating income, in US dollars: for example -1000 "
                "to take out a tax credit that flatters the profit. It is applied to the last fiscal year "
                "and to the last twelve months, so the DCF, the margins and the EV/EBITDA agree. Net income "
                "and the P/E stay as reported."
            ),
        )
    )


def adjustment_note(amount):
    """Say, when an adjustment is active, what it changes and what stays as reported. Returns None when
    there is no adjustment.
    """
    if amount == 0:
        return None
    return (
        f"You have adjusted operating income by {millions_text(amount)} a year, for the last fiscal year and for "
        "the last twelve months. The DCF, the margins, EV/EBITDA, net debt ÷ EBITDA, free cash flow yield, ROIC, "
        "interest cover, the reverse DCF and both sensitivity tables use the adjusted figure. The History, the P/E, "
        "cash conversion and revenue growth are as reported, and the peers' figures are Yahoo's."
    )


def choose_peers(company):
    """Work out which peers the company is compared with, before anything is drawn: what the reader left in the peer
    box, or, the first time a company is shown, the suggested peers (Adobe's four from the Excel model, or for any other
    company the ones Yahoo's industry list suggests). Then fetch their multiples.

    Returns the peers' figures (None when the box is empty or Yahoo failed), a list of notes for the multiples section
    (each a pair: "warning" or "caption", and its text), and the suggested peers, which the peer box needs for its
    "Back to" button. Adobe's peers, while unchanged, keep the snapshot's figures, so its prices match the workbook.
    """
    notes = []
    key = PEERS_KEY_START + company["ticker"]          # one box per company, so peers are not carried over
    suggested_source = None
    if is_base_case(company):
        suggested = ADOBE_PEERS
    else:
        market_value = round(company["share_price"] * company["shares"])
        try:
            suggestion = load_suggested_peers(company["ticker"], market_value)
            suggested, suggested_source = suggestion["peer_tickers"], suggestion["peer_source"]
        except ValueError as error:
            suggested = []
            notes.append(("warning", f"{error} Type peer tickers in the box above."))
    chosen = st.session_state.get(key, suggested)
    tickers, _cut_off = parse_peer_tickers(" ".join(chosen), company["ticker"], assumptions.MAX_TYPED_PEERS)
    if is_base_case(company) and tickers == ADOBE_PEERS:
        figures = {name: company[name] for name in PEER_KEYS}
        figures["peer_operating_margin"] = load_adobe_peer_margins(ADOBE_PEERS)
        return figures, notes, suggested
    if suggested_source == "sector" and tickers == suggested:
        notes.append((
            "caption",
            "This company's industry had too few suitable peers, so some or all of these come from its "
            "wider sector. They are the closest in margin and growth, but check that they fit.",
        ))
    if not tickers:
        if not any(kind == "warning" for kind, _ in notes):
            notes.append((
                "caption",
                "No peers to compare with yet. Type at least 2 peer tickers in the box above to compare with peers."
                if is_base_case(company) or suggested
                else "No suitable peers were found in Yahoo's industry list for this company. "
                "Type at least 2 peer tickers in the box above to compare with peers.",
            ))
        return None, notes, suggested
    try:
        figures = load_peer_multiples(tuple(tickers))
    except ValueError as error:
        notes.append(("warning", str(error)))
        return None, notes, suggested
    unknown = [
        ticker
        for ticker, sales, ebitda, pe, ps, forward_pe in zip(
            figures["peer_tickers"], figures["peer_ev_sales"], figures["peer_ev_ebitda"], figures["peer_pe"],
            figures["peer_ps"], figures["peer_forward_pe"],
        )
        if sales is None and ebitda is None and pe is None and ps is None and forward_pe is None
    ]
    if unknown:
        notes.append((
            "caption",
            f"Yahoo Finance has no multiples for {', '.join(unknown)}. Check the ticker.",
        ))
    return figures, notes, suggested


def tidy_peer_box(key, own_ticker):
    """Run when the reader changes the peer box: write what they typed in capitals, without repeats or the company's own
    ticker. It runs before the page is drawn again, which is the one moment a box's value may be set.
    """
    st.session_state[key] = parse_peer_tickers(" ".join(st.session_state[key]), own_ticker, assumptions.MAX_TYPED_PEERS)[0]


def reset_peer_box(key, suggested):
    """Run when the reader clicks "Back to suggested" (or, for Adobe, "Back to the Excel peers"): put the suggested
    peers back in the box.
    """
    st.session_state[key] = list(suggested)


def draw_peer_box(company, suggested):
    """Draw the bordered peer box at the top of the peers tab: the question "Who is X compared with?", one removable tag
    per peer (type any ticker and press Enter to add one, up to MAX_TYPED_PEERS), and a button that puts the suggested
    peers back. The peers it holds were already read by choose_peers, before the valuation ran; this draws the box that
    holds them, under the same key. Returns the box, so the peer table can be drawn inside it, just below.
    """
    key = PEERS_KEY_START + company["ticker"]
    current = list(st.session_state.get(key, suggested))
    options = list(dict.fromkeys([*suggested, *current]))          # the suggested peers and whatever the reader added
    box = st.container(border=True, key=theme.PEER_BOX_KEY)
    with box:
        st.markdown(f"**Who is {plain_text_for_markdown(company['company_name'])} compared with?**")
        st.caption(
            f"Click × to drop a peer, or type any ticker and press Enter to add it (up to {assumptions.MAX_TYPED_PEERS}). "
            "Every price below updates."
        )
        tags_column, button_column = st.columns([4, 1], vertical_alignment="bottom")
        with tags_column:
            box_options = dict(
                options=options,
                key=key,
                max_selections=assumptions.MAX_TYPED_PEERS,
                accept_new_options=True,
                wrap=True,                                # on a phone the tags go onto a second row, not out of sight
                placeholder="Type a ticker, for example MSFT, and press Enter",
                on_change=tidy_peer_box,
                args=(key, company["ticker"]),
                label_visibility="collapsed",
            )
            if key not in st.session_state:
                box_options["default"] = list(suggested)     # only the first time: after that the box keeps its own value
            st.multiselect("Peer tickers", **box_options)
        button_column.button(
            "Back to the Excel peers" if is_base_case(company) else "Back to suggested",
            key=PEER_RESET_KEY,
            on_click=reset_peer_box,
            args=(key, suggested),
            disabled=current == list(suggested),
            width="stretch",
        )
    return box


# The keys of the two search boxes at the top: a click on a match writes the chosen ticker into the first and clears the second.
TICKER_BOX_KEY = "ticker_box"
PEER_RESET_KEY = "peer_reset"      # the "Back to suggested" button in the peer box
NAME_SEARCH_KEY = "name_search"


def choose_ticker(ticker):
    """Run when the reader clicks a match: put its ticker in the ticker box (so the page loads that company) and clear the
    search box. It runs before the page is drawn again, which is the one moment a box's value may be set.
    """
    st.session_state[TICKER_BOX_KEY] = ticker
    st.session_state[NAME_SEARCH_KEY] = ""
    leave_home()


def leave_home():
    """Run when the reader picks a company (types a ticker, clicks a match or an example): the home screen gives way to
    the company's page."""
    st.session_state[HOME_KEY] = False


def match_label(match):
    """Write one match as the text of its button: the name, the ticker and the exchange, for example
    "Apple Inc. · AAPL · NASDAQ". The text comes from Yahoo, so it is made safe for markdown first.
    """
    parts = [plain_text_for_markdown(match["name"]), plain_text_for_markdown(match["ticker"])]
    if match["exchange"]:
        parts.append(plain_text_for_markdown(match["exchange"]))
    return " · ".join(parts)


def find_matches(query):
    """Look up the companies whose name matches `query`: a list of matches (empty when nothing matches), or None when the
    search could not be made (Yahoo is busy or cannot be reached). It never stops the page.
    """
    try:
        return load_company_matches(query)
    except ValueError:
        return None


def draw_match_buttons(container, matches, key_prefix):
    """Draw each match as a button in `container` (under the search bar, or in the page); clicking one loads that company. The keys
    start with `key_prefix`, so the same company can be offered in two places at once without clashing.
    """
    for match in matches:
        container.button(
            match_label(match), key=f"{key_prefix}_{match['ticker']}", on_click=choose_ticker, args=(match["ticker"],),
            width="stretch",
        )


def draw_search_bar():
    """Draw the search bar at the top of the page, the app's name, the ticker box and the name search side by side, and return the
    ticker typed in. Every serious finance site puts its search here, where a reader looks first.
    """
    bar = st.container(key=SEARCH_BAR_KEY)
    name_column, ticker_column, search_column = bar.columns([1.2, 1, 2], vertical_alignment="bottom")
    name_column.html(theme.topbar_html())
    ticker = draw_ticker_box(ticker_column)
    draw_name_search(search_column, bar)
    return ticker


def draw_ticker_box(box):
    """Draw the company ticker box in `box` and return the ticker typed in, in capitals. An empty box means the
    default company.
    """
    st.session_state.setdefault(TICKER_BOX_KEY, DEFAULT_TICKER)
    typed = box.text_input(
        "Company ticker",
        key=TICKER_BOX_KEY,
        on_change=leave_home,
        help="A US stock ticker, for example MSFT. Adobe (ADBE) has hand-chosen assumptions and peers; any other company gets a starting point from its own last reported year and suggested peers.",
    )
    return typed.strip().upper() or DEFAULT_TICKER


def draw_name_search(box, results):
    """Draw the "Search by company name" box in `box`, beside the ticker box, and, once something is typed, the
    matching companies as buttons in `results` (under the search bar). It is how a reader finds a ticker without knowing it.
    """
    query = box.text_input(
        "Search by company name", key=NAME_SEARCH_KEY, placeholder="For example Microsoft",
        help="Type part of a company's name and press Enter. Click a match to load it.",
    ).strip()
    if not query:
        return
    if len(query) < assumptions.SEARCH_MIN_CHARACTERS:
        results.caption(f"Type at least {assumptions.SEARCH_MIN_CHARACTERS} characters.")
        return
    matches = find_matches(query)
    if matches is None:
        results.caption("The search is not available right now. Type the ticker instead.")
    elif not matches:
        results.caption(f"No company found for {plain_text_for_markdown(query)}.")
    else:
        draw_match_buttons(results, matches, "match")


def currency_note(company):
    """Say in one line which currency the figures were converted from, and at what rate.

    Returns None for a company that reports and trades in US dollars, so there is nothing
    to say.
    """
    statements = company.get("statement_currency")
    price = company.get("price_currency")
    if statements in (None, "USD") and price in (None, "USD"):
        return None
    statement_rate = f"1 {statements} = ${company['usd_per_statement_unit']:.4g}"
    price_rate = f"1 {price} = ${company['usd_per_price_unit']:.4g}"
    if statements == price:
        return f"Converted from {statements} to US dollars at today's exchange rate ({statement_rate})."
    parts = []
    if statements != "USD":
        parts.append(f"the statements from {statements} ({statement_rate})")
    if price != "USD":
        parts.append(f"the share price from {price} ({price_rate})")
    return "Converted to US dollars at today's exchange rates: " + " and ".join(parts) + "."


def starting_point_note(company):
    """Write the note that this is a starting point, not a forecast. For most companies it holds last year's margins
    flat; for a fast grower it says the forecast runs ten years and where the margin climbs to, and why; for a fast
    grower in a boom-and-bust industry it says growth starts lower, over five years, and the margin moves to the industry's.
    """
    caveat = "A DCF suits stable, cash-generating companies, not banks, loss-makers or early-stage ones."
    plan = fast_grower_plan(company)
    name = company["company_name"]
    if plan is None:
        return f"Starting point, not a forecast: this holds {name}'s last reported margins flat. {caveat}"
    years = number_word(plan["years"])
    if plan["cyclical"]:
        direction = "falls" if plan["target_margin"] < plan["last_margin"] else "rises"
        return (
            f"Starting point, not a forecast: {name} grew {percent(plan['growth'])} last year, but its industry "
            f"({plain_text_for_markdown(company['industry'])}) goes through booms and busts and it made an operating loss in "
            f"recent years, so one year is not projected forward. Growth starts at {percent(plan['starting_growth'])} and fades to "
            f"{percent(assumptions.TERMINAL_GROWTH_RATE)} over {years} years, and its operating margin {direction} from "
            f"{percent(plan['last_margin'])} to its industry's {percent(plan['target_margin'])} by year "
            f"{assumptions.YEARS_TO_TARGET_MARGIN} (Damodaran, January 2026). {caveat}"
        )
    if plan["cap_is_own_industry"] and plan["target_margin"] != plan["last_margin"]:
        direction = "falls" if plan["target_margin"] < plan["last_margin"] else "rises"
        margin = (
            f"its operating margin {direction} from {percent(plan['last_margin'])} to its industry's "
            f"{percent(plan['target_margin'])} by year "
            f"{plan['years_to_target']} as competition catches up (Damodaran, January 2026)"
        )
    elif plan["target_margin"] > plan["last_margin"]:
        cap = percent(plan["industry_margin_cap"])
        whose = "its industry's" if plan["cap_is_own_industry"] else "the highest industry margin we have,"
        if plan["target_margin"] == plan["industry_margin_cap"]:
            source = f"capped at {whose} {cap} (Damodaran, January 2026)"
        else:
            source = f"its peers' median, below {whose} {cap} (Damodaran, January 2026)"
        if not plan["cap_is_own_industry"]:
            source += ", because its own industry has no figure"
        margin = (
            f"its operating margin rises from {percent(plan['last_margin'])} to {percent(plan['target_margin'])} by year "
            f"{assumptions.YEARS_TO_TARGET_MARGIN} ({source})"
        )
    elif plan["peer_median_margin"] is None:
        margin = f"its operating margin stays at {percent(plan['last_margin'])}, because there are too few peers to compare with"
    else:
        margin = f"its operating margin stays at {percent(plan['last_margin'])}, already at or above its peers'"
    if plan["size_limited"]:
        growth = (
            f"its growth starts at {percent(plan['starting_growth'])}, because companies with over $25bn of sales almost "
            f"never grow faster than 15% a year after inflation for ten years (Mauboussin, The Base Rate Book, 2016), "
            f"and fades to {percent(assumptions.TERMINAL_GROWTH_RATE)} over {years} years"
        )
    else:
        growth = f"its growth fades to {percent(assumptions.TERMINAL_GROWTH_RATE)} over {years} years instead of five"
    return (
        f"Starting point, not a forecast: {name} grew {percent(plan['growth'])} last year, so {growth}, and {margin}. "
        f"{caveat}"
    )


def draw_source_note(company, source_used):
    """Tell the reader where the figures came from and, for any company other than Adobe,
    that this is a starting point and not a forecast.

    Adobe: a quiet line when the share price and beta are live, a visible warning when the
    page had to fall back to the frozen snapshot. Other companies: a quiet line, and a visible
    warning that the forecast is only a starting point.
    """
    if source_used in ("yahoo", "fmp"):
        st.caption(f"All figures are from {provider_name(source_used)}'s latest annual statements.")
        conversion = currency_note(company)
        if conversion:
            st.caption(conversion)
        if company.get("cost_of_debt_is_fallback"):
            st.warning(
                f"{provider_name(source_used)} has no interest expense for {company['company_name']}, so its cost "
                f"of debt ({precise_percent(company['pre_tax_cost_of_debt'])}) is an estimate: the "
                f"risk-free rate plus a typical credit spread of {precise_percent(data.CREDIT_SPREAD)}."
            )
        if tax_rate_was_replaced(company):
            st.warning(
                f"{company['company_name']}'s tax rate last year was {precise_percent(last_year_tax_rate(company))} "
                "(a tax benefit), which cannot go on forever, so the forecast uses a normal rate of "
                f"{precise_percent(assumptions.NORMAL_TAX_RATE)} instead (the US federal rate)."
            )
        st.info(starting_point_note(company))
    elif source_used == data.PREFERRED_SOURCE:
        st.caption("Share price and beta are live from Yahoo Finance.")
    elif source_used == "live_fmp":
        st.caption(
            f"Share price and beta are live from {data.FMP_NAME}, because Yahoo Finance could not be reached."
        )
    else:
        st.warning(
            (
                f"Neither Yahoo Finance nor {data.FMP_NAME} could be reached"
                if data.fmp_available() else "Yahoo Finance could not be reached"
            )
            + ", so share price and beta come from a frozen snapshot."
        )


def draw_footer():
    """Draw the bottom of every page: a thin line, where the numbers come from, and (last, and discreetly) the note
    that this is a learning project and not investment advice.
    """
    st.divider()
    st.caption(LINK_NOTE)
    st.caption(SOURCES_TEXT)
    st.caption(FOOTER_TEXT)


def error_hints(ticker, error):
    """List what the reader can check when a company could not be valued. When Yahoo was not answering (a problem with
    the service, not the ticker) it says so and to wait; otherwise it helps with the ticker itself.
    """
    if isinstance(error, data.SourceUnavailable):
        return [
            "This is not about the ticker: the data source did not answer. Yahoo Finance sometimes limits shared servers.",
            "Wait a few minutes and try again.",
            "Adobe (ADBE) still works from a frozen snapshot while the sources are down.",
        ]
    return [
        f"Is {ticker} the ticker, the short code, and not the name? Apple is AAPL, Microsoft is MSFT and Coca-Cola is KO.",
        "US-listed companies work best. A share listed elsewhere needs its exchange ending, for example AKER.OL for Oslo.",
        "Try one of these: " + ", ".join(EXAMPLE_TICKERS) + ".",
    ]


def draw_error(ticker, error):
    """Show why a company could not be valued, in plain words, with a short list of things to check, and still show the
    footer.
    """
    st.error(f"Could not value {ticker}. {error}")
    busy = isinstance(error, data.SourceUnavailable)
    st.html(theme.hints_card_html("What you can do" if busy else "Things to check", error_hints(ticker, error)))
    matches = [] if busy else find_matches(ticker) or []             # no suggestions when the source is down or finds nothing
    if matches:
        st.markdown("**Did you mean one of these?**")
        draw_match_buttons(st, matches, "didyoumean")
    draw_footer()


MARKDOWN_SPECIAL_CHARACTERS = "\\`*_{}[]()#+-.!|<>$~&"      # each gets a backslash in front, so it shows as itself


def plain_text_for_markdown(text):
    """Make text from outside (a headline, a name) safe to put in a markdown line: every character that
    markdown or Streamlit could read as formatting (links, bold, a dollar sign starting a maths formula)
    gets a backslash, so it is shown exactly as written.
    """
    return "".join("\\" + character if character in MARKDOWN_SPECIAL_CHARACTERS else character for character in text)


def headline_line(item):
    """Write one headline as a markdown bullet: a link when it has a safe https address, plain text
    otherwise, followed by the publisher and the date when Yahoo gave them.
    """
    title = plain_text_for_markdown(item["title"])
    address = item["url"].replace("(", "%28").replace(")", "%29") if item["url"] else None   # a bracket would end the link early
    text = f"[{title}]({address})" if address else title
    details = [plain_text_for_markdown(item["publisher"])] if item["publisher"] else []
    if item["published"]:
        try:
            day = datetime.date.fromisoformat(item["published"])
            details.append(f"{day.day} {day.strftime('%b %Y')}")
        except ValueError:
            details.append(plain_text_for_markdown(item["published"]))
    return f"- {text}" + (f" ({', '.join(details)})" if details else "")


def short_summary(text, sentences):
    """Keep the first few sentences of a company description, so the "About" card stays short. A sentence ends at a
    full stop, question mark or exclamation mark followed by a space and a capital letter, so "Adobe Inc. operates"
    is not cut after "Inc.".
    """
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip())
    return " ".join(parts[:sentences])


def profile_facts(profile):
    """Write the profile's short facts on one line, the ones Yahoo has, for example "Technology · Software -
    Infrastructure · 30,709 employees · San Jose, CA, United States".
    """
    facts = [profile["sector"], profile["industry"]]
    if profile["employees"]:
        facts.append(f"{profile['employees']:,} employees")
    facts.append(profile["headquarters"])
    return " · ".join(fact for fact in facts if fact)


def profile_label(company_name, profile):
    """Write the one line the closed "About" box shows: the company's name, then its short facts when Yahoo has any,
    for example "About Adobe Inc. · Technology · Software - Infrastructure · 30,709 employees · San Jose, CA, United States".
    """
    facts = profile_facts(profile)
    return f"About {company_name}" + (f" · {facts}" if facts else "")


def draw_company_profile(company):
    """Draw the "About" box under the header: one closed line with the company's name, sector, industry, size and home,
    which opens to the first sentences of what it does, from Yahoo's profile. Closed, it takes one line, so the sliders
    stay near the top of the page (Haavard, 24 Nov 2026). When Yahoo cannot give the profile the box is left out,
    because nothing else on the page depends on it.
    """
    try:
        profile = load_company_profile(company["ticker"])
    except ValueError:
        return
    with st.expander(plain_text_for_markdown(profile_label(company["company_name"], profile)), key=ABOUT_KEY):
        if profile["summary"]:
            st.markdown(plain_text_for_markdown(short_summary(profile["summary"], assumptions.ABOUT_SUMMARY_SENTENCES)))
        source = "From Yahoo Finance's company profile."
        if profile["website"]:
            source += f" Company website: {profile['website']}"
        st.caption(source)


def officer_line(officer):
    """Write one officer as a markdown bullet: the name, then the title when Yahoo has one."""
    name = plain_text_for_markdown(officer["name"])
    return f"- **{name}**" + (f", {plain_text_for_markdown(officer['title'])}" if officer["title"] else "")


def draw_news_and_management(ticker):
    """Draw "News and management": the most recent headlines (as links) and the top officers, from Yahoo.
    A part Yahoo could not give, or has none of, says so, and if Yahoo is busy the whole section says so;
    nothing else on the page depends on it.
    """
    st.subheader("News and management")
    try:
        context = load_company_context(ticker)
    except ValueError as error:
        st.caption(f"The news and the officers are not available right now. {error}")
        return
    st.markdown("**Recent headlines**")
    if context["news"] is None:
        st.caption("The headlines could not be fetched right now.")
    elif not context["news"]:
        st.caption(f"Yahoo Finance has no recent headlines for {ticker}.")
    else:
        st.markdown("\n".join(headline_line(item) for item in context["news"][: assumptions.NEWS_ITEMS_SHOWN]))
    st.markdown("**Top officers**")
    if context["officers"] is None:
        st.caption("The officers could not be fetched right now.")
    elif not context["officers"]:
        st.caption(f"Yahoo Finance lists no officers for {ticker}.")
    else:
        st.markdown("\n".join(officer_line(officer) for officer in context["officers"][: assumptions.OFFICERS_SHOWN]))
    with reading_notes("news"):
        st.caption(
            "From Yahoo Finance. Headlines are written by outside publishers, not by this app, and Yahoo sometimes "
            "mixes in general market stories; nothing in the valuation depends on them. The officers are the team "
            "today: Yahoo does not say when anyone changed."
        )


def day_text(iso_date):
    """Write a date from FRED ("2026-11-19") the way the page writes dates, 19 Nov 2026; "date not given" if it is not one."""
    try:
        day = datetime.date.fromisoformat(iso_date)
    except (TypeError, ValueError):
        return "date not given"
    return f"{day.day} {day.strftime('%b %Y')}"


def macro_date_text(row):
    """Say how fresh a macro number is: "as of 19 Nov 2026" for a daily one, "as of Oct 2026" for a monthly one."""
    try:
        day = datetime.date.fromisoformat(row["date"])
    except (TypeError, ValueError):
        return "date not given"
    return f"as of {day.strftime('%b %Y')}" if row["monthly"] else f"as of {day_text(row['date'])}"


def draw_macro_backdrop():
    """Draw "Macro backdrop": three US numbers from FRED that sit behind every valuation (the 10-year Treasury yield, the
    Fed funds rate and inflation), each with its date and a ? that says what it means. A number FRED could not give says
    so, and with no key or no answer the whole section says so; nothing else on the page depends on it.
    """
    st.subheader("Macro backdrop")
    try:
        rows = load_macro_backdrop()
    except ValueError as error:
        st.caption(f"The macro numbers are not available right now. {error}")
        return
    help_texts = {
        "treasury_yield": explanations.help_text("macro_treasury_yield"),
        "fed_funds": explanations.help_text("macro_fed_funds"),
        "inflation": explanations.help_text("macro_inflation"),
    }
    for column, row in zip(st.columns(len(rows)), rows):
        column.metric(
            row["label"], f"{row['value']:.2f}%" if row["value"] is not None else NOT_AVAILABLE,
            delta=macro_date_text(row) if row["value"] is not None else None, delta_color="off", delta_arrow="off",
            help=help_texts[row["key"]],
        )
    with reading_notes("macro"):
        st.caption(
            "From FRED, the Federal Reserve Bank of St. Louis. These are US numbers: a company that lives on another country's "
            "rates (Aker on Norway's, for instance) is moved more by those. They are background for the valuation, not an input "
            "to it, unless you tick \"Use today's 10-year Treasury yield\" under \"WACC and rates\": the WACC's risk-free rate is otherwise typed in from Damodaran."
        )


NOT_AVAILABLE = "Not available"

# Plotly charts without its toolbar (zoom, download and so on): the hover is enough for a reader of this page.
CHART_CONFIG = {"displayModeBar": False}


def dollar_text_for_markdown(text):
    """Escape the dollar signs in a sentence, because Streamlit reads text between two unescaped dollar signs
    as a maths formula.
    """
    return text.replace("$", "\\$")


def verdict_basis_text(verdict, cannot=None):
    """Say, under the company name, what the verdict badge rests on, so nobody reads it as more than it is. When the
    backstop rejected the DCF price (`cannot`, from engine.backstop), say why in one line and point to the checks tab.
    """
    if verdict is None:
        return "No DCF could be built for this company, so there is no verdict. The cards show what can be said."
    if verdict == "cannot_value":
        if cannot["reason"] == "below_zero":
            why = "The DCF price is below zero"
        else:
            why = f"The DCF price is {cannot['times_market']:,.0f} times the market price"
        return f"{why}, so this model can't value this company. See why in {TAB_LABELS['Checks']}"
    limit = f"{assumptions.VERDICT_THRESHOLD:.0%}"
    return f"The model's DCF price against today's market price, with {limit} either way. The model's output, not investment advice."


def price_story(company_name, average_growth, average_margin, dcf_price, upside, market_price, years=5):
    """Say in one plain sentence what the model assumes and what it gets, for example "If Adobe Inc. grows revenue by
    8.10% a year for the next five years, with an average operating margin of 37.65%, the model says one share is worth
    $305.60, 21.5% above today's market price of $251.47." The averages have two decimals, like the "What the model
    assumes" table. The page redraws the sentence whenever a slider moves.
    """
    if average_growth < 0:
        growth = f"shrinks revenue by {precise_percent(-average_growth)} a year"
    else:
        growth = f"grows revenue by {precise_percent(average_growth)} a year"
    gap = percent(abs(upside))
    if gap == "0.0%":
        comparison = "the same as"
    else:
        comparison = f"{gap} {'above' if upside > 0 else 'below'}"
    return (
        f"If {company_name} {growth} for the next {number_word(years)} years, with an average operating margin of "
        f"{precise_percent(average_margin)}, the model says one share is worth {dollars(dcf_price)}, {comparison} today's "
        f"market price of {dollars(market_price)}."
    )


def market_gap_sentence(market_price, times, growth_answer, years, analysts):
    """Explain a wide gap between the model and the market in plain words, for example "Market vs model: the model's
    price is 2.17 times the market's. For today's price of $206.53 to be right, revenue would have to shrink by 9.2% a
    year for the next five years, with the margin as modelled, against growth of 8.1% in the model." Then the analysts'
    mean price target, when Yahoo has one, said to be an opinion. `times` is from valuation.market_gap and
    `growth_answer` is the reverse DCF's growth answer (None when no growth within the search range reaches the price).
    """
    sentence = f"Market vs model: the model's price is {times:.2f} times the market's."
    if growth_answer is None:
        sentence += (
            f" No revenue growth within {assumptions.REVERSE_DCF_SEARCH_RANGE * 100:.0f} points of the model's gets the "
            f"DCF to today's price of {dollars(market_price)}."
        )
    else:
        implied = growth_answer["implied_average"]
        change = f"shrink by {percent(-implied)}" if implied < 0 else f"grow by {percent(implied)}"
        sentence += (
            f" For today's price of {dollars(market_price)} to be right, revenue would have to {change} a year for the next "
            f"{number_word(years)} years, with the margin as modelled, against growth of {percent(growth_answer['model_average'])} "
            f"in the model."
        )
    targets = None if not analysts else analysts.get("targets")
    if targets and targets.get("mean"):
        count = analysts.get("analysts")
        who = f"{count} analysts on Yahoo Finance" if count else "Yahoo Finance"
        sentence += f" Analysts' mean price target is {dollars(targets['mean'])} ({who}), an opinion, not a fact."
    return sentence + " A gap this wide means the market expects something the company's past figures don't show, or the model misses something."


# The share price chart's range buttons and how many days back each reaches (None: everything Yahoo gave, five years).
# A month is taken as 31 days and a year as 366, so a range always holds the whole period it names.
PRICE_RANGES = {"1M": 31, "6M": 183, "1Y": 366, "5Y": None}
PRICE_RANGE_WORDS = {"1M": "last month", "6M": "last 6 months", "1Y": "last 12 months", "5Y": "last 5 years"}
PRICE_RANGE_DEFAULT = "1Y"
PRICE_RANGE_KEY = "price_range"
FIFTY_TWO_WEEKS = 52 * 7                # days behind the key numbers strip's 52-week range
PRICE_CHART_HEIGHT = 160                # px; a little taller than the old 120 px sparkline, to leave room for the two labelled lines


def prices_since(prices, days):
    """Keep only the closing prices of the last `days` days, counted back from the latest one (all of them when `days`
    is None). The dates are written 2026-11-20, so they compare as text."""
    if days is None or not prices:
        return prices
    latest = datetime.date.fromisoformat(prices[-1]["date"])
    first = (latest - datetime.timedelta(days=days)).isoformat()
    return [price for price in prices if price["date"] >= first]


def price_sparkline(prices, dcf_price=None, target=None):
    """Draw a small line chart of the share price, with no axes: just the shape, and the date and price when the reader
    hovers. `prices` is the list get_price_history gives, already cut to the range picked. When given, the DCF value per
    share is a dashed line across it and the analysts' mean price target a dotted one, each labelled at the right, and the
    chart is tall enough to show them.
    """
    closes = [price["close"] for price in prices]
    figure = go.Figure(go.Scatter(
        x=[price["date"] for price in prices],
        y=closes,
        mode="lines",
        line={"color": theme.ACCENT, "width": 2},
        fill="tozeroy",
        fillcolor=theme.with_opacity(theme.ACCENT, 0.12),
        hovertemplate="%{x|%d %b %Y}<br>$%{y:,.2f}<extra></extra>",
    ))
    levels = closes + [level for level in (dcf_price, target) if level is not None]
    # The higher of the two lines is labelled above itself and the lower one below, so the labels never sit on each
    # other when the two values are close.
    higher = max((level for level in (dcf_price, target) if level is not None), default=None)
    for level, name, dash in ((dcf_price, "DCF", "dash"), (target, "Analysts", "dot")):
        if level is None:
            continue
        figure.add_hline(
            y=level, line={"color": theme.SAND, "width": 1, "dash": dash},
            # On the page's own background colour, so a label stays readable where the price line runs through it.
            annotation={"text": f"{name} {dollars(level)}", "font": {"color": theme.SAND, "size": 11}, "bgcolor": theme.CANVAS},
            annotation_position="top right" if level == higher else "bottom right",
        )
    padding = (max(levels) - min(levels)) * 0.1 or max(levels) * 0.05      # a little air above and below the lines
    figure.update_yaxes(visible=False, range=[min(levels) - padding, max(levels) + padding])
    figure.update_xaxes(visible=False)
    return theme.style_figure(figure, height=PRICE_CHART_HEIGHT)


def price_history_or_none(company):
    """Get the company's share prices for the last five years (see data.get_price_history), or None when Yahoo cannot
    give them: the charts that use them are then simply left out.
    """
    try:
        return load_price_history(company["ticker"], company.get("usd_per_price_unit") or 1.0)
    except ValueError:
        return None


def analyst_view_or_none(company):
    """Get what analysts say about the company (see data.get_analyst_view), or None when Yahoo could not be asked: the
    section and the football-field bar that use it are then left out or say so.
    """
    try:
        return load_analyst_view(company["ticker"], company.get("usd_per_price_unit") or 1.0)
    except ValueError:
        return None


def draw_header(company, dcf, multiples, prices, dcf_inputs=None, analysts=None, terminal_growth_rate=assumptions.STABLE_GROWTH_RATE,
                wacc_override=None):
    """Draw the top of the page, the answer first: the company's name and ticker, a verdict badge, one large number
    (the DCF value per share) with the upside or downside beside it, two quieter numbers to the right (the market price
    and the middle of the multiples prices), one plain sentence saying what the model assumes and gets (see price_story),
    and the share price chart with its range buttons and the DCF line (see draw_price_chart). When no DCF could be built (`dcf` is None)
    the badge says so, the cards that need it say "Not available" and there is no sentence. When the DCF price is outside
    0.7-1.3 times the market price, a "market vs model" line follows the sentence (see market_gap_sentence), using the
    page's terminal growth and WACC (`terminal_growth_rate`, `wacc_override`). `prices` is the year of share
    prices, or None, and then the chart is left out. Returns the empty slot under the name where the page puts the key
    numbers strip once the overview is ready.
    """
    upside = None if dcf is None else dcf["upside"]
    cannot = engine.backstop(company, dcf)
    rejected = rejected_by_backstop(cannot)
    verdict = valuation.verdict(upside, assumptions.VERDICT_THRESHOLD, rejected)
    middle = None if multiples is None else multiples["median_price"]
    hero_cards = [
        theme.kpi_card_html(
            "DCF value per share", NOT_AVAILABLE if dcf is None else dollars(dcf["implied_share_price"]),
            "Discounted cash flow", muted=dcf is None or rejected, help=explanations.help_text("implied_share_price"),
            size="hero",
        ),
        theme.kpi_card_html(
            "Upside / downside", upside_text(upside, rejected),
            "Not meaningful when the model can't value the company" if rejected else "DCF value against the market price",
            tone=None if upside is None or rejected else theme.tone_of(upside),
            muted=upside is None or rejected, help=explanations.help_text("upside_vs_market"), size="change",
        ),
    ]
    side_cards = [
        theme.kpi_card_html(
            "Current price", dollars(company["share_price"]), "Market price today",
            help=explanations.help_text("current_price"), size="stat",
        ),
        theme.kpi_card_html(
            "Multiples value", NOT_AVAILABLE if middle is None else dollars(middle),
            middle_price_label(multiples) if middle is not None else "No peer figures to work it out from",
            muted=middle is None, help=explanations.help_text("multiples_value"), size="stat",
        ),
    ]
    st.html(theme.header_html(
        company["company_name"], company["ticker"], verdict, hero_cards, verdict_basis_text(verdict, cannot),
        verdict_help=explanations.help_text("verdict"), side_cards=side_cards,
    ))
    strip_slot = st.empty()                 # the key numbers strip goes here once the overview is ready (see key_numbers)
    if dcf is not None and dcf_inputs is not None and not rejected:   # no "the model says one share is worth" sentence
        story = price_story(
            company["company_name"], valuation.average_rate(dcf_inputs["growth_rates"]),
            valuation.average_rate(dcf_inputs["operating_margins"]), dcf["implied_share_price"], upside,
            company["share_price"], len(dcf_inputs["growth_rates"]),
        )
        with st.container(key=STORY_KEY):
            st.markdown(dollar_text_for_markdown(story))
        times = valuation.market_gap(
            dcf["implied_share_price"], company["share_price"], assumptions.MARKET_GAP_LOW, assumptions.MARKET_GAP_HIGH,
        )
        if times is not None:
            answers = valuation.reverse_dcf(
                dcf_inputs, company["share_price"], terminal_growth_rate, wacc_override,
                assumptions.REVERSE_DCF_SEARCH_RANGE, assumptions.REVERSE_DCF_TOLERANCE,
            )
            gap = market_gap_sentence(company["share_price"], times, answers["growth"], len(dcf_inputs["growth_rates"]), analysts)
            with st.container(key=MARKET_GAP_KEY):
                st.caption(gap.replace("$", "\\$"), help=MARKET_GAP_HELP)
    if prices is not None:
        target = None if not analysts or not analysts.get("targets") else analysts["targets"]["mean"]
        draw_price_chart(prices, None if dcf is None or rejected else dcf["implied_share_price"], target)
    return strip_slot


def rejected_by_backstop(cannot):
    """Say whether the backstop (engine.backstop) rejected the DCF price, so the page shows no verdict or upside for it."""
    return cannot is not None and cannot["reason"] is not None


def upside_text(upside, rejected):
    """Write the upside or downside for a card or table: "Not available" without a DCF, "Not meaningful" when the backstop
    rejected the DCF price (a downside from a price below zero says nothing), otherwise the change with its arrow.
    """
    if upside is None:
        return NOT_AVAILABLE
    if rejected:
        return NOT_MEANINGFUL
    return theme.change_text(upside)


@st.fragment
def draw_price_chart(prices, dcf_price, target):
    """Draw the share price chart with its range buttons (1M, 6M, 1Y, 5Y). It is a fragment: picking a range redraws
    only this chart, not the whole page."""
    choice = st.segmented_control(
        "Price range", list(PRICE_RANGES), default=PRICE_RANGE_DEFAULT, key=PRICE_RANGE_KEY, label_visibility="collapsed",
    ) or PRICE_RANGE_DEFAULT                 # clicking the picked button again clears it; keep the default then
    st.caption(f"Share price, {PRICE_RANGE_WORDS[choice]}", help=explanations.help_text("sparkline"))
    st.plotly_chart(
        price_sparkline(prices_since(prices, PRICE_RANGES[choice]), dcf_price, target), width="stretch", config=CHART_CONFIG,
    )


def key_numbers(overview, prices):
    """List the figures in the key numbers strip, as (label, text) pairs: the share price's range over the last year
    (from the price chart's closes, left out without them), market value, enterprise value, EV/EBITDA and P/E (on the last
    twelve months when the page has them, like the Overview), the operating margin and last year's revenue growth.
    Every number is one the page already works out; the strip only puts them in one line."""
    period = "TTM" if overview.get("ttm_period_end") else "FY"
    items = []                              # today's price is already the card just above, so the strip starts with its range
    if prices:
        closes = [price["close"] for price in prices_since(prices, FIFTY_TWO_WEEKS)]
        items.append(("52-week range", f"{dollars(min(closes))} – {dollars(max(closes))}"))
    items += [
        ("Market value", theme.money_short(overview["market_value"])),
        ("Enterprise value", theme.money_short(overview["enterprise_value"])),
        (f"EV/EBITDA ({period})", multiple_or_note(overview["ev_ebitda"])),
        (f"P/E ({period})", multiple_or_note(overview["pe"])),
        (f"Op. margin ({period})", percent_or_note(overview["operating_margin"])),
        ("Revenue growth (FY)", percent_or_note(overview["revenue_growth"])),
    ]
    return items


def draw_dcf_unavailable(ticker, error):
    """Say, in plain words, that no DCF could be built for a company whose figures did load, and that the
    overview and history below still show what can be said about it.
    """
    st.error(
        f"Could not value {ticker}. {error} The overview and the history below do not need a valuation, "
        "so they are still shown."
    )


# The tabs under the header, in order: what each holds is set in draw_page.
# ---------------------------------------------------------------------------
# Compare: a second company next to the one on the page
# ---------------------------------------------------------------------------

# The ways of valuing a company that the comparison chart lines up: the label, and where the price is found.
COMPARE_METHODS = [
    ("DCF", "dcf"), ("EV/Sales", "price_ev_sales"), ("EV/EBITDA", "price_ev_ebitda"), ("P/E", "price_pe"),
    ("P/S", "price_ps"), ("Forward P/E", "price_forward_pe"),
]


def suggested_peer_figures(company):
    """Get the multiples of the peers Yahoo suggests for a company, the way the peer box would fill itself in,
    without drawing a box. Returns None when there are no suitable peers or Yahoo could not be reached.
    """
    market_value = round(company["share_price"] * company["shares"])
    try:
        tickers = load_suggested_peers(company["ticker"], market_value)["peer_tickers"][: assumptions.MAX_TYPED_PEERS]
        return load_peer_multiples(tuple(tickers)) if tickers else None
    except ValueError:
        return None


def value_for_compare(ticker, growth_shift, margin_shift, terminal_growth_rate, wacc_override, live_risk_free=None):
    """Value a second company with the same sliders, the same typed-in WACC and the same risk-free rate as the page. Adobe uses its hand-chosen peers,
    any other company the peers Yahoo suggests, and there is no one-off adjustment. Returns {"company", "dcf", "multiples",
    "overview", "dcf_error"}: when a DCF cannot be built (a company that lost money) the DCF and the multiples are None and
    "dcf_error" says why. Stops with a plain error if the company itself cannot be found.
    """
    company, _source = load_company(ticker)
    peers = {key: company[key] for key in PEER_KEYS} if is_base_case(company) else suggested_peer_figures(company)
    if peers is not None:
        company = dict(company, **peers)
    company = add_industry(company)
    company = apply_beta_choice(company, st.session_state.get(YAHOO_BETA_KEY, False))
    company = apply_live_risk_free(company, live_risk_free)
    valued = engine.value_dcf(company, growth_shift, margin_shift, terminal_growth_rate, wacc_override)
    dcf_error = None if valued["dcf_error"] is None else str(valued["dcf_error"])
    return {"company": company, "dcf": valued["dcf"], "multiples": valued["multiples"], "overview": company_overview(company), "dcf_error": dcf_error}


def compare_column(valued):
    """Write one company's side of the comparison table: a dictionary of row label to the text shown."""
    company, dcf, multiples, overview = valued["company"], valued["dcf"], valued["multiples"], valued["overview"]
    price = company["share_price"]
    middle = None if multiples is None else multiples["median_price"]
    upside = None if dcf is None else dcf["upside"]
    rejected = rejected_by_backstop(engine.backstop(company, dcf))
    share = None if dcf is None else valuation.terminal_value_share(dcf["pv_of_terminal_value"], dcf["enterprise_value"])
    return {
        "Current price": dollars(price),
        "DCF value per share": NOT_AVAILABLE if dcf is None else dollars(dcf["implied_share_price"]),
        "DCF upside / downside": upside_text(upside, rejected),
        "Verdict": theme.VERDICT_LOOKS[valuation.verdict(upside, assumptions.VERDICT_THRESHOLD, rejected)][0],
        "Multiples value": NOT_AVAILABLE if middle is None else dollars(middle),
        "Multiples upside / downside": NOT_AVAILABLE if middle is None else theme.change_text(valuation.upside(middle, price)),
        "WACC": NOT_AVAILABLE if dcf is None else precise_percent(dcf["wacc"]),
        "Terminal value share of the DCF": NOT_AVAILABLE if share is None else f"{share:.0%}",
        "Market value": theme.money_short(overview["market_value"]),
        "Operating margin (last year)": percent_or_note(overview["operating_margin"]),
        "Revenue growth (last year)": percent_or_note(overview["revenue_growth"]),
        "P/E": multiple_or_note(overview["pe"]),
        "EV/EBITDA": multiple_or_note(overview["ev_ebitda"]),
        "Free cash flow yield": percent_or_note(overview["free_cash_flow_yield"]),
    }


def comparison_table(first, *others):
    """Lay the companies side by side, the page's own first: one row for each number, one column for each company, named
    by ticker."""
    return pd.DataFrame({valued["company"]["ticker"]: compare_column(valued) for valued in (first, *others)})


def method_upsides(valued):
    """For each way of valuing a company in COMPARE_METHODS, how far its price is above (positive) or below (negative) the
    market price, as (label, upside, price); upside and price are None for a method with no answer, so the chart can skip it.
    """
    prices = {"dcf": None if valued["dcf"] is None else valued["dcf"]["implied_share_price"]}
    for _label, key in COMPARE_METHODS[1:]:
        prices[key] = None if valued["multiples"] is None else valued["multiples"][key]
    share_price = valued["company"]["share_price"]
    return [
        (label, None if prices[key] is None else valuation.upside(prices[key], share_price), prices[key])
        for label, key in COMPARE_METHODS
    ]


# The bar colours in the Compare chart, in order: gold for the company on the page, then cream, taupe and bronze, which
# differ in lightness as well as in colour.
COMPARE_COLOURS = [theme.ACCENT, theme.TEXT, theme.GREY, theme.BRONZE]


def compare_figure(first, *others):
    """Draw each way of valuing the companies as a bar of how far its price is above (right) or below (left) the
    company's own market price. Because each bar is measured against its own company's price, a $50 stock and a $500 stock
    can be compared. The first company is gold (the one on the page), the others cream, taupe and bronze; the numbers are
    written on the bars and the exact prices are in the hover, so colour is never the only signal.
    """
    figure = go.Figure()
    companies = (first, *others)
    for valued, colour in zip(companies, COMPARE_COLOURS):
        rows = [row for row in method_upsides(valued) if row[1] is not None]
        figure.add_trace(go.Bar(
            y=[label for label, _upside, _price in rows], x=[upside for _label, upside, _price in rows],
            name=valued["company"]["ticker"], orientation="h", marker={"color": colour},
            text=[theme.change_text(upside, digits=0) for _label, upside, _price in rows], textposition="outside",
            customdata=[dollars(price) for _label, _upside, price in rows],
            hovertemplate="<b>%{y}</b><br>" + valued["company"]["ticker"] + ": %{x:+.1%} (price %{customdata})<extra></extra>",
        ))
    figure.update_xaxes(tickformat="+.0%", zeroline=True, zerolinecolor=theme.GREY)
    figure.update_yaxes(autorange="reversed")
    per_method = 70 + 35 * (len(companies) - 2)        # px: 70 for two companies, as before, and 35 more for each one added
    theme.style_figure(figure, height=60 + per_method * len(COMPARE_METHODS))
    figure.update_layout(barmode="group", legend={"orientation": "h", "y": 1.08, "x": 0})
    return figure


def compare_tickers(text, own_ticker):
    """Read the Compare box: the tickers typed, separated by commas or spaces, in capitals, each once, without the company
    already on the page, and at most COMPARE_MAX_OTHERS. Returns the tickers and whether any were left out for being too many."""
    tickers = []
    for part in re.split(r"[,\s]+", text.upper()):
        if part and part != own_ticker and part not in tickers:
            tickers.append(part)
    return tickers[:COMPARE_MAX_OTHERS], len(tickers) > COMPARE_MAX_OTHERS


def draw_compare(company, dcf, multiples, growth_shift, margin_shift, terminal_growth_rate, wacc_override, live_risk_free=None):
    """Draw the Compare tab: a box for up to three more companies, then all of them side by side in a table and in a chart
    of how far each way of valuing them is from their own market prices. All get the same sliders and the same typed-in WACC,
    each its own figures and its own peers. A company that cannot be found, or is the same as the first, says so.
    """
    st.subheader("Compare with other companies")
    typed = st.text_input(
        "Company tickers, up to three", key=COMPARE_KEY, placeholder="For example MSFT, AAPL",
        help="The companies to put next to " + company["company_name"] + ", separated by commas. Each gets the same sliders and "
        "the same typed-in WACC as this one, its own figures and its own peers (the ones Yahoo suggests).",
    ).strip().upper()
    if not typed:
        st.caption("Type up to three tickers, separated by commas, to see them side by side.")
        return
    tickers, too_many = compare_tickers(typed, company["ticker"])
    if not tickers:
        st.caption(f"{company['ticker']} is the company already on the page. Type a different one.")
        return
    if too_many:
        st.caption(f"Only the first {number_word(COMPARE_MAX_OTHERS)} are shown: {', '.join(tickers)}.")
    others = []
    for ticker in tickers:
        with st.spinner(f"Loading {ticker}…"):
            try:
                others.append(value_for_compare(ticker, growth_shift, margin_shift, terminal_growth_rate, wacc_override, live_risk_free))
            except ValueError as error:
                st.caption(f"Could not load {ticker}. {error}")
    if not others:
        return
    first = {"company": company, "dcf": dcf, "multiples": multiples, "overview": company_overview(company), "dcf_error": None}
    draw_table(comparison_table(first, *others))
    for other in others:
        if other["dcf_error"] is not None:
            st.caption(f"No DCF for {other['company']['ticker']}: {other['dcf_error']}")
    st.markdown("**How far each way of valuing them is from their own market price**", help=explanations.help_text("compare_chart"))
    st.plotly_chart(compare_figure(first, *others), width="stretch", config=CHART_CONFIG)
    with reading_notes("compare"):
        st.caption(
            "All the companies get the same sliders, the same typed-in WACC and the same risk-free rate (if you set them), each its own figures and peers. Numbers "
            "marked last year are from the last full fiscal year. A comparison of models' outputs, not a recommendation."
        )


# ---------------------------------------------------------------------------
# The Screener tab (screener step 5): reads the weekday job's results from GitHub, never asks Yahoo itself
# ---------------------------------------------------------------------------

SCREEN_MARKET_KEY = "screen_market"
SCREEN_SECTOR_KEY = "screen_sector"
SCREEN_HEALTHY_KEY = "screen_healthy_only"
SCREEN_PICK_KEY = "screen_pick"
SCREEN_ALL = "All"
# The most rows the table shows at once: the page's tables are plain tables that do not scroll, and 400 healthy stocks
# would be a very long page. The filters narrow it down; the strongest come first (see screen_order).
SCREEN_ROWS_SHOWN = 50
SCREEN_MARKETS = [SCREEN_ALL, "US", "Oslo"]
# How the health verdicts read in the table.
SCREEN_QUALITY_LABELS = {"passed": "Healthy", "failed": "Failed a check", "not tested": "Not tested (finance or property)",
                         "data missing": "Data missing"}


@st.cache_data(ttl=LIVE_DATA_CACHE_SECONDS, show_spinner=False)
def load_screen_results():
    """Read the latest screen from GitHub, remembered for 15 minutes like the share price (the file changes once a day)."""
    return data.get_screen_results()


def check_marks(row):
    """Write the five health checks as five marks, ✓ for a pass, ✗ for a fail and – for no answer, in the order free cash
    flow, operating profit, debt, revenue, margin."""
    marks = {True: "✓", False: "✗", None: "–"}
    return "".join(marks[row.get(column)] for column in data.SCREEN_CHECK_COLUMNS)


def screen_table(rows):
    """Lay the screen's rows out as the tab's table, one line per stock, written the way the rest of the page writes
    numbers: dollars, percentages, gaps in points with their sign, and "–" where there is no figure."""
    def or_dash(value, write):
        return "–" if value is None else write(value)

    return pd.DataFrame([{
        "Company": f"{row['name']} ({row['ticker']})",
        "Sector": row["sector"],
        "Price": or_dash(row["price_usd"], dollars),
        "Below high": or_dash(row["below_high"], percent),
        "3m vs fund": or_dash(row["gap_3m"], lambda gap: theme.with_true_minus(f"{gap * 100:+.1f} pts")),
        "1m vs fund": or_dash(row["gap_1m"], lambda gap: theme.with_true_minus(f"{gap * 100:+.1f} pts")),
        "Health": SCREEN_QUALITY_LABELS.get(row["quality"], row["quality"]),
        "Checks": check_marks(row),
        "F-score": or_dash(row["f_score"], lambda score: f"{score:.0f}"),
        "Size": or_dash(row["market_cap_usd_millions"], lambda millions: f"${millions / 1000:,.1f}B"),
    } for row in rows])


def screen_order(rows):
    """Put the strongest candidates first: the highest F-score, then the deepest fall from the 52-week high. A stock
    with no F-score goes last."""
    return sorted(rows, key=lambda row: (-(row["f_score"] if row["f_score"] is not None else -1),
                                         row["below_high"] if row["below_high"] is not None else 0))


def value_from_screen():
    """Run when the reader clicks "Value it": open the picked stock's page on its DCF tab, the same as typing its ticker,
    so it is valued by engine.value_company like any other company."""
    choose_ticker(st.session_state[SCREEN_PICK_KEY])
    st.session_state[TAB_KEY] = TAB_LABELS["DCF"]


def draw_value_it(rows):
    """Draw a box to pick one of the stocks in the table and a "Value it" button that opens it in the DCF. The page's tables
    are plain tables, which cannot hold a button on each row, so the pick sits under the table instead."""
    names = {row["ticker"]: f"{row['name']} ({row['ticker']})" for row in rows}
    pick_column, button_column = st.columns([3, 1], vertical_alignment="bottom")
    pick_column.selectbox("Value one of these", list(names), format_func=names.get, key=SCREEN_PICK_KEY,
                          help="Opens the company's page on the DCF tab, with the model's starting point for it.")
    button_column.button("Value it", on_click=value_from_screen, width="stretch")


def gap_points(gap):
    """Write a gap between two returns in percentage points with its sign, for example "−3.0 pts"."""
    return theme.with_true_minus(f"{gap * 100:+.1f} pts")


def draw_hit_rate(hit_rate):
    """Draw the hit-rate panel under the screen: for 1, 3 and 6 months, how many logged picks beat their own fund out of
    how many are old enough to judge, and the average gap; then each pick with how it has done so far. The count sits
    beside every rate, so a few lucky picks never look like proof."""
    st.subheader("Did the picks beat their sector?")
    if hit_rate is None:
        st.caption("The hit rate appears after the next weekday run.")
        return
    draw_table(pd.DataFrame([{
        "After": name,
        "Beat their fund": f"{result['hits']} of {result['count']}" if result["count"] else "Too soon",
        "Hit rate": "–" if result["rate"] is None else percent(result["rate"]),
        "Average vs fund": "–" if result["average_excess"] is None else gap_points(result["average_excess"]),
    } for name, result in hit_rate["hit_rate"].items()]))
    draw_table(pd.DataFrame([{
        "Pick": pick["ticker"],
        "Picked": pick["pick_date"],
        "News": pick["news_class"],
        "Fund": pick["benchmark"],
        "Trading days so far": pick["trading_days_so_far"],
        "Vs fund so far": "–" if pick["excess_so_far"] is None else gap_points(pick["excess_so_far"]),
    } for pick in hit_rate["picks"]]))
    st.caption(
        "A pick hits when it beats its own sector fund (OBX for Oslo, both in kroner) over the same trading days, "
        "dividends included. A pick that stops trading keeps its last price. About 30 picks are needed before the rate "
        f"says much. Picks come from the morning report (screener/picks.csv). Scored {hit_rate['scored_at_chicago']}."
    )


def screen_summary_line(summary):
    """The line above the table: when the screen ran (Chicago time), how many stocks it looked at and how many passed."""
    run_at = datetime.datetime.fromisoformat(summary["run_at_utc"]).astimezone(zoneinfo.ZoneInfo("America/Chicago"))
    when = f"{run_at:%-d %b %Y}, {run_at:%-I:%M %p} Chicago time"
    return (f"Screened {summary['screened']:,} stocks on {when}. {summary['price_passed']:,} passed the price test and "
            f"{summary['quality_passed']:,} of those passed all five health checks.")


def draw_screener():
    """Draw the Screener tab: when the weekday screen last ran, filters for market, sector and healthy stocks only, and
    the table of stocks that look oversold, with what each number means and where the Oslo dollar rate comes from.
    If GitHub cannot be reached, a yellow note says so and the rest of the page works as before."""
    st.subheader("Which stocks look oversold, but still healthy?")
    try:
        results = load_screen_results()
    except ValueError:
        st.warning("The latest screen could not be read from GitHub right now. The rest of the page works as usual; "
                   "try this tab again in a few minutes.")
        return
    summary, rows = results["summary"], results["rows"]
    st.caption(screen_summary_line(summary))
    left, middle, right = st.columns([1, 2, 1.4])
    market = left.radio("Market", SCREEN_MARKETS, key=SCREEN_MARKET_KEY, horizontal=True)
    sectors = sorted({row["sector"] for row in rows if row["sector"]})
    sector = middle.selectbox("Sector", [SCREEN_ALL] + sectors, key=SCREEN_SECTOR_KEY)
    healthy_only = right.toggle("Healthy only", value=True, key=SCREEN_HEALTHY_KEY,
                                help="Only stocks that passed all five health checks.")
    shown = [row for row in rows
             if (market == SCREEN_ALL or row["market"] == market)
             and (sector == SCREEN_ALL or row["sector"] == sector)
             and (not healthy_only or row["quality"] == "passed")]
    if not shown:
        st.caption("No stock in the latest screen matches these filters.")
    else:
        in_table = screen_order(shown)[:SCREEN_ROWS_SHOWN]
        draw_table(screen_table(in_table))
        draw_value_it(in_table)
        st.caption(f"Showing {min(len(shown), SCREEN_ROWS_SHOWN):,} of {len(shown):,} matching stocks, highest F-score "
                   f"first, out of {len(rows):,} that passed the price test. Below high: the fall from the 52-week high. 3m and "
                   "1m vs fund: the stock's return over 3 months and 1 month minus its fund's. Checks: free cash flow, "
                   "operating profit, debt under 2.5x EBITDA, revenue, margin (✓ pass, ✗ fail, – no figure). Size: market "
                   "value.")
    st.caption(
        "Price test: at least 20% below the 52-week high, or at least 12 points behind the sector fund (Select Sector "
        "SPDR; OBX for Oslo) over 3 months, dividends included. "
        f"Oslo prices are converted at {summary['nok_per_usd']} kroner per dollar ({summary['rate_source']}, "
        f"{summary['rate_date']}). Data: Yahoo Finance statements and prices. A screen is a starting point for reading, "
        "not a list of buys."
    )
    draw_hit_rate(results["hit_rate"])


# The tabs read as the questions an equity research note answers, in that order: answer first, then the evidence
# (polish G, 24 Nov 2026). The short name on the left is how the code and the tests refer to each tab.
TAB_LABELS = {
    "Overview": "Where does the price sit?",
    "DCF": "What is it worth?",
    "Multiples": "What do peers say?",
    "Sensitivity": "How sure are we?",
    "Checks": "Does it hold up?",
    "Compare": "How does it compare?",
    "Screener": "What looks oversold?",
    "Explanations": "What do the terms mean?",
}
PAGE_TABS = list(TAB_LABELS.values())
# Each tab has its own link: the short name in lower case, for example ?tab=dcf for "What is it worth?".
TAB_LINK_NAMES = {name.lower(): label for name, label in TAB_LABELS.items()}


# The tickers offered on the home screen. Each must give a believable DCF when checked live through the engine: positive,
# no red "can't value" row, no yellow check, and within about 30% of the market price. Re-picked 11 Dec 2026 (Chicago),
# DCF / market price: Nvidia 1.05 (a fast grower on the ten-year forecast), Meta 0.96, Booking 1.25 (a company from the
# stock screen) and Veidekke 1.06 (a Norwegian builder whose figures are converted from kroner; it replaced Orkla, 1.09
# with two yellow checks, on Haavard's pick that day). Adobe (2.17) and Alphabet (1.78) were dropped: the market prices
# both at about 12 times earnings, a fear of AI the model cannot see (the "market vs model" line explains the gap on
# their own pages). Adobe stays the home screen's sample, from the Excel model.
HOME_EXAMPLES = ["NVDA", "META", "BKNG", "VEI.OL"]


def home_sample():
    """Value Adobe from the Excel model's frozen figures (data.py's snapshot, with the industry beta, as the page opens),
    for the sample result on the home screen. Returns the market price, the DCF value and the upside."""
    company = engine.apply_beta_choice(data.snapshot_source(DEFAULT_TICKER), use_yahoo_beta=False)
    dcf = engine.value_dcf(company)["dcf"]
    return {"market_price": company["share_price"], "dcf_price": dcf["implied_share_price"], "upside": dcf["upside"]}


def draw_home():
    """Draw the home screen a first visit lands on: the question the tool answers and one sentence on how, the example
    tickers as buttons, a sample result (Adobe, from the Excel model) and three short steps. Picking a company in the
    search bar or below opens its page."""
    st.html(theme.home_intro_html())
    try_row = st.container(key=theme.HOME_TRY_KEY)
    try_row.html('<div class="vl-home-label">Try one</div>')
    for column, ticker in zip(try_row.columns(len(HOME_EXAMPLES)), HOME_EXAMPLES):
        column.button(ticker, key=f"home_{ticker}", on_click=choose_ticker, args=(ticker,), width="stretch")
    sample = home_sample()
    cards = [
        theme.kpi_card_html("Market price", dollars(sample["market_price"])),
        theme.kpi_card_html("DCF value per share", dollars(sample["dcf_price"])),
        theme.kpi_card_html("Upside / downside", theme.change_text(sample["upside"]), tone=theme.tone_of(sample["upside"])),
    ]
    st.html(theme.home_sample_html(
        "Example: Adobe (ADBE)", cards,
        "From the Excel model: Adobe's FY2025 10-K figures, the share price of 2 Nov 2026 and the industry beta. "
        "Opening a company loads today's price.",
    ))
    st.html(theme.home_steps_html())


def draw_page():
    """Draw the whole page: the search bar at the top, then, on a first visit with nothing in the address, only the home
    screen (draw_home) and the footer. Once a company is picked: the answer-first header, the strip of sliders with its buttons
    (WACC and rates, Scenarios, and for companies other than Adobe, One-off items), then the header's
    notes and the "About" card, then eight tabs: Overview (the football field, the overview numbers, the history, news and management), DCF
    (the DCF, what the market implies, scenarios, assumptions, the WACC build, the charts behind the number), Multiples,
    Sensitivity (both heatmaps), Checks ("Does it hold up?"), Compare, Screener (the weekday stock screen) and Explanations (the glossary), and the footer. If the company cannot be found, draw
    the reason instead. If it was found but a DCF cannot be built (it lost money), draw the header, the reason and
    only the Overview and Explanations tabs.
    """
    load_link()
    keep_tab_settings()
    ticker = draw_search_bar()
    if st.session_state.get(HOME_KEY):
        draw_home()
        draw_footer()
        return
    header_area = st.container()                       # filled once the numbers are known, so the header sits above the sliders
    # A new company (not a slider move, which redraws from remembered figures at once) gets grey blocks in the shape of
    # the header while it loads, so the page never sits empty.
    placeholder = header_area.empty()
    if st.session_state.get(LAST_TICKER_KEY) != ticker:
        placeholder.html(theme.skeleton_html())
    growth_shift, margin_shift, terminal_growth_rate, wacc_override, live_risk_free, tools, hint_boxes, presets_box = draw_sliders()
    scenario_settings = draw_scenario_boxes(tools)
    adjustment = 0.0
    load_error = None
    with st.spinner(f"Loading {ticker}…"):            # shown while the company, and its suggested peers, are fetched
        try:
            company, source_used = load_company(ticker)
            # The peer box itself is drawn later, at the top of the peers tab; its peers are needed now, for the prices.
            peers, peer_notes, suggested_peers = choose_peers(company)
            company = {name: value for name, value in company.items() if name not in PEER_KEYS}
            if peers is not None:
                company = dict(company, **peers)
            if not is_base_case(company):
                adjustment = draw_adjustment_box(company, tools)
                company = apply_adjustment(company, adjustment)
                company = add_industry(company)
            company = apply_beta_choice(company, st.session_state.get(YAHOO_BETA_KEY, False))
            company = apply_live_risk_free(company, live_risk_free)
        except ValueError as error:
            load_error = error
    if load_error is not None:
        placeholder.empty()
        with header_area:
            draw_error(ticker, load_error)
        # Nothing to move on this page, so the sliders are hidden; they are still drawn, so they keep their settings
        # for when a company is found again.
        st.html(f"<style>.st-key-{STRIP_KEY} {{ display: none; }}</style>")
        return
    # If a DCF cannot be built from the company's figures (a company that lost money has no tax rate to start from),
    # dcf_error says why; the overview and the history do not need one, so they are still drawn.
    valued = engine.value_dcf(company, growth_shift, margin_shift, terminal_growth_rate, wacc_override)
    dcf_inputs, dcf, multiples, base_wacc, dcf_error = (
        valued["dcf_inputs"], valued["dcf"], valued["multiples"], valued["base_wacc"], valued["dcf_error"],
    )
    draw_presets(presets_box)
    if dcf is not None:
        fill_slider_hints(hint_boxes, dcf_inputs, terminal_growth_rate, wacc_override)

    prices = price_history_or_none(company)
    analysts = analyst_view_or_none(company)
    st.session_state[LAST_TICKER_KEY] = ticker
    placeholder.empty()                                 # the real header takes the placeholder's place
    with header_area:
        strip_slot = draw_header(company, dcf, multiples, prices, dcf_inputs, analysts, terminal_growth_rate, wacc_override)
        with st.container(key=SOURCE_NOTE_KEY):            # styled as small quiet notes under the header (see theme.py)
            draw_source_note(company, source_used)
        draw_company_profile(company)
    note = adjustment_note(adjustment)
    if note:
        st.warning(note)
    with st.spinner("Loading the history and the last twelve months…"):      # shown under the header while they are fetched
        try:
            ttm, ttm_error = load_ttm(company["ticker"], company.get("usd_per_statement_unit", 1.0)), None
        except ValueError as error:
            ttm, ttm_error = None, str(error)
        try:
            history, history_error = load_history(company["ticker"], company.get("usd_per_statement_unit", 1.0)), None
        except ValueError as error:
            history, history_error = None, str(error)
    overview = engine.overview_numbers(company, ttm, history, ttm_error, adjustment)
    strip_slot.html(theme.key_numbers_html(key_numbers(overview, prices)))
    year_labels = forecast_year_labels(company, assumptions.STARTING_POINT_YEARS if dcf_inputs is None else len(dcf_inputs["growth_rates"]))
    if dcf_error is not None:
        # No DCF to draw, so only the tabs that do not need one: the overview (with the reason on top) and the glossary.
        overview_tab, explanations_tab = st.tabs([TAB_LABELS["Overview"], TAB_LABELS["Explanations"]])
        with overview_tab:
            draw_dcf_unavailable(ticker, dcf_error)
            draw_analyst_view(company, analysts, None)
            draw_overview(overview)
            draw_history(history, history_error, overview, company["company_name"])
            draw_news_and_management(company["ticker"])
            draw_macro_backdrop()
        with explanations_tab:
            draw_explanations_tab()
        draw_footer()
        return
    overview_tab, dcf_tab, multiples_tab, sensitivity_tab, checks_tab, compare_tab, screener_tab, explanations_tab = st.tabs(
        PAGE_TABS, key=TAB_KEY, on_change="rerun",
    )
    # Only the open tab is drawn (Streamlit's lazy tabs, design upgrade 4): a slider move redraws one tab, not seven.
    every_tab = st.session_state.get(DRAW_EVERY_TAB_KEY, False)
    if every_tab or overview_tab.open:
        with overview_tab:
            draw_football_field(company, dcf, multiples, dcf_inputs, base_wacc, prices, analysts)
            draw_analyst_view(company, analysts, dcf["implied_share_price"])
            draw_overview(overview)
            draw_history(history, history_error, overview, company["company_name"])
            draw_news_and_management(company["ticker"])
            draw_macro_backdrop()
    if every_tab or dcf_tab.open:
        with dcf_tab:
            draw_dcf(company, dcf, wacc_override is not None, terminal_growth_rate)
            draw_excel_download(company, dcf_inputs, dcf, terminal_growth_rate, year_labels)
            draw_reverse_dcf(company, dcf_inputs, terminal_growth_rate, wacc_override, history)
            draw_scenarios(company, dcf_inputs, terminal_growth_rate, wacc_override, scenario_settings)
            draw_assumptions(
                company, dcf_inputs, year_labels, dcf, terminal_growth_rate, wacc_override is not None,
                growth_shift, margin_shift,
            )
            draw_wacc_build(company, dcf_inputs, source_used, dcf, wacc_override is not None)
            draw_charts(dcf, year_labels, dcf_inputs["operating_margins"], history)
    if every_tab or multiples_tab.open:
        with multiples_tab:
            draw_multiples(
                company, suggested_peers, multiples, peers, peer_notes,
                own_label=f"{company['ticker']} (this company)", overview=overview,
                company_name=company["company_name"],
            )
            draw_precedent_deals(company, overview)
    if every_tab or sensitivity_tab.open:
        with sensitivity_tab:
            draw_heatmap(company, dcf_inputs, base_wacc)
            draw_margin_growth_table(company, dcf_inputs, dcf, terminal_growth_rate, wacc_override)
    if every_tab or checks_tab.open:
        with checks_tab:
            draw_checks(company, dcf, dcf_inputs, multiples, terminal_growth_rate)
    if every_tab or compare_tab.open:
        with compare_tab:
            draw_compare(company, dcf, multiples, growth_shift, margin_shift, terminal_growth_rate, wacc_override, live_risk_free)
    if every_tab or screener_tab.open:
        with screener_tab:
            draw_screener()
    if every_tab or explanations_tab.open:
        with explanations_tab:
            draw_explanations_tab()
    draw_footer()


st.set_page_config(page_title="Valuation Lab", page_icon="📈")
theme.inject_theme()
bridge_fmp_key()
bridge_fred_key()
draw_page()
write_link()
