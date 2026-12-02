"""
Healthcare Analytics Portal - Streamlit Application
Main entry point for the healthcare analytics dashboard.
"""

import streamlit as st
import pandas as pd
import os
import base64

from streamlit_option_menu import option_menu
from streamlit_extras.metric_cards import style_metric_cards
import streamlit_antd_components as sac

from src.ingest import (
    parse_excel,
    clean_and_transform,
    compute_member_friction,
    get_data_quality_metrics,
    prepare_clean_export
)
from src.metrics import (
    compute_utilization_rate,
    compute_avg_approved_by_division,
    get_zero_user_cohort,
    get_high_friction_members,
    compute_spend_mix,
    get_top_merchants,
    get_denial_reasons,
    get_denial_trend,
    compute_member_behavior_trend,
    compute_timing_distribution,
    compute_food_vs_otc_by_age,
    get_summary_metrics
)
from src.charts import (
    create_utilization_chart,
    create_avg_approved_chart,
    create_spend_mix_chart,
    create_top_merchants_chart,
    create_denial_reasons_chart,
    create_denial_trend_chart,
    create_member_behavior_chart,
    create_timing_chart,
    create_food_vs_otc_chart,
    create_data_quality_chart
)
from src.insights import (
    generate_rule_based_insights,
    generate_llm_narrative,
    get_category_mapping_display,
    get_status_mapping_display
)


