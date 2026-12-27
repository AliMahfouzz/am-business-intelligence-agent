from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape
import json

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.graphics.shapes import (
    Drawing,
    Line,
    Circle,
    String,
)

from .validation import validate_sales_dataset

from .analytics import (
    executive_summary,
    monthly_performance,
)

from .anomaly_detection import (
    detect_monthly_anomalies,
)

from .investigation import investigate_month


NAVY = colors.HexColor("#163B77")
BLUE = colors.HexColor("#2563EB")
GREEN = colors.HexColor("#16A34A")
RED = colors.HexColor("#DC2626")
OFFWHITE = colors.HexColor("#F7F5EF")
BORDER = colors.HexColor("#DFE5EF")
TEXT = colors.HexColor("#172B4D")


def money(value):

    if value is None:
        return "N/A"

    if value < 0:
        return f"-${abs(value):,.2f}"

    return f"${value:,.2f}"


def percent(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def build_report_data(
    df: pd.DataFrame,
    dataset_name: str,
    month: str | None = None,
    is_synthetic: bool = False,
) -> dict:

    df = validate_sales_dataset(df)

    summary = executive_summary(df)

    monthly = monthly_performance(df)

    anomalies = detect_monthly_anomalies(df)

    investigation = (
        investigate_month(df, month)
        if month is not None
        else None
    )

    return {
        "dataset": dataset_name,
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),
        "period_start": str(
            df["date"].min().date()
        ),
        "period_end": str(
            df["date"].max().date()
        ),
        "synthetic_data": is_synthetic,
        "summary": summary,
        "monthly_performance": json.loads(
            monthly.to_json(
                orient="records"
            )
        ),
        "anomalies": anomalies,
        "investigation": investigation,
    }


def _styles():

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="AMTitle",
        fontName="Helvetica-Bold",
        fontSize=23,
        leading=27,
        textColor=NAVY,
        spaceAfter=12,
    ))

    styles.add(ParagraphStyle(
        name="AMHeading",
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=10,
    ))

    styles.add(ParagraphStyle(
        name="AMBody",
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=TEXT,
        spaceAfter=7,
    ))

    styles.add(ParagraphStyle(
        name="AMCell",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=TEXT,
    ))

    styles.add(ParagraphStyle(
        name="AMTableHeader",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.white,
    ))

    return styles


def _paragraph(value, style):

    return Paragraph(
        escape(str(value)),
        style,
    )


def _table(headers, rows, widths, styles):

    content = [
        [
            _paragraph(
                value,
                styles["AMTableHeader"],
            )
            for value in headers
        ]
    ]

    content.extend(
        [
            _paragraph(
                value,
                styles["AMCell"],
            )
            for value in row
        ]
        for row in rows
    )

    table = Table(
        content,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            OFFWHITE,
        ]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
    ]))

    return table


def _revenue_chart(monthly):

    rows = monthly[-12:]

    chart = Drawing(
        500,
        220,
    )

    left = 65
    right = 485
    bottom = 36
    top = 185

    all_values = [
        float(row[key])
        for row in rows
        for key in ["net_revenue", "gross_profit"]
    ]

    low = min([0.0] + all_values)
    high = max([1.0] + all_values)

    def y(value):

        return (
            bottom
            + (value - low)
            / (high - low)
            * (top - bottom)
        )

    def x(index):

        return (
            left
            + index
            * (right - left)
            / max(len(rows) - 1, 1)
        )

    for index in range(5):

        value = low + (
            high - low
        ) * index / 4

        position = y(value)

        chart.add(Line(
            left,
            position,
            right,
            position,
            strokeColor=BORDER,
            strokeWidth=0.6,
        ))

        label = (
            f"${value / 1000:,.0f}k"
            if high >= 1000
            else money(value)
        )

        chart.add(String(
            left - 6,
            position - 3,
            label,
            fontSize=8,
            textAnchor="end",
            fillColor=TEXT,
        ))

    for metric, color in [
        ("net_revenue", BLUE),
        ("gross_profit", GREEN),
    ]:

        points = [
            (x(index), y(float(row[metric])))
            for index, row in enumerate(rows)
        ]

        for first, second in zip(
            points,
            points[1:],
        ):

            chart.add(Line(
                first[0],
                first[1],
                second[0],
                second[1],
                strokeColor=color,
                strokeWidth=1.8,
            ))

        for px, py in points:

            chart.add(Circle(
                px,
                py,
                2.5,
                fillColor=color,
                strokeColor=color,
            ))

    for index, row in enumerate(rows):

        chart.add(String(
            x(index),
            22,
            row["month"],
            fontSize=7,
            textAnchor="middle",
            fillColor=TEXT,
        ))

    chart.add(String(
        100,
        5,
        "Net revenue",
        fontSize=9,
        fillColor=BLUE,
    ))

    chart.add(String(
        265,
        5,
        "Gross profit",
        fontSize=9,
        fillColor=GREEN,
    ))

    return chart


