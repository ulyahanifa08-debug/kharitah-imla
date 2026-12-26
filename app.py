import os
from google import genai
import streamlit as st

# Konfigurasi halaman
st.set_page_config(
    page_title="خَرِيطَةُ الْإِمْلَاءِ — Koreksi AI", page_icon="📝", layout="centered"
)

# CSS custom untuk nuansa mint + dukungan teks Arab RTL
st.markdown(
    """
<style>
    .stApp {
        background-color: #FFFFFF;
    }
    .arab-box {
        direction: rtl;
        text-align: right;
        font-size: 20px;
        line-height: 1.9;
        background-color: #F0FAF6;
        border-right: 5px solid #6CC4A1;
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 12px;
    }
    .stTextArea textarea {
        direction: rtl;
        text-align: right;
        font-size: 18px;
    }
    .stButton > button {
        background-color: #6CC4A1;
        color: white;
        font-weight: bold;
        border-radius: 8px;
        border: none;
        padding: 0.5rem 1.5rem;
    }
    .stButton > button:hover {
        background-color: #55AE8B;
        color: white;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Setup Gemini API (mengambil dari Streamlit Secrets atau Environment Variable)
api_key = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))

# Database Kunci Jawaban Bab 1: Al-Hamzah (Imla' Mandzur)
DATA_LATIHAN = {
    "mandzur": {
        "judul": "٢. الإملاء المنظور — الباب الأول (الهمزة)",
        "instruksi": (
            "اختر المستوى، ثم اكتب الكلمات أو الجمل التي حفظتها بدون النظر إلى"
            " الكتاب، واضغط على زر التصحيح."
        ),
        "level": {
            "المستوى ١: كلمات مفردة (١٥ كلمة)": (
                "اِجْتِمَاعٌ — اِكْتِسَابٌ — إِبْدَاعٌ — أَثَرٌ — تَأَمَّلَ — مَسْؤُولٌ — رَ
