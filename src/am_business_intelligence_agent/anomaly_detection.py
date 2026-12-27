from dataclasses import dataclass

import pandas as pd

from .analytics import monthly_performance


@dataclass(frozen=True)
class AnomalyThresholds:

    revenue_decline_pct: float = 25.0
    order_decline_pct: float = 25.0
    high_return_rate_pct: float = 10.0
    minimum_transactions: int = 30

    severe_revenue_decline_pct: float = 40.0
    severe_order_decline_pct: float = 40.0
    severe_return_rate_pct: float = 15.0


def detect_monthly_anomalies(
    df: pd.DataFrame,
    thresholds: AnomalyThresholds | None = None,
) -> list[dict]:

    config = thresholds or AnomalyThresholds()

    monthly = monthly_performance(df)

    anomalies = []

    for index, row in monthly.iterrows():

        month = row["month"]
        transactions = int(row["transactions"])

        previous = None

        if index > 0:

            candidate = monthly.iloc[index - 1]

            if (
                pd.Period(month, freq="M")
                - 1
                == pd.Period(candidate["month"], freq="M")
            ):
                previous = candidate

        if previous is not None:

            previous_revenue = float(
                previous["net_revenue"]
            )

            current_revenue = float(
                row["net_revenue"]
            )

            if previous_revenue > 0:

                revenue_change = (
                    (current_revenue - previous_revenue)
                    / previous_revenue
                    * 100
                )

                if revenue_change <= -config.revenue_decline_pct:

                    severity = (
                        "High"
                        if revenue_change <=
                        -config.severe_revenue_decline_pct
                        else "Medium"
                    )

                    anomalies.append({
                        "month": month,
                        "type": "Revenue Decline",
                        "severity": severity,
                        "metric": "net_revenue",
                        "previous_value": previous_revenue,
                        "current_value": current_revenue,
                        "change_pct": round(revenue_change, 2),
                        "message": (
                            f"Net revenue decreased by "
                            f"{abs(revenue_change):.2f}%."
                        ),
                    })

            previous_transactions = int(
                previous["transactions"]
            )

            if previous_transactions > 0:

                order_change = (
                    (transactions - previous_transactions)
                    / previous_transactions
                    * 100
                )

                if order_change <= -config.order_decline_pct:

                    severity = (
                        "High"
                        if order_change <=
                        -config.severe_order_decline_pct
                        else "Medium"
                    )

                    anomalies.append({
                        "month": month,
                        "type": "Order Volume Decline",
                        "severity": severity,
                        "metric": "transactions",
                        "previous_value": previous_transactions,
                        "current_value": transactions,
                        "change_pct": round(order_change, 2),
                        "message": (
                            f"Order volume decreased by "
                            f"{abs(order_change):.2f}%."
                        ),
                    })

        return_rate = float(
            row["return_rate_pct"]
        )

        if (
            transactions >= config.minimum_transactions
            and return_rate >= config.high_return_rate_pct
        ):

            severity = (
                "High"
                if return_rate >= config.severe_return_rate_pct
                else "Medium"
            )

            previous_rate = (
                float(previous["return_rate_pct"])
                if previous is not None
                else None
            )

            anomalies.append({
                "month": month,
                "type": "High Return Rate",
                "severity": severity,
                "metric": "return_rate_pct",
                "previous_value": previous_rate,
                "current_value": return_rate,
                "change_percentage_points": (
                    round(return_rate - previous_rate, 2)
                    if previous_rate is not None
                    else None
                ),
                "supporting_transactions": transactions,
                "returned_orders": int(
                    row["returned_orders"]
                ),
                "message": (
                    f"Return rate reached "
                    f"{return_rate:.2f}%."
                ),
            })

    severity_order = {
        "High": 0,
        "Medium": 1,
    }

    return sorted(
        anomalies,
        key=lambda item: (
            severity_order[item["severity"]],
            item["month"],
            item["type"],
        ),
    )
