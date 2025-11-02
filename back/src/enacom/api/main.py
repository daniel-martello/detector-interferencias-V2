import threading
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.staticfiles import StaticFiles
import asyncio
import os
import back.src.enacom.api.state as state
from pathlib import Path
from starlette.middleware.cors import CORSMiddleware
import json
from math import exp
import requests
from typing import Optional

from back.src.enacom.api import server_mqtt
from dotenv import load_dotenv

load_dotenv()

# cargar modelo entrenado al inicio


#loop = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    state.loop = asyncio.get_running_loop()
    print("Lifespan iniciado, loop capturado:", state.loop)

    # levantar MQTT en thread aparte
    t = threading.Thread(target=server_mqtt.start_mqtt, daemon=True)
    t.start()

    yield
    print("Lifespan terminado")


app = FastAPI(lifespan=lifespan)

API_DIR = Path(__file__).resolve().parent                # .../back/src/enacom/api
STATIC_DIR = API_DIR / "static"
ANOMALIES_DIR = STATIC_DIR / "anomalies"
PLOTS_DIR = STATIC_DIR / "plots"
LIVE_DIR = STATIC_DIR / "live"

app.mount("/static/anomalies", StaticFiles(directory=str(ANOMALIES_DIR)), name="anomalies")
app.mount("/static/plots",     StaticFiles(directory=str(PLOTS_DIR)),     name="plots")
app.mount("/static/live",      StaticFiles(directory=str(LIVE_DIR)),      name="live")


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://tesis-enacom.vercel.app/"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#clients = []

@app.post("/device/config")
async def update_config(config: dict):
    """
    Recibe un JSON con la configuración de la antena
    y lo publica al broker MQTT para que la antena lo reciba.
    """
    try:
        selected_sensors = config.get("selectedSensors", [])
        
        if not selected_sensors:
            return {"success": False, "message": "No se seleccionaron sensores"}
        
        # Enviar configuración a cada sensor seleccionado
        for sensor_id in selected_sensors:
            topic = f"enacom/{sensor_id}/config"
            payload = json.dumps(config)
            server_mqtt.client.publish(topic, payload)
            print(f"Configuración enviada a {sensor_id}: {config}")

        return {"success": True, "message": f"Configuración enviada a {len(selected_sensors)} sensores"}
    except Exception as e:
        return {"success": False, "message": f"Error enviando config: {str(e)}"}


