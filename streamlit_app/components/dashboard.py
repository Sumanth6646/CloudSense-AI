from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


CHART_COLORS = [
    "#2563EB",
    "#22C55E",
    "#F59E0B",
    "#EF4444",
    "#8B5CF6",
    "#06B6D4",
    "#EC4899"
]


def load_billing_data():
    """
    Load uploaded billing data when available.
    Otherwise, load the repository's sample CSV.
    """

    billing_result = st.session_state.get("billing_result")

    if isinstance(billing_result, dict):

        records = billing_result.get("data", [])

        if records:
            return (
                pd.DataFrame(records),
                billing_result,
                "uploaded"
            )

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


def render_spending_chart(dataframe):
    """Render an interactive daily spending area and line chart."""

    daily = (
        dataframe
        .groupby(dataframe["Date"].dt.normalize())["Cost"]
        .sum()
        .rename("Cost")
        .reset_index()
        .rename(columns={"Date": "Billing Date"})
        .sort_values("Billing Date")
    )

    base = alt.Chart(daily).encode(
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
            "Cost:Q",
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
                "Cost:Q",
                title="Cloud cost",
                format=",.2f"
            )
        ]
    )

    area = base.mark_area(
        color="#DBEAFE",
        opacity=0.78,
        interpolate="monotone"
    )

    line = base.mark_line(
        color="#2563EB",
        strokeWidth=3,
        point=True,
        interpolate="monotone"
    )

    chart = (
        (area + line)
        .properties(height=285)
        .configure_view(strokeOpacity=0)
        .configure_axis(
            labelFont="Inter",
            titleFont="Inter"
        )
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def render_service_distribution(dataframe):
    """Render an interactive service-cost donut chart."""

    if "Service" not in dataframe.columns:
        st.info("Service information is not available.")
        return

    service_cost = (
        dataframe
        .groupby("Service")["Cost"]
        .sum()
        .reset_index()
        .sort_values("Cost", ascending=False)
    )

    chart = (
        alt.Chart(service_cost)
        .mark_arc(
            innerRadius=66,
            outerRadius=108,
            cornerRadius=5,
            padAngle=0.025,
            stroke="white",
            strokeWidth=2
        )
        .encode(
            theta=alt.Theta("Cost:Q"),
            color=alt.Color(
                "Service:N",
                title=None,
                scale=alt.Scale(range=CHART_COLORS),
                legend=alt.Legend(
                    orient="bottom",
                    direction="horizontal",
                    labelColor="#64748B",
                    labelFontSize=10,
                    symbolType="circle"
                )
            ),
            tooltip=[
                alt.Tooltip("Service:N", title="Service"),
                alt.Tooltip(
                    "Cost:Q",
                    title="Total cost",
                    format=",.2f"
                )
            ]
        )
        .properties(height=285)
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def render_provider_chart(dataframe):
    """Render a compact horizontal provider-cost chart."""

    if "Provider" not in dataframe.columns:
        st.info("Provider information is not available.")
        return

    provider_cost = (
        dataframe
        .groupby("Provider")["Cost"]
        .sum()
        .reset_index()
        .sort_values("Cost", ascending=True)
    )

    chart = (
        alt.Chart(provider_cost)
        .mark_bar(
            color="#2563EB",
            cornerRadiusEnd=7,
            height=24
        )
        .encode(
            x=alt.X(
                "Cost:Q",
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
                "Provider:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            tooltip=[
                alt.Tooltip("Provider:N", title="Provider"),
                alt.Tooltip(
                    "Cost:Q",
                    title="Total cost",
                    format=",.2f"
                )
            ]
        )
        .properties(height=170)
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def render_dashboard():

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        st.info(
            "No billing data is available yet. "
            "Upload a CSV file from the Billing Import section."
        )

        return

    # --------------------------------------------------
    # DATA SOURCE
    # --------------------------------------------------

    if data_source == "uploaded":

        source_name = st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )

        st.success(
            f"Live billing dataset · {source_name}"
        )

    else:

        st.info(
            "Sample data preview · Upload your own CSV from Billing Import "
            "to replace this dataset."
        )

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    total_cost = float(dataframe["Cost"].sum())
    total_records = len(dataframe)

    ordered_data = dataframe.sort_values("Date")

    first_cost = float(ordered_data.iloc[0]["Cost"])
    last_cost = float(ordered_data.iloc[-1]["Cost"])

    spending_change = (
        ((last_cost - first_cost) / first_cost) * 100
        if first_cost > 0
        else 0
    )

    anomaly_result = st.session_state.get("anomaly_result")

    if anomaly_result:

        anomaly_count = int(
            anomaly_result.get(
                "anomaly_count",
                len(anomaly_result.get("anomalies", []))
            )
        )

        anomaly_label = f"{anomaly_count:,}"

    elif isinstance(billing_result, dict) and billing_result.get("anomaly_count") is not None:

        anomaly_count = int(billing_result["anomaly_count"])
        anomaly_label = f"{anomaly_count:,}"

    else:

        anomaly_count = 0
        anomaly_label = "Pending"

    recommendation_result = st.session_state.get(
        "recommendation_result"
    )

    potential_savings = (
        float(
            recommendation_result.get(
                "total_potential_savings",
                0
            )
        )
        if recommendation_result
        else 0
    )

    savings_label = (
        f"{potential_savings:,.2f}"
        if recommendation_result
        else "Pending"
    )

    # --------------------------------------------------
    # KPI CARDS
    # --------------------------------------------------

    st.markdown(
        '<div class="cs-section-kicker">Executive snapshot</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Your cloud at a glance")

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric(
        "Total Cloud Cost",
        f"{total_cost:,.2f}",
        help="Sum of costs in the currently loaded billing data."
    )

    metric2.metric(
        "Spending Change",
        f"{spending_change:+.1f}%",
        help="Change between the first and last billing-record costs, not a month-over-month growth rate."
    )

    metric3.metric(
        "Active Anomalies",
        anomaly_label,
        help="Run Anomaly Detection to refresh the current result."
    )

    metric4.metric(
        "Potential Savings",
        savings_label,
        help="Estimated savings from the recommendation engine. Run Recommendations to populate this value."
    )

    st.caption(
        f"{total_records:,} billing records · "
        f"{dataframe['Provider'].nunique() if 'Provider' in dataframe.columns else 0} cloud providers · "
        "Cost figures retain the unit or currency in the source billing data."
    )

    st.divider()

    # --------------------------------------------------
    # MAIN CHARTS
    # --------------------------------------------------

    st.markdown(
        '<div class="cs-section-kicker">Spending intelligence</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Understand where your cloud budget goes")

    chart_left, chart_right = st.columns([1.65, 1])

    with chart_left:

        with st.container(border=True):

            st.markdown("#### Cloud Cost Trend")

            st.caption(
                "Daily spending across the loaded billing dataset."
            )

            render_spending_chart(dataframe)

    with chart_right:

        with st.container(border=True):

            st.markdown("#### Service Cost Distribution")

            st.caption(
                "Share of total cloud spending by service."
            )

            render_service_distribution(dataframe)

    # --------------------------------------------------
    # PROVIDER COSTS
    # --------------------------------------------------

    with st.container(border=True):

        st.markdown("#### Provider Spending")

        st.caption(
            "Compare total costs across cloud providers."
        )

        render_provider_chart(dataframe)

    # --------------------------------------------------
    # AUTOMATED INSIGHTS
    # --------------------------------------------------

    provider_summary = {}

    if "Provider" in dataframe.columns:

        provider_summary = (
            dataframe
            .groupby("Provider")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )

    service_summary = {}

    if "Service" in dataframe.columns:

        service_summary = (
            dataframe
            .groupby("Service")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )

    highest_provider = (
        next(iter(provider_summary.items()))
        if provider_summary
        else ("Not available", 0)
    )

    highest_service = (
        next(iter(service_summary.items()))
        if service_summary
        else ("Not available", 0)
    )

    st.markdown(
        '<div class="cs-section-kicker">Automated observations</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Cloud cost insights")

    insight1, insight2, insight3 = st.columns(3)

    with insight1:

        st.markdown(
            f"""
            <div class="cs-insight-card">
                <div class="cs-insight-label">Top provider</div>
                <div class="cs-insight-title">{escape(str(highest_provider[0]))}</div>
                <div class="cs-insight-copy">Highest provider spend: {float(highest_provider[1]):,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with insight2:

        st.markdown(
            f"""
            <div class="cs-insight-card">
                <div class="cs-insight-label">Top service</div>
                <div class="cs-insight-title">{escape(str(highest_service[0]))}</div>
                <div class="cs-insight-copy">Highest service spend: {float(highest_service[1]):,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with insight3:

        if recommendation_result:

            insight_title = "Optimization identified"

            insight_copy = (
                f"{len(recommendation_result.get('recommendations', []))} "
                "recommendations are ready to review."
            )

        else:

            insight_title = "Explore savings"

            insight_copy = (
                "Generate cost recommendations to identify "
                "possible optimization opportunities."
            )

        st.markdown(
            f"""
            <div class="cs-insight-card">
                <div class="cs-insight-label">Optimization</div>
                <div class="cs-insight-title">{escape(insight_title)}</div>
                <div class="cs-insight-copy">{escape(insight_copy)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # --------------------------------------------------
    # RECENT ANOMALIES
    # --------------------------------------------------

    st.divider()

    st.markdown(
        '<div class="cs-section-kicker">Risk monitoring</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Recent cost anomalies")

    if anomaly_result:

        anomalies = anomaly_result.get("anomalies", [])

        if anomalies:

            anomaly_df = pd.DataFrame(anomalies)

            display_columns = [
                "Date",
                "Provider",
                "Service",
                "Cost",
                "severity"
            ]

            available_columns = [
                column
                for column in display_columns
                if column in anomaly_df.columns
            ]

            st.dataframe(
                anomaly_df[available_columns].head(5),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success(
                "No unusual spending was detected in the latest analysis."
            )

    else:

        st.info(
            "Run Anomaly Detection to display flagged billing records here."
        )

    # --------------------------------------------------
    # RECENT BILLING RECORDS
    # --------------------------------------------------

    st.divider()

    st.markdown(
        '<div class="cs-section-kicker">Billing activity</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Recent billing records")

    display_dataframe = dataframe.sort_values(
        "Date",
        ascending=False
    ).head(12).copy()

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
        f"Showing the latest {len(display_dataframe):,} of "
        f"{total_records:,} billing records."
    )
