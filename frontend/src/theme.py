"""
src/theme.py
-------------
Visual theme for Raithu Mitra: Google Fonts (with Telugu script support),
custom CSS for cards/buttons/headers, and small render helpers used by
app.py to keep the UI consistent across pages.

Fonts are loaded via @import in injected CSS. This requires internet
the FIRST time a browser renders the page (fonts are cached by the
browser afterwards). Since the app's *data pipeline* is fully offline,
this only affects font rendering — the app still works offline, just
falling back to system fonts if Google Fonts can't be reached.
"""

from __future__ import annotations

import streamlit as st

PRIMARY = "#2E7D32"       # deep leaf green
PRIMARY_DARK = "#1B5E20"
ACCENT = "#F9A825"        # warm turmeric gold
SOIL = "#6D4C2D"
CREAM = "#FBF7EE"
CARD_BG = "#FFFFFF"
TEXT = "#1F2A1C"

FONT_HEADING = "'Poppins', 'Noto Sans Telugu', sans-serif"
FONT_BODY = "'Inter', 'Noto Sans Telugu', sans-serif"


def inject_global_css() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700;800&family=Inter:wght@400;500;600&family=Noto+Sans+Telugu:wght@400;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: {FONT_BODY};
            color: {TEXT};
        }}

        #MainMenu, header[data-testid="stHeader"] {{
            background: transparent;
        }}

        .stApp {{
            background: linear-gradient(180deg, {CREAM} 0%, #F4F1E6 100%);
        }}

        h1, h2, h3, h4 {{
            font-family: {FONT_HEADING} !important;
            color: {PRIMARY_DARK} !important;
            letter-spacing: -0.3px;
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {PRIMARY_DARK} 0%, {PRIMARY} 100%);
        }}
        section[data-testid="stSidebar"] * {{
            color: #F4F8EC !important;
            font-family: {FONT_BODY};
        }}
        section[data-testid="stSidebar"] h1 {{
            color: #FFFFFF !important;
            font-family: {FONT_HEADING} !important;
        }}
        section[data-testid="stSidebar"] .stRadio > label {{
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] label {{
            background: rgba(255,255,255,0.08);
            border-radius: 10px;
            padding: 8px 12px;
            margin-bottom: 6px;
            transition: background 0.15s ease;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
            background: rgba(255,255,255,0.18);
        }}

        /* Hero banner */
        .rm-hero {{
            background: linear-gradient(120deg, {PRIMARY} 0%, {PRIMARY_DARK} 100%);
            border-radius: 18px;
            padding: 28px 32px;
            margin-bottom: 22px;
            box-shadow: 0 8px 24px rgba(46, 125, 50, 0.25);
        }}
        .rm-hero h1 {{
            color: #FFFFFF !important;
            margin: 0;
            font-size: 2.1rem;
        }}
        .rm-hero p {{
            color: #E7F3E2;
            margin: 6px 0 0 0;
            font-size: 1.02rem;
        }}
        .rm-hero .rm-badge {{
            display: inline-block;
            background: rgba(255,255,255,0.16);
            color: #FFFFFF;
            border-radius: 999px;
            padding: 4px 14px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-top: 12px;
            margin-right: 6px;
            border: 1px solid rgba(255,255,255,0.3);
        }}

        /* Metric cards */
        div[data-testid="stMetric"] {{
            background: {CARD_BG};
            border: 1px solid #E5E0D2;
            border-left: 5px solid {ACCENT};
            border-radius: 14px;
            padding: 16px 18px 10px 18px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.04);
        }}
        div[data-testid="stMetricLabel"] {{
            font-weight: 600;
            color: {SOIL} !important;
        }}
        div[data-testid="stMetricValue"] {{
            color: {PRIMARY_DARK} !important;
            font-family: {FONT_HEADING} !important;
        }}

        /* Generic bordered containers (alert cards, etc.) */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: {CARD_BG};
            border-radius: 14px !important;
            border: 1px solid #E5E0D2 !important;
            box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        }}

        /* Buttons */
        .stButton > button, .stDownloadButton > button {{
            background: linear-gradient(120deg, {PRIMARY} 0%, {PRIMARY_DARK} 100%);
            color: #FFFFFF;
            border: none;
            border-radius: 10px;
            padding: 0.55rem 1.3rem;
            font-weight: 600;
            font-family: {FONT_BODY};
            transition: transform 0.12s ease, box-shadow 0.12s ease;
            box-shadow: 0 3px 10px rgba(46, 125, 50, 0.25);
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            transform: translateY(-1px);
            box-shadow: 0 5px 14px rgba(46, 125, 50, 0.35);
        }}

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
        }}
        .stTabs [data-baseweb="tab"] {{
            background: #EFEAD9;
            border-radius: 10px 10px 0 0;
            font-weight: 600;
            color: {SOIL};
        }}
        .stTabs [aria-selected="true"] {{
            background: {PRIMARY} !important;
            color: #FFFFFF !important;
        }}

        /* Dataframes */
        div[data-testid="stDataFrame"] {{
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid #E5E0D2;
        }}

        /* Section divider spacing */
        hr {{
            border-color: #E5E0D2;
        }}

        .rm-footer {{
            text-align: center;
            color: {SOIL};
            font-size: 0.82rem;
            opacity: 0.75;
            margin-top: 40px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str, badges: list[str] | None = None) -> None:
    """Render a gradient hero banner at the top of a page."""
    badges = badges or []
    badge_html = "".join(f"<span class='rm-badge'>{b}</span>" for b in badges)
    st.markdown(
        f"""
        <div class="rm-hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def footer() -> None:
    st.markdown(
        "<div class='rm-footer'>🌾 Raithu Mitra · 100% Offline · CPU-only · "
        "Built for Telangana farmers</div>",
        unsafe_allow_html=True,
    )


PLOTLY_COLORWAY = [PRIMARY, ACCENT, "#0288D1", SOIL, "#8E24AA", "#C62828"]


def style_chart(fig):
    """Apply consistent fonts/colors to any Plotly figure. Returns the figure."""
    fig.update_layout(
        font_family="Inter, 'Noto Sans Telugu', sans-serif",
        title_font_family="Poppins, 'Noto Sans Telugu', sans-serif",
        title_font_size=18,
        title_font_color=PRIMARY_DARK,
        colorway=PLOTLY_COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend_title_font_color=SOIL,
        margin=dict(t=60, l=10, r=10, b=10),
    )
    fig.update_xaxes(gridcolor="#ECE7D8", zerolinecolor="#ECE7D8")
    fig.update_yaxes(gridcolor="#ECE7D8", zerolinecolor="#ECE7D8")
    return fig
