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

load_dotenv()

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "fm_2.joblib"
SMA_MODEL_PATH = API_DIR / "isolation_forest_SMA.pkl"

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

def on_message(client, userdata, msg, loop):
    if loop is None:
        print("Loop todavía no inicializado!")
        return


    if msg.topic.endswith("/status"):
        data = json.loads(msg.payload.decode())
        print("Mensaje MQTT:", data["status"])
        if data["status"] == "disconnected":
            state.sensors = [sensor for sensor in state.sensors if sensor["id"] != msg.topic.split('/')[1]]
            print(f"Sensor {msg.topic.split('/')[1]} desconectado y removido de la lista")
            return
        else: # when status is connected
            state.sensors.append({
                "id": msg.topic.split('/')[1],
                "nombre": msg.topic.split('/')[1]
            })
            print(f"Sensor {msg.topic.split('/')[1]} conectado y agregado a la lista")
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
    png = plotter.generate_with_matplotlib(sweep,data["center"] ,output_dir="back/src/enacom/api/static/live")

    # enviar al broadcast usando el loop principal
    pred_string = str(pred)
    asyncio.run_coroutine_threadsafe(main.broadcast(pred_string,data, png), state.loop)
