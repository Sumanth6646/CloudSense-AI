import pandas as pd
import requests
import streamlit as st

from utils.api import upload_billing_file


# --------------------------------------------------
# REQUIRED CSV COLUMNS
# --------------------------------------------------

REQUIRED_COLUMNS = [
    "Date",
    "Provider",
    "Service",
    "Region",
    "Usage",
    "Unit",
    "Cost"
]


# --------------------------------------------------
# DISPLAY BACKEND ERRORS
# --------------------------------------------------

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
                    message += (
                        " Missing columns: "
                        + ", ".join(missing)
                    )

                return message

            return str(detail)

        except ValueError:
            return response.text[:500]

    return str(error)


# --------------------------------------------------
# DISPLAY UPLOAD RESULTS
# --------------------------------------------------

def display_upload_results(result):

    st.success("Billing CSV processed successfully!")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Records",
        f"{result.get('records', 0):,}"
    )

    col2.metric(
        "Total Cloud Cost",
        f"{float(result.get('total_cost', 0)):,.2f}"
    )

    col3.metric(
        "Detected Anomalies",
        f"{result.get('anomaly_count', 0):,}"
    )

    st.divider()

    # Provider summary
    provider_summary = result.get("provider_summary", {})

    # Service summary
    service_summary = result.get("service_summary", {})

    left, right = st.columns(2)

    with left:

        st.subheader("Provider Cost Summary")

        if provider_summary:

            provider_df = pd.DataFrame(
                list(provider_summary.items()),
                columns=["Provider", "Total Cost"]
            )

            st.dataframe(
                provider_df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No provider summary available.")

    with right:

        st.subheader("Service Cost Summary")

        if service_summary:

            service_df = pd.DataFrame(
                list(service_summary.items()),
                columns=["Service", "Total Cost"]
            )

            st.dataframe(
                service_df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No service summary available.")

    # Billing records
    st.divider()

    st.subheader("Processed Billing Records")

    records = result.get("data", [])

    if records:

        records_df = pd.DataFrame(records)

        st.dataframe(
            records_df,
            use_container_width=True,
            hide_index=True
        )

    # Anomaly results
    anomalies = result.get("anomalies", [])

    with st.expander("View Detected Anomalies"):

        if anomalies:

            anomaly_df = pd.DataFrame(anomalies)

            st.dataframe(
                anomaly_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success(
                "No anomalies were detected in this dataset."
            )


# --------------------------------------------------
# BILLING IMPORT PAGE
# --------------------------------------------------

def render_billing_import():

    st.subheader("Upload Your Cloud Billing Data")

    st.write(
        "Upload a cloud billing CSV file. "
        "CloudSense AI will validate the file and send it "
        "to the FastAPI backend for processing."
    )

    st.info(
        "Required columns: Date, Provider, Service, "
        "Region, Usage, Unit, Cost"
    )

    # ----------------------------------------------
    # FILE UPLOADER
    # ----------------------------------------------

    uploaded_file = st.file_uploader(
        "Choose your billing CSV file",
        type=["csv"],
        help="Only CSV files are supported."
    )

    if uploaded_file is not None:

        st.divider()

        st.subheader("CSV File Preview")

        st.write(f"**File name:** {uploaded_file.name}")

        try:

            preview_df = pd.read_csv(uploaded_file)

        except Exception as error:

            st.error(
                f"Unable to read this CSV file: {error}"
            )

            return

        # ------------------------------------------
        # CHECK REQUIRED COLUMNS
        # ------------------------------------------

        missing_columns = [
            column
            for column in REQUIRED_COLUMNS
            if column not in preview_df.columns
        ]

        if missing_columns:

            st.error(
                "Your CSV file is missing required columns: "
                + ", ".join(missing_columns)
            )

            st.write(
                "Please correct the CSV headers and upload again."
            )

            st.dataframe(
                preview_df.head(10),
                use_container_width=True,
                hide_index=True
            )

            return

        if preview_df.empty:

            st.error("The selected CSV file contains no records.")

            return

        # ------------------------------------------
        # SHOW PREVIEW INFORMATION
        # ------------------------------------------

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Rows Found",
            f"{len(preview_df):,}"
        )

        col2.metric(
            "Columns Found",
            f"{len(preview_df.columns):,}"
        )

        col3.metric(
            "File Size",
            f"{uploaded_file.size / 1024:.2f} KB"
        )

        st.dataframe(
            preview_df.head(10),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Showing the first 10 rows as a preview. "
            "The complete file will be sent to the backend."
        )

        # ------------------------------------------
        # PROCESS CSV
        # ------------------------------------------

        st.divider()

        if st.button(
            "Process Billing CSV",
            type="primary",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Uploading and processing billing data..."
                ):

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

                # Save processed data for other modules
                st.session_state["billing_result"] = result

                st.session_state["billing_filename"] = (
                    uploaded_file.name
                )

                st.session_state["billing_source"] = "uploaded"

                st.success(
                    "Your billing data is now available "
                    "in the CloudSense AI Dashboard."
                )

                display_upload_results(result)

            except requests.exceptions.RequestException as error:

                st.error(
                    "Unable to communicate with the backend."
                )

                st.warning(
                    get_upload_error_message(error)
                )

            except Exception as error:

                st.error(
                    f"An unexpected error occurred: {error}"
                )

    else:

        # ------------------------------------------
        # SHOW PREVIOUS UPLOAD
        # ------------------------------------------

        previous_result = st.session_state.get(
            "billing_result"
        )

        previous_filename = st.session_state.get(
            "billing_filename"
        )

        if previous_result:

            st.divider()

            st.subheader("Previously Uploaded Billing Data")

            st.success(
                f"Currently loaded file: {previous_filename}"
            )

            display_upload_results(previous_result)

        else:

            st.info(
                "No billing file has been uploaded yet. "
                "Choose a CSV file above to begin."
            )