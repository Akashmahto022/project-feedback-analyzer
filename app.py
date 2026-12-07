import csv
import sqlite3
from io import StringIO

import streamlit as st
from fastapi import HTTPException

from api import Review, analyze
from storage import init_db, list_analyses, save_analysis


st.set_page_config(
    page_title="Customer Feedback Analyzer",
    page_icon="📝",
    layout="centered",
)

st.markdown(
    """
    <style>
        .block-container {
            max-width: 850px;
            padding-top: 3rem;
        }
        h1 { letter-spacing: -0.025em; }
        div[data-testid="stTextArea"] textarea { min-height: 180px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📝 Customer Feedback Analyzer")
st.write("Paste your customer reviews below, one review per line.")
init_db()

with st.form("reviews_form"):
    reviews_text = st.text_area(
        "Reviews",
        placeholder=(
            "Hey! Write here you reivew"
        ),
        height=180,
    )
    submitted = st.form_submit_button("Analyze", type="primary")

if submitted:
    reviews = [line.strip() for line in reviews_text.splitlines() if line.strip()]
    st.session_state["results"] = []
    st.session_state["errors"] = []

    if not reviews:
        st.warning("Enter at least one review to analyze.")
    else:
        with st.spinner(f"Analyzing {len(reviews)} review(s)..."):
            for number, text in enumerate(reviews, start=1):
                try:
                    result = analyze(Review(text=text))
                    st.session_state["results"].append(
                        {
                            "Review": text,
                            "Sentiment": result.label.title(),
                            "Score": result.score,
                            "Theme": result.theme,
                        }
                    )
                    try:
                        save_analysis(text, result.label, result.score, result.theme)
                    except sqlite3.Error:
                        st.session_state["errors"].append(
                            f"Review {number}: analyzed, but could not be saved."
                        )
                except HTTPException as exc:
                    st.session_state["errors"].append(f"Review {number}: {exc.detail}")

if st.session_state.get("results"):
    results = st.session_state["results"]
    st.subheader("Analysis results")

    positive = sum(item["Sentiment"] == "Positive" for item in results)
    negative = sum(item["Sentiment"] == "Negative" for item in results)
    average_score = sum(item["Score"] for item in results) / len(results)

    col1, col2, col3 = st.columns(3)
    col1.metric("Positive", positive)
    col2.metric("Negative", negative)
    col3.metric("Average score", f"{average_score:.1f} / 5")

    st.dataframe(results, hide_index=True, width="stretch")

for error in st.session_state.get("errors", []):
    st.error(error)

history = list_analyses()
if history:
    with st.expander(f"Saved analyses ({len(history)})"):
        st.dataframe(history, hide_index=True, width="stretch")

        csv_file = StringIO()
        writer = csv.DictWriter(csv_file, fieldnames=history[0].keys())
        writer.writeheader()
        writer.writerows(history)
        st.download_button(
            "Download CSV",
            data=csv_file.getvalue(),
            file_name="feedback_analyses.csv",
            mime="text/csv",
        )
