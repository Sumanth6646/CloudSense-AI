from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape, unescape

import pandas as pd
import streamlit as st

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)

from components.dashboard import (
    load_billing_data,
    prepare_billing_data
)


# --------------------------------------------------
# PDF THEME
# --------------------------------------------------

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
LIGHT_GREY = colors.HexColor("#F1F5F9")
DARK_GREY = colors.HexColor("#475569")


# --------------------------------------------------
# FORMAT VALUES
# --------------------------------------------------

def format_number(value):

    try:
        return f"{float(value):,.2f}"

    except (TypeError, ValueError):

        return "0.00"


def safe_text(value):

    if value is None:
        return "—"

    return escape(unescape(str(value)))


# --------------------------------------------------
# PDF TABLE CREATOR
# --------------------------------------------------

def create_pdf_table(
    headers,
    rows,
    column_widths=None
):

    styles = getSampleStyleSheet()

    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=NAVY,
        spaceAfter=0
    )

    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white
    )

    table_data = [
        [
            Paragraph(
                safe_text(header),
                header_style
            )
            for header in headers
        ]
    ]

    for row in rows:

        table_data.append(
            [
                Paragraph(
                    safe_text(value),
                    cell_style
                )
                for value in row
            ]
        )

    table = Table(
        table_data,
        colWidths=column_widths,
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, LIGHT_GREY]
                )
            ]
        )
    )

    return table


# --------------------------------------------------
# PDF FOOTER
# --------------------------------------------------

