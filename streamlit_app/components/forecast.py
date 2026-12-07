import json

import altair as alt
import pandas as pd
import requests
import streamlit as st

from utils.api import post_json
from components.dashboard import load_billing_data, prepare_billing_data


def get_forecast_records():
    dataframe, _, data_source = load_billing_data()
    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        return [], None, None

    source_name = (
        st.session_state.get("billing_filename", "Uploaded billing file")
        if data_source == "uploaded"
        else "Sample billing dataset"
    )

    required_columns = ["Date", "Cost"]
    missing_columns = [
        column for column in required_columns
        if column not in dataframe.columns
    ]
    if missing_columns:
        return [], source_name, None

    dataframe["Date"] = pd.to_datetime(
        dataframe["Date"],
        errors="coerce"
    )
    dataframe["Cost"] = pd.to_numeric(
        dataframe["Cost"],
        errors="coerce"
    )
    dataframe = dataframe.dropna(subset=["Date", "Cost"])

    if dataframe.empty:
        return [], source_name, None

    dataframe["Date"] = dataframe["Date"].dt.strftime("%Y-%m-%d")
    records = json.loads(dataframe.to_json(orient="records"))
    return records, source_name, dataframe


def validate_forecast_result(result):
    required_fields = [
        "forecast",
        "predicted_total",
        "average_daily_cost",
        "trend_percentage"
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
    if not isinstance(result["forecast"], list) or not result["forecast"]:
        raise ValueError("The backend did not return valid forecast records.")


def _build_forecast_chart(forecast_df, dataframe):
    historical = dataframe.copy()
    historical["Date"] = pd.to_datetime(historical["Date"], errors="coerce")
    historical["Cost"] = pd.to_numeric(historical["Cost"], errors="coerce")
    historical = historical.dropna(subset=["Date", "Cost"])

    historical_daily = (
        historical.groupby(historical["Date"].dt.normalize())["Cost"]
        .sum()
        .reset_index()
        .rename(columns={"Date": "Date", "Cost": "Cost"})
    )
    historical_daily["Series"] = "Historical"

    predicted_daily = forecast_df[["date", "predicted_cost"]].copy()
    predicted_daily["Date"] = pd.to_datetime(
        predicted_daily["date"],
        errors="coerce"
    ).dt.normalize()
    predicted_daily["Cost"] = pd.to_numeric(
        predicted_daily["predicted_cost"],
        errors="coerce"
    )
    predicted_daily = predicted_daily.dropna(subset=["Date", "Cost"])
    predicted_daily = predicted_daily[["Date", "Cost"]]
    predicted_daily["Series"] = "Predicted"

    chart_data = pd.concat(
        [
            historical_daily[["Date", "Cost", "Series"]],
            predicted_daily[["Date", "Cost", "Series"]]
        ],
        ignore_index=True
    ).sort_values("Date")

    chart = (
        alt.Chart(chart_data)
        .mark_line(
            point=alt.OverlayMarkDef(
                filled=True,
                size=55
            ),
            strokeWidth=3
        )
        .encode(
            x=alt.X(
                "Date:T",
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
            color=alt.Color(
                "Series:N",
                scale=alt.Scale(
                    domain=["Historical", "Predicted"],
                    range=["#2563EB", "#8B5CF6"]
                ),
                legend=alt.Legend(
                    title=None,
                    orient="top",
                    labelColor="#64748B",
                    symbolType="stroke"
                )
            ),
            strokeDash=alt.StrokeDash(
                "Series:N",
                scale=alt.Scale(
                    domain=["Historical", "Predicted"],
                    range=[[1, 0], [6, 4]]
                ),
                legend=None
            ),
            tooltip=[
                alt.Tooltip("Date:T", title="Date", format="%d %b %Y"),
                alt.Tooltip("Series:N", title="Data"),
                alt.Tooltip("Cost:Q", title="Cost", format=",.2f")
            ]
        )
        .properties(height=330)
        .configure_view(strokeOpacity=0)
    )

    st.altair_chart(chart, use_container_width=True)


def display_forecast_results(result, dataframe):
    forecast_df = pd.DataFrame(result.get("forecast", []))

    if forecast_df.empty:
        st.warning("No forecast results are available.")
        return

    if not {"date", "predicted_cost"}.issubset(forecast_df.columns):
        st.warning("The backend response does not contain the expected forecast fields.")
        return

    forecast_df["date"] = pd.to_datetime(
        forecast_df["date"],
        errors="coerce"
    )
    forecast_df["predicted_cost"] = pd.to_numeric(
        forecast_df["predicted_cost"],
        errors="coerce"
    )
    forecast_df = forecast_df.dropna(
        subset=["date", "predicted_cost"]
    ).sort_values("date")

    if forecast_df.empty:
        st.warning("The backend returned no valid forecast values.")
        return

    predicted_total = float(result.get("predicted_total", 0) or 0)
    average_daily_cost = float(result.get("average_daily_cost", 0) or 0)
    trend_percentage = float(result.get("trend_percentage", 0) or 0)
    historical_days = int(result.get("historical_days", 0) or 0)
    forecast_period = result.get("forecast_period", "7 days")

    st.markdown(
        '<div class="cs-section-kicker">Forecast outlook</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Your upcoming cloud spend")

    trend_label = (
        "Increasing" if trend_percentage > 0
        else "Decreasing" if trend_percentage < 0
        else "Relatively stable"
    )

    metric_cols = st.columns(4)
    metric_cols[0].metric(
        "Predicted total",
        f"{predicted_total:,.2f}",
        help="Estimated total across the forecast period."
    )
    metric_cols[1].metric(
        "Average daily cost",
        f"{average_daily_cost:,.2f}"
    )
    metric_cols[2].metric(
        "Recent spending trend",
        f"{trend_percentage:+.2f}%",
        delta=trend_label,
        delta_color="inverse"
    )
    metric_cols[3].metric(
        "Historical days",
        f"{historical_days:,}"
    )

    st.caption(
        f"Forecast horizon: {forecast_period} · Costs remain in the same "
        "currency or unit used in the source billing data."
    )

    chart_col, note_col = st.columns([1.7, 1])

    with chart_col:
        with st.container(border=True):
            st.markdown("#### Historical and predicted spending")
            st.caption(
                "Historical daily totals are shown alongside estimated future costs."
            )
            _build_forecast_chart(forecast_df, dataframe)

    with note_col:
        with st.container(border=True):
            st.markdown("#### Forecast at a glance")
            st.metric(
                "Predicted daily average",
                f"{(predicted_total / len(forecast_df)) if len(forecast_df) else 0:,.2f}"
            )
            st.metric(
                "Forecast days",
                f"{len(forecast_df):,}"
            )
            st.write(
                "The forecast is an estimate based on recent billing history "
                "and a moving-average trend adjustment."
            )

    st.markdown(
        '<div class="cs-section-kicker">Daily projection</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Forecast details")

    display_df = forecast_df[["date", "predicted_cost"]].copy()
    display_df["date"] = display_df["date"].dt.strftime("%Y-%m-%d")
    display_df = display_df.rename(
        columns={
            "date": "Forecast date",
            "predicted_cost": "Predicted cost"
        }
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Predicted cost": st.column_config.NumberColumn(
                "Predicted cost",
                format="%.2f"
            )
        }
    )

    with st.expander("How the forecast is generated"):
        st.markdown(
            """
            CloudSense AI aggregates historical billing records by date and
            reviews the most recent spending pattern. A moving-average method
            estimates costs for each of the next seven days, with an adjustment
            based on the recent spending trend.

            These values are projections, not confirmed future charges.
            Actual cloud costs may differ due to changes in usage, pricing,
            services or workloads.
            """
        )


def render_forecast():
    st.markdown(
        '<div class="cs-section-kicker">Planning & prediction</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Forecast your cloud costs")
    st.write(
        "Estimate upcoming expenditure from your billing history and understand "
        "whether recent spending is moving up or down."
    )

    records, source_name, dataframe = get_forecast_records()

    if not records or dataframe is None:
        st.warning(
            "No valid billing data is available. Upload a valid CSV file "
            "from Billing Import."
        )
        return

    daily_count = dataframe["Date"].nunique()

    source_col, record_col, date_col = st.columns(3)
    source_col.metric("Data source", source_name)
    record_col.metric("Valid billing records", f"{len(records):,}")
    date_col.metric("Distinct billing dates", f"{daily_count:,}")

    if len(dataframe) < 3:
        st.error("At least three valid billing records are required.")
        return

    if daily_count < 3:
        st.error("At least three different billing dates are required.")
        return

    st.caption(
        "Forecasting method: moving average with a recent spending trend adjustment."
    )

    action_col, explainer_col = st.columns([1, 2])
    with action_col:
        generate_forecast = st.button(
            "Generate 7-day forecast",
            type="primary",
            use_container_width=True
        )
    with explainer_col:
        st.caption(
            "The forecast is calculated by the CloudSense AI backend using "
            "the currently loaded billing dataset."
        )

    if generate_forecast:
        try:
            with st.spinner(
                "Reviewing billing history and preparing the forecast..."
            ):
                result = post_json("/api/forecast/predict", records)

            if result.get("status") != "success":
                st.error("The backend could not generate the forecast.")
            else:
                validate_forecast_result(result)
                st.session_state["forecast_result"] = result
                st.session_state["forecast_source"] = source_name
                st.success("Your forecast has been generated.")

        except requests.exceptions.RequestException as error:
            st.error("Unable to communicate with the backend.")
            response = getattr(error, "response", None)
            if response is not None:
                try:
                    detail = response.json().get(
                        "detail",
                        "Forecast request failed."
                    )
                except ValueError:
                    detail = response.text[:500]
                st.warning(str(detail))
            else:
                st.warning(str(error))

        except Exception as error:
            st.error(f"Unable to generate forecast: {error}")

    saved_result = st.session_state.get("forecast_result")
    saved_source = st.session_state.get("forecast_source")

    if saved_result:
        if saved_source != source_name:
            st.warning(
                "Your billing dataset has changed since the previous forecast. "
                "Generate a new forecast to refresh these results."
            )
        else:
            display_forecast_results(saved_result, dataframe)
    else:
        st.info(
            "Generate a forecast to view the predicted total, spending trend, "
            "daily projections and historical comparison."
        )
