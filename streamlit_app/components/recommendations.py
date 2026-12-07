import hashlib
import json
from html import escape

import altair as alt
import pandas as pd
import requests
import streamlit as st

from utils.api import post_json
from components.dashboard import load_billing_data, prepare_billing_data


PRIORITY_ORDER = ["High", "Medium", "Low"]
PRIORITY_COLORS = ["#EF4444", "#F59E0B", "#22C55E"]


def get_recommendation_records():
    dataframe, billing_result, data_source = load_billing_data()
    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        return [], None, None

    if data_source == "uploaded":
        source_name = st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )
        records = billing_result.get("data", []) if isinstance(
            billing_result,
            dict
        ) else []
    else:
        source_name = "Sample billing dataset"
        records = json.loads(
            dataframe.to_json(
                orient="records",
                date_format="iso"
            )
        )

    if not records:
        return [], source_name, None

    serialized_records = json.dumps(
        records,
        sort_keys=True,
        default=str
    )
    dataset_fingerprint = hashlib.sha256(
        serialized_records.encode("utf-8")
    ).hexdigest()

    return records, source_name, dataset_fingerprint


def validate_recommendation_result(result):
    required_fields = [
        "total_cost",
        "total_potential_savings",
        "recommendation_count",
        "recommendations"
    ]
    missing_fields = [
        field for field in required_fields
        if field not in result
    ]
    if missing_fields:
        raise ValueError(
            "The backend response is missing fields: "
            + ", ".join(missing_fields)
        )
    if not isinstance(result["recommendations"], list):
        raise ValueError(
            "The backend returned an invalid recommendations list."
        )


def _priority_icon(priority):
    return {
        "High": "🔴",
        "Medium": "🟠",
        "Low": "🟢"
    }.get(str(priority), "⚪")


def display_recommendation_card(recommendation):
    priority = str(recommendation.get("priority", "Medium"))
    title = str(
        recommendation.get(
            "title",
            "Cloud optimization opportunity"
        )
    )
    description = str(
        recommendation.get(
            "description",
            "Review this service to identify possible cost savings."
        )
    )
    service = str(recommendation.get("service", "Not specified"))
    reason = str(recommendation.get("reason", "Cost optimization opportunity"))
    savings = float(recommendation.get("savings", 0) or 0)

    with st.container(border=True):
        title_col, priority_col = st.columns([4, 1])

        with title_col:
            st.markdown(f"#### {escape(title)}")

        with priority_col:
            st.markdown(f"**{_priority_icon(priority)} {escape(priority)}**")

        st.write(description)
        st.divider()

        detail_col1, detail_col2 = st.columns(2)
        with detail_col1:
            st.caption("SERVICE")
            st.markdown(f"**{escape(service)}**")
        with detail_col2:
            st.caption("ESTIMATED SAVINGS")
            st.markdown(f"**{savings:,.2f}**")

        st.caption(f"Reason: {reason}")


