from pathlib import Path
import json

import pandas as pd

from am_business_intelligence_agent.data_loader import (
    load_dataset,
    profile_dataset,
)

from am_business_intelligence_agent.validation import (
    validate_sales_dataset,
)

from am_business_intelligence_agent.analytics import (
    executive_summary,
    monthly_performance,
    performance_by,
)


ROOT = Path(__file__).resolve().parents[1]


def main():

    print("=" * 65)
    print("AM INTELLIGENCE - ANALYTICS VERIFICATION")
    print("=" * 65)

    csv_path = (
        ROOT / "data" / "samples" / "business_sales.csv"
    )

    excel_path = (
        ROOT / "data" / "samples" / "business_sales.xlsx"
    )

    csv_data = load_dataset(csv_path)
    excel_data = load_dataset(excel_path)

    print("\nCSV loaded successfully.")
    print("Excel loaded successfully.")

    print("\nDATA PROFILE")

    profile = profile_dataset(csv_data)

    print(json.dumps(profile, indent=4))

    df = validate_sales_dataset(csv_data)

    excel_data = validate_sales_dataset(excel_data)

    pd.testing.assert_frame_equal(
        df,
        excel_data,
        check_dtype=False,
        check_exact=False,
        rtol=0,
        atol=1e-8,
    )

    print("\nBusiness validation passed.")
    print("CSV and Excel consistency check passed.")

    print("\nEXECUTIVE SUMMARY")

    print(
        json.dumps(
            executive_summary(df),
            indent=4,
        )
    )

    print("\nMONTHLY PERFORMANCE")

    print(
        monthly_performance(df)
        .to_string(index=False)
    )

    for dimension in [
        "product",
        "category",
        "region",
        "channel",
    ]:

        print(f"\nPERFORMANCE BY {dimension.upper()}")

        print(
            performance_by(df, dimension)
            .to_string(index=False)
        )

    print("\n" + "=" * 65)
    print("ALL ANALYTICAL COMPONENTS VERIFIED")
    print("=" * 65)


if __name__ == "__main__":
    main()
