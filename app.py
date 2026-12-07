import csv
import os
from io import StringIO

import requests
import streamlit as st
from dotenv import load_dotenv


load_dotenv()
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")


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
                    response = requests.post(
                        f"{API_URL}/analyze",
                        json={"text": text},
                        timeout=60,
                    )
                    response.raise_for_status()
                    result = response.json()
                    st.session_state["results"].append(
                        {
                            "Review": text,
                            "Sentiment": result["label"].title(),
                            "Score": result["score"],
                            "Theme": result["theme"],
                        }
                    )
                except requests.ConnectionError:
                    st.session_state["errors"].append(
                        f"Review {number}: Cannot connect to the API. Start it with `uv run fastapi dev api.py`."
                    )
                    break
                except requests.RequestException as exc:
                    detail = "The API could not analyze this review."
                    if exc.response is not None:
                        try:
                            detail = exc.response.json().get("detail", detail)
                        except ValueError:
                            pass
                    st.session_state["errors"].append(f"Review {number}: {detail}")
                except (KeyError, ValueError):
                    st.session_state["errors"].append(
                        f"Review {number}: The API returned an unexpected response."
                    )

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

history = []
try:
    response = requests.get(f"{API_URL}/analyses", timeout=5)
    response.raise_for_status()
    history = response.json()
except requests.RequestException:
    st.caption("Saved analyses are available when the API server is running.")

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
