"""
Metrics computation module for healthcare analytics portal.
All derived fields and aggregations for dashboards.
"""

import pandas as pd
import duckdb
from typing import Optional


def get_duckdb_connection(df: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    """Create an in-memory DuckDB connection with the data loaded."""
    conn = duckdb.connect(':memory:')
    conn.register('transactions', df)
    return conn


def compute_utilization_rate(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute MoM utilization rate: % members with >=1 approved txn per month.
    Segmented by Division.
    """
    if df.empty or 'txn_month' not in df.columns:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    WITH monthly_members AS (
        SELECT 
            txn_month,
            Division,
            COUNT(DISTINCT member_key) as total_members
        FROM transactions
        WHERE member_key IS NOT NULL
        GROUP BY txn_month, Division
    ),
    active_members AS (
        SELECT 
            txn_month,
            Division,
            COUNT(DISTINCT member_key) as active_members
        FROM transactions
        WHERE member_key IS NOT NULL AND status_group = 'Approved'
        GROUP BY txn_month, Division
    )
    SELECT 
        m.txn_month,
        m.Division,
        m.total_members,
        COALESCE(a.active_members, 0) as active_members,
        ROUND(COALESCE(a.active_members, 0) * 100.0 / NULLIF(m.total_members, 0), 1) as utilization_rate
    FROM monthly_members m
    LEFT JOIN active_members a ON m.txn_month = a.txn_month AND m.Division = a.Division
    ORDER BY m.txn_month, m.Division
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def compute_avg_approved_by_division(df: pd.DataFrame) -> pd.DataFrame:
    """Compute average approved transaction amount by Division."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    SELECT 
        Division,
        COUNT(*) as txn_count,
        ROUND(AVG(approved_amount), 2) as avg_approved_amount,
        ROUND(SUM(approved_amount), 2) as total_approved
    FROM transactions
    WHERE status_group = 'Approved' AND Division IS NOT NULL
    GROUP BY Division
    ORDER BY total_approved DESC
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_zero_user_cohort(df: pd.DataFrame, months: int = 3) -> pd.DataFrame:
    """
    Get members with $0 approved in last N months.
    Returns member list with key details for export.
    """
    if df.empty or 'txn_month' not in df.columns:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = f"""
    WITH recent_months AS (
        SELECT DISTINCT txn_month
        FROM transactions
        ORDER BY txn_month DESC
        LIMIT {months}
    ),
    all_members AS (
        SELECT DISTINCT 
            member_key,
            FIRST(Division) as Division,
            FIRST(age_band) as age_band
        FROM transactions
        WHERE member_key IS NOT NULL
        GROUP BY member_key
    ),
    active_recent AS (
        SELECT DISTINCT member_key
        FROM transactions
        WHERE txn_month IN (SELECT txn_month FROM recent_months)
          AND status_group = 'Approved'
          AND approved_amount > 0
    )
    SELECT 
        a.member_key,
        a.Division,
        a.age_band,
        'Zero-User' as cohort_type
    FROM all_members a
    WHERE a.member_key NOT IN (SELECT member_key FROM active_recent WHERE member_key IS NOT NULL)
    ORDER BY a.Division, a.member_key
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_high_friction_members(df: pd.DataFrame) -> pd.DataFrame:
    """Get members with high friction (denied transactions)."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    SELECT 
        member_key,
        Division,
        age_band,
        COUNT(*) as total_txns,
        SUM(denied_count) as denied_txns,
        ROUND(SUM(denied_amount), 2) as total_denied_amount,
        ROUND(SUM(denied_count) * 100.0 / COUNT(*), 1) as denial_rate
    FROM transactions
    WHERE member_key IS NOT NULL AND friction_flag = true
    GROUP BY member_key, Division, age_band
    HAVING SUM(denied_count) > 0
    ORDER BY denied_txns DESC, total_denied_amount DESC
    LIMIT 100
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def compute_spend_mix(df: pd.DataFrame, approved_only: bool = False) -> pd.DataFrame:
    """Compute spend mix by category (% of attempted or approved)."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    if approved_only:
        query = """
        SELECT 
            category,
            COUNT(*) as txn_count,
            ROUND(SUM(approved_amount), 2) as total_amount,
            ROUND(SUM(approved_amount) * 100.0 / NULLIF(SUM(SUM(approved_amount)) OVER (), 0), 1) as pct
        FROM transactions
        WHERE status_group = 'Approved'
        GROUP BY category
        ORDER BY total_amount DESC
        """
    else:
        query = """
        SELECT 
            category,
            COUNT(*) as txn_count,
            ROUND(SUM(attempted_amount), 2) as total_amount,
            ROUND(SUM(attempted_amount) * 100.0 / NULLIF(SUM(SUM(attempted_amount)) OVER (), 0), 1) as pct
        FROM transactions
        GROUP BY category
        ORDER BY total_amount DESC
        """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_top_merchants(df: pd.DataFrame, status: str = 'Approved', limit: int = 10) -> pd.DataFrame:
    """Get top merchants by count and amount for given status."""
    if df.empty or 'Provider Name' not in df.columns:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    amount_col = 'approved_amount' if status == 'Approved' else 'denied_amount'
    
    query = f"""
    SELECT 
        "Provider Name" as merchant,
        COUNT(*) as txn_count,
        ROUND(SUM({amount_col}), 2) as total_amount
    FROM transactions
    WHERE status_group = '{status}' AND "Provider Name" IS NOT NULL
    GROUP BY "Provider Name"
    ORDER BY total_amount DESC
    LIMIT {limit}
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_denial_reasons(df: pd.DataFrame) -> pd.DataFrame:
    """Get top denial reasons with counts."""
    if df.empty or 'Denied Reason' not in df.columns:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    SELECT 
        "Denied Reason" as reason,
        COUNT(*) as count,
        ROUND(SUM(denied_amount), 2) as total_amount
    FROM transactions
    WHERE status_group = 'Denied' AND "Denied Reason" IS NOT NULL
    GROUP BY "Denied Reason"
    ORDER BY count DESC
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_denial_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Get denial trend by month and top 3 reasons."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    WITH top_reasons AS (
        SELECT "Denied Reason" as reason
        FROM transactions
        WHERE status_group = 'Denied' AND "Denied Reason" IS NOT NULL
        GROUP BY "Denied Reason"
        ORDER BY COUNT(*) DESC
        LIMIT 3
    )
    SELECT 
        txn_month,
        "Denied Reason" as reason,
        COUNT(*) as count
    FROM transactions
    WHERE status_group = 'Denied' 
      AND "Denied Reason" IN (SELECT reason FROM top_reasons)
    GROUP BY txn_month, "Denied Reason"
    ORDER BY txn_month, count DESC
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def compute_member_behavior_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Compute avg attempted/approved/denied txns per member over time."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    WITH member_counts AS (
        SELECT 
            txn_month,
            member_key,
            COUNT(*) as total_txns,
            SUM(CASE WHEN status_group = 'Approved' THEN 1 ELSE 0 END) as approved_txns,
            SUM(CASE WHEN status_group = 'Denied' THEN 1 ELSE 0 END) as denied_txns
        FROM transactions
        WHERE member_key IS NOT NULL
        GROUP BY txn_month, member_key
    )
    SELECT 
        txn_month,
        ROUND(AVG(total_txns), 2) as avg_attempted,
        ROUND(AVG(approved_txns), 2) as avg_approved,
        ROUND(AVG(denied_txns), 2) as avg_denied
    FROM member_counts
    GROUP BY txn_month
    ORDER BY txn_month
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def compute_timing_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Compute % of transactions by timing bucket."""
    if df.empty or 'timing_bucket' not in df.columns:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    SELECT 
        timing_bucket,
        COUNT(*) as txn_count,
        ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) as pct
    FROM transactions
    WHERE timing_bucket IS NOT NULL
    GROUP BY timing_bucket
    ORDER BY 
        CASE timing_bucket 
            WHEN '1-5' THEN 1 
            WHEN '6-15' THEN 2 
            ELSE 3 
        END
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def compute_food_vs_otc_by_age(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Food vs OTC split by age band."""
    if df.empty:
        return pd.DataFrame()
    
    conn = get_duckdb_connection(df)
    
    query = """
    SELECT 
        age_band,
        category,
        COUNT(*) as txn_count,
        ROUND(SUM(approved_amount), 2) as total_amount
    FROM transactions
    WHERE category IN ('Food', 'OTC') AND age_band != 'Unknown'
    GROUP BY age_band, category
    ORDER BY age_band, category
    """
    
    result = conn.execute(query).fetchdf()
    conn.close()
    return result


