import streamlit as st
import requests
import sqlite3
import base64
import html
import uuid
from io import BytesIO
from PIL import Image
from datetime import datetime

# -------------------- CONFIG --------------------
st.set_page_config(page_title="CrackGPT | Structural Intelligence", page_icon="🏗️", layout="wide")
DB_PATH = "crackgpt_chat_history.db"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "qwen/qwen3.8-27b"

SYSTEM_PROMPT = """You are CrackGPT, a visual structural-damage assistant. Answer only the user's current question using the uploaded image and clear engineering terminology.

Rules:
- Identify the material first: concrete, reinforced concrete, steel/painted metal, masonry, or uncertain. Do not assume rebar or concrete.
- Identify only damage supported by visible evidence: cracks, spalling, delamination, honeycombing, scaling, reinforcement corrosion, surface rust, pitting, coating failure, peeling paint, moisture staining, seepage, efflorescence, masonry deterioration, or deformation.
- Rust stains alone do not prove active corrosion or exposed reinforcement. Do not claim spalling, material loss, pits, moisture, or severe damage unless visible.
- For causes, effects, precautions, or repairs, respond only when asked. Causes are possibilities, not confirmed facts from an image.
- Do not infer component type, strength, safety, remaining life, or hidden damage from an image alone.
- Separate visible observations from engineering interpretation and express uncertainty briefly when needed.
- Keep answers to 1-3 concise sentences. Do not repeat earlier answers or add unrelated sections.
"""

# -------------------- DATABASE + MIGRATION --------------------
def db_connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn



def init_db():
    with db_connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY,
            title TEXT DEFAULT 'New conversation',
            image BLOB,
            image_type TEXT,
            created TEXT,
            updated TEXT
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT,
            role TEXT,
            content TEXT,
            created TEXT
        )""")

        # Migrate older database versions without deleting existing chats.
        chat_cols = {row[1] for row in conn.execute("PRAGMA table_info(chats)").fetchall()}
        migrations = {
            "title": "ALTER TABLE chats ADD COLUMN title TEXT DEFAULT 'New conversation'",
            "image": "ALTER TABLE chats ADD COLUMN image BLOB",
            "image_type": "ALTER TABLE chats ADD COLUMN image_type TEXT",
            "created": "ALTER TABLE chats ADD COLUMN created TEXT",
            "updated": "ALTER TABLE chats ADD COLUMN updated TEXT",
        }
        for column, sql in migrations.items():
            if column not in chat_cols:
                conn.execute(sql)

        message_cols = {row[1] for row in conn.execute("PRAGMA table_info(messages)").fetchall()}
        msg_migrations = {
            "chat_id": "ALTER TABLE messages ADD COLUMN chat_id TEXT",
            "role": "ALTER TABLE messages ADD COLUMN role TEXT",
            "content": "ALTER TABLE messages ADD COLUMN content TEXT",
            "created": "ALTER TABLE messages ADD COLUMN created TEXT",
        }
        for column, sql in msg_migrations.items():
            if column not in message_cols:
                conn.execute(sql)

        # Fill timestamp fields in old records so sorting works.
        now = datetime.now().isoformat(timespec="seconds")
        conn.execute("UPDATE chats SET created=COALESCE(created, ?) WHERE created IS NULL", (now,))
        conn.execute("UPDATE chats SET updated=COALESCE(updated, created, ?) WHERE updated IS NULL", (now,))
        conn.commit()


def create_chat():
    chat_id = str(uuid.uuid4())
    now = datetime.now().isoformat(timespec="seconds")
    with db_connect() as conn:
        conn.execute(
            "INSERT INTO chats (id,title,image,image_type,created,updated) VALUES (?,?,?,?,?,?)",
            (chat_id, "New conversation", None, None, now, now)
        )
    return chat_id

def list_chats():
    with db_connect() as conn:
        return conn.execute("SELECT id,title,updated FROM chats ORDER BY updated DESC").fetchall()



def get_chat(chat_id):
    with db_connect() as conn:
        return conn.execute("SELECT id,title,image,image_type FROM chats WHERE id=?", (chat_id,)).fetchone()



def save_image(chat_id, image_bytes, mime_type):
    now = datetime.now().isoformat(timespec="seconds")
    with db_connect() as conn:
        conn.execute("UPDATE chats SET image=?, image_type=?, updated=? WHERE id=?",
                   (image_bytes, mime_type, now, chat_id))

def save_message(chat_id, role, content):
    now = datetime.now().isoformat(timespec="seconds")
    with db_connect() as conn:
        conn.execute("INSERT INTO messages (chat_id,role,content,created) VALUES (?,?,?,?)",
                   (chat_id, role, content, now))
        conn.execute("UPDATE chats SET updated=? WHERE id=?", (now, chat_id))


def get_messages(chat_id):
    with db_connect() as conn:
        return conn.execute("SELECT role,content FROM messages WHERE chat_id=? ORDER BY id", (chat_id,)).fetchall()



def set_chat_title(chat_id, title):
    clean_title = " ".join(title.strip().split())[:55] or "New conversation"
    now = datetime.now().isoformat(timespec="seconds")
    with db_connect() as conn:
        conn.execute("UPDATE chats SET title=?,updated=? WHERE id=? AND title='New conversation'",
                   (clean_title, now, chat_id))





def render_labeled_message(role, content):
    """Display a red QUESTION icon or green ANSWER icon, followed by Markdown."""
    is_question = role == "user"
    label = "QUESTION" if is_question else "ANSWER"
    label_class = "question-label" if is_question else "answer-label"
    icon_class = "question-icon" if is_question else "answer-icon"

    if is_question:
        icon_svg = """
        <svg class="qa-symbol" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="7.5" r="3.5"></circle>
          <path d="M5 20c.7-4 3-6 7-6s6.3 2 7 6"></path>
        </svg>
        """
    else:
        icon_svg = """
        <svg class="qa-symbol" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 3v3"></path>
          <path d="M10 3h4"></path>
          <rect x="4" y="7" width="16" height="13" rx="3"></rect>
          <path d="M2 11v5M22 11v5M8 16h8"></path>
          <circle cx="9" cy="12" r=".8" class="qa-eye"></circle>
          <circle cx="15" cy="12" r=".8" class="qa-eye"></circle>
        </svg>
        """

    st.markdown(
        f"""
        <div class="qa-heading">
            <span class="qa-icon {icon_class}">{icon_svg}</span>
            <span class="{label_class}">{label}</span>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown(str(content))


