import html
import hmac
import json
import re

import pandas as pd
import requests
import streamlit as st
from google import genai
from google.genai import types

# Konfigurasi halaman
st.set_page_config(
    page_title="خَرِيطَةُ الْإِمْلَاءِ — Koreksi Otomatis",
    page_icon="✍️",
    layout="centered",
)

# CSS untuk tampilan RTL (kanan ke kiri) dan nuansa warna buku
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;600;700&display=swap');

    .main {
        background-color: #ffffff;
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
    .stat-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
        gap: 10px;
        margin: 14px 0;
    }
    .stat-card {
        background-color: #f7faf9;
        border: 1px solid #d7ece8;
        border-radius: 10px;
        padding: 12px 10px;
        text-align: center;
        font-family: 'Cairo', sans-serif;
    }
    .stat-card.ok {
        background-color: #edf9f5;
        border-color: #2bb5a0;
    }
    .stat-card.err {
        background-color: #fff2f0;
        border-color: #e06c65;
    }
    .stat-label {
        font-size: 12px;
        color: #556663;
        margin-bottom: 4px;
    }
    .stat-value {
        font-size: 22px;
        font-weight: 700;
        color: #1f3b37;
    }
    .stat-card.ok .stat-value {
        color: #1e8f7d;
    }
    .stat-card.err .stat-value {
        color: #c94a43;
    }
    .progress-wrap {
        width: 100%;
        height: 22px;
        border-radius: 999px;
        overflow: hidden;
        display: flex;
        background-color: #ececec;
        margin: 10px 0 18px 0;
        box-shadow: inset 0 1px 3px rgba(0,0,0,0.08);
    }
    .progress-ok {
        background: linear-gradient(90deg, #2bb5a0, #48c9b0);
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 11px;
        font-weight: 700;
    }
    .progress-err {
        background: linear-gradient(90deg, #e5736c, #ef8b84);
        height: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-size: 11px;
        font-weight: 700;
    }
    .item-card {
        border-radius: 10px;
        padding: 12px 15px;
        margin-bottom: 10px;
        border: 1px solid #e0e0e0;
        font-family: 'Cairo', sans-serif;
    }
    .item-card.ok {
        background-color: #f2fbf8;
        border-left: 5px solid #2bb5a0;
    }
    .item-card.err {
        background-color: #fff5f4;
        border-left: 5px solid #e06c65;
    }
    .arabic-line {
        direction: rtl;
        text-align: right;
        font-family: 'Amiri', 'Cairo', serif;
        font-size: 21px;
        line-height: 1.8;
        color: #1f2d2a;
        margin: 4px 0;
    }
    .note-line {
        direction: ltr;
        text-align: left;
        font-size: 13.5px;
        color: #3a4a47;
        margin-top: 6px;
    }
    textarea {
        direction: rtl !important;
        text-align: right !important;
        font-family: 'Amiri', 'Cairo', sans-serif !important;
        font-size: 20px !important;
        line-height: 1.8 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Data latihan (setiap item disimpan sebagai elemen list agar aman & terhitung pasti)
DATA_LATIHAN = {
    ("1", "mandzur"): {
        "judul": "٢. الإملاء المنظور — الباب الأول (الهمزة)",
        "instruksi": (
            "اختر المستوى، ثم اكتب الكلمات أو الجمل التي حفظتها بدون النظر "
            "إلى الكتاب، واضغط على زر التصحيح."
        ),
        "level": {
            "المستوى ١: كلمات مفردة (١٥ كلمة)": {
                "satuan": "kata",
                "mode_penilaian": "per kata (15 kata)",
                "items": [
                    "اِجْتِمَاعٌ",
                    "اِكْتِسَابٌ",
                    "إِبْدَاعٌ",
                    "أَثَرٌ",
                    "تَأَمَّلَ",
                    "مَسْؤُولٌ",
                    "رَئِيسٌ",
                    "بِئْرٌ",
                    "مَلْجَأٌ",
                    "دِفْءٌ",
                    "اِسْتِنْتَاجٌ",
                    "إِعْدَادٌ",
                    "مُؤْتَمَرٌ",
                    "هَيْئَةٌ",
                    "ضَوْءٌ",
                ],
            },
            "المستوى ٢: جمل قصيرة (٧ جمل)": {
                "satuan": "nomor kalimat",
                "mode_penilaian": "per nomor kalimat (7 kalimat)",
                "items": [
                    "اِجْتَمَعَ الطُّلَّابُ فِي الْقَاعَةِ لِإِعْدَادِ الْبَحْثِ الْعِلْمِيِّ.",
                    "يَأْخُذُ الْمَسْؤُولُ رَأْيَ الْهَيْئَةِ قَبْلَ إِصْدَارِ الْقَرَارِ.",
                    "اِسْتَفَادَ الْبَاحِثُ مِنْ قِرَاءَةِ الْمَصَادِرِ بِتَأَمُّلٍ.",
                    "هُوَ قَارِئٌ مَاهِرٌ وَيَمْتَلِكُ جُرْأَةً فِي طَرْحِ الْأَسْئِلَةِ.",
                    "اِعْتَمَدَ الْمُؤَلِّفُ عَلَى مَبْدَأِ الدِّقَّةِ فِي إِثْبَاتِ الْهَمَزَاتِ.",
                    "تُؤَدِّي الْبِيئَةُ الْأَكَادِيمِيَّةُ دَوْرًا مُهِمًّا فِي تَنْمِيَةِ الْإِبْدَاعِ.",
                    "يَسْعَى الطَّالِبُ إِلَى اِكْتِسَابِ مَهَارَةِ الْإِمْلَاءِ الصَّحِيحِ.",
                ],
            },
            "المستوى ٣: نصوص أكاديمية (٣ فقرات)": {
                "satuan": "nomor teks",
                "mode_penilaian": "per nomor teks/paragraf (3 teks)",
                "items": [
                    "تُعَدُّ قَوَاعِدُ الْإِمْلَاءِ مِنْ أَهَمِّ الْأُسُسِ الَّتِي يَعْتَمِدُ عَلَيْهَا الْبَاحِثُ فِي كِتَابَتِهِ الْأَكَادِيمِيَّةِ. فَكُلَّمَا اِسْتَوْعَبَ الطَّالِبُ مَوَاضِعَ هَمْزَةِ الْوَصْلِ وَالْقَطْعِ، اِرْتَفَعَتْ جَوْدَةُ نَصِّهِ وَقَلَّتْ أَخْطَاؤُهُ الْكِتَابِيَّةُ.",
                    "يَنبَغِي لِكُلِّ قَارِئٍ وَكَاتِبٍ أَنْ يَتَأَمَّلَ فِي حَرَكَةِ الْهَمْزَةِ الْمُتَوَسِّطَةِ وَحَرَكَةِ الْحَرْفِ الَّذِي يَسْبِقُهَا، لِأَنَّ ذَلِكَ يُؤَدِّي إِلَى ضَبْطِ الْكَلِمَاتِ ضَبْطًا صَحِيحًا يَبْعُدُ عَنِ اللَّبْسِ.",
                    "إِنَّ إِتْقَانَ الْهَمْزَةِ الْمُتَطَرِّفَةِ مَسْؤُولِيَّةٌ كُلِّيَّةٌ تَتَطَلَّبُ مِرَانًا مُسْتَمِرًّا. وَقَدْ أَثْبَتَتِ الدِّرَاسَاتُ أَنَّ التَّدْرِيبَ الْيَوْمِيَّ يَمْنَحُ الطُّلَّابَ كَفَاءَةً عَالِيَةً فِي الْكِتَابَةِ الْعِلْمِيَّةِ.",
                ],
            },
        },
    }
}


def get_secret(key: str) -> str:
    try:
        return str(st.secrets.get(key, "")).strip()
    except Exception:
        return ""


def is_placeholder(value: str) -> bool:
    if not value:
        return True
    upper = value.upper()
    return "GANTI" in upper or "YOUR_" in upper or "CONTOH" in upper


def fmt_pct(val: float) -> str:
    return f"{int(val)}%" if float(val).is_integer() else f"{val:.1f}%"


def bersihkan_json(teks: str) -> str:
    cleaned = (teks or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def koreksi_dengan_ai(client, judul: str, nama_level: str, mode_penilaian: str, items: list, jawaban_siswa: str):
    total_item = len(items)
    daftar_kunci = "\n".join([f"{i + 1}. {item}" for i, item in enumerate(items)])

    prompt = f"""
Kamu adalah dosen ahli Imla' bahasa Arab yang teliti, adil, dan ramah.
Nilai jawaban mahasiswa untuk latihan: {judul} - {nama_level}.
Mode penilaian: {mode_penilaian} (total wajib dinilai: tepat {total_item} item, nomor 1 sampai {total_item}).

Kunci jawaban lengkap:
{daftar_kunci}

Jawaban mahasiswa:
\"\"\"
{jawaban_siswa}
\"\"\"

Aturan penilaian ketat:
1. Kamu WAJIB mengeluarkan tepat {total_item} elemen pada array "hasil", berurutan dari no 1 sampai no {total_item}.
2. Untuk Level 1 (kata): cocokkan setiap kata pada kunci (mahasiswa boleh memisah kata dengan spasi, koma, tanda hubung, atau baris baru; urutan boleh berbeda). Jika kata yang sesuai ada dan bentuk hamzah serta hurufnya benar (abaikan ada/tidaknya harakat), status = "benar". Jika salah huruf, salah bentuk hamzah, atau tidak ditulis, status = "salah".
3. Untuk Level 2 (kalimat) dan Level 3 (teks/paragraf): nilai PER NOMOR. Satu nomor hanya berstatus "benar" jika penulisan hamzah (Washal, Qatha', Mutawassithah, Mutariffah) dan seluruh kata/huruf penting pada nomor tersebut benar (abaikan perbedaan harakat dan tanda baca minor). Jika ada satu saja kesalahan hamzah/huruf/kata yang hilang, atau nomor tersebut tidak dijawab oleh mahasiswa, status = "salah". Jika mahasiswa tidak menulis angka nomor, cocokkan sesuai urutan tampilnya.
4. Untuk setiap item yang status = "salah", jelaskan secara singkat dalam bahasa Indonesia letak kesalahannya (tunjukkan kata salah -> kata benar dan alasan kaidah hamzahnya), atau tulis "Item tidak dijawab oleh mahasiswa." jika kosong.
5. Untuk item yang status = "benar", isi "catatan" dengan "" atau pujian singkat.

Kembalikan HANYA JSON valid dengan struktur persis seperti berikut:
{{
  "hasil": [
    {{
      "no": 1,
      "jawaban": "teks jawaban mahasiswa untuk item ini, atau (Tidak dijawab)",
      "status": "benar",
      "catatan": ""
    }}
  ],
  "motivasi": "1-2 kalimat motivasi dalam bahasa Indonesia yang ramah dan membangun."
}}
"""
    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        raw_text = bersihkan_json(response.text)
        data = json.loads(raw_text)
        return data, None
    except json.JSONDecodeError:
        return None, "Format balasan AI tidak terbaca. Silakan tekan tombol Koreksi sekali lagi."
    except Exception as e:
        err_str = str(e)
        if "API_KEY_INVALID" in err_str or "API key not valid" in err_str:
            return None, (
                "API Key Gemini tidak valid. Pastikan pemilik aplikasi sudah mengganti "
                "`GEMINI_API_KEY` di Streamlit Cloud (Settings → Secrets) dengan key asli "
                "dari Google AI Studio ([aistudio.google.com/apikey](https://aistudio.google.com/apikey))."
            )
        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
            return None, "Kuota AI sedang penuh sesaat. Tunggu beberapa saat lalu coba lagi."
        return None, f"Terjadi kendala saat menghubungi AI: {err_str}"


def hitung_statistik(items: list, data_ai: dict):
    total_item = len(items)
    peta = {}
    for entry in data_ai.get("hasil", []):
        try:
            nomor = int(entry.get("no"))
            if 1 <= nomor <= total_item:
                peta[nomor] = entry
        except (TypeError, ValueError):
            continue

    rincian = []
    for idx in range(1, total_item + 1):
        kunci_asli = items[idx - 1]
        ent = peta.get(idx)
        if ent is None:
            rincian.append(
                {
                    "no": idx,
                    "kunci": kunci_asli,
                    "jawaban": "(Tidak dijawab)",
                    "status": "salah",
                    "catatan": "Item tidak dijawab oleh mahasiswa.",
                }
            )
        else:
            status_raw = str(ent.get("status", "salah")).strip().lower()
            status = "benar" if status_raw == "benar" else "salah"
            jawaban = str(ent.get("jawaban", "")).strip() or "(Tidak dijawab)"
            catatan = str(ent.get("catatan", "")).strip()
            if status == "salah" and not catatan:
                catatan = "Periksa kembali penulisan huruf dan kaidah hamzah pada item ini."
            rincian.append(
                {
                    "no": idx,
                    "kunci": kunci_asli,
                    "jawaban": jawaban,
                    "status": status,
                    "catatan": catatan,
                }
            )

    jumlah_benar = sum(1 for r in rincian if r["status"] == "benar")
    jumlah_salah = total_item - jumlah_benar
    persen_benar = round((jumlah_benar / total_item) * 100, 1) if total_item else 0.0
    persen_salah = round(100.0 - persen_benar, 1) if total_item else 0.0
    motivasi = str(data_ai.get("motivasi", "")).strip()

    return {
        "rincian": rincian,
        "total": total_item,
        "benar": jumlah_benar,
        "salah": jumlah_salah,
        "persen_benar": persen_benar,
        "persen_salah": persen_salah,
        "motivasi": motivasi,
    }


def simpan_ke_gsheet(url: str, token: str, payload: dict):
    if is_placeholder(url):
        return False, "GSHEET_WEBAPP_URL belum diatur di Streamlit Secrets."
    if is_placeholder(token):
        return False, "ADMIN_PASSWORD belum diatur di Streamlit Secrets."
    body = dict(payload)
    body["token"] = token
    try:
        resp = requests.post(url, json=body, timeout=20, allow_redirects=True)
        if resp.status_code != 200:
            return False, f"Google Sheets mengembalikan status HTTP {resp.status_code}."
        hasil = resp.json()
        if hasil.get("status") == "ok":
            return True, None
        return False, hasil.get("message", "Gagal menyimpan ke Google Sheets.")
    except ValueError:
        return False, "Respons Apps Script bukan JSON. Pastikan akses Web App disetel ke 'Anyone'."
    except Exception as e:
        return False, f"Gagal menghubungi Google Sheets: {e}"


def ambil_dari_gsheet(url: str, token: str):
    if is_placeholder(url):
        return None, "GSHEET_WEBAPP_URL belum diatur di Streamlit Secrets."
    try:
        resp = requests.get(
            url,
            params={"token": token},
            timeout=20,
            allow_redirects=True,
        )
        if resp.status_code != 200:
            return None, f"Google Sheets mengembalikan status HTTP {resp.status_code}."
        hasil = resp.json()
        if hasil.get("status") == "ok":
            return hasil.get("data", []), None
        return None, hasil.get("message", "Gagal membaca data dari Google Sheets.")
    except ValueError:
        return None, "Respons Apps Script bukan JSON. Pastikan akses Web App disetel ke 'Anyone'."
    except Exception as e:
        return None, f"Gagal menghubungi Google Sheets: {e}"


def tampilkan_footer():
    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color:#888; font-size:13px;'>"
        "خَرِيطَةُ الْإِمْلَاءِ • تعليم اللغة العربية • جامعة سونان كاليجاكا الإسلامية الحكومية يوكياكرتا ٢٠٢٦"
        "</div>",
        unsafe_allow_html=True,
    )


def halaman_admin():
    st.markdown(
        """
        <div class="header-ribbon">
            <h2 style="margin:0; font-size:24px;">لوحة المتابعة — Dashboard Admin</h2>
            <p style="margin:4px 0 0 0; font-size:14px;">خَرِيطَةُ الْإِمْلَاءِ • Rekap Jawaban &amp; Statistik Mahasiswa</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    admin_password = get_secret("ADMIN_PASSWORD")
    gsheet_url = get_secret("GSHEET_WEBAPP_URL")

    if is_placeholder(admin_password):
        st.error("⚠️ `ADMIN_PASSWORD` belum diatur di Streamlit Secrets (Settings → Secrets).")
        tampilkan_footer()
        return

    if not st.session_state.get("admin_logged_in", False):
        pw_input = st.text_input("Masukkan Password Admin:", type="password")
        if st.button("Masuk", type="primary"):
            if hmac.compare_digest(pw_input.strip(), admin_password):
                st.session_state["admin_logged_in"] = True
                st.rerun()
            else:
                st.error("Password salah. Silakan coba lagi.")
        tampilkan_footer()
        return

    col_a, col_b = st.columns([1, 1])
    with col_a:
        if st.button("🔄 Muat Ulang Data", use_container_width=True):
            st.session_state.pop("admin_rows", None)
    with col_b:
        if st.button("🚪 Keluar", use_container_width=True):
            st.session_state["admin_logged_in"] = False
            st.session_state.pop("admin_rows", None)
            st.rerun()

    if "admin_rows" not in st.session_state:
        with st.spinner("Mengambil data dari Google Sheets..."):
            rows, err = ambil_dari_gsheet(gsheet_url, admin_password)
        if err:
            st.error(f"⚠️ {err}")
            tampilkan_footer()
            return
        st.session_state["admin_rows"] = rows

    rows = st.session_state.get("admin_rows", [])
    if not rows:
        st.info("Belum ada jawaban mahasiswa yang masuk ke Google Sheets.")
        tampilkan_footer()
        return

    df = pd.DataFrame(rows)

    opsi_level = ["Semua Level"] + sorted(df["Level"].dropna().unique().tolist())
    filter_level = st.selectbox("Filter berdasarkan Level:", opsi_level)

    df_view = df.copy()
    if filter_level != "Semua Level":
        df_view = df_view[df_view["Level"] == filter_level]

    total_sub = len(df_view)
    rata_benar = round(df_view["Persen Benar"].mean(), 1) if total_sub else 0.0
    rata_salah = round(df_view["Persen Salah"].mean(), 1) if total_sub else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Jawaban Masuk", f"{total_sub}")
    m2.metric("Rata-rata % Benar", fmt_pct(rata_benar))
    m3.metric("Rata-rata % Salah", fmt_pct(rata_salah))

    st.markdown("### Tabel Rekap Jawaban")
    kolom_tampil = [
        "Waktu",
        "Level",
        "Benar",
        "Salah",
        "Total",
        "Persen Benar",
        "Persen Salah",
        "Jawaban Mahasiswa",
    ]
    st.dataframe(
        df_view[kolom_tampil].iloc[::-1].reset_index(drop=True),
        use_container_width=True,
    )

    csv_bytes = df_view.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Unduh Rekap (CSV untuk Excel)",
        data=csv_bytes,
        file_name="rekap_kharitah_imla.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.markdown("### Detail Jawaban Terbaru (Maks. 30 Data Terakhir)")
    df_recent = df_view.iloc[::-1].head(30)
    for _, row in df_recent.iterrows():
        judul_exp = (
            f"{row['Waktu']} | {row['Level']} — "
            f"Benar: {int(row['Benar'])}/{int(row['Total'])} ({fmt_pct(row['Persen Benar'])}) | "
            f"Salah: {int(row['Salah'])} ({fmt_pct(row['Persen Salah'])})"
        )
        with st.expander(judul_exp):
            jawaban_aman = html.escape(str(row["Jawaban Mahasiswa"])).replace("\n", "<br>")
            st.markdown(f"<div class='arabic-line'>{jawaban_aman}</div>", unsafe_allow_html=True)
            if str(row.get("Ringkasan Evaluasi", "")).strip():
                st.caption(f"Ringkasan: {row['Ringkasan Evaluasi']}")

    tampilkan_footer()


def halaman_latihan():
    query_params = st.query_params
    bab = query_params.get("bab", "1")
    latihan = query_params.get("latihan", "mandzur")

    data = DATA_LATIHAN.get((bab, latihan), DATA_LATIHAN[("1", "mandzur")])

    st.markdown(
        f"""
        <div class="header-ribbon">
            <h2 style="margin:0; font-size:26px;">خَرِيطَةُ الْإِمْلَاءِ</h2>
            <p style="margin:4px 0 0 0; font-size:16px;">{data['judul']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="instruction-card">
            <strong>التعليمات:</strong> {data['instruksi']}
        </div>
        """,
        unsafe_allow_html=True,
    )

    pilihan_level = st.selectbox(
        "اختر المستوى (Pilih Level):",
        list(data["level"].keys()),
    )

    info_level = data["level"][pilihan_level]
    items = info_level["items"]
    mode_penilaian = info_level["mode_penilaian"]

    st.caption(
        f"Penilaian: **{mode_penilaian}**. Item yang tidak ditulis akan dihitung **salah**."
    )

    placeholder_teks = (
        "اكتب الكلمات هنا (مفصولة بمسافة أو فاصلة أو سطر جديد)..."
        if len(items) == 15
        else "اكتب الإجابة مرقمة (١. ... ٢. ...) هنا..."
    )

    jawaban_siswa = st.text_area(
        "اكتب إجابتك هنا (Tulis jawabanmu di sini):",
        height=210,
        placeholder=placeholder_teks,
    )

    if st.button(
        "✨ تصحيح الإجابة (Koreksi Sekarang)",
        use_container_width=True,
        type="primary",
    ):
        if not jawaban_siswa.strip():
            st.warning(
                "الرجاء كتابة الإجابة أولاً قبل الضغط على زر التصحيح. "
                "(Silakan tulis jawaban terlebih dahulu.)"
            )
        else:
            api_key = get_secret("GEMINI_API_KEY")
            if is_placeholder(api_key):
                st.error(
                    "⚠️ `GEMINI_API_KEY` belum diisi dengan API key asli di Streamlit Cloud "
                    "(Settings → Secrets). Silakan ambil API key di [aistudio.google.com/apikey](https://aistudio.google.com/apikey)."
                )
                tampilkan_footer()
                return

            client = genai.Client(api_key=api_key)
            with st.spinner("جاري التصحيح... (Sedang mengoreksi dengan AI...)"):
                data_ai, err_ai = koreksi_dengan_ai(
                    client=client,
                    judul=data["judul"],
                    nama_level=pilihan_level,
                    mode_penilaian=mode_penilaian,
                    items=items,
                    jawaban_siswa=jawaban_siswa,
                )

            if err_ai:
                st.error(f"⚠️ {err_ai}")
            else:
                hasil = hitung_statistik(items, data_ai)

                st.success("✅ تم التصحيح! (Selesai dikoreksi!)")

                pb = hasil["persen_benar"]
                ps = hasil["persen_salah"]
                label_pb = fmt_pct(pb) if pb >= 14 else ""
                label_ps = fmt_pct(ps) if ps >= 14 else ""

                st.markdown(
                    f"""
                    <div class="stat-grid">
                        <div class="stat-card">
                            <div class="stat-label">Total Dinilai</div>
                            <div class="stat-value">{hasil['total']}</div>
                        </div>
                        <div class="stat-card ok">
                            <div class="stat-label">Benar</div>
                            <div class="stat-value">{hasil['benar']}</div>
                        </div>
                        <div class="stat-card err">
                            <div class="stat-label">Salah</div>
                            <div class="stat-value">{hasil['salah']}</div>
                        </div>
                        <div class="stat-card ok">
                            <div class="stat-label">% Kebenaran</div>
                            <div class="stat-value">{fmt_pct(pb)}</div>
                        </div>
                        <div class="stat-card err">
                            <div class="stat-label">% Kesalahan</div>
                            <div class="stat-value">{fmt_pct(ps)}</div>
                        </div>
                    </div>
                    <div class="progress-wrap">
                        <div class="progress-ok" style="width:{pb}%;">{label_pb}</div>
                        <div class="progress-err" style="width:{ps}%;">{label_ps}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("### Rincian Koreksi")
                daftar_nomor_salah = []
                for item in hasil["rincian"]:
                    cls = "ok" if item["status"] == "benar" else "err"
                    ikon = "✅ Benar" if item["status"] == "benar" else "❌ Salah"
                    if item["status"] == "salah":
                        daftar_nomor_salah.append(str(item["no"]))

                    kunci_aman = html.escape(item["kunci"])
                    jawab_aman = html.escape(item["jawaban"])
                    catatan_aman = html.escape(item["catatan"])
                    blok_catatan = (
                        f"<div class='note-line'><strong>Catatan:</strong> {catatan_aman}</div>"
                        if catatan_aman
                        else ""
                    )

                    st.markdown(
                        f"""
                        <div class="item-card {cls}">
                            <div class="note-line" style="margin-top:0; font-weight:700;">
                                Nomor {item['no']} — {ikon}
                            </div>
                            <div class="note-line" style="margin-bottom:0; color:#667;">Kunci jawaban:</div>
                            <div class="arabic-line">{kunci_aman}</div>
                            <div class="note-line" style="margin-bottom:0; color:#667;">Jawabanmu:</div>
                            <div class="arabic-line">{jawab_aman}</div>
                            {blok_catatan}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                if hasil["motivasi"]:
                    st.info(f"💬 {hasil['motivasi']}")

                ringkasan = (
                    "Benar semua."
                    if not daftar_nomor_salah
                    else f"Nomor salah: {', '.join(daftar_nomor_salah)}"
                )
                gsheet_url = get_secret("GSHEET_WEBAPP_URL")
                admin_password = get_secret("ADMIN_PASSWORD")
                if gsheet_url and not is_placeholder(gsheet_url):
                    tersimpan, err_save = simpan_ke_gsheet(
                        gsheet_url,
                        admin_password,
                        {
                            "bab": bab,
                            "latihan": latihan,
                            "level": pilihan_level,
                            "jawaban": jawaban_siswa.strip(),
                            "benar": hasil["benar"],
                            "salah": hasil["salah"],
                            "total": hasil["total"],
                            "persen_benar": hasil["persen_benar"],
                            "persen_salah": hasil["persen_salah"],
                            "ringkasan": ringkasan,
                        },
                    )
                    if tersimpan:
                        st.caption("🗂️ Hasil pengerjaanmu sudah tercatat.")
                    else:
                        st.caption(f"⚠️ Hasil belum tersimpan ke rekap admin: {err_save}")

    tampilkan_footer()


# Router: ?mode=admin membuka dashboard admin, selain itu langsung ke halaman latihan
if str(st.query_params.get("mode", "")).strip().lower() == "admin":
    halaman_admin()
else:
    halaman_latihan()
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
