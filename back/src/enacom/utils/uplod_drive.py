import json
from datetime import datetime
from pathlib import Path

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
print(API_DIR)
STATIC_LIVE_DIR = API_DIR / "api" / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)
# === AUTENTICACIÓN CON TOKEN PERSISTENTE ===
def get_drive_service():
    """Devuelve un servicio de Google Drive autenticado con token persistente."""
    creds = None

    # Si ya existe token.json, se carga
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    # Si no hay credenciales o están vencidas, renovar o crear nuevas
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        # Guardar credenciales
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
        print("🔐 Credenciales guardadas en token.json")

    # Crear servicio de Drive
    drive_service = build("drive", "v3", credentials=creds)
    return drive_service

# === FUNCIÓN PRINCIPAL ===
def upload_to_drive(file_path, metadata=None):
    """Sube el archivo dado a la carpeta Drive configurada usando token.json persistente."""
    drive_service = get_drive_service()

    file_path = STATIC_LIVE_DIR / file_path if not Path(file_path).is_absolute() else Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"❌ Archivo no encontrado: {file_path}")

    file_name = file_path.name
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    drive_name = f"{ts}_{file_name}"

    description = json.dumps(metadata, indent=2) if metadata else None
    file_metadata = {
        "name": drive_name,
        "parents": [FOLDER_ID],
        "description": description,
    }

    media = MediaFileUpload(str(file_path), resumable=True)

    print(f"📤 Subiendo {file_path.name} a Google Drive...")
    uploaded = drive_service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink"
    ).execute()

    print(f"✅ Archivo subido a Drive: {uploaded['webViewLink']}")
    return uploaded["webViewLink"]