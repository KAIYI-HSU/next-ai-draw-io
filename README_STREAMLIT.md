# Next AI Draw.io - Python Streamlit Edition

This is a Python-based implementation of Next AI Draw.io, allowing you to generate Draw.io diagrams using LLMs (Large Language Models) like GPT-4o, Claude 3.5 Sonnet, etc.

## Prerequisites

- Python 3.8 or higher
- An API Key from an OpenAI-compatible provider (OpenAI, Anthropic, DeepSeek, etc.)

## Installation

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install the required dependencies:
   ```bash
   pip install streamlit openai
   ```

## Running the Application

Run the Streamlit app with the following command:

```bash
streamlit run app.py
```

The application will open in your default web browser (usually at `http://localhost:8501`).

## Usage Guide

1. **Configure API**: On the left sidebar, enter your:
   - **API Key**: Your secret key.
   - **Base URL**: The API endpoint (default is `https://api.openai.com/v1`).
   - **Model Name**: The model ID you want to use (e.g., `gpt-4o`, `claude-3-5-sonnet-20240620`).

2. **Enter Prompt**: In the main text area, describe the diagram you want to create.
   - *Example*: "Create a sequence diagram for a user login flow including MFA."
   - *Example*: "Draw an AWS architecture diagram with a load balancer, two EC2 instances, and an RDS database."

3. **Generate**: Click the **Generate Diagram** button.

4. **Download**: Once generated, click **Download .drawio File**.

5. **View/Edit**:
   - Open [draw.io](https://app.diagrams.net/) (or download the desktop app).
   - Click "Open Existing Diagram" and select the downloaded file.
   - You can now edit the diagram manually!

## File Structure

- `app.py`: The main Streamlit application entry point.
- `backend/`:
  - `llm_client.py`: Handles communication with the LLM API.
  - `prompts.py`: Contains the system prompts and instructions for Draw.io XML generation.
  - `xml_utils.py`: Helper functions to format and validate the XML output.
