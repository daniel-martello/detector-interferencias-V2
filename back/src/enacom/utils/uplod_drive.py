import json
from pathlib import Path
import datetime

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

BASE_DIR = Path(__file__).resolve().parents[4]  # sube desde api/main.py hasta tesis-enacom/
CLIENT_SECRET_FILE = BASE_DIR / "client_secret_1087267508609-c8dt87e09dgm3pkeos4tsr4m3qsmbt7b.apps.googleusercontent.com.json"
TOKEN_FILE = BASE_DIR / "token.json"
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER_ID = "1B3KH7Mz0FWfCjR3uf_V12wGztN-K0eVE"
API_DIR = Path(__file__).resolve().parents[1]
STATIC_LIVE_DIR = API_DIR / "api" / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)
# === AUTENTICACIÓN CON TOKEN PERSISTENTE ===
def get_drive_service():
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
        print("🔐 Credenciales guardadas en token.json")

    drive_service = build("drive", "v3", credentials=creds)
    return drive_service

def get_or_create_folder(service, name, parent_id=None):
    query = f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder'"
    if parent_id:
        query += f" and '{parent_id}' in parents"
    results = service.files().list(q=query, spaces='drive', fields="files(id, name)").execute()
    folders = results.get('files', [])
    if folders:
        return folders[0]['id']

    metadata = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        metadata["parents"] = [parent_id]
    folder = service.files().create(body=metadata, fields="id").execute()
    print(f"📁 Carpeta creada: {name} ({folder['id']})")
    return folder["id"]

def upload_to_drive(file_path, mode, pred, metadata=None, file_type="imagenes"):
    """
    Sube un archivo a Google Drive con la estructura: Anomalia/Normal -> imagenes/txt -> fecha -> modo
    
    Args:
        file_path: Ruta del archivo a subir
        mode: Modo del sweep (FM, SMA, etc.)
        pred: Predicción ("Anomalia" o "Normal")
        metadata: Metadatos adicionales para el archivo
        file_type: Tipo de archivo ("imagenes" o "txt")
    """
    drive_service = get_drive_service()

    file_path = STATIC_LIVE_DIR / file_path if not Path(file_path).is_absolute() else Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"❌ Archivo no encontrado: {file_path}")

    file_name = file_path.name
    ts = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    drive_name = f"{ts}_{file_name}"
    
    # Estructura: Anomalia/Normal -> imagenes/txt -> fecha -> modo
    if pred == "Anomalia":
        pred_folder_id = get_or_create_folder(drive_service, "Anomalia", FOLDER_ID)
    else:
        pred_folder_id = get_or_create_folder(drive_service, "Normal", FOLDER_ID)
    
    # Crear carpeta imagenes o txt dentro de Anomalia/Normal
    file_type_folder_id = get_or_create_folder(drive_service, file_type, pred_folder_id)
    
    # Crear carpeta de fecha dentro de imagenes/txt
    today_str = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    date_folder_id = get_or_create_folder(drive_service, today_str, file_type_folder_id)
    
    # Crear carpeta de modo dentro de fecha
    mode_folder_id = get_or_create_folder(drive_service, mode, date_folder_id)

    description = json.dumps(metadata, indent=2) if metadata else None
    file_metadata = {
        "name": drive_name,
        "parents": [mode_folder_id],
        "description": description,
    }

    media = MediaFileUpload(str(file_path), resumable=True)
    print(f"📤 Subiendo {file_path.name} a Google Drive: {pred}/{file_type}/{today_str}/{mode}...")
    uploaded = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink"
    ).execute()

    return uploaded["webViewLink"]