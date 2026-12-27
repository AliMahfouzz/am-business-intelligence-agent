import json

import pandas as pd
import streamlit as st

from components.ui import page_header

from am_business_intelligence_agent.data_loader import (
    profile_dataset,
)


def render(context):

    page_header(
        "Data Intelligence",
        "Inspect uploaded spreadsheets and verify data quality "
        "before performing business analysis.",
    )

    if context.raw is None:

        st.info(
            context.error
            or "Upload a CSV or Excel file from the sidebar."
        )

        return

    df = context.raw

    profile = profile_dataset(df)

    columns = st.columns(4)

    columns[0].metric(
        "Records",
        f"{profile['total_records']:,}",
    )

    columns[1].metric(
        "Columns",
        profile["total_columns"],
    )

    columns[2].metric(
        "Missing values",
        profile["missing_values"],
    )

    columns[3].metric(
        "Duplicate rows",
        profile["duplicate_rows"],
    )

    st.subheader("Business validation")

    if context.sales is not None:

        st.success(
            "The dataset passed retail sales schema "
            "and accounting consistency checks."
        )

    else:

        st.warning(
            context.error
            or "Retail sales validation was not completed."
        )

    st.subheader("Dataset preview")

    preview_size = st.select_slider(
        "Rows to display",
        options=[10, 25, 50, 100, 250],
        value=25,
    )

    st.dataframe(
        df.head(preview_size),
        hide_index=True,
        width="stretch",
    )

    st.subheader("Column intelligence")

    st.dataframe(
        pd.DataFrame(profile["columns"]),
        hide_index=True,
        width="stretch",
        column_config={
            "name": "Column name",
            "dtype": "Data type",
            "missing_values": st.column_config.NumberColumn(
                "Missing values",
                format="localized",
            ),
            "unique_values": st.column_config.NumberColumn(
                "Unique values",
                format="localized",
            ),
        },
    )

    st.download_button(
        "Download data quality report",
        data=json.dumps(
            profile,
            indent=4,
        ),
        file_name="data_profile.json",
        mime="application/json",
    )
