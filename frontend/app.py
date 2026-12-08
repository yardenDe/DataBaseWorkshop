from __future__ import annotations

import streamlit as st
from api_client import APIClient, API_BASE_URL
from views.documents_view import render_documents_view
from views.words_view import render_words_view
from views.groups_view import render_groups_view
from views.expressions_view import render_expressions_view
from views.statistics_view import render_statistics_view

st.set_page_config(
    page_title="מערכת קונקורדנציה",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    .stApp, [data-testid="stAppViewContainer"] {
        direction: rtl !important;
    }

    [data-testid="stSidebar"] > div:first-child {
        direction: rtl !important;
        text-align: right !important;
    }

    .stMarkdown, p, h1, h2, h3, h4, label {
        text-align: right !important;
        direction: rtl !important;
    }

    [data-testid="stSidebar"] .stButton {
        margin-bottom: 10px !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        width: 100% !important;
        padding: 14px 18px !important;
        font-size: 1.05rem !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        justify-content: flex-start !important;
        text-align: right !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stDataFrame"], .stDataFrame, div[data-testid="stTable"] {
        direction: ltr !important;
        text-align: left !important;
    }
    .stSlider, [data-testid="stSlider"] {
        direction: ltr !important;
    }

    .kwic-box {
        background-color: #1e293b;
        color: #f8fafc;
        padding: 16px;
        border-radius: 8px;
        font-family: monospace;
        line-height: 1.6;
        white-space: pre-wrap;
        border-right: 5px solid #f59e0b;
        text-align: left !important;
        direction: ltr !important;
    }
    .kwic-highlight {
        background-color: #f59e0b;
        color: #000000;
        font-weight: bold;
        padding: 2px 6px;
        border-radius: 4px;
    }

    a.header-anchor, [data-testid="stHeaderActionElements"] {
        display: none !important;
    }

    .header-banner {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.75) 0%, rgba(15, 23, 42, 0.92) 100%);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 1.5rem 2rem 1.35rem 2rem;
        text-align: center !important;
        direction: rtl !important;
        margin-top: -35px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
    }
    .main-title {
        font-size: 2.35rem;
        font-weight: 800;
        letter-spacing: -0.4px;
        line-height: 1.25;
        background: linear-gradient(90deg, #ffffff 0%, #cbd5e1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.75rem;
    }
    .header-divider {
        width: 55%;
        height: 2px;
        margin: 0 auto 0.75rem auto;
        background: linear-gradient(90deg, transparent 0%, rgba(245, 158, 11, 0.85) 50%, transparent 100%);
        border-radius: 2px;
    }
    .sub-title {
        color: #94a3b8;
        font-size: 1.05rem;
        font-weight: 400;
        letter-spacing: 0.2px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "active_page" not in st.session_state:
    st.session_state.active_page = "ניהול ושליפת מסמכים"

st.markdown(
    """
    <div class='header-banner'>
        <div class='main-title'>מערכת קונקורדנציה ואחזור טקסט – ספרי מתכונים</div>
        <div class='header-divider'></div>
        <div class='sub-title'>סדנה בבסיסי נתונים (20563) | ליאור בירן וירדן דשא</div>
    </div>
    """,
    unsafe_allow_html=True,
)

NAV_ITEMS = [
    ("📚 ניהול ושליפת מסמכים", "ניהול ושליפת מסמכים"),
    ("🔍 אינדקס מילים והקשר", "אינדקס מילים והקשר"),
    ("🗂️ קבוצות מילים", "קבוצות מילים"),
    ("💬 ביטויים לשוניים", "ביטויים לשוניים"),
    ("📊 סטטיסטיקות וכריית מידע", "סטטיסטיקות וכריית מידע"),
]

with st.sidebar:
    st.write(" ")
    if st.button("🔌 בדיקת חיבור לשרת", use_container_width=True):
        ok, data, elapsed = APIClient.get_documents()
        if ok:
            st.success(
                f"החיבור תקין! השרת הגיב תוך {elapsed*1000:.1f} מילישניות. "
                f"קיימים {len(data)} מסמכים במערכת. (כתובת השרת: {API_BASE_URL})"
            )
        else:
            st.error("לא ניתן להתחבר לשרת. אנא ודא שהמערכת פועלת.")

    st.divider()
    st.markdown("### 🧭 ניווט במערכת")
    st.write("")

    for label, page_key in NAV_ITEMS:
        is_selected = st.session_state.active_page == page_key
        btn_type = "primary" if is_selected else "secondary"
        if st.button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

docs_ok, docs_list, _ = APIClient.get_documents()
if not docs_ok:
    docs_list = []
doc_map = {d["document_id"]: d for d in docs_list} if docs_list else {}

selected_page = st.session_state.active_page

if selected_page == "ניהול ושליפת מסמכים":
    render_documents_view(docs_list, doc_map)
elif selected_page == "אינדקס מילים והקשר":
    render_words_view(docs_list, doc_map)
elif selected_page == "קבוצות מילים":
    render_groups_view(docs_list)
elif selected_page == "ביטויים לשוניים":
    render_expressions_view(docs_list)
elif selected_page == "סטטיסטיקות וכריית מידע":
    render_statistics_view(docs_list, doc_map)