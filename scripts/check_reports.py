from pathlib import Path

from am_business_intelligence_agent.data_loader import (
    load_dataset,
)

from am_business_intelligence_agent.reporting import (
    build_report_data,
    generate_executive_pdf,
)


ROOT = Path(__file__).resolve().parents[1]

df = load_dataset(
    ROOT / "data" / "samples" / "business_sales.csv"
)

report = build_report_data(
    df,
    dataset_name="Synthetic Business Sales",
    month="2025-05",
    is_synthetic=True,
)

pdf = generate_executive_pdf(report)

assert pdf.startswith(b"%PDF-")

output = ROOT / "reports" / "am_executive_report.pdf"

output.parent.mkdir(
    parents=True,
    exist_ok=True,
)

output.write_bytes(pdf)

print("PDF generation successful.")
print(f"Report size: {len(pdf):,} bytes")
print(f"Output: {output}")
