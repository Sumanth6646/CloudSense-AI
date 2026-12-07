import pandas as pd
import streamlit as st

from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


def render_analytics():

    st.subheader("Cloud Cost Analytics")

    # -----------------------------------------
    # LOAD BILLING DATA
    # -----------------------------------------

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        st.info(
            "No billing data is available. "
            "Upload a CSV file from Billing Import first."
        )

        return

    # -----------------------------------------
    # DATA SOURCE
    # -----------------------------------------

    if data_source == "uploaded":

        st.success("Analytics is using your uploaded billing data.")

    else:

        st.info(
            "Showing analytics for the sample billing dataset. "
            "Upload your own CSV to analyse your cloud spending."
        )

    st.caption(
        "All cost figures use the same currency or unit "
        "provided by your billing data."
    )

    # -----------------------------------------
    # FILTERS
    # -----------------------------------------

    st.divider()

    st.subheader("Filter Billing Data")

    filter_col1, filter_col2 = st.columns(2)

    min_date = dataframe["Date"].min().date()
    max_date = dataframe["Date"].max().date()

    with filter_col1:

        date_range = st.date_input(
            "Select date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    with filter_col2:

        providers = (
            sorted(dataframe["Provider"].dropna().astype(str).unique())
            if "Provider" in dataframe.columns
            else []
        )

        selected_providers = st.multiselect(
            "Select cloud providers",
            options=providers,
            default=providers
        )

    filter_col3, filter_col4 = st.columns(2)

    with filter_col3:

        services = (
            sorted(dataframe["Service"].dropna().astype(str).unique())
            if "Service" in dataframe.columns
            else []
        )

        selected_services = st.multiselect(
            "Select services",
            options=services,
            default=services
        )

    with filter_col4:

        regions = (
            sorted(dataframe["Region"].dropna().astype(str).unique())
            if "Region" in dataframe.columns
            else []
        )

        selected_regions = st.multiselect(
            "Select regions",
            options=regions,
            default=regions
        )

    # -----------------------------------------
    # APPLY FILTERS
    # -----------------------------------------

    filtered_df = dataframe.copy()

    if isinstance(date_range, tuple) and len(date_range) == 2:

        start_date, end_date = date_range

        filtered_df = filtered_df[
            (filtered_df["Date"].dt.date >= start_date)
            & (filtered_df["Date"].dt.date <= end_date)
        ]

    elif isinstance(date_range, tuple) and len(date_range) == 1:

        selected_date = date_range[0]

        filtered_df = filtered_df[
            filtered_df["Date"].dt.date == selected_date
        ]

    if "Provider" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Provider"].astype(str).isin(
                selected_providers
            )
        ]

    if "Service" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Service"].astype(str).isin(
                selected_services
            )
        ]

    if "Region" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Region"].astype(str).isin(
                selected_regions
            )
        ]

    # -----------------------------------------
    # CHECK FILTER RESULTS
    # -----------------------------------------

    if filtered_df.empty:

        st.warning(
            "No billing records match the selected filters. "
            "Please change your filters."
        )

        return

    # -----------------------------------------
    # CALCULATE KEY METRICS
    # -----------------------------------------

    total_cost = float(filtered_df["Cost"].sum())

    active_days = max(
        filtered_df["Date"].dt.date.nunique(),
        1
    )

    average_daily_cost = total_cost / active_days

    total_records = len(filtered_df)

    highest_provider = "Not available"

    if "Provider" in filtered_df.columns:

        provider_costs = (
            filtered_df
            .groupby("Provider")["Cost"]
            .sum()
            .sort_values(ascending=False)
        )

        if not provider_costs.empty:
            highest_provider = str(provider_costs.index[0])

    # -----------------------------------------
    # DISPLAY KEY METRICS
    # -----------------------------------------

    st.divider()

    st.subheader("Spending Summary")

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric(
        "Total Cloud Cost",
        f"{total_cost:,.2f}"
    )

    metric2.metric(
        "Average Daily Cost",
        f"{average_daily_cost:,.2f}"
    )

    metric3.metric(
        "Billing Records",
        f"{total_records:,}"
    )

    metric4.metric(
        "Highest Spending Provider",
        highest_provider
    )

    # -----------------------------------------
    # DAILY SPENDING TREND
    # -----------------------------------------

    st.divider()

    st.subheader("Daily Spending Trend")

    daily_cost = (
        filtered_df
        .groupby(filtered_df["Date"].dt.strftime("%Y-%m-%d"))["Cost"]
        .sum()
        .sort_index()
    )

    st.line_chart(
        daily_cost,
        use_container_width=True
    )

    # -----------------------------------------
    # MONTHLY SPENDING TREND
    # -----------------------------------------

    st.divider()

    st.subheader("Monthly Spending Trend")

    monthly_df = filtered_df.copy()

    monthly_df["Month"] = (
        monthly_df["Date"].dt.to_period("M").astype(str)
    )

    monthly_cost = (
        monthly_df
        .groupby("Month")["Cost"]
        .sum()
        .sort_index()
    )

    st.bar_chart(
        monthly_cost,
        use_container_width=True
    )

    # -----------------------------------------
    # PROVIDER-WISE ANALYSIS
    # -----------------------------------------

    st.divider()

    left_col, right_col = st.columns(2)

    with left_col:

        st.subheader("Provider-wise Cost")

        if "Provider" in filtered_df.columns:

            provider_cost = (
                filtered_df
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
    # SERVICE-WISE ANALYSIS
    # -----------------------------------------

    with right_col:

        st.subheader("Service-wise Cost")

        if "Service" in filtered_df.columns:

            service_cost = (
                filtered_df
                .groupby("Service")["Cost"]
                .sum()
                .sort_values(ascending=False)
                .head(10)
            )

            st.bar_chart(
                service_cost,
                use_container_width=True
            )

        else:

            st.info("Service information is not available.")

    # -----------------------------------------
    # REGION-WISE ANALYSIS
    # -----------------------------------------

    st.divider()

    st.subheader("Region-wise Spending")

    if "Region" in filtered_df.columns:

        region_cost = (
            filtered_df
            .groupby("Region")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )

        region_cost.columns = [
            "Region",
            "Total Cost"
        ]

        st.dataframe(
            region_cost,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("Region information is not available.")

    # -----------------------------------------
    # DETAILED FILTERED DATA
    # -----------------------------------------

    st.divider()

    with st.expander("View Filtered Billing Records"):

        display_df = filtered_df.sort_values(
            "Date",
            ascending=False
        ).copy()

        display_df["Date"] = (
            display_df["Date"].dt.strftime("%Y-%m-%d")
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        f"Analytics generated from {total_records:,} filtered billing records."
    )