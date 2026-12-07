# Project Feedback Analyzer

A FastAPI endpoint that uses Gemini to classify a customer review and return its sentiment, a score from 1 to 5, and a one-word theme.

## Run

1. Install dependencies with `uv sync`.
2. Set `GEMINI_API_KEY` in your environment or in a `.env` file. `GOOGLE_API_KEY` also works.
3. Start the API with `uv run fastapi dev api.py`.

Open `http://127.0.0.1:8000/docs` for the interactive API documentation.

To use the Streamlit interface, run `uv run streamlit run app.py`. It analyzes each non-empty line as a separate review and shows the results in a table. The Streamlit app uses the same analysis code directly, so the FastAPI server does not need to be running.

Successful analyses are saved in the local `feedback.db` SQLite file and appear in **Saved analyses** when you reopen the app. You can download the saved records as CSV. Keep this database file if you want to retain your history; local files may not persist on some cloud hosting platforms.

Send a review to `POST /analyze`:

```json
{"text": "The coffee was excellent and the staff were friendly."}
```

The response has this shape:

```json
{"label": "positive", "score": 5, "theme": "service"}
```

The default model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` to use another compatible model.
