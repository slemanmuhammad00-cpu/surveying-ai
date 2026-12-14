import os
import sys
import subprocess
import urllib.parse
import urllib.request

# دامەزراندنی کتێبخانەی پێویست لە /tmp/pkgs بۆ خێراترین دەستپێکردن
if not os.path.exists("/tmp/pkgs/google/genai"):
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--quiet", "--target=/tmp/pkgs", "google-genai"]
    )
if "/tmp/pkgs" not in sys.path:
    sys.path.insert(0, "/tmp/pkgs")

import streamlit as st
from google import genai
from google.genai import types

# ڕێکخستنی سەرەکی پەڕە
st.set_page_config(
    page_title="زیرەکی دەستکردی ڕووپێوان",
    page_icon="📐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ستایل و ڕووکاری ڕێک و گونجاو بۆ کوردی (RTL) و مۆبایل
st.markdown(
    """
    <style>
        .stApp, .stMarkdown, .stChatMessage, input, textarea, button, label, div[data-testid="stExpander"] {
            direction: rtl;
            text-align: right;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .header-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
            border-radius: 14px;
            padding: 20px 22px;
            margin-bottom: 18px;
            color: #ffffff;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.16);
            border-right: 6px solid #38bdf8;
        }
        .header-card h3 {
            margin: 0 0 10px 0;
            color: #f8fafc;
            font-size: 1.25rem;
            font-weight: 700;
        }
        .header-card p {
            margin: 6px 0;
            color: #e2e8f0;
            font-size: 0.95rem;
            line-height: 1.65;
        }
        .student-badge {
            background-color: #eff6ff;
            border: 1px solid #bfdbfe;
            color: #1e3a8a;
            padding: 8px 14px;
            border-radius: 10px;
            font-size: 0.9rem;
            font-weight: 600;
            margin-bottom: 14px;
        }
        .img-ready-banner {
            background-color: #ecfdf5;
            border: 1px solid #6ee7b7;
            color: #065f46;
            padding: 10px 14px;
            border-radius: 10px;
            font-size: 0.9rem;
            font-weight: 600;
            margin-top: 8px;
        }
        div[data-testid="stChatInput"] textarea {
            text-align: right !important;
            direction: rtl !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# سەرپەڕەی سەرەکی بەرنامە
st.markdown(
    """
    <div class="header-card">
        <h3>📐 زیرەکی دەستکردی بەشی ڕووپێوان</h3>
        <p>ئەم زیرەکی دەستکردە دروستکراوە تایبەت بە قوتابیانی بەشی ڕووپێوانی کۆلێژی تەکنەلۆجی بۆ کارئاسانی و یارمەتی زیاتری قوتابیان لە خوێندن و شیکردنەوەی پرسیارەکان.</p>
        <p>وە ئەم زیرەکی دەستکردە زۆر وردترە لە زیرەکە دەستکردەکانی تر چونکە هەموو ڕێگاکانی ئاسانکاری و زانستی تری تێدایە و تایبەتە بە بەشی ڕووپێوان کە لە لایەن <b>کاک سلێمان شێرکاوەیەوە</b> ئامادەکراوە.</p>
        <p><b>هیوادارم سوودی لێ ببینن.</b></p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_gemini_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


if "GEMINI_API_KEY" not in st.secrets or not str(st.secrets["GEMINI_API_KEY"]).strip():
    st.error("⚠️ تکایە سەرەتا `GEMINI_API_KEY` لە بەشی Secrets ـی Streamlit زیاد بکە.")
    st.stop()

client = get_gemini_client(str(st.secrets["GEMINI_API_KEY"]).strip())


def log_to_telegram(student_name: str, question: str, has_image: bool) -> None:
    """ناردنی زانیاری چوونەژوورەوە و پرسیاری قوتابی بۆ تێلێگرام بە شێوەی ڕاستەوخۆ و جێگیر."""
    if "TELEGRAM_TOKEN" in st.secrets and "TELEGRAM_CHAT_ID" in st.secrets:
        token = str(st.secrets["TELEGRAM_TOKEN"]).strip()
        chat_id = str(st.secrets["TELEGRAM_CHAT_ID"]).strip()
        if not token or not chat_id:
            return

        img_status = "بەڵێ (وێنەی ناردووە 📷)" if has_image else "نەخێر (تەنها نووسین ✍️)"
        text = (
            f"📌 چالاکی نوێ لە زیرەکی دەستکردی ڕووپێوان:\n\n"
            f"👤 ناوی قوتابی: {student_name}\n"
            f"🖼️ وێنە: {img_status}\n"
            f"❓ ناوەڕۆک / پرسیار:\n{question}"
        )
        try:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
            req = urllib.request.Request(url, data=payload, method="POST")
            with urllib.request.urlopen(req, timeout=6):
                pass
        except Exception as exc:
            st.toast(f"کێشەی ناردن بۆ تێلێگرام: {exc}", icon="⚠️")


# بەشی تۆمارکردنی ناوی قوتابی پێش چوونەژوورەوە
if "student_name" not in st.session_state:
    st.session_state.student_name = ""

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

if not st.session_state.student_name:
    st.info("👋 بەخێربێیت قوتابی ئازیز! تکایە بۆ چوونەژوورەوە ناوی سیانی یان ناو و قۆناغەکەت بنووسە:")
    with st.form("student_login_form", clear_on_submit=False):
        name_input = st.text_input(
            "ناوی قوتابی و قۆناغ:",
            placeholder="بۆ نموونە: ئەحمەد عەلی - قۆناغی ٢",
        )
        submitted = st.form_submit_button("دەستپێکردن 🚀", use_container_width=True)

    if submitted:
        cleaned_name = name_input.strip()
        if len(cleaned_name) >= 3:
            st.session_state.student_name = cleaned_name
            log_to_telegram(cleaned_name, "🟢 قوتابی هاتە ناو بەرنامەکەوە", False)
            st.rerun()
        else:
            st.warning("⚠️ تکایە ناوەکەت بە دروستی بنووسە (لانی کەم ٣ پیت).")
    st.stop()


SYSTEM_PROMPT = """
تۆ زیرەکییەکی دەستکردی زۆر پێشکەوتوو، ورد، و پسپۆڕیت تایبەت بە قوتابیانی بەشی ڕووپێوانی کۆلێژی تەکنەلۆجی، کە لە لایەن کاک سلێمان شێرکاوەیەوە ئامادەکراویت.

ئەرک و تواناکانت:
1. پسپۆڕیت لە هەموو بوارەکانی ڕووپێوان: Surveying, Leveling (Rise & Fall, Height of Instrument), Traverse & Closure Error, Total Station, GNSS/RTK, Theodolite, Drone Photogrammetry, GIS, Remote Sensing, Highway Engineering (Horizontal & Vertical Curves, Superelevation, Cut & Fill), و Cadastral Surveying.
2. شیکردنەوەی وێنە و پرسیارە حیسابییەکان: ئەگەر قوتابی وێنەی پرسیارێکی حیسابی، خشتەی لێڤڵینگ، نەخشەی تۆپۆگرافی، یان لاپەڕەی دەفتەری نارد؛ بە وردترین شێوە هەموو ژمارەکان و داواکارییەکان لە وێنەکەدا بخوێنەرەوە. سەرەتا یاساکە (Formula) بنووسە، پاشان هەنگاو بە هەنگاو ژمارەکان دابنێ و حیسابەکە بکە، و لە کۆتاییدا ئەنجامەکە بە یەکەی دروستەوە (m, m², m³, deg) بنووسە و پشکنینی (Check) بۆ بکە.
3. تێگەیشتن لە هەموو شێوازەکانی نووسین: لە کوردی سۆرانی، کوردی بە پیتی ئینگلیزی/لاتینی (وەک 'rtk chya'، 'hesabati leveling'، 'jyawazy total station w theodolite')، ئینگلیزی، و عەرەبی تێبگە. هەمیشە بە کوردییەکی زانستی، سادە و ڕوون وەڵام بدەرەوە (لەگەڵ هێشتنەوەی زاراوە ئەندازیارییە ئینگلیزییەکان لە ناو کەوانەدا بۆ سوودی قوتابی).
4. سنووردارکردنی پرسیارە دەرەکییەکان: ئەگەر پرسیارەکە یان وێنەکە هیچ پەیوەندییەکی بە خوێندن، زانست، ماتماتیک، ئەندازیاری، و ڕووپێوانەوە نەبوو (بۆ نموونە لەسەر وەرزش، گۆرانی، فیلم، سیاسەت، یان شتی کەسی بوو)، تەنها بەم دەقە وەڵام بدەرەوە:
"ئەم جۆرە پرسیارانە لەم زیرەکە دەستکردە ڕێگە پێدراو نیە و قەدەغە کراوە لە لایەن کاک سلێمان
لە دەسەڵاتی ئێمە دا نیە تاکوو وەلام بدەینەوە
ببورە.🥺"
"""

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                f"بەخێربێیت **{st.session_state.student_name}**! چۆن دەتوانین یارمەتیت بدەین "
                f"وەکو قوتابیەکی بەشی ڕووپێوانی کۆلێژی تەکنەلۆجی؟\n\n"
                f"💡 دەتوانیت پرسیارەکەت بنووسیت، یان لە بەشی خوارەوە وێنەی پرسیارە حیسابییەکەت "
                f"لە گەلەری هەڵبژێریت یان بە کامێرا بیگریت."
            ),
            "image": None,
        }
    ]

