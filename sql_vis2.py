"""
SQL Query Visualizer - Simple Count Visualization
===============================================
 
A simple Streamlit app for visualizing SQL query results that return a count as an integer.
Designed to work within Snowflake's Streamlit in Snowflake (SIS) environment.
"""
 
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import time
from datetime import datetime
from snowflake.snowpark.context import get_active_session

 
# Configure Streamlit page
st.set_page_config(
    page_title="SQL Count Visualizer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)
 
# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 15px 0 rgba(31, 38, 135, 0.37);
    }
    .metric-value {
        font-size: 3rem;
        font-weight: bold;
        margin: 0;
    }
    .metric-label {
        font-size: 1.2rem;
        margin-top: 0.5rem;
        opacity: 0.9;
    }
</style>
""", unsafe_allow_html=True)
 
class SQLCountVisualizer:
    """Simple SQL count visualizer for Snowflake SIS."""
    
    def __init__(self):
        """Initialize the visualizer."""
        self.session = get_active_session()
        
        # Initialize session state
        if 'query_result' not in st.session_state:
            st.session_state.query_result = None
        if 'query_history' not in st.session_state:
            st.session_state.query_history = []
    
    def execute_query(self, sql_query: str):
        """
        Execute SQL query and return the result.
        
        Args:
            sql_query: SQL query string that should return a single count
            
        Returns:
            Integer count result or None if error
        """
        try:
            # Execute the query using to_pandas() for proper SiS compatibility
            df = self.session.sql(sql_query).to_pandas()
            
            if df is not None and not df.empty:
                # Get the first column of the first row
                count_value = df.iloc[0, 0]
                
                # Store in session state
                st.session_state.query_result = {
                    'count': int(count_value),
                    'query': sql_query,
                    'timestamp': datetime.now(),
                    'success': True
                }
                
                # Add to history
                st.session_state.query_history.append({
                    'query': sql_query,
                    'result': int(count_value),
                    'timestamp': datetime.now()
                })
                
                return int(count_value)
            else:
                st.error("Query returned no results")
                return None
                
        except Exception as e:
            st.error(f"Error executing query: {str(e)}")
            st.session_state.query_result = {
                'error': str(e),
                'query': sql_query,
                'timestamp': datetime.now(),
                'success': False
            }
            return None
    
    def render_query_input(self):
        """Render the SQL query input section."""
        st.title("📊 SQL Count Visualizer")
        st.markdown("Execute SQL queries that return a count and visualize the results")
        
        # Query input
        st.subheader("🔍 Enter Your SQL Query")
        
        # Provide some example queries
        examples = {
            "Select an example...": "",
            "Count all transactions": "SELECT COUNT(*) FROM RAW_TRANSACTIONS",
            "Count fraud transactions": "SELECT COUNT(*) FROM RAW_TRANSACTIONS WHERE IS_FRAUD = TRUE",
            "Count recent transactions (last 24h)": """
SELECT COUNT(*)
FROM RAW_TRANSACTIONS
WHERE TRANSACTION_TIMESTAMP >= CURRENT_TIMESTAMP() - INTERVAL '1 DAY'
            """.strip(),
            "Count high-value transactions": "SELECT COUNT(*) FROM RAW_TRANSACTIONS WHERE TRANSACTION_AMOUNT > 1000",
            "Multi-bar: Transactions by merchant category": """
SELECT 
    MERCHANT_CATEGORY,
    COUNT(*) as total_transactions
FROM RAW_TRANSACTIONS 
GROUP BY MERCHANT_CATEGORY
ORDER BY total_transactions DESC
            """.strip(),
            "Multi-bar: Fraud vs Legitimate by category": """
SELECT 
    MERCHANT_CATEGORY,
    SUM(CASE WHEN IS_FRAUD THEN 1 ELSE 0 END) as fraud_count,
    SUM(CASE WHEN NOT IS_FRAUD THEN 1 ELSE 0 END) as legitimate_count
FROM RAW_TRANSACTIONS 
GROUP BY MERCHANT_CATEGORY
ORDER BY fraud_count DESC
            """.strip(),
            "Multi-bar: Daily transaction counts (last 7 days)": """
SELECT 
    DATE(TRANSACTION_TIMESTAMP) as transaction_date,
    COUNT(*) as daily_count
