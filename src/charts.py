"""
Chart generation module for healthcare analytics portal.
All Plotly chart definitions.
"""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Optional

BRAND_COLORS = {
    'primary': '#32CD32',
    'primary_dark': '#28a428',
    'accent': '#B9C2CF',
    'background': '#FFFFFF',
    'text': '#000000',
    'success': '#32CD32',
    'danger': '#e74c3c',
    'warning': '#f39c12'
}

COLOR_SEQUENCE = ['#32CD32', '#28a428', '#90EE90', '#228B22', '#006400', '#B9C2CF', '#808080']


def apply_brand_layout(fig: go.Figure) -> go.Figure:
    """Apply consistent branding to all charts."""
    fig.update_layout(
        font_family="Inter, -apple-system, BlinkMacSystemFont, sans-serif",
        font_color="#1E293B",
        title_font_size=14,
        title_font_color="#1E293B",
        title_font_weight=600,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(248,250,252,0.5)",
        colorway=COLOR_SEQUENCE,
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="#E2E8F0",
            borderwidth=1,
            font=dict(size=11)
        ),
        xaxis=dict(
            gridcolor="#E2E8F0",
            linecolor="#E2E8F0",
            tickfont=dict(size=11, color="#64748B")
        ),
        yaxis=dict(
            gridcolor="#E2E8F0",
            linecolor="#E2E8F0",
            tickfont=dict(size=11, color="#64748B")
        )
    )
    return fig


def create_utilization_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create MoM utilization rate chart segmented by Division."""
    if df.empty:
        return None
    
    fig = px.line(
        df,
        x='txn_month',
        y='utilization_rate',
        color='Division',
        markers=True,
        title='Monthly Utilization Rate by Division',
        labels={
            'txn_month': 'Month',
            'utilization_rate': 'Utilization Rate (%)',
            'Division': 'Division'
        }
    )
    
    fig.update_layout(
        xaxis_title='Month',
        yaxis_title='Utilization Rate (%)',
        legend_title='Division',
        hovermode='x unified'
    )
    
    return apply_brand_layout(fig)


def create_avg_approved_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create average approved transaction amount by Division chart."""
    if df.empty:
        return None
    
    fig = px.bar(
        df,
        x='Division',
        y='avg_approved_amount',
        text='avg_approved_amount',
        title='Average Approved Transaction Amount by Division',
        labels={
            'Division': 'Division',
            'avg_approved_amount': 'Avg Approved Amount ($)'
        },
        color='Division',
        color_discrete_sequence=COLOR_SEQUENCE
    )
    
    fig.update_traces(texttemplate='$%{text:.2f}', textposition='outside')
    fig.update_layout(showlegend=False)
    
    return apply_brand_layout(fig)


