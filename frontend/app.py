"""
app.py
-------
Raithu Mitra — Streamlit frontend entry point.
Home navigation, upload/capture/record widgets, reports, and alerts.
Run with: streamlit run app.py
"""

from __future__ import annotations

import importlib
import tempfile
from datetime import date

import streamlit as st

from src.alerts.rule_engine import generate_alerts
from src.pipeline import (
    ask_ai_assistant,
    extract_audio_record,
    extract_image_record,
    get_all_records,
    save_manual_record,
    save_reviewed_record,
    save_reviewed_records,
)
from src.reports.expense_report import (
    expense_breakdown_chart,
    expense_items_table,
    expense_trend_chart,
    export_expense_pdf,
    total_expense,
)
from src.reports.timeline import available_crops, timeline_chart
from src.reports.yield_report import net_profit_summary, profit_chart, yield_summary
import src.auth as auth_module
from src.theme import footer, hero, inject_global_css

auth_module = importlib.reload(auth_module)
authenticate_user = auth_module.authenticate_user
register_user = auth_module.register_user

st.set_page_config(
    page_title="Raithu Mitra | రైతు మిత్ర",
    page_icon="🌾",
    layout="wide",
)
inject_global_css()

SEVERITY_ICON = {"high": "🔴", "medium": "🟠", "low": "🟢"}

LANGUAGES = {
    "en": "English",
    "te": "తెలుగు",
    "hi": "हिन्दी",
}

