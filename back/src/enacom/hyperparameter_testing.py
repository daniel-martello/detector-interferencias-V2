import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from back.src.enacom.ai_models.elliptic_envelope import predict_elliptic_envelope, train_elliptic_envelope
from back.src.enacom.ai_models.isolation_forest import train_isolation_forest
from back.src.enacom.ai_models.local_outlier_factor import predict_lof, train_lof
from back.src.enacom.ai_models.one_class_svm import train_svm
from back.src.enacom.ai_models.pca import predict_pca_iforest, train_pca_iforest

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
# Funciones para generar datos con interferencias
# --------------------------------------------------

def generate_noisy_data(X_clean, noise_type='ruido', **kwargs):
    """Genera datos con interferencias usando las funciones de generate_noises"""
    X_noisy = X_clean.copy()
    
    if noise_type == 'ruido':
        nivel_db = kwargs.get('nivel_db', 5)
        ruido = nivel_db * np.random.randn(X_clean.shape[0], X_clean.shape[1])
        X_noisy = X_clean + ruido
    
    elif noise_type == 'portadora_espuria':
        amplitud_db = kwargs.get('amplitud_db', 10)
        for i in range(X_clean.shape[0]):
            # Seleccionar punto aleatorio para agregar pico
            idx_pico = np.random.randint(0, X_clean.shape[1])
            ancho_pico = 5
            for j in range(max(0, idx_pico-ancho_pico), min(X_clean.shape[1], idx_pico+ancho_pico+1)):
                distancia = abs(j - idx_pico)
                factor = np.exp(-distancia/2)
                X_noisy[i, j] += amplitud_db * factor
    
    elif noise_type == 'dropout':
        duracion_percent = kwargs.get('duracion_percent', 10)
        profundidad_db = kwargs.get('profundidad_db', 20)
        for i in range(X_clean.shape[0]):
            duracion_puntos = int(X_clean.shape[1] * duracion_percent / 100)
            inicio = np.random.randint(0, X_clean.shape[1] - duracion_puntos)
            fin = inicio + duracion_puntos
            for j in range(inicio, fin):
                posicion_relativa = abs(j - (inicio + fin)/2) / (duracion_puntos/2)
                factor_caida = 1 - np.cos(np.pi/2 * posicion_relativa)
                X_noisy[i, j] -= profundidad_db * factor_caida
    
    elif noise_type == 'blocking':
        amplitud_db = kwargs.get('amplitud_db', 20)
        elevacion = amplitud_db * (0.3 + 0.7*np.random.rand(X_clean.shape[0], X_clean.shape[1]))
        X_noisy = X_clean + elevacion
    
    return X_noisy

# --------------------------------------------------
# Experimentos con generación de interferencias
# --------------------------------------------------

# Rutas
path_sma = '../../../data/frecs/SMA/SMA'
path_fm  = '../../../data/frecs/FM/FM/500 KHz'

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

# Tipos de interferencias a probar
noise_types = ['ruido', 'portadora_espuria', 'dropout', 'blocking']
noise_params = {
    'ruido': {'nivel_db': [3, 5, 8]},
    'portadora_espuria': {'amplitud_db': [8, 12, 15]},
    'dropout': {'duracion_percent': [8, 12, 15], 'profundidad_db': [15, 20, 25]},
    'blocking': {'amplitud_db': [15, 20, 25]}
}

report = []

