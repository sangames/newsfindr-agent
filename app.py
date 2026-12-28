"""Demo page. Run with: streamlit run app.py"""

import os
import sys
from pathlib import Path

import groq
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from newsfindr.briefing import make_briefing  # noqa: E402
from newsfindr.model import GroqModel  # noqa: E402
from newsfindr.profiles import SAMPLE, create_sample, find_interests  # noqa: E402

DB = Path(os.environ.get("NEWSFINDR_DB", ROOT / "readers.db"))
create_sample(DB)

st.set_page_config(page_title="NewsFindr", layout="centered")
st.title("Three news items worth your time")
st.write("Choose a reader and say what they want to know. Each item comes with its source, its date and the reason it was picked.")
st.caption("Coursework demo. The readers are made up.")

if not os.environ.get("GROQ_API_KEY"):
    st.error("Set GROQ_API_KEY to use the demo.")
    st.stop()

with st.form("request"):
    email = st.selectbox("Reader", list(SAMPLE))
    request = st.text_input("What news?", "Latest developments in electric vehicles")
    submitted = st.form_submit_button("Get the briefing", type="primary")

if submitted:
    try:
        with st.spinner("Searching and checking the news"):
            items = make_briefing(request, find_interests(DB, email), GroqModel())
    except ValueError as error:
        st.error(str(error))
        st.stop()
    except groq.APIError:
        st.error("The language model isn't answering. Please try again in a minute.")
        st.stop()
    if not items:
        st.info("Nothing recent was good enough. Try different words.")
    for item in items:
        # Titles and summaries come from the web, so they are shown as plain text.
        st.subheader(item.article.title.replace("[", "(").replace("]", ")"), anchor=False)
        st.text(item.summary)
        st.text(f"{item.article.publisher}, {item.article.published:%d %B %Y}. Picked because: {item.reason}")
        st.link_button("Read the article", item.article.url)
