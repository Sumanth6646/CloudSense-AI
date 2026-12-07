import streamlit as st

from utils.api import (
    check_backend_connection,
    get_api_url
)

from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


# --------------------------------------------------
# SESSION DATA KEYS
# --------------------------------------------------

ANALYSIS_KEYS = [
    "anomaly_result",
    "anomaly_source",
    "forecast_result",
    "forecast_source",
    "recommendation_result",
    "recommendation_fingerprint",
    "recommendation_source",
    "generated_pdf_report",
    "generated_pdf_filename"
]

BILLING_KEYS = [
    "billing_result",
    "billing_filename",
    "billing_source"
]


# --------------------------------------------------
# CLEAR SESSION DATA
# --------------------------------------------------

def clear_session_keys(keys):

    for key in keys:

        if key in st.session_state:

            del st.session_state[key]


# --------------------------------------------------
# BACKEND CONNECTION SECTION
# --------------------------------------------------

def render_backend_settings():

    st.subheader("Backend Connection")

    st.write(
        "Check whether your CloudSense AI FastAPI backend "
        "is reachable."
    )

    st.caption("Configured API address:")

    st.code(
        get_api_url(),
        language=None
    )

    if st.button(
        "Check Backend Connection",
        use_container_width=True,
        key="settings_check_backend"
    ):

        with st.spinner("Checking backend connection..."):

            result = check_backend_connection()

            st.session_state["settings_backend_status"] = result

    result = st.session_state.get(
        "settings_backend_status"
    )

    if result:

        if result.get("connected"):

            st.success(
                "Backend is connected successfully."
            )

            backend_data = result.get("data")

            if backend_data:

                with st.expander("View Backend Health Response"):

                    st.json(backend_data)

        else:

            st.error(
                "Backend connection failed."
            )

            st.warning(
                result.get(
                    "message",
                    "Unable to reach the backend."
                )
            )

    else:

        st.info(
            "Click the button above to check the backend."
        )


# --------------------------------------------------
# CURRENT DATA STATUS
# --------------------------------------------------

def render_data_status():

    st.subheader("Current Data Status")

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        st.warning(
            "No billing data is currently available."
        )

        return

    if data_source == "uploaded":

        source_name = st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )

    else:

        source_name = "Sample billing dataset"

    total_cost = float(
        dataframe["Cost"].sum()
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Billing Records",
        f"{len(dataframe):,}"
    )

    col2.metric(
        "Total Cloud Cost",
        f"{total_cost:,.2f}"
    )

    col3.metric(
        "Cloud Providers",
        (
            dataframe["Provider"].nunique()
            if "Provider" in dataframe.columns
            else 0
        )
    )

    st.caption(
        f"Current data source: {source_name}"
    )

    st.divider()

    st.markdown("**Analysis Results**")

    result_status = [
        (
            "Anomaly Detection",
            "anomaly_result"
        ),
        (
            "Cost Forecast",
            "forecast_result"
        ),
        (
            "Recommendations",
            "recommendation_result"
        ),
        (
            "PDF Report",
            "generated_pdf_report"
        )
    ]

    for label, key in result_status:

        available = bool(
            st.session_state.get(key)
        )

        if available:

            st.success(
                f"{label}: Available"
            )

        else:

            st.info(
                f"{label}: Not generated"
            )


# --------------------------------------------------
# SESSION CLEANUP SECTION
# --------------------------------------------------

def render_data_management():

    st.subheader("Data Management")

    st.write(
        "Manage the billing data and analysis results "
        "stored in your current Streamlit session."
    )

    # -----------------------------------------
    # CLEAR ANALYSIS RESULTS
    # -----------------------------------------

    with st.container(border=True):

        st.markdown("**Clear Analysis Results**")

        st.write(
            "Remove anomaly detection, forecast, recommendation "
            "and generated PDF results without removing billing data."
        )

        confirm_analysis = st.checkbox(
            "I confirm that I want to clear analysis results.",
            key="confirm_clear_analysis"
        )

        if st.button(
            "Clear Analysis Results",
            disabled=not confirm_analysis,
            use_container_width=True,
            key="clear_analysis_button"
        ):

            clear_session_keys(ANALYSIS_KEYS)

            st.session_state["settings_notice"] = (
                "Analysis results have been cleared successfully."
            )

            st.rerun()

    # -----------------------------------------
    # CLEAR BILLING DATA AND ALL RESULTS
    # -----------------------------------------

    with st.container(border=True):

        st.markdown("**Clear Uploaded Billing Data**")

        st.write(
            "Remove the uploaded billing data, analysis results, "
            "generated PDF and AI Assistant chat history "
            "from the current session."
        )

        confirm_billing = st.checkbox(
            "I understand that my uploaded billing data and "
            "analysis results will be removed.",
            key="confirm_clear_billing"
        )

        if st.button(
            "Clear Uploaded Data and Results",
            disabled=not confirm_billing,
            use_container_width=True,
            key="clear_billing_button"
        ):

            clear_session_keys(BILLING_KEYS)

            clear_session_keys(ANALYSIS_KEYS)

            clear_session_keys([
                "assistant_messages"
            ])

            st.session_state["settings_notice"] = (
                "Uploaded billing data, analysis results "
                "and chat history have been cleared."
            )

            st.rerun()

    st.caption(
        "After clearing uploaded data, the application will return "
        "to its sample billing dataset preview when sample data is enabled."
    )

    # -----------------------------------------
    # CLEAR CHAT ONLY
    # -----------------------------------------

    with st.container(border=True):

        st.markdown("**Clear AI Assistant Chat**")

        st.write(
            "Remove the conversation history without affecting "
            "your billing data or analysis results."
        )

        if st.button(
            "Clear Chat History",
            use_container_width=True,
            key="clear_assistant_chat"
        ):

            clear_session_keys([
                "assistant_messages"
            ])

            st.session_state["settings_notice"] = (
                "AI Assistant chat history has been cleared."
            )

            st.rerun()


# --------------------------------------------------
# APPLICATION INFORMATION
# --------------------------------------------------

def render_application_information():

    st.subheader("Application Information")

    info = {
        "Application": "CloudSense AI",
        "Version": "1.0.0",
        "Frontend": "Streamlit + Python",
        "Backend": "FastAPI + Python",
        "Data Processing": "Pandas",
        "Machine Learning": "Scikit-learn",
        "Charts": "Streamlit Charts",
        "PDF Reports": "ReportLab",
        "Deployment": "Streamlit Community Cloud + Render"
    }

    for label, value in info.items():

        col1, col2 = st.columns(2)

        with col1:

            st.write(f"**{label}**")

        with col2:

            st.write(value)

        st.divider()

    st.caption(
        "CloudSense AI — Cloud Cost Intelligence and Optimization"
    )


# --------------------------------------------------
# SETTINGS PAGE
# --------------------------------------------------

def render_settings():

    st.subheader("Application Settings")

    st.write(
        "Manage your backend connection, billing data "
        "and application session."
    )

    # -----------------------------------------
    # SHOW SESSION NOTICE
    # -----------------------------------------

    notice = st.session_state.pop(
        "settings_notice",
        None
    )

    if notice:

        st.success(notice)

    # -----------------------------------------
    # SETTINGS TABS
    # -----------------------------------------

    backend_tab, data_tab, info_tab = st.tabs(
        [
            "Backend Connection",
            "Data Management",
            "Application Information"
        ]
    )

    with backend_tab:

        render_backend_settings()

    with data_tab:

        render_data_status()

        st.divider()

        render_data_management()

    with info_tab:

        render_application_information()