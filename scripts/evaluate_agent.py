import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import pandas as pd

from am_business_intelligence_agent.agent import BusinessAgent
from am_business_intelligence_agent.ollama_planner import OllamaPlanner
from am_business_intelligence_agent.tools import ToolRegistry
from am_business_intelligence_agent.direct_answers import (
    uses_verified_answer,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "samples"
    / "business_sales.csv"
)

REPORTS_DIR = PROJECT_ROOT / "reports"

MODEL = "qwen3:4b"


CASES = [
    {
        "id": "investigation",
        "question": (
            "Why did revenue decrease in May 2025?"
        ),
        "expected_tool": "investigate_month",
        "expected_arguments": {
            "month": "2025-05",
        },
        "review_targets": [
            "Revenue decline: $257,821.95",
            "Revenue decline: 49.78%",
            "400 fewer transactions",
            "May return rate: 19.81%",
        ],
    },
    {
        "id": "product_performance",
        "question": (
            "Which product generates the highest "
            "net revenue, and what is its revenue?"
        ),
        "expected_tool": "get_dimension_performance",
        "expected_arguments": {
            "dimension": "product",
        },
        "review_targets": [
            "Laptop",
            "Net revenue: $2,322,965.00",
        ],
    },
    {
        "id": "anomaly_detection",
        "question": (
            "Identify the most significant monthly "
            "business anomalies."
        ),
        "expected_tool": "detect_anomalies",
        "expected_arguments": {},
        "review_targets": [
            "4 detected alerts",
            "3 high-priority alerts in May",
            "December revenue decline: 27.84%",
        ],
    },
    {
        "id": "executive_summary",
        "question": (
            "Give me an executive business summary "
            "including total transactions, net revenue, "
            "gross profit and profit margin."
        ),
        "expected_tool": "get_executive_summary",
        "expected_arguments": {},
        "review_targets": [
            "10,000 transactions",
            "Net revenue: $5,778,998.70",
            "Gross profit: $1,819,903.70",
            "Gross profit margin: 31.49%",
        ],
    },
    {
        "id": "data_profile",
        "question": (
            "How many records and columns are in the "
            "dataset? Are there missing values or "
            "duplicate rows?"
        ),
        "expected_tool": "get_data_profile",
        "expected_arguments": {},
        "review_targets": [
            "10,000 records",
            "16 columns",
            "0 missing values",
            "0 duplicate rows",
        ],
    },
    {
        "id": "monthly_performance",
        "question": (
            "Which month generated the highest "
            "net revenue during 2025?"
        ),
        "expected_tool": "get_monthly_performance",
        "expected_arguments": {},
        "review_targets": [
            "August 2025",
            "Net revenue: $539,963.65",
        ],
    },
]


def evaluate_case(agent, case):

    start = perf_counter()

    result = agent.run(case["question"])

    elapsed = perf_counter() - start

    matching_calls = [
        item
        for item in result.trace
        if (
            item.success
            and item.name == case["expected_tool"]
            and all(
                item.arguments.get(key) == value
                for key, value in
                case["expected_arguments"].items()
            )
        )
    ]

    routing_passed = (
        result.status == "completed"
        and bool(matching_calls)
    )

    return {
        "id": case["id"],
        "question": case["question"],
        "expected_tool": case["expected_tool"],
        "expected_arguments": case["expected_arguments"],
        "status": result.status,
        "routing_passed": routing_passed,
        "tool_selection_passed": bool(matching_calls),
        "verified_format_used": uses_verified_answer(
            case["question"],
            result.trace,
            result.answer,
        ),
        "execution_time": round(elapsed, 2),
        "tool_calls": len(result.trace),
        "trace": [
            {
                "name": item.name,
                "arguments": item.arguments,
                "success": item.success,
                "error": item.error,
                "elapsed_ms": item.elapsed_ms,
            }
            for item in result.trace
        ],
        "answer": result.answer,
        "review_targets": case["review_targets"],
        "answer_accuracy": "pending_manual_review",
    }


