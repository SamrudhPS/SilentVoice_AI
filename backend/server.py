"""SignBridge FastAPI — pretrained MediaPipe gestures + landmark fallback."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from describe import describe_scene
from gesture_map import CLASSES, classify_prediction
from groq_client import GroqAPIError, GroqConfigError, status as groq_status
from llm import glosses_to_sentence
from smoother import GlossSmoother

ROOT = Path(__file__).resolve().parent

app = FastAPI(title="SilentVoice_AI Backend", version="1.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Slightly snappier for pretrained gestures that are already stable
_smoother = GlossSmoother(window=5, majority=3, min_confidence=0.5)


class HandIn(BaseModel):
    handedness: str
    landmarks: list[list[float]]


class GestureIn(BaseModel):
    handedness: str = "Right"
    name: str = "None"
    score: float = 0.0


class PredictIn(BaseModel):
    hands: list[HandIn] = Field(default_factory=list)
    gestures: list[GestureIn] = Field(default_factory=list)


class SentenceIn(BaseModel):
    glosses: list[str] = Field(default_factory=list)


class DescribeIn(BaseModel):
    image_base64: str = ""


@app.get("/health")
def health():
    return {
        "status": "ok",
        "classes": list(CLASSES),
        "model_loaded": True,
        "classifier": "mediapipe_gesture_recognizer+geometry",
        "ai": groq_status(),
        "version": "1.2.0",
    }


@app.post("/predict")
def predict(body: PredictIn):
    try:
        if not body.hands:
            return _smoother.update("NEUTRAL", 1.0)

        hands = [h.model_dump() for h in body.hands]
        gestures = [g.model_dump() for g in body.gestures]

        for h in hands:
            lm = h.get("landmarks") or []
            if len(lm) != 21:
                raise HTTPException(
                    status_code=400, detail="Each hand needs 21 landmarks"
                )
            if h.get("handedness") not in ("Left", "Right"):
                raise HTTPException(
                    status_code=400, detail="handedness must be Left or Right"
                )

        word, confidence = classify_prediction(hands, gestures)
        return _smoother.update(word, confidence)
    except HTTPException:
        raise
    except Exception as exc:
        return {
            "word": "NEUTRAL",
            "confidence": 0.0,
            "emit": False,
            "stable_word": None,
            "error": str(exc),
        }


@app.post("/predict/reset")
def predict_reset():
    _smoother.reset()
    return {"status": "ok", "reset": True}


@app.post("/sentence")
def sentence(body: SentenceIn):
    try:
        return {
            "sentence": glosses_to_sentence(body.glosses),
            "provider": "groq",
        }
    except GroqConfigError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "groq_not_configured", "message": str(exc)},
        ) from exc
    except GroqAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "groq_api_error", "message": str(exc)},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "ai_error", "message": "Sentence generation failed."},
        ) from exc


@app.post("/describe")
def describe(body: DescribeIn):
    try:
        return describe_scene(body.image_base64)
    except GroqConfigError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "groq_not_configured", "message": str(exc)},
        ) from exc
    except GroqAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "groq_api_error", "message": str(exc)},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "ai_error", "message": "Scene description failed."},
        ) from exc
