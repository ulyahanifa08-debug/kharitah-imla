import streamlit as st
from google import genai

# Konfigurasi halaman
st.set_page_config(
    page_title="خَرِيطَةُ الْإِمْلَاءِ — Koreksi Otomatis",
    page_icon="✍️",
    layout="centered"
)

# CSS untuk tampilan RTL (kanan ke kiri) dan nuansa warna buku
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;600;700&display=swap');
    
    .main {
        background-color: #ffffff;
    }
    .rtl-box {
        direction: rtl;
        text-align: right;
        font-family: 'Cairo', 'Amiri', sans-serif;
    }
    .header-ribbon {
        background: linear-gradient(135deg, #2bb5a0, #48c9b0);
        color: white;
        padding: 16px 24px;
        border-radius: 12px;
        text-align: center;
        font-family: 'Cairo', sans-serif;
        box-shadow: 0 4px 10px rgba(43, 181, 160, 0.25);
        margin-bottom: 20px;
    }
    .instruction-card {
        background-color: #f0faf8;
        border-right: 5px solid #2bb5a0;
        padding: 14px 18px;
        border-radius: 8px;
        margin-bottom: 18px;
        direction: rtl;
        text-align: right;
        font-family: 'Cairo', sans-serif;
        color: #1f3b37;
    }
    textarea {
        direction: rtl !important;
        text-align: right !important;
        font-family: 'Amiri', 'Cairo', sans-serif !important;
        font-size: 20px !important;
        line-height: 1.8 !important;
    }
    </style>
""", unsafe_allow_html=True)

# Ambil API Key dari Streamlit Secrets
try:
    api_key = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)
except Exception:
    st.error("⚠️ GEMINI_API_KEY belum diatur di Streamlit Secrets.")
    st.stop()

# Data latihan (bisa dikembangkan untuk bab dan jenis latihan lain)
DATA_LATIHAN = {
    ("1", "mandzur"): {
        "judul": "٢. الإملاء المنظور — الباب الأول (الهمزة)",
        "instruksi": "اختر المستوى، ثم اكتب الكلمات أو الجمل التي حفظتها بدون النظر إلى الكتاب، واضغط على زر التصحيح.",
        "level": {
            "المستوى ١: كلمات مفردة (١٥ كلمة)": "اِجْتِمَاعٌ — اِكْتِسَابٌ — إِبْدَاعٌ — أَثَرٌ — تَأَمَّلَ — مَسْؤُولٌ — رَئِيسٌ — بِئْرٌ — مَلْجَأٌ — دِفْءٌ — اِسْتِنْتَاجٌ — إِعْدَادٌ — مُؤْتَمَرٌ — هَيْئَةٌ — ضَوْءٌ",
            "المستوى ٢: جمل قصيرة (٧ جمل)": "١. اِجْتَمَعَ الطُّلَّابُ فِي الْقَاعَةِ لِإِعْدَادِ الْبَحْثِ الْعِلْمِيِّ.\n٢. يَأْخُذُ الْمَسْؤُولُ رَأْيَ الْهَيْئَةِ قَبْلَ إِصْدَارِ الْقَرَارِ.\n٣. اِسْتَفَادَ الْبَاحِثُ مِنْ قِرَاءَةِ الْمَصَادِرِ بِتَأَمُّلٍ.\n٤. هُوَ قَارِئٌ مَاهِرٌ وَيَمْتَلِكُ جُرْأَةً فِي طَرْحِ الْأَسْئِلَةِ.\n٥. اِعْتَمَدَ الْمُؤَلِّفُ عَلَى مَبْدَأِ الدِّقَّةِ فِي إِثْبَاتِ الْهَمَزَاتِ.\n٦. تُؤَدِّي الْبِيئَةُ الْأَكَادِيمِيَّةُ دَوْرًا مُهِمًّا فِي تَنْمِيَةِ الْإِبْدَاعِ.\n٧. يَسْعَى الطَّالِبُ إِلَى اِكْتِسَابِ مَهَارَةِ الْإِمْلَاءِ الصَّحِيحِ.",
            "المستوى ٣: نصوص أكاديمية (٣ فقرات)": "النص ١:\nتُعَدُّ قَوَاعِدُ الْإِمْلَاءِ مِنْ أَهَمِّ الْأُسُسِ الَّتِي يَعْتَمِدُ عَلَيْهَا الْبَاحِثُ فِي كِتَابَتِهِ الْأَكَادِيمِيَّةِ. فَكُلَّمَا اِسْتَوْعَبَ الطَّالِبُ مَوَاضِعَ هَمْزَةِ الْوَصْلِ وَالْقَطْعِ، اِرْتَفَعَتْ جَوْدَةُ نَصِّهِ وَقَلَّتْ أَخْطَاؤُهُ الْكِتَابِيَّةُ.\n\nالنص ٢:\nيَنبَغِي لِكُلِّ قَارِئٍ وَكَاتِبٍ أَنْ يَتَأَمَّلَ فِي حَرَكَةِ الْهَمْزَةِ الْمُتَوَسِّطَةِ وَحَرَكَةِ الْحَرْفِ الَّذِي يَسْبِقُهَا، لِأَنَّ ذَلِكَ يُؤَدِّي إِلَى ضَبْطِ الْكَلِمَاتِ ضَبْطًا صَحِيحًا يَبْعُدُ عَنِ اللَّبْسِ.\n\nالنص ٣:\nإِنَّ إِتْقَانَ الْهَمْزَةِ الْمُتَطَرِّفَةِ مَسْؤُولِيَّةٌ كُلِّيَّةٌ تَتَطَلَّبُ مِرَانًا مُسْتَمِرًّا. وَقَدْ أَثْبَتَتِ الدِّرَاسَاتُ أَنَّ التَّدْرِيبَ الْيَوْمِيَّ يَمْنَحُ الطُّلَّابَ كَفَاءَةً عَالِيَةً فِي الْكِتَابَةِ الْعِلْمِيَّةِ."
        }
    }
}

# Membaca parameter URL (?bab=1&latihan=mandzur)
query_params = st.query_params
bab = query_params.get("bab", "1")
latihan = query_params.get("latihan", "mandzur")

data = DATA_LATIHAN.get((bab, latihan), DATA_LATIHAN[("1", "mandzur")])

# Header
st.markdown(f"""
    <div class="header-ribbon">
        <h2 style="margin:0; font-size:26px;">خَرِيطَةُ الْإِمْلَاءِ</h2>
        <p style="margin:4px 0 0 0; font-size:16px;">{data['judul']}</p>
    </div>
""", unsafe_allow_html=True)

# Instruksi
st.markdown(f"""
    <div class="instruction-card">
        <strong>التعليمات:</strong> {data['instruksi']}
    </div>
""", unsafe_allow_html=True)

# Pilihan Level
pilihan_level = st.selectbox(
    "اختر المستوى (Pilih Level):",
    list(data["level"].keys())
)

kunci_jawaban = data["level"][pilihan_level]

# Input Jawaban Mahasiswa
jawaban_siswa = st.text_area(
    "اكتب إجابتك هنا (Tulis jawabanmu di sini):",
    height=200,
    placeholder="اكتب النص العربي هنا..."
)

# Tombol Koreksi
if st.button("✨ تصحيح الإجابة (Koreksi Sekarang)", use_container_width=True, type="primary"):
    if not jawaban_siswa.strip():
        st.warning("الرجاء كتابة الإجابة أولاً قبل الضغط على زر التصحيح. (Silakan tulis jawaban terlebih dahulu.)")
    else:
        with st.spinner("جاري التصحيح... (Sedang mengoreksi dengan AI...)"):
            prompt = f"""
            Kamu adalah dosen ahli Imla' bahasa Arab yang ramah dan teliti.
            Tugasmu adalah mengoreksi jawaban mahasiswa untuk latihan: {data['judul']} - {pilihan_level}.
            
            Kunci jawaban yang benar:
            {kunci_jawaban}
            
            Jawaban mahasiswa:
            {jawaban_siswa}
            
            Aturan koreksi:
            1. Fokus utama koreksi adalah ketepatan penulisan **Hamzah** (Hamzah Washal, Hamzah Qatha', Hamzah Mutawassithah, dan Hamzah Mutariffah), serta huruf/kata yang kurang atau salah.
            2. Abaikan perbedaan harakat jika mahasiswa menulis tanpa harakat (yang penting huruf dan bentuk hamzahnya benar).
            3. Berikan penilaian dalam bahasa Indonesia yang ramah, jelas, dan memotivasi, dengan format:
               - **Skor:** (0 - 100)
               - **Daftar Kesalahan:** (tunjukkan kata yang salah → bentuk yang benar, dan jelaskan singkat alasannya berdasarkan kaidah hamzah). Jika benar semua, berikan pujian!
               - **Catatan / Motivasi Singkat**
            """
            try:
                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt
                )
                st.success("✅ تم التصحيح! (Selesai dikoreksi!)")
                st.markdown(response.text)
            except Exception as e:
                st.error(f"Terjadi kendala saat menghubungi AI: {e}")

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#888; font-size:13px;'>"
    "خَرِيطَةُ الْإِمْلَاءِ • تعليم اللغة العربية • جامعة سونان كاليجاكا الإسلامية الحكومية يوكياكرتا ٢٠٢٦"
    "</div>",
    unsafe_allow_html=True
)
