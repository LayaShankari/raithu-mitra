"""
app.py
-------
Raithu Mitra — Streamlit frontend entry point.
Home navigation, upload/capture/record widgets, reports, and alerts.
Run with: streamlit run app.py
"""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

import streamlit as st

from src.alerts.rule_engine import generate_alerts
from src.pipeline import get_all_records, run_audio_pipeline, run_image_pipeline, save_manual_record
from src.reports.expense_report import (
    expense_breakdown_chart,
    expense_trend_chart,
    export_expense_pdf,
    total_expense,
)
from src.reports.timeline import available_crops, timeline_chart
from src.reports.yield_report import net_profit_summary, profit_chart, yield_summary
from src.theme import footer, hero, inject_global_css

st.set_page_config(
    page_title="Raithu Mitra | రైతు మిత్ర",
    page_icon="🌾",
    layout="wide",
)
inject_global_css()

SEVERITY_ICON = {"high": "🔴", "medium": "🟠", "low": "🟢"}


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
def sidebar_nav() -> str:
    st.sidebar.markdown(
        "<h1 style='margin-bottom:0;'>🌾 Raithu Mitra</h1>"
        "<p style='margin-top:2px; opacity:0.85;'>రైతు మిత్ర — Farmer's Friend</p>",
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("---")
    return st.sidebar.radio(
        "Navigate",
        ["🏠 Home", "📷 Add Record", "💰 Expense Report", "🌱 Yield Report", "📅 Timeline", "✏️ Manual Entry"],
        label_visibility="collapsed",
    )


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_home():
    hero(
        "🏠 Welcome back",
        "Track expenses, yield, and farm activity — all stored safely on this device.",
        ["100% Offline", "CPU-only", "Telugu · Hindi · English"],
    )
    records = get_all_records()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Records", len(records))
    col2.metric("Total Expense", f"₹ {total_expense(records):,.0f}")
    crops = {r.get("crop") for r in records if r.get("crop")}
    col3.metric("Crops Tracked", len(crops))

    st.markdown("### 🔔 Alerts")
    alerts = generate_alerts(records)
    if not alerts:
        st.success("No active alerts. Everything looks on track.")
    for alert in alerts:
        icon = SEVERITY_ICON.get(alert.severity, "⚪")
        with st.container(border=True):
            st.markdown(f"{icon} **{alert.title}**")
            st.caption(alert.message)

    st.markdown("---")
    st.markdown("### 🧾 Recent Records")
    if records:
        recent = sorted(records, key=lambda r: r.get("date", ""), reverse=True)[:8]
        st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.info("No records yet. Go to **Add Record** to upload your first photo, bill, or voice note.")


def page_add_record():
    hero(
        "📷 Add a Record",
        "Upload a photo, bill, PDF, or record a voice note — we'll extract the details automatically.",
        ["OCR", "Whisper ASR", "On-device LLM"],
    )

    tab_image, tab_pdf, tab_voice = st.tabs(["📷 Photo / Bill", "📄 PDF", "🎙️ Voice Note"])

    with tab_image:
        st.write("Take a photo or upload an image of a notebook page, fertilizer bill, or seed receipt.")
        camera_img = st.camera_input("Use camera")
        uploaded_img = st.file_uploader("...or upload an image", type=["png", "jpg", "jpeg"])
        image_file = camera_img or uploaded_img

        if image_file is not None:
            st.image(image_file, caption="Preview", width=320)
            if st.button("Extract Record", key="extract_img"):
                with st.spinner("Reading and extracting record details..."):
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        tmp.write(image_file.getbuffer())
                        tmp_path = tmp.name
                    result = run_image_pipeline(tmp_path)
                _render_pipeline_result(result)

    with tab_pdf:
        st.write("Upload a printed fertilizer / seed / pesticide bill as a PDF.")
        pdf_file = st.file_uploader("Upload PDF", type=["pdf"], key="pdf_uploader")
        if pdf_file is not None and st.button("Extract Record", key="extract_pdf"):
            with st.spinner("Reading PDF and extracting record details..."):
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                    tmp.write(pdf_file.getbuffer())
                    tmp_path = tmp.name
                result = run_image_pipeline(tmp_path)
            _render_pipeline_result(result)

    with tab_voice:
        st.write("Record a short voice note describing what you did today.")
        lang = st.selectbox("Language", ["Telugu (te)", "Hindi (hi)", "English (en)"])
        lang_code = {"Telugu (te)": "te", "Hindi (hi)": "hi", "English (en)": "en"}[lang]
        audio_file = st.audio_input("Record voice note") if hasattr(st, "audio_input") else \
            st.file_uploader("Upload audio file", type=["wav", "mp3", "m4a"])

        if audio_file is not None:
            st.audio(audio_file)
            if st.button("Extract Record", key="extract_audio"):
                with st.spinner("Transcribing and extracting record details..."):
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                        tmp.write(audio_file.getbuffer())
                        tmp_path = tmp.name
                    result = run_audio_pipeline(tmp_path, lang_code)
                _render_pipeline_result(result)


def _render_pipeline_result(result):
    if result.success:
        st.success("Record saved successfully!")
        st.json(result.record)
        if result.warnings:
            for w in result.warnings:
                st.warning(w)
    else:
        st.error(result.error_message or "Something went wrong while processing this record.")
        if result.raw_text:
            with st.expander("Raw extracted text (for manual entry)"):
                st.text(result.raw_text)
        if result.record:
            st.info("We could extract part of the record. Please review and correct it below.")
            _manual_correction_form(prefill=result.record)


def _manual_correction_form(prefill: dict | None = None):
    prefill = prefill or {}
    with st.form("correction_form"):
        record_type = st.selectbox(
            "Record Type", ["expense", "sowing", "irrigation", "yield"],
            index=["expense", "sowing", "irrigation", "yield"].index(prefill.get("record_type", "expense"))
            if prefill.get("record_type") in ["expense", "sowing", "irrigation", "yield"] else 0,
        )
        crop = st.text_input("Crop", value=prefill.get("crop", ""))
        item = st.text_input("Item / Notes", value=prefill.get("item", prefill.get("notes", "")))
        amount = st.number_input("Amount (₹)", min_value=0.0, value=float(prefill.get("amount", 0.0) or 0.0))
        record_date = st.date_input("Date", value=date.today())
        submitted = st.form_submit_button("Save Record")

        if submitted:
            record = {
                "record_type": record_type,
                "crop": crop,
                "item": item,
                "amount": amount,
                "date": str(record_date),
            }
            result = save_manual_record(record)
            if result.success:
                st.success("Record saved.")
            else:
                st.error(result.error_message)


def page_manual_entry():
    hero(
        "✏️ Manual Entry",
        "Add or correct a record by hand — useful when OCR/voice extraction isn't available offline.",
    )
    _manual_correction_form()


def page_expense_report():
    hero("💰 Expense Report", "See where your money is going, crop by crop.")
    records = get_all_records()
    st.metric("Total Expense", f"₹ {total_expense(records):,.0f}")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(expense_breakdown_chart(records), use_container_width=True)
    with col2:
        st.plotly_chart(expense_trend_chart(records), use_container_width=True)

    st.markdown("---")
    farmer_name = st.text_input("Farmer name (for PDF report)", value="Farmer")
    if st.button("📥 Export PDF Report"):
        try:
            pdf_bytes = export_expense_pdf(records, farmer_name=farmer_name)
            st.download_button(
                "Download Expense Report PDF", data=pdf_bytes,
                file_name="raithu_mitra_expense_report.pdf", mime="application/pdf",
            )
        except Exception as exc:
            st.error(f"Couldn't generate PDF: {exc}")


def page_yield_report():
    hero("🌱 Yield Report", "Yield, income, and net profit — crop by crop, season by season.")
    records = get_all_records()

    st.markdown("### Yield Summary")
    df = yield_summary(records)
    if df.empty:
        st.info("No yield records yet.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown("### Net Profit by Crop")
    st.dataframe(net_profit_summary(records), use_container_width=True, hide_index=True)
    st.plotly_chart(profit_chart(records), use_container_width=True)


def page_timeline():
    hero("📅 Farm Timeline", "From sowing to harvest — every recorded activity, in order.")
    records = get_all_records()
    crops = available_crops(records)
    selected_crop = st.selectbox("Filter by crop", crops)
    st.plotly_chart(timeline_chart(records, selected_crop), use_container_width=True)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
PAGES = {
    "🏠 Home": page_home,
    "📷 Add Record": page_add_record,
    "💰 Expense Report": page_expense_report,
    "🌱 Yield Report": page_yield_report,
    "📅 Timeline": page_timeline,
    "✏️ Manual Entry": page_manual_entry,
}


def main():
    selected = sidebar_nav()
    st.sidebar.markdown("---")
    st.sidebar.caption("100% offline · No cloud calls · CPU-only")
    PAGES[selected]()
    footer()


if __name__ == "__main__":
    main()
