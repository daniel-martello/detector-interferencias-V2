import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.svm import OneClassSVM

from src.enacom.ai_models.elliptic_envelope import predict_elliptic_envelope, train_elliptic_envelope
from src.enacom.ai_models.isolation_forest import train_isolation_forest
from src.enacom.ai_models.local_outlier_factor import train_lof, predict_lof
from src.enacom.ai_models.one_class_svm import train_svm
from src.enacom.ai_models.pca import train_pca_iforest, predict_pca_iforest

# Parámetros
contaminations = [0.001, 0.01, 0.05]
n_estimators = [50, 100]
max_samples_opts = ['auto', 100]
n_components = [2, 5]
nus = [0.005, 0.01, 0.02]
lof_neighbors = [5, 10, 20, 40]
lof_cont = [0.01, 0.05]

# --------------------------------------------------
# Métricas
# --------------------------------------------------

def compute_metrics(y_pred, expected_label):
    n = len(y_pred)
    gt = np.full(n, expected_label)
    tp = np.sum((y_pred == -1) & (gt == -1))
    tn = np.sum((y_pred ==  1) & (gt ==  1))
    fp = np.sum((y_pred == -1) & (gt ==  1))
    fn = np.sum((y_pred ==  1) & (gt == -1))
    accuracy = (tp + tn) / n if n>0 else 0.0
    return {'total_test': int(n), 'accuracy': float(accuracy), 'false_positives': int(fp), 'false_negatives': int(fn)}

# --------------------------------------------------
# Carga y preparación de datos
# --------------------------------------------------

def load_txt(path):
    df = pd.read_csv(path, sep='\t', decimal=',', header=0, names=['freq','nivel'])
    return df['nivel'].dropna().astype(float).values

def collect(folder):
    data = []
    for root, _, files in os.walk(folder):
        for fn in files:
            if fn.endswith('.txt'):
                data.append(load_txt(os.path.join(root, fn)))
    return data

def prepare_data(folder_a, folder_b):
    va = collect(folder_a)
    vb = collect(folder_b)
    gl = min(min(len(v) for v in va), min(len(v) for v in vb))
    Xa = np.vstack([v[:gl] for v in va])
    Xb = np.vstack([v[:gl] for v in vb])
    return Xa, Xb

# --------------------------------------------------
# Experimentos cross-dataset con búsqueda de hiperparámetros
# --------------------------------------------------

# Rutas
path_sma = '../../data/frecs/SMA'
path_fm  = '../../data/frecs/FM'

# Preparar y dividir
X_sma, X_fm = prepare_data(path_sma, path_fm)
X_sma_tr, X_sma_te = train_test_split(X_sma, test_size=0.2, random_state=42)
X_fm_tr,  X_fm_te  = train_test_split(X_fm, test_size=0.2, random_state=42)

# Hiperparámetros a explorar
conts = [0.001, 0.01, 0.05]
ests = [50, 100]
msamps = ['auto', 100]
comps = [2, 5]
nus = [0.005, 0.01, 0.02]
lof_neigh = [5, 10, 20, 40]
lof_cont = [0.01, 0.05]


report = []

# Isolation Forest
for c in conts:
    for n in ests:
        for ms in msamps:
            # Entrenar en FM
            m_fm = train_isolation_forest(X_fm_tr, contamination=c, n_estimators=n, max_samples=ms)
            r_in = compute_metrics(m_fm.predict(X_fm_te), 1)
            r_cross = compute_metrics(m_fm.predict(X_sma), -1)
            report.append({'model':'IsolationForest','train':'FM','cont':c,'n_est':n,'max_samp':ms,'in_domain':r_in,'cross_domain':r_cross})
            # Entrenar en SMA
            m_sma = train_isolation_forest(X_sma_tr, contamination=c, n_estimators=n, max_samples=ms)
            r_in2 = compute_metrics(m_sma.predict(X_sma_te), 1)
            r_cross2 = compute_metrics(m_sma.predict(X_fm), -1)
            report.append({'model':'IsolationForest','train':'SMA','cont':c,'n_est':n,'max_samp':ms,'in_domain':r_in2,'cross_domain':r_cross2})

