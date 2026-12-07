import pandas as pd
import streamlit as st

from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


# --------------------------------------------------
# LOAD CURRENT CLOUD DATA
# --------------------------------------------------

def get_assistant_data():

    dataframe, billing_result, data_source = load_billing_data()

    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        return dataframe, {}

    # Provider summary
    provider_summary = {}

    if "Provider" in dataframe.columns:

        provider_summary = (
            dataframe
            .groupby("Provider")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )

    # Service summary
    service_summary = {}

    if "Service" in dataframe.columns:

        service_summary = (
            dataframe
            .groupby("Service")["Cost"]
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )

    context = {
        "total_cost": float(dataframe["Cost"].sum()),
        "record_count": len(dataframe),
        "provider_summary": provider_summary,
        "service_summary": service_summary,
        "source": (
            st.session_state.get(
                "billing_filename",
                "Uploaded billing file"
            )
            if data_source == "uploaded"
            else "Sample billing dataset"
        )
    }

    return dataframe, context


# --------------------------------------------------
# GET HIGHEST-SPENDING ITEM
# --------------------------------------------------

def get_highest_item(summary):

    if not summary:
        return None, 0

    name = max(
        summary,
        key=summary.get
    )

    return name, float(summary[name])


# --------------------------------------------------
# GENERATE ASSISTANT RESPONSE
# --------------------------------------------------

