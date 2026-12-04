CrackGPT - Original Layout Restored

Files:
- app.py: original Streamlit chat layout restored; custom HTML/CSS/SVG message styling removed.
- requirements.txt: minimal dependencies used by this app.

To update GitHub:
1. Replace the repository's app.py with this app.py.
2. Replace requirements.txt with this requirements.txt.
3. Commit both files.
4. In Streamlit Community Cloud, open Manage app > Reboot.

If requirements installation still fails:
1. Open Manage app > Logs.
2. Copy the first actual pip error lines and share them. The generic page alone does not show which package failed.

Streamlit Secrets must contain:
GROQ_API_KEY = "your_actual_groq_api_key"

Do not put the API key in GitHub.
