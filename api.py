import os
import time
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, field_validator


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
            return Analysis.model_validate(response.parsed)
        except errors.ServerError as exc:
            if exc.code != 503:
                raise HTTPException(status_code=502, detail="Could not analyze the review") from exc
            if attempt == 2:
                raise HTTPException(
                    status_code=503,
                    detail="Gemini is temporarily busy. Please try again shortly.",
                ) from exc
            time.sleep(2**attempt)
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Could not analyze the review") from exc
