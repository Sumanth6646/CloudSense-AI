import pandas as pd
import altair as alt
import requests
import streamlit as st

from utils.api import upload_billing_file


REQUIRED_COLUMNS = [
    "Date",
    "Provider",
    "Service",
    "Region",
    "Usage",
    "Unit",
    "Cost"
]

CHART_COLORS = [
    "#2563EB",
    "#22C55E",
    "#F59E0B",
    "#EF4444",
    "#8B5CF6",
    "#06B6D4"
]


def get_upload_error_message(error):

    response = getattr(error, "response", None)

    if response is not None:

        try:
            error_data = response.json()
            detail = error_data.get("detail", error_data)

            if isinstance(detail, dict):

                message = detail.get(
                    "message",
                    "The backend rejected the uploaded file."
                )

                missing = detail.get("missing_columns", [])

                if missing:
                    message += " Missing columns: " + ", ".join(missing)

                return message

            return str(detail)

        except ValueError:
            return response.text[:500]

    return str(error)


def _render_breakdown_chart(summary, category_name):

    if not summary:
        st.info(f"No {category_name.lower()} summary is available.")
        return

    chart_df = pd.DataFrame(
        list(summary.items()),
        columns=[category_name, "Cost"]
    ).sort_values("Cost", ascending=True)

    chart = (
        alt.Chart(chart_df)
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
                f"{category_name}:N",
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelColor="#475569",
                    tickSize=0,
                    domain=False
                )
            ),
            tooltip=[
                alt.Tooltip(f"{category_name}:N", title=category_name),
                alt.Tooltip("Cost:Q", title="Total cost", format=",.2f")
            ]
        )
        .properties(height=max(135, min(260, len(chart_df) * 38)))
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )


