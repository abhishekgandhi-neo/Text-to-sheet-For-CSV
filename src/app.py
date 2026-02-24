import streamlit as st
import pandas as pd
import sys
import os
from engine import SheetAgentEngine
from dotenv import load_dotenv

# Ensure we are working with relative-like absolute paths
load_dotenv()

st.set_page_config(page_title="AI Sheet Query System", layout="wide")

st.title("📊 AI Sheet Query System")
st.markdown("Query, Manipulate, and Analyze your spreadsheet data with AI.")

# Initialize Engine
if "engine" not in st.session_state:
    st.session_state.engine = SheetAgentEngine()

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar for controls and file upload
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("OpenRouter API Key", type="password", value=os.getenv("OPENROUTER_API_KEY", ""))
    if api_key:
        st.session_state.engine.client.api_key = api_key
        st.session_state.engine.api_key = api_key
    
    uploaded_file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
    
    if uploaded_file:
        temp_path = os.path.join("temp_" + uploaded_file.name)
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        df = st.session_state.engine.load_sheet(temp_path)
        if df is not None:
            st.session_state.df = df # Store in session state for editing
            st.success(f"Loaded {len(df)} rows.")
        else:
            st.error("Failed to load file.")

# Sync engine DF with session state DF
if "df" in st.session_state:
    st.session_state.engine.df = st.session_state.df

# Main UI Layout
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Data Preview")
    if "df" in st.session_state:
        # Use data_editor for real-time manual changes as well
        new_df = st.data_editor(st.session_state.df, use_container_width=True, height=600, key="sheet_editor")
        if not new_df.equals(st.session_state.df):
            st.session_state.df = new_df
            st.session_state.engine.df = new_df
    else:
        st.info("Upload a file to see data here.")

with col2:
    st.subheader("Chat Assistant")
    
    # Display chat history
    chat_container = st.container(height=500)
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("Ask or command (e.g. 'sum column X', 'add row', 'delete row 0')..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with chat_container:
            with st.chat_message("user"):
                st.markdown(prompt)

        # Generate response
        with chat_container:
            with st.chat_message("assistant"):
                response_placeholder = st.empty()
                full_response = ""
                
                try:
                    if not st.session_state.engine.api_key:
                        st.error("Please provide an OpenRouter API key in the sidebar.")
                        st.stop()
                        
                    result = st.session_state.engine.execute_query(prompt)
                    
                    if isinstance(result, str):
                        # This was a sheet_action result
                        full_response = result
                        response_placeholder.markdown(full_response)
                        # Sync back to session state to trigger UI update
                        st.session_state.df = st.session_state.engine.df
                        # We use st.rerun() to ensure the data_editor reflects changes immediately
                        st.rerun()
                    else:
                        # This is a stream (query/search)
                        for chunk in result:
                            if chunk.choices[0].delta.content is not None:
                                full_response += chunk.choices[0].delta.content
                                response_placeholder.markdown(full_response + "▌")
                        response_placeholder.markdown(full_response)
                except Exception as e:
                    full_response = f"An error occurred: {str(e)}"
                    response_placeholder.markdown(full_response)
        
        # Save assistant response
        st.session_state.messages.append({"role": "assistant", "content": full_response})

# Footer
st.markdown("---")
st.caption("Capabilities: Sheet Query, Web Search, CRUD Operations, Math & Summarization")
