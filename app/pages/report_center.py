import json

import streamlit as st

from components.ui import (
    page_header,
    require_sales_data,
    money,
)

from am_business_intelligence_agent.reporting import (
    build_report_data,
    generate_executive_pdf,
)


def render(context):

    page_header(
        "Report Center",
        "Generate executive reports from verified "
        "business data and analytical findings.",
    )

    df = require_sales_data(context)

    months = sorted(
        df["date"].dt.to_period("M").unique()
    )

    available = set(months)

    options = ["No specific month"] + [
        str(month)
        for month in months
        if month - 1 in available
    ]

    selected = st.selectbox(
        "Include a monthly investigation",
        options,
        index=(
            options.index("2025-05")
            if "2025-05" in options
            else 0
        ),
    )

    month = (
        None
        if selected == "No specific month"
        else selected
    )

    st.subheader("Report contents")

    st.markdown(
        """
        - Executive performance indicators
        - Revenue and profitability charts
        - Business alerts and investigation priorities
        - Monthly revenue attribution, if selected
        - Evidence-based recommendations
        """
    )

    report_key = (
        st.session_state.get("dataset_fingerprint"),
        st.session_state.get("dataset_source"),
        month,
    )

    if st.button(
        "Generate executive report",
        type="primary",
        width="stretch",
    ):

        with st.spinner(
            "Preparing your executive report..."
        ):

            report = build_report_data(
                df,
                dataset_name=context.name,
                month=month,
                is_synthetic=(
                    st.session_state.get(
                        "dataset_source"
                    ) == "Sample dataset"
                ),
            )

            pdf = generate_executive_pdf(report)

            st.session_state[
                "generated_report"
            ] = {
                "key": report_key,
                "report": report,
                "pdf": pdf,
            }

    artifact = st.session_state.get(
        "generated_report"
    )

    if (
        artifact is None
        or artifact["key"] != report_key
    ):
        return

    st.success(
        "Executive report generated successfully."
    )

    report = artifact["report"]

    summary = report["summary"]

    columns = st.columns(3)

    columns[0].metric(
        "Transactions",
        f"{summary['total_transactions']:,}",
    )

    columns[1].metric(
        "Net revenue",
        money(summary["net_revenue"]),
    )

    columns[2].metric(
        "Business alerts",
        len(report["anomalies"]),
    )

    col_pdf, col_json = st.columns(2)

    with col_pdf:

        st.download_button(
            "Download executive PDF",
            data=artifact["pdf"],
            file_name="am_executive_report.pdf",
            mime="application/pdf",
            width="stretch",
        )

    with col_json:

        st.download_button(
            "Download structured JSON",
            data=json.dumps(
                report,
                indent=4,
                allow_nan=False,
            ),
            file_name="am_executive_report.json",
            mime="application/json",
            width="stretch",
        )

    st.caption(
        "Reports generated locally from validated "
        "analytical calculations."
    )
