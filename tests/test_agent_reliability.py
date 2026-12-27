from am_business_intelligence_agent.agent import (
    AgentDecision,
    BusinessAgent,
)

from am_business_intelligence_agent.direct_answers import (
    direct_answer,
    uses_verified_answer,
)

from am_business_intelligence_agent.tools import (
    ToolCall,
    ToolResult,
)


def make_result(name, data, arguments=None, success=True):

    return ToolResult(
        name=name,
        arguments=arguments or {},
        success=success,
        data=data,
        error=None if success else "Test error",
        elapsed_ms=0.0,
    )


def test_highest_revenue_product():

    result = make_result(
        "get_dimension_performance",
        [
            {"product": "Mouse", "net_revenue": 100},
            {"product": "Laptop", "net_revenue": 500},
        ],
        {"dimension": "product"},
    )

    answer = direct_answer(
        "Which product generates the highest net revenue?",
        result,
    )

    assert "Laptop" in answer
    assert "$500.00" in answer


def test_lowest_revenue_product():

    result = make_result(
        "get_dimension_performance",
        [
            {"product": "Mouse", "net_revenue": 100},
            {"product": "Laptop", "net_revenue": 500},
        ],
        {"dimension": "product"},
    )

    answer = direct_answer(
        "Which product generates the lowest net revenue?",
        result,
    )

    assert "Mouse" in answer
    assert "$100.00" in answer


def test_tied_product_rankings():

    result = make_result(
        "get_dimension_performance",
        [
            {"product": "Mouse", "net_revenue": 500},
            {"product": "Laptop", "net_revenue": 500},
        ],
        {"dimension": "product"},
    )

    answer = direct_answer(
        "Which product generates the highest net revenue?",
        result,
    )

    assert "Mouse" in answer
    assert "Laptop" in answer


def test_monthly_ranking_respects_year():

    result = make_result(
        "get_monthly_performance",
        [
            {"month": "2024-01", "net_revenue": 1000},
            {"month": "2025-01", "net_revenue": 100},
            {"month": "2025-08", "net_revenue": 500},
        ],
    )

    answer = direct_answer(
        "Which month generated the highest net revenue during 2025?",
        result,
    )

    assert "2025-08" in answer
    assert "2024-01" not in answer
    assert "$500.00" in answer


def test_missing_year():

    result = make_result(
        "get_monthly_performance",
        [
            {"month": "2025-01", "net_revenue": 100},
        ],
    )

    answer = direct_answer(
        "Which month generated the highest net revenue during 2024?",
        result,
    )

    assert "No matching analytical evidence" in answer


def test_complex_question_not_short_circuited():

    result = make_result(
        "get_dimension_performance",
        [],
        {"dimension": "product"},
    )

    answer = direct_answer(
        "Compare the highest-revenue product with monthly performance.",
        result,
    )

    assert answer is None


def test_wrong_dimension_not_short_circuited():

    result = make_result(
        "get_dimension_performance",
        [],
        {"dimension": "region"},
    )

    answer = direct_answer(
        "Which product generates the highest net revenue?",
        result,
    )

    assert answer is None


def test_failed_tool_not_used_for_verified_answer():

    result = make_result(
        "get_data_profile",
        None,
        success=False,
    )

    assert direct_answer(
        "Describe the dataset",
        result,
    ) is None


def test_verified_format_detection():

    result = make_result(
        "get_data_profile",
        {
            "total_records": 100,
            "total_columns": 5,
            "missing_values": 0,
            "duplicate_rows": 0,
        },
    )

    question = "Describe the dataset"

    answer = direct_answer(question, result)

    assert uses_verified_answer(
        question,
        [result],
        answer,
    )

    assert not uses_verified_answer(
        question,
        [result],
        "Unverified response",
    )


def test_empty_anomaly_result():

    result = make_result(
        "detect_anomalies",
        [],
    )

    answer = direct_answer(
        "Identify business anomalies",
        result,
    )

    assert "No anomalies were detected" in answer


class TestRegistry:

    __test__ = False

    def __init__(self):
        self.calls = []

    def definitions(self):
        return []

    def execute(self, call):

        self.calls.append(call)

        return make_result(
            call.name,
            {"evidence": "test"},
            call.arguments,
        )


class ScriptedPlanner:

    def __init__(self, decisions):

        self.decisions = iter(decisions)

    def decide(self, question, tools, history):

        return next(self.decisions)


def tool_decision(name, arguments=None):

    return AgentDecision(
        action="call_tool",
        tool_call=ToolCall(
            name=name,
            arguments=arguments or {},
        ),
    )


def test_duplicate_tool_call_blocked():

    registry = TestRegistry()

    planner = ScriptedPlanner([
        tool_decision("get_executive_summary"),
        tool_decision("get_executive_summary"),
    ])

    result = BusinessAgent(
        registry=registry,
        planner=planner,
        max_steps=4,
    ).run("Test duplicate calls")

    assert result.status == "planner_error"
    assert len(registry.calls) == 1
    assert len(result.trace) == 1


def test_distinct_tool_arguments_allowed():

    registry = TestRegistry()

    planner = ScriptedPlanner([
        tool_decision(
            "get_dimension_performance",
            {"dimension": "product"},
        ),
        tool_decision(
            "get_dimension_performance",
            {"dimension": "region"},
        ),
        AgentDecision(
            action="respond",
            answer="Completed test analysis.",
        ),
    ])

    result = BusinessAgent(
        registry=registry,
        planner=planner,
        max_steps=4,
    ).run("Compare products and regions")

    assert result.status == "completed"
    assert len(registry.calls) == 2


def test_response_without_evidence_blocked():

    registry = TestRegistry()

    planner = ScriptedPlanner([
        AgentDecision(
            action="respond",
            answer="Unsupported answer.",
        ),
    ])

    result = BusinessAgent(
        registry=registry,
        planner=planner,
        max_steps=4,
    ).run("Test evidence requirement")

    assert result.status == "no_evidence"
    assert not registry.calls
