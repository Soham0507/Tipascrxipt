"""
Data ingestion module for healthcare analytics portal.
Handles Excel file parsing with automatic header detection.
"""

import pandas as pd
import hashlib
from datetime import datetime
from typing import Tuple, Optional


def find_header_row(df_raw: pd.DataFrame) -> int:
    """
    Find the header row by searching for a row containing 
    'Transaction Date' and 'Transaction Status'.
    """
    for idx, row in df_raw.iterrows():
        row_values = [str(v).strip().lower() for v in row.values]
        if 'transaction date' in row_values and 'transaction status' in row_values:
            return idx
    return 0


def hash_ssn(ssn: str) -> str:
    """Hash SSN for privacy - never display full SSN."""
    if pd.isna(ssn) or str(ssn).strip() == '':
        return None
    ssn_str = str(ssn).strip()
    return 'HASH_' + hashlib.sha256(ssn_str.encode()).hexdigest()[:12]


def parse_excel(uploaded_file) -> Tuple[pd.DataFrame, dict]:
    """
    Parse uploaded Excel file with automatic header detection.
    Returns cleaned DataFrame and parsing metadata.
    """
    metadata = {
        'original_rows': 0,
        'header_row_detected': 0,
        'columns_found': [],
        'parsing_errors': []
    }
    
    try:
        df_raw = pd.read_excel(uploaded_file, header=None)
        metadata['original_rows'] = len(df_raw)
        
        header_row = find_header_row(df_raw)
        metadata['header_row_detected'] = header_row
        
        # Rewind the file pointer before second read
        uploaded_file.seek(0)
        df = pd.read_excel(uploaded_file, header=header_row)
        df.columns = df.columns.str.strip()
        metadata['columns_found'] = list(df.columns)
        
        df = df.dropna(how='all')
        
        return df, metadata
        
    except Exception as e:
        metadata['parsing_errors'].append(str(e))
        return pd.DataFrame(), metadata


