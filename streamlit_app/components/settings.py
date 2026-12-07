import streamlit as st

from utils.api import check_backend_connection, get_api_url
from components.dashboard import load_billing_data, prepare_billing_data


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


def clear_session_keys(keys):
    for key in keys:
        if key in st.session_state:
            del st.session_state[key]


def render_backend_settings():
    st.markdown("#### Backend connection")
    st.write(
        "CloudSense AI uses a FastAPI backend for billing processing, "
        "anomaly detection, forecasting and cost recommendations."
    )

    with st.container(border=True):
        st.caption("Configured API address")
        st.code(get_api_url(), language=None)

        check_col, status_col = st.columns([1, 2])
        with check_col:
            check_connection = st.button(
                "Check connection",
                type="primary",
                use_container_width=True,
                key="settings_check_backend"
            )

        if check_connection:
            with st.spinner("Checking the backend health endpoint..."):
                st.session_state["settings_backend_status"] = (
                    check_backend_connection()
                )

        result = st.session_state.get("settings_backend_status")

        with status_col:
            if result and result.get("connected"):
                st.success("Backend connected")
            elif result:
                st.error("Backend unavailable")
            else:
                st.info("Connection not checked yet")

        if result and not result.get("connected"):
            st.warning(
                result.get(
                    "message",
                    "The application could not reach the backend."
                )
            )

        if result and result.get("connected") and result.get("data"):
            with st.expander("View backend health response"):
                st.json(result["data"])

    st.caption(
        "A free-tier hosting service may take a little time to wake up "
        "after a period without requests."
    )


def render_data_status():
    st.markdown("#### Current data status")
    dataframe, _, data_source = load_billing_data()
    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        st.warning("No billing data is currently available.")
        return

    source_name = (
        st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )
        if data_source == "uploaded"
        else "Sample billing dataset"
    )

    provider_count = (
        int(dataframe["Provider"].nunique())
        if "Provider" in dataframe.columns
        else 0
    )
    total_cost = float(dataframe["Cost"].sum())

    metric_cols = st.columns(3)
    metric_cols[0].metric("Billing records", f"{len(dataframe):,}")
    metric_cols[1].metric("Total cloud cost", f"{total_cost:,.2f}")
    metric_cols[2].metric("Cloud providers", f"{provider_count:,}")
    st.caption(f"Active dataset: {source_name}")

    st.markdown("**Session analysis status**")
    result_status = [
        ("Anomaly detection", "anomaly_result"),
        ("Cost forecast", "forecast_result"),
        ("Recommendations", "recommendation_result"),
        ("Generated PDF report", "generated_pdf_report")
    ]

    status_cols = st.columns(2)
    for index, (label, key) in enumerate(result_status):
        with status_cols[index % 2]:
            if st.session_state.get(key):
                st.success(f"{label} · Available")
            else:
                st.info(f"{label} · Not generated")


def render_data_management():
    st.markdown("#### Session data management")
    st.write(
        "These controls clear data held in the current Streamlit session. "
        "They do not delete files from your computer, GitHub repository or cloud provider."
    )

    with st.container(border=True):
        st.markdown("**Clear analysis results**")
        st.write(
            "Remove anomaly, forecast, recommendation and generated PDF "
            "results while keeping the currently loaded billing data."
        )
        confirm_analysis = st.checkbox(
            "I confirm that I want to clear analysis results.",
            key="confirm_clear_analysis"
        )
        if st.button(
            "Clear analysis results",
            disabled=not confirm_analysis,
            use_container_width=True,
            key="clear_analysis_button"
        ):
            clear_session_keys(ANALYSIS_KEYS)
            st.session_state["settings_notice"] = (
                "Analysis results have been cleared."
            )
            st.rerun()

    with st.container(border=True):
        st.markdown("**Clear uploaded billing data and results**")
        st.write(
            "Remove the uploaded dataset, analysis results, generated PDF "
            "and assistant chat history from this session."
        )
        confirm_billing = st.checkbox(
            "I understand that uploaded billing data and analysis results will be removed.",
            key="confirm_clear_billing"
        )
        if st.button(
            "Clear uploaded data and results",
            disabled=not confirm_billing,
            use_container_width=True,
            key="clear_billing_button"
        ):
            clear_session_keys(BILLING_KEYS)
            clear_session_keys(ANALYSIS_KEYS)
            clear_session_keys(["assistant_messages"])
            st.session_state["settings_notice"] = (
                "Uploaded data, analysis results and assistant chat history were cleared."
            )
            st.rerun()

    with st.container(border=True):
        st.markdown("**Clear assistant conversation**")
        st.write(
            "Remove chat history while keeping billing data and analysis results."
        )
        if st.button(
            "Clear chat history",
            use_container_width=True,
            key="clear_assistant_chat"
        ):
            clear_session_keys(["assistant_messages"])
            st.session_state["settings_notice"] = (
                "Assistant chat history has been cleared."
            )
            st.rerun()

    st.caption(
        "When uploaded data is cleared, the sample billing dataset is shown "
        "again if it is available in the project."
    )


def render_application_information():
    st.markdown("#### Application information")

    info = [
        ("Application", "CloudSense AI"),
        ("Version", "1.0.0"),
        ("Frontend", "Streamlit + Python"),
        ("Backend", "FastAPI + Python"),
        ("Data processing", "Pandas"),
        ("Machine learning", "Scikit-learn"),
        ("Charts", "Altair + Streamlit"),
        ("PDF reports", "ReportLab"),
        ("Deployment", "Streamlit Community Cloud + Render")
    ]

    with st.container(border=True):
        left_col, right_col = st.columns(2)
        for index, (label, value) in enumerate(info):
            target = left_col if index % 2 == 0 else right_col
            with target:
                st.markdown(f"**{label}**")
                st.write(value)
                st.divider()

    st.caption(
        "CloudSense AI · Cloud cost intelligence and optimization."
    )


def render_settings():
    st.markdown(
        '<div class="cs-section-kicker">Workspace controls</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Manage your CloudSense AI workspace")
    st.write(
        "Review the backend connection, check your active billing data, "
        "manage session results and view application details."
    )

    notice = st.session_state.pop("settings_notice", None)
    if notice:
        st.success(notice)

    backend_tab, data_tab, info_tab = st.tabs(
        [
            "Backend connection",
            "Data & session",
            "Application details"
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
