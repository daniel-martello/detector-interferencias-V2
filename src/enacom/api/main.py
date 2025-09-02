from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import numpy as np

# cargar modelo entrenado al inicio
model = joblib.load("if_model.pkl")
sma_model = joblib.load("if_model_SMA.pkl")

class Sweep(BaseModel):
    mode: str
    freqs: list[int]
    powers: list[float]
    timestamp: datetime

app = FastAPI()

@app.post("/predict")
def predict(sweep: Sweep):
    mode = sweep.mode
    arr = np.array(sweep.powers).reshape(1, -1)
    pred = handle_prediction(mode,arr)
    return {
        "mode": sweep.mode,
        "prediction": int(pred[0]),
        "timestamp": sweep.timestamp.strftime("%Y-%m-%d:%H-%M")
    }


def handle_prediction(mode, arr):
    if mode == "FM":
        return model.predict(arr)
    elif mode == "SMA":
        return sma_model.predict(arr)
    else:
        raise Exception(f"Invalid mode: {mode}")