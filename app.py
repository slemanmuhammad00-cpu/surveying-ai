import subprocess, sys, os

# ١. تەنها یەک جار کتێبخانەکە دادەبەزێنێت بۆ ئەوەی بەرنامەکە بە ١ چرکە وەڵام بداتەوە
if not os.path.exists("/tmp/pkgs/google/genai"):
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--target=/tmp/pkgs", "google-genai"])
if "/tmp/pkgs" not in sys.path:
    sys.path.insert(0, "/tmp/pkgs")

import streamlit as st
from google import genai
from google.genai import types

# ڕێکخستنی پەڕەکە بۆ مۆبایل و لاپتۆپ
st.set_page_config(
    page_title="زیرەکی دەستکردی ڕووپێوان",
    page_icon="📐",
    layout="centered"
)

# ڕێکخستنی ئاراستەی نووسینی کوردی (RTL) و جوانکاری ڕووکار
st.markdown("""
    <style>
    .stApp, .stMarkdown, .stChatMessage, input, textarea, button, label {
        direction: rtl;
        text-align: right;
        font-family: 'Segoe UI', Tahoma, sans-serif;
    }
    .header-box {
        background: linear-gradient(135deg, #f0f4f8 0%, #e2e8f0 100%);
        border-right: 6px solid #1e3a8a;
        padding: 18px;
        border-radius: 12px;
        margin-bottom: 18px;
        color: #1e293b;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    }
    .header-box h4 {
        color: #1e3a8a;
        margin-bottom: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# پەیامی دەستپێکی کاک سلێمان
st.markdown("""
    <div class="header-box">
        <h4>📐 زیرەکی دەستکردی بەشی ڕووپێوان</h4>
        <p>ئەم زیرەکی دەستکردە دروستکراوە تایبەت بە قوتابیانی بەشی رووپێوان بۆ کار ئاسانی و یارمەتی زیاتری قوتابیان.</p>
        <p>وە ئەم زیرەکی دەستکردە زۆر وردترە لە زیرەکە دەستکردەکانی تر چونکە هەموو ڕێگاکانی ئاسانکاری و زانستی تری تێدایە و تایبەتە بە بەشی رووپێوان کە لە لایەن <b>کاک سلێمان شێرکاوەیەوە</b> ئامادەکراوە.</p>
        <p><b>هیوادارم سوودی لێ ببینن.</b></p>
    </div>
""", unsafe_allow_html=True)

# ٢. هێشتنەوەی پەیوەندی AI بە کراوەیی لە بیرگەی خێرادا (Cache)
@st.cache_resource
def get_client(api_key):
    return genai.Client(api_key=api_key)

if "GEMINI_API_KEY" in st.secrets:
    client = get_client(st.secrets["GEMINI_API_KEY"].strip())
else:
    st.error("⚠️ تکایە سەرەتا GEMINI_API_KEY لە بەشی Secrets ـی Streamlit زیاد بکە.")
    st.stop()

# ڕێنماییە زانستییە وردەکان بۆ بەشی ڕووپێوان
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

# دروستکردنی مێژووی گفتوگۆ
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "فەرموو چۆن دەتوانین یارمەتیت بدەین وەکو قوتابیەکی بەشی رووپێوانی کۆلێژی تەکنەلۆجی؟\n\n💡 **دەتوانیت پرسیار بنووسیت، یان وێنەی پرسیارە حیسابییەکەت لە خوارەوە بنێریت (لە گەلەری یان بە کامێرا).**"
        }
    ]

# بەشی ناردنی وێنە (گەلەری یان کامێرا)
with st.expander("📷 ناردنی وێنەی پرسیار یان نەخشە (گەلەری / کامێرا) — کلیک بکە", expanded=False):
    tab_gallery, tab_camera = st.tabs(["🖼️ هەڵبژاردن لە گەلەری", "📸 گرتنی وێنە بە کامێرا"])
    
    with tab_gallery:
        gallery_img = st.file_uploader(
            "وێنەی پرسیارەکە یان لاپەڕەی دەفتەر هەڵبژێرە:",
            type=["png", "jpg", "jpeg", "webp"],
            key="gallery_uploader"
        )
    with tab_camera:
        camera_img = st.camera_input("ڕاستەوخۆ وێنەی پرسیارەکە بگرە:", key="camera_uploader")

    active_image = camera_img if camera_img is not None else gallery_img
    if active_image is not None:
        st.success("✅ وێنەکە ئامادەیە! ئێستا لە بۆکسی خوارەوە بنووسە (بۆ نموونە: شیکاری بکە) و بینێرە.")

# پیشاندانی هەموو نامەکانی پێشوو
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if "image" in msg and msg["image"] is not None:
            st.image(msg["image"], width=300)
        st.markdown(msg["content"])

# دوگمەی پاککردنەوەی گفتوگۆ
if len(st.session_state.messages) > 1:
    if st.button("🗑️ پاککردنەوەی گفتوگۆ (دەستپێکردنەوەی نوێ)"):
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "لاپەڕەکە نوێ کرایەوە! فەرموو پرسیارە نوێیەکەت بنووسە یان وێنەکەی بنێرە 📐"
            }
        ]
        st.rerun()

# بۆکسی نووسینی پرسیار لە خوارەوەی شاشە
if prompt := st.chat_input("پرسیارەکەت لێرە بنووسە (یان لەگەڵ وێنەکە بنووسە: شیکاری بکە)..."):
    img_bytes = active_image.getvalue() if active_image is not None else None
    img_mime = active_image.type if active_image is not None else "image/jpeg"

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
        "image": img_bytes
    })
    with st.chat_message("user"):
        if img_bytes is not None:
            st.image(img_bytes, width=300)
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            history = [
                types.Content(
                    role="user" if m["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=m["content"])]
                )
                for m in st.session_state.messages[:-1]
            ]
            chat = client.chats.create(
                model="gemini-3.5-flash-lite",
                history=history,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.2
                )
            )

            message_parts = [prompt]
            if img_bytes is not None:
                message_parts.append(
                    types.Part.from_bytes(data=img_bytes, mime_type=img_mime)
                )

            # ٣. نووسینی ڕاستەوخۆ وشە بە وشە بەبێ چاوەڕوانی
            def stream_response():
                for chunk in chat.send_message_stream(message_parts):
                    if chunk.text:
                        yield chunk.text

            reply = st.write_stream(stream_response)
        except Exception as e:
            reply = f"کێشەیەک ڕوویدا لە پەیوەندی کردن: {e}"
            st.markdown(reply)
        
        st.session_state.messages.append({"role": "assistant", "content": reply})
