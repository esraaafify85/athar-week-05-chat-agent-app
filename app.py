import streamlit as st
from openai import OpenAIError

import agent

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful shop assistant. Use the calculator for any maths, lookup_order for "
    "questions about an order, and current_datetime for the date or time. Keep answers short."
)

st.set_page_config(page_title="Chat and Agent App")
st.title("Chat and Agent App")

try:
    client, model = agent.make_client()
except RuntimeError as e:
    st.error(str(e))
    st.stop()

with st.sidebar:
    st.header("Settings")
    system_prompt = st.text_area("System prompt", DEFAULT_SYSTEM_PROMPT, height=150)
    temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
    max_tokens = st.number_input("Max tokens", min_value=50, max_value=4000, value=500, step=50)
    if st.button("New conversation"):
        st.session_state.messages = []
    st.caption(f"Model: {model}")

# the whole conversation: system, user, assistant (and tool) messages
if "messages" not in st.session_state or not st.session_state.messages:
    st.session_state.messages = [{"role": "system", "content": system_prompt}]
# the sidebar can change the system prompt at any time
st.session_state.messages[0] = {"role": "system", "content": system_prompt}

for m in st.session_state.messages:
    if m["role"] in ("user", "assistant") and m["content"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

if prompt := st.chat_input("Ask something"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        before = len(st.session_state.messages)
        try:
            with st.spinner("Thinking..."):
                calls = agent.run_turn(client, model, st.session_state.messages, temperature, int(max_tokens))
        except OpenAIError as e:
            # drop this turn so the history doesn't end on an unanswered message
            del st.session_state.messages[before - 1:]
            st.error(f"The API call failed: {getattr(e, 'message', None) or type(e).__name__}")
        else:
            for name, args, result in calls:
                with st.expander(f"Tool: {name}"):
                    st.code(f"arguments: {args}\nresult: {result}")
            st.markdown(st.session_state.messages[-1]["content"])