def create_spend_mix_chart(df: pd.DataFrame, approved_only: bool = False) -> Optional[go.Figure]:
    """Create spend mix by category pie chart."""
    if df.empty:
        return None
    
    title = 'Spend Mix by Category (Approved Only)' if approved_only else 'Spend Mix by Category (All Attempted)'
    
    fig = px.pie(
        df,
        values='total_amount',
        names='category',
        title=title,
        hole=0.4,
        color_discrete_sequence=COLOR_SEQUENCE
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    
    return apply_brand_layout(fig)


def create_top_merchants_chart(df: pd.DataFrame, status: str = 'Approved') -> Optional[go.Figure]:
    """Create top merchants bar chart."""
    if df.empty:
        return None
    
    color_scale = [[0, '#90EE90'], [0.5, '#32CD32'], [1, '#006400']] if status == 'Approved' else [[0, '#ffcccb'], [0.5, '#e74c3c'], [1, '#8B0000']]
    
    fig = px.bar(
        df,
        y='merchant',
        x='total_amount',
        orientation='h',
        title=f'Top {status} Merchants by Amount',
        labels={
            'merchant': 'Merchant',
            'total_amount': 'Total Amount ($)'
        },
        text='total_amount',
        color='txn_count',
        color_continuous_scale=color_scale
    )
    
    fig.update_traces(texttemplate='$%{text:.2f}', textposition='outside')
    fig.update_layout(yaxis={'categoryorder': 'total ascending'})
    
    return apply_brand_layout(fig)


def create_denial_reasons_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create denial reasons bar chart."""
    if df.empty:
        return None
    
    df_top = df.head(10)
    
    fig = px.bar(
        df_top,
        y='reason',
        x='count',
        orientation='h',
        title='Top Denial Reasons',
        labels={
            'reason': 'Denial Reason',
            'count': 'Count'
        },
        text='count',
        color='total_amount',
        color_continuous_scale=[[0, '#ffcccb'], [0.5, '#e74c3c'], [1, '#8B0000']]
    )
    
    fig.update_traces(textposition='outside')
    fig.update_layout(yaxis={'categoryorder': 'total ascending'})
    
    return apply_brand_layout(fig)


def create_denial_trend_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create denial trend line chart."""
    if df.empty:
        return None
    
    fig = px.line(
        df,
        x='txn_month',
        y='count',
        color='reason',
        markers=True,
        title='Denial Trend by Top 3 Reasons',
        labels={
            'txn_month': 'Month',
            'count': 'Denial Count',
            'reason': 'Reason'
        },
        color_discrete_sequence=['#e74c3c', '#f39c12', '#B9C2CF']
    )
    
    fig.update_layout(hovermode='x unified')
    
    return apply_brand_layout(fig)


def create_member_behavior_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create member behavior trend chart (avg txns per member)."""
    if df.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df['txn_month'],
        y=df['avg_attempted'],
        mode='lines+markers',
        name='Avg Attempted',
        line=dict(color='#B9C2CF')
    ))
    
    fig.add_trace(go.Scatter(
        x=df['txn_month'],
        y=df['avg_approved'],
        mode='lines+markers',
        name='Avg Approved',
        line=dict(color='#32CD32')
    ))
    
    fig.add_trace(go.Scatter(
        x=df['txn_month'],
        y=df['avg_denied'],
        mode='lines+markers',
        name='Avg Denied',
        line=dict(color='#e74c3c')
    ))
    
    fig.update_layout(
        title='Average Transactions per Member Over Time',
        xaxis_title='Month',
        yaxis_title='Avg Transactions',
        hovermode='x unified',
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
    )
    
    return apply_brand_layout(fig)


def create_timing_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create timing of spend pie/bar chart."""
    if df.empty:
        return None
    
    bucket_order = ['1-5', '6-15', '16-end']
    df['timing_bucket'] = pd.Categorical(df['timing_bucket'], categories=bucket_order, ordered=True)
    df = df.sort_values('timing_bucket')
    
    fig = px.bar(
        df,
        x='timing_bucket',
        y='pct',
        text='pct',
        title='Timing of Spend by Day of Month',
        labels={
            'timing_bucket': 'Day of Month Range',
            'pct': 'Percentage of Transactions (%)'
        },
        color='timing_bucket',
        color_discrete_map={
            '1-5': '#32CD32',
            '6-15': '#28a428',
            '16-end': '#006400'
        }
    )
    
    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig.update_layout(showlegend=False)
    
    return apply_brand_layout(fig)


def create_food_vs_otc_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create Food vs OTC by age band grouped bar chart."""
    if df.empty:
        return None
    
    fig = px.bar(
        df,
        x='age_band',
        y='total_amount',
        color='category',
        barmode='group',
        title='Food vs OTC Spending by Age Band',
        labels={
            'age_band': 'Age Band',
            'total_amount': 'Total Amount ($)',
            'category': 'Category'
        },
        text='total_amount',
        color_discrete_map={
            'Food': '#32CD32',
            'OTC': '#B9C2CF'
        }
    )
    
    fig.update_traces(texttemplate='$%{text:.0f}', textposition='outside')
    
    return apply_brand_layout(fig)


def create_data_quality_chart(metrics: dict) -> Optional[go.Figure]:
    """Create data quality metrics bar chart."""
    if not metrics:
        return None
    
    labels = [
        'Missing Member Key',
        'Missing Division',
        'Missing Status',
        'Missing Amount',
        'Unmapped Category'
    ]
    
    values = [
        metrics.get('missing_member_key_pct', 0),
        metrics.get('missing_division_pct', 0),
        metrics.get('missing_status_pct', 0),
        metrics.get('missing_amount_pct', 0),
        metrics.get('unmapped_category_pct', 0)
    ]
    
    colors = ['#e74c3c' if v > 20 else '#f39c12' if v > 10 else '#32CD32' for v in values]
    
    fig = go.Figure(go.Bar(
        x=values,
        y=labels,
        orientation='h',
        text=[f'{v:.1f}%' for v in values],
        textposition='outside',
        marker_color=colors
    ))
    
    fig.update_layout(
        title='Data Quality Metrics (% Missing/Unmapped)',
        xaxis_title='Percentage',
        yaxis_title='',
        xaxis=dict(range=[0, max(values) * 1.2 if max(values) > 0 else 10])
    )
    
    return apply_brand_layout(fig)
