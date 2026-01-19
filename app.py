import streamlit as st
import os
import json
from backend.llm_client import LLMClient
from backend.xml_utils import wrap_with_mxfile, apply_diagram_operations

# Set page config
st.set_page_config(
    page_title="AI Draw.io Generator",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_xml" not in st.session_state:
    st.session_state.current_xml = ""

if "api_key" not in st.session_state:
    st.session_state.api_key = os.environ.get("OPENAI_API_KEY", "")

if "base_url" not in st.session_state:
    st.session_state.base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")

if "model_name" not in st.session_state:
    st.session_state.model_name = os.environ.get("AI_MODEL", "gpt-4o")

# Sidebar for Settings
with st.sidebar:
    st.header("Settings")

    st.session_state.api_key = st.text_input("API Key", value=st.session_state.api_key, type="password")
    st.session_state.base_url = st.text_input("Base URL", value=st.session_state.base_url)
    st.session_state.model_name = st.text_input("Model Name", value=st.session_state.model_name)

    st.divider()

    if st.button("Clear Chat & Diagram"):
        st.session_state.messages = []
        st.session_state.current_xml = ""
        st.rerun()

    st.markdown("### XML Download")
    if st.session_state.current_xml:
        st.download_button(
            label="Download .drawio XML",
            data=st.session_state.current_xml,
            file_name="diagram.drawio",
            mime="application/xml"
        )
        with st.expander("View Raw XML"):
            st.code(st.session_state.current_xml, language="xml")
    else:
        st.info("No diagram generated yet.")

# Main Interface
st.title("AI Draw.io Generator")

# Split into Chat and Preview (text based since no visual renderer allowed)
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Chat")

    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "tool_calls" in message:
                with st.expander("Tool Calls"):
                    st.json(message["tool_calls"])

    # Chat Input
    if prompt := st.chat_input("Describe the diagram you want..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Process with LLM
        with st.chat_message("assistant"):
            if not st.session_state.api_key:
                st.error("Please provide an API Key in settings.")
            else:
                client = LLMClient(
                    api_key=st.session_state.api_key,
                    base_url=st.session_state.base_url,
                    model_name=st.session_state.model_name
                )

                # Stream response
                stream = client.chat(st.session_state.messages, st.session_state.current_xml)

                if isinstance(stream, str): # Error message
                    st.error(stream)
                else:
                    response_container = st.empty()
                    full_content = ""
                    tool_calls = []
                    current_tool_call = None

                    # Accumulate chunks
                    for chunk in stream:
                        delta = chunk.choices[0].delta

                        # Handle Content
                        if delta.content:
                            full_content += delta.content
                            response_container.markdown(full_content + "▌")

                        # Handle Tool Calls
                        if delta.tool_calls:
                            for tc in delta.tool_calls:
                                if tc.id: # New tool call
                                    if current_tool_call:
                                        tool_calls.append(current_tool_call)
                                    current_tool_call = {
                                        "id": tc.id,
                                        "function": {
                                            "name": tc.function.name,
                                            "arguments": ""
                                        },
                                        "type": "function"
                                    }

                                if tc.function.arguments:
                                    current_tool_call["function"]["arguments"] += tc.function.arguments

                    if current_tool_call:
                        tool_calls.append(current_tool_call)

                    response_container.markdown(full_content)

                    # Append assistant message to history
                    msg_data = {"role": "assistant", "content": full_content}
                    if tool_calls:
                        msg_data["tool_calls"] = tool_calls
                    st.session_state.messages.append(msg_data)

                    # Execute Tools
                    if tool_calls:
                        for tool in tool_calls:
                            fn_name = tool["function"]["name"]
                            args_str = tool["function"]["arguments"]

                            try:
                                args = json.loads(args_str)
                            except json.JSONDecodeError:
                                st.error(f"Failed to decode arguments for {fn_name}")
                                continue

                            result_content = ""

                            if fn_name == "display_diagram":
                                xml_fragment = args.get("xml", "")
                                full_xml = wrap_with_mxfile(xml_fragment)
                                st.session_state.current_xml = full_xml
                                result_content = "Diagram generated successfully."
                                st.toast("Diagram generated!", icon="✅")

                            elif fn_name == "edit_diagram":
                                operations = args.get("operations", [])
                                result_xml, errors = apply_diagram_operations(st.session_state.current_xml, operations)

                                if errors:
                                    error_msgs = "\n".join([f"{e['type']}: {e['message']}" for e in errors])
                                    result_content = f"Applied operations with some errors:\n{error_msgs}"
                                    st.session_state.current_xml = result_xml # Still update with partial success? Yes
                                else:
                                    st.session_state.current_xml = result_xml
                                    result_content = "Diagram edited successfully."
                                st.toast("Diagram updated!", icon="✏️")

                            elif fn_name == "append_diagram":
                                # This is tricky without knowing exactly where it truncated,
                                # but assume it's just appending to the previous display_diagram
                                # In this simplified app, we might treat it as display_diagram or edit.
                                # For now, let's just warn it's not fully supported in this simple UI
                                result_content = "append_diagram is not fully optimized in this demo version."

                            elif fn_name == "get_shape_library":
                                lib_name = args.get("library")
                                # Read local file if exists
                                try:
                                    # Try to find the file
                                    # Assuming backend is in root/backend
                                    lib_path = os.path.join("docs", "shape-libraries", f"{lib_name}.md")
                                    if os.path.exists(lib_path):
                                        with open(lib_path, "r") as f:
                                            lib_content = f.read()
                                        result_content = f"Library {lib_name} content:\n{lib_content[:1000]}..." # Truncate for token limit safety
                                    else:
                                        result_content = f"Library {lib_name} not found."
                                except Exception as e:
                                    result_content = f"Error reading library: {str(e)}"

                            # Add tool output to messages (so LLM knows it happened)
                            st.session_state.messages.append({
                                "role": "tool",
                                "tool_call_id": tool["id"],
                                "content": result_content
                            })

                        # Trigger rerun to update UI with new diagram/messages
                        st.rerun()

with col2:
    st.subheader("Diagram Preview (Code)")
    if st.session_state.current_xml:
        st.info("Render this XML in your local Draw.io app.")
        st.code(st.session_state.current_xml, language="xml")
    else:
        st.markdown("*No diagram to display yet.*")