st.set_page_config(
    page_title="Healthcare Analytics Portal",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------------------------
# Global theme — light, neutral SaaS palette. One accent color used sparingly
# (active nav, primary buttons, metric accent) over white/slate surfaces.
# Built with real widget libraries (streamlit-option-menu, streamlit-extras,
# streamlit-antd-components) rather than ad-hoc per-element CSS.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #F7F8FA;
        --surface: #FFFFFF;
        --card-bg: #FFFFFF;
        --ink: #0F172A;
        --ink-soft: #1E293B;
        --muted: #94A3B8;
        --border: rgba(15, 23, 42, 0.08);
        --border-soft: rgba(15, 23, 42, 0.05);
        --accent: #16A34A;
        --accent-ink: #15803D;
        --accent-soft: #ECFDF5;
        --radius: 14px;
        --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
        --shadow-md: 0 1px 3px rgba(15,23,42,0.04), 0 8px 20px -10px rgba(15, 23, 42, 0.10);
        --shadow-lg: 0 16px 36px -16px rgba(15, 23, 42, 0.16);
    }

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .stApp { background: var(--surface); }
    [data-testid="stMain"] { background: var(--surface); }

    .main .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 0.6rem !important;
        padding-bottom: 2rem !important;
        padding-left: 1.75rem !important;
        padding-right: 1.75rem !important;
        max-width: 1280px;
    }

    h1, h2, h3, h4 { font-weight: 700 !important; letter-spacing: -0.02em; color: var(--ink) !important; }
    p, span, label, div { color: var(--ink-soft); }
    /* st.caption dims its text via opacity regardless of color — undo that
       so the subtitle reads at full strength instead of washed out. */
    [data-testid="stCaptionContainer"] { opacity: 1 !important; }
    [data-testid="stCaptionContainer"] p { color: var(--ink-soft) !important; }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    /* Keep the sidebar re-expand control usable even though the rest of the
       default Streamlit header is hidden above. */
    [data-testid="stExpandSidebarButton"] {
        visibility: visible !important;
        position: fixed !important;
        top: 0.6rem;
        left: 0.6rem;
        z-index: 999999;
    }
    /* When the sidebar is collapsed, Streamlit shrinks its box to 0 width but
       leaves stMain's own computed offset/width pinned to the expanded
       layout — the main content never reclaims the freed space. Detect the
       collapsed state (the header then holds the "expand" button instead of
       the sidebar holding the "collapse" one) and pull main back to full
       width ourselves. */
    [data-testid="stHeader"]:has([data-testid="stExpandSidebarButton"]) ~ [data-testid="stMain"] {
        margin-left: -230px !important;
        width: calc(100% + 230px) !important;
    }

    /* ---------- Sidebar: narrower, tighter, light ---------- */
    [data-testid="stSidebar"] {
        background: var(--bg);
        border-right: none;
        width: 230px !important;
        min-width: 230px !important;
        max-width: 230px !important;
    }
    /* The resize handle paints its own gradient line at the sidebar's edge —
       that's the visible divider, not a border. Keep it draggable, drop the line. */
    [data-testid="stSidebarResizeHandle"] {
        background: transparent !important;
    }
    [data-testid="stSidebarContent"] { padding: 0 0.75rem !important; }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.6rem !important; }
    /* Streamlit reserves a fixed header/logo band above the sidebar's own
       content even when st.logo() isn't used — collapse it so our logo
       markup can sit flush at the very top. */
    /* Shrink the reserved header band down to just the collapse ("«")
       button's own size instead of removing it — that keeps the control in
       its normal spot (no z-index fights) while pulling the logo up close
       behind it. */
    [data-testid="stSidebarHeader"] {
        height: 36px !important; min-height: 36px !important; padding: 0 !important; margin: 0 0 0.25rem 0 !important;
        display: flex !important; align-items: center !important; justify-content: flex-end !important;
    }
    [data-testid="stLogoSpacer"] { display: none !important; }
    [data-testid="stSidebarUserContent"] { padding-top: 0.2rem !important; }
    /* Streamlit only reveals the collapse ("«") control on hover by default —
       keep it permanently visible, same treatment as the re-expand button. */
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapseButton"] * {
        visibility: visible !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: var(--card-bg);
        border: none;
        border-radius: 10px;
        box-shadow: none;
    }
    [data-testid="stSidebar"] label { font-size: 0.85rem; }

    /* ---------- Buttons ---------- */
    .stButton > button {
        background: var(--accent) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        padding: 0.55rem 1.3rem !important;
        box-shadow: none !important;
        transition: filter 0.15s ease, transform 0.15s ease !important;
    }
    .stButton > button:hover { filter: brightness(0.93); transform: translateY(-1px); }

    .stDownloadButton > button {
        background: var(--surface) !important;
        color: var(--ink) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        box-shadow: var(--shadow-sm) !important;
        transition: border-color 0.15s ease, color 0.15s ease !important;
    }
    .stDownloadButton > button:hover { border-color: var(--accent) !important; color: var(--accent-ink) !important; }

    /* ---------- File uploader: neutral, accent only on hover ---------- */
    [data-testid="stFileUploader"] section {
        border: 1.5px dashed var(--border) !important;
        border-radius: 12px !important;
        background: var(--bg) !important;
        transition: border-color 0.15s ease;
    }
    [data-testid="stFileUploader"] section:hover { border-color: var(--accent) !important; }
    [data-testid="stFileUploader"] button {
        background: var(--accent) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }

    /* ---------- Dataframes / charts ---------- */
    .stDataFrame, .stPlotlyChart {
        border-radius: 10px;
        border: none;
        overflow: hidden;
    }

    /* ---------- Alerts: soft pastel, consistent radius ---------- */
    .stSuccess, .stInfo, .stWarning, .stError { border-radius: 10px !important; }

    /* ---------- Section headers ---------- */
    .sec-head {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        margin-bottom: 1rem;
        padding-bottom: 0.6rem;
        border-bottom: 1px solid var(--border-soft);
    }
    .sec-head .sec-dot {
        width: 7px; height: 7px; border-radius: 50%;
        background: var(--accent);
        flex-shrink: 0;
    }
    .sec-head h3 {
        margin: 0 !important;
        font-size: 0.98rem !important;
        font-weight: 700 !important;
        color: var(--ink) !important;
    }
