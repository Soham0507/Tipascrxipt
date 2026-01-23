"""
Healthcare Analytics Portal - Streamlit Application
Main entry point for the healthcare analytics dashboard.
"""

import streamlit as st
import pandas as pd
import os
import base64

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
    layout="wide"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Work+Sans:wght@300;400;500;600;700&display=swap');
    
    * {
        font-family: 'Work Sans', sans-serif !important;
    }
    
    .stApp {
        background-color: #FFFFFF;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Work Sans', sans-serif !important;
        font-weight: 600 !important;
        color: #000000 !important;
    }
    
    .main-header {
        background: linear-gradient(135deg, #32CD32 0%, #28a428 100%);
        padding: 1.5rem 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        color: white;
        display: flex;
        align-items: center;
        gap: 1.5rem;
    }
    
    .main-header .logo {
        height: 50px;
        background: white;
        padding: 8px 12px;
        border-radius: 8px;
    }
    
    .main-header .header-text {
        flex: 1;
    }
    
    .main-header h1 {
        color: white !important;
        margin: 0;
        font-size: 2rem;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        margin-top: 0.25rem;
        font-size: 1rem;
    }
    
    .stButton > button {
        background-color: #32CD32 !important;
        color: white !important;
        border: none !important;
        border-radius: 5px !important;
        font-family: 'Work Sans', sans-serif !important;
        font-weight: 500 !important;
        padding: 0.5rem 1.5rem !important;
        transition: all 0.3s ease !important;
    }
    
    .stButton > button:hover {
        background-color: #28a428 !important;
        box-shadow: 0 4px 12px rgba(50, 205, 50, 0.3) !important;
    }
    
    .stDownloadButton > button {
        background-color: #32CD32 !important;
        color: white !important;
        border: none !important;
        border-radius: 5px !important;
        font-family: 'Work Sans', sans-serif !important;
    }
    
    .stDownloadButton > button:hover {
        background-color: #28a428 !important;
    }
    
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #F8F9FA;
        border-radius: 5px;
        padding: 10px 20px;
        font-family: 'Work Sans', sans-serif !important;
        font-weight: 500;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #32CD32 !important;
        color: white !important;
    }
    
    .stMetric {
        background-color: #F8F9FA;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #32CD32;
    }
    
    .stMetric label {
        font-family: 'Work Sans', sans-serif !important;
        font-weight: 500 !important;
    }
    
    .stExpander {
        border: 1px solid #B9C2CF;
        border-radius: 8px;
    }
    
    [data-testid="stSidebar"] {
        background-color: #F8F9FA;
    }
    
    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3 {
        color: #000000 !important;
    }
    
    .stFileUploader {
        border: 2px dashed #32CD32 !important;
        border-radius: 10px !important;
        padding: 1rem !important;
    }
    
    div[data-testid="stFileUploader"] > section {
        border: 2px dashed #32CD32;
        border-radius: 10px;
        background-color: #f8fff8;
    }
    
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }
    
    .stSuccess {
        background-color: #d4edda;
        border-left: 4px solid #32CD32;
    }
    
    .stInfo {
        border-left: 4px solid #B9C2CF;
    }
    
    a {
        color: #32CD32 !important;
    }
    
    a:hover {
        color: #28a428 !important;
    }
</style>
""", unsafe_allow_html=True)

def get_logo_base64():
    try:
        with open("static/logo.png", "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return None

logo_b64 = get_logo_base64()
logo_html = f'<img src="data:image/png;base64,{logo_b64}" alt="Tip a ScRxipt" class="logo">' if logo_b64 else ''

st.markdown(f"""
<div class="main-header">
    {logo_html}
    <div class="header-text">
        <h1>Healthcare Analytics Portal</h1>
        <p>Upload your Transaction History Report to generate insights and dashboards</p>
    </div>