# Isolation Forest
for c in conts:
    for n in ests:
        for ms in msamps:
            # Entrenar en FM (80% de datos)
            m_fm = train_isolation_forest(X_fm_tr, contamination=c, n_estimators=n, max_samples=ms)
            
            # Test 1: Datos limpios del 20% restante (deberían ser normales)
            r_clean_fm = compute_metrics(m_fm.predict(X_fm_te), 1)
            
            # Test 2: Datos con interferencias del mismo 20% (deberían ser detectados como anomalías)
            for noise_type in noise_types:
                if noise_type == 'ruido':
                    for nivel_db in noise_params[noise_type]['nivel_db']:
                        X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, nivel_db=nivel_db)
                        r_noisy_fm = compute_metrics(m_fm.predict(X_fm_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'FM', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                            'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })
                
                elif noise_type == 'portadora_espuria':
                    for amplitud_db in noise_params[noise_type]['amplitud_db']:
                        X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, amplitud_db=amplitud_db)
                        r_noisy_fm = compute_metrics(m_fm.predict(X_fm_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'FM', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'amplitud_db={amplitud_db}',
                            'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })
                
                elif noise_type == 'dropout':
                    for duracion_percent in noise_params[noise_type]['duracion_percent']:
                        for profundidad_db in noise_params[noise_type]['profundidad_db']:
                            X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, 
                                                           duracion_percent=duracion_percent, 
                                                           profundidad_db=profundidad_db)
                            r_noisy_fm = compute_metrics(m_fm.predict(X_fm_noisy), -1)  # Esperamos -1 (anomalía)
                            report.append({
                                'model': 'IsolationForest', 'train': 'FM', 'cont': c, 'n_est': n, 'max_samp': ms,
                                'noise_type': noise_type, 'noise_param': f'duracion_percent={duracion_percent}, profundidad_db={profundidad_db}',
                                'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                                'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                            })
                
                elif noise_type == 'blocking':
                    for amplitud_db in noise_params[noise_type]['amplitud_db']:
                        X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, amplitud_db=amplitud_db)
                        r_noisy_fm = compute_metrics(m_fm.predict(X_fm_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'FM', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'amplitud_db={amplitud_db}',
                            'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })
            
            # Entrenar en SMA (80% de datos)
            m_sma = train_isolation_forest(X_sma_tr, contamination=c, n_estimators=n, max_samples=ms)
            
            # Test 1: Datos limpios del 20% restante (deberían ser normales)
            r_clean_sma = compute_metrics(m_sma.predict(X_sma_te), 1)
            
            # Test 2: Datos con interferencias del mismo 20% (deberían ser detectados como anomalías)
            for noise_type in noise_types:
                if noise_type == 'ruido':
                    for nivel_db in noise_params[noise_type]['nivel_db']:
                        X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, nivel_db=nivel_db)
                        r_noisy_sma = compute_metrics(m_sma.predict(X_sma_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'SMA', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                            'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })
                
                elif noise_type == 'portadora_espuria':
                    for amplitud_db in noise_params[noise_type]['amplitud_db']:
                        X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, amplitud_db=amplitud_db)
                        r_noisy_sma = compute_metrics(m_sma.predict(X_sma_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'SMA', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'amplitud_db={amplitud_db}',
                            'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })
                
                elif noise_type == 'dropout':
                    for duracion_percent in noise_params[noise_type]['duracion_percent']:
                        for profundidad_db in noise_params[noise_type]['profundidad_db']:
                            X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, 
                                                           duracion_percent=duracion_percent, 
                                                           profundidad_db=profundidad_db)
                            r_noisy_sma = compute_metrics(m_sma.predict(X_sma_noisy), -1)  # Esperamos -1 (anomalía)
                            report.append({
                                'model': 'IsolationForest', 'train': 'SMA', 'cont': c, 'n_est': n, 'max_samp': ms,
                                'noise_type': noise_type, 'noise_param': f'duracion_percent={duracion_percent}, profundidad_db={profundidad_db}',
                                'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                                'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                            })
                
                elif noise_type == 'blocking':
                    for amplitud_db in noise_params[noise_type]['amplitud_db']:
                        X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, amplitud_db=amplitud_db)
                        r_noisy_sma = compute_metrics(m_sma.predict(X_sma_noisy), -1)  # Esperamos -1 (anomalía)
                        report.append({
                            'model': 'IsolationForest', 'train': 'SMA', 'cont': c, 'n_est': n, 'max_samp': ms,
                            'noise_type': noise_type, 'noise_param': f'amplitud_db={amplitud_db}',
                            'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                            'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                        })

# PCA + Isolation Forest
for comp in comps:
    for c in conts:
        for n in ests:
            for ms in msamps:
                # Entrenar en FM
                pca, m_fm = train_pca_iforest(X_fm_tr, n_components=comp, contamination=c, n_estimators=n, max_samples=ms)
                r_clean_fm = compute_metrics(predict_pca_iforest(pca, m_fm, X_fm_te), 1)
                
                # Probar con interferencias
                for noise_type in noise_types:
                    if noise_type == 'ruido':
                        for nivel_db in noise_params[noise_type]['nivel_db']:
                            X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, nivel_db=nivel_db)
                            r_noisy_fm = compute_metrics(predict_pca_iforest(pca, m_fm, X_fm_noisy), -1)
                            report.append({
                                'model': 'PCA_IF', 'train': 'FM', 'n_comp': comp, 'cont': c, 'n_est': n, 'max_samp': ms,
                                'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                                'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                                'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                            })
                
                # Entrenar en SMA
                pca2, m_sma = train_pca_iforest(X_sma_tr, n_components=comp, contamination=c, n_estimators=n, max_samples=ms)
                r_clean_sma = compute_metrics(predict_pca_iforest(pca2, m_sma, X_sma_te), 1)
                
                # Probar con interferencias para SMA
                for noise_type in noise_types:
                    if noise_type == 'ruido':
                        for nivel_db in noise_params[noise_type]['nivel_db']:
                            X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, nivel_db=nivel_db)
                            r_noisy_sma = compute_metrics(predict_pca_iforest(pca2, m_sma, X_sma_noisy), -1)
                            report.append({
                                'model': 'PCA_IF', 'train': 'SMA', 'n_comp': comp, 'cont': c, 'n_est': n, 'max_samp': ms,
                                'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                                'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                                'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                            })

# One-Class SVM
for nu in nus:
    # Entrenar en FM
    svm_fm = train_svm(X_fm_tr, nu=nu)
    r_clean_fm = compute_metrics(svm_fm.predict(X_fm_te), 1)
    
    # Probar con interferencias
    for noise_type in noise_types:
        if noise_type == 'ruido':
            for nivel_db in noise_params[noise_type]['nivel_db']:
                X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, nivel_db=nivel_db)
                r_noisy_fm = compute_metrics(svm_fm.predict(X_fm_noisy), -1)
                report.append({
                    'model': 'OneClassSVM', 'train': 'FM', 'nu': nu,
                    'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                    'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                    'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                })
    
    # Entrenar en SMA
    svm_sma = train_svm(X_sma_tr, nu=nu)
    r_clean_sma = compute_metrics(svm_sma.predict(X_sma_te), 1)
    
    # Probar con interferencias para SMA
    for noise_type in noise_types:
        if noise_type == 'ruido':
            for nivel_db in noise_params[noise_type]['nivel_db']:
                X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, nivel_db=nivel_db)
                r_noisy_sma = compute_metrics(svm_sma.predict(X_sma_noisy), -1)
                report.append({
                    'model': 'OneClassSVM', 'train': 'SMA', 'nu': nu,
                    'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                    'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                    'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                })

# Elliptic Envelope
for c in conts:
    try:
        # Entrenar en FM
        ee_fm = train_elliptic_envelope(X_fm_tr, contamination=c)
        r_clean_fm = compute_metrics(predict_elliptic_envelope(ee_fm, X_fm_te), 1)
        
        # Probar con interferencias
        for noise_type in noise_types:
            if noise_type == 'ruido':
                for nivel_db in noise_params[noise_type]['nivel_db']:
                    X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, nivel_db=nivel_db)
                    r_noisy_fm = compute_metrics(predict_elliptic_envelope(ee_fm, X_fm_noisy), -1)
                    report.append({
                        'model': 'EllipticEnvelope', 'train': 'FM', 'cont': c,
                        'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                        'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                        'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                    })
    except ValueError:
        pass
    
    try:
        # Entrenar en SMA
        ee_sma = train_elliptic_envelope(X_sma_tr, contamination=c)
        r_clean_sma = compute_metrics(predict_elliptic_envelope(ee_sma, X_sma_te), 1)
        
        # Probar con interferencias para SMA
        for noise_type in noise_types:
            if noise_type == 'ruido':
                for nivel_db in noise_params[noise_type]['nivel_db']:
                    X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, nivel_db=nivel_db)
                    r_noisy_sma = compute_metrics(predict_elliptic_envelope(ee_sma, X_sma_noisy), -1)
                    report.append({
                        'model': 'EllipticEnvelope', 'train': 'SMA', 'cont': c,
                        'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                        'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                        'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                    })
    except ValueError:
        pass

# Local Outlier Factor
for nn in lof_neigh:
    for c in lof_cont:
        # Entrenar en FM
        lof_fm = train_lof(X_fm_tr, n_neighbors=nn, contamination=c)
        r_clean_fm = compute_metrics(predict_lof(lof_fm, X_fm_te), 1)
        
        # Probar con interferencias
        for noise_type in noise_types:
            if noise_type == 'ruido':
                for nivel_db in noise_params[noise_type]['nivel_db']:
                    X_fm_noisy = generate_noisy_data(X_fm_te, noise_type, nivel_db=nivel_db)
                    r_noisy_fm = compute_metrics(predict_lof(lof_fm, X_fm_noisy), -1)
                    report.append({
                        'model': 'LocalOutlierFactor', 'train': 'FM', 'n_neighbors': nn, 'cont': c,
                        'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                        'clean_performance': r_clean_fm, 'noisy_performance': r_noisy_fm,
                        'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                    })
        
        # Entrenar en SMA
        lof_sma = train_lof(X_sma_tr, n_neighbors=nn, contamination=c)
        r_clean_sma = compute_metrics(predict_lof(lof_sma, X_sma_te), 1)
        
        # Probar con interferencias para SMA
        for noise_type in noise_types:
            if noise_type == 'ruido':
                for nivel_db in noise_params[noise_type]['nivel_db']:
                    X_sma_noisy = generate_noisy_data(X_sma_te, noise_type, nivel_db=nivel_db)
                    r_noisy_sma = compute_metrics(predict_lof(lof_sma, X_sma_noisy), -1)
                    report.append({
                        'model': 'LocalOutlierFactor', 'train': 'SMA', 'n_neighbors': nn, 'cont': c,
                        'noise_type': noise_type, 'noise_param': f'nivel_db={nivel_db}',
                        'clean_performance': r_clean_sma, 'noisy_performance': r_noisy_sma,
                        'expected_clean': 'normal (1)', 'expected_noisy': 'anomaly (-1)'
                    })



if __name__ == "__main__":
    print("🔎 Iniciando experimento de robustez a interferencias...")
    try:
        title = 'Noise Robustness Hyperparameter Report - Expected: Clean=Normal(1), Noisy=Anomaly(-1)'
        # Mostrar reporte como tabla y guardar en archivo
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 200)
        df = pd.json_normalize(report, sep='.')
        output_path = os.path.join(os.getcwd(), 'noise_robustness_report.txt')
        with open(output_path, 'w') as f:
            f.write(title + '\n')
            f.write(df.to_string(index=False))
        print(f"Report saved to {output_path}")
        # Ejecuta todo lo que ya está escrito arriba
        # (ya que el script no está dentro de funciones, se corre automáticamente)
        print("✅ Experimento finalizado.")
        print(f"📄 Reporte guardado en: {output_path}")
    except Exception as e:
        print(f"❌ Error en la ejecución: {e}")

