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

# Intentar importar el SDK oficial de Vercel
try:
    from vercel import blob as vercel_blob
    VERCEL_SDK_AVAILABLE = True
except ImportError:
    try:
        from vercel.blob import BlobClient
        VERCEL_SDK_AVAILABLE = True
        vercel_blob = None
    except ImportError:
        VERCEL_SDK_AVAILABLE = False
        BlobClient = None
        vercel_blob = None
        print("⚠️ SDK de Vercel no disponible. Instala con: pip install vercel")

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
async def broadcast(prediction, data: dict,png, conf, sensor_name: str,rule: str):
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
                "confidence": conf,
                "noiseThreshold": data["noise_threshold"],
                "sensor": sensor_name,
                "rule": rule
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
    # Convertir dict a lista de objetos para mantener compatibilidad con el frontend
    return [{"id": sensor_id, "nombre": sensor_name} for sensor_id, sensor_name in state.sensors.items()]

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
        if not VERCEL_SDK_AVAILABLE:
            raise HTTPException(
                status_code=500,
                detail="SDK de Vercel no disponible. Instala con: pip install vercel"
            )
        
        print(f"🔍 Listando archivos de Vercel Blob con prefijo: {prefix}")
        print(f"📋 Parámetros: limit={limit}, cursor={cursor if cursor else 'None'}")
        
        print(f"📞 Llamando a vercel_blob.list_objects con prefix: {prefix}")
        
        # Usar list_objects que es el método correcto del SDK de Vercel
        # El método acepta token como parámetro o lo lee de BLOB_READ_WRITE_TOKEN
        result_cursor = None
        result_has_more = False
        try:
            # list_objects acepta: prefix, limit, cursor, token
            list_params = {
                "prefix": prefix,
                "limit": limit if limit else 100,
                "token": blob_token,  # Pasar el token explícitamente
            }
            
            if cursor:
                list_params["cursor"] = cursor
            
            print(f"📋 Parámetros para list_objects: prefix={prefix}, limit={list_params['limit']}, cursor={cursor if cursor else 'None'}")
            result = vercel_blob.list_objects(**list_params)
            
            # El resultado es un ListBlobResult que tiene 'blobs', 'cursor', 'has_more', 'folders'
            print(f"✅ list_objects() retornó: {type(result)}")
            
            # Extraer cursor y has_more del resultado
            if hasattr(result, 'cursor'):
                result_cursor = result.cursor
            elif isinstance(result, dict) and 'cursor' in result:
                result_cursor = result.get('cursor')
            
            # Verificar si hay más resultados usando has_more
            if hasattr(result, 'has_more'):
                result_has_more = result.has_more
            print(f"📊 has_more: {result_has_more}")
                
        except Exception as e:
            print(f"❌ Error llamando a list_objects: {e}")
            raise
        
        print(f"✅ SDK retornó resultado: {type(result)}")
        
        # ListBlobResult tiene atributos: blobs, cursor, folders, has_more
        blob_list = []
        
        # El resultado es ListBlobResult que tiene 'blobs' (no 'objects')
        if hasattr(result, 'blobs'):
            blob_list = result.blobs
            print(f"📦 Encontrados {len(blob_list)} blobs en result.blobs")
        elif isinstance(result, list):
            blob_list = result
            print(f"📦 Resultado es una lista directa: {len(blob_list)} elementos")
        elif isinstance(result, dict):
            if 'blobs' in result:
                blob_list = result['blobs']
            else:
                blob_list = []
        else:
            blob_list = []
        
        print(f"📦 Blobs encontrados: {len(blob_list)}")
        
        # Transformar la respuesta del SDK a nuestro formato
        # ListBlobItem tiene: pathname, url, download_url, size, uploaded_at
        blobs = []
        for blob_item in blob_list:
            # ListBlobItem tiene atributos: pathname, url, download_url, size, uploaded_at
            if hasattr(blob_item, 'pathname'):
                pathname = blob_item.pathname
                
                # Obtener URL: primero intentar url, luego download_url, finalmente construir desde pathname
                url = getattr(blob_item, 'url', '')
                if not url:
                    url = getattr(blob_item, 'download_url', '')
                if not url:
                    # Construir URL desde pathname si no está disponible
                    url = f"https://eb9olftcclgofpye.public.blob.vercel-storage.com/{pathname}"
                
                # uploaded_at es el nombre correcto (no uploadedAt)
                uploaded_at = getattr(blob_item, 'uploaded_at', '')
                if not uploaded_at:
                    # Fallback por si acaso
                    uploaded_at = getattr(blob_item, 'uploadedAt', '')
                
                size = getattr(blob_item, 'size', 0)
            elif isinstance(blob_item, dict):
                # Si es un diccionario (por si acaso)
                pathname = blob_item.get("pathname", blob_item.get("path", ""))
                url = blob_item.get("url", blob_item.get("download_url", ""))
                if not url and pathname:
                    url = f"https://eb9olftcclgofpye.public.blob.vercel-storage.com/{pathname}"
                uploaded_at = blob_item.get("uploaded_at", blob_item.get("uploadedAt", ""))
                size = blob_item.get("size", 0)
            else:
                # Fallback: tratar como string
                pathname = str(blob_item)
                url = f"https://eb9olftcclgofpye.public.blob.vercel-storage.com/{pathname}"
                uploaded_at = ""
                size = 0
            
            # Convertir uploaded_at a string si es datetime
            if uploaded_at and hasattr(uploaded_at, 'isoformat'):
                uploaded_at = uploaded_at.isoformat()
            elif uploaded_at:
                uploaded_at = str(uploaded_at)
            
            blobs.append({
                "pathname": pathname,
                "size": size,
                "uploadedAt": uploaded_at if uploaded_at else "",
                "url": url
            })
        
        # Obtener el cursor para paginación (si no lo obtuvimos antes)
        if result_cursor is None:
            if hasattr(result, 'cursor'):
                result_cursor = result.cursor
            elif isinstance(result, dict):
                result_cursor = result.get('cursor')
        
        # Determinar hasMore: usar result_has_more o verificar cursor
        final_has_more = result_has_more
        if not final_has_more and result_cursor:
            # Si hay cursor, probablemente hay más resultados
            final_has_more = True
        
        print(f"✅ Retornando {len(blobs)} blobs procesados")
        print(f"📄 Cursor: {result_cursor}")
        print(f"📊 Has more: {final_has_more}")
        
        return {
            "blobs": blobs,
            "cursor": result_cursor,
            "hasMore": final_has_more
        }
        
    except AttributeError as e:
        print(f"❌ Error de atributo en SDK de Vercel: {e}")
        print(f"💡 Puede que el SDK tenga una estructura diferente. Verifica la documentación.")
        raise HTTPException(
            status_code=500,
            detail=f"Error en estructura del SDK de Vercel: {str(e)}"
        )
    except Exception as e:
        error_type = type(e).__name__
        print(f"❌ Error listando archivos de Vercel Blob ({error_type}): {e}")
        import traceback
        print(f"📋 Traceback: {traceback.format_exc()}")
        
        # Si el error menciona token o autenticación
        if 'token' in str(e).lower() or 'auth' in str(e).lower() or '401' in str(e):
            raise HTTPException(
                status_code=401,
                detail=f"Error de autenticación con Vercel Blob: {str(e)}"
            )
        
        raise HTTPException(
            status_code=500,
            detail=f"Error listando archivos de Vercel Blob: {str(e)}"
        )