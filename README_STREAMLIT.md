# AI Draw.io Generator (Streamlit Version)

This is a standalone Python Streamlit application extracted from the original Next.js project. It allows you to generate and edit Draw.io diagrams using LLMs (Large Language Models) like OpenAI's GPT-4o.

## Features

*   **Chat Interface**: Conversational interface to describe diagrams.
*   **LLM Integration**: Supports OpenAI-compatible APIs (OpenAI, Azure, generic proxies).
*   **Diagram Generation**: Creates complex Draw.io XML diagrams based on natural language descriptions.
*   **Diagram Editing**: Supports modifying existing diagrams (add, update, delete shapes) via chat.
*   **Offline Support**: Generates XML files that can be downloaded and opened in the [Draw.io Desktop App](https://github.com/jgraph/drawio-desktop) or [draw.io](https://app.diagrams.net/).
*   **No Online Rendering**: The app provides the raw XML code and a download button, ensuring no dependency on external rendering services.

## Prerequisites

*   Python 3.8 or higher
*   An OpenAI API Key (or compatible provider key)

## Installation

1.  **Clone the repository** (if you haven't already).

2.  **Create a virtual environment** (recommended):
    ```bash
    python -m venv venv

    # Linux/MacOS
    source venv/bin/activate

    # Windows
    venv\Scripts\activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

You can configure the application using environment variables or directly in the UI.

### Environment Variables (Optional)

Create a `.env` file or set these variables in your shell to pre-fill the settings:

```bash
export OPENAI_API_KEY="sk-..."
export OPENAI_BASE_URL="https://api.openai.com/v1"  # Optional, for proxies or other providers
export AI_MODEL="gpt-4o"                            # Default model
```

## Running the Application

Run the Streamlit app with the following command:

```bash
streamlit run app.py
```

The application will open in your default web browser (usually at `http://localhost:8501`).

## Usage Guide

1.  **Settings**:
    *   Open the Sidebar (left panel).
    *   Enter your **API Key** if not set via environment variables.
    *   (Optional) Adjust **Base URL** and **Model Name** if using a different provider (e.g., DeepSeek, Azure, local LLM).

2.  **Generating a Diagram**:
    *   In the chat input, describe what you want to draw.
    *   Example: *"Create a flowchart for a user login process."*
    *   Example: *"Draw an AWS architecture with an EC2 instance connected to an RDS database."*
    *   The LLM will generate the XML structure.

3.  **Preview & Download**:
    *   Once generated, the right panel ("Diagram Preview") will show the raw XML code.
    *   Click the **"Download .drawio XML"** button to save the file locally.
    *   Open the downloaded file in Draw.io to view the visual diagram.

4.  **Editing a Diagram**:
    *   You can ask for changes to the current diagram.
    *   Example: *"Change the 'Login' box to be red."*
    *   Example: *"Add a 'Forgot Password' step connected to the Login box."*
    *   The app updates the XML and notifies you of success.

5.  **Clearing the Session**:
    *   Click "Clear Chat & Diagram" in the sidebar to start fresh.

## Project Structure

*   `app.py`: Main Streamlit application entry point.
*   `backend/`:
    *   `llm_client.py`: Handles communication with the OpenAI-compatible API.
    *   `prompts.py`: System prompts and instructions for the LLM.
    *   `xml_utils.py`: Utilities for parsing, wrapping, and modifying Draw.io XML (port of the original TypeScript logic).
*   `requirements.txt`: Python dependencies.

## Notes

*   **Shape Libraries**: The app supports querying shape libraries. Ensure the `docs/shape-libraries` folder exists if you want the LLM to access specific icon definitions (AWS, Azure, etc.).
*   **Security**: API keys entered in the UI are stored only in the session state and are not saved to disk.