TEXT = {
    "en": {
        "nav": "Navigate",
        "home": "Home",
        "assistant": "AI Assistant",
        "extractor": "AI Record Extractor",
        "expense_report": "Expense Report",
        "yield_report": "Yield Report",
        "timeline": "Timeline",
        "manual_entry": "Manual Entry",
        "offline_caption": "100% offline · No cloud calls · CPU-only",
        "home_title": "Welcome back",
        "home_subtitle": "Track expenses, yield, and farm activity — all stored safely on this device.",
        "login_title": "Welcome to Raithu Mitra",
        "login_subtitle": "Login with your name and phone number to continue.",
        "register_title": "Create a new account",
        "register_subtitle": "Register with name, phone number, and email.",
        "login_button": "Login",
        "register_button": "Register",
        "logout_button": "Logout",
        "name": "Name",
        "phone": "Phone number",
        "email": "Email",
        "phone_only_login": "Login only requires name and phone number.",
        "auth_switch_login": "Already registered? Login",
        "auth_switch_register": "New user? Register",
        "login_success": "Logged in successfully.",
        "register_success": "Registration complete. You are now logged in.",
        "login_error": "Name and phone number did not match any registered user.",
        "register_error": "Could not register. Please try again.",
        "phone_already_registered": "This phone number is already registered.",
        "required_fields": "All fields are required.",
        "logged_in_as": "Logged in as",
        "auth_required": "Please login or register to use Raithu Mitra.",
        "go_to_register": "Go to Register",
        "total_records": "Total Records",
        "total_expense": "Total Expense",
        "crops_tracked": "Crops Tracked",
        "alerts": "Alerts",
        "no_alerts": "No active alerts. Everything looks on track.",
        "recent_records": "Recent Records",
        "no_records": "No records yet. Go to AI Record Extractor to upload your first photo, bill, or voice note.",
        "extractor_title": "AI Record Extractor",
        "extractor_subtitle": "Upload a handwritten notebook page or bill, review the AI JSON, then save it to SQLite.",
        "photo_tab": "Photo / Bill",
        "pdf_tab": "PDF",
        "voice_tab": "Voice Note",
        "photo_help": "Take a photo or upload an image of a notebook page, fertilizer bill, or seed receipt.",
        "camera": "Use camera",
        "upload_image": "...or upload an image",
        "pdf_help": "Upload a printed fertilizer / seed / pesticide bill as a PDF.",
        "upload_pdf": "Upload PDF",
        "voice_help": "Record a short voice note describing what you did today.",
        "speech_language": "Speech language",
        "extract_record": "Extract Record",
        "reading_extracting": "Reading text and creating draft JSON...",
        "transcribing_extracting": "Transcribing and creating draft JSON...",
        "draft_ready": "Draft extracted. Review the fields before saving.",
        "raw_text": "Raw extracted text",
        "review_save": "Review extracted fields",
        "record_type": "Record Type",
        "crop": "Crop",
        "item": "Item / Activity",
        "quantity": "Quantity",
        "unit": "Unit",
        "amount": "Amount (INR)",
        "date": "Date",
        "notes": "Notes",
        "save_sqlite": "Save to SQLite",
        "save_all_items": "Save all bill items",
        "bill_items": "Bill items",
        "saved": "Saved to SQLite. The dashboard is updated.",
        "saved_items": "Saved all bill items. The dashboard is updated.",
        "updated_dashboard": "Updated Dashboard",
        "manual_title": "Manual Entry",
        "manual_subtitle": "Add or correct a record by hand — useful when OCR/voice extraction is not available offline.",
        "assistant_title": "AI Assistant",
        "assistant_subtitle": "Ask practical farming questions about fertilizers, pesticides, soil health, pests, diseases, and safe practices.",
        "assistant_question": "Ask your agriculture question",
        "assistant_placeholder": "Example: What is urea fertilizer and when should I apply it?",
        "assistant_ask": "Ask RaithuMitra AI",
        "assistant_empty": "Type a farming question first.",
        "assistant_history": "Recent Answers",
    },
    "te": {
        "nav": "నావిగేషన్",
        "home": "హోమ్",
        "assistant": "AI సహాయకుడు",
        "extractor": "AI రికార్డ్ ఎక్స్‌ట్రాక్టర్",
        "expense_report": "ఖర్చుల నివేదిక",
        "yield_report": "దిగుబడి నివేదిక",
        "timeline": "టైమ్‌లైన్",
        "manual_entry": "మాన్యువల్ ఎంట్రీ",
        "offline_caption": "100% ఆఫ్‌లైన్ · క్లౌడ్ కాల్స్ లేవు · CPU-only",
        "logout_button": "లాగ్ అవుట్",
        "home_title": "మళ్లీ స్వాగతం",
        "home_subtitle": "ఖర్చులు, దిగుబడి, వ్యవసాయ పనులు అన్నీ ఈ పరికరంలోనే సురక్షితంగా నిల్వ అవుతాయి.",
        "total_records": "మొత్తం రికార్డులు",
        "total_expense": "మొత్తం ఖర్చు",
        "crops_tracked": "ట్రాక్ చేసిన పంటలు",
        "alerts": "అలర్ట్లు",
        "no_alerts": "ప్రస్తుతం అలర్ట్లు లేవు. అన్నీ బాగున్నాయి.",
        "recent_records": "తాజా రికార్డులు",
        "no_records": "ఇంకా రికార్డులు లేవు. మొదటి ఫోటో, బిల్ లేదా వాయిస్ నోట్‌ను AI రికార్డ్ ఎక్స్‌ట్రాక్టర్‌లో అప్‌లోడ్ చేయండి.",
        "extractor_title": "AI రికార్డ్ ఎక్స్‌ట్రాక్టర్",
        "extractor_subtitle": "చేతిరాత నోట్‌బుక్ పేజీ లేదా బిల్ అప్‌లోడ్ చేసి, AI JSON‌ను పరిశీలించి SQLiteలో సేవ్ చేయండి.",
        "photo_tab": "ఫోటో / బిల్",
        "pdf_tab": "PDF",
        "voice_tab": "వాయిస్ నోట్",
        "photo_help": "నోట్‌బుక్ పేజీ, ఎరువుల బిల్ లేదా విత్తనాల రసీదు ఫోటో తీసి అప్‌లోడ్ చేయండి.",
        "camera": "కెమెరా వాడండి",
        "upload_image": "...లేదా చిత్రం అప్‌లోడ్ చేయండి",
        "pdf_help": "ఎరువు / విత్తనం / పురుగుమందు బిల్ PDFగా అప్‌లోడ్ చేయండి.",
        "upload_pdf": "PDF అప్‌లోడ్",
        "voice_help": "ఈ రోజు చేసిన పనిని చిన్న వాయిస్ నోట్‌గా రికార్డ్ చేయండి.",
        "speech_language": "మాట్లాడిన భాష",
        "extract_record": "రికార్డ్ ఎక్స్‌ట్రాక్ట్ చేయండి",
        "reading_extracting": "టెక్స్ట్ చదివి డ్రాఫ్ట్ JSON తయారు చేస్తోంది...",
        "transcribing_extracting": "వాయిస్‌ను టెక్స్ట్ చేసి డ్రాఫ్ట్ JSON తయారు చేస్తోంది...",
        "draft_ready": "డ్రాఫ్ట్ సిద్ధం. సేవ్ చేసే ముందు వివరాలు పరిశీలించండి.",
        "raw_text": "ఎక్స్‌ట్రాక్ట్ చేసిన అసలు టెక్స్ట్",
        "review_save": "ఎక్స్‌ట్రాక్ట్ చేసిన ఫీల్డ్‌లు పరిశీలించండి",
        "record_type": "రికార్డ్ రకం",
        "crop": "పంట",
        "item": "వస్తువు / పని",
        "quantity": "పరిమాణం",
        "unit": "యూనిట్",
        "amount": "మొత్తం (INR)",
        "date": "తేదీ",
        "notes": "గమనికలు",
        "save_sqlite": "SQLiteలో సేవ్ చేయండి",
        "save_all_items": "అన్ని బిల్ వస్తువులను సేవ్ చేయండి",
        "bill_items": "బిల్ వస్తువులు",
        "saved": "SQLiteలో సేవ్ అయింది. డ్యాష్‌బోర్డ్ నవీకరించబడింది.",
        "saved_items": "అన్ని బిల్ వస్తువులు సేవ్ అయ్యాయి. డ్యాష్‌బోర్డ్ నవీకరించబడింది.",
        "updated_dashboard": "నవీకరించిన డ్యాష్‌బోర్డ్",
        "manual_title": "మాన్యువల్ ఎంట్రీ",
        "manual_subtitle": "OCR/వాయిస్ ఎక్స్‌ట్రాక్షన్ ఆఫ్‌లైన్‌లో అందుబాటులో లేనప్పుడు రికార్డ్‌ను చేతితో జోడించండి లేదా సరిచేయండి.",
        "assistant_title": "AI సహాయకుడు",
        "assistant_subtitle": "ఎరువులు, పురుగుమందులు, మట్టి ఆరోగ్యం, పురుగులు, తెగుళ్లు, సురక్షిత వ్యవసాయ పద్ధతుల గురించి అడగండి.",
        "assistant_question": "మీ వ్యవసాయ ప్రశ్న అడగండి",
        "assistant_placeholder": "ఉదాహరణ: యూరియా ఎరువు ఎప్పుడు వేయాలి?",
        "assistant_ask": "రైతు మిత్ర AIని అడగండి",
        "assistant_empty": "ముందుగా వ్యవసాయ ప్రశ్న టైప్ చేయండి.",
        "assistant_history": "తాజా సమాధానాలు",
    },
    "hi": {
        "nav": "नेविगेशन",
        "home": "होम",
        "assistant": "AI सहायक",
        "extractor": "AI रिकॉर्ड एक्सट्रैक्टर",
        "expense_report": "खर्च रिपोर्ट",
        "yield_report": "उपज रिपोर्ट",
        "timeline": "टाइमलाइन",
        "manual_entry": "मैनुअल एंट्री",
        "offline_caption": "100% ऑफलाइन · कोई क्लाउड कॉल नहीं · CPU-only",
        "logout_button": "लॉग आउट",
        "home_title": "फिर से स्वागत है",
        "home_subtitle": "खर्च, उपज और खेती की गतिविधियां इसी डिवाइस पर सुरक्षित रखें.",
        "total_records": "कुल रिकॉर्ड",
        "total_expense": "कुल खर्च",
        "crops_tracked": "ट्रैक की गई फसलें",
        "alerts": "अलर्ट",
        "no_alerts": "अभी कोई अलर्ट नहीं. सब ठीक दिख रहा है.",
        "recent_records": "हाल के रिकॉर्ड",
        "no_records": "अभी कोई रिकॉर्ड नहीं. पहला फोटो, बिल या वॉइस नोट AI रिकॉर्ड एक्सट्रैक्टर में अपलोड करें.",
        "extractor_title": "AI रिकॉर्ड एक्सट्रैक्टर",
        "extractor_subtitle": "हस्तलिखित नोटबुक पेज या बिल अपलोड करें, AI JSON जांचें, फिर SQLite में सेव करें.",
        "photo_tab": "फोटो / बिल",
        "pdf_tab": "PDF",
        "voice_tab": "वॉइस नोट",
        "photo_help": "नोटबुक पेज, खाद बिल या बीज रसीद की फोटो लें या अपलोड करें.",
        "camera": "कैमरा इस्तेमाल करें",
        "upload_image": "...या इमेज अपलोड करें",
        "pdf_help": "खाद / बीज / कीटनाशक बिल PDF के रूप में अपलोड करें.",
        "upload_pdf": "PDF अपलोड करें",
        "voice_help": "आज किए गए काम का छोटा वॉइस नोट रिकॉर्ड करें.",
        "speech_language": "बोली गई भाषा",
        "extract_record": "रिकॉर्ड निकालें",
        "reading_extracting": "टेक्स्ट पढ़कर ड्राफ्ट JSON बना रहा है...",
        "transcribing_extracting": "वॉइस को टेक्स्ट करके ड्राफ्ट JSON बना रहा है...",
        "draft_ready": "ड्राफ्ट तैयार है. सेव करने से पहले फील्ड जांचें.",
        "raw_text": "निकाला गया मूल टेक्स्ट",
        "review_save": "निकाले गए फील्ड जांचें",
        "record_type": "रिकॉर्ड प्रकार",
        "crop": "फसल",
        "item": "आइटम / गतिविधि",
        "quantity": "मात्रा",
        "unit": "यूनिट",
        "amount": "राशि (INR)",
        "date": "तारीख",
        "notes": "नोट्स",
        "save_sqlite": "SQLite में सेव करें",
        "save_all_items": "सभी बिल आइटम सेव करें",
        "bill_items": "बिल आइटम",
        "saved": "SQLite में सेव हो गया. डैशबोर्ड अपडेट है.",
        "saved_items": "सभी बिल आइटम सेव हो गए. डैशबोर्ड अपडेट है.",
        "updated_dashboard": "अपडेटेड डैशबोर्ड",
        "manual_title": "मैनुअल एंट्री",
        "manual_subtitle": "OCR/वॉइस एक्सट्रैक्शन ऑफलाइन उपलब्ध न होने पर रिकॉर्ड हाथ से जोड़ें या सुधारें.",
        "assistant_title": "AI सहायक",
        "assistant_subtitle": "खाद, कीटनाशक, मिट्टी स्वास्थ्य, कीट, रोग और सुरक्षित खेती के बारे में पूछें.",
        "assistant_question": "अपना कृषि सवाल पूछें",
        "assistant_placeholder": "उदाहरण: यूरिया खाद क्या है और कब डालें?",
        "assistant_ask": "RaithuMitra AI से पूछें",
        "assistant_empty": "पहले कृषि से जुड़ा सवाल लिखें.",
        "assistant_history": "हाल के उत्तर",
    },
}