def main():

    print("=" * 65)
    print("AM INTELLIGENCE - AI AGENT EVALUATION")
    print("=" * 65)

    df = pd.read_csv(DATASET_PATH)

    registry = ToolRegistry(df)

    planner = OllamaPlanner(model=MODEL)

    agent = BusinessAgent(
        registry=registry,
        planner=planner,
        max_steps=4,
    )

    results = []

    print(f"\nModel: {MODEL}")
    print(f"Dataset records: {len(df):,}")
    print(f"Evaluation cases: {len(CASES)}")

    for index, case in enumerate(CASES, start=1):

        print("\n" + "=" * 65)

        print(
            f"CASE {index}/{len(CASES)}: "
            f"{case['id']}",
            flush=True,
        )

        print(f"Question: {case['question']}")
        print(f"Expected tool: {case['expected_tool']}")

        try:

            result = evaluate_case(agent, case)

        except Exception as exc:

            result = {
                "id": case["id"],
                "question": case["question"],
                "expected_tool": case["expected_tool"],
                "routing_passed": False,
                "status": "error",
                "execution_time": None,
                "tool_calls": 0,
                "trace": [],
                "answer": str(exc),
                "review_targets": case["review_targets"],
                "answer_accuracy": "not_evaluated",
            }

        results.append(result)

        print(f"\nStatus: {result['status']}")
        print(f"Routing passed: {result['routing_passed']}")
        print(f"Execution time: {result['execution_time']}s")

        print("\nTool calls:")

        for item in result["trace"]:

            print(
                f"- {item['name']} | "
                f"Success: {item['success']} | "
                f"Arguments: {item['arguments']}"
            )

        print("\nAI ANSWER")
        print(result["answer"])

        print("\nEXPECTED EVIDENCE")

        for target in result["review_targets"]:

            print(f"- {target}")

    passed = sum(
        item["routing_passed"]
        for item in results
    )

    total = len(results)

    selected = sum(
        item.get("tool_selection_passed", False)
        for item in results
    )

    completed = sum(
        item["status"] == "completed"
        for item in results
    )

    verified = sum(
        item.get("verified_format_used", False)
        for item in results
    )

    redundant_calls = 0

    for item in results:

        seen = set()

        for call in item["trace"]:

            if not call["success"]:
                continue

            fingerprint = json.dumps(
                [call["name"], call["arguments"]],
                sort_keys=True,
            )

            if fingerprint in seen:
                redundant_calls += 1

            seen.add(fingerprint)


    times = [
        item["execution_time"]
        for item in results
        if item["execution_time"] is not None
    ]

    report = {
        "model": MODEL,
        "dataset": DATASET_PATH.name,
        "dataset_records": len(df),
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_cases": total,
        "tool_selection_cases_passed": selected,
        "tool_selection_pct": round(selected / total * 100, 2),
        "completed_cases": completed,
        "completion_pct": round(completed / total * 100, 2),
        "verified_format_cases": verified,
        "redundant_tool_calls": redundant_calls,
        "routing_cases_passed": passed,
        "routing_cases_failed": total - passed,
        "routing_success_pct": round(
            passed / total * 100,
            2,
        ),
        "average_execution_time": (
            round(sum(times) / len(times), 2)
            if times
            else None
        ),
        "answer_accuracy": "pending_manual_review",
        "results": results,
    }

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = REPORTS_DIR / "agent_evaluation.json"

    output.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)

    print(f"Correct tool selection: {selected}/{total}")
    print(f"Completed answers: {completed}/{total}")
    print(f"Verified answer formats: {verified}/{total}")
    print(f"Redundant tool calls: {redundant_calls}")
    print(f"Completed with correct tool: {passed}/{total}")

    print(
        f"Tool-routing success: "
        f"{report['routing_success_pct']:.2f}%"
    )

    print(
        f"Average execution time: "
        f"{report['average_execution_time']}s"
    )

    print("Answer accuracy: pending manual review")

    print(f"\nReport saved to: {output}")


if __name__ == "__main__":
    main()
