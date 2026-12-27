def money(value: float, signed: bool = False) -> str:

    if value < 0:
        return f"-${abs(value):,.2f}"

    prefix = "+" if signed and value > 0 else ""

    return f"{prefix}${value:,.2f}"


def format_investigation_answer(data: dict) -> str:

    baseline = data["baseline"]
    current = data["current"]
    decomposition = data["revenue_decomposition"]

    baseline_orders = int(baseline["transactions"])
    current_orders = int(current["transactions"])

    order_change = current_orders - baseline_orders

    order_change_pct = (
        order_change / baseline_orders * 100
        if baseline_orders
        else 0.0
    )

    return_change = (
        current["return_rate_pct"]
        - baseline["return_rate_pct"]
    )

    refund_change = (
        current["refund_amount"]
        - baseline["refund_amount"]
    )

    lines = [
        "### Revenue investigation",
        "",
        (
            f"Net revenue changed by "
            f"**{money(data['revenue_change'], signed=True)} "
            f"({data['revenue_change_pct']:+.2f}%)** "
            f"in {data['month']} compared with "
            f"{data['baseline_month']}."
        ),
        "",
        "### Business performance comparison",
        "",
        (
            f"- Net revenue: "
            f"{money(baseline['net_revenue'])} to "
            f"{money(current['net_revenue'])}."
        ),
        (
            f"- Transactions: "
            f"{baseline_orders:,} to {current_orders:,} "
            f"({order_change:+,} orders, "
            f"{order_change_pct:+.2f}%)."
        ),
        (
            f"- Return rate: "
            f"{baseline['return_rate_pct']:.2f}% to "
            f"{current['return_rate_pct']:.2f}% "
            f"({return_change:+.2f} percentage points)."
        ),
        (
            f"- Refund amount: "
            f"{money(baseline['refund_amount'])} to "
            f"{money(current['refund_amount'])} "
            f"({money(refund_change, signed=True)})."
        ),
        "",
        "### Revenue change attribution",
        "",
        (
            "- Order volume contribution: "
            + money(
                decomposition["order_volume_effect"],
                signed=True,
            )
        ),
        (
            "- Average order value contribution: "
            + money(
                decomposition["average_order_value_effect"],
                signed=True,
            )
        ),
        (
            "- Refund contribution: "
            + money(
                decomposition["refund_effect"],
                signed=True,
            )
        ),
    ]

    categories = sorted(
        data.get("category_changes", []),
        key=lambda item: abs(item["revenue_change"]),
        reverse=True,
    )

    if categories:

        lines.extend([
            "",
            "### Largest category-level revenue changes",
            "",
        ])

        for item in categories[:5]:

            lines.append(
                f"- {item['category']}: "
                f"{money(item['revenue_change'], signed=True)}"
            )

    recommendations = data.get("recommendations", [])

    if recommendations:

        lines.extend([
            "",
            "### Recommended investigations",
            "",
        ])

        for item in recommendations:

            lines.append(
                f"- **{item['area']}:** {item['action']}"
            )

    lines.extend([
        "",
        "### Methodology",
        "",
        data["methodology"],
    ])

    return "\n".join(lines)
