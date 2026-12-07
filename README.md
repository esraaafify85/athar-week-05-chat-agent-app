# Week 05: Chat and Agent App

A Streamlit chatbot that remembers the conversation and can call three tools to answer. I wrote the model calls and the tool loop myself in plain Python, with no LLM framework. The `openai` library only sends the request.

## How it works

- **The conversation** is one list of messages in `st.session_state.messages`: a `system` message first, then `user` and `assistant` messages (plus `tool` messages when a tool runs). The whole list is sent on every turn.
- **The sidebar** lets you edit the system prompt, temperature and max tokens. A **New conversation** button clears the history.
- **The tool loop** is in `agent.py`. `run_turn()` sends the messages with the tool definitions. If the model asks for tools, it runs each one, adds the result as a `tool` message and calls the model again. When the model answers with text, the loop stops. It gives up after 5 rounds so it can't loop forever.
- **The tools** are in `tools.py`. Each has a name, a description and JSON-schema parameters:

| Tool | What it does |
|---|---|
| `calculator` | Arithmetic with `+ - * / // % **` and brackets. It parses the expression with `ast` and only allows numbers and those operators, so there is no `eval()` on model text. |
| `lookup_order` | Looks up an order ID in `orders.json` (customer, items, total, status) |
| `current_datetime` | The current date, time and weekday, for a UTC offset (default 2, Cairo) |

Each tool call shows up under the answer in a "Tool: ..." box with its arguments and result.

## Setup

You need Python 3.10 or newer. I use Gemini's free tier through its OpenAI-compatible endpoint. You can get a key at https://aistudio.google.com/apikey. Any provider with an OpenAI-compatible API works if you change the three values in `.env`.

```
python -m venv .venv
.venv\Scripts\activate        (Windows; source .venv/bin/activate on macOS / Linux)
pip install -r requirements.txt
copy .env.example .env
```

Put your key in `.env`. It's in `.gitignore`, so it never gets committed.

## Run

```
streamlit run app.py
```

Things to try: "What's the status of order A1003?", "What is (2890 * 0.9) + 75?", "What day is it today?", or "If order A1001 gets 15% off, what's the new total?" (that one uses two tools).

## Tests

```
python -m pytest -q
```

The tests check the calculator (including that it refuses things like `__import__('os')`), the order lookup, the date tool and bad tool calls. They don't call the model.
