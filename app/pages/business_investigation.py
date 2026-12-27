import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import (
    page_header,
    configure_chart,
    require_sales_data,
    money,
    percentage,
    BLUE,
    GREEN,
    RED,
)

from am_business_intelligence_agent.investigation import (
    investigate_month,
)


def render(context):

    page_header(
        "Business Investigation",
        "Identify contributing factors behind monthly "
        "revenue changes and prioritize investigations.",
    )

    df = require_sales_data(context)

    months = sorted(
        df["date"].dt.to_period("M").unique()
    )

    available = set(months)

    selectable = [
        str(month)
        for month in months
        if month - 1 in available
    ]

    if not selectable:

        st.info(
            "Two consecutive months are required "
            "for month-over-month investigation."
        )

        return

    default = (
        selectable.index("2025-05")
        if "2025-05" in selectable
        else len(selectable) - 1
    )

    month = st.selectbox(
        "Month to investigate",
        selectable,
        index=default,
    )

    result = investigate_month(df, month)

    baseline = result["baseline"]
    current = result["current"]
    effects = result["revenue_decomposition"]

    columns = st.columns(4)

    columns[0].metric(
        "Baseline revenue",
        money(baseline["net_revenue"]),
    )

    columns[1].metric(
        "Current revenue",
        money(current["net_revenue"]),
    )

    columns[2].metric(
        "Revenue change",
        money(result["revenue_change"]),
        delta=percentage(
            result["revenue_change_pct"]
        ),
    )

    columns[3].metric(
        "Return rate",
        percentage(current["return_rate_pct"]),
        delta=(
            f"{current['return_rate_pct'] - baseline['return_rate_pct']:+.2f} pp"
        ),
        delta_color="inverse",
    )

    st.subheader("Revenue change attribution")

    labels = [
        "Baseline revenue",
        "Order volume",
        "Order value",
        "Refunds",
    ]

    measures = [
        "absolute",
        "relative",
        "relative",
        "relative",
    ]

    values = [
        baseline["net_revenue"],
        effects["order_volume_effect"],
        effects["average_order_value_effect"],
        effects["refund_effect"],
    ]

    if effects["rounding_residual"] != 0:

        labels.append("Rounding")
        measures.append("relative")
        values.append(
            effects["rounding_residual"]
        )

    labels.append("Current revenue")
    measures.append("total")
    values.append(0)

    fig = go.Figure(
        go.Waterfall(
            x=labels,
            measure=measures,
            y=values,
            text=[
                money(current["net_revenue"])
                if measure == "total"
                else money(value)
                for measure, value
                in zip(measures, values)
            ],
            textposition="outside",
            increasing={
                "marker": {"color": GREEN}
            },
            decreasing={
                "marker": {"color": RED}
            },
            totals={
                "marker": {"color": BLUE}
            },
            connector={
                "line": {"color": "#BCC9DC"}
            },
        )
    )

    fig.update_yaxes(
        tickprefix="$"
    )

    st.plotly_chart(
        configure_chart(fig, height=420),
        width="stretch",
        theme=None,
    )

    st.caption(result["methodology"])

    st.subheader("Category-level revenue changes")

    st.dataframe(
        pd.DataFrame(
            result["category_changes"]
        ),
        hide_index=True,
        width="stretch",
        column_config={
            "category": "Product category",
            "baseline_revenue": st.column_config.NumberColumn(
                "Baseline revenue",
                format="dollar",
            ),
            "current_revenue": st.column_config.NumberColumn(
                "Current revenue",
                format="dollar",
            ),
            "revenue_change": st.column_config.NumberColumn(
                "Revenue change",
                format="dollar",
            ),
        },
    )

    st.subheader("Recommended investigations")

    if result["recommendations"]:

        for item in result["recommendations"]:

            with st.container(border=True):

                st.markdown(
                    f"**{item['area']}**"
                )

                st.write(item["action"])

    else:

        st.info(
            "No investigation recommendations "
            "were triggered for this comparison."
        )

    st.download_button(
        "Download business investigation",
        data=json.dumps(result, indent=4),
        file_name=f"investigation_{month}.json",
        mime="application/json",
    )
