import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.enacom.ai_models import one_class_svm as oc_svm
from src.enacom.generate_random_samples import test_random_samples, generate_anomalous_samples

ROOT_FOLDER = "data/frecs"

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

def test_pca_isolation_forest():
    print("\n=== Probando PCA + Isolation Forest ===")
    vectores = collect_vectors(ROOT_FOLDER)
    min_len = min(len(v) for v in vectores)
    X = np.vstack([v[:min_len] for v in vectores])

    X_train, X_test = train_test_split(X, test_size=0.2, shuffle=True)

    from src.enacom.ai_models.pca import (
        train_pca_iforest,
        predict_pca_iforest
    )

    # Entrenar modelo PCA + Isolation Forest
    pca, model = train_pca_iforest(X_train, n_components=2)
    y_te, scores = predict_pca_iforest(pca, model, X_test)

    fp_rate = np.mean(y_te == -1)
    print(f"PCA + Isolation Forest: FP rate = {fp_rate * 100:.2f}%")
    print(f"Accuracy en test normal: {np.mean(y_te == 1) * 100:.2f}%  ({np.sum(y_te == -1)} anomalías)")

    # Probar con muestras sintéticas
    X_rand = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=2.0)
    y_rand, _ = predict_pca_iforest(pca, model, X_rand)
    n_anom = np.sum(y_rand == -1)
    print(f"\nDe 50 muestras sintéticas (gaussian), {n_anom} fueron marcadas ANÓMALAS:")
    for i, pred in enumerate(y_rand, 1):
        label = "ANÓMALO" if pred == -1 else "NORMAL"
        print(f"  Sample {i:02d}: {label}")

def test_autoencoder():
    print("\n=== Probando Autoencoder ===")
    vectores = collect_vectors(ROOT_FOLDER)
    min_len = min(len(v) for v in vectores)
    X = np.vstack([v[:min_len] for v in vectores])

    X_train, X_test = train_test_split(X, test_size=0.2, shuffle=True)

    from src.enacom.ai_models.autoencoder import (
        train_autoencoder,
        predict_autoencoder
    )

    # Entrenar autoencoder
    print("Entrenando autoencoder...")
    scaler, autoencoder = train_autoencoder(X_train, hidden_layer_sizes=(8,), max_iter=200)
    
    # Probar en datos de test
    y_te, mse_scores = predict_autoencoder(scaler, autoencoder, X_test)
    fp_rate = np.mean(y_te == 1)  # 1 = anómalo en autoencoder
    print(f"Autoencoder: FP rate = {fp_rate * 100:.2f}%")
    print(f"Accuracy en test normal: {np.mean(y_te == 0) * 100:.2f}%  ({np.sum(y_te == 1)} anomalías)")

    # Probar con muestras sintéticas
    X_rand = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=2.0)
    y_rand, mse_rand = predict_autoencoder(scaler, autoencoder, X_rand)
    n_anom = np.sum(y_rand == 1)
    print(f"\nDe 50 muestras sintéticas (gaussian), {n_anom} fueron marcadas ANÓMALAS:")
    for i, pred in enumerate(y_rand, 1):
        label = "ANÓMALO" if pred == 1 else "NORMAL"
        print(f"  Sample {i:02d}: {label}")

if __name__ == "__main__":
    test_one_class_isolation_forest()
    test_pca_isolation_forest()
    test_autoencoder()
