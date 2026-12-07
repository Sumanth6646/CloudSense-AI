import json

import altair as alt
import pandas as pd
import requests
import streamlit as st

from utils.api import post_json
from components.dashboard import load_billing_data, prepare_billing_data


SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]
SEVERITY_COLORS = ["#EF4444", "#F97316", "#F59E0B", "#22C55E"]


def get_billing_records():
    """Use uploaded billing records when available; otherwise use sample data."""

    billing_result = st.session_state.get("billing_result")

    if isinstance(billing_result, dict):
        records = billing_result.get("data", [])
        if records:
            filename = st.session_state.get(
                "billing_filename",
                "Uploaded billing file"
            )
            return records, filename

    dataframe, _, _ = load_billing_data()
    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        return [], None

    records = json.loads(
        dataframe.to_json(orient="records", date_format="iso")
    )
    return records, "Sample billing dataset"


def get_error_message(error):
    response = getattr(error, "response", None)

    if response is not None:
        try:
            error_data = response.json()
            return str(error_data.get("detail", error_data))
        except ValueError:
            return response.text[:500]

    return str(error)


def _render_severity_chart(anomaly_df):
    if "severity" not in anomaly_df.columns:
        st.info("Severity information was not included in this response.")
        return

    counts = (
        anomaly_df["severity"]
        .fillna("Unknown")
        .astype(str)
        .value_counts()
        .rename_axis("Severity")
        .reset_index(name="Records")
    )

    if counts.empty:
        st.info("No severity summary is available.")
        return

    domain = SEVERITY_ORDER + [
        value for value in counts["Severity"].tolist()
        if value not in SEVERITY_ORDER
    ]
    range_values = SEVERITY_COLORS + ["#64748B"] * max(0, len(domain) - 4)

    chart = (
        alt.Chart(counts)
        .mark_bar(cornerRadiusEnd=7, height=27)
        .encode(
            x=alt.X(
                "Records:Q",
                title=None,
                axis=alt.Axis(
                    labelColor="#94A3B8",
                    tickSize=0,
                    domain=False,
                    gridColor="#E2E8F0"
                )
            ),
            y=alt.Y(
                "Severity:N",
                sort=domain,
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            color=alt.Color(
                "Severity:N",
                scale=alt.Scale(domain=domain, range=range_values),
                legend=None
            ),
            tooltip=[
                alt.Tooltip("Severity:N"),
                alt.Tooltip("Records:Q", format=",")
            ]
        )
        .properties(height=max(130, 36 * len(counts)))
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(chart, use_container_width=True)


def _render_provider_chart(anomaly_df):
    if "Provider" not in anomaly_df.columns:
        st.info("Provider information was not included in the anomaly records.")
        return

    provider_counts = (
        anomaly_df["Provider"]
        .fillna("Unknown")
        .astype(str)
        .value_counts()
        .rename_axis("Provider")
        .reset_index(name="Flagged records")
        .sort_values("Flagged records", ascending=True)
    )

    if provider_counts.empty:
        st.info("No provider summary is available.")
        return

    chart = (
        alt.Chart(provider_counts)
        .mark_bar(color="#2563EB", cornerRadiusEnd=7, height=25)
        .encode(
            x=alt.X(
                "Flagged records:Q",
                title=None,
                axis=alt.Axis(
                    labelColor="#94A3B8",
                    tickSize=0,
                    domain=False,
                    gridColor="#E2E8F0"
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
                alt.Tooltip("Provider:N"),
                alt.Tooltip("Flagged records:Q", format=",")
            ]
        )
        .properties(height=max(130, 36 * len(provider_counts)))
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(chart, use_container_width=True)


def display_anomaly_results(result):
    anomalies = result.get("anomalies", [])
    total_records = int(result.get("total_records", 0) or 0)
    anomaly_count = int(result.get("anomaly_count", len(anomalies)) or 0)
    model_name = result.get("model", "Isolation Forest")

    anomaly_df = pd.DataFrame(anomalies)

    if "Cost" in anomaly_df.columns:
        anomaly_df["Cost"] = pd.to_numeric(
            anomaly_df["Cost"],
            errors="coerce"
        )
        total_anomaly_cost = float(anomaly_df["Cost"].sum())
    else:
        total_anomaly_cost = 0.0

    anomaly_percentage = (
        anomaly_count / total_records * 100
        if total_records > 0
        else 0
    )

    if "severity" in anomaly_df.columns:
        critical_high_count = int(
            anomaly_df["severity"]
            .astype(str)
            .isin(["Critical", "High"])
            .sum()
        )
    else:
        critical_high_count = 0

    st.markdown(
        '<div class="cs-section-kicker">Detection results</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Anomaly monitoring overview")
    st.caption(
        f"Analysis completed with {model_name}. Review flagged records "
        "to understand unusual spending activity."
    )

    metric_cols = st.columns(4)
    metric_cols[0].metric("Records analyzed", f"{total_records:,}")
    metric_cols[1].metric("Detected anomalies", f"{anomaly_count:,}")
    metric_cols[2].metric("Anomaly rate", f"{anomaly_percentage:.2f}%")
    metric_cols[3].metric("Critical / high", f"{critical_high_count:,}")

    with st.container(border=True):
        cost_col, note_col = st.columns([1, 2])
        with cost_col:
            st.metric("Flagged record cost", f"{total_anomaly_cost:,.2f}")
        with note_col:
            st.markdown("**What this amount means**")
            st.write(
                "This is the sum of the costs of records marked as anomalies. "
                "It is not an estimate of savings or confirmed billing errors."
            )

    if anomaly_df.empty:
        st.success(
            "No unusual billing records were detected in this analysis."
        )
        return

    st.markdown(
        '<div class="cs-section-kicker">Risk distribution</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Where anomalies are appearing")

    chart_left, chart_right = st.columns(2)
    with chart_left:
        with st.container(border=True):
            st.markdown("#### Severity breakdown")
            st.caption("Number of flagged records at each severity level.")
            _render_severity_chart(anomaly_df)

    with chart_right:
        with st.container(border=True):
            st.markdown("#### Cloud provider breakdown")
            st.caption("Distribution of flagged records by provider.")
            _render_provider_chart(anomaly_df)

    st.markdown(
        '<div class="cs-section-kicker">Investigation workspace</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Detected anomaly records")

    filter_col1, filter_col2 = st.columns([1, 2])

    with filter_col1:
        severity_values = (
            sorted(anomaly_df["severity"].dropna().astype(str).unique())
            if "severity" in anomaly_df.columns
            else []
        )
        severity_options = ["All"] + [
            value for value in SEVERITY_ORDER if value in severity_values
        ] + [
            value for value in severity_values if value not in SEVERITY_ORDER
        ]
        selected_severity = st.selectbox(
            "Severity",
            severity_options,
            key="anomaly_severity_filter"
        )

    with filter_col2:
        providers = (
            sorted(anomaly_df["Provider"].dropna().astype(str).unique())
            if "Provider" in anomaly_df.columns
            else []
        )
        selected_providers = st.multiselect(
            "Cloud provider",
            providers,
            default=providers,
            key="anomaly_provider_filter"
        )

    filtered_df = anomaly_df.copy()

    if selected_severity != "All" and "severity" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["severity"].astype(str) == selected_severity
        ]

    if "Provider" in filtered_df.columns:
        filtered_df = filtered_df[
            filtered_df["Provider"].astype(str).isin(selected_providers)
        ]

    if filtered_df.empty:
        st.info("No anomaly records match the selected filters.")
    else:
        if "Cost" in filtered_df.columns:
            filtered_df = filtered_df.sort_values(
                "Cost",
                ascending=False,
                na_position="last"
            )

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
            column for column in display_columns
            if column in filtered_df.columns
        ]

        st.dataframe(
            filtered_df[available_columns],
            use_container_width=True,
            hide_index=True
        )
        st.caption(
            f"Showing {len(filtered_df):,} of {len(anomaly_df):,} flagged records."
        )

    with st.expander("How anomaly detection works"):
        st.markdown(
            """
            **Model: Isolation Forest**

            CloudSense AI analyzes billing characteristics including cost,
            usage and cost per unit of usage. Isolation Forest identifies
            records that differ from the broader spending pattern. A fallback
            high-cost rule can also flag unusually expensive records.

            Severity levels are assigned by the backend detection logic.
            A flagged record is a signal to investigate; it does not
            automatically mean the charge is incorrect.
            """
        )


def render_anomalies():
    st.markdown(
        '<div class="cs-section-kicker">Risk monitoring</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Detect unusual cloud spending")
    st.write(
        "Review billing records that differ from normal usage and cost patterns "
        "with the Isolation Forest anomaly detection service."
    )

    records, source_name = get_billing_records()

    if not records:
        st.warning(
            "No billing records are available. Upload a CSV file from "
            "Billing Import first."
        )
        return

    source_col, count_col, action_col = st.columns([2, 1, 1.4])
    with source_col:
        st.markdown("**Current data source**")
        st.write(source_name)
    with count_col:
        st.markdown("**Available records**")
        st.write(f"{len(records):,}")
    with action_col:
        st.markdown("**Detection engine**")
        st.write("Isolation Forest")

    st.caption(
        "The current backend detection process requires at least five valid records."
    )

    if len(records) < 5:
        st.warning("Add at least five valid billing records before running detection.")
        return

    st.markdown("")
    run_col, help_col = st.columns([1, 2])
    with run_col:
        run_detection = st.button(
            "Run anomaly detection",
            type="primary",
            use_container_width=True
        )
    with help_col:
        st.caption(
            "The analysis is performed by your CloudSense AI backend using "
            "the currently selected billing dataset."
        )

    if run_detection:
        try:
            with st.spinner(
                "Scanning billing records for unusual spending patterns..."
            ):
                result = post_json("/api/anomaly/detect", records)

            if result.get("status") != "success":
                st.error("The backend could not complete anomaly detection.")
            else:
                st.session_state["anomaly_result"] = result
                st.session_state["anomaly_source"] = source_name
                st.success("Anomaly detection completed successfully.")

        except requests.exceptions.RequestException as error:
            st.error("Unable to communicate with the backend.")
            st.warning(get_error_message(error))

        except Exception as error:
            st.error(f"An unexpected error occurred: {error}")

    saved_result = st.session_state.get("anomaly_result")
    saved_source = st.session_state.get("anomaly_source")

    if saved_result:
        if saved_source != source_name:
            st.warning(
                "The billing dataset has changed since the last analysis. "
                "Run detection again to refresh these results."
            )
        else:
            display_anomaly_results(saved_result)
    else:
        st.info(
            "Run anomaly detection to see the risk summary, provider breakdown "
            "and flagged billing records."
        )
