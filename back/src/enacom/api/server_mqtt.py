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

from back.src.enacom.prediction_pipeline.orchestrator import PipelineOrchestrator
from back.src.enacom.utils.plot import Plot
from back.src.enacom.data_classes.sweep import get_sweep_from_json
from dotenv import load_dotenv

from back.src.enacom.utils.uplod_drive import upload_to_drive

load_dotenv()

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

orchestrator = PipelineOrchestrator()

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
        return handle_sensor_connection_or_disconnection(msg)

    topic_parts = msg.topic.split("/")
    client_id = topic_parts[1]
    sensor_name = get_sensor_by_id(client_id)
    data = json.loads(msg.payload.decode())
    print("Mensaje MQTT:", data["mode"], len(data["freqs"]), "puntos", data["freqs"][:3], "...", data["powers"][:3], "...")


    pred, confidence, rule = orchestrator.predict(data)
    print("Predicción:", pred)
    print("Regla:", rule)

    png = handle_plot(data)

    if pred != "Piso de ruido":
        handle_upload_to_drive(confidence, data, png, pred)

    asyncio.run_coroutine_threadsafe(main.broadcast(pred,data, png, confidence,sensor_name,rule), state.loop)



def handle_upload_to_drive(confidence, data, png, pred):
    # Preparar metadatos
    metadata = {
        "mode": data["mode"],
        "center": data.get("center"),
        "confidence": confidence,
        "timestamp": datetime.datetime.utcnow().isoformat(),
    }
    
    # Subir la imagen PNG a Google Drive
    upload_to_drive(png, data["mode"], pred, metadata, file_type="imagenes")
    
    # Guardar y subir el archivo TXT
    txt_file = save_txt_file(data, png)
    if txt_file:
        upload_to_drive(txt_file, data["mode"], pred, metadata, file_type="txt")


def handle_plot(data):
    sweep = get_sweep_from_json(data)
    png = plotter.generate_with_matplotlib(sweep, data["center"], output_dir="back/src/enacom/api/static/live")
    return png

def save_txt_file(data, png_path):
    """
    Guarda los datos del espectro en un archivo TXT con formato: frecuencia potencia
    Retorna el nombre del archivo guardado o None si hay error
    """
    try:
        # Generar nombre del archivo TXT basado en el PNG
        png_file = Path(png_path)
        txt_filename = png_file.stem + ".txt"
        txt_path = STATIC_LIVE_DIR / txt_filename
        
        # Escribir los datos en formato: frecuencia potencia
        with open(txt_path, 'w') as f:
            for freq, power in zip(data["freqs"], data["powers"]):
                f.write(f"{freq} {power}\n")
        
        print(f"💾 Archivo TXT guardado: {txt_filename}")
        return txt_filename
    except Exception as e:
        print(f"❌ Error guardando archivo TXT: {e}")
        return None


def handle_sensor_connection_or_disconnection(msg):
    data = json.loads(msg.payload.decode())
    print("Mensaje MQTT:", data["status"])
    if data["status"] == "disconnected":
        state.sensors = [sensor for sensor in state.sensors if sensor["id"] != data["id"]]
        print(f"Sensor {data['id']} desconectado y removido de la lista")
        return
    else:  # when status is connected
        state.sensors.append({
            "id": data["id"],
            "nombre": data["name"]
        })
        print(f"Sensor {data['id']} ({data['name']}) conectado y agregado a la lista")
        return

def get_sensor_by_id(sensor_id):
    for sensor in state.sensors:
        if sensor["id"] == sensor_id:
            return sensor["nombre"]
    return None