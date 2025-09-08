import json
import paho.mqtt.client as mqtt
import joblib
import numpy as np
from paho.mqtt.enums import CallbackAPIVersion


BROKER = "localhost"
PORT = 1883

fm_model = joblib.load("if_model.pkl")
sma_model = joblib.load("if_model_SMA.pkl")

def on_connect(client, userdata, flags, rc, properties=None):
    print("Conectado al broker, código:", rc)
    print(client.subscribe("enacom/+/spectrum"))

def on_message(client, userdata, msg):
    data = json.loads(msg.payload.decode())
    print(f"Mensaje recibido en {msg.topic}: {data['mode']} {data['timestamp']}")

    arr = np.array(data["powers"]).reshape(1, -1)

    if data["mode"] == "FM":
        pred = fm_model.predict(arr)[0]
    elif data["mode"] == "SMA":
        pred = sma_model.predict(arr)[0]
    else:
        pred = -1

    print(f"Predicción: {pred}")

client = mqtt.Client(client_id="server-listener", protocol=mqtt.MQTTv311, transport="tcp", userdata=None, callback_api_version=CallbackAPIVersion.VERSION2)
client.on_message = on_message
client.on_connect = on_connect
print(client.connect(BROKER, PORT))

print("Servidor escuchando...")
client.loop_forever()


