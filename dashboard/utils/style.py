import streamlit as st

def apply_custom_css():
    st.markdown("""
    <style>
    /* Card-like styling for metrics */
    div[data-testid="stMetric"] {
        background-color: #1e293b;
        border: 1px solid #334155;
        padding: 1.5rem;
        border-radius: 0.75rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        transition: transform 0.2s ease-in-out;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }
    /* Metric Label */
    div[data-testid="stMetricLabel"] {
        color: #94a3b8;
        font-size: 1rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    /* Metric Value */
    div[data-testid="stMetricValue"] {
        color: #f8fafc;
        font-size: 2rem;
        font-weight: 700;
    }
    /* Headers */
    h1, h2, h3 {
        font-family: 'Inter', sans-serif;
        color: #f8fafc;
    }
    /* Markdown Blockquotes for Insights */
    blockquote {
        border-left: 4px solid #f43f5e;
        background-color: #1e293b;
        padding: 1rem 1.5rem;
        border-radius: 0.5rem;
        margin-top: 1rem;
        margin-bottom: 1rem;
        color: #cbd5e1;
        font-style: italic;
    }
    /* Divider */
    hr {
        border-color: #334155;
        margin: 2rem 0;
    }
    </style>
    """, unsafe_allow_html=True)
