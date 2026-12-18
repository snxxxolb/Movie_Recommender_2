import os
import html
import base64
from io import BytesIO
from PIL import Image
import streamlit as st
import pandas as pd
from recommender import CineGrowEngine


@st.cache_data
def load_clean_logo(path):
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    clean_pixels = []
    for r, g, b, a in img.getdata():
        min_ch = min(r, g, b)
        if r >= 242 and g >= 242 and b >= 242:
            new_a = 0
        elif min_ch > 220:
            new_a = int(255 * (242 - min_ch) / 22)
        else:
            new_a = 255
        clean_pixels.append((r, g, b, min(a, new_a)))
    img.putdata(clean_pixels)

    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    return img


@st.cache_data
def get_logo_b64(path):
    img = load_clean_logo(path)
    if img is None:
        return ""
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# Page Configuration
clean_icon = load_clean_logo("cinegrow.png")
st.set_page_config(
    page_title="CineGrow",
    page_icon=clean_icon,
    layout="wide"
)

# Pitch-Black (#000000) Theme
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    --bg: light-dark(#f7f9fa, #000000);
    --surface: light-dark(#ffffff, #0b0b0b);
    --surface-elevated: light-dark(#f1f5f6, #070d14);
    --surface-hover: light-dark(#eef3f4, #141414);
    --ink: light-dark(#0f171a, #f3f7f6);
    --muted: light-dark(#56676a, #8a9998);
    --border: light-dark(rgba(0, 0, 0, 0.09), rgba(255, 255, 255, 0.10));
    --border-accent: light-dark(rgba(13, 148, 136, 0.45), rgba(79, 209, 181, 0.48));
    --accent: light-dark(#0d9488, #4fd1b5);
    --accent-bg: light-dark(rgba(13, 148, 136, 0.12), rgba(79, 209, 181, 0.14));
    --accent-glow: light-dark(rgba(13, 148, 136, 0.25), rgba(79, 209, 181, 0.55));
    --accent-ink: light-dark(#ffffff, #031713);
    --blue-accent: #3b82f6;
    --blue-light: #60a5fa;
    --blue-glow: rgba(59, 130, 246, 0.45);
    --rating: light-dark(#d97706, #f4b740);
    --chip-bg: light-dark(rgba(0, 0, 0, 0.05), rgba(255, 255, 255, 0.06));
    --chip-ink: light-dark(#2c3a3d, #c8d4d3);
    --desc-ink: light-dark(#445457, #a6b5b4);
    --logo-blend: normal;

    background-color: var(--bg) !important;
    color: var(--ink);
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
section.main {
    background-color: var(--bg) !important;
    color: var(--ink);
}

/* Completely hide Streamlit top header, 3-dots menu, heading links, and all zoom/fullscreen toolbars */
header[data-testid="stHeader"],
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stMainMenu"],
#MainMenu,
[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
[data-testid="stHeaderActionElements"],
[data-testid="StyledFullScreenButton"],
[data-testid="stElementToolbar"],
button[title="View fullscreen"],
.stMarkdown h1 a,
.stMarkdown h2 a,
.stMarkdown h3 a,
.stMarkdown h4 a {
    display: none !important;
    visibility: hidden !important;
}

.block-container {
    max-width: 1240px;
    padding: 1.4rem 2.2rem 3.5rem;
}

/* Clean Non-Zoomable Brand Logo */
.brand-logo-wrap {
    display: flex;
    align-items: center;
    justify-content: center;
}

.brand-logo {
    width: 138px;
    height: auto;
    border: none !important;
    border-radius: 14px;
    mix-blend-mode: var(--logo-blend);
    pointer-events: none;
    user-select: none;
}

/* Header & Unified Glowing CineGrow Wordmark */
.hero-kicker {
    color: var(--accent);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    margin-bottom: 0.25rem;
}

.hero-title {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: clamp(2.4rem, 3.7vw, 3.2rem);
    font-weight: 700;
    letter-spacing: -0.035em;
    line-height: 1.05;
    margin: 0;
    display: inline-block;
    background: linear-gradient(110deg, #ffffff 0%, #d4fff6 45%, #4fd1b5 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 16px rgba(79, 209, 181, 0.55)) drop-shadow(0 0 34px rgba(79, 209, 181, 0.28));
}

.hero-title::selection {
    background: rgba(79, 209, 181, 0.25);
    -webkit-text-fill-color: #ffffff;
}

.hero-copy {
    color: var(--ink);
    font-size: 1.15rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    line-height: 1.38;
    margin: 0.45rem 0 0.65rem;
    max-width: 660px;
}

.hero-meta {
    color: var(--muted);
    font-size: 0.84rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}

.hero-meta b {
    color: var(--accent);
    font-weight: 800;
}

/* Blue Styling for Advanced Toggle Button */
.st-key-toggle_adv_btn button {
    background: linear-gradient(180deg, rgba(59, 130, 246, 0.22) 0%, rgba(37, 99, 235, 0.12) 100%) !important;
    border: 1px solid rgba(59, 130, 246, 0.65) !important;
    color: var(--blue-light) !important;
    font-weight: 700 !important;
    box-shadow: 0 0 18px rgba(59, 130, 246, 0.24) !important;
    transition: all 0.2s ease !important;
}

.st-key-toggle_adv_btn button:hover {
    background: linear-gradient(180deg, rgba(59, 130, 246, 0.34) 0%, rgba(37, 99, 235, 0.20) 100%) !important;
    border-color: var(--blue-light) !important;
    color: #93c5fd !important;
    box-shadow: 0 0 24px var(--blue-glow) !important;
}

/* Sleek Horizontal Pill Radio for Catalog Filters */
[data-testid="stRadio"] > div[role="radiogroup"] {
    display: flex;
    flex-direction: row;
    gap: 0.5rem;
    flex-wrap: wrap;
}

[data-testid="stRadio"] > div[role="radiogroup"] label {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 999px !important;
    padding: 0.32rem 0.9rem !important;
    margin: 0 !important;
    cursor: pointer;
    transition: all 0.16s ease;
}

[data-testid="stRadio"] > div[role="radiogroup"] label:hover {
    border-color: var(--border-accent) !important;
    background: var(--surface-hover) !important;
}

[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) {
    background: var(--accent-bg) !important;
    border-color: var(--accent) !important;
    color: var(--accent) !important;
}

[data-testid="stRadio"] > div[role="radiogroup"] label:has(input:checked) p {
    color: var(--accent) !important;
    font-weight: 700 !important;
}

/* Highlighted Feature Tabs ONLY (Outfit Font + Larger Size + Glow) */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 0.85rem;
    border-bottom: 1px solid var(--border);
    padding-bottom: 3px;
}

[data-testid="stTabs"] button[data-baseweb="tab"] {
    font-family: 'Outfit', sans-serif !important;
    color: var(--ink) !important;
    opacity: 0.72;
    font-size: 1.4rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.01em !important;
    padding: 0.75rem 1.35rem !important;
    border-radius: 10px 10px 0 0 !important;
    transition: all 0.2s ease;
}

[data-testid="stTabs"] button[data-baseweb="tab"] * {
    font-family: 'Outfit', sans-serif !important;
    font-size: 1.4rem !important;
    font-weight: 700 !important;
}

[data-testid="stTabs"] button[data-baseweb="tab"]:hover {
    opacity: 1;
    background: var(--accent-bg) !important;
    color: var(--accent) !important;
}

[data-testid="stTabs"] button[data-baseweb="tab"]:hover * {
    color: var(--accent) !important;
}

[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
    opacity: 1 !important;
    color: var(--accent) !important;
    background: linear-gradient(180deg, rgba(79, 209, 181, 0.15) 0%, rgba(79, 209, 181, 0.03) 100%) !important;
    text-shadow: 0 0 20px var(--accent-glow) !important;
}

[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] * {
    color: var(--accent) !important;
    font-weight: 800 !important;
}

[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: var(--accent) !important;
    height: 3px !important;
    box-shadow: 0 0 14px var(--accent), 0 0 28px var(--accent-glow) !important;
}

/* Blue Theme Accent Inside Slide-Over Advanced Panel */
.adv-scope ~ div [data-testid="stTabs"] button[data-baseweb="tab"]:hover,
.adv-scope ~ div [data-testid="stTabs"] button[data-baseweb="tab"]:hover * {
    background: rgba(59, 130, 246, 0.14) !important;
    color: var(--blue-light) !important;
}

.adv-scope ~ div [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--blue-light) !important;
    background: linear-gradient(180deg, rgba(59, 130, 246, 0.18) 0%, rgba(59, 130, 246, 0.03) 100%) !important;
    text-shadow: 0 0 20px var(--blue-glow) !important;
}

.adv-scope ~ div [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] * {
    color: var(--blue-light) !important;
}

.adv-scope ~ div [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: var(--blue-accent) !important;
    box-shadow: 0 0 14px var(--blue-accent), 0 0 28px var(--blue-glow) !important;
}

/* Slide-Over Advanced Panel */
@keyframes slideOverPanel {
    0% {
        opacity: 0;
        transform: translateX(48px);
    }
    100% {
        opacity: 1;
        transform: translateX(0);
    }
}

.adv-banner {
    animation: slideOverPanel 0.32s cubic-bezier(0.16, 1, 0.3, 1) forwards;
    background: linear-gradient(90deg, var(--surface-elevated), var(--surface));
    border: 1px solid rgba(59, 130, 246, 0.45);
    border-left: 4px solid var(--blue-accent);
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    margin: 0.4rem 0 1rem;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45), 0 0 24px rgba(59, 130, 246, 0.12);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
}

.adv-kicker {
    color: var(--blue-light);
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
}

.adv-title {
    color: var(--ink);
    font-size: 1.05rem;
    font-weight: 700;
    margin-top: 0.15rem;
}

.adv-sub {
    color: var(--muted);
    font-size: 0.82rem;
    font-weight: 500;
}

/* Metrics */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 0.95rem 1.1rem;
}

[data-testid="stMetricLabel"] {
    color: var(--muted);
    font-size: 0.8rem;
}

[data-testid="stMetricValue"] {
    color: var(--ink);
    font-weight: 700;
}

/* Inputs & Buttons */
[data-testid="stSelectbox"] > div > div,
[data-testid="stTextInput"] > div > div {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}

[data-testid="stSelectbox"] > div > div:focus-within,
[data-testid="stTextInput"] > div > div:focus-within {
    border-color: var(--border-accent) !important;
}

.stButton > button {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    color: var(--ink);
    font-size: 0.85rem;
    font-weight: 600;
    min-height: 2.5rem;
    padding: 0.4rem 1rem;
    transition: all 0.15s ease;
}

.stButton > button:hover {
    border-color: var(--border-accent);
    background: var(--surface-hover);
    color: var(--accent);
}

.stButton > button[kind="primary"] {
    background: var(--accent);
    border: 1px solid var(--accent);
    color: var(--accent-ink);
    font-weight: 700;
}

.stButton > button[kind="primary"]:hover {
    opacity: 0.9;
    color: var(--accent-ink);
}

/* Cards */
.film-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.1rem 1.2rem;
    margin-bottom: 0.85rem;
    transition: border-color 0.15s ease, background 0.15s ease;
}

.film-card:hover {
    background: var(--surface-hover);
    border-color: var(--border-accent);
}

.film-spotlight {
    background: var(--surface);
    border: 1px solid var(--border-accent);
    border-radius: 12px;
    padding: 1.15rem 1.3rem;
    margin: 0.7rem 0 1rem;
}

.card-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 0.75rem;
    margin-bottom: 0.4rem;
}

.card-title {
    color: var(--ink);
    font-size: 1.06rem;
    font-weight: 700;
    line-height: 1.3;
    margin: 0;
}

.card-year {
    color: var(--muted);
    font-weight: 500;
    font-size: 0.9rem;
}

.match-pill {
    background: var(--accent-bg);
    color: var(--accent);
    font-size: 0.75rem;
    font-weight: 700;
    padding: 0.22rem 0.6rem;
    border-radius: 999px;
    white-space: nowrap;
}

.tag-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.4rem;
    margin-bottom: 0.55rem;
}

.score-text {
    color: var(--rating);
    font-size: 0.82rem;
    font-weight: 700;
    margin-right: 0.35rem;
}

.genre-chip {
    background: var(--chip-bg);
    color: var(--chip-ink);
    font-size: 0.73rem;
    font-weight: 500;
    padding: 0.15rem 0.5rem;
    border-radius: 6px;
}

.indian-chip {
    background: rgba(59, 130, 246, 0.16);
    color: #60a5fa;
    border: 1px solid rgba(59, 130, 246, 0.32);
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.14rem 0.5rem;
    border-radius: 6px;
}

.card-desc {
    color: var(--desc-ink);
    font-size: 0.88rem;
    line-height: 1.5;
    margin: 0 0 0.7rem;
}

.card-footer {
    display: flex;
    flex-wrap: wrap;
    gap: 0.9rem;
    padding-top: 0.5rem;
    border-top: 1px solid var(--border);
    font-size: 0.78rem;
    color: var(--muted);
}

.card-footer b {
    color: var(--ink);
    font-weight: 600;
}

/* Comparison Bars */
.cmp-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.75rem;
}

.cmp-head {
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    font-weight: 600;
    margin-bottom: 0.45rem;
    color: var(--ink);
}

.cmp-head span:last-child {
    color: var(--muted);
    font-weight: 500;
}

.bar-bg {
    background: var(--chip-bg);
    border-radius: 999px;
    height: 6px;
    overflow: hidden;
    margin-bottom: 0.35rem;
}

.bar-a { background: var(--accent); height: 100%; border-radius: 999px; }
.bar-b { background: #3b82f6; height: 100%; border-radius: 999px; }

[data-testid="stExpander"] {
    background: var(--surface);
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}

hr {
    border-color: var(--border) !important;
    margin: 1rem 0 1.2rem !important;
}

@media (max-width: 800px) {
    .block-container { padding: 1rem 1rem 2.5rem; }
}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_engine():
    return CineGrowEngine("filmtv_movies.csv", "indian_movies.csv")


engine = load_engine()
df = engine.df
logo_b64 = get_logo_b64("cinegrow.png")

movie_list = sorted(
    df["title"].unique().tolist(),
    key=lambda t: (not t[0].isalnum(), "".join(ch for ch in t.lower() if ch.isalnum()) or t.lower())
)

if "show_advanced" not in st.session_state:
    st.session_state["show_advanced"] = False


def render_movie_card(row, badge_text=None, is_spotlight=False):
    title = html.escape(str(row.get("title", "Untitled")))
    year = html.escape(str(row.get("year", "")))
    rating = row.get("avg_vote", 0)
    raw_genres = str(row.get("genre", "")).replace(",", " ").split()
    genres = [html.escape(g) for g in raw_genres[:4]] or ["Drama"]
    genre_html = "".join(f'<span class="genre-chip">{g}</span>' for g in genres)
    catalog_chip = '<span class="indian-chip">Indian</span>' if row.get("catalog") == "Indian" else ""

    desc = str(row.get("description", "")).strip()
    if len(desc) > 210 and not is_spotlight:
        desc = desc[:207].rsplit(" ", 1)[0] + "..."
    desc_html = html.escape(desc) if desc else "No plot summary available."

    badge_html = f'<span class="match-pill">{html.escape(badge_text)}</span>' if badge_text else ""
    card_cls = "film-spotlight" if is_spotlight else "film-card"

    director = str(row.get("directors", "")).strip()
    dir_html = f"<span>Director: <b>{html.escape(director)}</b></span>" if director else ""

    card_html = (
        f'<div class="{card_cls}">'
        f'<div class="card-top">'
        f'<div class="card-title">{title} <span class="card-year">({year})</span></div>'
        f'{badge_html}'
        f'</div>'
        f'<div class="tag-row">'
        f'<span class="score-text">{rating} / 10</span>'
        f'{catalog_chip}'
        f'{genre_html}'
        f'</div>'
        f'<p class="card-desc">{desc_html}</p>'
        f'<div class="card-footer">'
        f'<span>Humor <b>{row.get("humor", 0)}/5</b></span>'
        f'<span>Tension <b>{row.get("tension", 0)}/5</b></span>'
        f'<span>Pacing <b>{row.get("rhythm", 0)}/5</b></span>'
        f'<span>Depth <b>{row.get("effort", 0)}/5</b></span>'
        f'{dir_html}'
        f'</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_card_grid(results_df, score_col=None, suffix=""):
    cols = st.columns(2)
    for idx, (_, row) in enumerate(results_df.iterrows()):
        badge = f"{row[score_col]}{suffix}" if score_col and score_col in row else None
        with cols[idx % 2]:
            render_movie_card(row, badge_text=badge)


# ==========================================
# HEADER
# ==========================================
logo_col, info_col = st.columns([0.85, 4.15], vertical_alignment="center")
with logo_col:
    if logo_b64:
        st.markdown(
            f'<div class="brand-logo-wrap"><img class="brand-logo" src="data:image/png;base64,{logo_b64}" alt="CineGrow" /></div>',
            unsafe_allow_html=True
        )
with info_col:
    st.markdown('<div class="hero-kicker">Recommendation Engine</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">CineGrow</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="hero-copy">Discover global and Indian films matched through storyline similarity and emotional tone.</p>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="hero-meta"><b>{len(df):,}</b> indexed films &nbsp;&middot;&nbsp; Global &amp; Indian catalog &nbsp;&middot;&nbsp; 70% story similarity + 30% mood alignment</div>',
        unsafe_allow_html=True
    )

st.markdown("---")

# ==========================================
# TOP BAR: PRIMARY FEATURES + ADVANCED SLIDE-OVER TOGGLE
# ==========================================
nav_spacer, adv_btn_col = st.columns([4.2, 1], vertical_alignment="center")
with nav_spacer:
    if st.session_state["show_advanced"]:
        st.markdown(
            '<div class="hero-kicker" style="margin:0; color:#60a5fa;">Workspace // Advanced Tools</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="hero-kicker" style="margin:0;">Core Discovery</div>',
            unsafe_allow_html=True
        )
with adv_btn_col:
    btn_label = "Back to Main" if st.session_state["show_advanced"] else "Advanced"
    if st.button(btn_label, width="stretch", key="toggle_adv_btn"):
        st.session_state["show_advanced"] = not st.session_state["show_advanced"]
        st.rerun()

# ==========================================
# VIEW A: SLIDE-OVER ADVANCED PANEL
# ==========================================
if st.session_state["show_advanced"]:
    st.markdown(
        '<div class="adv-scope adv-banner">'
        '<div>'
        '<div class="adv-kicker">Advanced Studio</div>'
        '<div class="adv-title">Story Search, Mood Finder &amp; Dataset Overview</div>'
        '</div>'
        '<div class="adv-sub">Click "Back to Main" above to return to Similar Movies &amp; Compare Films</div>'
        '</div>',
        unsafe_allow_html=True
    )

    adv_tab1, adv_tab2, adv_tab3 = st.tabs([
        "Story Search",
        "Mood Finder",
        "Dataset Overview"
    ])

    # ------------------------------------------
    # ADVANCED TAB 1: Story Search
    # ------------------------------------------
    with adv_tab1:
        if "story_query_input" not in st.session_state:
            st.session_state["story_query_input"] = ""

        story_catalog = st.radio(
            "Catalog",
            ["All Movies", "Indian Movies", "Global Movies"],
            horizontal=True,
            key="story_catalog"
        )

        st.caption("Quick examples")
        p1, p2, p3, p4 = st.columns(4)
        if p1.button("Undercover Spy"):
            st.session_state["story_query_input"] = "undercover intelligence spy fighting a crime syndicate"
        if p2.button("College Road Trip"):
            st.session_state["story_query_input"] = "college friends road trip adventure friendship and love"
        if p3.button("Historical Kingdom"):
            st.session_state["story_query_input"] = "ancient Indian kingdom warrior prince battle betrayal"
        if p4.button("Space Survival"):
            st.session_state["story_query_input"] = "astronauts stranded in deep space alien survival mission"

        custom_query = st.text_input(
            "Describe a storyline, theme, or setting",
            key="story_query_input",
            placeholder="e.g., detective investigating a locked-room mystery in a hill station"
        )

        with st.expander("Adjust target mood (optional)", expanded=False):
            use_text_mood = st.checkbox(
                "Blend target mood into storyline search (75% story + 25% mood)",
                value=False,
                key="use_text_mood"
            )
            qc1, qc2 = st.columns(2)
            with qc1:
                q_humor = st.slider("Target Humor", 0.0, 5.0, 2.5, 0.5, key="q_h")
                q_tension = st.slider("Target Tension", 0.0, 5.0, 3.5, 0.5, key="q_t")
            with qc2:
                q_rhythm = st.slider("Target Pacing", 0.0, 5.0, 3.5, 0.5, key="q_r")
                q_effort = st.slider("Target Depth", 0.0, 5.0, 3.0, 0.5, key="q_e")

        if st.button("Search Stories", type="primary"):
            if custom_query.strip():
                q_results = engine.recommend_from_text(
                    custom_query,
                    q_humor,
                    q_tension,
                    q_rhythm,
                    q_effort,
                    top_n=8,
                    use_mood=use_text_mood,
                    catalog=story_catalog
                )
                st.markdown("#### Best storyline matches")
                render_card_grid(q_results, score_col="Hybrid Match %", suffix="% match")
            else:
                st.warning("Enter a storyline description or pick one of the examples above.")

    # ------------------------------------------
    # ADVANCED TAB 2: Mood Finder
    # ------------------------------------------
    with adv_tab2:
        for k, default_v in [("m_h", 2.5), ("m_t", 2.5), ("m_r", 2.5), ("m_e", 2.5)]:
            if k not in st.session_state:
                st.session_state[k] = default_v

        mood_catalog = st.radio(
            "Catalog",
            ["All Movies", "Indian Movies", "Global Movies"],
            horizontal=True,
            key="mood_catalog"
        )

        st.caption("Mood presets")
        mp1, mp2, mp3, mp4 = st.columns(4)
        if mp1.button("Light & Feel-Good"):
            st.session_state.update({"m_h": 4.5, "m_t": 1.5, "m_r": 3.5, "m_e": 2.0})
        if mp2.button("Tense Thriller"):
            st.session_state.update({"m_h": 1.0, "m_t": 4.8, "m_r": 4.2, "m_e": 3.5})
        if mp3.button("High-Energy Action"):
            st.session_state.update({"m_h": 1.5, "m_t": 4.3, "m_r": 4.8, "m_e": 2.5})
        if mp4.button("Thoughtful Drama"):
            st.session_state.update({"m_h": 1.5, "m_t": 3.0, "m_r": 2.5, "m_e": 4.6})

        col1, col2 = st.columns(2)
        with col1:
            user_humor = st.slider("Humor", 0.0, 5.0, step=0.5, key="m_h")
            user_tension = st.slider("Tension", 0.0, 5.0, step=0.5, key="m_t")
        with col2:
            user_rhythm = st.slider("Pacing", 0.0, 5.0, step=0.5, key="m_r")
            user_effort = st.slider("Depth", 0.0, 5.0, step=0.5, key="m_e")

        mood_n = st.slider("Number of results", min_value=2, max_value=12, value=6, step=2, key="mood_slider")

        if st.button("Find Movies by Mood", type="primary"):
            mood_results = engine.recommend_by_mood(
                user_humor,
                user_tension,
                user_rhythm,
                user_effort,
                mood_n=mood_n,
                catalog=mood_catalog
            )
            st.markdown("#### Recommended for your mood")
            render_card_grid(mood_results, score_col="Mood Match %", suffix="% mood")

    # ------------------------------------------
    # ADVANCED TAB 3: Dataset Overview
    # ------------------------------------------
    with adv_tab3:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Films", f"{len(df):,}")
        m2.metric("Indian Films", f"{int((df['catalog'] == 'Indian').sum()):,}")
        m3.metric("Unique Directors", f"{df[df['directors'] != '']['directors'].nunique():,}")
        m4.metric("TF-IDF Vocabulary", f"{engine.tfidf_matrix.shape[1]:,}")

        st.markdown("---")
        c_chart1, c_chart2 = st.columns(2)
        with c_chart1:
            st.markdown("#### Top 10 Genres")
            primary_genres = df["genre"].str.split(",").str[0].str.split().str[0]
            st.bar_chart(primary_genres.value_counts().head(10), color="#4fd1b5")

        with c_chart2:
            st.markdown("#### Films by Decade")
            valid_years = df[(df["year"] >= 1950) & (df["year"] <= 2026)]["year"]
            decades = ((valid_years // 10) * 10).astype(str) + "s"
            st.bar_chart(decades.value_counts().sort_index(), color="#3b82f6")

# ==========================================
# VIEW B: MAIN FEATURES (SIMILAR MOVIES & COMPARE FILMS)
# ==========================================
else:
    tab1, tab2 = st.tabs([
        "Similar Movies",
        "Compare Films"
    ])

    # ------------------------------------------
    # MAIN TAB 1: Similar Movies
    # ------------------------------------------
    with tab1:
        preferred_default = "Yeh Jawaani Hai Deewani"
        default_idx = movie_list.index(preferred_default) if preferred_default in movie_list else 0

        c_sel, c_num = st.columns([3.2, 1])
        with c_sel:
            selected_movie = st.selectbox("Choose a film you enjoyed", movie_list, index=default_idx)
        with c_num:
            top_n = st.slider("Number of results", min_value=2, max_value=16, value=6, step=2, key="movie_slider")

        sel_row = df[df["title"] == selected_movie].iloc[0]
        render_movie_card(sel_row, badge_text="Selected Film", is_spotlight=True)

        sim_catalog = st.radio(
            "Recommend from",
            ["All Movies", "Indian Movies", "Global Movies"],
            horizontal=True,
            key="sim_catalog"
        )

        with st.expander("Customize target mood weights (optional)", expanded=False):
            override_mood = st.checkbox(
                "Override mood manually (by default, matches the selected film's own mood)",
                value=False
            )
            mc1, mc2 = st.columns(2)
            with mc1:
                t1_humor = st.slider("Humor", 0.0, 5.0, float(sel_row["humor"]), 0.5, key="t1_h")
                t1_tension = st.slider("Tension", 0.0, 5.0, float(sel_row["tension"]), 0.5, key="t1_t")
            with mc2:
                t1_rhythm = st.slider("Pacing", 0.0, 5.0, float(sel_row["rhythm"]), 0.5, key="t1_r")
                t1_effort = st.slider("Depth", 0.0, 5.0, float(sel_row["effort"]), 0.5, key="t1_e")

        if st.button("Find Similar Movies", type="primary"):
            use_h = t1_humor if override_mood else float(sel_row["humor"])
            use_t = t1_tension if override_mood else float(sel_row["tension"])
            use_r = t1_rhythm if override_mood else float(sel_row["rhythm"])
            use_e = t1_effort if override_mood else float(sel_row["effort"])

            results = engine.recommend_by_movie(
                selected_movie,
                use_h,
                use_t,
                use_r,
                use_e,
                top_n=top_n,
                catalog=sim_catalog
            )
            st.markdown(f"#### Top {top_n} matches for {selected_movie}")
            render_card_grid(results, score_col="Hybrid Match %", suffix="% match")

            with st.expander("View similarity score breakdown"):
                st.dataframe(
                    results[["title", "year", "catalog", "genre", "avg_vote", "Similarity Score", "Hybrid Match %", "humor", "tension", "rhythm", "effort"]],
                    width="stretch",
                    hide_index=True
                )

    # ------------------------------------------
    # MAIN TAB 2: Compare Films
    # ------------------------------------------
    with tab2:
        col_a, col_b = st.columns(2)
        idx_a = movie_list.index("Baahubali: The Beginning") if "Baahubali: The Beginning" in movie_list else 0
        idx_b = movie_list.index("RRR") if "RRR" in movie_list else min(1, len(movie_list) - 1)

        with col_a:
            movie_a = st.selectbox("First film", movie_list, index=idx_a, key="cmp_a")
        with col_b:
            movie_b = st.selectbox("Second film", movie_list, index=idx_b, key="cmp_b")

        if st.button("Compare Films", type="primary"):
            comp = engine.compare_movies(movie_a, movie_b)
            s1, s2, s3 = st.columns(3)
            s1.metric("Overall Compatibility", f"{comp['overall_pct']}%")
            s2.metric("Story Similarity", f"{comp['story_pct']}%")
            s3.metric("Mood Alignment", f"{comp['mood_pct']}%")

            p1, p2 = st.columns(2)
            with p1:
                render_movie_card(comp["m1"], badge_text="Film 1", is_spotlight=True)
            with p2:
                render_movie_card(comp["m2"], badge_text="Film 2", is_spotlight=True)

            st.markdown("#### Tone Comparison")
            axes = [
                ("Humor", "humor"),
                ("Tension", "tension"),
                ("Pacing", "rhythm"),
                ("Depth", "effort"),
            ]
            bar_cols = st.columns(2)
            for i, (label, col_key) in enumerate(axes):
                v1 = float(comp["m1"][col_key])
                v2 = float(comp["m2"][col_key])
                pct1 = min(100, int((v1 / 5.0) * 100))
                pct2 = min(100, int((v2 / 5.0) * 100))
                bar_html = (
                    f'<div class="cmp-card">'
                    f'<div class="cmp-head">'
                    f'<span>{label}</span>'
                    f'<span>{html.escape(movie_a)}: {v1}/5 &middot; {html.escape(movie_b)}: {v2}/5</span>'
                    f'</div>'
                    f'<div class="bar-bg"><div class="bar-a" style="width:{pct1}%"></div></div>'
                    f'<div class="bar-bg"><div class="bar-b" style="width:{pct2}%"></div></div>'
                    f'</div>'
                )
                with bar_cols[i % 2]:
                    st.markdown(bar_html, unsafe_allow_html=True)