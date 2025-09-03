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
            # Execute the query
            result = self.session.sql(sql_query).collect()
            
            if result and len(result) > 0:
                # Get the first column of the first row
                count_value = result[0][0]
                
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
    
    def execute_bar_chart_query(self, sql_query: str):
        """
        Execute SQL query for bar chart and return the result.
        
        *** BAR CHART QUERY EXECUTION METHOD ***
        
        Args:
            sql_query: SQL query string that should return 2 columns (category, count)
            
        This method:
        1. Executes your SQL query
        2. Validates it returns 2 columns
        3. Stores results for visualization
        4. Handles errors gracefully
        """
        try:
            # Execute the query and convert to pandas DataFrame
            df = self.session.sql(sql_query).to_pandas()
            
            if df is not None and not df.empty:
                # Validate we have exactly 2 columns
                if len(df.columns) != 2:
                    st.error(f"Bar chart query must return exactly 2 columns, got {len(df.columns)}")
                    return None
                
                # Rename columns for consistency
                df.columns = ['category', 'value']
                
                # Store in session state
                st.session_state.bar_chart_result = {
                    'data': df,
                    'query': sql_query,
                    'timestamp': datetime.now(),
                    'success': True
                }
                
                st.success(f"✅ Bar chart query executed successfully! Found {len(df)} categories.")
                return df
                
            else:
                st.error("Query returned no results")
                return None
                
        except Exception as e:
            st.error(f"Error executing bar chart query: {str(e)}")
            st.session_state.bar_chart_result = {
                'error': str(e),
                'query': sql_query,
                'timestamp': datetime.now(),
                'success': False
            }
            return None
    
    def render_bar_chart_visualization(self):
        """
        Render the bar chart visualization.
        
        *** BAR CHART VISUALIZATION RENDERING METHOD ***
        
        This method:
        1. Gets the bar chart data from session state
        2. Creates an interactive Plotly bar chart
        3. Shows data table
        4. Provides summary statistics
        """
        if 'bar_chart_result' not in st.session_state or not st.session_state.bar_chart_result:
            return
        
        result = st.session_state.bar_chart_result
        
        if not result.get('success', False):
            st.error(f"Bar chart query failed: {result.get('error', 'Unknown error')}")
            return
        
        df = result['data']
        query = result['query']
        timestamp = result['timestamp']
        
        st.subheader("📊 Bar Chart Results")
        
        # *** MAIN BAR CHART VISUALIZATION ***
        fig = px.bar(
            df, 
            x='category', 
            y='value',
            title="Query Results - Bar Chart",
            labels={'category': 'Category', 'value': 'Count/Value'},
            color='value',
            color_continuous_scale='Blues'
        )
        
        # Customize the chart
        fig.update_layout(
            height=500,
            xaxis_title="Categories",
            yaxis_title="Count/Value",
            showlegend=False,
            xaxis={'categoryorder': 'total descending'}  # Sort bars by value
        )
        
        # Rotate x-axis labels if there are many categories
        if len(df) > 6:
            fig.update_xaxes(tickangle=45)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # *** DATA SUMMARY SECTION ***
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Categories", len(df))
        
        with col2:
            st.metric("Total Count", f"{df['value'].sum():,}")
        
        with col3:
            st.metric("Average per Category", f"{df['value'].mean():.1f}")
        
        # *** DATA TABLE SECTION ***
        st.subheader("📋 Data Table")
        
        # Format the data for display
        display_df = df.copy()
        display_df['value'] = display_df['value'].apply(lambda x: f"{x:,}")
        display_df.columns = ['Category', 'Count/Value']
        
        st.dataframe(display_df, use_container_width=True)
        
        # *** QUERY INFO SECTION ***
        with st.expander("📝 Query Details", expanded=False):
            st.code(query, language='sql')
            st.caption(f"Executed at: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def render_query_input(self):
        """Render the SQL query input section."""
        st.title("📊 SQL Count Visualizer")
        st.markdown("Execute SQL queries that return a count and visualize the results")
        
        # Create tabs for different query types
        tab1, tab2 = st.tabs(["📊 Single Count Query", "📈 Bar Chart Query"])
        
        with tab1:
            self.render_count_query_section()
        
        with tab2:
            self.render_bar_chart_query_section()
    
    def render_count_query_section(self):
        """Render the single count query input section."""
        st.subheader("🔍 Enter Your SQL Count Query")
        st.markdown("*Query should return a single integer count*")
        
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
            "Count high-value transactions": "SELECT COUNT(*) FROM RAW_TRANSACTIONS WHERE TRANSACTION_AMOUNT > 1000"
        }
        
        # Example selector
        selected_example = st.selectbox("Choose an example query:", list(examples.keys()), key="count_examples")
        
        # Query text area
        default_query = examples[selected_example] if selected_example != "Select an example..." else ""
        sql_query = st.text_area(
            "SQL Query (should return a single count):",
            value=default_query,
            height=150,
            help="Enter a SQL query that returns a single integer count",
            key="count_query"
        )
        
        # Execute button
        col1, col2 = st.columns([1, 4])
        with col1:
            execute_button = st.button("▶️ Execute Count Query", type="primary", key="execute_count")
        
        with col2:
            if st.button("🗑️ Clear History", key="clear_count_history"):
                st.session_state.query_history = []
                st.session_state.query_result = None
                st.success("History cleared!")
        
        # Execute query
        if execute_button and sql_query.strip():
            with st.spinner("Executing query..."):
                self.execute_query(sql_query.strip())
    
    def render_bar_chart_query_section(self):
        """
        Render the bar chart query input section.
        
        *** THIS IS WHERE YOU ADD YOUR BAR CHART QUERY CODE ***
        
        Instructions for adding your bar chart query:
        1. Replace the example queries below with your specific queries
        2. Your query should return 2 columns: category/label and count/value
        3. Example format: SELECT category_column, COUNT(*) FROM table GROUP BY category_column
        4. The first column will be used as x-axis labels
        5. The second column will be used as y-axis values
        """
        st.subheader("📈 Enter Your Bar Chart SQL Query")
        st.markdown("*Query should return 2 columns: category/label and count/value*")
        
        # *** ADD YOUR BAR CHART QUERY EXAMPLES HERE ***
        # Replace these examples with your specific queries
        bar_chart_examples = {
            "Select an example...": "",
            "Transactions by merchant category": """
SELECT MERCHANT_CATEGORY, COUNT(*) as transaction_count
FROM RAW_TRANSACTIONS 
GROUP BY MERCHANT_CATEGORY
ORDER BY transaction_count DESC
            """.strip(),
            "Fraud vs Legitimate counts": """
SELECT 
    CASE WHEN IS_FRAUD THEN 'Fraud' ELSE 'Legitimate' END as transaction_type,
    COUNT(*) as count
FROM RAW_TRANSACTIONS 
GROUP BY IS_FRAUD
            """.strip(),
            "Daily transaction volume": """
SELECT 
    DATE(TRANSACTION_TIMESTAMP) as transaction_date,
    COUNT(*) as daily_count
FROM RAW_TRANSACTIONS 
WHERE TRANSACTION_TIMESTAMP >= CURRENT_DATE() - INTERVAL '7 DAYS'
GROUP BY DATE(TRANSACTION_TIMESTAMP)
ORDER BY transaction_date
            """.strip(),
            # *** ADD MORE EXAMPLES HERE ***
            # "Your custom query name": "SELECT category, COUNT(*) FROM your_table GROUP BY category"
        }
        
        # Example selector for bar chart
        selected_bar_example = st.selectbox(
            "Choose a bar chart example query:", 
            list(bar_chart_examples.keys()), 
            key="bar_examples"
        )
        
        # *** MODIFY THE QUERY TEXT AREA BELOW IF NEEDED ***
        default_bar_query = bar_chart_examples[selected_bar_example] if selected_bar_example != "Select an example..." else ""
        bar_sql_query = st.text_area(
            "SQL Query (should return category and count columns):",
            value=default_bar_query,
            height=200,
            help="Enter a SQL query that returns 2 columns: first column for categories/labels, second column for counts/values",
            key="bar_query"
        )
        
        # *** QUERY EXECUTION SECTION - MODIFY IF NEEDED ***
        col1, col2 = st.columns([1, 4])
        with col1:
            execute_bar_button = st.button("▶️ Execute Bar Chart Query", type="primary", key="execute_bar")
        
        with col2:
            if st.button("🗑️ Clear Bar Chart Data", key="clear_bar_history"):
                if 'bar_chart_result' in st.session_state:
                    st.session_state.bar_chart_result = None
                st.success("Bar chart data cleared!")
        
        # Execute bar chart query
        if execute_bar_button and bar_sql_query.strip():
            with st.spinner("Executing bar chart query..."):
                self.execute_bar_chart_query(bar_sql_query.strip())
        
        # *** DISPLAY BAR CHART RESULTS ***
        if 'bar_chart_result' in st.session_state and st.session_state.bar_chart_result:
            self.render_bar_chart_visualization()
    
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
            
            # History trend chart
            if len(st.session_state.query_history) > 1:
                fig_trend = go.Figure()
                
                timestamps = [item['timestamp'] for item in st.session_state.query_history]
                results = [item['result'] for item in st.session_state.query_history]
                
                fig_trend.add_trace(go.Scatter(
                    x=timestamps,
                    y=results,
                    mode='lines+markers',
                    name='Query Results',
                    line=dict(color='steelblue', width=3),
                    marker=dict(size=8)
                ))
                
                fig_trend.update_layout(
                    title="Query Results Over Time",
                    xaxis_title="Time",
                    yaxis_title="Count",
                    height=300
                )
                
                st.plotly_chart(fig_trend, use_container_width=True)
    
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


# Main application
if __name__ == "__main__":
    visualizer = SQLCountVisualizer()
    visualizer.run()