</style>
""", unsafe_allow_html=True)

CARD_STYLE = """
border: none;
border-radius: var(--radius);
padding: 1.1rem 1.2rem 0.9rem 1.2rem;
background: var(--card-bg);
box-shadow: none;
margin-bottom: 0.9rem;
"""


def card(key):
    """A native, keyed st.container styled via its generated .st-key-<key> class."""
    st.html(f"<style>.st-key-{key} {{ {CARD_STYLE} }}</style>")
    return st.container(key=key)


def section_header(label, color=None):
    """Small, quiet section label — one accent dot, no rainbow colors."""
    st.markdown(f"<div class='sec-head'><span class='sec-dot'></span><h3>{label}</h3></div>", unsafe_allow_html=True)


def get_logo_base64():
    try:
        with open("static/logo.png", "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return None


logo_b64 = get_logo_base64()

if 'df' not in st.session_state:
    st.session_state.df = None
if 'metadata' not in st.session_state:
    st.session_state.metadata = None

# ---------------------------------------------------------------------------
# Sidebar — brand + navigation (streamlit-option-menu) + settings
# ---------------------------------------------------------------------------
with st.sidebar:
    if logo_b64:
        st.markdown(
            f"<div style='margin:0 0 0.4rem 0;'>"
            f"<img src='data:image/png;base64,{logo_b64}' style='height:30px;border-radius:6px;'/>"
            f"</div>",
            unsafe_allow_html=True
        )
    else:
        st.markdown("#### 🏥 Tip a ScRxipt")

    page = option_menu(
        menu_title=None,
        options=["Upload", "Utilization", "Compliance", "Member Behavior", "AI Insights"],
        icons=["cloud-upload", "bar-chart-line", "shield-check", "people", "stars"],
        default_index=0,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "icon": {"color": "#64748B", "font-size": "15px"},
            "nav-link": {
                "font-family": "Inter, sans-serif",
                "font-size": "13px",
                "font-weight": "500",
                "color": "#475569",
                "text-align": "left",
                "white-space": "nowrap",
                "margin": "3px 0",
                "padding": "10px 12px",
                "border-radius": "9px",
                "border-left": "3px solid transparent",
                "transition": "background-color 0.15s ease, border-color 0.15s ease",
                "--hover-color": "#EEF1F5",
            },
            "nav-link-selected": {
                "background-color": "#ECFDF5",
                "color": "#15803D",
                "font-weight": "700",
                "border-left": "3px solid #16A34A",
                "box-shadow": "none",
            },
        },
    )

    hide_provider_address = st.toggle("Hide Provider Address", value=True)
    zero_user_months = st.slider("Zero-User Lookback (months)", 1, 12, 3)

    with st.expander("Category Mapping"):
        for cat, rule in get_category_mapping_display().items():
            st.write(f"**{cat}:** {rule}")

    with st.expander("Status Mapping"):
        for status, values in get_status_mapping_display().items():
            if isinstance(values, list):
                st.write(f"**{status}:** {', '.join(values)}")
            else:
                st.write(f"**{status}:** {values}")

# ---------------------------------------------------------------------------
# Top banner — light, minimal: breadcrumb/title + subtitle that change per
# page, a status pill, and a settings/avatar pair on the right.
# ---------------------------------------------------------------------------
PAGE_SUBTITLES = {
    "Upload": "Upload your Transaction History Report to generate insights and dashboards",
    "Utilization": "How benefit dollars are being used across divisions and members",
    "Compliance": "Spend mix, merchant activity, and denial patterns",
    "Member Behavior": "When and how members are spending over time",
    "AI Insights": "Rule-based findings and an AI-generated executive summary",
}

top_l, top_r = st.columns([3, 1])
with top_l:
    st.markdown(
        f"<div style='display:flex;align-items:baseline;gap:0.5rem;'>"
        f"<span style='font-size:0.8rem;font-weight:600;color:var(--muted);'>Dashboard</span>"
        f"<span style='font-size:0.8rem;color:var(--muted);'>/</span>"
        f"<span style='font-size:0.8rem;font-weight:600;color:var(--accent-ink);'>{page}</span>"
        f"</div>",
        unsafe_allow_html=True
    )
    st.markdown("## Healthcare Analytics Portal")
    st.caption(PAGE_SUBTITLES.get(page, ""))
with top_r:
    st.markdown(
        "<div style='display:flex;justify-content:flex-end;align-items:center;gap:0.5rem;padding-top:1.6rem;'>"
        "<span style='display:inline-flex;align-items:center;gap:0.4rem;"
        "padding:0.35rem 0.8rem;border-radius:999px;background:#ECFDF5;"
        "border:1px solid rgba(22,163,74,0.18);font-size:0.78rem;font-weight:600;color:#15803D;'>"
        "<span style='width:6px;height:6px;border-radius:50%;background:#16A34A;'></span>Live"
        "</span>"
        "<span title='Settings' style='display:inline-flex;align-items:center;justify-content:center;"
        "width:30px;height:30px;border-radius:9px;background:#F1F5F9;color:#64748B;cursor:pointer;'>"
        "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2'>"
        "<circle cx='12' cy='12' r='3'></circle>"
        "<path d='M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z'></path>"
        "</svg></span>"
        "<span title='Account' style='display:inline-flex;align-items:center;justify-content:center;"
        "width:30px;height:30px;border-radius:50%;background:linear-gradient(135deg,#16A34A,#0EA5E9);"
        "color:white;font-size:0.72rem;font-weight:700;cursor:pointer;'>TS</span>"
        "</div>",
        unsafe_allow_html=True
    )

st.markdown("<div style='height:0.25rem'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Upload page
# ---------------------------------------------------------------------------
if page == "Upload":
    with card("upload_card"):
        uploaded_file = st.file_uploader(
            "Upload Transaction History Report (.xlsx)",
            type=['xlsx'],
            help="Upload an Excel file with transaction history. The system will automatically detect the header row."
        )

        if uploaded_file is not None:
            with st.spinner("Processing file..."):
                df_raw, metadata = parse_excel(uploaded_file)

                if df_raw.empty:
                    st.error("Failed to parse the uploaded file. Please check the file format.")
                    if metadata.get('parsing_errors'):
                        st.error(f"Errors: {metadata['parsing_errors']}")
                else:
                    df = clean_and_transform(df_raw)
                    df = compute_member_friction(df)

                    st.session_state.df = df
                    st.session_state.metadata = metadata

                    st.success(f"Successfully loaded {len(df):,} transactions from {metadata.get('original_rows', 0):,} rows.")
                    st.info(f"Header detected at row {metadata.get('header_row_detected', 0) + 1}")

        if st.session_state.df is None:
            sac.alert(
                label="Expected File Format",
                description=(
                    "The uploaded Excel file should contain: Employer Name/ID, Employee ID, SSN, Birth Date, "
                    "Division, Account Type/Segment, Transaction Date/Status/Amount, Denied Amount/Reason, "
                    "Provider Name/Address, MCC. The header row is auto-detected by searching for "
                    "'Transaction Date' and 'Transaction Status'."
                ),
                banner=False,
                icon=True,
                color="info",
            )

    if st.session_state.df is not None:
        df = st.session_state.df

        with card("kpi_strip_card"):
            section_header("At a Glance", color="green")
            summary = get_summary_metrics(df)
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total Transactions", f"{summary.get('total_txns', 0):,}")
            k2.metric("Total Approved", f"${summary.get('total_approved', 0):,.0f}")
            k3.metric("Approval Rate", f"{summary.get('approval_rate', 0):.1f}%")
            k4.metric("Unique Members", f"{summary.get('unique_members', 0):,}")
            style_metric_cards(background_color="#FFFFFF", border_left_color="#22C55E", border_radius_px=12)

        with card("quality_card"):
            section_header("Data Quality", color="blue")
            quality_metrics = get_data_quality_metrics(df)

            m1, m2, m3, m4, m5, m6 = st.columns(6)
            m1.metric("Total Rows", f"{quality_metrics['total_rows']:,}")
            m2.metric("Missing Member Key", f"{quality_metrics['missing_member_key_pct']:.1f}%")
            m3.metric("Missing Division", f"{quality_metrics['missing_division_pct']:.1f}%")
            m4.metric("Missing Status", f"{quality_metrics['missing_status_pct']:.1f}%")
            m5.metric("Missing Amount", f"{quality_metrics['missing_amount_pct']:.1f}%")
            m6.metric("Unmapped Category", f"{quality_metrics['unmapped_category_pct']:.1f}%")
            style_metric_cards(background_color="#FFFFFF", border_left_color="#22C55E", border_radius_px=12)

            quality_chart = create_data_quality_chart(quality_metrics)
            if quality_chart:
                st.plotly_chart(quality_chart, use_container_width=True)

        with card("download_card"):
            section_header("Download Options", color="gray")
            d1, d2 = st.columns(2)
            with d1:
                export_df = prepare_clean_export(df)
                if hide_provider_address and 'Provider Address' in export_df.columns:
                    export_df['Provider Address'] = '[HIDDEN]'
                csv_data = export_df.to_csv(index=False)
                st.download_button(
                    label="Download Cleaned Data (CSV)",
                    data=csv_data,
                    file_name="cleaned_transaction_data.csv",
                    mime="text/csv"
                )
            with d2:
                st.caption("Privacy note: SSN and bank account fields are removed. Provider addresses are hidden by default.")

elif st.session_state.df is None:
    with card("empty_state_card"):
        sac.result(label="No data loaded yet", description="Go to the Upload page to add a Transaction History Report.", status="empty")

else:
    df = st.session_state.df

    # -------------------------------------------------------------------
    # Utilization
    # -------------------------------------------------------------------
    if page == "Utilization":
        with st.spinner("Loading utilization dashboard..."):
            with card("util_rate_card"):
                section_header("Utilization Rate", color="green")
                util_rate = compute_utilization_rate(df)
                if not util_rate.empty:
                    util_chart = create_utilization_chart(util_rate)
                    if util_chart:
                        st.plotly_chart(util_chart, use_container_width=True)
                else:
                    st.info("Not enough data to compute utilization rates.")

        with card("avg_approved_card"):
            section_header("Average Approved Amount by Division", color="green")
            avg_approved = compute_avg_approved_by_division(df)
            if not avg_approved.empty:
                c1, c2 = st.columns([2, 1])
                with c1:
                    avg_chart = create_avg_approved_chart(avg_approved)
                    if avg_chart:
                        st.plotly_chart(avg_chart, use_container_width=True)
                with c2:
                    st.dataframe(avg_approved, use_container_width=True)
            else:
                st.info("No division data available.")

        with card("zero_user_card"):
            section_header(f"Zero-User Cohort (Last {zero_user_months} Months)", color="orange")
            zero_users = get_zero_user_cohort(df, zero_user_months)
            if not zero_users.empty:
                st.write(f"Found {len(zero_users):,} members with zero approved spend")
                st.dataframe(zero_users, use_container_width=True, height=300)
                csv_zero = zero_users.to_csv(index=False)
                st.download_button("Download Zero-User List (CSV)", data=csv_zero, file_name="zero_user_cohort.csv", mime="text/csv")
            else:
                st.success("No zero-users found in the selected period.")

        with card("friction_card"):
            section_header("High-Friction Members", color="red")
            friction_members = get_high_friction_members(df)
            if not friction_members.empty:
                st.write(f"Found {len(friction_members):,} members with denials")
                st.dataframe(friction_members, use_container_width=True, height=300)
                csv_friction = friction_members.to_csv(index=False)
                st.download_button("Download High-Friction Members (CSV)", data=csv_friction, file_name="high_friction_members.csv", mime="text/csv")
            else:
                st.success("No high-friction members found.")

    # -------------------------------------------------------------------
    # Compliance
    # -------------------------------------------------------------------
    elif page == "Compliance":
        with st.spinner("Loading compliance dashboard..."):
            with card("spend_mix_card"):
                section_header("Spend Mix by Category", color="blue")
                approved_only_toggle = st.toggle("Show Approved Only", value=False, key="spend_mix_toggle")
                spend_mix = compute_spend_mix(df, approved_only=approved_only_toggle)
                if not spend_mix.empty:
                    c1, c2 = st.columns([2, 1])
                    with c1:
                        mix_chart = create_spend_mix_chart(spend_mix, approved_only=approved_only_toggle)
                        if mix_chart:
                            st.plotly_chart(mix_chart, use_container_width=True)
                    with c2:
                        st.dataframe(spend_mix, use_container_width=True)
                else:
                    st.info("No spend data available.")

        with card("merchants_card"):
            section_header("Top Merchants", color="blue")
            c1, c2 = st.columns(2)
            with c1:
                st.write("**Top Approved Merchants**")
                approved_merchants = get_top_merchants(df, status='Approved', limit=10)
                if not approved_merchants.empty:
                    approved_chart = create_top_merchants_chart(approved_merchants, status='Approved')
                    if approved_chart:
                        st.plotly_chart(approved_chart, use_container_width=True)
                else:
                    st.info("No approved merchant data available.")
            with c2:
                st.write("**Top Denied Merchants**")
                denied_merchants = get_top_merchants(df, status='Denied', limit=10)
                if not denied_merchants.empty:
                    denied_chart = create_top_merchants_chart(denied_merchants, status='Denied')
                    if denied_chart:
                        st.plotly_chart(denied_chart, use_container_width=True)
                else:
                    st.info("No denied merchant data available.")

        with card("denial_card"):
            section_header("Denial Reasons", color="red")
            c1, c2 = st.columns(2)
            with c1:
                denial_reasons = get_denial_reasons(df)
                if not denial_reasons.empty:
                    reasons_chart = create_denial_reasons_chart(denial_reasons)
                    if reasons_chart:
                        st.plotly_chart(reasons_chart, use_container_width=True)
                else:
                    st.info("No denial reason data available.")
            with c2:
                denial_trend = get_denial_trend(df)
                if not denial_trend.empty:
                    trend_chart = create_denial_trend_chart(denial_trend)
                    if trend_chart:
                        st.plotly_chart(trend_chart, use_container_width=True)
                else:
                    st.info("Not enough data for denial trends.")

    # -------------------------------------------------------------------
    # Member Behavior
    # -------------------------------------------------------------------
    elif page == "Member Behavior":
        with st.spinner("Loading member behavior dashboard..."):
            with card("behavior_trend_card"):
                section_header("Transaction Behavior Over Time", color="violet")
                behavior_trend = compute_member_behavior_trend(df)
                if not behavior_trend.empty:
                    behavior_chart = create_member_behavior_chart(behavior_trend)
                    if behavior_chart:
                        st.plotly_chart(behavior_chart, use_container_width=True)
                else:
                    st.info("Not enough data for behavior trends.")

        with card("timing_food_card"):
            c1, c2 = st.columns(2)
            with c1:
                section_header("Timing of Spend", color="violet")
                timing_dist = compute_timing_distribution(df)
                if not timing_dist.empty:
                    timing_chart = create_timing_chart(timing_dist)
                    if timing_chart:
                        st.plotly_chart(timing_chart, use_container_width=True)
                else:
                    st.info("No timing data available.")
            with c2:
                section_header("Food vs OTC by Age Band", color="violet")
                food_otc = compute_food_vs_otc_by_age(df)
                if not food_otc.empty:
                    food_otc_chart = create_food_vs_otc_chart(food_otc)
                    if food_otc_chart:
                        st.plotly_chart(food_otc_chart, use_container_width=True)
                else:
                    st.info("No Food/OTC age band data available.")

    # -------------------------------------------------------------------
    # AI Insights
    # -------------------------------------------------------------------
    elif page == "AI Insights":
        summary_metrics = get_summary_metrics(df)

        with card("rule_insights_card"):
            section_header("Rule-Based Insights", color="green")
            insights = generate_rule_based_insights(summary_metrics)
            for insight in insights:
                st.markdown(f"• {insight}")

        has_ai_integration = bool(os.environ.get('AI_INTEGRATIONS_OPENAI_API_KEY') and os.environ.get('AI_INTEGRATIONS_OPENAI_BASE_URL'))

        with card("narrative_card"):
            section_header("Executive Narrative (AI-Generated)", color="blue")
            if has_ai_integration:
                if st.button("Generate Executive Narrative"):
                    with st.spinner("Generating narrative with AI..."):
                        narrative = generate_llm_narrative(summary_metrics)
                        if narrative:
                            st.markdown(narrative)
                        else:
                            st.warning("Could not generate narrative.")
            else:
                st.info("AI integration is being configured. The executive narrative feature will be available shortly.")

        with card("summary_metrics_card"):
            section_header("Summary Metrics", color="gray")
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Total Transactions", f"{summary_metrics.get('total_txns', 0):,}")
                st.metric("Unique Members", f"{summary_metrics.get('unique_members', 0):,}")
            with c2:
                st.metric("Total Approved", f"${summary_metrics.get('total_approved', 0):,.2f}")
                st.metric("Total Denied", f"${summary_metrics.get('total_denied', 0):,.2f}")
            with c3:
                st.metric("Approval Rate", f"{summary_metrics.get('approval_rate', 0):.1f}%")
                st.metric("Denial Rate", f"{summary_metrics.get('denial_rate', 0):.1f}%")
            with c4:
                st.metric("Zero-Users", f"{summary_metrics.get('zero_user_count', 0):,}")
                st.metric("Friction Members", f"{summary_metrics.get('friction_members', 0):,}")
            style_metric_cards(background_color="#FFFFFF", border_left_color="#22C55E", border_radius_px=12)
