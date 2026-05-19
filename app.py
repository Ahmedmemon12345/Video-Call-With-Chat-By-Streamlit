import streamlit as st
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from auth import login, signup
from database import create_tables, conn, c
from openai import OpenAI
from dotenv import load_dotenv
import os

# -------------------------
# LOAD ENV
# -------------------------
load_dotenv()

# -------------------------
# OPENAI CLIENT
# -------------------------
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

# -------------------------
# DATABASE INIT
# -------------------------
create_tables()

# -------------------------
# PAGE CONFIG
# -------------------------
st.set_page_config(
    page_title="AI Video Chat",
    page_icon="🎥",
    layout="wide"
)

# -------------------------
# SESSION STATE
# -------------------------
if "user" not in st.session_state:
    st.session_state.user = None

if "messages" not in st.session_state:
    st.session_state.messages = []

# -------------------------
# AI RESPONSE FUNCTION
# -------------------------
def get_ai_response(messages, mode):

    system_prompts = {
        "friendly": "You are a friendly helpful AI assistant.",
        "teacher": "You are a smart teacher who explains clearly.",
        "professional": "You are a professional AI assistant.",
        "flirty": "You are playful and charming but respectful."
    }

    try:

        formatted_messages = [
            {
                "role": "system",
                "content": system_prompts.get(mode, "You are a helpful assistant.")
            }
        ]

        # ADD CHAT HISTORY
        for msg in messages:
            formatted_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=formatted_messages,
            temperature=0.7,
            max_tokens=500
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"❌ Error: {str(e)}"

# -------------------------
# AUTH SCREEN
# -------------------------
if not st.session_state.user:

    st.title("🔐 Login / Signup")

    tab1, tab2 = st.tabs(["Login", "Signup"])

    # LOGIN
    with tab1:

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):

            if login(username, password):
                st.session_state.user = username
                st.success("✅ Login Successful")
                st.rerun()

            else:
                st.error("❌ Invalid Credentials")

    # SIGNUP
    with tab2:

        new_user = st.text_input("New Username")
        new_pass = st.text_input("New Password", type="password")

        if st.button("Signup"):

            signup(new_user, new_pass)

            st.success("✅ Account Created")

    st.stop()

# -------------------------
# MAIN APP
# -------------------------
st.title(f"🎥 Welcome {st.session_state.user}")

col1, col2 = st.columns([1, 1])

# -------------------------
# VIDEO CALL
# -------------------------
with col1:

    st.subheader("👥 Video Call Room")

    room_id = st.text_input(
        "Enter Room ID (same for both users)"
    )

    if room_id:

        webrtc_streamer(
            key=room_id,
            mode=WebRtcMode.SENDRECV,
            media_stream_constraints={
                "video": True,
                "audio": True
            },
            async_processing=True
        )

# -------------------------
# CHAT + AI
# -------------------------
with col2:

    st.subheader("💬 AI Chat")

    mode = st.selectbox(
        "AI Personality",
        ["friendly", "teacher", "professional", "flirty"]
    )

    # SHOW CHAT HISTORY
    for msg in st.session_state.messages:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # USER INPUT
    prompt = st.chat_input("Type your message...")

    if prompt:

        # USER MESSAGE
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        # SAVE USER MESSAGE
        c.execute(
            "INSERT INTO chats VALUES (NULL, ?, ?, ?)",
            (st.session_state.user, prompt, "user")
        )

        conn.commit()

        # SHOW USER MESSAGE
        with st.chat_message("user"):
            st.markdown(prompt)

        # AI THINKING
        with st.spinner("🤖 AI is typing..."):

            reply = get_ai_response(
                st.session_state.messages,
                mode
            )

        # SAVE AI RESPONSE
        st.session_state.messages.append({
            "role": "assistant",
            "content": reply
        })

        # SAVE DB
        c.execute(
            "INSERT INTO chats VALUES (NULL, ?, ?, ?)",
            (st.session_state.user, reply, "assistant")
        )

        conn.commit()

        # SHOW AI RESPONSE
        with st.chat_message("assistant"):
            st.markdown(reply)

# -------------------------
# SIDEBAR
# -------------------------
with st.sidebar:

    st.title("⚙️ Settings")

    if st.button("Logout"):

        st.session_state.user = None
        st.session_state.messages = []

        st.rerun()

    st.divider()

    if st.button("📜 Show Chat History"):

        c.execute(
            "SELECT message, role FROM chats WHERE username=?",
            (st.session_state.user,)
        )

        data = c.fetchall()

        for msg, role in data:

            st.write(f"**{role}**: {msg}")