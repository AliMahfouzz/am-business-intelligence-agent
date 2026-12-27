from pathlib import Path
from calendar import monthrange

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "samples"

RANDOM_SEED = 42
YEAR = 2025

PRODUCTS = [
    ("Laptop", "Electronics", 850, 610),
    ("Monitor", "Electronics", 220, 145),
    ("Keyboard", "Accessories", 65, 30),
    ("Mouse", "Accessories", 35, 15),
    ("Headphones", "Electronics", 120, 65),
    ("Office Chair", "Furniture", 250, 155),
    ("Office Desk", "Furniture", 350, 220),
    ("Notebook", "Office Supplies", 12, 5),
    ("Printer", "Electronics", 180, 110),
    ("Backpack", "Accessories", 55, 25),
]

MONTHLY_TRANSACTIONS = [
    850, 800, 900, 920,
    520, 850, 890, 910,
    850, 900, 880, 730,
]

REGIONS = [
    "North",
    "South",
    "East",
    "West",
    "Central",
]

CHANNELS = [
    "Online",
    "Retail Store",
    "Wholesale",
]


def generate_dataset() -> pd.DataFrame:

    rng = np.random.default_rng(RANDOM_SEED)

    records = []
    order_number = 1

    for month, transaction_count in enumerate(
        MONTHLY_TRANSACTIONS,
        start=1,
    ):

        days = monthrange(YEAR, month)[1]

        for _ in range(transaction_count):

            product, category, price, cost = PRODUCTS[
                int(rng.integers(0, len(PRODUCTS)))
            ]

            units = int(rng.integers(1, 6))

            discount = int(
                rng.choice(
                    [0, 5, 10, 15, 20],
                    p=[0.40, 0.25, 0.20, 0.10, 0.05],
                )
            )

            # Simulated business issue in May.
            return_probability = 0.22 if month == 5 else 0.05

            returned = bool(
                rng.random() < return_probability
            )

            gross_cents = units * price * 100

            discount_cents = (
                gross_cents * discount + 50
            ) // 100

            sales_cents = gross_cents - discount_cents

            refund_cents = (
                sales_cents if returned else 0
            )

            revenue_cents = sales_cents - refund_cents

            # Returned merchandise is assumed to be restocked.
            cogs_cents = (
                0 if returned else units * cost * 100
            )

            profit_cents = revenue_cents - cogs_cents

            records.append({
                "order_id": f"ORD-{order_number:06d}",
                "date": pd.Timestamp(
                    year=YEAR,
                    month=month,
                    day=int(rng.integers(1, days + 1)),
                ),
                "product": product,
                "category": category,
                "region": str(rng.choice(REGIONS)),
                "channel": str(rng.choice(CHANNELS)),
                "quantity": units,
                "unit_price": float(price),
                "discount_pct": discount,
                "gross_sales": gross_cents / 100,
                "discount_amount": discount_cents / 100,
                "returned": returned,
                "refund_amount": refund_cents / 100,
                "net_revenue": revenue_cents / 100,
                "cost_of_goods_sold": cogs_cents / 100,
                "gross_profit": profit_cents / 100,
            })

            order_number += 1

    return (
        pd.DataFrame(records)
        .sort_values(["date", "order_id"])
        .reset_index(drop=True)
    )


def main() -> None:

    print("=" * 65)
    print("AM INTELLIGENCE - BUSINESS DATA GENERATOR")
    print("=" * 65)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = generate_dataset()

    csv_path = OUTPUT_DIR / "business_sales.csv"
    excel_path = OUTPUT_DIR / "business_sales.xlsx"

    df.to_csv(csv_path, index=False)

    df.to_excel(
        excel_path,
        index=False,
        engine="openpyxl",
    )

    print(f"\nGenerated transactions: {len(df):,}")
    print(f"Products: {df['product'].nunique()}")
    print(f"Categories: {df['category'].nunique()}")
    print(f"Regions: {df['region'].nunique()}")

    print("\nBusiness metrics:")

    print(
        f"Net revenue: "
        f"${df['net_revenue'].sum():,.2f}"
    )

    print(
        f"Gross profit: "
        f"${df['gross_profit'].sum():,.2f}"
    )

    print(
        f"Order return rate: "
        f"{df['returned'].mean():.2%}"
    )

    monthly = (
        df.assign(month=df["date"].dt.strftime("%Y-%m"))
        .groupby("month")
        .agg(
            transactions=("order_id", "count"),
            revenue=("net_revenue", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rate=("returned", "mean"),
        )
    )

    print("\nMonthly performance:")
    print(monthly.round(4).to_string())

    print("\nSaved files:")
    print(csv_path)
    print(excel_path)

    print("\nDataset generated successfully.")


if __name__ == "__main__":
    main()
