import os

from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOLS, run_tool

# stop if the model keeps calling tools without answering
MAX_TOOL_ROUNDS = 5


def make_client():
    load_dotenv()
    key = os.getenv("LLM_API_KEY")
    if not key:
        raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and add your key.")
    model = os.getenv("LLM_MODEL") or "gemini-3.5-flash-lite"
    return OpenAI(api_key=key, base_url=os.getenv("LLM_BASE_URL") or None), model


def run_turn(client, model, messages, temperature, max_tokens):
    """Send the whole message list, run any tool calls, and loop until the model answers.

    Appends every assistant and tool message to `messages` and returns the list of tool
    calls made this turn as (name, arguments, result) for the UI.
    """
    calls = []
    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        msg = response.choices[0].message
        if not msg.tool_calls:
            messages.append({"role": "assistant", "content": msg.content or ""})
            return calls
        # keep the assistant's tool request in the history, then one "tool" message per call
        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [tc.model_dump(exclude_none=True) for tc in msg.tool_calls],
        })
        for tc in msg.tool_calls:
            result = run_tool(tc.function.name, tc.function.arguments)
            calls.append((tc.function.name, tc.function.arguments, result))
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
    messages.append({"role": "assistant", "content": "Sorry, I couldn't finish that within the tool limit."})
    return calls
