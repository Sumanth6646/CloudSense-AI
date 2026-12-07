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

def get_forecast_records():

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:

        return [], None, None

    # Identify the data source
    if data_source == "uploaded":

        source_name = st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )

    else:

        source_name = "Sample billing dataset"

    # Check required columns
    required_columns = ["Date", "Cost"]

    missing_columns = [
        column
        for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:

        return [], source_name, None

    # Keep only records with valid date and cost
    dataframe["Date"] = pd.to_datetime(
        dataframe["Date"],
        errors="coerce"
    )

    dataframe["Cost"] = pd.to_numeric(
        dataframe["Cost"],
        errors="coerce"
    )

    dataframe = dataframe.dropna(
        subset=["Date", "Cost"]
    )

    if dataframe.empty:

        return [], source_name, None

    # Convert dates into a format accepted by FastAPI
    dataframe["Date"] = (
        dataframe["Date"].dt.strftime("%Y-%m-%d")
    )

    # Convert to JSON-compatible records
    records = json.loads(
        dataframe.to_json(
            orient="records"
        )
    )

    return records, source_name, dataframe


# --------------------------------------------------
# VALIDATE FORECAST RESPONSE
# --------------------------------------------------

def validate_forecast_result(result):

    required_fields = [
        "forecast",
        "predicted_total",
        "average_daily_cost",
        "trend_percentage"
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in result
    ]

    if missing_fields:

        raise ValueError(
            "The backend response is missing fields: "
            + ", ".join(missing_fields)
        )

    if not isinstance(result["forecast"], list):

        raise ValueError(
            "The backend returned an invalid forecast."
        )

    if not result["forecast"]:

        raise ValueError(
            "The backend did not return any forecast records."
        )


# --------------------------------------------------
# DISPLAY FORECAST RESULTS
# --------------------------------------------------

def display_forecast_results(result, dataframe):

    forecast_records = result.get("forecast", [])

    forecast_df = pd.DataFrame(forecast_records)

    if forecast_df.empty:

        st.warning("No forecast results are available.")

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
    )

    if forecast_df.empty:

        st.warning(
            "The backend returned no valid forecast values."
        )

        return

    # -----------------------------------------
    # KEY FORECAST METRICS
    # -----------------------------------------

    predicted_total = float(
        result.get("predicted_total", 0)
    )

    average_daily_cost = float(
        result.get("average_daily_cost", 0)
    )

    trend_percentage = float(
        result.get("trend_percentage", 0)
    )

    historical_days = int(
        result.get("historical_days", 0)
    )

    forecast_period = result.get(
        "forecast_period",
        "7 days"
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Predicted Total Cloud Cost",
        f"{predicted_total:,.2f}"
    )

    col2.metric(
        "Average Historical Daily Cost",
        f"{average_daily_cost:,.2f}"
    )

    col3, col4 = st.columns(2)

    col3.metric(
        "Recent Spending Trend",
        f"{trend_percentage:+.2f}%"
    )

    col4.metric(
        "Historical Days Analyzed",
        f"{historical_days:,}"
    )

    st.success(
        f"Forecast generated successfully for {forecast_period}."
    )

    st.caption(
        "Costs are shown in the same currency or unit "
        "provided by your billing data."
    )

    # -----------------------------------------
    # HISTORICAL + FUTURE SPENDING CHART
    # -----------------------------------------

    st.divider()

    st.subheader("Historical vs Predicted Spending")

    historical_daily = (
        dataframe
        .groupby(
            pd.to_datetime(dataframe["Date"]).dt.normalize()
        )["Cost"]
        .sum()
        .sort_index()
    )

    historical_series = historical_daily.rename(
        "Historical Spending"
    )

    predicted_series = pd.Series(
        forecast_df["predicted_cost"].values,
        index=forecast_df["date"].dt.normalize(),
        name="Predicted Spending"
    )

    combined_chart = pd.concat(
        [
            historical_series,
            predicted_series
        ],
        axis=1
    ).sort_index()

    st.line_chart(
        combined_chart,
        use_container_width=True
    )

    st.caption(
        "Historical spending is shown separately from predicted "
        "spending. Predictions are estimates, not actual future charges."
    )

    # -----------------------------------------
    # DAILY FORECAST TABLE
    # -----------------------------------------

    st.divider()

    st.subheader("7-Day Cost Forecast")

    display_df = forecast_df.copy()

    display_df["date"] = (
        display_df["date"].dt.strftime("%Y-%m-%d")
    )

    display_df = display_df.rename(
        columns={
            "date": "Forecast Date",
            "predicted_cost": "Predicted Cost"
        }
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    # -----------------------------------------
    # TOTAL FORECAST
    # -----------------------------------------

    st.divider()

    st.subheader("Forecast Summary")

    st.write(
        f"**Forecast period:** {forecast_period}"
    )

    st.write(
        f"**Predicted total expenditure:** "
        f"{predicted_total:,.2f}"
    )

    st.write(
        f"**Average daily historical expenditure:** "
        f"{average_daily_cost:,.2f}"
    )

    st.info(
        "This forecast is based on recent billing history "
        "and a moving-average trend calculation. "
        "Actual cloud costs may differ."
    )


# --------------------------------------------------
# FORECAST PAGE
# --------------------------------------------------

def render_forecast():

    st.subheader("Cloud Cost Forecasting")

    st.write(
        "Estimate your upcoming cloud expenditure "
        "using your historical billing records."
    )

    st.info(
        "CloudSense AI uses a moving-average forecasting "
        "method with a recent spending trend adjustment."
    )

    # -----------------------------------------
    # LOAD DATA
    # -----------------------------------------

    records, source_name, dataframe = get_forecast_records()

    if not records or dataframe is None:

        st.warning(
            "No valid billing data is available. "
            "Upload a valid CSV file from Billing Import."
        )

        return

    st.write(f"**Data source:** {source_name}")

    st.write(
        f"**Available records:** {len(records):,}"
    )

    # -----------------------------------------
    # VALIDATE HISTORICAL DATES
    # -----------------------------------------

    daily_count = dataframe["Date"].nunique()

    if len(dataframe) < 3:

        st.error(
            "At least 3 valid billing records are required."
        )

        return

    if daily_count < 3:

        st.error(
            "At least 3 different billing dates are required."
        )

        return

    st.success(
        "Your billing dataset is ready for forecasting."
    )

    # -----------------------------------------
    # GENERATE FORECAST
    # -----------------------------------------

    if st.button(
        "Generate 7-Day Forecast",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner(
                "Analyzing historical spending and generating forecast..."
            ):

                result = post_json(
                    "/api/forecast/predict",
                    records
                )

            if result.get("status") != "success":

                st.error(
                    "The backend could not generate the forecast."
                )

            else:

                validate_forecast_result(result)

                st.session_state["forecast_result"] = result

                st.session_state["forecast_source"] = source_name

                st.success(
                    "Your 7-day cost forecast has been generated."
                )

        except requests.exceptions.RequestException as error:

            st.error(
                "Unable to communicate with the backend."
            )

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

            st.error(
                f"Unable to generate forecast: {error}"
            )

    # -----------------------------------------
    # DISPLAY SAVED FORECAST
    # -----------------------------------------

    saved_result = st.session_state.get(
        "forecast_result"
    )

    saved_source = st.session_state.get(
        "forecast_source"
    )

    if saved_result:

        st.divider()

        if saved_source != source_name:

            st.warning(
                "Your billing dataset has changed since the previous "
                "forecast. Generate a new forecast to refresh the results."
            )

        else:

            display_forecast_results(
                saved_result,
                dataframe
            )

    else:

        st.info(
            "Click 'Generate 7-Day Forecast' to calculate your "
            "predicted cloud expenditure."
        )