def generate_response(question, dataframe, context):

    text = question.lower().strip()

    if not text:
        return "Please enter a question about your cloud spending."

    if dataframe.empty:

        return (
            "No billing data is currently loaded. "
            "Please upload your billing CSV from the Billing Import page "
            "so I can analyze your cloud spending."
        )

    total_cost = context["total_cost"]

    record_count = context["record_count"]

    provider_summary = context["provider_summary"]

    service_summary = context["service_summary"]

    # -----------------------------------------
    # HELP
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "help",
            "what can you do",
            "what can i ask",
            "suggest questions"
        ]
    ):

        return (
            "I can help you understand your CloudSense AI billing data. "
            "Ask about your total cloud cost, provider spending, "
            "most expensive services, anomalies, forecasts, "
            "recommendations, potential savings, or overall summary."
        )

    # -----------------------------------------
    # ANOMALY ANALYSIS
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "anomal",
            "unusual",
            "abnormal",
            "spending spike"
        ]
    ):

        anomaly_result = st.session_state.get(
            "anomaly_result"
        )

        if not anomaly_result:

            return (
                "Anomaly detection has not been run in this session. "
                "Open the Anomalies page and click "
                "'Run Anomaly Detection' to analyze your billing records."
            )

        anomalies = anomaly_result.get(
            "anomalies",
            []
        )

        anomaly_count = anomaly_result.get(
            "anomaly_count",
            len(anomalies)
        )

        total_records = anomaly_result.get(
            "total_records",
            record_count
        )

        if not anomalies:

            return (
                f"I analyzed {total_records} billing records. "
                "No unusual billing records were detected."
            )

        anomaly_df = pd.DataFrame(anomalies)

        critical_count = 0
        high_count = 0

        if "severity" in anomaly_df.columns:

            critical_count = int(
                (
                    anomaly_df["severity"] == "Critical"
                ).sum()
            )

            high_count = int(
                (
                    anomaly_df["severity"] == "High"
                ).sum()
            )

        response = (
            f"CloudSense AI detected {anomaly_count} anomalies "
            f"from {total_records} billing records. "
            f"There are {critical_count} Critical and "
            f"{high_count} High severity records."
        )

        if "Cost" in anomaly_df.columns and not anomaly_df.empty:

            highest = anomaly_df.loc[
                pd.to_numeric(
                    anomaly_df["Cost"],
                    errors="coerce"
                ).idxmax()
            ]

            response += (
                f" The highest-cost flagged record is "
                f"{highest.get('Service', 'Unknown Service')} "
                f"with a cost of {float(highest['Cost']):,.2f}."
            )

        return response

    # -----------------------------------------
    # RECOMMENDATIONS AND SAVINGS
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "recommend",
            "optimization",
            "optimize",
            "potential saving",
            "potential savings",
            "how much can i save",
            "cost saving",
            "save money"
        ]
    ):

        recommendation_result = st.session_state.get(
            "recommendation_result"
        )

        if not recommendation_result:

            return (
                "Cost recommendations have not been generated "
                "in this session. Open the Recommendations page "
                "and click 'Generate Cost Recommendations'."
            )

        recommendations = recommendation_result.get(
            "recommendations",
            []
        )

        total_savings = float(
            recommendation_result.get(
                "total_potential_savings",
                0
            )
        )

        if not recommendations:

            return (
                "The recommendation engine did not identify "
                "any specific optimization opportunities "
                "for the current billing data."
            )

        highest_priority = recommendations[0]

        return (
            f"CloudSense AI generated {len(recommendations)} "
            f"optimization recommendations. The estimated "
            f"potential savings are {total_savings:,.2f}. "
            f"The highest-priority suggestion is: "
            f"{highest_priority.get('title', 'Review cloud resources')}."
        )

    # -----------------------------------------
    # FORECAST
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "forecast",
            "future cost",
            "future spending",
            "next 7",
            "next seven",
            "predicted cost",
            "predict spending"
        ]
    ):

        forecast_result = st.session_state.get(
            "forecast_result"
        )

        if not forecast_result:

            return (
                "A machine-learning forecast has not been generated "
                "in this session. Open the Forecast page and click "
                "'Generate 7-Day Forecast'."
            )

        predicted_total = float(
            forecast_result.get(
                "predicted_total",
                0
            )
        )

        trend = float(
            forecast_result.get(
                "trend_percentage",
                0
            )
        )

        period = forecast_result.get(
            "forecast_period",
            "7 days"
        )

        return (
            f"Your predicted cloud expenditure for {period} "
            f"is {predicted_total:,.2f}. "
            f"The recent spending trend reported by the forecast "
            f"engine is {trend:+.2f}%. These values are estimates, "
            f"not guaranteed future bills."
        )

    # -----------------------------------------
    # PROVIDER ANALYSIS
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "provider",
            "cloud provider",
            "aws",
            "azure",
            "gcp",
            "google cloud"
        ]
    ):

        if not provider_summary:

            return "Provider information is not available."

        highest_provider, highest_cost = get_highest_item(
            provider_summary
        )

        provider_lines = [
            f"{provider}: {cost:,.2f}"
            for provider, cost in provider_summary.items()
        ]

        return (
            f"Your highest-spending cloud provider is "
            f"{highest_provider}, with spending of {highest_cost:,.2f}. "
            f"Provider breakdown: {'; '.join(provider_lines)}."
        )

    # -----------------------------------------
    # SERVICE ANALYSIS
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "service",
            "highest service",
            "expensive service",
            "most expensive"
        ]
    ):

        if not service_summary:

            return "Service information is not available."

        highest_service, highest_cost = get_highest_item(
            service_summary
        )

        return (
            f"Your highest-spending cloud service is "
            f"{highest_service}, with spending of {highest_cost:,.2f}."
        )

    # -----------------------------------------
    # TOTAL CLOUD COST
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "total cost",
            "total spending",
            "total spend",
            "how much did i spend",
            "how much have i spent",
            "overall cost"
        ]
    ):

        return (
            f"Your total cloud cost is {total_cost:,.2f} "
            f"across {record_count} billing records."
        )

    # -----------------------------------------
    # OVERALL SUMMARY
    # -----------------------------------------

    if any(
        keyword in text
        for keyword in [
            "summary",
            "overview",
            "analyze my",
            "analysis",
            "give me a report"
        ]
    ):

        highest_provider, provider_cost = get_highest_item(
            provider_summary
        )

        highest_service, service_cost = get_highest_item(
            service_summary
        )

        anomaly_result = st.session_state.get(
            "anomaly_result"
        )

        recommendation_result = st.session_state.get(
            "recommendation_result"
        )

        anomaly_count = (
            anomaly_result.get("anomaly_count", 0)
            if anomaly_result
            else "Not analyzed"
        )

        recommendation_count = (
            recommendation_result.get(
                "recommendation_count",
                len(
                    recommendation_result.get(
                        "recommendations",
                        []
                    )
                )
            )
            if recommendation_result
            else "Not generated"
        )

        response = (
            f"Your cloud spending summary: total cost is "
            f"{total_cost:,.2f} across {record_count} records. "
        )

        if highest_provider:

            response += (
                f"The highest-spending provider is "
                f"{highest_provider} ({provider_cost:,.2f}). "
            )

        if highest_service:

            response += (
                f"The highest-spending service is "
                f"{highest_service} ({service_cost:,.2f}). "
            )

        response += (
            f"Detected anomalies: {anomaly_count}. "
            f"Optimization recommendations: {recommendation_count}."
        )

        return response

    # -----------------------------------------
    # DEFAULT RESPONSE
    # -----------------------------------------

    return (
        "I can analyze your imported CloudSense AI billing data. "
        "Try asking: 'What is my total cloud cost?', "
        "'Which provider costs the most?', "
        "'What anomalies were detected?', "
        "'What is my forecast?', or "
        "'How much can I potentially save?'"
    )


