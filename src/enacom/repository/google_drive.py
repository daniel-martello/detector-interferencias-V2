import os
import gdown
import zipfile
import numpy as np
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

ZIP_FILE_ID =  os.environ.get("ZIP_FILE_ID")

ZIP_DEST = os.environ.get("ZIP_DESTINATION")
EXTRACT_DIR = os.environ.get("EXTRACT_DIR")
OUTPUT_FILE = os.environ.get("OUTPUT_FILE")

def download_zip():
    if not os.path.exists(ZIP_DEST):
        url = f'https://drive.google.com/uc?id={ZIP_FILE_ID}'
        print(url)
        print(f"Downloading ZIP from Google Drive...")
        gdown.download(url, ZIP_DEST, quiet=False)



def unzip():
    if not os.path.exists(EXTRACT_DIR):
        print(f"unloading ZIP in {EXTRACT_DIR}...")
        with zipfile.ZipFile(ZIP_DEST, 'r') as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)


def process_txts():
    print("Processing files.txt...")

    data_x = []
    data_y = []

    txt_files = list(Path(EXTRACT_DIR).rglob("*.txt"))

    for txt in txt_files:
        try:
            df = pd.read_csv(txt, delim_whitespace=True, header=None)
            if df.shape[1] < 2:
                print(f"file ignored: {txt}")
                continue

            frec = df.iloc[:, 0].values
            nivel = df.iloc[:, 1].values

            data_x.append(frec)
            data_y.append(nivel)

        except Exception as e:
            print(f"Error processing file {txt.name}: {e}")

    print(f"processed {len(data_x)} files")
    return data_x, data_y


def save_data(data_x, data_y):
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    print(f"Saving data in {OUTPUT_FILE}...")
    np.savez_compressed(OUTPUT_FILE, X=data_x, Y=data_y)
    print("Data saved.")



if __name__ == "__google_drive__":
    download_zip()
    unzip()
    X, Y = process_txts()
    save_data(X, Y)
