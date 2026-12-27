import pandas as pd

from evaluate_agent import CASES

from am_business_intelligence_agent.agent import (
    AgentDecision,
    BusinessAgent,
)

from am_business_intelligence_agent.tools import (
    ToolCall,
    ToolRegistry,
)

from am_business_intelligence_agent.direct_answers import (
    direct_answer,
)


df = pd.read_csv("data/samples/business_sales.csv")

registry = ToolRegistry(df)

print("=" * 65)
print("AM INTELLIGENCE - VERIFIED ANSWER CHECK")
print("=" * 65)

passed = 0

for case in CASES:

    result = registry.execute(
        ToolCall(
            name=case["expected_tool"],
            arguments=case["expected_arguments"],
        )
    )

    assert result.success

    answer = direct_answer(
        case["question"],
        result,
    )

    assert answer is not None, case["id"]

    print(f"\nCASE: {case['id']}")
    print(answer)

    passed += 1


print(f"\nDirect answer cases passed: {passed}/{len(CASES)}")


class RepeatingPlanner:

    def decide(self, question, tools, history):

        return AgentDecision(
            action="call_tool",
            tool_call=ToolCall(
                name="get_executive_summary",
                arguments={},
            ),
        )


agent = BusinessAgent(
    registry=registry,
    planner=RepeatingPlanner(),
    max_steps=4,
)

result = agent.run("Test duplicate protection")

assert result.status == "planner_error"
assert len(result.trace) == 1

print("Repeated tool request correctly blocked.")


dimension_result = registry.execute(
    ToolCall(
        name="get_dimension_performance",
        arguments={"dimension": "product"},
    )
)

assert direct_answer(
    "Compare the best product with the best sales month.",
    dimension_result,
) is None

print("Complex question correctly left to the normal planner.")

print("\nAll verification checks passed.")
