import asyncio
import json
import paho.mqtt.client as mqtt
import src.enacom.api.main as main
import joblib
import numpy as np
from src.enacom.utils.plot import Plot
from src.enacom.data_classes.sweep import get_sweep_from_json


fm_model = joblib.load("src/enacom/api/if_model.pkl")
sma_model = joblib.load("src/enacom/api/isolation_forest_SMA.pkl")
plotter = Plot()

client = None

def start_mqtt(loop):
    global client
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = lambda c, u, m: on_message(c, u, m, loop)
    client.connect("localhost", 1883)
    client.loop_start()


def on_connect(client, userdata, flags, rc, properties=None):
    print("Conectado al broker", rc)
    client.subscribe("enacom/+/spectrum")

def on_message(client, userdata, msg, loop):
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
    asyncio.run_coroutine_threadsafe(main.broadcast(main.clients, data, png), loop)