FROM RAW_TRANSACTIONS 
WHERE TRANSACTION_TIMESTAMP >= CURRENT_DATE() - INTERVAL '7 DAYS'
GROUP BY DATE(TRANSACTION_TIMESTAMP)
ORDER BY transaction_date
            """.strip()
        }
        
        # Example selector
        selected_example = st.selectbox("Choose an example query:", list(examples.keys()))
        
        # Query text area
        default_query = examples[selected_example] if selected_example != "Select an example..." else ""
        sql_query = st.text_area(
            "SQL Query (should return a single count):",
            value=default_query,
            height=150,
            help="Enter a SQL query that returns a single integer count",
            key="query_text"
        )
        
        # Execute button
        col1, col2 = st.columns([1, 4])
        with col1:
            execute_button = st.button("▶️ Execute Query", type="primary")
        
        with col2:
            if st.button("🗑️ Clear History"):
                st.session_state.query_history = []
                st.session_state.query_result = None
                st.success("History cleared!")

        
        
        # Execute query
        if execute_button and sql_query.strip():
            with st.spinner("Executing query..."):
                self.execute_query(sql_query.strip())
        
        # Auto-refresh controls
        st.markdown("---")
        st.subheader("🔄 Auto-Refresh Settings")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            auto_refresh = st.checkbox("🔄 Auto-refresh", value=False, key="auto_refresh")
        
        with col2:
            if auto_refresh:
                refresh_interval = st.selectbox(
                    "Refresh every:",
                    options=[5, 10, 30, 60, 120],
                    index=2,  # Default to 30 seconds
                    format_func=lambda x: f"{x} seconds",
                    key="refresh_interval"
                )
            else:
                refresh_interval = 30
        
        with col3:
            if st.button("🔄 Refresh Now", key="manual_refresh"):
                if st.session_state.query_result and st.session_state.query_result.get('success'):
                    # Re-execute the last successful query
                    last_query = st.session_state.query_result['query']
                    with st.spinner("Refreshing query..."):
                        self.execute_query(last_query)
                st.rerun()
    
    def render_result_visualization(self):
        """Render the query result visualization."""
        if st.session_state.query_result is None:
            st.info("👆 Enter and execute a SQL query above to see the visualization")
            return
        
        result = st.session_state.query_result
        
        if not result.get('success', False):
            st.error(f"Query failed: {result.get('error', 'Unknown error')}")
            return
        
        count_value = result['count']
        query = result['query']
        timestamp = result['timestamp']
        
        st.subheader("📈 Query Result")
        
        # Large metric display
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{count_value:,}</div>
            <div class="metric-label">Query Result</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Query info
        st.markdown("---")
        with st.expander("📝 Query Details", expanded=True):
            st.code(query, language='sql')
            st.caption(f"Executed at: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Visualizations
        st.subheader("📊 Visualizations")
        
        # Create different visualization types
        col1, col2 = st.columns(2)
        
        with col1:
            # Gauge chart
            fig_gauge = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = count_value,
                title = {'text': "Count Value"},
                gauge = {
                    'axis': {'range': [None, max(count_value * 1.2, 100)]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, count_value * 0.5], 'color': "lightgray"},
                        {'range': [count_value * 0.5, count_value], 'color': "gray"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': count_value
                    }
                }
            ))
            fig_gauge.update_layout(height=300, title="Gauge View")
            st.plotly_chart(fig_gauge, use_container_width=True)
        
        with col2:
            # Bar chart (single bar)
            fig_bar = go.Figure(data=[
                go.Bar(x=['Result'], y=[count_value], marker_color='steelblue')
            ])
            fig_bar.update_layout(
                title="Bar Chart View",
                yaxis_title="Count",
                height=300,
                showlegend=False
            )
            st.plotly_chart(fig_bar, use_container_width=True)
            
    def render_query_history(self):
        """Render query history."""
        if not st.session_state.query_history:
            return
        
        st.subheader("📚 Query History")
        
        # Convert history to DataFrame for display
        history_data = []
        for item in reversed(st.session_state.query_history[-10:]):  # Show last 10
            history_data.append({
                'Timestamp': item['timestamp'].strftime('%H:%M:%S'),
                'Result': f"{item['result']:,}",
                'Query': item['query'][:50] + "..." if len(item['query']) > 50 else item['query']
            })
        
        if history_data:
            df = pd.DataFrame(history_data)
            st.dataframe(df, use_container_width=True)
            
            # Show query output/results
            self.render_query_output()
    
    def render_query_output(self):
        """Render the actual output/results of the selected query."""
        if not st.session_state.query_result or not st.session_state.query_result.get('success'):
            st.info("Execute a query above to see the detailed output")
            return
        
        st.subheader("📋 Query Output")
        
        # Get the current query from session state
        current_query = st.session_state.query_result['query']
        
        try:
            # Execute the query again to get full results (not just count)
            df = self.session.sql(current_query).to_pandas()
            
            if df is not None and not df.empty:
                # Show basic info about the result
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Rows Returned", len(df))
                with col2:
                    st.metric("Columns", len(df.columns))
                with col3:
                    if len(df.columns) == 1 and df.dtypes.iloc[0] in ['int64', 'float64']:
                        # If single numeric column, show sum/total
                        total_value = df.iloc[:, 0].sum()
                        st.metric("Total/Sum", f"{total_value:,.0f}")
                    else:
                        st.metric("Data Type", str(df.dtypes.iloc[0]))
                
                # Display the actual data
                st.markdown("**Raw Query Results:**")
                
                # Format numeric columns nicely
                display_df = df.copy()
                for col in display_df.columns:
                    if display_df[col].dtype in ['int64', 'float64']:
                        # Format numbers with commas
                        display_df[col] = display_df[col].apply(lambda x: f"{x:,.0f}" if pd.notnull(x) else "")
                
                # Show the dataframe
                st.dataframe(display_df, use_container_width=True)
                
                # If it's a single value (like COUNT), highlight it
                if len(df) == 1 and len(df.columns) == 1:
                    value = df.iloc[0, 0]
                    st.success(f"🎯 **Query Result: {value:,}**")
                
                # If it's multi-column data, create bar charts
                elif len(df.columns) >= 2 and len(df) > 1:
                    self.render_multi_bar_chart(df)
                
                # Show column info
                if len(df.columns) > 1:
                    with st.expander("📊 Column Information"):
                        col_info = []
                        for col in df.columns:
                            col_info.append({
                                'Column': col,
                                'Type': str(df[col].dtype),
                                'Non-null Count': df[col].count(),
                                'Null Count': df[col].isnull().sum()
                            })
                        st.dataframe(pd.DataFrame(col_info), use_container_width=True)
                
            else:
                st.warning("Query executed successfully but returned no data")
                
        except Exception as e:
            st.error(f"Error retrieving query output: {str(e)}")
    
    def render_multi_bar_chart(self, df):
        """Render multi-bar chart for queries with multiple columns."""
        st.subheader("📊 Multi-Bar Chart Visualization")
        
        # Identify the category column (first column, usually text)
        category_col = df.columns[0]
        numeric_cols = [col for col in df.columns[1:] if df[col].dtype in ['int64', 'float64']]
        
        if not numeric_cols:
            st.warning("No numeric columns found for bar chart visualization")
            return
        
        # Create tabs for different chart types
        tab1, tab2, tab3 = st.tabs(["📊 Grouped Bar Chart", "📈 Stacked Bar Chart", "🔄 Individual Charts"])
        
        with tab1:
            # Grouped bar chart
            fig_grouped = go.Figure()
            
            for col in numeric_cols:
                fig_grouped.add_trace(go.Bar(
                    name=col,
                    x=df[category_col],
                    y=df[col],
                    text=df[col],
                    textposition='auto',
                ))
            
            fig_grouped.update_layout(
                title=f"Grouped Bar Chart: {', '.join(numeric_cols)} by {category_col}",
                xaxis_title=category_col,
                yaxis_title="Count/Value",
                barmode='group',
                height=500,
                showlegend=True
            )
            
            # Rotate x-axis labels if many categories
            if len(df) > 6:
                fig_grouped.update_xaxes(tickangle=45)
            
            st.plotly_chart(fig_grouped, use_container_width=True)
        
        with tab2:
            # Stacked bar chart
            fig_stacked = go.Figure()
            
            for col in numeric_cols:
                fig_stacked.add_trace(go.Bar(
                    name=col,
                    x=df[category_col],
                    y=df[col],
                    text=df[col],
                    textposition='auto',
                ))
            
            fig_stacked.update_layout(
                title=f"Stacked Bar Chart: {', '.join(numeric_cols)} by {category_col}",
                xaxis_title=category_col,
                yaxis_title="Count/Value",
                barmode='stack',
                height=500,
                showlegend=True
            )
            
            if len(df) > 6:
                fig_stacked.update_xaxes(tickangle=45)
            
            st.plotly_chart(fig_stacked, use_container_width=True)
        
        with tab3:
            # Individual charts for each numeric column
            for i, col in enumerate(numeric_cols):
                fig_individual = px.bar(
                    df,
                    x=category_col,
                    y=col,
                    title=f"{col} by {category_col}",
                    color=col,
                    color_continuous_scale='Blues'
                )
                
                fig_individual.update_layout(
                    height=400,
                    showlegend=False
                )
                
                if len(df) > 6:
                    fig_individual.update_xaxes(tickangle=45)
                
                st.plotly_chart(fig_individual, use_container_width=True)
                
                # Add some spacing between charts
                if i < len(numeric_cols) - 1:
                    st.markdown("---")
        
        # Summary statistics
        st.subheader("📈 Summary Statistics")
        summary_cols = st.columns(len(numeric_cols))
        
        for i, col in enumerate(numeric_cols):
            with summary_cols[i]:
                st.metric(
                    label=f"Total {col}",
                    value=f"{df[col].sum():,}",
                    delta=f"Avg: {df[col].mean():.1f}"
                )
    
    def render_sidebar(self):
        """Render sidebar with information and controls."""
        st.sidebar.title("📊 SQL Visualizer")
        
        # Connection info
        st.sidebar.subheader("🔗 Connection")
        st.sidebar.success("✅ Connected to Snowflake")
        
        # Tips
        st.sidebar.subheader("💡 Tips")
        st.sidebar.info("""
        **Query Requirements:**
        - Must return a single integer count
        - Use COUNT(*), COUNT(column), or SUM() functions
        - Avoid complex result sets
        
        **Examples:**
        - `SELECT COUNT(*) FROM table_name`
        - `SELECT SUM(amount) FROM sales`
        - `SELECT COUNT(DISTINCT user_id) FROM events`
        """)
        
        # Current result summary
        if st.session_state.query_result and st.session_state.query_result.get('success'):
            st.sidebar.subheader("📈 Current Result")
            count = st.session_state.query_result['count']
            st.sidebar.metric("Count", f"{count:,}")
        
        # History summary
        if st.session_state.query_history:
            st.sidebar.subheader("📚 Session Stats")
            st.sidebar.metric("Queries Executed", len(st.session_state.query_history))
            
            if len(st.session_state.query_history) > 1:
                latest = st.session_state.query_history[-1]['result']
                previous = st.session_state.query_history[-2]['result']
                delta = latest - previous
                st.sidebar.metric("Latest vs Previous", latest, delta)
    
    def run(self):
        """Run the main application."""
        self.render_sidebar()
        self.render_query_input()
        self.render_result_visualization()
        self.render_query_history()
        
        # Auto-refresh logic
        if st.session_state.get('auto_refresh', False):
            refresh_interval = st.session_state.get('refresh_interval', 30)
            
            # Only auto-refresh if we have a query in the text area
            current_query = st.session_state.get('query_text', '').strip()
            if current_query:
                # Show countdown
                placeholder = st.empty()
                
                for i in range(refresh_interval, 0, -1):
                    placeholder.info(f"🔄 Auto-refreshing in {i} seconds... (uncheck Auto-refresh to stop)")
                    time.sleep(1)
                    
                    # Check if auto-refresh was disabled during countdown
                    if not st.session_state.get('auto_refresh', False):
                        placeholder.empty()
                        return
                
                placeholder.empty()
                
                # Simulate clicking the execute button by running the current query
                with st.spinner("Auto-executing query..."):
                    self.execute_query(current_query)
                
                st.rerun()
 
 
# Main application
if __name__ == "__main__":
    visualizer = SQLCountVisualizer()
    visualizer.run()