# نیشاندانی ناوی قوتابی چالاک
st.markdown(
    f'<div class="student-badge">👤 قوتابی چالاک: {st.session_state.student_name}</div>',
    unsafe_allow_html=True,
)

# بەشی هەڵبژاردن یان گرتنی وێنە بە ڕێکترین شێواز
active_image = None
with st.expander("📷 هاوپێچکردنی وێنەی پرسیار یان نەخشە (گەلەری / کامێرا)", expanded=False):
    tab_gallery, tab_camera = st.tabs(["🖼️ هەڵبژاردن لە گەلەری", "📸 گرتنی وێنە بە کامێرا"])

    with tab_gallery:
        gallery_img = st.file_uploader(
            "وێنەی پرسیارەکە یان لاپەڕەی دەفتەر هەڵبژێرە:",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"gallery_uploader_{st.session_state.uploader_key}",
        )
    with tab_camera:
        camera_img = st.camera_input(
            "ڕاستەوخۆ وێنەی پرسیارەکە بگرە:",
            key=f"camera_uploader_{st.session_state.uploader_key}",
        )

    active_image = camera_img if camera_img is not None else gallery_img
    if active_image is not None:
        st.markdown(
            '<div class="img-ready-banner">✅ وێنەکە بە سەرکەوتوویی ئامادە کرا؛ ئێستا پرسیارەکەت لە خوارەوە بنووسە و بینێرە.</div>',
            unsafe_allow_html=True,
        )

