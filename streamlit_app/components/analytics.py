import altair as alt
import pandas as pd
import streamlit as st

from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


CHART_COLORS = [
    "#2563EB",
    "#22C55E",
    "#F59E0B",
    "#EF4444",
    "#8B5CF6",
    "#06B6D4",
    "#EC4899"
]


def render_bar_chart(dataframe, category_column, value_column="Cost", color="#2563EB"):

    if dataframe.empty:
        st.info("No data available for this chart.")
        return

    chart = (
        alt.Chart(dataframe)
        .mark_bar(
            color=color,
            cornerRadiusEnd=7,
            height=24
        )
        .encode(
            x=alt.X(
                f"{value_column}:Q",
                title=None,
                axis=alt.Axis(
                    labelColor="#94A3B8",
                    tickSize=0,
                    domain=False,
                    gridColor="#E2E8F0",
                    gridDash=[3, 4]
                )
            ),
            y=alt.Y(
                f"{category_column}:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            tooltip=[
                alt.Tooltip(
                    f"{category_column}:N",
                    title=category_column
                ),
                alt.Tooltip(
                    f"{value_column}:Q",
                    title="Total cost",
                    format=",.2f"
                )
            ]
        )
        .properties(height=max(150, min(320, len(dataframe) * 38)))
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def render_analytics():

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        with st.container(border=True):

            st.markdown("### No billing data available")

            st.write(
                "Upload a billing CSV file to explore detailed cloud cost analytics."
            )

        return

    source_name = (
        st.session_state.get("billing_filename", "Uploaded billing file")
        if data_source == "uploaded"
        else "Sample billing dataset"
    )

    # --------------------------------------------------
    # FILTER PANEL
    # --------------------------------------------------

    st.markdown(
        '<div class="cs-section-kicker">Cost intelligence</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Explore your cloud spending")

    st.caption(
        f"Data source: {source_name} · "
        "All monetary values retain the unit or currency in your billing source."
    )

    with st.container(border=True):

        st.markdown("#### Refine your analysis")

        min_date = dataframe["Date"].min().date()
        max_date = dataframe["Date"].max().date()

        provider_options = (
            sorted(dataframe["Provider"].dropna().astype(str).unique())
            if "Provider" in dataframe.columns
            else []
        )

        service_options = (
            sorted(dataframe["Service"].dropna().astype(str).unique())
            if "Service" in dataframe.columns
            else []
        )

        region_options = (
            sorted(dataframe["Region"].dropna().astype(str).unique())
            if "Region" in dataframe.columns
            else []
        )

        date_col, provider_col, service_col, region_col = st.columns(4)

        with date_col:

            date_range = st.date_input(
                "Billing date range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="analytics_date_range"
            )

        with provider_col:

            selected_providers = st.multiselect(
                "Cloud providers",
                options=provider_options,
                default=provider_options,
                key="analytics_providers"
            )

        with service_col:

            selected_services = st.multiselect(
                "Cloud services",
                options=service_options,
                default=service_options,
                key="analytics_services"
            )

        with region_col:

            selected_regions = st.multiselect(
                "Regions",
                options=region_options,
                default=region_options,
                key="analytics_regions"
            )

    # --------------------------------------------------
    # FILTER DATA
    # --------------------------------------------------

    filtered_df = dataframe.copy()

    if isinstance(date_range, (tuple, list)):

        if len(date_range) == 2:

            start_date, end_date = date_range

            filtered_df = filtered_df[
                (filtered_df["Date"].dt.date >= start_date)
                & (filtered_df["Date"].dt.date <= end_date)
            ]

        elif len(date_range) == 1:

            selected_date = date_range[0]

            filtered_df = filtered_df[
                filtered_df["Date"].dt.date == selected_date
            ]

    elif date_range:

        filtered_df = filtered_df[
            filtered_df["Date"].dt.date == date_range
        ]

    if "Provider" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Provider"].astype(str).isin(selected_providers)
        ]

    if "Service" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Service"].astype(str).isin(selected_services)
        ]

    if "Region" in filtered_df.columns:

        filtered_df = filtered_df[
            filtered_df["Region"].astype(str).isin(selected_regions)
        ]

    if filtered_df.empty:

        st.warning(
            "No billing records match the selected filters. "
            "Adjust the filters to continue."
        )

        return

    # --------------------------------------------------
    # METRIC CALCULATIONS
    # --------------------------------------------------

    total_cost = float(filtered_df["Cost"].sum())
    record_count = len(filtered_df)
    active_days = max(filtered_df["Date"].dt.date.nunique(), 1)
    average_record_cost = total_cost / record_count
    average_daily_cost = total_cost / active_days

    highest_record = filtered_df.loc[
        filtered_df["Cost"].idxmax()
    ]

    provider_costs = (
        filtered_df.groupby("Provider")["Cost"].sum().sort_values(ascending=False)
        if "Provider" in filtered_df.columns
        else pd.Series(dtype=float)
    )

    service_costs = (
        filtered_df.groupby("Service")["Cost"].sum().sort_values(ascending=False)
        if "Service" in filtered_df.columns
        else pd.Series(dtype=float)
    )

    region_costs = (
        filtered_df.groupby("Region")["Cost"].sum().sort_values(ascending=False)
        if "Region" in filtered_df.columns
        else pd.Series(dtype=float)
    )

    highest_provider = (
        (str(provider_costs.index[0]), float(provider_costs.iloc[0]))
        if not provider_costs.empty
        else ("Not available", 0)
    )

    highest_service = (
        (str(service_costs.index[0]), float(service_costs.iloc[0]))
        if not service_costs.empty
        else ("Not available", 0)
    )

    # --------------------------------------------------
    # KPI SNAPSHOT
    # --------------------------------------------------

    st.divider()

    st.markdown(
        '<div class="cs-section-kicker">Analysis snapshot</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Spending summary")

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric("Total Cloud Cost", f"{total_cost:,.2f}")
    metric2.metric("Average Daily Cost", f"{average_daily_cost:,.2f}")
    metric3.metric("Billing Records", f"{record_count:,}")
    metric4.metric(
        "Highest Cost Record",
        f"{float(highest_record['Cost']):,.2f}"
    )

    st.caption(
        f"Average cost per record: {average_record_cost:,.2f} · "
        f"Active billing dates: {active_days:,}"
    )

    # --------------------------------------------------
    # SPENDING TREND
    # --------------------------------------------------

    st.divider()

    st.markdown(
        '<div class="cs-section-kicker">Spending patterns</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Spending over time")

    daily_df = (
        filtered_df
        .groupby(filtered_df["Date"].dt.normalize())["Cost"]
        .sum()
        .rename("Daily Cost")
        .reset_index()
        .rename(columns={"Date": "Billing Date"})
        .sort_values("Billing Date")
    )

    line_chart = (
        alt.Chart(daily_df)
        .mark_area(
            line={
                "color": "#2563EB",
                "strokeWidth": 3
            },
            color=alt.Gradient(
                gradient="linear",
                stops=[
                    alt.GradientStop(color="#BFDBFE", offset=0),
                    alt.GradientStop(color="#FFFFFF", offset=1)
                ],
                x1=1,
                x2=1,
                y1=0,
                y2=1
            ),
            opacity=0.85,
            interpolate="monotone"
        )
        .encode(
            x=alt.X(
                "Billing Date:T",
                title=None,
                axis=alt.Axis(
                    format="%b %d",
                    labelColor="#64748B",
                    labelAngle=0,
                    tickSize=0,
                    domain=False,
                    grid=False
                )
            ),
            y=alt.Y(
                "Daily Cost:Q",
                title=None,
                scale=alt.Scale(zero=False),
                axis=alt.Axis(
                    labelColor="#94A3B8",
                    tickSize=0,
                    domain=False,
                    gridColor="#E2E8F0",
                    gridDash=[3, 4]
                )
            ),
            tooltip=[
                alt.Tooltip(
                    "Billing Date:T",
                    title="Date",
                    format="%d %b %Y"
                ),
                alt.Tooltip(
                    "Daily Cost:Q",
                    title="Cost",
                    format=",.2f"
                )
            ]
        )
        .properties(height=300)
        .configure_view(strokeOpacity=0)
    )

    with st.container(border=True):

        st.markdown("#### Daily cloud spending")

        st.caption(
            "Total cost aggregated by billing date."
        )

        st.altair_chart(
            line_chart,
            use_container_width=True
        )

    # --------------------------------------------------
    # PROVIDER AND SERVICE BREAKDOWN
    # --------------------------------------------------

    st.markdown("### Cost distribution")

    provider_chart_df = (
        provider_costs.rename("Cost")
        .reset_index()
        if not provider_costs.empty
        else pd.DataFrame(columns=["Provider", "Cost"])
    )

    service_chart_df = (
        service_costs.head(10).rename("Cost")
        .reset_index()
        if not service_costs.empty
        else pd.DataFrame(columns=["Service", "Cost"])
    )

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.markdown("#### Cost by cloud provider")

            render_bar_chart(
                provider_chart_df,
                "Provider"
            )

    with right:

        with st.container(border=True):

            st.markdown("#### Cost by cloud service")

            render_bar_chart(
                service_chart_df,
                "Service"
            )

    # --------------------------------------------------
    # MONTHLY SPENDING
    # --------------------------------------------------

    monthly_df = filtered_df.copy()

    monthly_df["Month"] = (
        monthly_df["Date"].dt.to_period("M").astype(str)
    )

    monthly_cost = (
        monthly_df.groupby("Month")["Cost"]
        .sum()
        .reset_index()
        .sort_values("Month")
    )

    with st.container(border=True):

        st.markdown("#### Monthly spending trend")

        if len(monthly_cost) > 1:

            monthly_chart = (
                alt.Chart(monthly_cost)
                .mark_bar(
                    color="#06B6D4",
                    cornerRadiusTopLeft=6,
                    cornerRadiusTopRight=6
                )
                .encode(
                    x=alt.X(
                        "Month:N",
                        title=None,
                        axis=alt.Axis(
                            labelColor="#64748B",
                            tickSize=0,
                            domain=False
                        )
                    ),
                    y=alt.Y(
                        "Cost:Q",
                        title=None,
                        axis=alt.Axis(
                            labelColor="#94A3B8",
                            tickSize=0,
                            domain=False,
                            gridColor="#E2E8F0"
                        )
                    ),
                    tooltip=[
                        alt.Tooltip("Month:N", title="Month"),
                        alt.Tooltip("Cost:Q", title="Cost", format=",.2f")
                    ]
                )
                .properties(height=220)
                .configure_view(strokeOpacity=0)
            )

            st.altair_chart(
                monthly_chart,
                use_container_width=True
            )

        else:

            st.info(
                "More than one billing month is needed to compare monthly spending."
            )

    # --------------------------------------------------
    # TOP PROVIDER AND SERVICE INSIGHTS
    # --------------------------------------------------

    insight1, insight2 = st.columns(2)

    with insight1:

        st.markdown(
            f"""
            <div class="cs-insight-card">
                <div class="cs-insight-label">Highest spending provider</div>
                <div class="cs-insight-title">{highest_provider[0]}</div>
                <div class="cs-insight-copy">
                    Total spending: {highest_provider[1]:,.2f}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with insight2:

        st.markdown(
            f"""
            <div class="cs-insight-card">
                <div class="cs-insight-label">Highest spending service</div>
                <div class="cs-insight-title">{highest_service[0]}</div>
                <div class="cs-insight-copy">
                    Total spending: {highest_service[1]:,.2f}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # --------------------------------------------------
    # REGION BREAKDOWN
    # --------------------------------------------------

    if not region_costs.empty:

        st.divider()

        st.markdown("### Regional spending")

        region_df = (
            region_costs.rename("Total Cost")
            .reset_index()
        )

        region_df["Share of Spending"] = (
            region_df["Total Cost"] / total_cost * 100
            if total_cost > 0
            else 0
        )

        st.dataframe(
            region_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Total Cost": st.column_config.NumberColumn(
                    "Total Cost",
                    format="%.2f"
                ),
                "Share of Spending": st.column_config.NumberColumn(
                    "Share of Spending",
                    format="%.1f%%"
                )
            }
        )

    # --------------------------------------------------
    # FILTERED RECORDS
    # --------------------------------------------------

    st.divider()

    with st.expander(
        f"View filtered billing records ({record_count:,})"
    ):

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
        f"Analytics generated from {record_count:,} filtered billing records."
    )
