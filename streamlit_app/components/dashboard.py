from pathlib import Path

import pandas as pd
import streamlit as st


def load_billing_data():
    """
    Load uploaded billing data when available.
    Otherwise, load the repository's sample CSV.
    """

    billing_result = st.session_state.get("billing_result")

    # Use data returned by the FastAPI backend
    if isinstance(billing_result, dict):

        records = billing_result.get("data", [])

        if records:
            return (
                pd.DataFrame(records),
                billing_result,
                "uploaded"
            )

    # Load sample billing data for the initial dashboard preview
    project_root = Path(__file__).resolve().parents[2]

    sample_file = (
        project_root
        / "frontend"
        / "src"
        / "data"
        / "sampleBilling.csv"
    )

    if sample_file.exists():

        dataframe = pd.read_csv(sample_file)

        return dataframe, None, "sample"

    return pd.DataFrame(), None, "empty"


def prepare_billing_data(dataframe):
    """Clean the billing data before displaying it."""

    dataframe = dataframe.copy()

    if "Cost" in dataframe.columns:
        dataframe["Cost"] = pd.to_numeric(
            dataframe["Cost"],
            errors="coerce"
        )

    if "Date" in dataframe.columns:
        dataframe["Date"] = pd.to_datetime(
            dataframe["Date"],
            errors="coerce"
        )

    if "Cost" in dataframe.columns and "Date" in dataframe.columns:
        dataframe = dataframe.dropna(
            subset=["Cost", "Date"]
        )

    return dataframe


def render_dashboard():

    st.subheader("Cloud Cost Overview")

    # -----------------------------------------
    # LOAD BILLING DATA
    # -----------------------------------------

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        st.info(
            "No billing data is available yet. "
            "Upload a CSV file from the Billing Import section."
        )

        return

    # -----------------------------------------
    # DATA SOURCE MESSAGE
    # -----------------------------------------

    if data_source == "uploaded":

        st.success(
            "Showing your uploaded billing data processed by the backend."
        )

    else:

        st.info(
            "You are viewing the sample billing dataset. "
            "Upload your own CSV from Billing Import to replace this preview."
        )

    st.caption(
        "Costs are displayed in the same currency or unit "
        "provided by your billing data."
    )

    # -----------------------------------------
    # CALCULATE DASHBOARD METRICS
    # -----------------------------------------

    total_cost = float(dataframe["Cost"].sum())

    total_records = len(dataframe)

    total_providers = (
        dataframe["Provider"].nunique()
        if "Provider" in dataframe.columns
        else 0
    )

    anomaly_count = None

    if isinstance(billing_result, dict):

        anomaly_count = billing_result.get("anomaly_count")

        if anomaly_count is None:

            anomalies = billing_result.get("anomalies", [])

            if isinstance(anomalies, list):
                anomaly_count = len(anomalies)

    # -----------------------------------------
    # DISPLAY METRIC CARDS
    # -----------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Cloud Cost",
        f"{total_cost:,.2f}"
    )

    col2.metric(
        "Billing Records",
        f"{total_records:,}"
    )

    col3.metric(
        "Cloud Providers",
        f"{total_providers:,}"
    )

    col4.metric(
        "Detected Anomalies",
        (
            f"{int(anomaly_count):,}"
            if anomaly_count is not None
            else "Pending"
        )
    )

    # -----------------------------------------
    # COST TREND AND PROVIDER BREAKDOWN
    # -----------------------------------------

    st.divider()

    left_column, right_column = st.columns(2)

    with left_column:

        st.subheader("Daily Cloud Spending")

        daily_cost = (
            dataframe
            .groupby(
                dataframe["Date"].dt.strftime("%Y-%m-%d")
            )["Cost"]
            .sum()
            .sort_index()
        )

        st.line_chart(
            daily_cost,
            use_container_width=True
        )

    with right_column:

        st.subheader("Cost by Cloud Provider")

        if "Provider" in dataframe.columns:

            provider_cost = (
                dataframe
                .groupby("Provider")["Cost"]
                .sum()
                .sort_values(ascending=False)
            )

            st.bar_chart(
                provider_cost,
                use_container_width=True
            )

        else:

            st.info("Provider information is not available.")

    # -----------------------------------------
    # SERVICE-WISE COST ANALYSIS
    # -----------------------------------------

    st.divider()

    st.subheader("Top Cloud Services by Cost")

    if "Service" in dataframe.columns:

        service_cost = (
            dataframe
            .groupby("Service")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .head(5)
        )

        st.bar_chart(
            service_cost,
            use_container_width=True
        )

    else:

        st.info("Service information is not available.")

    # -----------------------------------------
    # RECENT BILLING RECORDS
    # -----------------------------------------

    st.divider()

    st.subheader("Billing Data")

    display_dataframe = dataframe.sort_values(
        "Date",
        ascending=False
    ).copy()

    if "Date" in display_dataframe.columns:

        display_dataframe["Date"] = (
            display_dataframe["Date"].dt.strftime("%Y-%m-%d")
        )

    preferred_columns = [
        "Date",
        "Provider",
        "Service",
        "Region",
        "Usage",
        "Unit",
        "Cost"
    ]

    available_columns = [
        column
        for column in preferred_columns
        if column in display_dataframe.columns
    ]

    st.dataframe(
        display_dataframe[available_columns],
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Displaying {total_records:,} billing records."
    )