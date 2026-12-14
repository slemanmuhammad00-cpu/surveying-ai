import requests
import streamlit as st
from google import genai
from google.genai import types

# ==========================================
# ڕێکخستنە سەرەتاییەکانی پەڕە
# ==========================================
st.set_page_config(
    page_title="یاریدەدەری زیرەکی ڕووپێوان - کۆلێژی تەکنیکی کوردستان",
    page_icon="📐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ستایلی ڕاست بۆ چەپ (RTL) و جوانکاری
st.markdown(
    """
    <style>
        html, body, [class*="css"] {
            direction: RTL;
            text-align: right;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .stTextInput input, .stTextArea textarea {
            direction: RTL;
            text-align: right;
        }
        .main-header {
            background: linear-gradient(135deg, #0f2942 0%, #1d4ed8 100%);
            padding: 18px 22px;
            border-radius: 14px;
            color: white;
            margin-bottom: 18px;
            text-align: right;
        }
        .main-header h2 {
            margin: 0 0 6px 0;
            font-size: 1.45rem;
            color: #ffffff;
        }
        .main-header p {
            margin: 0;
            font-size: 0.95rem;
            color: #dbeafe;
        }
        .student-badge {
            background-color: #eff6ff;
            border-right: 4px solid #1d4ed8;
            padding: 10px 14px;
            border-radius: 8px;
            margin-bottom: 14px;
            color: #1e3a8a;
            font-weight: 600;
        }
        div[data-testid="stChatMessage"] {
            direction: RTL;
            text-align: right;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# وەرگرتنی کلیلەکان لە Streamlit Secrets
# ==========================================
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
TELEGRAM_TOKEN = st.secrets.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = str(st.secrets.get("TELEGRAM_CHAT_ID", "7073603283")).strip()

if not GEMINI_API_KEY:
    st.error("⚠️ کلیلی `GEMINI_API_KEY` لە بەشی Secretsـی Streamlit دانەنراوە.")
    st.stop()

client = genai.Client(api_key=GEMINI_API_KEY)

# ==========================================
# ڕێنمایی سیستەم (تایبەت بە ئەندازیاری ڕووپێوان)
# ==========================================
SYSTEM_INSTRUCTION = """
تۆ یاریدەدەری زیرەکی تایبەت بە قوتابیانی ئەندازیاری ڕووپێوان (Surveying Engineering) لە کۆلێژی تەکنیکی کوردستانیت.
بە زمانی کوردیی پاراو، ڕوون، زانستی و ئەکادیمی وەڵام بدەرەوە (و زاراوە ئەندازیارییە ناسراوەکانی ڕووپێوان بە ئینگلیزی لە نێوان کەوانەدا بنووسە کاتێک پێویست بێت).

پسپۆڕی سەرەکی تۆ:
- ڕووپێوان بە ئامێری لیڤڵ (Leveling)، Rise & Fall، Height of Collimation، و ڕاستکردنەوەی هەڵەکان.
- تۆتاڵ ستەیشن (Total Station)، ڕووپێوانی گۆشە و دووری، تەراڤێرس (Traverse)، و کۆئۆردیناتەکان (Easting, Northing, Elevation).
- GNSS / GPS ڕووپێوان، ڕووپێوانی زەوی، قەبارەی هەڵکۆڵین و پڕکردنەوە (Cut & Fill)، و نەخشەکێشان و شیکاریی وێنەی پرسیار و خشتەکان.

یاسای قەدەغەکراو:
- ئەگەر قوتابی پرسیارێکی کرد کە هیچ پەیوەندییەکی بە ئەندازیاری ڕووپێوان، نەخشە، بیرکاری/حیساباتی پەیوەندیدار بە ڕووپێوان یان خوێندنی تەکنیکی و پرسیارە هاوپێچەکانی ڕووپێوانەوە نەبێت (وەک سیاسەت، گاڵتە، شتی نەشیاو، یان بابەتی بێ پەیوەندی)، بە شێوەیەکی ڕێزدارانە و کورت بڵێ کە تەنها بۆ بابەتەکانی ئەندازیاری ڕووپێوان تەرخان کراویت.
"""

# ==========================================
# فەنکشنی ناردنی ڕاپۆرت بۆ تێلێگرام
# ==========================================
def send_telegram_log(text: str, photo_bytes: bytes | None = None, photo_mime: str = "image/jpeg") -> bool:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    try:
        if photo_bytes is not None:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
            caption = text[:1020]
            files = {"photo": ("surveying_image.jpg", photo_bytes, photo_mime)}
            data = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption}
            resp = requests.post(url, data=data, files=files, timeout=20)
        else:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text[:4000]}
            resp = requests.post(url, json=payload, timeout=15)

        return resp.status_code == 200 and resp.json().get("ok", False)
    except Exception:
        return False


# ==========================================
# دۆخی بەرنامە و مانەوەی ناوی قوتابی (تەنها یەک جار)
# ==========================================
saved_student_param = str(st.query_params.get("student", "")).strip()

if "student_name" not in st.session_state:
    st.session_state.student_name = saved_student_param
elif not st.session_state.student_name and saved_student_param:
    st.session_state.student_name = saved_student_param

if st.session_state.student_name and st.query_params.get("student") != st.session_state.student_name:
    st.query_params["student"] = st.session_state.student_name

if "login_logged" not in st.session_state:
    st.session_state.login_logged = False

if "messages" not in st.session_state:
    st.session_state.messages = []

if "camera_active" not in st.session_state:
    st.session_state.camera_active = False

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0


# ==========================================
# سەردێڕی بەرنامە
# ==========================================
st.markdown(
    """
    <div class="main-header">
        <h2>📐 یاریدەدەری زیرەکی ڕووپێوان</h2>
        <p>کۆلێژی تەکنیکی کوردستان — شیکاریی پرسیار، خشتە، وێنە و چەمکەکانی ڕووپێوان</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# هەنگاوی ١: چوونەژوورەوەی قوتابی (تەنها یەک جار)
# ==========================================
if not st.session_state.student_name:
    st.info("بۆ دەستپێکردن، تکایە تەنها یەک جار ناوی خۆت بنووسە.")

    with st.form("student_login_form", clear_on_submit=False):
        entered_name = st.text_input(
            "ناوی قوتابی",
            placeholder="نموونە: ئارام محەمەد عەلی",
        )
        submitted = st.form_submit_button("دەستپێکردن 🚀", use_container_width=True)

        if submitted:
            clean_name = entered_name.strip()
            if len(clean_name) < 2:
                st.warning("تکایە ناوێکی دروست بنووسە.")
            else:
                st.session_state.student_name = clean_name
                st.query_params["student"] = clean_name
                if not st.session_state.login_logged:
                    send_telegram_log(
                        f"🎓 چوونەژوورەوەی قوتابی نوێ:\n"
                        f"👤 ناو: {clean_name}\n"
                        f"🏫 کۆلێژ: کۆلێژی تەکنیکی کوردستان"
                    )
                    st.session_state.login_logged = True
                st.rerun()

    st.stop()


# ==========================================
# هەنگاوی ٢: شریتی زانیاری قوتابی و دوگمەی پاککردنەوە
# ==========================================
col_info, col_clear = st.columns([5, 1.5])

with col_info:
    st.markdown(
        f'<div class="student-badge">👤 قوتابی: {st.session_state.student_name}</div>',
        unsafe_allow_html=True,
    )

with col_clear:
    if st.button("🧹 پاککردنەوەی چات", use_container_width=True):
        st.session_state.messages = []
        st.session_state.camera_active = False
        st.session_state.uploader_key += 1
        st.rerun()


# ==========================================
# هەنگاوی ٣: پیشاندانی مێژووی گفتوگۆ
# ==========================================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], caption="وێنەی هاوپێچکراو", use_container_width=True)


# ==========================================
# هەنگاوی ٤: هاوپێچکردنی وێنە (کامێرا تەنها بە دوگمە دەکرێتەوە)
# ==========================================
img_bytes = None
img_mime = "image/jpeg"

with st.expander("📷 هاوپێچکردنی وێنەی پرسیار یان نەخشە", expanded=False):
    tab_gallery, tab_camera = st.tabs(["🖼️ هەڵبژاردن لە گەلەری", "📸 وێنەگرتن بە کامێرا"])

    with tab_gallery:
        uploaded_file = st.file_uploader(
            "وێنەی پرسیار یان خشتەی ڕووپێوان هەڵبژێرە",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"gallery_{st.session_state.uploader_key}",
        )
        if uploaded_file is not None:
            img_bytes = uploaded_file.getvalue()
            img_mime = uploaded_file.type or "image/jpeg"
            st.success("وێنە لە گەلەری هەڵبژێردرا؛ ئێستا پرسیارەکەت بنووسە و بینێرە.")

    with tab_camera:
        if not st.session_state.camera_active:
            st.caption("تا دوگمەی خوارەوە دانەگریت، کامێرا ناکرێتەوە.")
            if st.button("📸 کردنەوەی کامێرا", key="open_camera_btn", use_container_width=True):
                st.session_state.camera_active = True
                st.rerun()
        else:
            captured_file = st.camera_input(
                "وێنەی پرسیارەکە بگرە",
                key=f"camera_{st.session_state.uploader_key}",
            )
            if captured_file is not None:
                img_bytes = captured_file.getvalue()
                img_mime = captured_file.type or "image/jpeg"
                st.success("وێنە گیرا؛ ئێستا پرسیارەکەت لە خوارەوە بنووسە و بینێرە.")

            if st.button("❌ داخستنی کامێرا", key="close_camera_btn", use_container_width=True):
                st.session_state.camera_active = False
                st.session_state.uploader_key += 1
                st.rerun()


# ==========================================
# هەنگاوی ٥: وەرگرتنی پرسیار و وەڵامدانەوە بە Gemini
# ==========================================
prompt = st.chat_input("پرسیاری ڕووپێوانەکەت لێرە بنووسە...")

if prompt is not None:
    clean_prompt = prompt.strip()

    if not clean_prompt and img_bytes is None:
        st.warning("تکایە پرسیارێک بنووسە یان وێنەیەک هاوپێچ بکە.")
        st.stop()

    user_display_text = clean_prompt if clean_prompt else "شیکاریی ئەم وێنەیە بکە لە ڕووی ئەندازیاری ڕووپێوانەوە."

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_display_text,
            "image_bytes": img_bytes,
        }
    )

    with st.chat_message("user"):
        st.markdown(user_display_text)
        if img_bytes:
            st.image(img_bytes, caption="وێنەی هاوپێچکراو", use_container_width=True)

    tg_report = (
        f"📩 پرسیاری نوێ لە بەرنامەی ڕووپێوان:\n"
        f"👤 قوتابی: {st.session_state.student_name}\n"
        f"🖼️ وێنە: {'بەڵێ 📷' if img_bytes else 'نەخێر'}\n"
        f"❓ پرسیار: {user_display_text}"
    )
    send_telegram_log(tg_report, photo_bytes=img_bytes, photo_mime=img_mime)

    gemini_contents = []
    for past_msg in st.session_state.messages[:-1]:
        role_name = "user" if past_msg["role"] == "user" else "model"
        gemini_contents.append(
            types.Content(
                role=role_name,
                parts=[types.Part.from_text(text=past_msg["content"])],
            )
        )

    current_parts = []
    if img_bytes is not None:
        current_parts.append(
            types.Part.from_bytes(
                data=img_bytes,
                mime_type=img_mime,
            )
        )
    current_parts.append(types.Part.from_text(text=user_display_text))

    gemini_contents.append(
        types.Content(
            role="user",
            parts=current_parts,
        )
    )

    with st.chat_message("assistant"):
        with st.spinner("خەریکی شیکردنەوەی پرسیارەکەم..."):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=gemini_contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.3,
                    ),
                )
                reply_text = response.text or "ببوورە، نەمتوانیبوو وەڵامێکی گونجاو ئامادە بکەم."
            except Exception as e:
                reply_text = f"⚠️ کێشەیەک لە پەیوەندیکردن بە مۆدێلی زیرەکی دەستکردەوە ڕوویدا: `{e}`"

        st.markdown(reply_text)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": reply_text,
        }
    )

    st.session_state.camera_active = False
    st.session_state.uploader_key += 1
