import json

import pandas as pd
import requests
import streamlit as st

from utils.api import post_json
from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


# --------------------------------------------------
# GET BILLING RECORDS
# --------------------------------------------------

def get_billing_records():

    billing_result = st.session_state.get("billing_result")

    # Prefer the uploaded billing data
    if isinstance(billing_result, dict):

        records = billing_result.get("data", [])

        if records:

            filename = st.session_state.get(
                "billing_filename",
                "Uploaded billing file"
            )

            return records, filename

    # Otherwise use the sample dataset
    dataframe, _, source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        return [], None

    # Convert pandas data into JSON-compatible Python records
    records = json.loads(
        dataframe.to_json(
            orient="records",
            date_format="iso"
        )
    )

    return records, "Sample billing dataset"


# --------------------------------------------------
# GET ERROR MESSAGE
# --------------------------------------------------

def get_error_message(error):

    response = getattr(error, "response", None)

    if response is not None:

        try:

            error_data = response.json()

            return str(
                error_data.get(
                    "detail",
                    error_data
                )
            )

        except ValueError:

            return response.text[:500]

    return str(error)


# --------------------------------------------------
# DISPLAY ANOMALY RESULTS
# --------------------------------------------------

def display_anomaly_results(result):

    anomalies = result.get("anomalies", [])

    total_records = result.get("total_records", 0)

    anomaly_count = result.get("anomaly_count", len(anomalies))

    model_name = result.get(
        "model",
        "Isolation Forest"
    )

    st.success(
        f"Analysis completed successfully using {model_name}."
    )

    # -----------------------------------------
    # SUMMARY METRICS
    # -----------------------------------------

    anomaly_percentage = (
        (anomaly_count / total_records) * 100
        if total_records > 0
        else 0
    )

    anomaly_df = pd.DataFrame(anomalies)

    total_anomaly_cost = (
        float(anomaly_df["Cost"].sum())
        if not anomaly_df.empty and "Cost" in anomaly_df.columns
        else 0
    )

    critical_high_count = 0

    if not anomaly_df.empty and "severity" in anomaly_df.columns:

        critical_high_count = int(
            anomaly_df["severity"]
            .isin(["Critical", "High"])
            .sum()
        )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Records Analyzed",
        f"{total_records:,}"
    )

    col2.metric(
        "Detected Anomalies",
        f"{anomaly_count:,}"
    )

    col3.metric(
        "Anomaly Percentage",
        f"{anomaly_percentage:.2f}%"
    )

    col4.metric(
        "Critical / High",
        f"{critical_high_count:,}"
    )

    st.metric(
        "Total Cost of Flagged Records",
        f"{total_anomaly_cost:,.2f}"
    )

    st.caption(
        "The flagged cost is the sum of the costs of detected records. "
        "It is not an estimate of savings."
    )

    st.divider()

    # -----------------------------------------
    # HANDLE ZERO ANOMALIES
    # -----------------------------------------

    if anomaly_df.empty:

        st.success(
            "No unusual billing records were detected "
            "in the selected dataset."
        )

        return

    # -----------------------------------------
    # SEVERITY SUMMARY
    # -----------------------------------------

    st.subheader("Anomaly Severity Overview")

    severity_order = [
        "Critical",
        "High",
        "Medium",
        "Low"
    ]

    severity_counts = (
        anomaly_df["severity"]
        .value_counts()
        .reindex(severity_order, fill_value=0)
    )

    metric_columns = st.columns(4)

    for index, severity in enumerate(severity_order):

        metric_columns[index].metric(
            severity,
            int(severity_counts[severity])
        )

    st.bar_chart(
        severity_counts,
        use_container_width=True
    )

    # -----------------------------------------
    # PROVIDER-WISE ANOMALIES
    # -----------------------------------------

    if "Provider" in anomaly_df.columns:

        st.divider()

        st.subheader("Anomalies by Cloud Provider")

        provider_counts = (
            anomaly_df["Provider"]
            .value_counts()
        )

        st.bar_chart(
            provider_counts,
            use_container_width=True
        )

    # -----------------------------------------
    # FILTER ANOMALY RECORDS
    # -----------------------------------------

    st.divider()

    st.subheader("Detected Anomaly Records")

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        selected_severity = st.selectbox(
            "Filter by severity",
            options=[
                "All",
                "Critical",
                "High",
                "Medium",
                "Low"
            ]
        )

    with filter_col2:

        providers = sorted(
            anomaly_df["Provider"]
            .dropna()
            .astype(str)
            .unique()
        ) if "Provider" in anomaly_df.columns else []

        selected_providers = st.multiselect(
            "Filter by provider",
            options=providers,
            default=providers
        )

    filtered_df = anomaly_df.copy()

    if selected_severity != "All":

        filtered_df = filtered_df[
            filtered_df["severity"] == selected_severity
        ]

    if "Provider" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Provider"].astype(str).isin(
                selected_providers
            )
        ]

    if filtered_df.empty:

        st.info(
            "No anomaly records match the selected filters."
        )

    else:

        display_columns = [
            "Date",
            "Provider",
            "Service",
            "Region",
            "Cost",
            "anomaly_score",
            "severity",
            "status"
        ]

        available_columns = [
            column
            for column in display_columns
            if column in filtered_df.columns
        ]

        filtered_df = filtered_df.sort_values(
            "Cost",
            ascending=False
        )

        st.dataframe(
            filtered_df[available_columns],
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"Displaying {len(filtered_df):,} anomaly records."
        )

    # -----------------------------------------
    # MODEL INFORMATION
    # -----------------------------------------

    with st.expander("How does anomaly detection work?"):

        st.markdown(
            """
            **Model: Isolation Forest**

            CloudSense AI analyzes billing records using:

            - Cost
            - Usage
            - Cost per unit of usage

            The model identifies records that differ from
            the general spending pattern.

            A fallback cost-spike rule also helps identify
            unusually high billing records.

            **Severity levels** are assigned using cost
            percentiles in the backend detection logic.

            An anomaly is a record worth reviewing. It does
            not automatically mean that the expense is an error.
            """
        )