def draw_page_footer(canvas, document):

    canvas.saveState()

    page_width, _ = landscape(A4)

    canvas.setStrokeColor(
        colors.HexColor("#CBD5E1")
    )

    canvas.line(
        15 * mm,
        14 * mm,
        page_width - 15 * mm,
        14 * mm
    )

    canvas.setFont(
        "Helvetica",
        8
    )

    canvas.setFillColor(DARK_GREY)

    canvas.drawString(
        15 * mm,
        9 * mm,
        "CloudSense AI | Cloud Cost Intelligence"
    )

    canvas.drawRightString(
        page_width - 15 * mm,
        9 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


# --------------------------------------------------
# BUILD PDF REPORT
# --------------------------------------------------

def build_pdf_report(
    dataframe,
    source_name,
    include_billing_records=True,
    include_analysis=True
):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
        title="CloudSense AI Cloud Cost Report",
        author="CloudSense AI"
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=27,
        textColor=BLUE,
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=DARK_GREY,
        alignment=TA_CENTER
    )

    section_style = ParagraphStyle(
        "ReportSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=13,
        textColor=NAVY
    )

    story = []

    # -----------------------------------------
    # REPORT HEADER
    # -----------------------------------------

    generated_at = datetime.now().strftime(
        "%d %B %Y, %I:%M %p"
    )

    story.append(
        Paragraph(
            "CloudSense AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "CLOUD COST ANALYSIS REPORT",
            subtitle_style
        )
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            f"<b>Generated:</b> {generated_at}<br/>"
            f"<b>Billing data source:</b> {safe_text(source_name)}",
            body_style
        )
    )

    story.append(Spacer(1, 4 * mm))

    # -----------------------------------------
    # OVERALL SPENDING SUMMARY
    # -----------------------------------------

    total_cost = float(
        dataframe["Cost"].sum()
    )

    record_count = len(dataframe)

    provider_count = (
        dataframe["Provider"].nunique()
        if "Provider" in dataframe.columns
        else 0
    )

    service_count = (
        dataframe["Service"].nunique()
        if "Service" in dataframe.columns
        else 0
    )

    first_date = dataframe["Date"].min()

    last_date = dataframe["Date"].max()

    summary_rows = [
        ["Total Cloud Cost", format_number(total_cost)],
        ["Billing Records", f"{record_count:,}"],
        ["Cloud Providers", f"{provider_count:,}"],
        ["Cloud Services", f"{service_count:,}"],
        [
            "Billing Period",
            f"{first_date:%Y-%m-%d} to {last_date:%Y-%m-%d}"
        ]
    ]

    story.append(
        Paragraph(
            "1. Cloud Spending Overview",
            section_style
        )
    )

    story.append(
        create_pdf_table(
            ["Metric", "Value"],
            summary_rows,
            [75 * mm, 75 * mm]
        )
    )

    # -----------------------------------------
    # PROVIDER-WISE SUMMARY
    # -----------------------------------------

    story.append(
        Paragraph(
            "2. Provider-wise Cost Breakdown",
            section_style
        )
    )

    if "Provider" in dataframe.columns:

        provider_summary = (
            dataframe
            .groupby("Provider")["Cost"]
            .sum()
            .sort_values(ascending=False)
        )

        provider_rows = [
            [
                provider,
                format_number(cost),
                f"{(cost / total_cost * 100):.2f}%"
                if total_cost > 0
                else "0.00%"
            ]
            for provider, cost in provider_summary.items()
        ]

        story.append(
            create_pdf_table(
                [
                    "Cloud Provider",
                    "Total Cost",
                    "Spending Share"
                ],
                provider_rows,
                [85 * mm, 65 * mm, 65 * mm]
            )
        )

    # -----------------------------------------
    # SERVICE-WISE SUMMARY
    # -----------------------------------------

    story.append(
        Paragraph(
            "3. Service-wise Cost Breakdown",
            section_style
        )
    )

    if "Service" in dataframe.columns:

        service_summary = (
            dataframe
            .groupby("Service")["Cost"]
            .sum()
            .sort_values(ascending=False)
        )

        service_rows = [
            [
                service,
                format_number(cost)
            ]
            for service, cost in service_summary.items()
        ]

        story.append(
            create_pdf_table(
                [
                    "Cloud Service",
                    "Total Cost"
                ],
                service_rows,
                [100 * mm, 75 * mm]
            )
        )

    # -----------------------------------------
    # OPTIONAL ANALYSIS RESULTS
    # -----------------------------------------

    if include_analysis:

        # Anomaly Detection
        anomaly_result = st.session_state.get(
            "anomaly_result"
        )

        story.append(
            Paragraph(
                "4. Anomaly Detection Summary",
                section_style
            )
        )

        if anomaly_result:

            anomaly_rows = [
                [
                    "Records Analyzed",
                    safe_text(
                        anomaly_result.get(
                            "total_records",
                            "—"
                        )
                    )
                ],
                [
                    "Detected Anomalies",
                    safe_text(
                        anomaly_result.get(
                            "anomaly_count",
                            len(anomaly_result.get("anomalies", []))
                        )
                    )
                ],
                [
                    "Detection Model",
                    safe_text(
                        anomaly_result.get(
                            "model",
                            "Isolation Forest"
                        )
                    )
                ]
            ]

            story.append(
                create_pdf_table(
                    ["Metric", "Result"],
                    anomaly_rows,
                    [85 * mm, 85 * mm]
                )
            )

        else:

            story.append(
                Paragraph(
                    "Anomaly detection has not been run for this session.",
                    body_style
                )
            )

        # Forecast
        forecast_result = st.session_state.get(
            "forecast_result"
        )

        story.append(
            Paragraph(
                "5. Cost Forecast Summary",
                section_style
            )
        )

        if forecast_result:

            forecast_rows = [
                [
                    "Forecast Period",
                    safe_text(
                        forecast_result.get(
                            "forecast_period",
                            "7 days"
                        )
                    )
                ],
                [
                    "Predicted Total Cost",
                    format_number(
                        forecast_result.get(
                            "predicted_total",
                            0
                        )
                    )
                ],
                [
                    "Average Daily Historical Cost",
                    format_number(
                        forecast_result.get(
                            "average_daily_cost",
                            0
                        )
                    )
                ],
                [
                    "Recent Spending Trend",
                    f"{float(forecast_result.get('trend_percentage', 0)):+.2f}%"
                ]
            ]

            story.append(
                create_pdf_table(
                    ["Metric", "Result"],
                    forecast_rows,
                    [100 * mm, 85 * mm]
                )
            )

        else:

            story.append(
                Paragraph(
                    "Cost forecasting has not been run for this session.",
                    body_style
                )
            )

        # Recommendations
        recommendation_result = st.session_state.get(
            "recommendation_result"
        )

        story.append(
            Paragraph(
                "6. Cost Optimization Recommendations",
                section_style
            )
        )

        if recommendation_result:

            story.append(
                Paragraph(
                    "<b>Total Potential Savings:</b> "
                    + format_number(
                        recommendation_result.get(
                            "total_potential_savings",
                            0
                        )
                    ),
                    body_style
                )
            )

            recommendation_rows = []

            for item in recommendation_result.get(
                "recommendations",
                []
            ):

                recommendation_rows.append(
                    [
                        item.get("title", ""),
                        item.get("service", ""),
                        item.get("priority", ""),
                        format_number(item.get("savings", 0)),
                        item.get("reason", "")
                    ]
                )

            if recommendation_rows:

                story.append(
                    create_pdf_table(
                        [
                            "Recommendation",
                            "Service",
                            "Priority",
                            "Potential Savings",
                            "Reason"
                        ],
                        recommendation_rows,
                        [
                            75 * mm,
                            35 * mm,
                            25 * mm,
                            40 * mm,
                            65 * mm
                        ]
                    )
                )

            story.append(
                Spacer(1, 3 * mm)
            )

            story.append(
                Paragraph(
                    "Note: Potential savings are estimates from the "
                    "recommendation engine and are not guaranteed savings.",
                    body_style
                )
            )

        else:

            story.append(
                Paragraph(
                    "Cost optimization recommendations have not been "
                    "generated for this session.",
                    body_style
                )
            )

    # -----------------------------------------
    # OPTIONAL BILLING RECORDS
    # -----------------------------------------

    if include_billing_records:

        story.append(PageBreak())

        story.append(
            Paragraph(
                "7. Detailed Billing Records",
                section_style
            )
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
            if column in dataframe.columns
        ]

        detail_rows = []

        for _, row in dataframe[available_columns].iterrows():

            values = []

            for column in available_columns:

                value = row[column]

                if column == "Date":

                    value = pd.to_datetime(
                        value
                    ).strftime("%Y-%m-%d")

                elif column == "Cost":

                    value = format_number(value)

                else:

                    value = safe_text(value)

                values.append(value)

            detail_rows.append(values)

        if detail_rows:

            width_map = {
                "Date": 25 * mm,
                "Provider": 30 * mm,
                "Service": 38 * mm,
                "Region": 35 * mm,
                "Usage": 25 * mm,
                "Unit": 25 * mm,
                "Cost": 32 * mm
            }

            column_widths = [
                width_map[column]
                for column in available_columns
            ]

            story.append(
                create_pdf_table(
                    available_columns,
                    detail_rows,
                    column_widths
                )
            )

    # -----------------------------------------
    # REPORT DISCLAIMER
    # -----------------------------------------

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            "<b>Disclaimer:</b> This report is generated from the "
            "billing records currently available in CloudSense AI. "
            "Forecasts and potential savings are estimates and should "
            "be reviewed before making financial or infrastructure decisions.",
            body_style
        )
    )

    # -----------------------------------------
    # GENERATE PDF
    # -----------------------------------------

    document.build(
        story,
        onFirstPage=draw_page_footer,
        onLaterPages=draw_page_footer
    )

    buffer.seek(0)

    return buffer.getvalue()


