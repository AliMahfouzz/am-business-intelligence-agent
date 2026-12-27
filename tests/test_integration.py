import json
import runpy
from pathlib import Path

import pandas as pd
import pytest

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

from am_business_intelligence_agent.anomaly_detection import (
    detect_monthly_anomalies,
)

from am_business_intelligence_agent.investigation import (
    investigate_month,
)

from am_business_intelligence_agent.reporting import (
    build_report_data,
    generate_executive_pdf,
)

from am_business_intelligence_agent.tools import (
    ToolCall,
    ToolRegistry,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sample_data():

    generator = runpy.run_path(
        str(PROJECT_ROOT / "scripts/generate_sample_data.py")
    )

    return generator["generate_dataset"]()


@pytest.fixture(scope="module")
def validated_data(sample_data):

    return validate_sales_dataset(
        sample_data.copy(deep=True)
    )


def test_sample_dataset_structure(sample_data):

    assert len(sample_data) == 10000
    assert len(sample_data.columns) == 16
    assert sample_data["order_id"].is_unique


def test_dataset_profile(sample_data):

    profile = profile_dataset(sample_data)

    assert profile["total_records"] == 10000
    assert profile["total_columns"] == 16
    assert profile["missing_values"] == 0
    assert profile["duplicate_rows"] == 0


def test_missing_required_column(sample_data):

    invalid = sample_data.drop(
        columns=["net_revenue"]
    )

    with pytest.raises(ValueError):
        validate_sales_dataset(invalid)


def test_invalid_accounting_identity(sample_data):

    invalid = sample_data.copy(deep=True)

    invalid.loc[0, "gross_profit"] += 100

    with pytest.raises(ValueError):
        validate_sales_dataset(invalid)


def test_csv_excel_consistency(sample_data, tmp_path):

    subset = sample_data.head(100)

    csv_path = tmp_path / "sales.csv"
    excel_path = tmp_path / "sales.xlsx"

    subset.to_csv(csv_path, index=False)

    subset.to_excel(
        excel_path,
        index=False,
        engine="openpyxl",
    )

    csv_data = validate_sales_dataset(
        load_dataset(csv_path)
    )

    excel_data = validate_sales_dataset(
        load_dataset(excel_path)
    )

    pd.testing.assert_frame_equal(
        csv_data.reset_index(drop=True),
        excel_data.reset_index(drop=True),
        check_dtype=False,
    )


def test_executive_summary(validated_data):

    summary = executive_summary(validated_data)

    assert summary["total_transactions"] == 10000
    assert summary["total_products"] == 10

    assert summary["net_revenue"] == pytest.approx(
        5778998.70
    )

    assert summary["gross_profit"] == pytest.approx(
        1819903.70
    )


def test_revenue_reconciliation(validated_data):

    summary = executive_summary(validated_data)

    expected = (
        summary["gross_sales"]
        - summary["total_discounts"]
        - summary["total_refunds"]
    )

    assert summary["net_revenue"] == pytest.approx(expected)


def test_gross_profit_margin(validated_data):

    summary = executive_summary(validated_data)

    expected = (
        summary["gross_profit"]
        / summary["net_revenue"]
        * 100
    )

    assert summary["gross_profit_margin_pct"] == pytest.approx(
        round(expected, 2)
    )


def test_monthly_revenue_reconciliation(validated_data):

    monthly = monthly_performance(validated_data)

    summary = executive_summary(validated_data)

    assert len(monthly) == 12

    assert monthly["net_revenue"].sum() == pytest.approx(
        summary["net_revenue"]
    )


def test_highest_revenue_month(validated_data):

    monthly = monthly_performance(validated_data)

    best = monthly.loc[
        monthly["net_revenue"].idxmax()
    ]

    assert best["month"] == "2025-08"

    assert best["net_revenue"] == pytest.approx(
        539963.65
    )


def test_product_performance(validated_data):

    products = performance_by(
        validated_data,
        "product",
    )

    best = products.loc[
        products["net_revenue"].idxmax()
    ]

    assert best["product"] == "Laptop"
    assert best["net_revenue"] == pytest.approx(
        2322965.00
    )


def test_expected_anomalies(validated_data):

    anomalies = detect_monthly_anomalies(
        validated_data
    )

    assert len(anomalies) == 4

    high = [
        item for item in anomalies
        if item["severity"] == "High"
    ]

    assert len(high) == 3

    assert all(
        item["month"] == "2025-05"
        for item in high
    )


def test_may_business_investigation(validated_data):

    result = investigate_month(
        validated_data,
        "2025-05",
    )

    assert result["baseline_month"] == "2025-04"

    assert result["revenue_change"] == pytest.approx(
        -257821.95
    )

    assert result["baseline"]["transactions"] == 920
    assert result["current"]["transactions"] == 520


def test_revenue_decomposition(validated_data):

    result = investigate_month(
        validated_data,
        "2025-05",
    )

    decomposition = result["revenue_decomposition"]

    assert sum(decomposition.values()) == pytest.approx(
        result["revenue_change"],
        abs=0.01,
    )


def test_unknown_tool_rejected(validated_data):

    registry = ToolRegistry(validated_data)

    result = registry.execute(
        ToolCall(
            name="unknown_tool",
            arguments={},
        )
    )

    assert not result.success


def test_invalid_tool_arguments_rejected(validated_data):

    registry = ToolRegistry(validated_data)

    result = registry.execute(
        ToolCall(
            name="get_dimension_performance",
            arguments={"dimension": "invalid_dimension"},
        )
    )

    assert not result.success


@pytest.fixture(scope="module")
def report(validated_data):

    return build_report_data(
        validated_data,
        dataset_name="business_sales.csv",
        month="2025-05",
        is_synthetic=True,
    )


def test_report_json_serialization(report):

    serialized = json.dumps(
        report,
        allow_nan=False,
    )

    restored = json.loads(serialized)

    assert restored["synthetic_data"] is True
    assert restored["summary"]["total_transactions"] == 10000
    assert len(restored["monthly_performance"]) == 12
    assert len(restored["anomalies"]) == 4


def test_report_investigation(report):

    investigation = report["investigation"]

    assert investigation["month"] == "2025-05"

    assert investigation["revenue_change"] == pytest.approx(
        -257821.95
    )


def test_pdf_report_generation(report):

    pdf = generate_executive_pdf(report)

    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF")
    assert pdf.rstrip().endswith(b"%%EOF")
    assert len(pdf) > 1000
