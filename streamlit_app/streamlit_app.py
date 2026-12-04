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


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="CloudSense AI",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    .main {
        background-color: #f8fafc;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    [data-testid="stSidebar"] {
        background-color: #0f172a;
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    .app-heading {
        font-size: 30px;
        font-weight: 700;
        color: #2563eb;
    }

    .app-subtitle {
        color: #64748b;
        font-size: 15px;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# APPLICATION MODULES
# --------------------------------------------------

MODULES = {
    "Dashboard": {
        "icon": "📊",
        "description": "Monitor your cloud spending and key cost metrics."
    },
    "Billing Import": {
        "icon": "📂",
        "description": "Upload and process cloud billing CSV files."
    },
    "Analytics": {
        "icon": "📈",
        "description": "Explore cloud expenditure through interactive charts."
    },
    "Anomalies": {
        "icon": "🚨",
        "description": "Identify unusual cloud billing activities."
    },
    "Forecast": {
        "icon": "🔮",
        "description": "Estimate your upcoming cloud expenditure."
    },
    "Recommendations": {
        "icon": "💡",
        "description": "Discover opportunities to optimize cloud costs."
    },
    "Reports": {
        "icon": "📄",
        "description": "Generate and download cloud cost reports."
    },
    "AI Assistant": {
        "icon": "🤖",
        "description": "Ask questions about your cloud billing data."
    },
    "Settings": {
        "icon": "⚙️",
        "description": "Manage application preferences and connections."
    }
}


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div style="padding: 10px 0 20px 0;">
            <h2 style="color:#60a5fa;">
                ☁️ CloudSense AI
            </h2>
            <p style="color:#94a3b8;">
                Cloud Cost Intelligence
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    selected_page = st.radio(
        "NAVIGATION",
        list(MODULES.keys()),
        format_func=lambda page: (
            f"{MODULES[page]['icon']}  {page}"
        ),
        label_visibility="visible"
    )

    st.divider()

    st.caption("BACKEND CONNECTION")

    if st.button(
        "Check Backend",
        use_container_width=True
    ):

        with st.spinner("Checking backend..."):

            result = check_backend_connection()

            st.session_state["backend_status"] = result

    backend_status = st.session_state.get(
        "backend_status"
    )

    if backend_status:

        if backend_status["connected"]:
            st.success("Backend Connected")

        else:
            st.error("Backend Unavailable")

    else:
        st.info("Connection not checked")

    st.divider()

    st.caption("CloudSense AI | Version 1.0.0")


# --------------------------------------------------
# MAIN CONTENT
# --------------------------------------------------

module = MODULES[selected_page]

st.markdown(
    f"""
    <div class="app-heading">
        {module['icon']} {selected_page}
    </div>
    <p class="app-subtitle">
        {module['description']}
    </p>
    """,
    unsafe_allow_html=True
)

st.divider()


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


else:

    st.info(
        f"The {selected_page} module will be implemented "
        "in the upcoming development phases."
    )

    st.write(
        "This section is part of the CloudSense AI Streamlit application."
    )