# PCA + Isolation Forest
for comp in comps:
    for c in conts:
        for n in ests:
            for ms in msamps:
                pca, m_fm = train_pca_iforest(X_fm_tr, n_components=comp, contamination=c, n_estimators=n, max_samples=ms)
                r_in = compute_metrics(predict_pca_iforest(pca, m_fm, X_fm_te), 1)
                r_cross = compute_metrics(predict_pca_iforest(pca, m_fm, X_sma), -1)
                report.append({'model':'PCA_IF','train':'FM','n_comp':comp,'cont':c,'n_est':n,'max_samp':ms,'in_domain':r_in,'cross_domain':r_cross})
                pca2, m_sma = train_pca_iforest(X_sma_tr, n_components=comp, contamination=c, n_estimators=n, max_samples=ms)
                r_in2 = compute_metrics(predict_pca_iforest(pca2, m_sma, X_sma_te), 1)
                r_cross2 = compute_metrics(predict_pca_iforest(pca2, m_sma, X_fm), -1)
                report.append({'model':'PCA_IF','train':'SMA','n_comp':comp,'cont':c,'n_est':n,'max_samp':ms,'in_domain':r_in2,'cross_domain':r_cross2})

# One-Class SVM
for nu in nus:
    svm_fm = train_svm(X_fm_tr, nu=nu)
    r_in = compute_metrics(svm_fm.predict(X_fm_te), 1)
    r_cross = compute_metrics(svm_fm.predict(X_sma), -1)
    report.append({'model':'OneClassSVM','train':'FM','nu':nu,'in_domain':r_in,'cross_domain':r_cross})
    svm_sma = train_svm(X_sma_tr, nu=nu)
    r_in2 = compute_metrics(svm_sma.predict(X_sma_te), 1)
    r_cross2 = compute_metrics(svm_sma.predict(X_fm), -1)
    report.append({'model':'OneClassSVM','train':'SMA','nu':nu,'in_domain':r_in2,'cross_domain':r_cross2})

# Elliptic Envelope
for c in conts:
    try:
        ee_fm = train_elliptic_envelope(X_fm_tr, contamination=c)
        r_in = compute_metrics(predict_elliptic_envelope(ee_fm, X_fm_te), 1)
        r_cross = compute_metrics(predict_elliptic_envelope(ee_fm, X_sma), -1)
        report.append({'model':'EllipticEnvelope','train':'FM','cont':c,'in_domain':r_in,'cross_domain':r_cross})
    except ValueError:
        # Skip if covariance matrix not full rank or dimensions > samples
        pass
    try:
        ee_sma = train_elliptic_envelope(X_sma_tr, contamination=c)
        r_in2 = compute_metrics(predict_elliptic_envelope(ee_sma, X_sma_te), 1)
        r_cross2 = compute_metrics(predict_elliptic_envelope(ee_sma, X_fm), -1)
        report.append({'model':'EllipticEnvelope','train':'SMA','cont':c,'in_domain':r_in2,'cross_domain':r_cross2})
    except ValueError:
        pass
# Local Outlier Factor
for nn in lof_neigh:
    for c in lof_cont:
        lof_fm = train_lof(X_fm_tr, n_neighbors=nn, contamination=c)
        r_in = compute_metrics(predict_lof(lof_fm, X_fm_te), 1)
        r_cross = compute_metrics(predict_lof(lof_fm, X_sma), -1)
        report.append({'model':'LocalOutlierFactor','train':'FM','n_neighbors':nn,'cont':c,'in_domain':r_in,'cross_domain':r_cross})
        lof_sma = train_lof(X_sma_tr, n_neighbors=nn, contamination=c)
        r_in2 = compute_metrics(predict_lof(lof_sma, X_sma_te), 1)
        r_cross2 = compute_metrics(predict_lof(lof_sma, X_fm), -1)
        report.append({'model':'LocalOutlierFactor','train':'SMA','n_neighbors':nn,'cont':c,'in_domain':r_in2,'cross_domain':r_cross2})

title = 'Cross-Dataset Hyperparameter Report'

# Mostrar reporte como tabla y guardar en archivo
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 200)
df = pd.json_normalize(report, sep='.')
output_path = os.path.join(os.getcwd(), 'cross_dataset_report.txt')
with open(output_path, 'w') as f:
    f.write(title + '\n')
    f.write(df.to_string(index=False))
print(f"Report saved to {output_path}")
