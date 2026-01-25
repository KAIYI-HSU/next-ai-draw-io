from openai import OpenAI
import json
from typing import List, Dict, Any, Optional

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

        Args:
            messages (List[Dict[str, str]]): A list of message objects (role, content).

        Returns:
            Optional[str]: The generated XML string if successful, else None.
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
                        arguments = json.loads(tool_call.function.arguments)
                        return arguments.get("xml")

            # Fallback: if the model put the XML in the content directly (despite instructions)
            if response_message.content:
                print("Warning: Model returned content instead of tool call.")
                # Basic heuristic: look for <mxCell in the content
                if "<mxCell" in response_message.content:
                    return response_message.content

            return None

        except Exception as e:
            print(f"Error calling LLM: {e}")
            raise e
