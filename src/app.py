import os

import joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Iris API")
_model = None
CLASSES = ["setosa", "versicolor", "virginica"]


class Features(BaseModel):
    features: list[float] = Field(..., min_length=4, max_length=4)


def get_model():
    global _model
    if _model is None:
        _model = joblib.load(os.getenv("MODEL_PATH", "model/model.joblib"))
    return _model


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(body: Features):
    idx = int(get_model().predict([body.features])[0])
    return {"class_id": idx, "class_name": CLASSES[idx]}
