import datetime
import os
import asyncio
import json
from pathlib import Path
import paho.mqtt.client as mqtt
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import back.src.enacom.api.main as main
import back.src.enacom.api.state as state
import joblib
import numpy as np
from back.src.enacom.utils.plot import Plot
from back.src.enacom.data_classes.sweep import get_sweep_from_json
from dotenv import load_dotenv

load_dotenv()

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "fm_2.joblib"
SMA_MODEL_PATH = API_DIR / "isolation_forest_SMA.pkl"
FM_RANGE_PATH = API_DIR / "fm_score_range.pkl"

# Cargar modelos (errores claros si faltan)
fm_model = joblib.load(IF_MODEL_PATH)
sma_model = joblib.load(SMA_MODEL_PATH)

plotter = Plot()

client = None

BASE_DIR = Path(__file__).resolve().parents[4]  # sube desde api/main.py hasta tesis-enacom/
SERVICE_ACCOUNT_FILE = BASE_DIR / "encaom-anomaly-detector-b0a47bb6bc26.json"
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER_ID = "1B3KH7Mz0FWfCjR3uf_V12wGztN-K0eVE"

creds = service_account.Credentials.from_service_account_file(
    str(SERVICE_ACCOUNT_FILE),
    scopes=SCOPES
)
drive_service = build("drive", "v3", credentials=creds)

def upload_to_drive(file_path, metadata=None):
    """Sube el archivo dado a la carpeta Drive configurada."""
    file_name = Path(file_path).name
    ts = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    drive_name = f"{ts}_{file_name}"

    description = json.dumps(metadata, indent=2) if metadata else None
    file_metadata = {
        "name": drive_name,
        "parents": [FOLDER_ID],
        "description": description
    }

    media = MediaFileUpload(file_path, resumable=True)
    file = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink"
    ).execute()

    print(f"Archivo subido a Drive: {file['webViewLink']}")
    return file["webViewLink"]

def start_mqtt():
    global client
    print("Loop disponible en start_mqtt:", state.loop)
    client = mqtt.Client()
    MQTT_USER = os.getenv("MQTT_USER")
    MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
    MQTT_HOST = os.getenv("MQTT_HOST")
    MQTT_PORT = int(os.getenv("MQTT_PORT", 8883))
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.tls_set()
    client.on_connect = on_connect
    client.on_message = lambda c, u, m: on_message(c, u, m, state.loop)
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_start()


def on_connect(client, userdata, flags, rc, properties=None):
    print("Conectado al broker", rc)
    client.subscribe("enacom/+/spectrum")

def compute_confidence(conf, pred, min_score=-0.1, max_score=0.1):
    """
    Devuelve un valor de confianza entre 0 y 100.
    conf: valor del decision_function
    pred: -1 (anomalía) o 1 (normal)
    min_score / max_score: rango esperado del modelo
    """

    # Escalar a 0–1
    conf_scaled = (conf - min_score) / (max_score - min_score)
    conf_scaled = np.clip(conf_scaled, 0, 1)

    if pred == -1:
        conf_scaled = 1 - conf_scaled

    return round(conf_scaled * 100, 2)
def on_message(client, userdata, msg, loop):
    if loop is None:
        print("Loop todavía no inicializado!")
        return
    data = json.loads(msg.payload.decode())
    print("Mensaje MQTT:", data["mode"], len(data["freqs"]), "puntos", data["freqs"][:3], "...", data["powers"][:3], "...")

    arr = np.array(data["powers"]).reshape(1, -1)

    FM_RANGE = joblib.load(FM_RANGE_PATH)
    print("FM RANGE:", FM_RANGE)
    if data["mode"] == "FM":
        pred = fm_model.predict(arr)[0]
        conf = fm_model.decision_function(arr)[0]
        confidence = compute_confidence(conf, pred, *FM_RANGE)

    elif data["mode"] == "SMA":
        pred = sma_model.predict(arr)[0]
        conf = sma_model.decision_function(arr)[0]
        confidence = compute_confidence(conf, pred, *FM_RANGE)
    else:
        pred, conf = -1, 0

    print(f"Predicción: {pred}")
    print(f"Confianza: {confidence}")
    # predecir...
    sweep =get_sweep_from_json(data)

    png = plotter.generate_with_matplotlib(sweep,data["center"] ,output_dir="back/src/enacom/api/static/live")
    if pred == -1:
        # Subir el PNG a Google Drive
        metadata = {
            "mode": data["mode"],
            "center": data.get("center"),
            "confidence": confidence,
            "timestamp": datetime.datetime.utcnow().isoformat(),
        }
        upload_to_drive(png, metadata)
    # enviar al broadcast usando el loop principal
    pred_string = str(pred)
    asyncio.run_coroutine_threadsafe(main.broadcast(pred_string,data, png, conf), state.loop)
