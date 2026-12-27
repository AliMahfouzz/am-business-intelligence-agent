from html import escape
from pathlib import Path

import streamlit as st


BLUE = "#2563EB"
NAVY = "#163B77"
GREEN = "#16A34A"
RED = "#DC2626"

STYLE_FILE = (
    Path(__file__).resolve().parents[1]
    / "styles"
    / "style.css"
)


def load_styles():

    css = STYLE_FILE.read_text(
        encoding="utf-8-sig"
    )

    st.html(f"<style>{css}</style>")


def page_header(title, subtitle):

    st.html(f"""
        <div class="am-page-title">
            {escape(title)}
        </div>
        <div class="am-page-subtitle">
            {escape(subtitle)}
        </div>
    """)


def money(value):

    if value is None:
        return "N/A"

    if value < 0:
        return f"-${abs(value):,.2f}"

    return f"${value:,.2f}"


def percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def configure_chart(fig, height=340):

    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(
            t=40,
            b=50,
            l=15,
            r=15,
        ),
        font=dict(
            color="#52647B",
            family="Arial",
        ),
        legend=dict(
            orientation="h",
            y=-0.15,
        ),
        yaxis=dict(
            gridcolor="#EDF1F6",
        ),
    )

    return fig


def require_sales_data(context):

    if context.sales is None:

        if context.error:
            st.warning(context.error)

        st.info(
            "Select a valid retail sales dataset "
            "to access this analytical module."
        )

        st.stop()

    return context.sales
