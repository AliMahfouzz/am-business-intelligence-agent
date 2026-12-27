import json
from pathlib import Path

from am_business_intelligence_agent.data_loader import (
    load_dataset,
)

from am_business_intelligence_agent.validation import (
    validate_sales_dataset,
)

from am_business_intelligence_agent.anomaly_detection import (
    detect_monthly_anomalies,
)

from am_business_intelligence_agent.investigation import (
    investigate_month,
)


ROOT = Path(__file__).resolve().parents[1]


def main():

    print("=" * 65)
    print("AM INTELLIGENCE - BUSINESS INVESTIGATION")
    print("=" * 65)

    df = validate_sales_dataset(
        load_dataset(
            ROOT / "data" / "samples" / "business_sales.csv"
        )
    )

    anomalies = detect_monthly_anomalies(df)

    print(f"\nDetected anomalies: {len(anomalies)}")

    for item in anomalies:

        print(
            f"\n[{item['severity']}] "
            f"{item['month']} - {item['type']}"
        )

        print(item["message"])

    investigation = investigate_month(
        df,
        "2025-05",
    )

    print("\nMAY BUSINESS INVESTIGATION")

    print(
        json.dumps(
            investigation,
            indent=4,
        )
    )

    decomposition = investigation[
        "revenue_decomposition"
    ]

    assert abs(
        sum(decomposition.values())
        - investigation["revenue_change"]
    ) < 0.01

    print("\nRevenue decomposition verified.")

    assert any(
        item["month"] == "2025-05"
        and item["type"] == "Revenue Decline"
        for item in anomalies
    )

    assert any(
        item["month"] == "2025-05"
        and item["type"] == "High Return Rate"
        for item in anomalies
    )

    print("Expected business anomalies detected.")

    print("\nBusiness investigation completed successfully.")


if __name__ == "__main__":
    main()