PAGE_IDS = [
    "login",
    "register",
    "home",
    "assistant",
    "extractor",
    "expense_report",
    "yield_report",
    "timeline",
    "manual_entry",
]


def _lang() -> str:
    return st.session_state.get("language", "en")


def is_authenticated() -> bool:
    return "user" in st.session_state and st.session_state["user"] is not None


def t(key: str) -> str:
    return TEXT.get(_lang(), TEXT["en"]).get(key, TEXT["en"].get(key, key))


def _current_user_name() -> str:
    return st.session_state.get("user", {}).get("name", "")


def _current_user_id() -> str | None:
    user = st.session_state.get("user")
    if not user:
        return None
    return str(user.get("phone") or "").strip() or None


def _logout() -> None:
    for key in ("user", "assistant_history", "pending_extraction"):
        st.session_state.pop(key, None)
    st.rerun()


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
    st.sidebar.selectbox(
        "Language / భాష / भाषा",
        options=list(LANGUAGES.keys()),
        format_func=lambda code: LANGUAGES[code],
        key="language",
    )
    st.sidebar.markdown("---")
    page_labels = {
        "login": "🔐 Login",
        "register": "📝 Register",
        "home": f"🏠 {t('home')}",
        "assistant": f"💬 {t('assistant')}",
        "extractor": f"🤖 {t('extractor')}",
        "expense_report": f"💰 {t('expense_report')}",
        "yield_report": f"🌱 {t('yield_report')}",
        "timeline": f"📅 {t('timeline')}",
        "manual_entry": f"✏️ {t('manual_entry')}",
    }
    selected = st.sidebar.radio(
        t("nav"),
        PAGE_IDS,
        format_func=lambda page_id: page_labels[page_id],
        label_visibility="collapsed",
    )

    if is_authenticated():
        st.sidebar.markdown("---")
        st.sidebar.caption(f"{t('logged_in_as')}: {_current_user_name()}")
        if st.sidebar.button(t("logout_button"), use_container_width=True):
            _logout()

    if is_authenticated():
        if selected in {"login", "register"}:
            return "home"
    else:
        if selected not in {"login", "register"}:
            return "login"

    return selected


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_login():
    hero(
        f"🔐 {t('login_title')}",
        t("login_subtitle"),
    )
    if "auth_mode" not in st.session_state:
        st.session_state["auth_mode"] = "login"

    with st.form("login_form"):
        name = st.text_input(t("name"))
        phone = st.text_input(t("phone"))
        submitted = st.form_submit_button(t("login_button"))

    if submitted:
        if not name.strip() or not phone.strip():
            st.warning(t("required_fields"))
        else:
            user = authenticate_user(name, phone)
            if user is None:
                st.error(t("login_error"))
            else:
                st.session_state["user"] = user
                st.success(t("login_success"))
                st.rerun()

    st.write(t("phone_only_login"))
    if st.button(t("auth_switch_register")):
        st.session_state["auth_mode"] = "register"
        st.rerun()


def page_register():
    hero(
        f"📝 {t('register_title')}",
        t("register_subtitle"),
    )
    with st.form("register_form"):
        name = st.text_input(t("name"))
        phone = st.text_input(t("phone"))
        email = st.text_input(t("email"))
        submitted = st.form_submit_button(t("register_button"))

    if submitted:
        if not name.strip() or not phone.strip() or not email.strip():
            st.warning(t("required_fields"))
        else:
            success, result = register_user(name, phone, email)
            if not success:
                if result == "Phone number already registered.":
                    st.error(t("phone_already_registered"))
                else:
                    st.error(t("register_error"))
            else:
                st.session_state["user"] = result
                st.success(t("register_success"))
                st.rerun()

    if st.button(t("auth_switch_login")):
        st.session_state["auth_mode"] = "login"
        st.rerun()


def page_home():
    hero(
        f"🏠 {t('home_title')}",
        t("home_subtitle"),
        ["100% Offline", "CPU-only", "Telugu · Hindi · English"],
    )
    st.write(f"**{t('logged_in_as')}:** {_current_user_name()}")
    records = get_all_records(user_id=_current_user_id())

    col1, col2, col3 = st.columns(3)
    col1.metric(t("total_records"), len(records))
    col2.metric(t("total_expense"), f"₹ {total_expense(records):,.0f}")
    crops = {r.get("crop") for r in records if r.get("crop")}
    col3.metric(t("crops_tracked"), len(crops))

    st.markdown(f"### 🔔 {t('alerts')}")
    alerts = generate_alerts(records)
    if not alerts:
        st.success(t("no_alerts"))
    for alert in alerts:
        icon = SEVERITY_ICON.get(alert.severity, "⚪")
        with st.container(border=True):
            st.markdown(f"{icon} **{alert.title}**")
            st.caption(alert.message)

    st.markdown("---")
    st.markdown(f"### 🧾 {t('recent_records')}")
    if records:
        recent = sorted(records, key=lambda r: r.get("date", ""), reverse=True)[:8]
        st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.info(t("no_records"))


