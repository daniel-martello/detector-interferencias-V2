import datetime
import os
import asyncio
import json
from pathlib import Path
import paho.mqtt.client as mqtt

import back.src.enacom.api.main as main
import back.src.enacom.api.state as state
import joblib
import numpy as np
from back.src.enacom.utils.plot import Plot
from back.src.enacom.data_classes.sweep import get_sweep_from_json
from dotenv import load_dotenv

from back.src.enacom.utils.uplod_drive import upload_to_drive

load_dotenv()

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "fm_2.joblib"
SMA_MODEL_PATH = API_DIR / "sma_2.joblib"
FM_RANGE_PATH = API_DIR / "fm_score_range.pkl"
SMA_RANGE_PATH = API_DIR / "sma_score_range.pkl"

# Cargar modelos (errores claros si faltan)
fm_model = joblib.load(IF_MODEL_PATH)
sma_model = joblib.load(SMA_MODEL_PATH)

plotter = Plot()

client = None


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

    print("Sensores conectados:", state.sensors)
    print("hostname:",MQTT_HOST)


def on_connect(client, userdata, flags, rc, properties=None):
    print("Conectado al broker", rc)
    client.subscribe("enacom/+/spectrum")
    client.subscribe("enacom/+/status")
    client.publish("enacom/control", json.dumps({"action": "request_info"}))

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


    if msg.topic.endswith("/status"):
        data = json.loads(msg.payload.decode())
        print("Mensaje MQTT:", data["status"])
        if data["status"] == "disconnected":
            state.sensors = [sensor for sensor in state.sensors if sensor["id"] != data["id"]]
            print(f"Sensor {data['id']} desconectado y removido de la lista")
            return
        else: # when status is connected
            state.sensors.append({
                "id": data["id"],
                "nombre": data["name"]
            })
            print(f"Sensor {data['id']} ({data['name']}) conectado y agregado a la lista")
            return


    data = json.loads(msg.payload.decode())
    print("Mensaje MQTT:", data["mode"], len(data["freqs"]), "puntos", data["freqs"][:3], "...", data["powers"][:3], "...")

    arr = np.array(data["powers"]).reshape(1, -1)

    FM_RANGE = joblib.load(FM_RANGE_PATH)
    SMA_RANGE = joblib.load(SMA_RANGE_PATH)
    print("FM RANGE:", FM_RANGE)
    if data["mode"] == "FM":
        pred = fm_model.predict(arr)[0]
        conf = fm_model.decision_function(arr)[0]
        confidence = compute_confidence(conf, pred, *FM_RANGE)

    elif data["mode"] == "SMA":
        pred = sma_model.predict(arr)[0]
        conf = sma_model.decision_function(arr)[0]
        confidence = compute_confidence(conf, pred, *SMA_RANGE)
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
        upload_to_drive(png, data["mode"], metadata)
    # enviar al broadcast usando el loop principal
    pred_string = str(pred)
    asyncio.run_coroutine_threadsafe(main.broadcast(pred_string,data, png, conf), state.loop)
