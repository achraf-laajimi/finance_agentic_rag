import streamlit as st

def render_sidebar():
    with st.sidebar:
        st.header("📊 About")
        st.info("""
        This AI assistant can:
        - Analyze stock performance
        - Retrieve real-time prices
        - Fetch recent news
        - Provide financial metrics
        - Generate buy/sell strategies
        """)
        
        st.header("💡 Example Queries")
        examples = [
            "Provide a summary of AAPL stock performance this month and suggest buy/sell strategy",
            "What's the current price of TSLA and recent news?",
            "Analyze MSFT financial metrics and performance",
            "Compare GOOGL performance over last 60 days"
        ]
        
        for example in examples:
            if st.button(example, key=example):
                return example
        
        st.header("⚙️ Settings")
        st.caption("Configure in .env file")
        
        return None

def render_footer():
    st.markdown("---")
    st.caption("⚠️ This is for educational purposes. Not financial advice. Always do your own research.")