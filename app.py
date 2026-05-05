import streamlit as st
from supabase import create_client, Client
from groq import Groq
import os
from dotenv import load_dotenv
import time

# ---------------- ENV ---------------- #
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(page_title="Emoticon", layout="wide")

# ---------------- PREMIUM UI ---------------- #
st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #f6fff8, #e8f5e9); }
h1 { color: #1b5e20; }
.stButton>button {
    border-radius: 10px;
    background-color: #43a047;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION ---------------- #
if "user" not in st.session_state:
    st.session_state.user = None
if "session" not in st.session_state:
    st.session_state.session = None
if "messages" not in st.session_state:
    st.session_state.messages = []

# ---------------- AUTH ---------------- #

def login(email, password):
    try:
        res = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        st.session_state.user = res.user
        st.session_state.session = res.session
        st.success("Login successful 💚")
        time.sleep(1)
        st.rerun()
    except Exception as e:
        st.error(f"Login failed: {str(e)}")

def signup(email, password):
    try:
        supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        st.success("Signup successful! Check email 📩")
    except Exception as e:
        st.error(f"Signup failed: {str(e)}")

def logout():
    st.session_state.user = None
    st.session_state.session = None
    st.session_state.messages = []
    st.rerun()

# ---------------- EMOTION ---------------- #

def detect_emotion(text):
    text = text.lower()

    if any(w in text for w in ["suicide", "kill myself", "end my life", "die"]):
        return "crisis"
    elif any(w in text for w in ["anxious", "panic", "stress"]):
        return "anxious"
    elif any(w in text for w in ["sad", "depressed", "lonely"]):
        return "sad"
    elif any(w in text for w in ["happy", "good", "great"]):
        return "happy"
    return "neutral"

def show_emotion_ui(emotion):
    if emotion == "happy":
        st.success("😊 You're feeling good — that's important.")
    elif emotion == "sad":
        st.warning("😟 I'm here with you. You're not alone.")
    elif emotion == "anxious":
        st.info("😰 Let’s slow down. Try breathing.")
    elif emotion == "crisis":
        st.error("🚨 You matter. Please talk to someone NOW.")
        st.markdown("📞 Reach a trusted person or helpline immediately.")

# ---------------- AI ---------------- #

def get_response(user_input):
    try:
        res = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a calm, supportive mental health assistant. No medical advice."},
                {"role": "user", "content": user_input}
            ],
            model="llama-3.1-8b-instant"
        )
        return res.choices[0].message.content
    except Exception as e:
        return f"⚠️ Error: {str(e)}"

# ---------------- DB ---------------- #

def save_message(role, content):
    try:
        supabase.table("chat_messages").insert({
            "user_id": st.session_state.user.id,
            "role": role,
            "content": content
        }).execute()
    except Exception as e:
        st.error(f"DB Error: {str(e)}")

def save_journal(text):
    try:
        supabase.table("journal_entries").insert({
            "user_id": st.session_state.user.id,
            "text": text
        }).execute()
        st.success("Saved 💚")
    except Exception as e:
        st.error(f"Error: {str(e)}")

def load_journal():
    try:
        data = supabase.table("journal_entries")\
            .select("*")\
            .eq("user_id", st.session_state.user.id)\
            .order("created_at", desc=True)\
            .execute()
        return data.data
    except:
        return []

# ---------------- UI ---------------- #

st.markdown("# 🌿 Emoticon")
st.caption("Understand your emotions. Express freely. Feel better 💚")

# ---------------- LOGIN ---------------- #

if not st.session_state.user:
    st.subheader("🔐 Login / Sign Up")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    c1, c2 = st.columns(2)

    with c1:
        if st.button("Login"):
            login(email, password)

    with c2:
        if st.button("Sign Up"):
            signup(email, password)

    st.stop()

# attach session
if st.session_state.session:
    supabase.postgrest.auth(st.session_state.session.access_token)

# ---------------- SIDEBAR ---------------- #

st.sidebar.title("🌿 Emoticon")

if st.sidebar.button("Logout"):
    logout()

page = st.sidebar.radio("Navigate", ["Chat", "Journal", "Breathing"])

# ---------------- CHAT ---------------- #

if page == "Chat":
    st.header("💬 Talk Freely")
    st.caption("A safe space. No judgment 💚")

    # display chat history
    for msg in st.session_state.messages:
        st.chat_message(msg["role"]).write(msg["content"])

    user_input = st.chat_input("How are you feeling today?")

    if user_input:
        emotion = detect_emotion(user_input)

        st.session_state.messages.append({"role": "user", "content": user_input})
        save_message("user", user_input)

        show_emotion_ui(emotion)

        if emotion == "crisis":
            st.stop()

        response = get_response(user_input)

        st.session_state.messages.append({"role": "assistant", "content": response})
        save_message("assistant", response)

        st.rerun()

# ---------------- JOURNAL ---------------- #

if page == "Journal":
    st.header("📝 Journal")
    st.caption("Your private thoughts 💭")

    text = st.text_area("Write freely...", height=150)

    if st.button("Save Entry"):
        if text.strip():
            save_journal(text)

    st.subheader("📚 Past Entries")

    for e in load_journal():
        st.write(f"🕒 {e['created_at']}")
        st.write(e["text"])
        st.markdown("---")

# ---------------- BREATHING ---------------- #

if page == "Breathing":
    st.header("🌬️ Breathing Exercise")
    st.caption("Follow the rhythm 🌿")

    placeholder = st.empty()

    if st.button("Start Session"):
        for _ in range(3):
            placeholder.markdown("### 🫁 Inhale")
            time.sleep(2)

            placeholder.markdown("### ⏸️ Hold")
            time.sleep(2)

            placeholder.markdown("### 🌿 Exhale")
            time.sleep(2)

        placeholder.success("✨ You did great 💚")