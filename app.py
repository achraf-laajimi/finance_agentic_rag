import streamlit as st
from src.agents.finance_agent import FinanceAgent
from src.ui.components import render_sidebar, render_footer
from src.ui.styles import get_custom_css
from src.utils.logger import setup_logger
from config.settings import APP_TITLE
import atexit

# Setup
logger = setup_logger(__name__)
st.set_page_config(page_title=APP_TITLE, page_icon="📈", layout="wide")

# Custom CSS
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Title
st.title(f"📈 {APP_TITLE}")
st.markdown("*Powered by LangChain, Ollama, Alpha Vantage & FMP APIs*")

# Initialize agent (cached)
@st.cache_resource
def get_agent():
    return FinanceAgent()

# Add cleanup handler
def cleanup():
    logger.info("Cleaning up resources...")

atexit.register(cleanup)

try:
    agent = get_agent()
except Exception as e:
    st.error(f"Failed to initialize agent: {e}")
    st.info("Make sure Ollama is running with llama3.1 model")
    st.stop()

# Sidebar
example_query = render_sidebar()

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Handle example query from sidebar
if example_query:
    st.session_state.messages.append({"role": "user", "content": example_query})
    with st.chat_message("user"):
        st.markdown(example_query)
    
    with st.chat_message("assistant"):
        with st.spinner("Analyzing..."):
            try:
                response = agent.query(example_query)
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                error_msg = f"Error: {str(e)}"
                st.error(error_msg)
                logger.error(f"Query error: {e}")
    st.rerun()

# Chat input
if query := st.chat_input("Ask about any stock (e.g., AAPL, TSLA, MSFT)..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)
    
    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Analyzing..."):
            try:
                response = agent.query(query)
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                error_msg = f"Error: {str(e)}"
                st.error(error_msg)
                logger.error(f"Query error: {e}")
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

# Footer
render_footer()