@app.post("/device/start")
async def start_device(request: dict):
    """
    Inicia los sensores seleccionados
    """
    try:
        selected_sensors = request.get("selectedSensors", [])
        
        if not selected_sensors:
            return {"success": False, "message": "No se seleccionaron sensores"}
        
        # Enviar comando start a cada sensor seleccionado
        for sensor_id in selected_sensors:
            topic = f"enacom/{sensor_id}/control"
            payload = json.dumps({"action": "start"})
            server_mqtt.client.publish(topic, payload)
            print(f"Comando START enviado a {sensor_id}")

        return {"success": True, "message": f"Comando START enviado a {len(selected_sensors)} sensores"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.post("/device/stop")
async def stop_device(request: dict):
    """
    Detiene los sensores seleccionados
    """
    try:
        selected_sensors = request.get("selectedSensors", [])
        
        if not selected_sensors:
            return {"success": False, "message": "No se seleccionaron sensores"}
        
        # Enviar comando stop a cada sensor seleccionado
        for sensor_id in selected_sensors:
            topic = f"enacom/{sensor_id}/control"
            payload = json.dumps({"action": "stop"})
            server_mqtt.client.publish(topic, payload)
            print(f"Comando STOP enviado a {sensor_id}")

        return {"success": True, "message": f"Comando STOP enviado a {len(selected_sensors)} sensores"}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    print("llego")
    await websocket.accept()
    print("se acepto")
    state.clients.append(websocket)
    print("clients:", state.clients)
    files = [f.name for f in LIVE_DIR.glob("*.png")]
    print("Archivos actuales en LIVE_DIR:", files)
    try:
        while True:
            await websocket.receive_text()  #asyncio.sleep(1)
    except WebSocketDisconnect:
        state.clients.remove(websocket)
        for file in LIVE_DIR.glob("*.png"):
            try:
                file.unlink()
            except Exception as e:
                print(f"Error borrando {file}: {e}")

# Función para enviar datos a todos los clientes conectados
async def broadcast(prediction, data: dict,png, conf):
    #global clients
    print("Entrando a broadcast, clients:", state.clients)
    living_clients = []
    for ws in state.clients:
        try:
            json = {
                "mode": data["mode"],
                "timestamp": data["timestamp"],
                "png": png,
                "center": data["center"],
                "prediction": prediction,
                "confidence": conf
            }
            print("enviado a cliente:", ws)
            await ws.send_json(json)
            living_clients.append(ws)
        except Exception as e:
            print(f"Error enviando a cliente {ws}: {e}")

    state.clients[:] = living_clients

@app.get("/history/anomalies")
def list_anomaly_plots():
    directory = ANOMALIES_DIR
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
    directory = PLOTS_DIR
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

@app.get("/sensors")
def list_sensors():
    """Obtener lista de todos los sensores conectados"""
    return state.sensors

@app.get("/api/vercel-blob/list")
async def list_vercel_blob_files(
    prefix: str = Query(..., description="Prefijo para filtrar archivos (ej: 'Anomalia/', 'Normal/')"),
    limit: int = Query(100, description="Cantidad máxima de archivos a retornar"),
    cursor: Optional[str] = Query(None, description="Cursor para paginación")
):
    """
    Endpoint para listar archivos de Vercel Blob Storage.
    El token está seguro en el servidor, no se expone al cliente.
    """
    blob_token = os.getenv("SWEEPS_READ_WRITE_TOKEN")
    
    if not blob_token:
        raise HTTPException(
            status_code=500,
            detail="Vercel Blob token no configurado (SWEEPS_READ_WRITE_TOKEN)"
        )
    
    try:
        # URL de la API de Vercel Blob para listar archivos
        # La API de Vercel Blob usa el formato: https://{account}.r2.cloudflarestorage.com
        # Pero también se puede usar la API REST de Vercel directamente
        # Intentamos con la API REST de Vercel Blob
        api_url = "https://vercel.com/api/storage/blob/list"
        
        # Preparar body en formato JSON para POST (algunas APIs de Vercel usan POST)
        # O parámetros para GET
        payload = {
            "prefix": prefix,
            "limit": limit,
        }
        
        if cursor:
            payload["cursor"] = cursor
        
        headers = {
            "Authorization": f"Bearer {blob_token}",
            "Content-Type": "application/json",
        }
        
        # Intentar primero con GET
        response = requests.get(
            api_url, 
            params=payload if not cursor else {**payload, "cursor": cursor}, 
            headers=headers, 
            timeout=30
        )
        
        # Si GET falla, intentar con POST
        if response.status_code in [404, 405]:
            response = requests.post(
                api_url,
                json=payload,
                headers=headers,
                timeout=30
            )
        
        if response.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail="Token de Vercel Blob inválido o sin permisos"
            )
        
        if response.status_code == 404:
            # Si no hay archivos, retornar lista vacía
            return {
                "blobs": [],
                "cursor": None,
                "hasMore": False
            }
        
        response.raise_for_status()
        data = response.json()
        
        # Transformar la respuesta para que sea consistente
        blobs = []
        for blob in data.get("blobs", []):
            blobs.append({
                "pathname": blob.get("pathname", ""),
                "size": blob.get("size", 0),
                "uploadedAt": blob.get("uploadedAt", ""),
                "url": blob.get("url", "")
            })
        
        return {
            "blobs": blobs,
            "cursor": data.get("cursor"),
            "hasMore": bool(data.get("cursor") and len(blobs) == limit)
        }
        
    except requests.exceptions.RequestException as e:
        print(f"Error conectando a Vercel Blob API: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response status: {e.response.status_code}")
            print(f"Response text: {e.response.text}")
        raise HTTPException(
            status_code=502,
            detail=f"Error conectando a Vercel Blob: {str(e)}"
        )
    except Exception as e:
        print(f"Error inesperado listando archivos de Vercel Blob: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error interno: {str(e)}"
        )