def _page_footer(canvas, doc):

    width, height = A4

    canvas.setStrokeColor(BORDER)

    canvas.line(
        45,
        40,
        width - 45,
        40,
    )

    canvas.setFont(
        "Helvetica",
        8,
    )

    canvas.setFillColor(NAVY)

    canvas.drawString(
        45,
        25,
        "AM Intelligence | Executive Business Report",
    )

    canvas.drawRightString(
        width - 45,
        25,
        f"Page {doc.page}",
    )


def generate_executive_pdf(
    report: dict,
) -> bytes:

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=43,
        bottomMargin=55,
        title="AM Intelligence - Business Performance",
        author="AM Intelligence",
    )

    styles = _styles()

    story = []

    def body(text):

        story.append(
            _paragraph(
                text,
                styles["AMBody"],
            )
        )

    def heading(text):

        story.append(
            _paragraph(
                text,
                styles["AMHeading"],
            )
        )

    summary = report["summary"]

    # PAGE 1 - EXECUTIVE OVERVIEW

    story.append(Paragraph(
        "AM INTELLIGENCE",
        styles["AMTitle"],
    ))

    heading("Executive Business Performance Report")

    body(
        f"Dataset: {report['dataset']}"
    )

    body(
        f"Reporting period: {report['period_start']} "
        f"to {report['period_end']}"
    )

    body(
        f"Generated: {report['generated_at_utc']}"
    )

    if report["synthetic_data"]:

        body(
            "This report is based on synthetic "
            "demonstration data."
        )

    heading("Key performance indicators")

    story.append(_table(
        ["Metric", "Value"],
        [
            ["Transactions", f"{summary['total_transactions']:,}"],
            ["Gross sales", money(summary["gross_sales"])],
            ["Total discounts", money(summary["total_discounts"])],
            ["Total refunds", money(summary["total_refunds"])],
            ["Net revenue", money(summary["net_revenue"])],
            ["Gross profit", money(summary["gross_profit"])],
            [
                "Gross profit margin",
                percent(summary["gross_profit_margin_pct"]),
            ],
            [
                "Order return rate",
                percent(summary["return_rate_pct"]),
            ],
        ],
        [245, 255],
        styles,
    ))

    heading("Revenue and profitability trends")

    story.append(
        _revenue_chart(
            report["monthly_performance"]
        )
    )

    body("Chart displays up to the latest 12 months.")

    # PAGE 2 - BUSINESS ALERTS

    story.append(PageBreak())

    heading("Business alerts and risk monitoring")

    anomalies = report["anomalies"]

    high_priority = sum(
        item["severity"] == "High"
        for item in anomalies
    )

    body(
        f"Detected alerts: {len(anomalies)}. "
        f"High-priority alerts: {high_priority}."
    )

    if anomalies:

        story.append(_table(
            [
                "Month",
                "Priority",
                "Business signal",
                "Finding",
            ],
            [
                [
                    item["month"],
                    item["severity"],
                    item["type"],
                    item["message"],
                ]
                for item in anomalies[:12]
            ],
            [60, 60, 125, 255],
            styles,
        ))

        if len(anomalies) > 12:

            body(
                "Only the first 12 prioritized alerts "
                "are shown. Export the JSON report "
                "for the complete list."
            )

    else:

        body(
            "No anomalies were detected "
            "using the configured thresholds."
        )

    heading("Interpretation")

    body(
        "Alerts are generated using configurable "
        "business rules. They identify investigation "
        "priorities rather than proven business risks."
    )

    # PAGE 3 - SELECTED INVESTIGATION

    investigation = report["investigation"]

    if investigation is not None:

        story.append(PageBreak())

        heading(
            f"Revenue investigation: "
            f"{investigation['month']}"
        )

        baseline = investigation["baseline"]
        current = investigation["current"]

        body(
            f"Baseline month: "
            f"{investigation['baseline_month']}"
        )

        body(
            f"Revenue change: "
            f"{money(investigation['revenue_change'])} "
            f"({percent(investigation['revenue_change_pct'])})."
        )

        story.append(_table(
            [
                "Metric",
                "Baseline",
                "Current",
            ],
            [
                [
                    "Net revenue",
                    money(baseline["net_revenue"]),
                    money(current["net_revenue"]),
                ],
                [
                    "Orders",
                    baseline["transactions"],
                    current["transactions"],
                ],
                [
                    "Return rate",
                    percent(baseline["return_rate_pct"]),
                    percent(current["return_rate_pct"]),
                ],
                [
                    "Refunds",
                    money(baseline["refund_amount"]),
                    money(current["refund_amount"]),
                ],
            ],
            [200, 150, 150],
            styles,
        ))

        heading("Revenue change attribution")

        story.append(_table(
            ["Contribution", "Amount"],
            [
                [
                    key.replace("_", " ").title(),
                    money(value),
                ]
                for key, value in investigation[
                    "revenue_decomposition"
                ].items()
            ],
            [300, 200],
            styles,
        ))

        heading("Recommended investigations")

        for item in investigation["recommendations"]:

            body(
                f"{item['area']}: {item['action']}"
            )

        if not investigation["recommendations"]:

            body(
                "No recommendations triggered "
                "for this comparison."
            )

        body(investigation["methodology"])

    document.build(
        story,
        onFirstPage=_page_footer,
        onLaterPages=_page_footer,
    )

    return buffer.getvalue()