# --------------------------------------------------
# ANOMALIES PAGE
# --------------------------------------------------

def render_anomalies():

    st.subheader("AI-Based Anomaly Detection")

    st.write(
        "Identify unusual cloud spending patterns "
        "using the Isolation Forest machine learning model."
    )

    records, source_name = get_billing_records()

    if not records:

        st.warning(
            "No billing records are available. "
            "Upload a CSV file from Billing Import first."
        )

        return

    st.info(
        f"Data source: {source_name} | "
        f"Records available: {len(records):,}"
    )

    st.caption(
        "The backend requires at least five valid records "
        "for its current Isolation Forest detection process."
    )

    # -----------------------------------------
    # RUN DETECTION
    # -----------------------------------------

    if st.button(
        "Run Anomaly Detection",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner(
                "Analyzing billing records with Isolation Forest..."
            ):

                result = post_json(
                    "/api/anomaly/detect",
                    records
                )

            if result.get("status") != "success":

                st.error(
                    "The backend could not complete anomaly detection."
                )

            else:

                st.session_state["anomaly_result"] = result

                st.session_state["anomaly_source"] = source_name

                st.success(
                    "Anomaly detection completed."
                )

        except requests.exceptions.RequestException as error:

            st.error(
                "Unable to communicate with the backend."
            )

            st.warning(
                get_error_message(error)
            )

        except Exception as error:

            st.error(
                f"An unexpected error occurred: {error}"
            )

    # -----------------------------------------
    # DISPLAY PREVIOUS RESULTS
    # -----------------------------------------

    saved_result = st.session_state.get(
        "anomaly_result"
    )

    saved_source = st.session_state.get(
        "anomaly_source"
    )

    if saved_result:

        if saved_source != source_name:

            st.warning(
                "The billing dataset has changed since the last "
                "analysis. Run detection again to refresh the results."
            )

        else:

            st.divider()

            display_anomaly_results(saved_result)

    else:

        st.info(
            "Click 'Run Anomaly Detection' to analyze your billing data."
        )