def display_upload_results(result):

    records = result.get("data", [])

    records_df = pd.DataFrame(records)

    total_records = int(result.get("records", len(records)))
    total_cost = float(result.get("total_cost", 0))
    anomaly_count = int(result.get("anomaly_count", 0))

    st.markdown(
        '<div class="cs-section-kicker">Import completed</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Billing data successfully processed")

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric("Imported Records", f"{total_records:,}")
    metric2.metric("Total Cloud Cost", f"{total_cost:,.2f}")
    metric3.metric("Detected Anomalies", f"{anomaly_count:,}")
    metric4.metric(
        "Cloud Providers",
        f"{records_df['Provider'].nunique() if 'Provider' in records_df.columns else 0:,}"
    )

    st.caption(
        "Your processed records are now available in Dashboard, Analytics, "
        "Anomalies, Forecast, Recommendations and Reports."
    )

    provider_summary = result.get("provider_summary", {})
    service_summary = result.get("service_summary", {})

    st.divider()

    st.markdown("#### Cost breakdown")

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.markdown("##### Cloud provider spending")
            _render_breakdown_chart(provider_summary, "Provider")

    with right:

        with st.container(border=True):

            st.markdown("##### Service spending")
            _render_breakdown_chart(service_summary, "Service")

    st.divider()

    st.markdown("#### Processed billing records")

    if not records_df.empty:

        display_df = records_df.copy()

        if "Date" in display_df.columns:
            display_df["Date"] = pd.to_datetime(
                display_df["Date"],
                errors="coerce"
            ).dt.strftime("%Y-%m-%d")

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
            if column in display_df.columns
        ]

        st.dataframe(
            display_df[available_columns],
            use_container_width=True,
            hide_index=True
        )

    anomalies = result.get("anomalies", [])

    with st.expander(
        f"View upload-time anomaly results ({len(anomalies):,})"
    ):

        if anomalies:

            st.dataframe(
                pd.DataFrame(anomalies),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success(
                "No upload-time anomalies were returned by the billing endpoint."
            )


def render_billing_import():

    st.markdown(
        '<div class="cs-section-kicker">Billing ingestion</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Import cloud billing data")

    st.write(
        "Bring your AWS, Azure or Google Cloud billing export into "
        "CloudSense AI. Your file is validated and processed by the FastAPI backend."
    )

    with st.container(border=True):

        upload_left, upload_right = st.columns(
            [1.5, 1],
            vertical_alignment="center"
        )

        with upload_left:

            st.markdown("#### Upload your billing CSV")

            st.markdown(
                """
                <p style="color:#64748b;font-size:.88rem;line-height:1.6;">
                    Select a CSV export to validate the structure, preview
                    the records and send the file for processing.
                </p>
                """,
                unsafe_allow_html=True
            )

            st.markdown(
                """
                <div class="cs-insight-card">
                    <div class="cs-insight-label">Supported format</div>
                    <div class="cs-insight-title">CSV · Comma-separated values</div>
                    <div class="cs-insight-copy">
                        Required fields: Date, Provider, Service, Region,
                        Usage, Unit and Cost.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with upload_right:

            st.markdown(
                """
                <div style="padding:1rem 1.1rem;border-radius:17px;
                            background:linear-gradient(145deg,#eff6ff,#f0fdfa);
                            border:1px solid #dbeafe;text-align:center;">
                    <div style="font-size:2.3rem;">☁️</div>
                    <div style="font-weight:800;color:#1e3a8a;">Cloud billing import</div>
                    <div style="font-size:.76rem;color:#64748b;margin-top:.35rem;">
                        Validate · Process · Analyze
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    uploaded_file = st.file_uploader(
        "Choose your billing CSV file",
        type=["csv"],
        help="Upload a CSV containing the required CloudSense AI billing columns.",
        key="billing_csv_uploader"
    )

    if uploaded_file is not None:

        st.divider()

        st.markdown(
            '<div class="cs-section-kicker">Pre-import validation</div>',
            unsafe_allow_html=True
        )

        st.markdown("### Review your file")

        try:

            preview_df = pd.read_csv(uploaded_file)

        except Exception as error:

            st.error(f"Unable to read this CSV file: {error}")
            return

        missing_columns = [
            column
            for column in REQUIRED_COLUMNS
            if column not in preview_df.columns
        ]

        preview_col1, preview_col2, preview_col3 = st.columns(3)

        preview_col1.metric("Rows detected", f"{len(preview_df):,}")
        preview_col2.metric("Columns detected", f"{len(preview_df.columns):,}")
        preview_col3.metric("File size", f"{uploaded_file.size / 1024:.1f} KB")

        if missing_columns:

            st.error(
                "This file is missing required columns: "
                + ", ".join(missing_columns)
            )

            st.caption(
                "Please correct the column names and choose the CSV again."
            )

            st.dataframe(
                preview_df.head(8),
                use_container_width=True,
                hide_index=True
            )

            return

        if preview_df.empty:

            st.error("The selected CSV contains no billing records.")
            return

        date_values = pd.to_datetime(
            preview_df["Date"],
            errors="coerce"
        )

        cost_values = pd.to_numeric(
            preview_df["Cost"],
            errors="coerce"
        )

        invalid_dates = int(date_values.isna().sum())
        invalid_costs = int(cost_values.isna().sum())

        if invalid_dates or invalid_costs:

            st.warning(
                f"Validation notice: {invalid_dates} invalid date value(s) "
                f"and {invalid_costs} invalid cost value(s) were found. "
                "The backend will apply its own validation during processing."
            )

        else:

            st.success(
                "All seven required columns are present, and Date and Cost "
                "values look valid in the preview."
            )

        with st.container(border=True):

            st.markdown("#### CSV preview")

            st.dataframe(
                preview_df.head(10),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                f"Previewing 10 rows or fewer from {len(preview_df):,} total records."
            )

        st.markdown("#### Ready to process?")

        if st.button(
            "Process Billing CSV",
            type="primary",
            use_container_width=True,
            key="process_billing_csv"
        ):

            try:

                with st.spinner(
                    "Uploading your billing file and processing records..."
                ):

                    uploaded_file.seek(0)

                    result = upload_billing_file(uploaded_file)

                if result.get("status") != "success":

                    st.error(
                        result.get(
                            "message",
                            "The backend could not process this file."
                        )
                    )

                    return

                if not result.get("data"):

                    st.error(
                        "The backend returned no valid billing records."
                    )

                    return

                st.session_state["billing_result"] = result
                st.session_state["billing_filename"] = uploaded_file.name
                st.session_state["billing_source"] = "uploaded"

                # Clear analyses tied to the previously loaded dataset.
                for key in [
                    "anomaly_result",
                    "anomaly_source",
                    "forecast_result",
                    "forecast_source",
                    "recommendation_result",
                    "recommendation_fingerprint",
                    "recommendation_source",
                    "generated_pdf_report",
                    "generated_pdf_filename"
                ]:
                    st.session_state.pop(key, None)

                st.session_state["billing_upload_notice"] = (
                    f"{uploaded_file.name} was processed successfully."
                )

                st.rerun()

            except requests.exceptions.RequestException as error:

                st.error("Unable to communicate with the backend.")

                st.warning(
                    get_upload_error_message(error)
                )

            except Exception as error:

                st.error(
                    f"An unexpected error occurred: {error}"
                )

    # --------------------------------------------------
    # CURRENTLY LOADED DATA
    # --------------------------------------------------

    notice = st.session_state.pop(
        "billing_upload_notice",
        None
    )

    if notice:
        st.success(notice)

    previous_result = st.session_state.get("billing_result")
    previous_filename = st.session_state.get("billing_filename")

    if previous_result:

        st.divider()

        st.markdown(
            '<div class="cs-section-kicker">Current dataset</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f"### {previous_filename or 'Uploaded billing dataset'}"
        )

        display_upload_results(previous_result)

    elif uploaded_file is None:

        st.info(
            "No custom billing CSV has been uploaded in this session. "
            "The Dashboard can still display the bundled sample dataset."
        )
