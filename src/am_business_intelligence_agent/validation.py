import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "order_id",
    "date",
    "product",
    "category",
    "region",
    "channel",
    "quantity",
    "unit_price",
    "discount_pct",
    "gross_sales",
    "discount_amount",
    "returned",
    "refund_amount",
    "net_revenue",
    "cost_of_goods_sold",
    "gross_profit",
}

NUMERIC_COLUMNS = [
    "quantity",
    "unit_price",
    "discount_pct",
    "gross_sales",
    "discount_amount",
    "refund_amount",
    "net_revenue",
    "cost_of_goods_sold",
    "gross_profit",
]

TEXT_COLUMNS = [
    "order_id",
    "product",
    "category",
    "region",
    "channel",
]


def validate_sales_dataset(
    df: pd.DataFrame,
) -> pd.DataFrame:

    result = df.copy()

    if result.empty:
        raise ValueError("The dataset is empty.")

    missing = REQUIRED_COLUMNS - set(result.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if result[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError(
            "Required columns contain missing values."
        )

    for column in TEXT_COLUMNS:

        result[column] = (
            result[column].astype(str).str.strip()
        )

        if result[column].eq("").any():
            raise ValueError(
                f"Empty values in column: {column}"
            )

    if result["order_id"].duplicated().any():
        raise ValueError("Duplicate order IDs detected.")

    result["date"] = pd.to_datetime(
        result["date"],
        errors="raise",
    )

    if result["date"].isna().any():
        raise ValueError("Invalid dates detected.")

    for column in NUMERIC_COLUMNS:

        result[column] = pd.to_numeric(
            result[column],
            errors="raise",
        )

        if not np.isfinite(
            result[column].to_numpy(dtype=float)
        ).all():
            raise ValueError(
                f"Invalid numeric values in {column}."
            )

    if (
        (result["quantity"] <= 0)
        | (result["quantity"] % 1 != 0)
    ).any():
        raise ValueError(
            "Quantity must be a positive integer."
        )

    if not result["discount_pct"].between(0, 100).all():
        raise ValueError("Invalid discount percentage.")

    money_columns = [
        "unit_price",
        "gross_sales",
        "discount_amount",
        "refund_amount",
        "net_revenue",
        "cost_of_goods_sold",
    ]

    if result[money_columns].lt(0).any().any():
        raise ValueError("Negative monetary values detected.")

    returned = (
        result["returned"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map({
            "true": True,
            "false": False,
            "1": True,
            "0": False,
        })
    )

    if returned.isna().any():
        raise ValueError("Invalid returned values.")

    result["returned"] = returned.astype(bool)

    checks = {
        "gross_sales": (
            result["quantity"]
            * result["unit_price"]
        ),
        "discount_amount": (
            result["gross_sales"]
            * result["discount_pct"]
            / 100
        ),
        "net_revenue": (
            result["gross_sales"]
            - result["discount_amount"]
            - result["refund_amount"]
        ),
        "gross_profit": (
            result["net_revenue"]
            - result["cost_of_goods_sold"]
        ),
    }

    for column, expected in checks.items():

        if not np.allclose(
            result[column],
            expected,
            rtol=0,
            atol=0.011,
        ):
            raise ValueError(
                f"Inconsistent calculations in {column}."
            )

    return result.reset_index(drop=True)
