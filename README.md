# 🔬 AI Research Agent

A single CrewAI agent that searches the web with DuckDuckGo and writes a report using Google Gemini.

## Run on your computer (Python 3.13)

    python -m venv venv
    venv\Scripts\activate          # Windows
    source venv/bin/activate       # Mac / Linux
    pip install -r requirements.txt

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, paste your key, then:

    streamlit run app.py

## Deploy on Streamlit Community Cloud

1. Push this folder to GitHub.
2. Go to https://share.streamlit.io and create an app from the repository (main file: `app.py`).
3. In Advanced settings choose Python 3.13 and add to Secrets: `GEMINI_API_KEY = "your-key"`
4. Deploy.