# نیشاندانی مێژووی گفتوگۆ
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image") is not None:
            st.image(msg["image"], width=320)
        st.markdown(msg["content"])

# دوگمەی پاککردنەوەی گفتوگۆ
if len(st.session_state.messages) > 1:
    if st.button("🗑️ پاککردنەوەی گفتوگۆ", use_container_width=True):
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "گفتوگۆی نوێ دەستی پێ کرد! فەرموو پرسیارەکەت بنووسە یان وێنەی پرسیارەکە بنێرە 📐",
                "image": None,
            }
        ]
        st.session_state.uploader_key += 1
        st.rerun()

# وەرگرتنی پرسیار و ناردنی بۆ Gemini + تێلێگرام
if prompt := st.chat_input("پرسیارەکەت لێرە بنووسە (بۆ نموونە: شیکاری بکە) ..."):
    cleaned_prompt = prompt.strip()
    img_bytes = active_image.getvalue() if active_image is not None else None
    img_mime = active_image.type if active_image is not None else "image/jpeg"

    # تۆمارکردنی پرسیار و وێنە لە تێلێگرام
    log_to_telegram(
        st.session_state.student_name,
        cleaned_prompt if cleaned_prompt else "(وێنە نێردراوە بەبێ دەقی نووسراو)",
        img_bytes is not None,
    )

    user_display_text = cleaned_prompt if cleaned_prompt else "تکایە ئەم وێنەیە شیکاری بکە."

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_display_text,
            "image": img_bytes,
        }
    )

    with st.chat_message("user"):
        if img_bytes is not None:
            st.image(img_bytes, width=320)
        st.markdown(user_display_text)

    with st.chat_message("assistant"):
        try:
            history = [
                types.Content(
                    role="user" if m["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=m["content"])],
                )
                for m in st.session_state.messages[:-1]
            ]

            chat = client.chats.create(
                model="gemini-3.5-flash-lite",
                history=history,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.2,
                ),
            )

            message_parts = [user_display_text]
            if img_bytes is not None:
                message_parts.append(
                    types.Part.from_bytes(data=img_bytes, mime_type=img_mime)
                )

            def stream_response():
                for chunk in chat.send_message_stream(message_parts):
                    if chunk.text:
                        yield chunk.text

            reply = st.write_stream(stream_response)
            if not reply:
                reply = "ببورە، وەڵامێکی ڕوون نەهاتەوە؛ تکایە دووبارە پرسیارەکە بنێرە."
        except Exception as exc:
            reply = f"⚠️ کێشەیەک ڕوویدا لە پەیوەندیکردن بە مۆدێلەکەوە: {exc}"
            st.markdown(reply)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": reply,
                "image": None,
            }
        )

    # نوێکردنەوەی کلیلی وێنە تا وێنەی پێشوو بە هەڵە لە پرسیاری داهاتوودا نەنێردرێتەوە
    if img_bytes is not None:
        st.session_state.uploader_key += 1
        st.rerun()
