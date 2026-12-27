from pathlib import Path
from typing import BinaryIO
import re

import pandas as pd


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:

    result = df.copy()

    columns = [
        re.sub(
            r"[^a-z0-9]+",
            "_",
            str(column).strip().lower(),
        ).strip("_")
        for column in result.columns
    ]

    if any(not column for column in columns):
        raise ValueError("Empty column name detected.")

    if len(columns) != len(set(columns)):
        raise ValueError(
            "Duplicate column names after normalization."
        )

    result.columns = columns

    return result


def load_dataset(
    source: str | Path | BinaryIO,
    filename: str | None = None,
    sheet_name: str | int = 0,
) -> pd.DataFrame:

    if isinstance(source, (str, Path)):

        path = Path(source)

        if not path.is_file():
            raise FileNotFoundError(
                f"Dataset not found: {path}"
            )

        filename = path.name

    elif filename is None:
        filename = getattr(source, "name", "")

    extension = Path(filename).suffix.lower()

    if extension == ".csv":

        df = pd.read_csv(
            source,
            encoding="utf-8-sig",
        )

    elif extension == ".xlsx":

        df = pd.read_excel(
            source,
            sheet_name=sheet_name,
            engine="openpyxl",
        )

    else:
        raise ValueError(
            f"Unsupported file format: {extension}. "
            "Only CSV and XLSX are supported."
        )

    if df.empty:
        raise ValueError("The dataset contains no records.")

    return normalize_columns(df)


def profile_dataset(df: pd.DataFrame) -> dict:

    return {
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_values": int(df.isna().sum().sum()),
        "columns": [
            {
                "name": str(column),
                "dtype": str(df[column].dtype),
                "missing_values": int(
                    df[column].isna().sum()
                ),
                "unique_values": int(
                    df[column].nunique()
                ),
            }
            for column in df.columns
        ],
    }
