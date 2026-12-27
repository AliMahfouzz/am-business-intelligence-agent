import pandas as pd


def executive_summary(df: pd.DataFrame) -> dict:

    if df.empty:
        raise ValueError("Cannot analyze an empty dataset.")

    revenue = float(df["net_revenue"].sum())
    profit = float(df["gross_profit"].sum())

    return {
        "total_transactions": int(len(df)),
        "total_products": int(df["product"].nunique()),
        "total_categories": int(df["category"].nunique()),
        "total_regions": int(df["region"].nunique()),
        "gross_sales": round(
            float(df["gross_sales"].sum()), 2
        ),
        "total_discounts": round(
            float(df["discount_amount"].sum()), 2
        ),
        "total_refunds": round(
            float(df["refund_amount"].sum()), 2
        ),
        "net_revenue": round(revenue, 2),
        "gross_profit": round(profit, 2),
        "gross_profit_margin_pct": (
            round(profit / revenue * 100, 2)
            if revenue else None
        ),
        "average_order_value": round(
            revenue / len(df), 2
        ),
        "returned_orders": int(df["returned"].sum()),
        "return_rate_pct": round(
            float(df["returned"].mean()) * 100,
            2,
        ),
    }


def monthly_performance(
    df: pd.DataFrame,
) -> pd.DataFrame:

    result = (
        df.assign(
            month=df["date"].dt.to_period("M")
        )
        .groupby("month", as_index=False)
        .agg(
            transactions=("order_id", "count"),
            net_revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            returned_orders=("returned", "sum"),
            total_refunds=("refund_amount", "sum"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )

    result["return_rate_pct"] = (
        result["returned_orders"]
        / result["transactions"]
        * 100
    )

    previous_revenue = result["net_revenue"].shift()

    consecutive_month = (
        result["month"].shift()
        == result["month"] - 1
    )

    valid_previous = (
        consecutive_month
        & previous_revenue.ne(0)
    )

    result["revenue_change_pct"] = (
        (
            result["net_revenue"] - previous_revenue
        )
        / previous_revenue.where(valid_previous)
        * 100
    )

    result["month"] = result["month"].astype(str)

    return result.round(2)


def performance_by(
    df: pd.DataFrame,
    dimension: str,
) -> pd.DataFrame:

    allowed = {
        "product",
        "category",
        "region",
        "channel",
    }

    if dimension not in allowed:
        raise ValueError(
            f"Unsupported dimension: {dimension}"
        )

    result = (
        df.groupby(dimension, as_index=False)
        .agg(
            transactions=("order_id", "count"),
            quantity=("quantity", "sum"),
            net_revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            returned_orders=("returned", "sum"),
        )
    )

    result["return_rate_pct"] = (
        result["returned_orders"]
        / result["transactions"]
        * 100
    )

    return (
        result.sort_values(
            "net_revenue",
            ascending=False,
        )
        .reset_index(drop=True)
        .round(2)
    )
