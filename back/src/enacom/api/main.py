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
        if not VERCEL_SDK_AVAILABLE:
            raise HTTPException(
                status_code=500,
                detail="SDK de Vercel no disponible. Instala con: pip install vercel"
            )
        
        print(f"🔍 Listando archivos de Vercel Blob con prefijo: {prefix}")
        print(f"📋 Parámetros: limit={limit}, cursor={cursor if cursor else 'None'}")
        
        # Usar el SDK oficial de Vercel para listar archivos
        # Configurar el token en la variable de entorno que el SDK espera
        os.environ['BLOB_READ_WRITE_TOKEN'] = blob_token
        
        # El SDK de Vercel usa blob.list_files() según la documentación
        list_options = {
            "prefix": prefix,
        }
        
        # Algunos SDKs pueden no soportar limit y cursor, los intentamos si están disponibles
        try:
            if limit:
                list_options["limit"] = limit
            if cursor:
                list_options["cursor"] = cursor
        except:
            pass  # Si no soporta estos parámetros, los ignoramos
        
        print(f"📞 Llamando a vercel_blob.list_files con prefix: {prefix}")
        
        # Intentar con list_files primero (método documentado)
        # Nota: list_files puede retornar directamente una lista
        result_cursor = None
        try:
            # list_files puede no soportar limit y cursor, así que los usamos solo si funcionan
            try:
                files = vercel_blob.list_files(prefix=prefix, limit=limit, cursor=cursor)
            except TypeError:
                # Si no acepta limit/cursor, llamarlo solo con prefix
                print("⚠️ list_files no acepta limit/cursor, usando solo prefix")
                files = vercel_blob.list_files(prefix=prefix)
            
            # list_files retorna directamente una lista de archivos
            # Aplicar límite manualmente si es necesario
            if limit and isinstance(files, list) and len(files) > limit:
                files = files[:limit]
            
            result = files
            print(f"✅ list_files() retornó {len(files) if isinstance(files, list) else 'N/A'} archivos")
        except AttributeError:
            # Si no existe list_files, intentar con list
            print("⚠️ list_files no disponible, intentando con list()")
            list_params = {"prefix": prefix}
            if limit:
                list_params["limit"] = limit
            if cursor:
                list_params["cursor"] = cursor
            result = vercel_blob.list(**list_params)
            # Intentar extraer cursor del resultado si está disponible
            if hasattr(result, 'cursor'):
                result_cursor = result.cursor
            elif isinstance(result, dict) and 'cursor' in result:
                result_cursor = result.get('cursor')
        
        print(f"✅ SDK retornó resultado: {type(result)}")
        
        # El resultado puede ser:
        # 1. Una lista directa (caso más común con list_files)
        # 2. Un objeto con atributo 'blobs'
        # 3. Un diccionario con clave 'blobs'
        blob_list = []
        
        if isinstance(result, list):
            blob_list = result
        elif hasattr(result, 'blobs'):
            blob_list = result.blobs
        elif isinstance(result, dict):
            if 'blobs' in result:
                blob_list = result['blobs']
            else:
                # Si es un dict pero no tiene 'blobs', tratar como un solo blob
                blob_list = [result] if result else []
        elif hasattr(result, '__iter__') and not isinstance(result, (str, dict)):
            blob_list = list(result)
        elif result:
            blob_list = [result]
        else:
            blob_list = []
        
        print(f"📦 Blobs encontrados: {len(blob_list)}")
        
        # Transformar la respuesta del SDK a nuestro formato
        blobs = []
        for blob_item in blob_list:
            # El SDK puede retornar objetos, diccionarios o strings
            if isinstance(blob_item, dict):
                pathname = blob_item.get("pathname", blob_item.get("path", ""))
                url = blob_item.get("url", blob_item.get("downloadUrl", ""))
                uploaded_at = blob_item.get("uploadedAt", blob_item.get("uploaded", ""))
                size = blob_item.get("size", 0)
            elif hasattr(blob_item, 'pathname'):
                # Es un objeto con atributos
                pathname = getattr(blob_item, 'pathname', '')
                url = getattr(blob_item, 'url', '')
                uploaded_at = getattr(blob_item, 'uploadedAt', '')
                size = getattr(blob_item, 'size', 0)
            else:
                # Es un string (pathname)
                pathname = str(blob_item)
                url = ""
                uploaded_at = ""
                size = 0
            
            # Si no hay URL pero sí pathname, construir la URL completa
            if pathname and not url:
                url = f"https://eb9olftcclgofpye.public.blob.vercel-storage.com/{pathname}"
            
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
        
        print(f"✅ Retornando {len(blobs)} blobs procesados")
        print(f"📄 Cursor: {result_cursor}")
        
        return {
            "blobs": blobs,
            "cursor": result_cursor,
            "hasMore": bool(result_cursor and len(blobs) == limit)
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