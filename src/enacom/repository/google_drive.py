import os
import gdown
import zipfile
import numpy as np
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def download_zip(file_id, destination):
    if not os.path.exists(destination):
        url = f'https://drive.google.com/uc?id={file_id}'
        print(f"Descargando ZIP desde {url}...")
        gdown.download(url, destination, quiet=False)


def unzip(zip_path, extract_to):
    if not os.path.exists(extract_to):
        print(f"Descomprimiendo en {extract_to}...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)


def process_subfolders_and_save(input_base_path, output_base_path):
    input_base = Path(input_base_path)
    output_base = Path(output_base_path)

    # Recorrer todas las carpetas que tengan al menos un .txt adentro
    candidate_folders = [
        folder for folder in input_base.rglob("*")
        if folder.is_dir() and any(f.suffix == ".txt" for f in folder.glob("*.txt"))
    ]

    for subfolder in candidate_folders:
        print(f"Procesando carpeta: {subfolder.name}")
        data_x = []
        data_y = []

        txt_files = list(subfolder.glob("*.txt"))
        for txt in txt_files:
            try:
                df = pd.read_csv(txt, delim_whitespace=True, header=None)
                if df.shape[1] < 2:
                    print(f"Ignorado: {txt}")
                    continue
                frec = df.iloc[:, 0].values
                nivel = df.iloc[:, 1].values
                data_x.append(frec)
                data_y.append(nivel)
            except Exception as e:
                print(f"Error en archivo {txt.name}: {e}")

        if data_x:
            relative_path = subfolder.relative_to(input_base)
            out_dir = output_base / relative_path
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / "data.npz"
            print(f"Guardando en {out_file}...")
            np.savez_compressed(out_file, X=np.array(data_x, dtype=object), Y=np.array(data_y, dtype=object))
            print("Guardado correctamente.")
        else:
            print(f"No se encontraron archivos válidos en {subfolder}.")


def run_all():
    output_dir = os.environ["OUTPUT_DIR"]

    datasets = [
        {
            "name": "SMA",
            "file_id": os.environ["ZIP_FILE_ID_SMA"],
            "zip_dest": os.environ["ZIP_DEST_SMA"],
            "extract_dir": os.environ["EXTRACT_DIR_SMA"],
        },
        {
            "name": "FM",
            "file_id": os.environ["ZIP_FILE_ID_FM"],
            "zip_dest": os.environ["ZIP_DEST_FM"],
            "extract_dir": os.environ["EXTRACT_DIR_FM"],
        }
    ]

    for dataset in datasets:
        print(f"\n=== Procesando dataset: {dataset['name']} ===")
        download_zip(dataset["file_id"], dataset["zip_dest"])
        unzip(dataset["zip_dest"], dataset["extract_dir"])
        process_subfolders_and_save(dataset["extract_dir"], output_dir)
