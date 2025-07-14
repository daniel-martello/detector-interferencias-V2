import os
import pandas as pd
import numpy as np
from src.enacom.ai_models import one_class_svm as oc_svm

FOLDER = "../../data/frecs/SMA 1"
def load_txt(path):
    df = pd.read_csv(path, sep="\t", decimal=",", header=0, names=["frecuencia", "nivel"])
    df.dropna(inplace=True)
    vector = df["nivel"].astype(float).values
    return vector


def load_all(folder):
    vectores = []
    for archivo in os.listdir(folder):
        if archivo.endswith(".txt"):
            path = os.path.join(folder, archivo)
            vec = load_txt(path)
            vectores.append(vec)
    return np.vstack(vectores)

# ==== MAIN ====
if __name__ == "__main__":
    print("Loading data...")
    X = load_all(FOLDER)

    print("Training model One-Class SVM...")
    model = oc_svm.OneClassSVM(kernel="rbf", gamma="scale", nu=0.01)
    model.fit(X)

    print("Predicting...")
    predictions = model.predict(X)

    # Mostrar resultados
    for i, pred in enumerate(predictions):
        estado = "NORMAL" if pred == 1 else "ANÓMALO"
        print(f"Archivo {i+1}: {estado}")