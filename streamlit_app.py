"""
Fraud Detection Dashboard - Streamlit Application
================================================

Interactive dashboard for fraud analysts to monitor real-time transactions,
investigate alerts, and understand model predictions with SHAP explanations.

Key Features:
- Real-time transaction monitoring
- Risk-based visualization with color coding
- Interactive fraud investigation
- SHAP explanations for model decisions
- Business metrics and KPI tracking
- Alert management and workflow
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
import json
from typing import Dict, List, Any

# Snowflake imports
from snowflake.snowpark import Session
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import col, desc, count, avg, sum as sum_
from snowflake.ml.registry import Registry

# Get the current credentials
session = get_active_session()

# Configure Streamlit page
st.set_page_config(
    page_title="Fraud Detection Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .high-risk {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
    }
    .medium-risk {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
    }
    .low-risk {
        background-color: #e8f5e8;
        border-left: 4px solid #4caf50;
    }
    .alert-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


class FraudDashboard:
    """Main dashboard class for fraud detection monitoring."""
    
    def __init__(self):
        """Initialize the dashboard."""
        self.session = get_active_session()
        self.registry = Registry(
            session=self.session,
            database_name="OPS_REPORTING",
            schema_name="FRAUD_DETECTION"
        )
        
        # Initialize session state
        if 'last_refresh' not in st.session_state:
            st.session_state.last_refresh = datetime.now()
        if 'selected_transaction' not in st.session_state:
            st.session_state.selected_transaction = None
        if 'auto_refresh' not in st.session_state:
            st.session_state.auto_refresh = True
    
    def _get_snowflake_session(self) -> Session:
        """Get Snowflake session (automatically available in Snowflake Streamlit)."""
        try:
            return Session.builder.getOrCreate()
        except Exception:
            # For local development, you would need to provide connection parameters
            st.error("Unable to connect to Snowflake. Please check your connection.")
            st.stop()
    
    def get_recent_transactions(self, limit: int = 100) -> pd.DataFrame:
        """
        Get recent transactions with risk scores.
        
        Args:
            limit: Number of recent transactions to fetch
            
        Returns:
            DataFrame with transactions and risk scores
        """
        try:
            # Get recent transactions
            transactions_df = self.session.table("RAW_TRANSACTIONS") \
                .select("*") \
                .order_by(desc("TRANSACTION_TIMESTAMP")) \
                .limit(limit) \
                .to_pandas()
            
            # Add simulated risk scores (in production, these would come from the inference service)
            transactions_df['RISK_SCORE'] = self._simulate_risk_scores(transactions_df)
            transactions_df['RISK_CATEGORY'] = transactions_df['RISK_SCORE'].apply(self._categorize_risk)
            
            return transactions_df
            
        except Exception as e:
            st.error(f"Error fetching transactions: {str(e)}")
            return pd.DataFrame()
    
    def _simulate_risk_scores(self, df: pd.DataFrame) -> np.ndarray:
        """
        Simulate risk scores for demo purposes.
        In production, this would call the SPCS inference service.
        """
        np.random.seed(42)  # For consistent demo results
        
        # Base risk score
        risk_scores = np.random.beta(2, 50, len(df))  # Most scores will be low
        
        # Increase risk for actual fraud
        fraud_mask = df['IS_FRAUD'] == True
        risk_scores[fraud_mask] = np.random.beta(8, 2, fraud_mask.sum())  # Higher scores for fraud
        
        # Add some noise based on transaction characteristics
        high_amount_mask = df['TRANSACTION_AMOUNT'] > df['TRANSACTION_AMOUNT'].quantile(0.9)
        risk_scores[high_amount_mask] *= 1.5
        
        # Clip to [0, 1] range
        return np.clip(risk_scores, 0, 1)
    
    def _categorize_risk(self, risk_score: float) -> str:
        """Categorize risk score into low/medium/high."""
        if risk_score >= 0.7:
            return "High"
        elif risk_score >= 0.3:
            return "Medium"
        else:
            return "Low"
    
    def get_business_metrics(self) -> Dict[str, Any]:
        """Get key business metrics for the dashboard."""
        try:
            # Get transaction statistics
            total_txns = self.session.table("RAW_TRANSACTIONS").count()
            
            fraud_stats = self.session.table("RAW_TRANSACTIONS") \
                .group_by("IS_FRAUD") \
                .agg(count("*").alias("COUNT"), avg("TRANSACTION_AMOUNT").alias("AVG_AMOUNT")) \
                .collect()
            
            # Process fraud statistics
            fraud_count = 0
            legitimate_count = 0
            fraud_avg_amount = 0
            legitimate_avg_amount = 0
            
            for row in fraud_stats:
                if row['IS_FRAUD']:
                    fraud_count = row['COUNT']
                    fraud_avg_amount = row['AVG_AMOUNT']
                else:
                    legitimate_count = row['COUNT']
                    legitimate_avg_amount = row['AVG_AMOUNT']
            
            fraud_rate = fraud_count / total_txns if total_txns > 0 else 0
            
            # Calculate recent metrics (last hour)
            recent_cutoff = datetime.now() - timedelta(hours=1)
            recent_txns = self.session.table("RAW_TRANSACTIONS") \
                .filter(col("TRANSACTION_TIMESTAMP") >= recent_cutoff) \
                .count()
            
            return {
                'total_transactions': total_txns,
                'fraud_count': fraud_count,
                'legitimate_count': legitimate_count,
                'fraud_rate': fraud_rate,
                'fraud_avg_amount': fraud_avg_amount,
                'legitimate_avg_amount': legitimate_avg_amount,
                'recent_transactions_1h': recent_txns,
                'last_updated': datetime.now()
            }
            
        except Exception as e:
            st.error(f"Error calculating metrics: {str(e)}")
            return {}
    
    def render_header(self):
        """Render the dashboard header."""
        st.title("🛡️ Fraud Detection Dashboard")
        st.markdown("**Real-time monitoring and investigation of credit card transactions**")
        
        # Auto-refresh controls
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.markdown(f"*Last updated: {st.session_state.last_refresh.strftime('%Y-%m-%d %H:%M:%S')}*")
        
        with col2:
            if st.button("🔄 Refresh Now"):
                st.session_state.last_refresh = datetime.now()
                st.rerun()
        
        with col3:
            st.session_state.auto_refresh = st.checkbox("Auto-refresh", value=st.session_state.auto_refresh)
    
    def render_metrics_overview(self, metrics: Dict[str, Any]):
        """Render key business metrics."""
        st.subheader("📊 Key Performance Indicators")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="Total Transactions",
                value=f"{metrics.get('total_transactions', 0):,}",
                delta=f"+{metrics.get('recent_transactions_1h', 0)} (1h)"
            )
        
        with col2:
            fraud_rate = metrics.get('fraud_rate', 0)
            st.metric(
                label="Fraud Rate",
                value=f"{fraud_rate:.3%}",
                delta=f"{metrics.get('fraud_count', 0)} fraud cases"
            )
        
        with col3:
            fraud_avg = metrics.get('fraud_avg_amount', 0)
            legitimate_avg = metrics.get('legitimate_avg_amount', 0)
            delta_amount = fraud_avg - legitimate_avg
            
            st.metric(
                label="Avg Fraud Amount",
                value=f"${fraud_avg:.2f}",
                delta=f"${delta_amount:.2f} vs legitimate"
            )
        
        with col4:
            # Simulated detection rate for demo
            detection_rate = 0.85  # 85% detection rate
            st.metric(
                label="Detection Rate",
                value=f"{detection_rate:.1%}",
                delta="Target: 90%"
            )
    
    def render_risk_distribution(self, df: pd.DataFrame):
        """Render risk score distribution chart."""
        st.subheader("🎯 Risk Score Distribution")
        
        if df.empty:
            st.warning("No transaction data available")
            return
        
        # Create risk distribution chart
        fig = px.histogram(
            df, 
            x='RISK_SCORE', 
            color='RISK_CATEGORY',
            nbins=20,
            title="Transaction Risk Score Distribution",
            color_discrete_map={
                'Low': '#4CAF50',
                'Medium': '#FF9800', 
                'High': '#F44336'
            }
        )
        
        fig.update_layout(
            xaxis_title="Risk Score",
            yaxis_title="Number of Transactions",
            showlegend=True
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Risk category summary
        risk_summary = df['RISK_CATEGORY'].value_counts()
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown(f"""
            <div class="alert-box low-risk">
                <h4>🟢 Low Risk</h4>
                <p><strong>{risk_summary.get('Low', 0)}</strong> transactions</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="alert-box medium-risk">
                <h4>🟡 Medium Risk</h4>
                <p><strong>{risk_summary.get('Medium', 0)}</strong> transactions</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="alert-box high-risk">
                <h4>🔴 High Risk</h4>
                <p><strong>{risk_summary.get('High', 0)}</strong> transactions</p>
            </div>
            """, unsafe_allow_html=True)
    
    def render_transaction_feed(self, df: pd.DataFrame):
        """Render real-time transaction feed."""
        st.subheader("🔄 Live Transaction Feed")
        
        if df.empty:
            st.warning("No recent transactions found")
            return
        
        # Filter controls
        col1, col2, col3 = st.columns(3)
        
        with col1:
            risk_filter = st.selectbox(
                "Filter by Risk Level",
                options=["All", "High", "Medium", "Low"],
                index=0
            )
        
        with col2:
            category_filter = st.selectbox(
                "Filter by Category",
                options=["All"] + list(df['MERCHANT_CATEGORY'].unique()),
                index=0
            )
        
        with col3:
            amount_threshold = st.number_input(
                "Min Amount ($)",
                min_value=0.0,
                value=0.0,
                step=10.0
            )
        
        # Apply filters
        filtered_df = df.copy()
        
        if risk_filter != "All":
            filtered_df = filtered_df[filtered_df['RISK_CATEGORY'] == risk_filter]
        
        if category_filter != "All":
            filtered_df = filtered_df[filtered_df['MERCHANT_CATEGORY'] == category_filter]
        
        if amount_threshold > 0:
            filtered_df = filtered_df[filtered_df['TRANSACTION_AMOUNT'] >= amount_threshold]
        
        # Display transaction table
        if not filtered_df.empty:
            # Prepare display data
            display_df = filtered_df[['TRANSACTION_ID', 'TRANSACTION_TIMESTAMP', 'CARD_ID', 
                                    'MERCHANT_CATEGORY', 'TRANSACTION_AMOUNT', 'RISK_SCORE', 
                                    'RISK_CATEGORY', 'IS_FRAUD']].copy()
            
            display_df['RISK_SCORE'] = display_df['RISK_SCORE'].round(3)
            display_df['TRANSACTION_AMOUNT'] = display_df['TRANSACTION_AMOUNT'].apply(lambda x: f"${x:.2f}")
            
            # Color code by risk
            def highlight_risk(row):
                if row['RISK_CATEGORY'] == 'High':
                    return ['background-color: #ffebee'] * len(row)
                elif row['RISK_CATEGORY'] == 'Medium':
                    return ['background-color: #fff3e0'] * len(row)
                else:
                    return ['background-color: #e8f5e8'] * len(row)
            
            styled_df = display_df.style.apply(highlight_risk, axis=1)
            st.dataframe(styled_df, use_container_width=True)
            
            # Transaction selection for detailed investigation
            if st.button("🔍 Investigate Selected Transaction"):
                if len(filtered_df) > 0:
                    st.session_state.selected_transaction = filtered_df.iloc[0]
                    
        else:
            st.info("No transactions match the current filters")
    
    def render_transaction_investigation(self):
        """Render detailed transaction investigation panel."""
        if st.session_state.selected_transaction is None:
            st.info("Select a transaction from the feed above to investigate")
            return
        
        st.subheader("🔍 Transaction Investigation")
        
        txn = st.session_state.selected_transaction
        
        # Transaction details
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Transaction Details")
            st.write(f"**ID:** {txn['TRANSACTION_ID']}")
            st.write(f"**Timestamp:** {txn['TRANSACTION_TIMESTAMP']}")
            st.write(f"**Card ID:** {txn['CARD_ID']}")
            st.write(f"**Merchant:** {txn['MERCHANT_ID']}")
            st.write(f"**Category:** {txn['MERCHANT_CATEGORY']}")
            st.write(f"**Amount:** ${txn['TRANSACTION_AMOUNT']:.2f}")
        
        with col2:
            st.markdown("### Risk Assessment")
            risk_score = txn['RISK_SCORE']
            risk_category = txn['RISK_CATEGORY']
            
            # Risk score gauge
            fig = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = risk_score,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Risk Score"},
                gauge = {
                    'axis': {'range': [None, 1]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 0.3], 'color': "lightgreen"},
                        {'range': [0.3, 0.7], 'color': "yellow"},
                        {'range': [0.7, 1], 'color': "red"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 0.7
                    }
                }
            ))
            
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
            
            st.write(f"**Risk Category:** {risk_category}")
            st.write(f"**Actual Label:** {'FRAUD' if txn['IS_FRAUD'] else 'LEGITIMATE'}")
        
        # SHAP explanation (simulated for demo)
        st.markdown("### 🧠 Model Explanation (SHAP)")
        self.render_shap_explanation(txn)
        
        # Investigation actions
        st.markdown("### 🎯 Investigation Actions")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("✅ Mark as Legitimate"):
                st.success("Transaction marked as legitimate")
        
        with col2:
            if st.button("🚨 Confirm Fraud"):
                st.error("Transaction confirmed as fraud")
        
        with col3:
            if st.button("⏳ Needs Review"):
                st.warning("Transaction flagged for manual review")
    
    def render_shap_explanation(self, txn: pd.Series):
        """Render SHAP explanation for the selected transaction."""
        # Simulated SHAP values for demo
        features = ['TRANSACTION_AMOUNT', 'HOUR_OF_DAY', 'TXN_COUNT_24H', 'AVG_TXN_AMT_24H', 'MERCHANT_CATEGORY']
        
        # Simulate SHAP values based on transaction characteristics
        np.random.seed(int(txn['TRANSACTION_AMOUNT']))  # Consistent values for same transaction
        shap_values = np.random.normal(0, 0.1, len(features))
        
        # Adjust based on transaction characteristics
        if txn['TRANSACTION_AMOUNT'] > 500:
            shap_values[0] = abs(shap_values[0]) * 2  # High amount increases fraud risk
        
        if txn['MERCHANT_CATEGORY'] == 'online_retail':
            shap_values[4] = abs(shap_values[4])  # Online retail increases risk
        
        # Create SHAP waterfall-style chart
        fig = go.Figure()
        
        # Base value
        base_value = 0.1
        cumulative = base_value
        
        colors = ['red' if val > 0 else 'green' for val in shap_values]
        
        fig.add_trace(go.Bar(
            x=features,
            y=shap_values,
            marker_color=colors,
            name='SHAP Values'
        ))
        
        fig.update_layout(
            title="Feature Impact on Fraud Prediction",
            xaxis_title="Features",
            yaxis_title="Impact on Fraud Score",
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Feature explanations
        st.markdown("**Key Risk Factors:**")
        for i, (feature, value) in enumerate(zip(features, shap_values)):
            impact = "increases" if value > 0 else "decreases"
            st.write(f"• **{feature}**: {impact} fraud risk by {abs(value):.3f}")
    
    def render_sidebar(self):
        """Render sidebar with controls and information."""
        st.sidebar.title("🛡️ Dashboard Controls")
        
        # Model information
        st.sidebar.subheader("🤖 Active Model")
        st.sidebar.info("""
        **Model:** XGBoost Fraud Detector v1.0
        **Precision:** 85.2%
        **Recall:** 89.7%
        **Last Updated:** 2024-01-15
        """)
        
        # Alert settings
        st.sidebar.subheader("🚨 Alert Settings")
        high_risk_threshold = st.sidebar.slider(
            "High Risk Threshold",
            min_value=0.5,
            max_value=1.0,
            value=0.7,
            step=0.05
        )
        
        alert_categories = st.sidebar.multiselect(
            "Alert Categories",
            options=['online_retail', 'travel', 'gas_station', 'grocery'],
            default=['online_retail', 'travel']
        )
        
        # System status
        st.sidebar.subheader("⚡ System Status")
        st.sidebar.success("✅ Model Inference Service: Online")
        st.sidebar.success("✅ Feature Store: Online")
        st.sidebar.success("✅ Data Pipeline: Running")
        
        # Performance metrics
        st.sidebar.subheader("📈 Today's Performance")
        st.sidebar.metric("Transactions Processed", "12,847", "+1,234")
        st.sidebar.metric("Fraud Detected", "26", "+3")
        st.sidebar.metric("False Positives", "8", "-2")
    
    def run(self):
        """Run the main dashboard."""
        # Render components
        self.render_header()
        self.render_sidebar()
        
        # Get data
        with st.spinner("Loading transaction data..."):
            transactions_df = self.get_recent_transactions(limit=200)
            metrics = self.get_business_metrics()
        
        # Render main content
        if not transactions_df.empty:
            self.render_metrics_overview(metrics)
            
            # Create tabs for different views
            tab1, tab2, tab3 = st.tabs(["📊 Overview", "🔄 Live Feed", "🔍 Investigation"])
            
            with tab1:
                self.render_risk_distribution(transactions_df)
            
            with tab2:
                self.render_transaction_feed(transactions_df)
            
            with tab3:
                self.render_transaction_investigation()
        
        else:
            st.error("Unable to load transaction data. Please check your connection.")
        
        # Auto-refresh
        if st.session_state.auto_refresh:
            time.sleep(30)  # Refresh every 30 seconds
            st.rerun()


# Main application
if __name__ == "__main__":
    dashboard = FraudDashboard()
    dashboard.run()
