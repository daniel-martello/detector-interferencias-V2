import threading
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
import asyncio
import os
from pathlib import Path
from starlette.middleware.cors import CORSMiddleware
import json
from src.enacom.api import server_mqtt

# cargar modelo entrenado al inicio
#model = joblib.load("if_model.pkl")
#sma_model = joblib.load("isolation_forest_SMA.pkl")



loop = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global loop
    loop = asyncio.get_running_loop()
    print("Lifespan iniciado, loop capturado:", loop)

    # levantar MQTT en thread aparte
    t = threading.Thread(target=server_mqtt.start_mqtt, args=(loop,), daemon=True)
    t.start()

    yield
    print("Lifespan terminado")


app = FastAPI(lifespan=lifespan)

app.mount("/static/anomalies", StaticFiles(directory="src/enacom/api/static/anomalies"), name="anomalies")
app.mount("/static/plots", StaticFiles(directory="src/enacom/api/static/plots"), name="plots")
app.mount("/static/live", StaticFiles(directory="src/enacom/api/static/live"), name="live")


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

clients = []

@app.post("/device/config")
async def update_config(config: dict):
    """
       Recibe un JSON con la configuración de la antena
       y lo publica al broker MQTT para que la antena lo reciba.
       """
    try:
        # Publicar al tópico MQTT que escuche la antena
        topic = "antenna/config"
        payload = json.dumps(config)

        server_mqtt.client.publish(topic, payload)

        return {"success": True, "message": "Configuración enviada a la antena"}
    except Exception as e:
        return {"success": False, "message": f"Error enviando config: {str(e)}"}


@app.post("/device/start")
async def start_device():
    try:
        topic = "antenna/control"
        payload = json.dumps({"action": "start"})
        server_mqtt.client.publish(topic, payload)
        return {"success": True, "message": "Comando START enviado"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/device/stop")
async def stop_device():
    try:
        topic = "antenna/control"
        payload = json.dumps({"action": "stop"})
        server_mqtt.client.publish(topic, payload)
        return {"success": True, "message": "Comando STOP enviado"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    print("llego")
    await websocket.accept()
    print("se acepto")
    clients.append(websocket)
    try:
        while True:
            # No esperamos mensajes, solo mantenemos viva la conexión
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        clients.remove(websocket)

# Función para enviar datos a todos los clientes conectados
async def broadcast(clients,data: dict,png):
    living_clients = []
    for ws in clients:
        try:
            json = {
                "mode": data["mode"],
                "timestamp": data["timestamp"],
                "png": png,
                "center": data["center"],
            }
            print("enviado a cliente:", ws)
            await ws.send_json(json)
            living_clients.append(ws)
        except:
            pass  # si falla un cliente, lo descartamos
    clients[:] = living_clients

@app.get("/history/anomalies")
def list_anomaly_plots():
    directory = Path("src/enacom/api/static/anomalies")
    if not directory.exists():
        return []

    files = sorted(directory.glob("*.png"), key=os.path.getmtime, reverse=True)
    data = []

    for f in files:
        filename = f.name
        # Parsear mode y timestamp desde el nombre
        try:
            parts = filename.split("_sweep_")
            mode = parts[0]
            timestamp_str = parts[1].replace(".png", "")
            timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S").isoformat()
        except Exception:
            mode = "unknown"
            timestamp = datetime.fromtimestamp(f.stat().st_mtime).isoformat()

        data.append({
            "file": f"static/anomalies/{filename}",
            "mode": mode,
            "timestamp": timestamp
        })

    return data

@app.get("/history/plots")
def list_all_plots():
    directory = Path("src/enacom/api/static/plots")
    print(directory)
    if not directory.exists():
        return []

    files = sorted(directory.glob("*.png"), key=os.path.getmtime, reverse=True)
    data = []

    for f in files:
        filename = f.name
        # Parsear mode y timestamp desde el nombre
        try:
            parts = filename.split("_sweep_")
            mode = parts[0]
            timestamp_str = parts[1].replace(".png", "")
            timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S").isoformat()
        except Exception:
            mode = "unknown"
            timestamp = datetime.fromtimestamp(f.stat().st_mtime).isoformat()

        data.append({
            "file": f"static/plots/{filename}",
            "mode": mode,
            "timestamp": timestamp
        })

    return data