# --------------------------------------------------
# SAVE CHAT MESSAGE
# --------------------------------------------------

def add_message(role, content):

    st.session_state["assistant_messages"].append(
        {
            "role": role,
            "content": content
        }
    )


# --------------------------------------------------
# AI ASSISTANT PAGE
# --------------------------------------------------

def render_ai_assistant():

    st.subheader("CloudSense AI Assistant")

    st.write(
        "Ask questions about your cloud spending, "
        "billing records and optimization results."
    )

    dataframe, context = get_assistant_data()

    # -----------------------------------------
    # DATA STATUS
    # -----------------------------------------

    if dataframe.empty:

        st.warning(
            "No billing data is currently loaded. "
            "Upload your CSV from Billing Import to begin."
        )

    else:

        col1, col2 = st.columns(2)

        col1.metric(
            "Billing Records",
            f"{context['record_count']:,}"
        )

        col2.metric(
            "Total Cloud Cost",
            f"{context['total_cost']:,.2f}"
        )

        st.caption(
            f"Data source: {context['source']}"
        )

    # -----------------------------------------
    # CHAT STATE
    # -----------------------------------------

    if "assistant_messages" not in st.session_state:

        st.session_state["assistant_messages"] = []

    # -----------------------------------------
    # DISPLAY CHAT HISTORY
    # -----------------------------------------

    for message in st.session_state["assistant_messages"]:

        with st.chat_message(message["role"]):

            st.write(message["content"])

    # -----------------------------------------
    # SUGGESTED QUESTIONS
    # -----------------------------------------

    st.divider()

    st.subheader("Suggested Questions")

    suggestions = [
        "What is my total cloud cost?",
        "Which provider costs the most?",
        "What is my highest-spending service?",
        "What anomalies were detected?",
        "How much can I potentially save?",
        "Give me a summary of my cloud spending."
    ]

    suggestion_columns = st.columns(2)

    selected_question = None

    for index, suggestion in enumerate(suggestions):

        with suggestion_columns[index % 2]:

            if st.button(
                suggestion,
                key=f"assistant_suggestion_{index}",
                use_container_width=True
            ):

                selected_question = suggestion

    # -----------------------------------------
    # CHAT INPUT
    # -----------------------------------------

    user_question = st.chat_input(
        "Ask something about your cloud spending..."
    )

    # -----------------------------------------
    # PROCESS QUESTION
    # -----------------------------------------

    question = user_question or selected_question

    if question:

        answer = generate_response(
            question,
            dataframe,
            context
        )

        add_message(
            "user",
            question
        )

        add_message(
            "assistant",
            answer
        )

        st.rerun()

    # -----------------------------------------
    # CLEAR CHAT
    # -----------------------------------------

    if st.session_state["assistant_messages"]:

        if st.button(
            "Clear Chat History",
            use_container_width=True
        ):

            st.session_state["assistant_messages"] = []

            st.rerun()

    # -----------------------------------------
    # INFORMATION
    # -----------------------------------------

    with st.expander("How does the AI Assistant work?"):

        st.write(
            "The assistant analyzes your current billing records "
            "and uses keyword-based response matching to answer "
            "common cloud-cost questions. It also reads analysis "
            "results generated during the current Streamlit session."
        )

        st.write(
            "It does not send your questions or billing records "
            "to an external generative AI service."
        )