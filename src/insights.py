"""
Insights generation module for healthcare analytics portal.
Rule-based insights always generated; LLM narrative only if OPENAI_API_KEY present.
"""

import os
from typing import List, Optional


def generate_rule_based_insights(metrics: dict) -> List[str]:
    """
    Generate rule-based bullet insights from computed metrics.
    All numbers come from computed metrics - no invented stats.
    """
    insights = []
    
    if not metrics:
        return ["No data available to generate insights."]
    
    total_txns = metrics.get('total_txns', 0)
    if total_txns > 0:
        insights.append(f"Total transactions analyzed: {total_txns:,} (computed)")
    
    unique_members = metrics.get('unique_members', 0)
    if unique_members > 0:
        insights.append(f"Unique members in dataset: {unique_members:,} (computed)")
    
    total_approved = metrics.get('total_approved', 0)
    total_attempted = metrics.get('total_attempted', 0)
    if total_attempted > 0:
        approval_amount_rate = (total_approved / total_attempted) * 100
        insights.append(f"Total approved spend: ${total_approved:,.2f} of ${total_attempted:,.2f} attempted ({approval_amount_rate:.1f}%) (computed)")
    
    approval_rate = metrics.get('approval_rate', 0)
    denial_rate = metrics.get('denial_rate', 0)
    
    if approval_rate >= 90:
        insights.append(f"Strong approval rate of {approval_rate:.1f}% indicates healthy transaction processing (computed)")
    elif approval_rate >= 70:
        insights.append(f"Moderate approval rate of {approval_rate:.1f}% - consider reviewing denial patterns (computed)")
    elif approval_rate > 0:
        insights.append(f"Low approval rate of {approval_rate:.1f}% - significant opportunity to reduce denials (computed)")
    
    if denial_rate > 20:
        insights.append(f"High denial rate of {denial_rate:.1f}% warrants investigation into top denial reasons (computed)")
    
    zero_user_pct = metrics.get('zero_user_pct', 0)
    zero_user_count = metrics.get('zero_user_count', 0)
    if zero_user_pct > 0:
        if zero_user_pct > 30:
            insights.append(f"Critical: {zero_user_count:,} members ({zero_user_pct:.1f}%) have zero approved spend in last 3 months - engagement intervention needed (computed)")
        elif zero_user_pct > 15:
            insights.append(f"Warning: {zero_user_count:,} members ({zero_user_pct:.1f}%) are zero-users in last 3 months (computed)")
        else:
            insights.append(f"{zero_user_count:,} members ({zero_user_pct:.1f}%) have zero approved spend in last 3 months (computed)")
    
    friction_pct = metrics.get('friction_pct', 0)
    friction_members = metrics.get('friction_members', 0)
    if friction_pct > 0:
        if friction_pct > 25:
            insights.append(f"High friction: {friction_members:,} members ({friction_pct:.1f}%) experienced denials - member education may help (computed)")
        else:
            insights.append(f"{friction_members:,} members ({friction_pct:.1f}%) experienced at least one denial (computed)")
    
    top_category = metrics.get('top_category')
    top_category_amount = metrics.get('top_category_amount', 0)
    if top_category:
        insights.append(f"Top spending category: {top_category} with ${top_category_amount:,.2f} in approved transactions (computed)")
    
    avg_approved_txn = metrics.get('avg_approved_txn', 0)
    if avg_approved_txn and avg_approved_txn > 0:
        insights.append(f"Average approved transaction size: ${avg_approved_txn:.2f} (computed)")
    
    return insights


def generate_llm_narrative(metrics: dict) -> Optional[str]:
    """
    Generate executive narrative using OpenAI via Replit AI Integrations.
    IMPORTANT: Only uses numbers from computed metrics - no invented stats.
    """
    api_key = os.environ.get('AI_INTEGRATIONS_OPENAI_API_KEY')
    base_url = os.environ.get('AI_INTEGRATIONS_OPENAI_BASE_URL')
    
    if not api_key or not base_url:
        return None
    
    if not metrics:
        return None
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key, base_url=base_url)
        
        metrics_summary = f"""
        Computed Healthcare Analytics Metrics:
        - Total transactions: {metrics.get('total_txns', 0):,}
        - Unique members: {metrics.get('unique_members', 0):,}
        - Total attempted spend: ${metrics.get('total_attempted', 0):,.2f}
        - Total approved spend: ${metrics.get('total_approved', 0):,.2f}
        - Total denied amount: ${metrics.get('total_denied', 0):,.2f}
        - Approval rate: {metrics.get('approval_rate', 0):.1f}%
        - Denial rate: {metrics.get('denial_rate', 0):.1f}%
        - Zero-user count (last 3 months): {metrics.get('zero_user_count', 0):,}
        - Zero-user percentage: {metrics.get('zero_user_pct', 0):.1f}%
        - Members with friction (denials): {metrics.get('friction_members', 0):,}
        - Friction percentage: {metrics.get('friction_pct', 0):.1f}%
        - Top spending category: {metrics.get('top_category', 'N/A')}
        - Top category amount: ${metrics.get('top_category_amount', 0):,.2f}
        - Average approved transaction: ${metrics.get('avg_approved_txn', 0):.2f}
        """
        
        prompt = f"""You are a healthcare benefits analyst writing an executive summary.
        
Based ONLY on the following computed metrics (do not invent any numbers), write a 2-3 paragraph executive summary:

{metrics_summary}

Requirements:
1. Use ONLY the numbers provided above - do not invent or estimate any statistics
2. Include "(computed)" citation next to each key number you mention
3. Highlight key findings and actionable recommendations
4. Keep the tone professional and concise
5. Focus on member engagement, compliance, and opportunities for improvement

Write the executive summary:"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a healthcare benefits analyst. Only use the exact numbers provided. Never invent statistics."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.3
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        return f"Error generating LLM narrative: {str(e)}"


def get_category_mapping_display() -> dict:
    """Return the category mapping for UI display."""
    return {
        'Food': 'Account Segment contains "5D"',
        'OTC': 'Account Segment contains "5A"',
        'Lifestyle': 'Account Segment contains "5I"',
        'Housing': 'MCC == 6513',
        'Utilities': 'MCC in {4900, 4911, 4922, 4931, 4941}',
        'Other/Unmapped': 'All other transactions'
    }


def get_status_mapping_display() -> dict:
    """Return the status group mapping for UI display."""
    return {
        'Approved': ['approved', 'approve', 'paid'],
        'Denied': ['denied', 'deny', 'rejected'],
        'Pended': ['pended', 'pending', 'hold'],
        'Other': 'All other statuses'
    }
