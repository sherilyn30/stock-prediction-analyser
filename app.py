import streamlit as st
import time
import plotly.graph_objects as go
from data_model import get_stock_prediction
import os

# Page configuration for light mode & premium feel
st.set_page_config(
    page_title="Stock Oracle",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Custom CSS for light mode and premium styling
st.markdown("""
<style>
    /* Global Style and Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    .stApp {
        background-color: #f8fafc; /* Very light slate */
        color: #0f172a; /* Dark slate text */
    }

    h1, h2, h3 {
        color: #1e293b;
        font-weight: 800;
        letter-spacing: -0.5px;
    }
    
    /* Metrics Box */
    .metric-container {
        background-color: #ffffff;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -2px rgba(0, 0, 0, 0.05);
        margin-bottom: 20px;
        transition: transform 0.2s, box-shadow 0.2s;
        border: 1px solid #e2e8f0;
        height: 100%; /* Make them stretch to match sibling heights */
    }
    .metric-container:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1);
    }
    
    /* Verdict Badges */
    .verdict-bullish {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        padding: 5px 12px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
        font-size: 1.2rem;
    }
    .verdict-bearish {
        background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%);
        color: white;
        padding: 5px 12px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
        font-size: 1.2rem;
    }
    .verdict-neutral {
        background: linear-gradient(135deg, #64748b 0%, #475569 100%);
        color: white;
        padding: 5px 12px;
        border-radius: 20px;
        font-weight: 700;
        display: inline-block;
        font-size: 1.2rem;
    }
    
    /* Headers inside metrics */
    .metric-title {
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #64748b;
        margin-bottom: 8px;
        font-weight: 600;
    }
    
    .metric-value {
        font-size: 1.8rem;
        font-weight: 800;
        color: #0f172a;
    }

</style>
""", unsafe_allow_html=True)

st.title("📈 Stock Oracle")
st.markdown("Enter any stock ticker to get a ML-powered prediction of its next move, complete with technical analysis.")

# Input form
with st.form("prediction_form", clear_on_submit=False):
    col_input, col_btn = st.columns([4, 1])
    with col_input:
        ticker_input = st.text_input("Enter a Stock Ticker", value="", placeholder="e.g. AAPL, NVDA, TSLA", label_visibility="collapsed")
    with col_btn:
        submitted = st.form_submit_button("Predict", use_container_width=True)

if submitted:
    if ticker_input:
        ticker = ticker_input.strip().upper()
        with st.spinner(f"Analyzing {ticker} using Random Forest & Technical Indicators..."):
            try:
                # Simulate a little processing time for user experience
                time.sleep(0.5)
                data = get_stock_prediction(ticker)
                
                st.success(f"Analysis complete!")
                
                st.markdown(f"### {data.get('company_name', ticker)} ({ticker})")
                st.markdown(f"**Sector:** {data.get('sector', 'N/A')} • **Current Price:** ${data['current_price']:.2f}")
                
                 # Top Level Layout
                col1, col2 = st.columns(2)
                
                with col1:
                    v_class = "verdict-bullish" if data['verdict'] == 'Bullish' else "verdict-bearish" if data['verdict'] == 'Bearish' else "verdict-neutral"
                    st.markdown(f"""
<div class="metric-container">
    <div class="metric-title">The Verdict</div>
    <div class="{v_class}">{data['verdict']}</div>
    <div style="margin-top: 15px;">
        <div class="metric-title">T+5 Price Range</div>
        <div class="metric-value" style="font-size: 1.4rem;">${data['t5_low']:.2f} — ${data['t5_high']:.2f}</div>
    </div>
</div>
""", unsafe_allow_html=True)

                with col2:
                    st.markdown(f"""
<div class="metric-container">
    <div class="metric-title">Confidence</div>
    <div class="metric-value">{data['confidence'] * 100:.1f}%</div>
    <div style="margin-top: 15px;">
        <div class="metric-title">&nbsp;</div>
        <div class="metric-value" style="font-size: 1.4rem;">&nbsp;</div>
    </div>
</div>
""", unsafe_allow_html=True)
                
                # Candlestick Chart
                st.markdown("### Price Action & Trends")
                df_chart = data['history_df']
                fig_candle = go.Figure(data=[go.Candlestick(x=df_chart.index,
                                open=df_chart['Open'],
                                high=df_chart['High'],
                                low=df_chart['Low'],
                                close=df_chart['Close'],
                                name='Price')])
                
                # Add SMAs
                if 'SMA_20' in df_chart.columns:
                    fig_candle.add_trace(go.Scatter(x=df_chart.index, y=df_chart['SMA_20'], opacity=0.7, line=dict(color='blue', width=2), name='SMA 20'))
                if 'SMA_50' in df_chart.columns:
                    fig_candle.add_trace(go.Scatter(x=df_chart.index, y=df_chart['SMA_50'], opacity=0.7, line=dict(color='orange', width=2), name='SMA 50'))

                fig_candle.update_layout(
                    xaxis_rangeslider_visible=False,
                    height=400,
                    margin=dict(l=0, r=0, t=10, b=0),
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    yaxis_title='Price (USD)',
                    xaxis_title='Date'
                )
                fig_candle.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#f1f5f9')
                fig_candle.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#f1f5f9')
                st.plotly_chart(fig_candle, use_container_width=True)

                col3, col4 = st.columns(2)
                
                with col3:
                    st.markdown("### Likelihood of Motions")
                    probs_html = ""
                    for k, v in data['probs'].items():
                        bar_width = int(v * 100)
                        probs_html += f"""
<div style="margin-bottom: 12px;">
    <div style="display: flex; justify-content: space-between; font-weight: 600; font-size: 0.9rem; color: #475569; margin-bottom: 4px;">
        <span>{k}</span>
        <span>{bar_width}%</span>
    </div>
    <div style="width: 100%; background-color: #e2e8f0; border-radius: 4px; height: 8px;">
        <div style="width: {bar_width}%; background-color: #3b82f6; height: 100%; border-radius: 4px;"></div>
    </div>
</div>
"""
                    st.markdown(f"{probs_html}", unsafe_allow_html=True)
                
                with col4:
                    # Feature Importances Bar Chart
                    feats = data['all_feature_importances'][:5] # Top 5
                    fig_bar = go.Figure(go.Bar(
                        x=[f['importance'] for f in feats][::-1],
                        y=[f['feature'] for f in feats][::-1],
                        orientation='h',
                        marker=dict(color='#8b5cf6')
                    ))
                    fig_bar.update_layout(
                        title={'text': "Predictive Signals (Importance)", 'font': {'size': 14, 'color': '#64748b'}},
                        height=220,
                        margin=dict(l=10, r=10, t=30, b=10),
                        plot_bgcolor='white',
                        paper_bgcolor='white',
                        xaxis=dict(showgrid=True, gridcolor='#f1f5f9', showticklabels=False),
                    )
                    st.plotly_chart(fig_bar, use_container_width=True, config={'displayModeBar': False})

            except Exception as e:
                # If it's our ValueError from data_model, print it nicely. Otherwise, fallback.
                if isinstance(e, ValueError):
                    st.error(str(e))
                else:
                    st.error(f"An unexpected error occurred: {str(e)}")
    else:
        st.warning("Please enter a stock ticker.")


