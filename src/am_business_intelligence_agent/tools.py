from dataclasses import dataclass
from time import perf_counter
from typing import Any, Callable, Literal
import json

import pandas as pd

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
)

from .analytics import (
    executive_summary,
    monthly_performance,
    performance_by,
)

from .data_loader import profile_dataset

from .validation import validate_sales_dataset

from .anomaly_detection import detect_monthly_anomalies

from .investigation import investigate_month


class ToolArguments(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )


class EmptyArguments(ToolArguments):
    pass


class PerformanceArguments(ToolArguments):

    dimension: Literal[
        "product",
        "category",
        "region",
        "channel",
    ]


class InvestigationArguments(ToolArguments):

    month: str = Field(
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Month in YYYY-MM format.",
    )

    baseline_month: str | None = Field(
        default=None,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description=(
            "Optional baseline month. "
            "Defaults to the previous calendar month."
        ),
    )


class ToolCall(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str

    arguments: dict[str, Any] = Field(
        default_factory=dict
    )


class ToolResult(BaseModel):

    name: str
    arguments: dict[str, Any]
    success: bool
    data: Any = None
    error: str | None = None
    elapsed_ms: float


@dataclass(frozen=True)
class ToolSpec:

    name: str
    description: str
    arguments_model: type[ToolArguments]
    handler: Callable[..., Any]


class ToolRegistry:

    def __init__(self, df: pd.DataFrame):

        self._df = validate_sales_dataset(df)

        self._tools = {

            "get_data_profile": ToolSpec(
                name="get_data_profile",
                description=(
                    "Inspect dataset columns, records, "
                    "duplicates and missing values."
                ),
                arguments_model=EmptyArguments,
                handler=profile_dataset,
            ),

            "get_executive_summary": ToolSpec(
                name="get_executive_summary",
                description=(
                    "Calculate overall business KPIs, "
                    "revenue, gross profit, transactions, "
                    "discounts and return rates."
                ),
                arguments_model=EmptyArguments,
                handler=executive_summary,
            ),

            "get_monthly_performance": ToolSpec(
                name="get_monthly_performance",
                description=(
                    "Analyze monthly sales trends, profit, "
                    "transactions, returns and revenue changes."
                ),
                arguments_model=EmptyArguments,
                handler=monthly_performance,
            ),

            "get_dimension_performance": ToolSpec(
                name="get_dimension_performance",
                description=(
                    "Compare revenue, profit and returns "
                    "by product, category, region or channel."
                ),
                arguments_model=PerformanceArguments,
                handler=performance_by,
            ),

            "detect_anomalies": ToolSpec(
                name="detect_anomalies",
                description=(
                    "Detect unusual business patterns "
                    "using configured business thresholds."
                ),
                arguments_model=EmptyArguments,
                handler=detect_monthly_anomalies,
            ),

            "investigate_month": ToolSpec(
                name="investigate_month",
                description=(
                    "Investigate revenue changes between "
                    "two months and calculate contributions "
                    "from order volume, order value and refunds."
                ),
                arguments_model=InvestigationArguments,
                handler=investigate_month,
            ),
        }

    @property
    def tool_names(self) -> list[str]:

        return list(self._tools.keys())

    def definitions(self) -> list[dict]:

        return [
            {
                "type": "function",
                "function": {
                    "name": spec.name,
                    "description": spec.description,
                    "parameters": (
                        spec.arguments_model.model_json_schema()
                    ),
                },
            }
            for spec in self._tools.values()
        ]

    def execute(self, call: ToolCall) -> ToolResult:

        start = perf_counter()

        def elapsed():

            return round(
                (perf_counter() - start) * 1000,
                2,
            )

        spec = self._tools.get(call.name)

        if spec is None:

            return ToolResult(
                name=call.name,
                arguments=call.arguments,
                success=False,
                error=f"Unknown tool: {call.name}",
                elapsed_ms=elapsed(),
            )

        try:

            arguments = (
                spec.arguments_model.model_validate(
                    call.arguments
                )
            )

            result = spec.handler(
                self._df.copy(),
                **arguments.model_dump(),
            )

            if isinstance(result, pd.DataFrame):

                result = json.loads(
                    result.to_json(
                        orient="records",
                        date_format="iso",
                    )
                )

            # Reject non-standard JSON values such as NaN.
            result = json.loads(
                json.dumps(
                    result,
                    allow_nan=False,
                )
            )

            return ToolResult(
                name=call.name,
                arguments=call.arguments,
                success=True,
                data=result,
                elapsed_ms=elapsed(),
            )

        except (
            ValidationError,
            ValueError,
            TypeError,
        ) as error:

            return ToolResult(
                name=call.name,
                arguments=call.arguments,
                success=False,
                error=str(error),
                elapsed_ms=elapsed(),
            )