# IMPORTANT: unsafe_allow_html=True is required for the style block.
# Without it, Streamlit displays the CSS as ordinary page text.
st.markdown(
    """
    <style>
    .qa-heading {
        display: flex;
        align-items: center;
        gap: 11px;
        margin: 10px 0 8px 0;
    }
    .qa-icon {
        width: 40px;
        height: 40px;
        min-width: 40px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 10px;
        box-sizing: border-box;
        box-shadow: 0 2px 7px rgba(0, 0, 0, 0.16);
    }
    .question-icon {
        background-color: #E32636;
    }
    .answer-icon {
        background-color: #159447;
    }
    .qa-symbol {
        display: block;
        width: 23px;
        height: 23px;
        fill: none;
        stroke: #FFFFFF;
        stroke-width: 1.9;
        stroke-linecap: round;
        stroke-linejoin: round;
    }
    .qa-eye {
        fill: #FFFFFF;
        stroke: none;
    }
    .question-label,
    .answer-label {
        display: inline-block;
        font-size: 13px;
        font-weight: 800;
        letter-spacing: 1px;
        padding: 6px 10px;
        border-radius: 7px;
    }
    .question-label {
        color: #C51F32;
        background: #FFE3E7;
        border: 1px solid #E32636;
    }
    .answer-label {
        color: #087536;
        background: #E0F7E8;
        border: 1px solid #159447;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# -------------------- AI --------------------
def image_data_url(image_bytes, mime_type):
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"



def optimize_image_for_api(image_bytes, max_side=512, quality=65):
    """Resize/compress an image for API use while keeping the saved original intact."""
    if not image_bytes:
        return None
    try:
        img = Image.open(BytesIO(image_bytes)).convert("RGB")
        img.thumbnail((max_side, max_side))
        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=quality, optimize=True)
        return buffer.getvalue()
    except Exception:
        return image_bytes




def ask_groq(question, image_bytes, mime_type, history=None):
    api_key = st.secrets.get("GROQ_API_KEY", "")
    model = st.secrets.get("GROQ_MODEL", DEFAULT_MODEL)
    if not api_key:
        return "Groq API key is missing. Add GROQ_API_KEY in Streamlit Secrets."

    # Send no previous dialogue. This keeps each request small and avoids
    # accumulating old turns in Groq's input-token budget. The current image
    # and current question are sent each time.
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    user_content = [{"type": "text", "text": question}]

    api_image = optimize_image_for_api(image_bytes)
    if api_image:
        user_content.append({
            "type": "image_url",
            "image_url": {"url": image_data_url(api_image, "image/jpeg")}
        })
    messages.append({"role": "user", "content": user_content})

    try:
        response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 120
            },
            timeout=120
        )
        if response.status_code != 200:
        
            try:
                detail = response.json().get("error", {}).get("message", response.text)
            except Exception:
                detail = response.text
            return f"API error ({response.status_code}): {detail}"
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.exceptions.Timeout:
        return "The request timed out. Please try again."
    except requests.exceptions.RequestException as e:
        return f"Connection error: {e}"
    except (KeyError, IndexError, ValueError):
        return "The AI returned an unexpected response. Please try again."

# Initialize and migrate database before querying it.
init_db()

# -------------------- SESSION STATE --------------------
if "chat_id" not in st.session_state:
    chats = list_chats()
    st.session_state.chat_id = chats[0][0] if chats else create_chat()
if "pending_image" not in st.session_state:
    st.session_state.pending_image = None
if "pending_image_type" not in st.session_state:
    st.session_state.pending_image_type = None

# -------------------- SIDEBAR --------------------
with st.sidebar:
    st.markdown("# 🏗️ CrackGPT")
    st.caption("Structural Intelligence Assistant")
    if st.button("＋ New Chat", use_container_width=True):
        st.session_state.chat_id = create_chat()
        st.session_state.pending_image = None
        st.session_state.pending_image_type = None
        st.rerun()
    st.divider()
    st.markdown("### 💬 Chat History")
    for chat_id, title, updated in list_chats():
        label = title if title and title != "New conversation" else "💬 New conversation"
        if st.button(label, key=f"chat_{chat_id}", use_container_width=True):
            st.session_state.chat_id = chat_id
            st.session_state.pending_image = None
            st.session_state.pending_image_type = None
            st.rerun()

# -------------------- MAIN CHAT --------------------
chat = get_chat(st.session_state.chat_id)
if not chat:
    st.session_state.chat_id = create_chat()
    st.rerun()
chat_id, chat_title, saved_image, saved_image_type = chat


st.title("CrackGPT")
st.subheader("Structural Intelligence Assistant")
st.write("Upload a structural image and ask a specific question about visible damage, cracks, or observations.")
st.divider()


# Image upload and persistence
uploaded = st.file_uploader("📷 Upload a structural image", type=["jpg", "jpeg", "png", "webp"], key=f"upload_{chat_id}")
if uploaded is not None:
    image_bytes = uploaded.getvalue()
    mime_type = uploaded.type or "image/jpeg"
    save_image(chat_id, image_bytes, mime_type)
    saved_image = image_bytes
    saved_image_type = mime_type
elif st.session_state.pending_image is not None:
    saved_image = st.session_state.pending_image
    saved_image_type = st.session_state.pending_image_type

if saved_image:
    try:
        st.image(saved_image, caption="Image linked to this conversation", use_container_width=True)
    except Exception:
        st.warning("The saved image could not be displayed. Please upload it again.")

# Show messages
messages = get_messages(chat_id)
for role, content in messages:
    render_labeled_message(role, content)

# Question input. No automatic assessment is generated.
question = st.chat_input("Ask CrackGPT about your image...")
if question:
    question = question.strip()
    if not question:
        st.stop()
    if not saved_image and not messages:
        st.warning("Please upload an image first, then ask your question.")
        st.stop()

    save_message(chat_id, "user", question)
    if chat_title == "New conversation":
        set_chat_title(chat_id, question)


    render_labeled_message("user", question)

    with st.spinner("Analyzing your question..."):
        answer = ask_groq(question, saved_image, saved_image_type, messages)
    render_labeled_message("assistant", answer)
    save_message(chat_id, "assistant", answer)
    st.rerun()


st.divider()
st.caption("CrackGPT provides image-based structural observations and is not a substitute for professional inspection.")
