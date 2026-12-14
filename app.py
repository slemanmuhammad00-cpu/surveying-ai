import requests
import streamlit as st
from google import genai

st.set_page_config(
    page_title="یاریدەدەری ڕووپێوان - کۆلێژی تەکنیکی کوردستان",
    page_icon="📐",
    layout="centered",
)

# هێنانی کلیلەکان لە st.secrets
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    TELEGRAM_TOKEN = st.secrets["TELEGRAM_TOKEN"]
    TELEGRAM_CHAT_ID = str(st.secrets["TELEGRAM_CHAT_ID"])
except KeyError as e:
    st.error(f"کلیلێک لە Secretsدا بوونی نییە: {e}")
    st.stop()

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL_ID = "gemini-2.5-flash"

# پاراستنی سێشنی قوتابی و مێژووی گفتوگۆ
if "student_name" not in st.session_state:
    st.session_state.student_name = ""
if "student_id" not in st.session_state:
    st.session_state.student_id = ""
if "messages" not in st.session_state:
    st.session_state.messages = []


def send_telegram_report(student_name: str, student_id: str, question: str, answer: str, has_photo: bool):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    photo_status = "بەڵێ (وێنەی کامێرا هاوپێچ کراوە)" if has_photo else "نەخێر"
    text = (
        "📐 ڕاپۆرتی یاریدەدەری ڕووپێوان\n"
        f"👤 ناوی قوتابی: {student_name}\n"
        f"🆔 کۆد/ناسنامە: {student_id or 'دیاری نەکراوە'}\n"
        f"📷 وێنەی کامێرا: {photo_status}\n"
        f"❓ پرسیار: {question}\n"
        f"🤖 وەڵام: {answer[:3000]}"
    )
    try:
        resp = requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=15,
        )
        return resp.ok
    except Exception:
        return False


st.title("📐 یاریدەدەری زیرەکی ڕووپێوان")
st.caption("کۆلێژی تەکنیکی کوردستان — بەشی ڕووپێوان")

# زانیاریی قوتابی لە سایدبار
with st.sidebar:
    st.header("زانیاریی قوتابی")
    name_input = st.text_input("ناوی سیانی قوتابی", value=st.session_state.student_name)
    id_input = st.text_input("ژمارەی قوتابی / قۆناغ (ئارەزوومەندانە)", value=st.session_state.student_id)
    if st.button("پاشەکەوتکردنی زانیاری", use_container_width=True):
        st.session_state.student_name = name_input.strip()
        st.session_state.student_id = id_input.strip()
        st.success("زانیارییەکانی سێشن پاشەکەوت کران.")

    if st.session_state.student_name:
        st.info(f"سێشنی چالاک: **{st.session_state.student_name}**")
        if st.button("چوونەدەرەوە / گۆڕینی قوتابی", use_container_width=True):
            st.session_state.student_name = ""
            st.session_state.student_id = ""
            st.session_state.messages = []
            st.rerun()

# ئەگەر ناوی قوتابی نەنووسرابێت
active_name = st.session_state.student_name or name_input.strip()
if not active_name:
    st.warning("تکایە سەرەتا لە لای چەپ ناوی قوتابی بنووسە و پاشەکەوتی بکە بۆ دەستپێکردن.")
    st.stop()

st.session_state.student_name = active_name

# پیشاندانی گفتوگۆکانی پێشوو
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# بەشی کامێرا (ئارەزوومەندانە)
enable_camera = st.checkbox("چالاککردنی کامێرا بۆ ناردنی وێنەی ئامێر یان نەخشە")
camera_photo = None
if enable_camera:
    camera_photo = st.camera_input("وێنەیەک بگرە")

# وەرگرتنی پرسیار و ناردنی بۆ Gemini + Telegram
prompt = st.chat_input("پرسیارەکەت دەربارەی ڕووپێوان بنووسە...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        if camera_photo is not None:
            st.image(camera_photo, caption="وێنەی نێردراو", use_container_width=True)

    system_instruction = (
        "تۆ یاریدەدەری ئەکادیمیی زیرەکی بەشی ڕووپێوانیت لە کۆلێژی تەکنیکی کوردستان. "
        "وەڵامەکانت بە کوردییەکی ڕوون، زانستی و پراکتیکی بدەرەوە، و هەنگاوەکانی حسابکردن و یاساکانی ڕووپێوان بە ڕێکی ڕوون بکەرەوە."
    )

    contents = [f"ناوی قوتابی: {st.session_state.student_name}\nپرسیار: {prompt}"]
    if camera_photo is not None:
        contents.append(camera_photo.getvalue())

    with st.chat_message("assistant"):
        with st.spinner("خەریکی ئامادەکردنی وەڵامە..."):
            try:
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=contents,
                    config={"system_instruction": system_instruction},
                )
                reply_text = response.text or "هیچ وەڵامێک نەگەڕایەوە."
            except Exception as e:
                reply_text = f"کێشەیەک لە پەیوەندیکردن بە مۆدێلی Gemini ڕوویدا: {e}"

        st.markdown(reply_text)
        st.session_state.messages.append({"role": "assistant", "content": reply_text})

        sent_ok = send_telegram_report(
            student_name=st.session_state.student_name,
            student_id=st.session_state.student_id,
            question=prompt,
            answer=reply_text,
            has_photo=camera_photo is not None,
        )
        if sent_ok:
            st.caption("✅ ڕاپۆرتەکە بۆ تێلێگرام نێردرا.")
        else:
            st.caption("⚠️ وەڵامەکە هات، بەڵام ناردن بۆ تێلێگرام سەرکەوتوو نەبوو (تۆکن یان Chat ID بپشکنە).")
