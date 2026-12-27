from pathlib import Path
from time import perf_counter

import pandas as pd

from am_business_intelligence_agent.agent import BusinessAgent
from am_business_intelligence_agent.tools import ToolRegistry
from am_business_intelligence_agent.ollama_planner import OllamaPlanner


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "samples"
    / "business_sales.csv"
)


def main() -> None:

    print("=" * 65)
    print("AM INTELLIGENCE - LIVE AI AGENT VERIFICATION")
    print("=" * 65)

    df = pd.read_csv(DATASET_PATH)

    registry = ToolRegistry(df)

    planner = OllamaPlanner(
        model="qwen3:4b",
    )

    agent = BusinessAgent(
        registry=registry,
        planner=planner,
        max_steps=4,
    )

    question = "Why did revenue decrease in May 2025?"

    print("\nMODEL")
    print(planner.model)

    print("\nQUESTION")
    print(question)

    print("\nAnalyzing business data...")

    start = perf_counter()

    result = agent.run(question)

    elapsed = perf_counter() - start

    print("\nSTATUS")
    print(result.status)

    print("\nEXECUTION TRACE")

    for index, item in enumerate(
        result.trace,
        start=1,
    ):

        print(
            f"{index}. {item.name} | "
            f"Success: {item.success} | "
            f"Time: {item.elapsed_ms:.2f} ms"
        )

        print(f"Arguments: {item.arguments}")

        if item.error:
            print(f"Error: {item.error}")

    print("\nFINAL AI ANSWER")
    print(result.answer)

    print("\nPERFORMANCE")
    print(f"Total execution time: {elapsed:.2f} seconds")
    print(f"Tool calls: {len(result.trace)}")

    assert result.status == "completed", result.answer

    successful_investigations = [
        item
        for item in result.trace
        if item.success
        and item.name == "investigate_month"
        and item.arguments.get("month") == "2025-05"
    ]

    assert successful_investigations, (
        "No successful May investigation was executed."
    )

    print("\nLive agent execution checks passed.")
    print("Review the final answer against the calculated evidence.")

    print("=" * 65)


if __name__ == "__main__":
    main()
