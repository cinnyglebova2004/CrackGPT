CrackGPT icon fix

The issue was that the CSS style block did not use unsafe_allow_html=True,
so Streamlit displayed the CSS as text instead of applying it.

This app.py fixes that and uses:
- QUESTION: red rounded square with a white person icon
- ANSWER: green rounded square with a white robot icon

Replace app.py in your GitHub repository with this version, commit it,
then reboot the Streamlit app. Keep GROQ_API_KEY in Streamlit Secrets.
