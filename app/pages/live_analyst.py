from time import perf_counter

import httpx
import pandas as pd
import streamlit as st

from am_business_intelligence_agent.agent import BusinessAgent
from am_business_intelligence_agent.ollama_planner import OllamaPlanner
from am_business_intelligence_agent.tools import ToolRegistry
from am_business_intelligence_agent.direct_answers import (
    uses_verified_answer,
)


MODEL = "qwen3:4b"

HISTORY_KEY = "live_analyst_messages"
CONTEXT_KEY = "live_analyst_context"


def check_model_availability():

    try:

        with httpx.Client(
            timeout=3.0,
            trust_env=False,
        ) as client:

            response = client.get(
                "http://127.0.0.1:11434/api/tags"
            )

            response.raise_for_status()

        models = response.json().get("models", [])

        available = any(
            item.get("name") == MODEL
            or item.get("model") == MODEL
            for item in models
        )

        if available:
            return True, f"{MODEL} is available locally."

        return False, f"{MODEL} is not installed."

    except (httpx.HTTPError, ValueError):
        return False, "Unable to connect to Ollama."


def initialize_history(context):

    fingerprint = st.session_state.get(
        "dataset_fingerprint"
    )

    current_context = (
        context.name,
        fingerprint,
        MODEL,
    )

    if (
        st.session_state.get(CONTEXT_KEY)
        != current_context
    ):

        st.session_state[CONTEXT_KEY] = current_context
        st.session_state[HISTORY_KEY] = []

    if HISTORY_KEY not in st.session_state:
        st.session_state[HISTORY_KEY] = []


def render_message(message):

    with st.chat_message(message["role"]):

        if message["role"] == "user":

            st.write(message["content"])
            return

        if message["status"] != "completed":

            st.warning(
                f"Analysis status: {message['status']}"
            )

        st.markdown(message["content"])

        trace = message.get("trace", [])

        verified = (
            message["status"] == "completed"
            and message.get("verified_answer", False)
        )

        if verified:

            st.success(
                "Numerical summary generated from "
                "validated analytical evidence."
            )

        elif message["status"] == "completed":

            st.caption(
                "AI-generated interpretation. "
                "Review the supporting evidence below."
            )

        st.caption(
            f"Model: {MODEL} | "
            f"Response time: {message['elapsed']:.2f}s | "
            f"Tool calls: {len(trace)}"
        )

        with st.expander("Execution trace and supporting evidence"):

            if not trace:
                st.info("No analytical tools were executed.")

            for index, item in enumerate(
                trace,
                start=1,
            ):

                st.markdown(
                    f"**{index}. {item['name']}**"
                )

                status = (
                    "Successful"
                    if item["success"]
                    else "Failed"
                )

                st.caption(
                    f"{status} | "
                    f"{item['elapsed_ms']:.2f} ms"
                )

                st.write("Arguments")
                st.json(
                    item["arguments"],
                    expanded=False,
                )

                if item["success"]:

                    st.write("Returned evidence")
                    st.json(
                        item["data"],
                        expanded=False,
                    )

                elif item.get("error"):

                    st.error(item["error"])

                st.divider()


def investigate_question(df):

    periods = sorted(
        pd.to_datetime(df["date"])
        .dt.to_period("M")
        .unique()
    )

    period_set = set(periods)

    may = pd.Period("2025-05", freq="M")

    if may in period_set and may - 1 in period_set:

        return "Why did revenue decrease in May 2025?"

    eligible = [
        period
        for period in periods
        if period - 1 in period_set
    ]

    if eligible:

        return (
            "What explains the revenue change in "
            f"{eligible[-1]}?"
        )

    return "What are the main business performance indicators?"


def render_live_analyst(context):

    st.title("AI Analyst")

    st.caption(
        "Ask business questions and investigate performance "
        "using a local AI model and controlled analytical tools."
    )

    if context.sales is None or context.sales.empty:

        st.warning(
            "A validated retail-sales dataset is required."
        )

        return

    initialize_history(context)

    available, availability_message = (
        check_model_availability()
    )

    left, right = st.columns([4, 1])

    with left:

        if available:

            st.success(
                f"Local AI connected | {availability_message}"
            )

        else:

            st.warning(availability_message)

    with right:

        if st.button(
            "Clear conversation",
            width="stretch",
            key="clear_live_analyst",
        ):

            st.session_state[HISTORY_KEY] = []
            st.rerun()

    if not available:

        st.info(
            "Start Ollama and install qwen3:4b, "
            "or select Offline demonstration in the sidebar."
        )

    st.caption(
        f"Active dataset: {context.name} | "
        f"{len(context.sales):,} validated records"
    )

    st.caption(
        "Each question is analyzed independently "
        "against the currently selected dataset."
    )

    st.subheader("Suggested questions")

    examples = [
        investigate_question(context.sales),
        "Which product generates the highest net revenue?",
        "What are the most significant business anomalies?",
    ]

    selected_question = None

    for index, (column, example) in enumerate(
        zip(st.columns(3), examples)
    ):

        with column:

            if st.button(
                example,
                key=f"analyst_example_{index}",
                width="stretch",
                disabled=not available,
            ):

                selected_question = example

    st.divider()

    messages = st.session_state[HISTORY_KEY]

    for message in messages:

        render_message(message)

    entered_question = st.chat_input(
        "Ask a question about your business data...",
        key="live_analyst_question",
        max_chars=1000,
        disabled=not available,
    )

    question = entered_question or selected_question

    if not question:
        return

    question = question.strip()

    if not question:
        return

    user_message = {
        "role": "user",
        "content": question,
    }

    messages.append(user_message)

    render_message(user_message)

    start = perf_counter()

    with st.spinner(
        "AI Analyst is investigating your business data..."
    ):

        try:

            registry = ToolRegistry(context.sales)

            planner = OllamaPlanner(
                model=MODEL,
            )

            agent = BusinessAgent(
                registry=registry,
                planner=planner,
                max_steps=4,
            )

            result = agent.run(question)

            assistant_message = {
                "role": "assistant",
                "content": (
                    result.answer
                    or "No answer was generated."
                ),
                "status": result.status,
                "verified_answer": uses_verified_answer(
                    question,
                    result.trace,
                    result.answer,
                ),
                "elapsed": perf_counter() - start,
                "trace": [
                    item.model_dump(mode="json")
                    for item in result.trace
                ],
            }

        except Exception as exc:

            assistant_message = {
                "role": "assistant",
                "content": (
                    "The analysis could not be completed. "
                    "Please check the local model and try again."
                ),
                "status": "error",
                "elapsed": perf_counter() - start,
                "trace": [],
            }

            print(f"AI Analyst error: {exc}")

    messages.append(assistant_message)

    st.session_state[HISTORY_KEY] = messages

    render_message(assistant_message)
