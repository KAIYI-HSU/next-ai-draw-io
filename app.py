import streamlit as st
import os
from backend.llm_client import LLMClient
from backend.prompts import get_system_prompt
from backend.xml_utils import wrap_xml

# Page Config
st.set_page_config(
    page_title="Next AI Draw.io (Python)",
    page_icon="🎨",
    layout="wide"
)

# Title and Intro
st.title("🎨 Next AI Draw.io - Python Edition")
st.markdown("""
Generate **Draw.io** diagrams using Large Language Models.
Describe your desired diagram, and the AI will generate the XML file for you to download and open in Draw.io.
""")

# Sidebar: Configuration
st.sidebar.header("⚙️ API Configuration")
st.sidebar.markdown("Configure your LLM provider settings below.")

# Default values
provider = st.sidebar.selectbox(
    "Provider",
    options=["OpenAI", "Google", "Custom"],
    index=0,
    help="Select your LLM provider to auto-fill defaults."
)

if provider == "OpenAI":
    default_base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o"
elif provider == "Google":
    default_base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
    default_model = "gemini-3-pro-preview"
else:
    default_base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o"

api_key = st.sidebar.text_input("API Key", type="password", help="Enter your API Key")
base_url = st.sidebar.text_input("Base URL", value=default_base_url, help="API Base URL")
model_name = st.sidebar.text_input("Model Name", value=default_model, help="Model ID")

st.sidebar.divider()
st.sidebar.info("Supported Providers: OpenAI, Anthropic, DeepSeek, etc. (via compatible endpoints)")

# Main Area: Prompt
st.subheader("1. Describe your diagram")
user_prompt = st.text_area(
    "Enter your prompt:",
    height=200,
    placeholder="e.g. Create a sequence diagram showing a user logging into a web application, including database verification and error handling."
)

generate_btn = st.button("🚀 Generate Diagram", type="primary")

# Logic
if generate_btn:
    if not api_key:
        st.error("⚠️ Please enter an API Key in the sidebar.")
    elif not user_prompt:
        st.warning("⚠️ Please enter a prompt.")
    else:
        try:
            with st.spinner(f"Generating diagram with {model_name}..."):
                # Initialize Client
                client = LLMClient(api_key=api_key, base_url=base_url, model=model_name)

                # Prepare Messages
                system_prompt = get_system_prompt(model_name)
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]

                # Call LLM
                generated_fragment = client.generate_diagram(messages)

                if generated_fragment:
                    # Wrap result in Draw.io XML structure
                    full_xml = wrap_xml(generated_fragment)
                    st.session_state['generated_xml'] = full_xml
                    st.success("✅ Diagram generated successfully!")
                else:
                    st.error("❌ Failed to generate diagram. The model did not return a valid XML tool call.")

        except Exception as e:
            st.error(f"❌ An error occurred: {str(e)}")

# Result Section
if 'generated_xml' in st.session_state:
    st.divider()
    st.subheader("2. Result")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.success("XML Generated!")
        st.markdown("Download the file below and open it in [draw.io](https://app.diagrams.net/).")
        st.download_button(
            label="📥 Download .drawio File",
            data=st.session_state['generated_xml'],
            file_name="ai_generated_diagram.drawio",
            mime="application/xml",
            use_container_width=True
        )

    with col2:
        with st.expander("View Raw XML Code"):
            st.code(st.session_state['generated_xml'], language='xml')