def page_add_record():
    hero(
        f"🤖 {t('extractor_title')}",
        t("extractor_subtitle"),
        ["OCR", "Local LLM", "Review", "SQLite"],
    )
    st.write(f"**{t('logged_in_as')}:** {_current_user_name()}")

    tab_image, tab_pdf, tab_voice = st.tabs(
        [f"📷 {t('photo_tab')}", f"📄 {t('pdf_tab')}", f"🎙️ {t('voice_tab')}"]
    )

    with tab_image:
        st.write(t("photo_help"))
        camera_img = st.camera_input(t("camera"))
        uploaded_img = st.file_uploader(t("upload_image"), type=["png", "jpg", "jpeg"])
        image_file = camera_img or uploaded_img

        if image_file is not None:
            st.image(image_file, caption="Preview", width=320)
            if st.button(t("extract_record"), key="extract_img"):
                with st.spinner(t("reading_extracting")):
                    tmp_path = _write_upload_to_temp(image_file, ".png")
                    result = extract_image_record(tmp_path)
                _set_pending_extraction(result, tmp_path)

    with tab_pdf:
        st.write(t("pdf_help"))
        pdf_file = st.file_uploader(t("upload_pdf"), type=["pdf"], key="pdf_uploader")
        if pdf_file is not None and st.button(t("extract_record"), key="extract_pdf"):
            with st.spinner(t("reading_extracting")):
                tmp_path = _write_upload_to_temp(pdf_file, ".pdf")
                result = extract_image_record(tmp_path)
            _set_pending_extraction(result, tmp_path)

    with tab_voice:
        st.write(t("voice_help"))
        lang = st.selectbox(t("speech_language"), ["Telugu (te)", "Hindi (hi)", "English (en)"])
        lang_code = {"Telugu (te)": "te", "Hindi (hi)": "hi", "English (en)": "en"}[lang]
        audio_file = (
            st.audio_input("Record voice note")
            if hasattr(st, "audio_input")
            else st.file_uploader("Upload audio file", type=["wav", "mp3", "m4a"])
        )

        if audio_file is not None:
            st.audio(audio_file)
            if st.button(t("extract_record"), key="extract_audio"):
                with st.spinner(t("transcribing_extracting")):
                    tmp_path = _write_upload_to_temp(audio_file, ".wav")
                    result = extract_audio_record(tmp_path, lang_code)
                _set_pending_extraction(result, None)

    _render_pending_extraction()


