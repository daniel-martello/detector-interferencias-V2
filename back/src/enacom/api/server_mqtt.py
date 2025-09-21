import os
import asyncio
import json
import time
from pathlib import Path
import paho.mqtt.client as mqtt
import back.src.enacom.api.main as main
import joblib
import numpy as np
from back.src.enacom.utils.plot import Plot
from back.src.enacom.data_classes.sweep import get_sweep_from_json


API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "if_model.pkl"
SMA_MODEL_PATH = API_DIR / "isolation_forest_SMA.pkl"

# Cargar modelos (errores claros si faltan)
fm_model = joblib.load(IF_MODEL_PATH)
sma_model = joblib.load(SMA_MODEL_PATH)

plotter = Plot()

client = None

def start_mqtt():
    global client
    while main.loop is None:
        print("Esperando loop...")
        time.sleep(0.1)
    print("Loop disponible en start_mqtt:", loop)
    client = mqtt.Client()
    MQTT_USER = os.getenv("MQTT_USER")
    MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
    MQTT_HOST = os.getenv("MQTT_HOST")
    MQTT_PORT = int(os.getenv("MQTT_PORT", 8883))
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.tls_set()
    client.on_connect = on_connect
    client.on_message = lambda c, u, m: on_message(c, u, m, )
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_start()


def on_connect(client, userdata, flags, rc, properties=None):
    print("Conectado al broker", rc)
    client.subscribe("enacom/+/spectrum")

def on_message(client, userdata, msg, *_):
    if main.loop is None:
        print("Loop todavía no inicializado!")
        return
    data = json.loads(msg.payload.decode())
    print("Mensaje MQTT:", data["mode"], len(data["freqs"]), "puntos", data["freqs"][:3], "...", data["powers"][:3], "...")

    arr = np.array(data["powers"]).reshape(1, -1)

    if data["mode"] == "FM":
        pred = fm_model.predict(arr)[0]
    elif data["mode"] == "SMA":
        pred = sma_model.predict(arr)[0]
    else:
        pred = -1

    print(f"Predicción: {pred}")
    # predecir...
    sweep =get_sweep_from_json(data)
    png = plotter.generate_with_matplotlib(sweep,data["center"] ,output_dir="src/enacom/api/static/live")

    # enviar al broadcast usando el loop principal
    asyncio.run_coroutine_threadsafe(main.broadcast(main.clients, data, png), main.loop)