# --------------------------------------------------
# REPORTS PAGE
# --------------------------------------------------

def render_reports():
    st.markdown(
        '<div class="cs-section-kicker">Reporting workspace</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Build your cloud cost report")
    st.write(
        "Create a shareable PDF with your current billing overview and "
        "the analysis results generated during this Streamlit session."
    )

    dataframe, _, data_source = load_billing_data()
    dataframe = prepare_billing_data(dataframe)

    if dataframe.empty:
        st.warning(
            "No billing data is available. Upload a CSV file from "
            "Billing Import before generating a report."
        )
        return

    source_name = (
        st.session_state.get(
            "billing_filename",
            "Uploaded billing file"
        )
        if data_source == "uploaded"
        else "Sample billing dataset"
    )

    total_cost = float(dataframe["Cost"].sum())
    provider_count = (
        int(dataframe["Provider"].nunique())
        if "Provider" in dataframe.columns
        else 0
    )
    service_count = (
        int(dataframe["Service"].nunique())
        if "Service" in dataframe.columns
        else 0
    )

    st.markdown(
        '<div class="cs-section-kicker">Source snapshot</div>',
        unsafe_allow_html=True
    )
    metric_cols = st.columns(4)
    metric_cols[0].metric("Total cloud cost", f"{total_cost:,.2f}")
    metric_cols[1].metric("Billing records", f"{len(dataframe):,}")
    metric_cols[2].metric("Cloud providers", f"{provider_count:,}")
    metric_cols[3].metric("Cloud services", f"{service_count:,}")
    st.caption(
        f"Report source: {source_name} · Cost values retain the unit or "
        "currency used in the source billing data."
    )

    anomaly_result = st.session_state.get("anomaly_result")
    forecast_result = st.session_state.get("forecast_result")
    recommendation_result = st.session_state.get("recommendation_result")

    st.markdown(
        '<div class="cs-section-kicker">Report configuration</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Choose what to include")

    with st.container(border=True):
        option_col, status_col = st.columns([1.2, 1])

        with option_col:
            include_analysis = st.checkbox(
                "Include analysis results",
                value=True,
                key="report_include_analysis"
            )
            include_billing_records = st.checkbox(
                "Include detailed billing records",
                value=True,
                key="report_include_billing"
            )
            st.caption(
                "The detailed records section can make the PDF larger "
                "when your CSV contains many rows."
            )

        with status_col:
            st.markdown("**Analysis availability**")
            analysis_status = [
                ("Anomaly detection", anomaly_result),
                ("Cost forecast", forecast_result),
                ("Recommendations", recommendation_result)
            ]
            for label, value in analysis_status:
                if value:
                    st.markdown(f"🟢 **{label}** · Available")
                else:
                    st.markdown(f"⚪ **{label}** · Not run this session")

    if include_analysis and not all(
        [anomaly_result, forecast_result, recommendation_result]
    ):
        st.info(
            "Your PDF can still be generated. Any analysis module not run "
            "in this session will be clearly marked as unavailable in the report."
        )

    action_col, detail_col = st.columns([1, 2])
    with action_col:
        generate_report = st.button(
            "Generate PDF report",
            type="primary",
            use_container_width=True
        )
    with detail_col:
        st.caption(
            "The report includes spending totals and provider/service "
            "breakdowns, with optional anomaly, forecast, recommendation "
            "and detailed billing sections."
        )

    if generate_report:
        try:
            with st.spinner("Preparing your CloudSense AI PDF report..."):
                pdf_data = build_pdf_report(
                    dataframe=dataframe,
                    source_name=source_name,
                    include_billing_records=include_billing_records,
                    include_analysis=include_analysis
                )

            st.session_state["generated_pdf_report"] = pdf_data
            st.session_state["generated_pdf_filename"] = (
                f"CloudSense_AI_Report_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            )
            st.success("Your PDF report has been generated.")
        except Exception as error:
            st.error(f"Unable to generate the PDF report: {error}")

    generated_pdf = st.session_state.get("generated_pdf_report")
    generated_filename = st.session_state.get("generated_pdf_filename")

    if generated_pdf and generated_filename:
        st.markdown(
            '<div class="cs-section-kicker">Export ready</div>',
            unsafe_allow_html=True
        )
        with st.container(border=True):
            file_col, download_col = st.columns([1.6, 1])

            with file_col:
                st.markdown("#### CloudSense AI analysis report")
                st.write(generated_filename)
                st.caption(
                    f"PDF document · {len(generated_pdf) / 1024:,.1f} KB"
                )

            with download_col:
                st.download_button(
                    label="Download PDF report",
                    data=generated_pdf,
                    file_name=generated_filename,
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )
