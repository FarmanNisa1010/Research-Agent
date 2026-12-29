"""All the custom look of the app."""

CSS = """
<style>
.block-container { max-width: 860px; padding-top: 2rem; }

.hero {
    background: linear-gradient(135deg, #4338CA 0%, #7C3AED 55%, #DB2777 100%);
    border-radius: 22px; padding: 2.4rem 2rem; margin-bottom: 1.4rem;
    text-align: center; box-shadow: 0 18px 40px rgba(91, 75, 219, .25);
}
.hero h1 { color: #fff; font-size: 2.3rem; margin: 0; padding: 0; }
.hero p  { color: #EDE9FE; margin: .6rem 0 0; font-size: 1.05rem; }

div[data-testid="stForm"] {
    background: #fff; border: 1px solid #E4E0FA; border-radius: 18px;
    padding: 1.4rem; box-shadow: 0 8px 24px rgba(30, 27, 58, .06);
}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 12px; font-weight: 600; transition: transform .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover,
.stFormSubmitButton > button:hover { transform: translateY(-2px); }
</style>
"""

HERO = """
<div class="hero">
  <h1>🔬 AI Research Agent</h1>
  <p>Type a topic. Your agent searches the web and writes a report for you.</p>
</div>
"""