def _render_priority_chart(recommendations):
    counts = {
        priority: sum(
            1 for item in recommendations
            if item.get("priority", "Medium") == priority
        )
        for priority in PRIORITY_ORDER
    }

    priority_df = pd.DataFrame(
        [
            {"Priority": priority, "Recommendations": count}
            for priority, count in counts.items()
        ]
    )

    chart = (
        alt.Chart(priority_df)
        .mark_bar(cornerRadiusEnd=7, height=27)
        .encode(
            x=alt.X(
                "Recommendations:Q",
                title=None,
                axis=alt.Axis(
                    labelColor="#94A3B8",
                    tickSize=0,
                    domain=False,
                    gridColor="#E2E8F0"
                )
            ),
            y=alt.Y(
                "Priority:N",
                sort=PRIORITY_ORDER,
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            color=alt.Color(
                "Priority:N",
                scale=alt.Scale(
                    domain=PRIORITY_ORDER,
                    range=PRIORITY_COLORS
                ),
                legend=None
            ),
            tooltip=[
                alt.Tooltip("Priority:N"),
                alt.Tooltip("Recommendations:Q", format=",")
            ]
        )
        .properties(height=150)
        .configure_view(strokeOpacity=0)
    )
    st.altair_chart(chart, use_container_width=True)


def _render_savings_chart(recommendations):
    savings_by_service = {}

    for item in recommendations:
        service = str(item.get("service", "Other"))
        savings = float(item.get("savings", 0) or 0)
        savings_by_service[service] = (
            savings_by_service.get(service, 0) + savings
        )

    savings_df = pd.DataFrame(
        [
            {"Service": service, "Potential savings": savings}
            for service, savings in savings_by_service.items()
        ]
    ).sort_values("Potential savings", ascending=False)

    if savings_df.empty:
        st.info("No service-level savings breakdown is available.")
        return

    chart = (
        alt.Chart(savings_df)
        .mark_bar(color="#22C55E", cornerRadiusEnd=7, height=25)
        .encode(
            x=alt.X(
                "Potential savings:Q",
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
                "Service:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            tooltip=[
                alt.Tooltip("Service:N"),
                alt.Tooltip("Potential savings:Q", format=",.2f")
            ]
        )
        .properties(height=max(150, 34 * len(savings_df)))
        .configure_view(strokeOpacity=0)
    )
    st.altair_chart(chart, use_container_width=True)


def display_recommendation_results(result):
    recommendations = result.get("recommendations", [])
    total_cost = float(result.get("total_cost", 0) or 0)
    total_savings = float(
        result.get("total_potential_savings", 0) or 0
    )
    recommendation_count = int(
        result.get("recommendation_count", len(recommendations)) or 0
    )

    savings_percentage = (
        total_savings / total_cost * 100
        if total_cost > 0
        else 0
    )

    st.markdown(
        '<div class="cs-section-kicker">Optimization summary</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Cost optimization overview")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Total cloud cost", f"{total_cost:,.2f}")
    metric_cols[1].metric("Potential savings", f"{total_savings:,.2f}")
    metric_cols[2].metric("Recommendations", f"{recommendation_count:,}")
    metric_cols[3].metric("Potential savings rate", f"{savings_percentage:.2f}%")

    st.caption(
        "Potential savings are estimates produced by the recommendation engine. "
        "They are not guaranteed reductions in your actual bill."
    )

    if not recommendations:
        st.success(
            "No specific optimization opportunities were generated "
            "for this billing dataset."
        )
        return

    st.markdown(
        '<div class="cs-section-kicker">Opportunity analysis</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Recommendation breakdown")

    chart_left, chart_right = st.columns([1, 1.5])
    with chart_left:
        with st.container(border=True):
            st.markdown("#### Priority distribution")
            st.caption("How the opportunities are classified.")
            _render_priority_chart(recommendations)

    with chart_right:
        with st.container(border=True):
            st.markdown("#### Potential savings by service")
            st.caption("Estimated savings grouped by the affected service.")
            _render_savings_chart(recommendations)

    st.markdown(
        '<div class="cs-section-kicker">Action center</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Optimization opportunities")

    filter_col1, filter_col2 = st.columns([1, 2])
    with filter_col1:
        selected_priority = st.selectbox(
            "Priority",
            ["All"] + PRIORITY_ORDER,
            key="recommendation_priority_filter"
        )

    with filter_col2:
        all_services = sorted(
            {
                str(item.get("service", "Other"))
                for item in recommendations
            }
        )
        selected_services = st.multiselect(
            "Service",
            options=all_services,
            default=all_services,
            key="recommendation_service_filter"
        )

    filtered_recommendations = [
        item for item in recommendations
        if (
            selected_priority == "All"
            or item.get("priority", "Medium") == selected_priority
        )
        and str(item.get("service", "Other")) in selected_services
    ]

    if not filtered_recommendations:
        st.info("No recommendations match the selected filters.")
    else:
        for start in range(0, len(filtered_recommendations), 2):
            card_cols = st.columns(2)
            for offset, column in enumerate(card_cols):
                item_index = start + offset
                if item_index < len(filtered_recommendations):
                    with column:
                        display_recommendation_card(
                            filtered_recommendations[item_index]
                        )

    with st.expander("View recommendation summary table"):
        summary_rows = [
            {
                "Title": item.get("title", ""),
                "Service": item.get("service", ""),
                "Priority": item.get("priority", ""),
                "Potential savings": item.get("savings", 0),
                "Reason": item.get("reason", "")
            }
            for item in recommendations
        ]
        st.dataframe(
            pd.DataFrame(summary_rows),
            use_container_width=True,
            hide_index=True
        )

    with st.expander("How recommendations are generated"):
        st.markdown(
            """
            **CloudSense AI Recommendation Engine**

            The rule-based recommendation engine reviews the billing data and
            identifies possible cost optimization opportunities. It considers
            service-level spending, cost concentration, compute, storage,
            database spending and usage patterns.

            Each suggestion includes a priority and an explanation of the
            opportunity. Review the related cloud resource and its workload
            before making operational changes. Potential savings are estimates,
            not guaranteed bill reductions.
            """
        )


def render_recommendations():
    st.markdown(
        '<div class="cs-section-kicker">Optimization intelligence</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Find opportunities to reduce cloud costs")
    st.write(
        "Explore explainable recommendations based on service-level spending "
        "and usage patterns in your billing records."
    )

    records, source_name, dataset_fingerprint = (
        get_recommendation_records()
    )

    if not records:
        st.warning(
            "No billing records are available. Upload a CSV file from "
            "Billing Import first."
        )
        return

    source_col, records_col, status_col = st.columns([2, 1, 1.3])
    with source_col:
        st.markdown("**Current data source**")
        st.write(source_name)
    with records_col:
        st.markdown("**Billing records**")
        st.write(f"{len(records):,}")
    with status_col:
        st.markdown("**Recommendation engine**")
        st.write("Rule-based analysis")

    action_col, note_col = st.columns([1, 2])
    with action_col:
        generate = st.button(
            "Generate recommendations",
            type="primary",
            use_container_width=True
        )
    with note_col:
        st.caption(
            "The backend reviews your current billing data and returns "
            "prioritized optimization opportunities."
        )

    if generate:
        try:
            with st.spinner(
                "Reviewing service costs and preparing recommendations..."
            ):
                result = post_json(
                    "/api/recommendations/generate",
                    records
                )

            if result.get("status") != "success":
                st.error(
                    "The backend could not generate recommendations."
                )
            else:
                validate_recommendation_result(result)
                st.session_state["recommendation_result"] = result
                st.session_state["recommendation_fingerprint"] = (
                    dataset_fingerprint
                )
                st.session_state["recommendation_source"] = source_name
                st.success("Cost recommendations generated successfully.")

        except requests.exceptions.RequestException as error:
            st.error("Unable to communicate with the backend.")
            response = getattr(error, "response", None)
            if response is not None:
                try:
                    detail = response.json().get(
                        "detail",
                        "Recommendation request failed."
                    )
                except ValueError:
                    detail = response.text[:500]
                st.warning(str(detail))
            else:
                st.warning(str(error))

        except Exception as error:
            st.error(f"Unable to generate recommendations: {error}")

    saved_result = st.session_state.get("recommendation_result")
    saved_fingerprint = st.session_state.get("recommendation_fingerprint")

    if saved_result:
        if saved_fingerprint != dataset_fingerprint:
            st.warning(
                "Your billing data has changed since the previous analysis. "
                "Generate recommendations again to refresh the results."
            )
        else:
            display_recommendation_results(saved_result)
    else:
        st.info(
            "Generate recommendations to view prioritized opportunities, "
            "estimated savings and service-level breakdowns."
        )
