import subprocess, sys
subprocess.check_call([sys.executable, "-m", "pip", "install", "--target=/tmp/pkgs", "google-genai"])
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

# ڕێکخستنی ئاراستەی نووسینی کوردی (RTL) تا پیتەکان هەرگیز تێکنەچن
st.markdown("""
    <style>
    .stApp, .stMarkdown, .stChatMessage, input, textarea {
        direction: rtl;
        text-align: right;
        font-family: 'Segoe UI', Tahoma, sans-serif;
    }
    .header-box {
        background-color: #f0f4f8;
        border-right: 5px solid #1e3a8a;
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 20px;
        color: #1e293b;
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

# لێرەدا API Key ـەکەی خۆت دابنێ (کلیلێکی نوێ دروست بکە و لێرە دایبنێ)
API_KEY = "AQ.Ab8RN6Je14GXWViwFR4AlEMwgi7p730MM_O3ORzKfNdEPenTOA"

client = genai.Client(api_key=API_KEY)

SYSTEM_PROMPT = """
تۆ زیرەکییەکی دەستکردی زۆر پێشکەوتوو و پسپۆڕیت تایبەت بە قوتابیانی بەشی ڕووپێوانی کۆلێژی تەکنەلۆجی، کە لە لایەن کاک سلێمان شێرکاوەیەوە ئامادەکراویت.
ئەرکەکانت:
1. وەڵامی هەموو پرسیارێکی زانستی، کرداری، و حیسابی بدەرەوە کە پەیوەندی بە ڕووپێوان (Surveying)، ڕێگاوبان (Highway Engineering)، ئامێرەکانی ڕووپێوان (Total Station, Level, GNSS, RTK, Theodolite, Drone)، GIS، فۆتۆگرامێتری، کاداستراڵ، و بەشە ئەندازیارییەکانی ترەوە هەیە.
2. لە هەموو شێوازێکی نووسین تێبگە (کوردی سۆرانی، کوردی بە پیتی لاتینی/ئینگلیزی وەک 'rtk chya' یان 'jyawazy chya'، ئینگلیزی، عەرەبی). ئەگەر قوتابی بە کوردی یان کوردی لاتینی پرسیاری کرد، بە کوردییەکی زۆر ڕوون و زانستی و جوان وەڵامی بدەرەوە.
3. ئەگەر پرسیارەکە تەواو دوور بوو لە بواری خوێندن، زانست، ئەندازیاری، و ڕووپێوان (بۆ نموونە لەسەر یاری تۆپی پێ، گۆرانی، فیلم، سیاسەت، یان شتی لاوەکی بوو)، بەم دەقە وەڵامی بدەرەوە:
"ئەم جۆرە پرسیارانە لەم زیرەکە دەستکردە ڕێگە پێدراو نیە و قەدەغە کراوە لە لایەن کاک سلێمان
لە دەسەڵاتی ئێمە دا نیە تاکوو وەلام بدەینەوە
ببورە.🥺"
"""

# دروستکردنی مێژووی چات
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "فەرموو چۆن دەتوانین یارمەتیت بدەین وەکو قوتابیەکی بەشی رووپێوانی کۆلێژی تەکنەلۆجی؟"}
    ]

# پیشاندانی هەموو نامەکان
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# بۆکسی نووسینی پرسیار لە خوارەوەی شاشە
if prompt := st.chat_input("پرسیارەکەت لێرە بنووسە..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("چاوەڕێ بە..."):
            try:
                # ناردنی مێژووی گفتوگۆ بۆ AI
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
                        temperature=0.3
                    )
                )
                response = chat.send_message(prompt)
                reply = response.text
            except Exception as e:
                reply = f"کێشەیەک ڕوویدا لە پەیوەندی کردن: {e}"
            
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
