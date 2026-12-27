import re

from am_business_intelligence_agent.verified_answers import (
    format_investigation_answer,
    money,
)


METRICS = {
    "revenue": "net_revenue",
    "net revenue": "net_revenue",
    "gross profit": "gross_profit",
    "transactions": "transactions",
    "return rate": "return_rate_pct",
}

METRIC_LABELS = {
    "net_revenue": "net revenue",
    "gross_profit": "gross profit",
    "transactions": "transactions",
    "return_rate_pct": "return rate",
}

MONTHS = (
    "january february march april may june july august "
    "september october november december"
).split()


def format_value(metric, value):

    if metric in ("net_revenue", "gross_profit"):
        return money(value)

    if metric == "return_rate_pct":
        return f"{value:.2f}%"

    return f"{int(value):,}"


def rank_records(rows, label, metric, direction):

    eligible = [
        row for row in rows
        if row.get(metric) is not None
    ]

    if not eligible:
        return "No matching analytical evidence is available."

    operation = (
        max if direction == "highest" else min
    )

    best_value = operation(
        row[metric] for row in eligible
    )

    leaders = [
        row for row in eligible
        if row[metric] == best_value
    ]

    description = METRIC_LABELS[metric]

    lines = [
        f"### {direction.title()} {description}",
        "",
    ]

    for row in leaders:

        lines.append(
            f"- **{row[label]}:** "
            f"{format_value(metric, best_value)}"
        )

    lines.extend([
        "",
        f"Based on {len(eligible):,} matching records "
        f"in the analytical result.",
    ])

    return "\n".join(lines)


def direct_answer(question, result):

    if not result.success:
        return None

    q = " ".join(
        question.lower().strip().rstrip("?.!").split()
    )

    data = result.data
    tool = result.name

    # Monthly investigation

    if tool == "investigate_month":

        match = re.fullmatch(
            r"(?:why did revenue "
            r"(?:decrease|increase|change) in|"
            r"what explains the revenue change in) "
            r"(.+)",
            q,
        )

        if match:

            period = match.group(1)

            month_match = re.fullmatch(
                r"([a-z]+) (\d{4})",
                period,
            )

            if month_match:

                name, year = month_match.groups()

                if name in MONTHS:

                    period = (
                        f"{year}-{MONTHS.index(name) + 1:02d}"
                    )

            if period == data["month"]:
                return format_investigation_answer(data)

    # Product, category, region and channel rankings

    if tool == "get_dimension_performance":

        match = re.fullmatch(
            r"which (product|category|region|channel) "
            r"(?:generates|generated|has|had|earned) "
            r"(?:the )?(highest|lowest) "
            r"(net revenue|revenue|gross profit|"
            r"transactions|return rate)"
            r"(,? and what is its (?:net )?revenue)?",
            q,
        )

        if match:

            dimension, direction, metric, extra = (
                match.groups()
            )

            metric = METRICS[metric]

            if extra and metric != "net_revenue":
                return None

            if result.arguments.get("dimension") == dimension:

                return rank_records(
                    data,
                    dimension,
                    metric,
                    direction,
                )

    # Monthly performance rankings

    if tool == "get_monthly_performance":

        match = re.fullmatch(
            r"which month "
            r"(?:generated|has|had|recorded) "
            r"(?:the )?(highest|lowest) "
            r"(net revenue|revenue|gross profit|"
            r"transactions|return rate)"
            r"(?: (?:during|in|for) (\d{4}))?",
            q,
        )

        if match:

            direction, metric, year = match.groups()

            rows = [
                row for row in data
                if not year
                or row["month"].startswith(year + "-")
            ]

            return rank_records(
                rows,
                "month",
                METRICS[metric],
                direction,
            )

    # Business anomalies

    if tool == "detect_anomalies":

        match = re.fullmatch(
            r"(?:identify|show|list|detect|what are) "
            r"(?:the )?(?:most significant )?"
            r"(?:monthly )?(?:business )?anomalies",
            q,
        )

        if match:

            if not data:

                return (
                    "No anomalies were detected using "
                    "the configured business thresholds."
                )

            high = sum(
                item["severity"] == "High"
                for item in data
            )

            lines = [
                "### Business anomalies",
                "",
                f"Detected **{len(data)} alerts**, "
                f"including **{high} high-priority alerts**.",
                "",
            ]

            for item in data:

                lines.append(
                    f"- **{item['month']} | "
                    f"{item['severity']} | "
                    f"{item['type']}:** "
                    f"{item['message']}"
                )

            lines.extend([
                "",
                "These alerts identify investigation priorities, "
                "not proven underlying causes.",
            ])

            return "\n".join(lines)

    # Executive summary

    if tool == "get_executive_summary":

        match = re.fullmatch(
            r"(?:give me|provide|show|generate) "
            r"(?:an? )?(?:executive |overall )?"
            r"business summary"
            r"(?: including total transactions, net revenue, "
            r"gross profit and profit margin)?"
            r"|summarize business performance",
            q,
        )

        if match:

            return "\n".join([
                "### Executive business summary",
                "",
                f"- Transactions: {data['total_transactions']:,}",
                f"- Net revenue: {money(data['net_revenue'])}",
                f"- Gross profit: {money(data['gross_profit'])}",
                f"- Gross profit margin: "
                f"{data['gross_profit_margin_pct']:.2f}%",
                f"- Average order value: "
                f"{money(data['average_order_value'])}",
                f"- Total refunds: {money(data['total_refunds'])}",
                f"- Order return rate: {data['return_rate_pct']:.2f}%",
                "",
                "Figures cover the currently selected dataset.",
            ])

    # Dataset structure and quality

    if tool == "get_data_profile":

        match = re.fullmatch(
            r"how many records and columns are in the dataset"
            r"(?:\? are there missing values or duplicate rows)?"
            r"|describe the dataset"
            r"|show the data profile",
            q,
        )

        if match:

            return "\n".join([
                "### Dataset profile",
                "",
                f"- Records: {data['total_records']:,}",
                f"- Columns: {data['total_columns']:,}",
                f"- Missing values: {data['missing_values']:,}",
                f"- Duplicate rows: {data['duplicate_rows']:,}",
            ])

    return None



def uses_verified_answer(question, trace, answer):

    if len(trace) != 1 or not trace[0].success:
        return False

    result = trace[0]

    expected = direct_answer(question, result)

    if (
        expected is None
        and result.name == "investigate_month"
    ):
        expected = format_investigation_answer(result.data)

    return expected is not None and answer == expected
