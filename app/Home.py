import streamlit as st

from components.ui import load_styles

from components.data import select_dataset

from pages import (
    overview,
    data_intelligence,
    business_investigation,
    ai_analyst,
    report_center,
)


st.set_page_config(
    page_title="AM Intelligence | Business Analyst",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_styles()

with st.sidebar:

    st.html("""
        <div class="am-brand">
            AM Intelligence
        </div>
        <div class="am-brand-subtitle">
            Business Intelligence Agent
        </div>
    """)

pages = [
    st.Page(
        lambda: overview.render(context),
        title="Executive Overview",
        icon=":material/dashboard:",
        default=True,
    ),
    st.Page(
        lambda: data_intelligence.render(context),
        title="Data Intelligence",
        icon=":material/database:",
        url_path="data-intelligence",
    ),
    st.Page(
        lambda: business_investigation.render(context),
        title="Business Investigation",
        icon=":material/monitoring:",
        url_path="business-investigation",
    ),
    st.Page(
        lambda: ai_analyst.render(context),
        title="AI Analyst",
        icon=":material/psychology:",
        url_path="ai-analyst",
    ),
    st.Page(
        lambda: report_center.render(context),
        title="Report Center",
        icon=":material/summarize:",
        url_path="report-center",
    ),

]

navigation = st.navigation(
    pages,
    position="hidden",
)

with st.sidebar:

    for page in pages:

        st.page_link(page)

    st.divider()



with st.sidebar:
    st.caption("Engineering Intelligence. Building Solutions.")

context = select_dataset()

navigation.run()