def clean_and_transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean data and create derived fields required for analytics.
    """
    if df.empty:
        return df
    
    df = df.copy()
    
    if 'Transaction Date' in df.columns:
        df['Transaction Date'] = pd.to_datetime(df['Transaction Date'], errors='coerce')
        df['txn_month'] = df['Transaction Date'].dt.strftime('%Y-%m')
        df['day_of_month'] = df['Transaction Date'].dt.day
        
        df['timing_bucket'] = df['day_of_month'].apply(
            lambda d: '1-5' if pd.notna(d) and d <= 5 
            else ('6-15' if pd.notna(d) and d <= 15 else '16-end')
        )
    
    if 'Employee ID' in df.columns:
        df['member_key'] = df['Employee ID'].astype(str)
        df.loc[df['member_key'].isin(['', 'nan', 'None']), 'member_key'] = None
    else:
        df['member_key'] = None
    
    if 'SSN' in df.columns:
        mask = df['member_key'].isna()
        df.loc[mask, 'member_key'] = df.loc[mask, 'SSN'].apply(hash_ssn)
        df['member_key_is_hashed'] = mask
    else:
        df['member_key_is_hashed'] = False
    
    if 'Birth Date' in df.columns:
        df['Birth Date'] = pd.to_datetime(df['Birth Date'], errors='coerce')
        today = datetime.now()
        df['age'] = df['Birth Date'].apply(
            lambda bd: (today - bd).days // 365 if pd.notna(bd) else None
        )
        df['age_band'] = df['age'].apply(
            lambda a: '65-75' if pd.notna(a) and 65 <= a <= 75
            else ('76-85' if pd.notna(a) and 76 <= a <= 85
            else ('86+' if pd.notna(a) and a > 85 else 'Unknown'))
        )
    else:
        df['age'] = None
        df['age_band'] = 'Unknown'
    
    status_mapping = {
        'approved': 'Approved',
        'approve': 'Approved',
        'paid': 'Approved',
        'denied': 'Denied',
        'deny': 'Denied',
        'rejected': 'Denied',
        'pended': 'Pended',
        'pending': 'Pended',
        'hold': 'Pended',
    }
    
    if 'Transaction Status' in df.columns:
        df['status_group'] = df['Transaction Status'].astype(str).str.lower().str.strip().map(
            lambda s: status_mapping.get(s, 'Other')
        )
    else:
        df['status_group'] = 'Other'
    
    if 'Transaction Amount' in df.columns:
        df['attempted_amount'] = pd.to_numeric(df['Transaction Amount'], errors='coerce').fillna(0)
    else:
        df['attempted_amount'] = 0
    
    df['approved_amount'] = df.apply(
        lambda row: row['attempted_amount'] if row['status_group'] == 'Approved' else 0,
        axis=1
    )
    
    if 'Denied Amount' in df.columns:
        df['denied_amount'] = pd.to_numeric(df['Denied Amount'], errors='coerce').fillna(0)
    else:
        df['denied_amount'] = df.apply(
            lambda row: row['attempted_amount'] if row['status_group'] == 'Denied' else 0,
            axis=1
        )
    
    df['denied_count'] = (df['status_group'] == 'Denied').astype(int)
    
    df['category'] = 'Other/Unmapped'
    
    if 'Account Segment' in df.columns:
        df.loc[df['Account Segment'].astype(str).str.contains('5D', na=False), 'category'] = 'Food'
        df.loc[df['Account Segment'].astype(str).str.contains('5A', na=False), 'category'] = 'OTC'
        df.loc[df['Account Segment'].astype(str).str.contains('5I', na=False), 'category'] = 'Lifestyle'
    
    if 'MCC' in df.columns:
        df['MCC'] = pd.to_numeric(df['MCC'], errors='coerce')
        df.loc[df['MCC'] == 6513, 'category'] = 'Housing'
        df.loc[df['MCC'].isin([4900, 4911, 4922, 4931, 4941]), 'category'] = 'Utilities'
    
    return df


def compute_member_friction(df: pd.DataFrame) -> pd.DataFrame:
    """Add friction_flag for members with any denied transaction."""
    if df.empty or 'member_key' not in df.columns:
        return df
    
    df = df.copy()
    members_with_denials = df[df['status_group'] == 'Denied']['member_key'].unique()
    df['friction_flag'] = df['member_key'].isin(members_with_denials)
    
    return df


def get_data_quality_metrics(df: pd.DataFrame) -> dict:
    """Calculate data quality metrics for the Data Quality panel."""
    if df.empty:
        return {
            'missing_member_key_pct': 100.0,
            'missing_division_pct': 100.0,
            'missing_status_pct': 100.0,
            'missing_amount_pct': 100.0,
            'unmapped_category_pct': 100.0,
            'total_rows': 0
        }
    
    total = len(df)
    
    missing_member_key = df['member_key'].isna().sum() if 'member_key' in df.columns else total
    missing_division = df['Division'].isna().sum() if 'Division' in df.columns else total
    missing_status = df['status_group'].isna().sum() if 'status_group' in df.columns else total
    missing_amount = df['attempted_amount'].isna().sum() if 'attempted_amount' in df.columns else total
    unmapped = (df['category'] == 'Other/Unmapped').sum() if 'category' in df.columns else total
    
    return {
        'missing_member_key_pct': round(missing_member_key / total * 100, 1),
        'missing_division_pct': round(missing_division / total * 100, 1),
        'missing_status_pct': round(missing_status / total * 100, 1),
        'missing_amount_pct': round(missing_amount / total * 100, 1),
        'unmapped_category_pct': round(unmapped / total * 100, 1),
        'total_rows': total
    }


def prepare_clean_export(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepare a cleaned version of the data for export.
    Removes sensitive columns (SSN, bank accounts).
    """
    if df.empty:
        return df
    
    export_df = df.copy()
    
    sensitive_cols = ['SSN', 'Bank Account', 'Account Number', 'Routing Number']
    for col in sensitive_cols:
        if col in export_df.columns:
            export_df = export_df.drop(columns=[col])
    
    if 'Provider Address' in export_df.columns:
        export_df['Provider Address'] = '[HIDDEN]'
    
    return export_df
