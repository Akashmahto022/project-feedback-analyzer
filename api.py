import os
import sqlite3
import time
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, field_validator

from storage import init_db, list_analyses, save_analysis


load_dotenv()

app = FastAPI(title="Project Feedback Analyzer")


class Review(BaseModel):
    text: str = Field(min_length=1)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Review text must not be blank")
        return value


class Analysis(BaseModel):
    label: Literal["positive", "negative", "neutral"]
    score: int = Field(ge=1, le=5)
    theme: str = Field(min_length=1, description="Main topic of the review in one word")


class SavedAnalysis(BaseModel):
    analyzed_at: str
    review: str
    sentiment: Literal["positive", "negative", "neutral"]
    score: int = Field(ge=1, le=5)
    theme: str


@app.post(
    "/analyze",
    response_model=Analysis,
    responses={502: {"description": "Gemini request or response failed"}, 503: {"description": "Gemini is temporarily unavailable or the API key is missing"}},
)
def analyze(review: Review) -> Analysis:
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise HTTPException(status_code=503, detail="Gemini API key is not configured")

    for attempt in range(3):
        try:
            with genai.Client() as client:
                response = client.models.generate_content(
                    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                    contents=(
                        "Analyze the sentiment of this customer review. "
                        "Choose a label of positive, negative, or neutral; "
                        "give a score from 1 (very bad) to 5 (very good); "
                        "and identify its main theme in one word.\n\n"
                        f"Review: {review.text}"
                    ),
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=Analysis,
                    ),
                )
            if response.parsed is None:
                raise ValueError("Gemini returned no analysis")
            analysis = Analysis.model_validate(response.parsed)
            init_db()
            save_analysis(review.text, analysis.label, analysis.score, analysis.theme)
            return analysis
        except errors.ServerError as exc:
            if exc.code != 503:
                raise HTTPException(status_code=502, detail="Could not analyze the review") from exc
            if attempt == 2:
                raise HTTPException(
                    status_code=503,
                    detail="Gemini is temporarily busy. Please try again shortly.",
                ) from exc
            time.sleep(2**attempt)
        except sqlite3.Error as exc:
            raise HTTPException(status_code=500, detail="Analysis completed but could not be saved") from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Could not analyze the review") from exc


@app.get("/analyses", response_model=list[SavedAnalysis])
def get_analyses() -> list[dict]:
    try:
        init_db()
        return list_analyses()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail="Could not load saved analyses") from exc