</div>
""", unsafe_allow_html=True)

if 'df' not in st.session_state:
    st.session_state.df = None
if 'metadata' not in st.session_state:
    st.session_state.metadata = None

with st.sidebar:
    st.header("Settings")
    
    hide_provider_address = st.toggle("Hide Provider Address", value=True)
    zero_user_months = st.slider("Zero-User Lookback (months)", 1, 12, 3)
    
    st.divider()
    
    with st.expander("Category Mapping"):
        st.write("Current category rules:")
        for cat, rule in get_category_mapping_display().items():
            st.write(f"**{cat}:** {rule}")
    
    with st.expander("Status Mapping"):
        st.write("Current status group rules:")
        for status, values in get_status_mapping_display().items():
            if isinstance(values, list):
                st.write(f"**{status}:** {', '.join(values)}")
            else:
                st.write(f"**{status}:** {values}")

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

if st.session_state.df is not None:
    df = st.session_state.df
    
    with st.expander("Data Quality Panel", expanded=False):
        quality_metrics = get_data_quality_metrics(df)
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.metric("Total Rows", f"{quality_metrics['total_rows']:,}")
            st.metric("Missing Member Key", f"{quality_metrics['missing_member_key_pct']:.1f}%")
            st.metric("Missing Division", f"{quality_metrics['missing_division_pct']:.1f}%")
            st.metric("Missing Status", f"{quality_metrics['missing_status_pct']:.1f}%")
            st.metric("Missing Amount", f"{quality_metrics['missing_amount_pct']:.1f}%")
            st.metric("Unmapped Category", f"{quality_metrics['unmapped_category_pct']:.1f}%")
        
        with col2:
            quality_chart = create_data_quality_chart(quality_metrics)
            if quality_chart:
                st.plotly_chart(quality_chart, use_container_width=True)
    
    tab1, tab2, tab3, tab4 = st.tabs(["Utilization", "Compliance", "Member Behavior", "AI Insights"])
    
    with tab1:
        st.header("Utilization Dashboard")
        
        util_rate = compute_utilization_rate(df)
        if not util_rate.empty:
            util_chart = create_utilization_chart(util_rate)
            if util_chart:
                st.plotly_chart(util_chart, use_container_width=True)
        else:
            st.info("Not enough data to compute utilization rates.")
        
        st.subheader("Average Approved Amount by Division")
        avg_approved = compute_avg_approved_by_division(df)
        if not avg_approved.empty:
            col1, col2 = st.columns([2, 1])
            with col1:
                avg_chart = create_avg_approved_chart(avg_approved)
                if avg_chart:
                    st.plotly_chart(avg_chart, use_container_width=True)
            with col2:
                st.dataframe(avg_approved, use_container_width=True)
        else:
            st.info("No division data available.")
        
        st.subheader(f"Zero-User Cohort (Last {zero_user_months} Months)")
        zero_users = get_zero_user_cohort(df, zero_user_months)
        
        if not zero_users.empty:
            st.write(f"Found {len(zero_users):,} members with zero approved spend")
            st.dataframe(zero_users, use_container_width=True, height=300)
            
            csv_zero = zero_users.to_csv(index=False)
            st.download_button(
                label="Download Zero-User List (CSV)",
                data=csv_zero,
                file_name="zero_user_cohort.csv",
                mime="text/csv"
            )
        else:
            st.success("No zero-users found in the selected period.")
        
        st.subheader("High-Friction Members")
        friction_members = get_high_friction_members(df)
        
        if not friction_members.empty:
            st.write(f"Found {len(friction_members):,} members with denials")
            st.dataframe(friction_members, use_container_width=True, height=300)
            
            csv_friction = friction_members.to_csv(index=False)
            st.download_button(
                label="Download High-Friction Members (CSV)",
                data=csv_friction,
                file_name="high_friction_members.csv",
                mime="text/csv"
            )
        else:
            st.success("No high-friction members found.")
    
    with tab2:
        st.header("Compliance Dashboard")
        
        st.subheader("Spend Mix by Category")
        approved_only_toggle = st.toggle("Show Approved Only", value=False, key="spend_mix_toggle")
        
        spend_mix = compute_spend_mix(df, approved_only=approved_only_toggle)
        if not spend_mix.empty:
            col1, col2 = st.columns([2, 1])
            with col1:
                mix_chart = create_spend_mix_chart(spend_mix, approved_only=approved_only_toggle)
                if mix_chart:
                    st.plotly_chart(mix_chart, use_container_width=True)
            with col2:
                st.dataframe(spend_mix, use_container_width=True)
        else:
            st.info("No spend data available.")
        
        st.subheader("Top Merchants")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Top Approved Merchants**")
            approved_merchants = get_top_merchants(df, status='Approved', limit=10)
            if not approved_merchants.empty:
                approved_chart = create_top_merchants_chart(approved_merchants, status='Approved')
                if approved_chart:
                    st.plotly_chart(approved_chart, use_container_width=True)
            else:
                st.info("No approved merchant data available.")
        
        with col2:
            st.write("**Top Denied Merchants**")
            denied_merchants = get_top_merchants(df, status='Denied', limit=10)
            if not denied_merchants.empty:
                denied_chart = create_top_merchants_chart(denied_merchants, status='Denied')
                if denied_chart:
                    st.plotly_chart(denied_chart, use_container_width=True)
            else:
                st.info("No denied merchant data available.")
        
        st.subheader("Denial Reasons")
        col1, col2 = st.columns(2)
        
        with col1:
            denial_reasons = get_denial_reasons(df)
            if not denial_reasons.empty:
                reasons_chart = create_denial_reasons_chart(denial_reasons)
                if reasons_chart:
                    st.plotly_chart(reasons_chart, use_container_width=True)
            else:
                st.info("No denial reason data available.")
        
        with col2:
            denial_trend = get_denial_trend(df)
            if not denial_trend.empty:
                trend_chart = create_denial_trend_chart(denial_trend)
                if trend_chart:
                    st.plotly_chart(trend_chart, use_container_width=True)
            else:
                st.info("Not enough data for denial trends.")
    
    with tab3:
        st.header("Member Behavior Dashboard")
        
        st.subheader("Transaction Behavior Over Time")
        behavior_trend = compute_member_behavior_trend(df)
        if not behavior_trend.empty:
            behavior_chart = create_member_behavior_chart(behavior_trend)
            if behavior_chart:
                st.plotly_chart(behavior_chart, use_container_width=True)
        else:
            st.info("Not enough data for behavior trends.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Timing of Spend")
            timing_dist = compute_timing_distribution(df)
            if not timing_dist.empty:
                timing_chart = create_timing_chart(timing_dist)
                if timing_chart:
                    st.plotly_chart(timing_chart, use_container_width=True)
            else:
                st.info("No timing data available.")
        
        with col2:
            st.subheader("Food vs OTC by Age Band")
            food_otc = compute_food_vs_otc_by_age(df)
            if not food_otc.empty:
                food_otc_chart = create_food_vs_otc_chart(food_otc)
                if food_otc_chart:
                    st.plotly_chart(food_otc_chart, use_container_width=True)
            else:
                st.info("No Food/OTC age band data available.")
    
    with tab4:
        st.header("AI Insights")
        
        summary_metrics = get_summary_metrics(df)
        
        st.subheader("Rule-Based Insights")
        insights = generate_rule_based_insights(summary_metrics)
        
        for insight in insights:
            st.markdown(f"• {insight}")
        
        st.divider()
        
        has_openai_key = bool(os.environ.get('OPENAI_API_KEY'))
        
        if has_openai_key:
            st.subheader("Executive Narrative (AI-Generated)")
            
            if st.button("Generate Executive Narrative"):
                with st.spinner("Generating narrative with AI..."):
                    narrative = generate_llm_narrative(summary_metrics)
                    if narrative:
                        st.markdown(narrative)
                    else:
                        st.warning("Could not generate narrative.")
        else:
            st.info("Set OPENAI_API_KEY environment variable to enable AI-generated executive narratives.")
        
        st.divider()
        st.subheader("Summary Metrics")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Transactions", f"{summary_metrics.get('total_txns', 0):,}")
            st.metric("Unique Members", f"{summary_metrics.get('unique_members', 0):,}")
        with col2:
            st.metric("Total Approved", f"${summary_metrics.get('total_approved', 0):,.2f}")
            st.metric("Total Denied", f"${summary_metrics.get('total_denied', 0):,.2f}")
        with col3:
            st.metric("Approval Rate", f"{summary_metrics.get('approval_rate', 0):.1f}%")
            st.metric("Denial Rate", f"{summary_metrics.get('denial_rate', 0):.1f}%")
        with col4:
            st.metric("Zero-Users", f"{summary_metrics.get('zero_user_count', 0):,}")
            st.metric("Friction Members", f"{summary_metrics.get('friction_members', 0):,}")
    
    st.divider()
    
    st.subheader("Download Options")
    
    col1, col2 = st.columns(2)
    
    with col1:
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
    
    with col2:
        st.write("Privacy note: SSN and bank account fields are removed. Provider addresses are hidden by default.")

else:
    st.info("Please upload a Transaction History Report (.xlsx) to get started.")
    
    st.subheader("Expected File Format")
    st.write("""
    The uploaded Excel file should contain a Transaction History Report with columns such as:
    - Employer Name, Employer ID
    - Employee ID, SSN, Birth Date
    - Division, Account Type, Account Segment
    - Transaction Date, Transaction Status, Transaction Amount
    - Denied Amount, Denied Reason
    - Provider Name, Provider Address, MCC
    
    The system will automatically detect the header row by searching for 'Transaction Date' and 'Transaction Status'.
    """)
