import streamlit as st

from components.ui import (
    page_header,
    require_sales_data,
    money,
)

from am_business_intelligence_agent.tools import (
    ToolRegistry,
    ToolCall,
)

from am_business_intelligence_agent.agent import (
    BusinessAgent,
    AgentDecision,
)


class DemoPlanner:

    def __init__(self, month):

        self.month = month

    def decide(self, question, tools, history):

        if len(history) == 0:

            return AgentDecision(
                action="call_tool",
                tool_call=ToolCall(
                    name="get_monthly_performance",
                ),
            )

        if len(history) == 1:

            return AgentDecision(
                action="call_tool",
                tool_call=ToolCall(
                    name="investigate_month",
                    arguments={
                        "month": self.month,
                    },
                ),
            )

        result = history[-1]

        if not result.success:

            return AgentDecision(
                action="respond",
                answer=(
                    "The business investigation could "
                    "not be completed."
                ),
            )

        data = result.data
        effects = data["revenue_decomposition"]

        answer = (
            f"Net revenue change for {data['month']}: "
            f"{money(data['revenue_change'])}.\n\n"
            f"- Order volume: "
            f"{money(effects['order_volume_effect'])}\n"
            f"- Average order value: "
            f"{money(effects['average_order_value_effect'])}\n"
            f"- Refunds: "
            f"{money(effects['refund_effect'])}\n\n"
            "**Recommended investigations**\n\n"
            + "\n".join(
                f"- {item['action']}"
                for item in data["recommendations"]
            )
        )

        return AgentDecision(
            action="respond",
            answer=answer,
        )


def render_simulation(context):

    page_header(
        "AI Analyst",
        "Analyze business questions through controlled "
        "analytical tools and inspect their evidence.",
    )

    df = require_sales_data(context)

    st.info(
        "Simulation mode: analytical tools are functional, "
        "but the local LLM is not connected yet."
    )

    months = sorted(
        df["date"].dt.to_period("M").unique()
    )

    available = set(months)

    options = [
        str(month)
        for month in months
        if month - 1 in available
    ]

    if not options:

        st.warning(
            "Select data containing consecutive months."
        )

        return

    month = st.selectbox(
        "Investigation period",
        options,
        index=(
            options.index("2025-05")
            if "2025-05" in options
            else len(options) - 1
        ),
    )

    question = (
        f"What explains the revenue change in {month}?"
    )

    st.markdown(
        f"**Demonstration question:** {question}"
    )

    if st.button(
        "Run verified agent demonstration",
        type="primary",
        width="stretch",
    ):

        registry = ToolRegistry(df)

        agent = BusinessAgent(
            registry=registry,
            planner=DemoPlanner(month),
        )

        with st.spinner(
            "Executing analytical tools..."
        ):

            result = agent.run(question)

        st.subheader("Analytical response")

        st.markdown(result.answer)

        st.subheader("Agent execution trace")

        for number, item in enumerate(
            result.trace,
            start=1,
        ):

            status = (
                "Success"
                if item.success
                else "Failed"
            )

            with st.expander(
                f"{number}. {item.name} "
                f"| {status} "
                f"| {item.elapsed_ms:.2f} ms"
            ):

                st.json(
                    item.model_dump()
                )

        st.caption(
            "The response was produced by a scripted planner "
            "using verified analytical tool outputs."
        )



def render(context):

    from .live_analyst import render_live_analyst

    mode = st.sidebar.radio(
        "Analyst mode",
        [
            "Live AI",
            "Offline demonstration",
        ],
        key="analyst_operating_mode",
    )

    if mode == "Live AI":
        render_live_analyst(context)

    else:
        render_simulation(context)