def get_summary_metrics(df: pd.DataFrame) -> dict:
    """Get summary metrics for insights generation."""
    if df.empty:
        return {}
    
    conn = get_duckdb_connection(df)
    
    metrics = {}
    
    basic_query = """
    SELECT 
        COUNT(*) as total_txns,
        COUNT(DISTINCT member_key) as unique_members,
        ROUND(SUM(attempted_amount), 2) as total_attempted,
        ROUND(SUM(approved_amount), 2) as total_approved,
        ROUND(SUM(denied_amount), 2) as total_denied,
        ROUND(AVG(CASE WHEN status_group = 'Approved' THEN attempted_amount END), 2) as avg_approved_txn,
        ROUND(SUM(CASE WHEN status_group = 'Approved' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) as approval_rate,
        ROUND(SUM(CASE WHEN status_group = 'Denied' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) as denial_rate
    FROM transactions
    """
    
    basic = conn.execute(basic_query).fetchdf().iloc[0].to_dict()
    metrics.update(basic)
    
    zero_users_query = """
    WITH recent_months AS (
        SELECT DISTINCT txn_month
        FROM transactions
        ORDER BY txn_month DESC
        LIMIT 3
    ),
    active_members AS (
        SELECT DISTINCT member_key
        FROM transactions
        WHERE txn_month IN (SELECT txn_month FROM recent_months)
          AND status_group = 'Approved'
          AND approved_amount > 0
    ),
    all_members AS (
        SELECT DISTINCT member_key FROM transactions WHERE member_key IS NOT NULL
    )
    SELECT 
        COUNT(*) as zero_user_count,
        ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM all_members), 1) as zero_user_pct
    FROM all_members
    WHERE member_key NOT IN (SELECT member_key FROM active_members WHERE member_key IS NOT NULL)
    """
    
    zero_users = conn.execute(zero_users_query).fetchdf().iloc[0].to_dict()
    metrics.update(zero_users)
    
    top_category_query = """
    SELECT category, ROUND(SUM(approved_amount), 2) as amount
    FROM transactions
    WHERE status_group = 'Approved'
    GROUP BY category
    ORDER BY amount DESC
    LIMIT 1
    """
    
    top_cat = conn.execute(top_category_query).fetchdf()
    if not top_cat.empty:
        metrics['top_category'] = top_cat.iloc[0]['category']
        metrics['top_category_amount'] = top_cat.iloc[0]['amount']
    
    friction_query = """
    SELECT 
        COUNT(DISTINCT member_key) as friction_members,
        ROUND(COUNT(DISTINCT member_key) * 100.0 / 
            (SELECT COUNT(DISTINCT member_key) FROM transactions WHERE member_key IS NOT NULL), 1) as friction_pct
    FROM transactions
    WHERE friction_flag = true AND member_key IS NOT NULL
    """
    
    friction = conn.execute(friction_query).fetchdf().iloc[0].to_dict()
    metrics.update(friction)
    
    conn.close()
    return metrics
