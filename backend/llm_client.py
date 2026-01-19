import os
import json
from openai import OpenAI
from typing import List, Dict, Any, Optional, Callable
from backend.prompts import get_system_prompt
from backend.xml_utils import wrap_with_mxfile, apply_diagram_operations

class LLMClient:
    def __init__(self, api_key: str, base_url: str, model_name: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model_name = model_name

    def chat(self, messages: List[Dict[str, Any]], current_xml: str = "") -> Any:
        # Prepare system message
        system_prompt = get_system_prompt(self.model_name)

        # Add context about current XML
        context_prompt = f"""Current diagram XML (AUTHORITATIVE - the source of truth):
\"\"\"xml
{current_xml}
\"\"\"

IMPORTANT: The "Current diagram XML" is the SINGLE SOURCE OF TRUTH for what's on the canvas right now. The user can manually add, delete, or modify shapes directly in draw.io. Always count and describe elements based on the CURRENT XML, not on what you previously generated. If both previous and current XML are shown, compare them to understand what the user changed. When using edit_diagram, COPY search patterns exactly from the CURRENT XML - attribute order matters!"""

        system_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "system", "content": context_prompt}
        ]

        full_messages = system_messages + messages

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "display_diagram",
                    "description": "Display a NEW diagram on draw.io. Pass ONLY the mxCell elements - wrapper tags and root cells are added automatically.",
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
            },
            {
                "type": "function",
                "function": {
                    "name": "edit_diagram",
                    "description": "Edit the current diagram by ID-based operations (update/add/delete cells).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "operations": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "operation": {
                                            "type": "string",
                                            "enum": ["update", "add", "delete"],
                                            "description": "Operation to perform: add, update, or delete"
                                        },
                                        "cell_id": {
                                            "type": "string",
                                            "description": "The id of the mxCell. Must match the id attribute in new_xml."
                                        },
                                        "new_xml": {
                                            "type": "string",
                                            "description": "Complete mxCell XML element (required for update/add)"
                                        }
                                    },
                                    "required": ["operation", "cell_id"]
                                },
                                "description": "Array of operations to apply"
                            }
                        },
                        "required": ["operations"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "append_diagram",
                    "description": "Continue generating diagram XML when previous display_diagram output was truncated due to length limits.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "xml": {
                                "type": "string",
                                "description": "Continuation XML fragment to append (NO wrapper tags)"
                            }
                        },
                        "required": ["xml"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_shape_library",
                    "description": "Get draw.io shape/icon library documentation with style syntax and shape names.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "library": {
                                "type": "string",
                                "description": "Library name (e.g., 'aws4', 'kubernetes', 'flowchart')"
                            }
                        },
                        "required": ["library"]
                    }
                }
            }
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=full_messages,
                tools=tools,
                tool_choice="auto",
                stream=True
            )
            return response
        except Exception as e:
            return f"Error calling LLM: {str(e)}"
