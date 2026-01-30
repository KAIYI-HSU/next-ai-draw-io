from openai import OpenAI
import json
from typing import List, Dict, Any, Optional
import re
import json_repair

class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        """
        Initialize the LLM Client.

        Args:
            api_key (str): The API key for authentication.
            base_url (str): The base URL of the API provider.
            model (str): The model identifier.
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def generate_diagram(self, messages: List[Dict[str, str]]) -> Optional[str]:
        """
        Sends messages to the LLM and retrieves the generated diagram XML.
        Includes robust JSON repair and recovery strategies.
        """
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "display_diagram",
                    "description": "Display a NEW diagram on draw.io. Use this when creating a diagram from scratch.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "xml": {
                                "type": "string",
                                "description": "XML string to be displayed on draw.io"
                            }
                        },
                        "required": ["xml"]
                    }
                }
            }
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )

            response_message = response.choices[0].message

            # Check for tool calls
            if response_message.tool_calls:
                for tool_call in response_message.tool_calls:
                    if tool_call.function.name == "display_diagram":
                        # 1. Pre-process regex cleaning
                        raw_args = tool_call.function.arguments
                        cleaned_args = self._preprocess_json_input(raw_args)
                        
                        try:
                            # 2. Use json_repair
                            arguments = json_repair.loads(cleaned_args)
                            return arguments.get("xml")
                        except Exception as e:
                            print(f"Failed to parse tool arguments: {e}")
                            print(f"Raw arguments: {raw_args}")
                            return None

            # Fallback: if the model put the XML in the content directly
            if response_message.content:
                if "<mxCell" in response_message.content:
                    return response_message.content

            return None

        except Exception as e:
            print(f"Error calling LLM: {e}")
            raise e

    def _preprocess_json_input(self, input_str: str) -> str:
        """
        Fixes common LLM JSON syntax errors before parsing.
        Ported from Next.js implementation.
        """
        if not input_str:
            return ""
            
        # Fix `:=` instead of `: `
        input_str = re.sub(r":=", ": ", input_str)
        
        # Fix `= "` instead of `: "`
        input_str = re.sub(r'=\s*"', ': "', input_str)
        
        return input_str
