import os
import sys
import logging

# Set up logging to show all debug outputs from httpx and httpcore
logging.basicConfig(level=logging.DEBUG, stream=sys.stdout)
os.environ['LITELLM_LOG'] = 'DEBUG'

from dotenv import load_dotenv
load_dotenv()

import litellm
from litellm import completion

# Set callbacks
litellm.success_callback = ["langfuse"]
litellm.failure_callback = ["langfuse"]

print("\n--- Triggering Chatbot ReAct Style Completion ---")
# Use the same model and call style as the chatbot agent
try:
    response = completion(
        model="groq/llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are a helpful analyst. If asked about financials, call the get_balance_sheet tool."},
            {"role": "user", "content": "Check the balance sheet for TSLA."}
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "get_balance_sheet",
                    "description": "Fetch balance sheet.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "ticker": {"type": "string"}
                        },
                        "required": ["ticker"]
                    }
                }
            }
        ],
        temperature=0.2
    )
    print("Initial completion call succeeded. Tool calls requested:", response.choices[0].message.get("tool_calls"))
except Exception as e:
    print("Error during completion:", e)

# Wait to ensure background threads can flush
import time
print("\nWaiting 15 seconds to monitor all HTTP requests and responses...")
time.sleep(15)
print("Done.")
