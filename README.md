# CrackGPT

## Run locally
1. Install Python 3.10 or newer.
2. Run `pip install -r requirements.txt`.
3. Create `.streamlit/secrets.toml` containing:

   ```toml
   GROQ_API_KEY = "YOUR_GROQ_API_KEY"
   # Optional:
   # GROQ_MODEL = "qwen/qwen3.8-27b"
   ```

4. Run `streamlit run app.py`.

## Deploy
Push `app.py` and `requirements.txt` to a GitHub repository. Create an app in
Streamlit Community Cloud, select the repository and `app.py`, add `GROQ_API_KEY`
under app Secrets, and deploy. Streamlit will provide the public URL.

## Notes
- Chat history is stored in a local SQLite database.
- Hosted local storage may not persist across restarts.
- Never commit API keys or `secrets.toml`.
- User turns are labeled QUESTION and assistant turns ANSWER.
- This prototype does not replace a professional structural inspection.
