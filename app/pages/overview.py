import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import (
    BLUE,
    NAVY,
    GREEN,
    RED,
    page_header,
    configure_chart,
    require_sales_data,
    money,
    percentage,
)

from am_business_intelligence_agent.analytics import (
    executive_summary,
    monthly_performance,
    performance_by,
)

from am_business_intelligence_agent.anomaly_detection import (
    detect_monthly_anomalies,
    AnomalyThresholds,
)


def render(context):

    page_header(
        "Executive Overview",
        "Monitor business performance, revenue trends "
        "and emerging operational risks.",
    )

    df = require_sales_data(context)

    summary = executive_summary(df)
    monthly = monthly_performance(df)
    anomalies = detect_monthly_anomalies(df)

    columns = st.columns(4)

    with columns[0]:

        st.metric(
            "Net revenue",
            money(summary["net_revenue"]),
        )

    with columns[1]:

        st.metric(
            "Gross profit",
            money(summary["gross_profit"]),
        )

    with columns[2]:

        st.metric(
            "Transactions",
            f"{summary['total_transactions']:,}",
        )

    with columns[3]:

        st.metric(
            "Gross profit margin",
            percentage(
                summary["gross_profit_margin_pct"]
            ),
        )

    st.write("")

    left, right = st.columns([1.4, 1])

    with left:

        st.subheader("Revenue and profitability")

        fig = px.line(
            monthly,
            x="month",
            y=["net_revenue", "gross_profit"],
            markers=True,
            color_discrete_sequence=[BLUE, GREEN],
            labels={
                "month": "Month",
                "value": "USD",
                "variable": "Metric",
            },
        )

        fig.for_each_trace(
            lambda trace: trace.update(
                name=trace.name.replace("_", " ").title()
            )
        )

        fig.update_yaxes(tickprefix="$")

        st.plotly_chart(
            configure_chart(fig),
            width="stretch",
            theme=None,
        )

    with right:

        st.subheader("Order return rate")

        threshold = (
            AnomalyThresholds().high_return_rate_pct
        )

        chart_data = monthly.copy()

        chart_data["status"] = chart_data[
            "return_rate_pct"
        ].map(
            lambda rate: (
                "Requires investigation"
                if rate >= threshold
                else "Within threshold"
            )
        )

        fig = px.bar(
            chart_data,
            x="month",
            y="return_rate_pct",
            color="status",
            color_discrete_map={
                "Within threshold": BLUE,
                "Requires investigation": RED,
            },
            labels={
                "month": "Month",
                "return_rate_pct": "Return rate (%)",
            },
        )

        fig.update_yaxes(ticksuffix="%")

        fig.add_hline(
            y=threshold,
            line_dash="dash",
            line_color="#D97706",
            annotation_text=f"{threshold:g}% attention threshold",
            annotation_position="top left",
        )

        fig.update_layout(showlegend=False)

        st.plotly_chart(
            configure_chart(fig),
            width="stretch",
            theme=None,
        )

    st.subheader("Business performance")

    dimension = st.selectbox(
        "Analyze by",
        ["category", "product", "region", "channel"],
        format_func=str.title,
    )

    performance = performance_by(
        df,
        dimension,
    )

    left, right = st.columns([1.2, 1])

    with left:

        fig = px.bar(
            performance.sort_values("net_revenue"),
            x="net_revenue",
            y=dimension,
            orientation="h",
            color_discrete_sequence=[BLUE],
            labels={
                "net_revenue": "Net revenue",
                dimension: dimension.title(),
            },
        )

        fig.update_xaxes(tickprefix="$")

        st.plotly_chart(
            configure_chart(fig, height=360),
            width="stretch",
            theme=None,
        )

    with right:

        st.dataframe(
            performance,
            hide_index=True,
            width="stretch",
            height=min(
                390,
                35 * (len(performance) + 1),
            ),
            column_config={
                dimension: dimension.title(),
                "transactions": st.column_config.NumberColumn(
                    "Orders",
                    format="localized",
                ),
                "quantity": st.column_config.NumberColumn(
                    "Units",
                    format="localized",
                ),
                "net_revenue": st.column_config.NumberColumn(
                    "Net revenue",
                    format="dollar",
                ),
                "gross_profit": st.column_config.NumberColumn(
                    "Gross profit",
                    format="dollar",
                ),
                "returned_orders": "Returned orders",
                "return_rate_pct": st.column_config.NumberColumn(
                    "Return rate (%)",
                    format="%.2f",
                ),
            },
        )

    st.subheader("Business alerts")

    if anomalies:

        high_priority = sum(
            item["severity"] == "High"
            for item in anomalies
        )

        medium_priority = sum(
            item["severity"] == "Medium"
            for item in anomalies
        )

        alert_columns = st.columns(3)

        alert_columns[0].metric(
            "High-priority alerts",
            high_priority,
        )

        alert_columns[1].metric(
            "Medium-priority alerts",
            medium_priority,
        )

        alert_columns[2].metric(
            "Affected months",
            len({
                item["month"]
                for item in anomalies
            }),
        )

        st.dataframe(
            pd.DataFrame(anomalies)[[
                "month",
                "severity",
                "type",
                "message",
            ]],
            hide_index=True,
            width="stretch",
            column_config={
                "month": "Month",
                "severity": "Priority",
                "type": "Business signal",
                "message": "Finding",
            },
        )

    else:

        st.success(
            "No anomalies detected using the current thresholds."
        )

    st.caption(
        "Anomaly priorities are based on configurable "
        "business thresholds."
    )

    st.download_button(
        "Download monthly performance",
        data=monthly.to_csv(index=False),
        file_name="monthly_performance.csv",
        mime="text/csv",
    )