def page_ai_assistant():
    hero(
        f"💬 {t('assistant_title')}",
        t("assistant_subtitle"),
        ["Offline", "Telugu · Hindi · English", "Farmer Safety"],
    )

    if "assistant_history" not in st.session_state:
        st.session_state["assistant_history"] = []

    with st.form("assistant_form"):
        question = st.text_area(
            t("assistant_question"),
            placeholder=t("assistant_placeholder"),
            height=120,
        )
        submitted = st.form_submit_button(t("assistant_ask"))

    if submitted:
        if not question.strip():
            st.warning(t("assistant_empty"))
        else:
            answer = ask_ai_assistant(question)
            st.session_state["assistant_history"].insert(
                0,
                {"question": question.strip(), "answer": answer},
            )

    history = st.session_state["assistant_history"]
    if history:
        st.markdown(f"### {t('assistant_history')}")
        for item in history[:5]:
            with st.container(border=True):
                st.markdown(f"**{item['question']}**")
                st.write(item["answer"])


def _write_upload_to_temp(uploaded_file, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(uploaded_file.getbuffer())
        return tmp.name


def _set_pending_extraction(result, source_file_path: str | None) -> None:
    st.session_state["pending_extraction"] = {
        "success": result.success,
        "record": result.record,
        "records": result.records,
        "raw_text": result.raw_text,
        "warnings": result.warnings,
        "stage": result.stage,
        "error_message": result.error_message,
        "source_file_path": source_file_path,
    }


def _render_pending_extraction() -> None:
    pending = st.session_state.get("pending_extraction")
    if not pending:
        return

    st.markdown("---")
    if pending.get("success"):
        st.success(t("draft_ready"))
    else:
        st.error(
            pending.get("error_message") or "Something went wrong while processing this record."
        )

    if pending.get("warnings"):
        for warning in pending["warnings"]:
            st.warning(warning)

    if pending.get("raw_text"):
        with st.expander(t("raw_text")):
            st.text(pending["raw_text"])

    records = pending.get("records") or []
    if len(records) > 1:
        st.json(records)
        _review_extracted_records_form(records, pending.get("source_file_path"))
        return

    record = pending.get("record")
    if record:
        st.json(record)
        _review_extracted_form(record, pending.get("source_file_path"))


def _review_extracted_form(prefill: dict, source_file_path: str | None = None) -> None:
    st.markdown(f"### {t('review_save')}")
    record = _record_form("ai_review_form", prefill, submit_label=t("save_sqlite"))
    if record is None:
        return

    result = save_reviewed_record(
        record, source_file_path=source_file_path, user_id=_current_user_id()
    )
    if result.success:
        st.session_state.pop("pending_extraction", None)
        st.success(t("saved"))
        _render_dashboard_snapshot()
    else:
        st.error(result.error_message)
        for warning in result.warnings:
            st.warning(warning)


def _review_extracted_records_form(
    records: list[dict], source_file_path: str | None = None
) -> None:
    st.markdown(f"### {t('bill_items')}")
    edited = st.data_editor(
        records,
        num_rows="dynamic",
        use_container_width=True,
        key="bill_items_editor",
        column_order=("record_type", "crop", "item", "quantity", "unit", "amount", "date", "notes"),
    )
    edited_records = _records_from_editor(edited)
    if not st.button(t("save_all_items"), type="primary"):
        return

    result = save_reviewed_records(
        edited_records,
        source_file_path=source_file_path,
        user_id=_current_user_id(),
    )
    if result.success:
        st.session_state.pop("pending_extraction", None)
        st.success(t("saved_items"))
        _render_dashboard_snapshot()
    else:
        st.error(result.error_message)
        for warning in result.warnings:
            st.warning(warning)


def _records_from_editor(edited) -> list[dict]:
    if hasattr(edited, "to_dict"):
        return edited.to_dict("records")
    return [dict(record) for record in edited]


def _manual_correction_form(prefill: dict | None = None):
    record = _record_form("correction_form", prefill or {}, submit_label=t("save_sqlite"))
    if record is None:
        return

    result = save_manual_record(record, user_id=_current_user_id())
    if result.success:
        st.success(t("saved"))
        _render_dashboard_snapshot()
    else:
        st.error(result.error_message)


def _record_form(form_key: str, prefill: dict, submit_label: str) -> dict | None:
    record_types = ["expense", "sowing", "irrigation", "yield", "other"]
    record_type_value = prefill.get("record_type", "expense")
    if record_type_value not in record_types:
        record_type_value = "expense"

    with st.form(form_key):
        col1, col2 = st.columns(2)
        with col1:
            record_type = st.selectbox(
                t("record_type"),
                record_types,
                index=record_types.index(record_type_value),
            )
            crop = st.text_input(t("crop"), value=str(prefill.get("crop") or ""))
            item = st.text_input(
                t("item"),
                value=str(
                    prefill.get("item")
                    or prefill.get("fertilizer")
                    or prefill.get("pesticide")
                    or ""
                ),
            )
            amount = st.number_input(
                t("amount"),
                min_value=0.0,
                value=float(prefill.get("amount", prefill.get("expense", 0.0)) or 0.0),
            )
        with col2:
            quantity = st.number_input(
                t("quantity"),
                min_value=0.0,
                value=float(prefill.get("quantity") or 0.0),
            )
            unit = st.text_input(t("unit"), value=str(prefill.get("unit") or ""))
            record_date = st.date_input(t("date"), value=_date_value(prefill.get("date")))
            notes = st.text_area(t("notes"), value=str(prefill.get("notes") or ""))

        submitted = st.form_submit_button(submit_label)

    if not submitted:
        return None

    return {
        "record_type": record_type,
        "crop": crop.strip() or None,
        "item": item.strip() or None,
        "amount": amount,
        "quantity": quantity if quantity > 0 else None,
        "unit": unit.strip() or None,
        "date": str(record_date),
        "notes": notes.strip() or None,
    }


def _date_value(value) -> date:
    if isinstance(value, date):
        return value
    if value:
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            pass
    return date.today()


def _render_dashboard_snapshot() -> None:
    records = get_all_records(user_id=_current_user_id())
    st.markdown(f"### {t('updated_dashboard')}")
    col1, col2, col3 = st.columns(3)
    col1.metric(t("total_records"), len(records))
    col2.metric(t("total_expense"), f"₹ {total_expense(records):,.0f}")
    crops = {r.get("crop") for r in records if r.get("crop")}
    col3.metric(t("crops_tracked"), len(crops))


def page_manual_entry():
    hero(
        f"✏️ {t('manual_title')}",
        t("manual_subtitle"),
    )
    _manual_correction_form()


def page_expense_report():
    hero(f"💰 {t('expense_report')}", "See where your money is going, crop by crop.")
    records = get_all_records(user_id=_current_user_id())
    st.metric("Total Expense", f"₹ {total_expense(records):,.0f}")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(expense_breakdown_chart(records), use_container_width=True)
    with col2:
        st.plotly_chart(expense_trend_chart(records), use_container_width=True)

    st.markdown("### Expense Items")
    items_df = expense_items_table(records)
    if items_df.empty:
        st.info("No expense items saved yet.")
    else:
        st.dataframe(items_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    farmer_name = st.text_input("Farmer name (for PDF report)", value="Farmer")
    if st.button("📥 Export PDF Report"):
        try:
            pdf_bytes = export_expense_pdf(records, farmer_name=farmer_name)
            st.download_button(
                "Download Expense Report PDF",
                data=pdf_bytes,
                file_name="raithu_mitra_expense_report.pdf",
                mime="application/pdf",
            )
        except Exception as exc:
            st.error(f"Couldn't generate PDF: {exc}")


def page_yield_report():
    hero(
        f"🌱 {t('yield_report')}", "Yield, income, and net profit — crop by crop, season by season."
    )
    records = get_all_records(user_id=_current_user_id())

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
    hero(f"📅 {t('timeline')}", "From sowing to harvest — every recorded activity, in order.")
    records = get_all_records(user_id=_current_user_id())
    crops = available_crops(records)
    selected_crop = st.selectbox("Filter by crop", crops)
    st.plotly_chart(timeline_chart(records, selected_crop), use_container_width=True)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
PAGES = {
    "login": page_login,
    "register": page_register,
    "home": page_home,
    "assistant": page_ai_assistant,
    "extractor": page_add_record,
    "expense_report": page_expense_report,
    "yield_report": page_yield_report,
    "timeline": page_timeline,
    "manual_entry": page_manual_entry,
}


def main():
    selected = sidebar_nav()
    st.sidebar.markdown("---")
    st.sidebar.caption(t("offline_caption"))
    PAGES[selected]()
    footer()


if __name__ == "__main__":
    main()
