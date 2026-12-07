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
    st.markdown(
        '<div class="cs-section-kicker">Cloud cost copilot</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Ask questions about your cloud spending")
    st.write(
        "Explore your loaded billing data and any analysis results generated "
        "in this session through a simple conversational interface."
    )

    dataframe, context = get_assistant_data()

    if "assistant_messages" not in st.session_state:
        st.session_state["assistant_messages"] = []

    if dataframe.empty:
        st.warning(
            "No billing data is currently loaded. Upload a CSV file from "
            "Billing Import to start exploring your cloud costs."
        )
    else:
        provider_count = len(context.get("provider_summary", {}))
        metric_cols = st.columns(3)
        metric_cols[0].metric(
            "Billing records",
            f"{context.get('record_count', 0):,}"
        )
        metric_cols[1].metric(
            "Total cloud cost",
            f"{context.get('total_cost', 0):,.2f}"
        )
        metric_cols[2].metric(
            "Cloud providers",
            f"{provider_count:,}"
        )
        st.caption(
            f"Active data source: {context.get('source', 'Current dataset')}"
        )

    quick_questions = [
        "What is my total cloud cost?",
        "Which provider costs the most?",
        "What is my highest-spending service?",
        "What anomalies were detected?",
        "How much can I potentially save?",
        "Give me a summary of my cloud spending."
    ]

    st.markdown(
        '<div class="cs-section-kicker">Quick prompts</div>',
        unsafe_allow_html=True
    )
    st.markdown("#### Start with a question")

    selected_question = None
    prompt_cols = st.columns(3)

    for index, prompt in enumerate(quick_questions):
        with prompt_cols[index % 3]:
            if st.button(
                prompt,
                key=f"assistant_suggestion_{index}",
                use_container_width=True
            ):
                selected_question = prompt

    st.markdown(
        '<div class="cs-section-kicker">Conversation</div>',
        unsafe_allow_html=True
    )
    st.markdown("#### Your CloudSense session")

    history = st.session_state["assistant_messages"]

    if not history:
        with st.container(border=True):
            st.markdown("**Welcome to CloudSense AI Assistant**")
            st.write(
                "Ask about your total spending, cloud providers, services, "
                "anomaly results, cost forecasts or potential savings."
            )
            st.caption(
                "Answers are generated from the currently loaded data and "
                "analysis results available in this session."
            )
    else:
        for message in history:
            with st.chat_message(message["role"]):
                st.write(message["content"])

    user_question = st.chat_input(
        "Ask about your cloud spending...",
        key="assistant_chat_input"
    )
    question = user_question or selected_question

    if question:
        answer = generate_response(question, dataframe, context)
        add_message("user", question)
        add_message("assistant", answer)
        st.rerun()

    if st.session_state["assistant_messages"]:
        clear_col, count_col = st.columns([1, 2])
        with clear_col:
            if st.button(
                "Clear conversation",
                key="assistant_clear_history",
                use_container_width=True
            ):
                st.session_state["assistant_messages"] = []
                st.rerun()
        with count_col:
            st.caption(
                f"{len(st.session_state['assistant_messages']) // 2} "
                "question-and-answer exchanges in this session."
            )

    with st.expander("About the assistant and its data"):
        st.markdown(
            """
            **How it works**

            The current assistant uses keyword-based response matching and
            calculations from your loaded billing dataset. It can also read
            anomaly, forecast and recommendation results generated during
            this Streamlit session.

            **Important limitation**

            This is a rule-based project assistant, not a general-purpose
            large language model. It does not send your questions or billing
            records to an external generative AI service. Its answers are
            limited to the supported question types and available session data.
            """
        )
