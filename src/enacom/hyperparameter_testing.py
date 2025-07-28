import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.enacom.ai_models.elliptic_envelope import train_elliptic_envelope, predict_elliptic_envelope
from src.enacom.ai_models.isolation_forest import train_isolation_forest, predect_isolation_forest
from src.enacom.ai_models.local_outlier_factor import train_lof, predict_lof
from sklearn.decomposition import PCA


def load_txt(path):
    df = pd.read_csv(path, sep="\t", decimal=",", header=0,
                     names=["frecuencia", "nivel"])
    return df["nivel"].dropna().astype(float).values


def collect_vectors(root_folder):
    vectores = []
    for dirpath, _, files in os.walk(root_folder):
        for fn in files:
            if fn.endswith(".txt"):
                vectores.append(load_txt(os.path.join(dirpath, fn)))
    return vectores


def prepare_dataset(folder):
    vecs = collect_vectors(folder)
    min_len = min(len(v) for v in vecs)
    X = np.vstack([v[:min_len] for v in vecs])
    return X


def compute_metrics(y_pred, expected_label):
    n_total = len(y_pred)
    # Ground truth array
    gt = np.full(n_total, expected_label)
    # Predictions: -1 anomaly, +1 normal
    tp = np.sum((y_pred == -1) & (gt == -1))
    tn = np.sum((y_pred == 1) & (gt == 1))
    fp = np.sum((y_pred == -1) & (gt == 1))
    fn = np.sum((y_pred == 1) & (gt == -1))
    accuracy = (tp + tn) / n_total
    return {
        'total_test': int(n_total),
        'accuracy': float(accuracy),
        'false_positives': int(fp),
        'false_negatives': int(fn)
    }


def test_model(name, train_fn, predict_fn, X_train, X_test, expected_label, report):
    model = train_fn(X_train)
    y_pred, *rest = predict_fn(model, X_test)
    stats = compute_metrics(y_pred, expected_label)
    entry = {
        'model': name,
        'train_size': int(X_train.shape[0]),
        'test_size': int(X_test.shape[0])
    }
    entry.update(stats)
    report.append(entry)


def test_elliptic(name, X_train, X_test, expected_label, report):
    n_samples, n_features = X_train.shape
    if n_samples <= n_features:
        pca = PCA(n_components=n_samples-1, random_state=42)
        X_tr = pca.fit_transform(X_train)
        X_te = pca.transform(X_test)
    else:
        X_tr, X_te = X_train, X_test
    model = train_elliptic_envelope(X_tr)
    y_pred = predict_elliptic_envelope(model, X_te)
    stats = compute_metrics(y_pred, expected_label)
    entry = {
        'model': name,
        'train_size': int(X_train.shape[0]),
        'test_size': int(X_test.shape[0])
    }
    entry.update(stats)
    report.append(entry)


def main():
    path_sma = '../../data/frecs/SMA'
    path_fm = '../../data/frecs/FM'

    # Cargar y alinear datasets completos
    # Obtener vectores de cada carpeta
    vecs_sma = collect_vectors(path_sma)
    vecs_fm = collect_vectors(path_fm)
    # Longitud mínima común
    global_min = min(min(len(v) for v in vecs_sma), min(len(v) for v in vecs_fm))
    # Construir matrices alineadas
    X_sma = np.vstack([v[:global_min] for v in vecs_sma])
    X_fm = np.vstack([v[:global_min] for v in vecs_fm])

    # Dividir 80/20 cada dataset por separado
    X_sma_train, X_sma_test = train_test_split(X_sma, test_size=0.2, random_state=42)
    X_fm_train, X_fm_test = train_test_split(X_fm, test_size=0.2, random_state=42)
    X_sma_train, X_sma_test = train_test_split(X_sma, test_size=0.2, random_state=42)
    X_fm_train, X_fm_test = train_test_split(X_fm, test_size=0.2, random_state=42)

    report = []

    # Isolation Forest: juntar evaluaciones in-domain y cross-domain en un solo reporte
    # Entrenar con FM
    model_fm = train_isolation_forest(X_fm_train)
    y_fm_test, _ = predect_isolation_forest(model_fm, X_fm_test)
    metrics_fm_test = compute_metrics(y_fm_test, 1)
    y_sma_all, _ = predect_isolation_forest(model_fm, X_sma)
    metrics_sma_all = compute_metrics(y_sma_all, -1)
    report.append({
        'model': 'IsolationForest_FM',
        'train_size': int(X_fm_train.shape[0]),
        'in_domain_test': metrics_fm_test,
        'cross_domain_test': metrics_sma_all
    })

    # Isolation Forest: entrenar con SMA
    model_sma = train_isolation_forest(X_sma_train)
    y_sma_test, _ = predect_isolation_forest(model_sma, X_sma_test)
    metrics_sma_test = compute_metrics(y_sma_test, 1)
    y_fm_all, _ = predect_isolation_forest(model_sma, X_fm)
    metrics_fm_all = compute_metrics(y_fm_all, -1)
    report.append({
        'model': 'IsolationForest_SMA',
        'train_size': int(X_sma_train.shape[0]),
        'in_domain_test': metrics_sma_test,
        'cross_domain_test': metrics_fm_all
    })

    # Do same for Elliptic Envelope
    test_elliptic('EE_FM_train_FMtest', X_fm_train, X_fm_test, 1, report)
    test_elliptic('EE_FM_train_SMAall', X_fm_train, X_sma, -1, report)
    test_elliptic('EE_SMA_train_SMAtest', X_sma_train, X_sma_test, 1, report)
    test_elliptic('EE_SMA_train_FMall', X_sma_train, X_fm, -1, report)

    # LOF
    lof = train_lof(X_fm_train, n_neighbors=20, contamination=0.01)
    y_lof_fm = predict_lof(lof, X_fm_test)
    report.append({'model': 'LOF_FM_train_FMtest', **compute_metrics(y_lof_fm, 1),
                   'train_size': int(X_fm_train.shape[0]), 'test_size': int(X_fm_test.shape[0])})
    y_lof_sma_all = predict_lof(lof, X_sma)
    report.append({'model': 'LOF_FM_train_SMAall', **compute_metrics(y_lof_sma_all, -1),
                   'train_size': int(X_fm_train.shape[0]), 'test_size': int(X_sma.shape[0])})
    lof2 = train_lof(X_sma_train, n_neighbors=20, contamination=0.01)
    y_lof_sma = predict_lof(lof2, X_sma_test)
    report.append({'model': 'LOF_SMA_train_SMAtest', **compute_metrics(y_lof_sma, 1),
                   'train_size': int(X_sma_train.shape[0]), 'test_size': int(X_sma_test.shape[0])})
    y_lof_fm_all = predict_lof(lof2, X_fm)
    report.append({'model': 'LOF_SMA_train_FMall', **compute_metrics(y_lof_fm_all, -1),
                   'train_size': int(X_sma_train.shape[0]), 'test_size': int(X_fm.shape[0])})

    # Guardar JSON
    out = os.getcwd()
    with open(os.path.join(out, 'cross_dataset_report.json'), 'w') as f:
        json.dump(report, f, indent=2)
    print(f"Report saved to {out}")

if __name__ == '__main__':
    main()
