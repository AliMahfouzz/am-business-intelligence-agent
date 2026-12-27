from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from am_business_intelligence_agent.data_loader import (
    load_dataset,
)

from am_business_intelligence_agent.validation import (
    validate_sales_dataset,
)


ROOT = Path(__file__).resolve().parents[2]

SAMPLE_FILE = (
    ROOT / "data" / "samples" / "business_sales.csv"
)


@dataclass
class DatasetContext:

    name: str
    raw: pd.DataFrame | None
    sales: pd.DataFrame | None
    error: str | None = None


def select_dataset() -> DatasetContext:

    source = st.sidebar.radio(
        "Data source",
        ["Sample dataset", "Upload spreadsheet"],
        key="dataset_source",
    )

    if source == "Sample dataset":

        if not SAMPLE_FILE.is_file():

            return DatasetContext(
                name="Sample dataset",
                raw=None,
                sales=None,
                error=(
                    "Generate the sample dataset "
                    "before starting the application."
                ),
            )

        filename = SAMPLE_FILE.name

        payload = SAMPLE_FILE.read_bytes()

    else:

        uploaded = st.sidebar.file_uploader(
            "Select CSV or Excel",
            type=["csv", "xlsx"],
        )

        if uploaded is None:

            return DatasetContext(
                name="No dataset selected",
                raw=None,
                sales=None,
            )

        filename = uploaded.name
        payload = uploaded.getvalue()

    fingerprint = (
        filename,
        sha256(payload).hexdigest(),
    )

    if (
        st.session_state.get("dataset_fingerprint")
        != fingerprint
    ):

        raw = None
        sales = None
        error = None

        try:

            raw = load_dataset(
                BytesIO(payload),
                filename=filename,
            )

            sales = validate_sales_dataset(raw)

        except Exception as exc:

            error = str(exc)

        st.session_state["dataset_context"] = DatasetContext(
            name=filename,
            raw=raw,
            sales=sales,
            error=error,
        )

        st.session_state[
            "dataset_fingerprint"
        ] = fingerprint

    context = st.session_state["dataset_context"]

    st.sidebar.caption(context.name)

    if context.sales is not None:

        st.sidebar.success(
            f"{len(context.sales):,} validated records"
        )

    elif context.raw is not None:

        st.sidebar.warning(
            "Retail sales schema not validated"
        )

    else:

        st.sidebar.info("No valid dataset loaded")

    return context
