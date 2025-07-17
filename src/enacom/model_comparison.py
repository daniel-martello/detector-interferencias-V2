import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.enacom.ai_models import one_class_svm as oc_svm
from src.enacom.generate_random_samples import test_random_samples

ROOT_FOLDER = "../../data/frecs"

def load_txt(path):
    df = pd.read_csv(path, sep="\t", decimal=",", header=0,
                     names=["frecuencia", "nivel"])
    df.dropna(inplace=True)
    return df["nivel"].astype(float).values

def collect_vectors(root_folder):
    vectores = []
    for dirpath, _, files in os.walk(root_folder):
        for fn in files:
            if fn.endswith(".txt"):
                vectores.append(load_txt(os.path.join(dirpath, fn)))
    print(vectores.__len__(), "vectores cargados")
    return vectores


def test_one_class_svm():
    # 1. Carga y truncado
    vectores = collect_vectors(ROOT_FOLDER)
    min_len = min(len(v) for v in vectores)
    X = np.vstack([v[:min_len] for v in vectores])

    X_train, X_test = train_test_split(X, test_size=0.2, shuffle=True)
    for nu in [0.0005, 0.001, 0.005, 0.01]:
        model = oc_svm.OneClassSVM(kernel="rbf", gamma="scale", nu=nu)
        model.fit(X_train)
        y_te = model.predict(X_test)
        fp_rate = np.mean(y_te == -1)  # tasa de falsos positivos asumiendo que X_test es todo normal
        print(f"nu={nu:6}: FP rate = {fp_rate * 100:.2f}%")

    y_test = model.predict(X_test)
    print(f"Accuracy en test normal: {np.mean(y_test==1)*100:.2f}%  ({np.sum(y_test==-1)} anomalías)")
    test_random_samples(model, X_train, n_rand=50, pad_ratio=0.5)

def test_one_class_isolation_forest():
    vectores = collect_vectors(ROOT_FOLDER)
    min_len = min(len(v) for v in vectores)
    X = np.vstack([v[:min_len] for v in vectores])

    X_train, X_test = train_test_split(X, test_size=0.2, shuffle=True)

    from src.enacom.ai_models.isolation_forest import (
        train_isolation_forest,
        predect_isolation_forest
    )

    model = train_isolation_forest(X_train)
    y_te, scores = predect_isolation_forest(model, X_test)

    fp_rate = np.mean(y_te == -1)
    print(f"Isolation Forest: FP rate = {fp_rate * 100:.2f}%")
    print(f"Accuracy en test normal: {np.mean(y_te == 1) * 100:.2f}%  ({np.sum(y_te == -1)} anomalías)")

    test_random_samples(model, X_train, method="gaussian", noise_factor=2.0)
if __name__ == "__main__":
    test_one_class_isolation_forest()
