import pandas as pd


def _period_summary(df: pd.DataFrame) -> dict:

    if df.empty:
        raise ValueError(
            "No transactions available for the selected period."
        )

    orders = len(df)

    sales_before_refunds = float(
        (
            df["gross_sales"]
            - df["discount_amount"]
        ).sum()
    )

    refunds = float(
        df["refund_amount"].sum()
    )

    return {
        "transactions": int(orders),
        "sales_before_refunds": sales_before_refunds,
        "average_order_value_before_refunds": (
            sales_before_refunds / orders
        ),
        "refund_amount": refunds,
        "net_revenue": float(
            df["net_revenue"].sum()
        ),
        "gross_profit": float(
            df["gross_profit"].sum()
        ),
        "return_rate_pct": float(
            df["returned"].mean() * 100
        ),
    }


def investigate_month(
    df: pd.DataFrame,
    month: str,
    baseline_month: str | None = None,
) -> dict:

    current_period = pd.Period(month, freq="M")

    baseline_period = (
        pd.Period(baseline_month, freq="M")
        if baseline_month
        else current_period - 1
    )

    if baseline_period >= current_period:
        raise ValueError(
            "The baseline must precede the selected month."
        )

    periods = df["date"].dt.to_period("M")

    current_data = df[
        periods == current_period
    ]

    baseline_data = df[
        periods == baseline_period
    ]

    current = _period_summary(current_data)
    baseline = _period_summary(baseline_data)

    previous_orders = baseline["transactions"]
    current_orders = current["transactions"]

    previous_aov = baseline[
        "average_order_value_before_refunds"
    ]

    current_aov = current[
        "average_order_value_before_refunds"
    ]

    # Symmetric two-factor decomposition.
    volume_effect = (
        (current_orders - previous_orders)
        * (previous_aov + current_aov)
        / 2
    )

    order_value_effect = (
        (current_aov - previous_aov)
        * (previous_orders + current_orders)
        / 2
    )

    refund_effect = -(
        current["refund_amount"]
        - baseline["refund_amount"]
    )

    revenue_change = (
        current["net_revenue"]
        - baseline["net_revenue"]
    )

    revenue_change_pct = (
        revenue_change
        / baseline["net_revenue"]
        * 100
        if baseline["net_revenue"] != 0
        else None
    )

    effects = {
        "order_volume_effect": round(volume_effect, 2),
        "average_order_value_effect": round(
            order_value_effect, 2
        ),
        "refund_effect": round(refund_effect, 2),
    }

    rounding_residual = round(
        revenue_change - sum(effects.values()),
        2,
    )

    effects["rounding_residual"] = rounding_residual

    previous_categories = (
        baseline_data.groupby("category")["net_revenue"]
        .sum()
    )

    current_categories = (
        current_data.groupby("category")["net_revenue"]
        .sum()
    )

    category_changes = pd.concat(
        [
            previous_categories.rename("baseline_revenue"),
            current_categories.rename("current_revenue"),
        ],
        axis=1,
    ).fillna(0)

    category_changes["revenue_change"] = (
        category_changes["current_revenue"]
        - category_changes["baseline_revenue"]
    )

    category_changes = (
        category_changes
        .sort_values("revenue_change")
        .round(2)
        .reset_index()
    )

    recommendations = []

    if current_orders < previous_orders:

        recommendations.append({
            "area": "Sales Volume",
            "action": (
                "Investigate declining transaction volume "
                "by region, channel and product category."
            ),
        })

    if (
        current["return_rate_pct"]
        > baseline["return_rate_pct"]
    ):

        recommendations.append({
            "area": "Product Returns",
            "action": (
                "Review products with increased returns "
                "and investigate documented return reasons."
            ),
        })

    if current_aov < previous_aov:

        recommendations.append({
            "area": "Average Order Value",
            "action": (
                "Investigate pricing, discount levels "
                "and product mix."
            ),
        })

    return {
        "month": str(current_period),
        "baseline_month": str(baseline_period),
        "baseline": {
            key: round(value, 2)
            if isinstance(value, float)
            else value
            for key, value in baseline.items()
        },
        "current": {
            key: round(value, 2)
            if isinstance(value, float)
            else value
            for key, value in current.items()
        },
        "revenue_change": round(revenue_change, 2),
        "revenue_change_pct": (
            round(revenue_change_pct, 2)
            if revenue_change_pct is not None
            else None
        ),
        "revenue_decomposition": effects,
        "category_changes": (
            category_changes.to_dict(orient="records")
        ),
        "recommendations": recommendations,
        "methodology": (
            "Revenue changes are decomposed using "
            "order volume, average pre-refund order value "
            "and refunds. This is an accounting attribution, "
            "not proof of underlying causality."
        ),
    }
