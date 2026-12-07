import streamlit as st

from utils.api import check_backend_connection

from components.dashboard import render_dashboard
from components.billing_import import render_billing_import
from components.analytics import render_analytics
from components.anomalies import render_anomalies
from components.forecast import render_forecast
from components.recommendations import render_recommendations
from components.reports import render_reports
from components.ai_assistant import render_ai_assistant
from components.settings import render_settings
from components.ui import (
    inject_theme,
    render_sidebar_brand,
    render_page_header
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="CloudSense AI",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

inject_theme()


# --------------------------------------------------
# PAGE INFORMATION
# --------------------------------------------------

MODULES = {
    "Dashboard": {
        "icon": "📊",
        "title": "Cloud Overview",
        "description": "Monitor your cloud spending and performance."
    },
    "Billing Import": {
        "icon": "📂",
        "title": "Billing Import",
        "description": "Import, validate and process your cloud billing data."
    },
    "Analytics": {
        "icon": "📈",
        "title": "Cost Analytics",
        "description": "Explore cloud spending patterns across providers, services and regions."
    },
    "Anomalies": {
        "icon": "🚨",
        "title": "Anomaly Detection",
        "description": "Identify unusual cloud spending behaviour with Isolation Forest."
    },
    "Forecast": {
        "icon": "🔮",
        "title": "Cost Forecast",
        "description": "Estimate upcoming cloud expenditure from historical billing patterns."
    },
    "Recommendations": {
        "icon": "💡",
        "title": "AI Recommendations",
        "description": "Discover opportunities to optimize cloud costs and resource usage."
    },
    "Reports": {
        "icon": "📄",
        "title": "Reports",
        "description": "Generate and download a detailed cloud cost analysis report."
    },
    "AI Assistant": {
        "icon": "🤖",
        "title": "AI Assistant",
        "description": "Ask questions and explore insights from your cloud billing data."
    },
    "Settings": {
        "icon": "⚙️",
        "title": "Settings",
        "description": "Manage your backend connection, session data and application information."
    }
}


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    render_sidebar_brand()

    st.markdown(
        '<div class="cs-nav-label">Workspace</div>',
        unsafe_allow_html=True
    )

    selected_page = st.radio(
        "NAVIGATION",
        list(MODULES.keys()),
        format_func=lambda page: (
            f"{MODULES[page]['icon']}  {page}"
        ),
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown(
        '<div class="cs-nav-label">System</div>',
        unsafe_allow_html=True
    )

    if st.button(
        "↻  Check Backend",
        use_container_width=True,
        key="sidebar_backend_check"
    ):

        with st.spinner("Checking backend..."):

            result = check_backend_connection()

            st.session_state["backend_status"] = result

    backend_status = st.session_state.get(
        "backend_status"
    )

    if backend_status:

        if backend_status.get("connected"):
            st.success("Backend Connected")
        else:
            st.error("Backend Unavailable")

    else:
        st.caption("Backend status not checked")

    st.markdown(
        """
        <div class="cs-sidebar-footer">
            <strong style="color:#cbd5e1;">CloudSense AI</strong><br/>
            Streamlit Edition · Version 1.0.0
        </div>
        """,
        unsafe_allow_html=True
    )


# --------------------------------------------------
# WORKSPACE HEADER
# --------------------------------------------------

module = MODULES[selected_page]

render_page_header(
    module["title"],
    module["description"],
    module["icon"]
)


# --------------------------------------------------
# PAGE ROUTING
# --------------------------------------------------

if selected_page == "Dashboard":

    render_dashboard()

elif selected_page == "Billing Import":

    render_billing_import()

elif selected_page == "Analytics":

    render_analytics()

elif selected_page == "Anomalies":

    render_anomalies()

elif selected_page == "Forecast":

    render_forecast()

elif selected_page == "Recommendations":

    render_recommendations()

elif selected_page == "Reports":

    render_reports()

elif selected_page == "AI Assistant":

    render_ai_assistant()

elif selected_page == "Settings":

    render_settings()
