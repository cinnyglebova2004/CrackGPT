CrackGPT: original chat layout restored

1. Replace app.py and requirements.txt in your GitHub repository with these files.
2. Commit both files.
3. In Streamlit Community Cloud, open Manage app > Reboot.

This version removes the custom HTML/CSS/SVG message styling and uses Streamlit's
native chat_message layout again. It preserves the uploaded app's Groq API,
image upload, SQLite chat history, and system prompt.

If requirements still fail to install, open Manage app > Logs and share the
first pip error lines. The generic requirements error screen does not identify
which package failed.

Keep GROQ_API_KEY in Streamlit Secrets, not in GitHub
