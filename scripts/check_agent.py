from pathlib import Path

from am_business_intelligence_agent.data_loader import (
    load_dataset,
)

from am_business_intelligence_agent.tools import (
    ToolRegistry,
    ToolCall,
)

from am_business_intelligence_agent.agent import (
    BusinessAgent,
    AgentDecision,
)


ROOT = Path(__file__).resolve().parents[1]


class SimulatedPlanner:

    def decide(self, question, tools, history):

        if len(history) == 0:

            return AgentDecision(
                action="call_tool",
                tool_call=ToolCall(
                    name="get_monthly_performance",
                    arguments={},
                ),
            )

        if len(history) == 1:

            return AgentDecision(
                action="call_tool",
                tool_call=ToolCall(
                    name="investigate_month",
                    arguments={
                        "month": "2025-05",
                    },
                ),
            )

        investigation = history[-1]

        if not investigation.success:

            return AgentDecision(
                action="respond",
                answer="The investigation failed.",
            )

        data = investigation.data

        effects = data["revenue_decomposition"]

        answer = (
            f"Revenue in {data['month']} decreased by "
            f"{abs(data['revenue_change_pct']):.2f}% "
            f"compared with {data['baseline_month']}.\n\n"
            f"Total revenue change: "
            f"${data['revenue_change']:,.2f}\n\n"
            f"Order volume contribution: "
            f"${effects['order_volume_effect']:,.2f}\n"
            f"Average order value contribution: "
            f"${effects['average_order_value_effect']:,.2f}\n"
            f"Refund contribution: "
            f"${effects['refund_effect']:,.2f}\n\n"
            "Recommended actions:\n"
            + "\n".join(
                f"- {item['action']}"
                for item in data["recommendations"]
            )
        )

        return AgentDecision(
            action="respond",
            answer=answer,
        )


def main():

    print("=" * 65)
    print("AM INTELLIGENCE - AI AGENT VERIFICATION")
    print("=" * 65)

    df = load_dataset(
        ROOT / "data" / "samples" / "business_sales.csv"
    )

    registry = ToolRegistry(df)

    print("\nAvailable tools:")

    for name in registry.tool_names:
        print(f"- {name}")

    print("\nSECURITY AND VALIDATION CHECKS")

    unknown = registry.execute(
        ToolCall(
            name="run_arbitrary_python",
        )
    )

    assert unknown.success is False

    print("Unknown tool correctly rejected.")

    invalid = registry.execute(
        ToolCall(
            name="get_dimension_performance",
            arguments={
                "dimension": "unknown_dimension",
            },
        )
    )

    assert invalid.success is False

    print("Invalid arguments correctly rejected.")

    agent = BusinessAgent(
        registry=registry,
        planner=SimulatedPlanner(),
    )

    question = "Why did revenue decrease in May?"

    result = agent.run(question)

    print("\nQUESTION")
    print(question)

    print("\nEXECUTION TRACE")

    for index, item in enumerate(
        result.trace,
        start=1,
    ):

        print(
            f"{index}. {item.name} "
            f"| Success: {item.success} "
            f"| Time: {item.elapsed_ms} ms"
        )

    print("\nFINAL ANSWER")
    print(result.answer)

    assert result.status == "completed"
    assert len(result.trace) == 2
    assert all(item.success for item in result.trace)

    print("\nAll agent verification checks passed.")


if __name__ == "__main__":
    main()
