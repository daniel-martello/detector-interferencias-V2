import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
import json
from datetime import datetime
from src.enacom.generate_random_samples import generate_anomalous_samples

ROOT_FOLDER = "data/frecs"

def load_txt(path):
    """Carga un archivo TXT y retorna los valores de nivel."""
    df = pd.read_csv(path, sep="\t", decimal=",", header=0,
                     names=["frecuencia", "nivel"])
    df.dropna(inplace=True)
    return df["nivel"].astype(float).values

def collect_vectors(root_folder):
    """Recopila todos los vectores de los archivos TXT."""
    vectores = []
    for dirpath, _, files in os.walk(root_folder):
        for fn in files:
            if fn.endswith(".txt"):
                vectores.append(load_txt(os.path.join(dirpath, fn)))
    print(f"{len(vectores)} vectores cargados")
    return vectores

def prepare_data():
    """Prepara los datos para el entrenamiento."""
    vectores = collect_vectors(ROOT_FOLDER)
    min_len = min(len(v) for v in vectores)
    X = np.vstack([v[:min_len] for v in vectores])
    X_train, X_test = train_test_split(X, test_size=0.2, shuffle=True, random_state=42)
    return X_train, X_test

def test_isolation_forest_hyperparameters(X_train, X_test):
    """Prueba diferentes hiperparámetros para Isolation Forest."""
    results = []
    
    contamination_values = [0.001, 0.005, 0.01, 0.02, 0.05]
    n_estimators_values = [50, 100, 200]
    max_samples_values = ['auto', 100, 200]
    
    for contamination in contamination_values:
        for n_estimators in n_estimators_values:
            for max_samples in max_samples_values:
                try:
                    model = IsolationForest(
                        contamination=contamination,
                        n_estimators=n_estimators,
                        max_samples=max_samples,
                        random_state=42
                    )
                    model.fit(X_train)
                    
                    # Predicciones en datos de test
                    y_test_pred = model.predict(X_test)
                    fp_rate = np.mean(y_test_pred == -1)
                    accuracy_normal = np.mean(y_test_pred == 1)
                    
                    # Predicciones en muestras sintéticas
                    X_synthetic = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=1.0)
                    y_synthetic_pred = model.predict(X_synthetic)
                    synthetic_detection_rate = np.mean(y_synthetic_pred == -1)
                    
                    result = {
                        'model': 'Isolation Forest',
                        'contamination': contamination,
                        'n_estimators': n_estimators,
                        'max_samples': max_samples,
                        'fp_rate': fp_rate,
                        'accuracy_normal': accuracy_normal,
                        'synthetic_detection_rate': synthetic_detection_rate,
                        'synthetic_detected': int(synthetic_detection_rate * 50)
                    }
                    results.append(result)
                    print(f"IF - cont:{contamination}, n_est:{n_estimators}, max_samp:{max_samples} - "
                          f"FP:{fp_rate:.3f}, Acc:{accuracy_normal:.3f}, SynDet:{synthetic_detection_rate:.3f}")
                    
                except Exception as e:
                    print(f"Error en Isolation Forest con params: {contamination}, {n_estimators}, {max_samples}: {e}")
    
    return results

def test_pca_isolation_forest_hyperparameters(X_train, X_test):
    """Prueba diferentes hiperparámetros para PCA + Isolation Forest."""
    results = []
    
    n_components_values = [2, 3, 5, 8, 10]
    contamination_values = [0.001, 0.005, 0.01, 0.02]
    n_estimators_values = [50, 100, 200]
    
    for n_components in n_components_values:
        for contamination in contamination_values:
            for n_estimators in n_estimators_values:
                try:
                    # PCA
                    pca = PCA(n_components=n_components, random_state=42)
                    X_train_pca = pca.fit_transform(X_train)
                    X_test_pca = pca.transform(X_test)
                    
                    # Isolation Forest
                    model = IsolationForest(
                        contamination=contamination,
                        n_estimators=n_estimators,
                        random_state=42
                    )
                    model.fit(X_train_pca)
                    
                    # Predicciones en datos de test
                    y_test_pred = model.predict(X_test_pca)
                    fp_rate = np.mean(y_test_pred == -1)
                    accuracy_normal = np.mean(y_test_pred == 1)
                    
                    # Predicciones en muestras sintéticas
                    X_synthetic = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=1.0)
                    X_synthetic_pca = pca.transform(X_synthetic)
                    y_synthetic_pred = model.predict(X_synthetic_pca)
                    synthetic_detection_rate = np.mean(y_synthetic_pred == -1)
                    
                    result = {
                        'model': 'PCA + Isolation Forest',
                        'n_components': n_components,
                        'contamination': contamination,
                        'n_estimators': n_estimators,
                        'fp_rate': fp_rate,
                        'accuracy_normal': accuracy_normal,
                        'synthetic_detection_rate': synthetic_detection_rate,
                        'synthetic_detected': int(synthetic_detection_rate * 50)
                    }
                    results.append(result)
                    print(f"PCA+IF - n_comp:{n_components}, cont:{contamination}, n_est:{n_estimators} - "
                          f"FP:{fp_rate:.3f}, Acc:{accuracy_normal:.3f}, SynDet:{synthetic_detection_rate:.3f}")
                    
                except Exception as e:
                    print(f"Error en PCA+IF con params: {n_components}, {contamination}, {n_estimators}: {e}")
    
    return results

def test_autoencoder_hyperparameters(X_train, X_test):
    """Prueba diferentes hiperparámetros para Autoencoder."""
    results = []
    
    hidden_layer_sizes_options = [(4,), (8,), (16,), (4, 4), (8, 4), (16, 8)]
    max_iter_values = [100, 200, 500]
    threshold_percentiles = [95, 97, 99, 99.5]
    
    for hidden_layers in hidden_layer_sizes_options:
        for max_iter in max_iter_values:
            for threshold_percentile in threshold_percentiles:
                try:
                    # Autoencoder
                    scaler = StandardScaler()
                    X_train_scaled = scaler.fit_transform(X_train)
                    
                    autoencoder = MLPRegressor(
                        hidden_layer_sizes=hidden_layers,
                        max_iter=max_iter,
                        random_state=42,
                        verbose=0
                    )
                    autoencoder.fit(X_train_scaled, X_train_scaled)
                    
                    # Predicciones en datos de test
                    X_test_scaled = scaler.transform(X_test)
                    X_test_pred = autoencoder.predict(X_test_scaled)
                    mse_test = np.mean(np.power(X_test_scaled - X_test_pred, 2), axis=1)
                    threshold = np.percentile(mse_test, threshold_percentile)
                    y_test_pred = (mse_test > threshold).astype(int)
                    
                    fp_rate = np.mean(y_test_pred == 1)
                    accuracy_normal = np.mean(y_test_pred == 0)
                    
                    # Predicciones en muestras sintéticas
                    X_synthetic = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=1.0)
                    X_synthetic_scaled = scaler.transform(X_synthetic)
                    X_synthetic_pred = autoencoder.predict(X_synthetic_scaled)
                    mse_synthetic = np.mean(np.power(X_synthetic_scaled - X_synthetic_pred, 2), axis=1)
                    y_synthetic_pred = (mse_synthetic > threshold).astype(int)
                    synthetic_detection_rate = np.mean(y_synthetic_pred == 1)
                    
                    result = {
                        'model': 'Autoencoder',
                        'hidden_layers': str(hidden_layers),
                        'max_iter': max_iter,
                        'threshold_percentile': threshold_percentile,
                        'fp_rate': fp_rate,
                        'accuracy_normal': accuracy_normal,
                        'synthetic_detection_rate': synthetic_detection_rate,
                        'synthetic_detected': int(synthetic_detection_rate * 50)
                    }
                    results.append(result)
                    print(f"AE - hidden:{hidden_layers}, max_iter:{max_iter}, thresh:{threshold_percentile} - "
                          f"FP:{fp_rate:.3f}, Acc:{accuracy_normal:.3f}, SynDet:{synthetic_detection_rate:.3f}")
                    
                except Exception as e:
                    print(f"Error en Autoencoder con params: {hidden_layers}, {max_iter}, {threshold_percentile}: {e}")
    
    return results

def test_one_class_svm_hyperparameters(X_train, X_test):
    """Prueba diferentes hiperparámetros para One-Class SVM."""
    results = []
    
    nu_values = [0.001, 0.005, 0.01, 0.02, 0.05]
    kernel_values = ['rbf', 'poly', 'linear']
    gamma_values = ['scale', 'auto', 0.001, 0.01, 0.1]
    
    for nu in nu_values:
        for kernel in kernel_values:
            for gamma in gamma_values:
                try:
                    model = OneClassSVM(
                        kernel=kernel,
                        gamma=gamma,
                        nu=nu
                    )
                    model.fit(X_train)
                    
                    # Predicciones en datos de test
                    y_test_pred = model.predict(X_test)
                    fp_rate = np.mean(y_test_pred == -1)
                    accuracy_normal = np.mean(y_test_pred == 1)
                    
                    # Predicciones en muestras sintéticas
                    X_synthetic = generate_anomalous_samples(X_train, n_samples=50, method="gaussian", noise_factor=1.0)
                    y_synthetic_pred = model.predict(X_synthetic)
                    synthetic_detection_rate = np.mean(y_synthetic_pred == -1)
                    
                    result = {
                        'model': 'One-Class SVM',
                        'nu': nu,
                        'kernel': kernel,
                        'gamma': str(gamma),
                        'fp_rate': fp_rate,
                        'accuracy_normal': accuracy_normal,
                        'synthetic_detection_rate': synthetic_detection_rate,
                        'synthetic_detected': int(synthetic_detection_rate * 50)
                    }
                    results.append(result)
                    print(f"SVM - nu:{nu}, kernel:{kernel}, gamma:{gamma} - "
                          f"FP:{fp_rate:.3f}, Acc:{accuracy_normal:.3f}, SynDet:{synthetic_detection_rate:.3f}")
                    
                except Exception as e:
                    print(f"Error en SVM con params: {nu}, {kernel}, {gamma}: {e}")
    
    return results

def generate_report(all_results):
    """Genera un reporte completo de los resultados."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"hyperparameter_test_report_{timestamp}.json"
    
    # Guardar resultados completos
    with open(report_filename, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Crear resumen por modelo
    summary = {}
    for model_name in ['Isolation Forest', 'PCA + Isolation Forest', 'Autoencoder', 'One-Class SVM']:
        model_results = [r for r in all_results if r['model'] == model_name]
        if model_results:
            summary[model_name] = {
                'total_configurations': len(model_results),
                'best_fp_rate': min(r['fp_rate'] for r in model_results),
                'best_accuracy': max(r['accuracy_normal'] for r in model_results),
                'best_synthetic_detection': max(r['synthetic_detection_rate'] for r in model_results),
                'avg_fp_rate': np.mean([r['fp_rate'] for r in model_results]),
                'avg_accuracy': np.mean([r['accuracy_normal'] for r in model_results]),
                'avg_synthetic_detection': np.mean([r['synthetic_detection_rate'] for r in model_results])
            }
    
    # Guardar resumen
    summary_filename = f"hyperparameter_summary_{timestamp}.json"
    with open(summary_filename, 'w') as f:
        json.dump(summary, f, indent=2)
    
    # Crear reporte en texto
    text_report_filename = f"hyperparameter_text_report_{timestamp}.txt"
    with open(text_report_filename, 'w') as f:
        f.write("REPORTE DE PRUEBAS DE HIPERPARÁMETROS\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total de configuraciones probadas: {len(all_results)}\n\n")
        
        for model_name, stats in summary.items():
            f.write(f"\n{model_name}\n")
            f.write("-" * 30 + "\n")
            f.write(f"Configuraciones probadas: {stats['total_configurations']}\n")
            f.write(f"Mejor tasa de FP: {stats['best_fp_rate']:.4f}\n")
            f.write(f"Mejor precisión: {stats['best_accuracy']:.4f}\n")
            f.write(f"Mejor detección sintética: {stats['best_synthetic_detection']:.4f}\n")
            f.write(f"Promedio FP: {stats['avg_fp_rate']:.4f}\n")
            f.write(f"Promedio precisión: {stats['avg_accuracy']:.4f}\n")
            f.write(f"Promedio detección sintética: {stats['avg_synthetic_detection']:.4f}\n")
        
        # Top 5 configuraciones por modelo
        f.write("\n\nTOP 5 CONFIGURACIONES POR MODELO\n")
        f.write("=" * 40 + "\n")
        
        for model_name in ['Isolation Forest', 'PCA + Isolation Forest', 'Autoencoder', 'One-Class SVM']:
            model_results = [r for r in all_results if r['model'] == model_name]
            if model_results:
                # Ordenar por score compuesto (baja FP, alta precisión, alta detección sintética)
                for r in model_results:
                    r['composite_score'] = (1 - r['fp_rate']) * r['accuracy_normal'] * r['synthetic_detection_rate']
                
                model_results.sort(key=lambda x: x['composite_score'], reverse=True)
                
                f.write(f"\n{model_name} - Top 5:\n")
                for i, result in enumerate(model_results[:5], 1):
                    f.write(f"{i}. Score: {result['composite_score']:.4f} - ")
                    f.write(f"FP: {result['fp_rate']:.4f}, ")
                    f.write(f"Acc: {result['accuracy_normal']:.4f}, ")
                    f.write(f"SynDet: {result['synthetic_detection_rate']:.4f} - ")
                    
                    # Mostrar parámetros específicos
                    if model_name == 'Isolation Forest':
                        f.write(f"cont:{result['contamination']}, n_est:{result['n_estimators']}, max_samp:{result['max_samples']}")
                    elif model_name == 'PCA + Isolation Forest':
                        f.write(f"n_comp:{result['n_components']}, cont:{result['contamination']}, n_est:{result['n_estimators']}")
                    elif model_name == 'Autoencoder':
                        f.write(f"hidden:{result['hidden_layers']}, max_iter:{result['max_iter']}, thresh:{result['threshold_percentile']}")
                    elif model_name == 'One-Class SVM':
                        f.write(f"nu:{result['nu']}, kernel:{result['kernel']}, gamma:{result['gamma']}")
                    f.write("\n")
    
    print(f"\nReportes generados:")
    print(f"- Resultados completos: {report_filename}")
    print(f"- Resumen: {summary_filename}")
    print(f"- Reporte de texto: {text_report_filename}")
    
    return summary

def main():
    """Función principal que ejecuta todas las pruebas."""
    print("Iniciando pruebas de hiperparámetros...")
    
    # Preparar datos
    X_train, X_test = prepare_data()
    
    all_results = []
    
    # Probar Isolation Forest
    print("\n=== Probando Isolation Forest ===")
    if_results = test_isolation_forest_hyperparameters(X_train, X_test)
    all_results.extend(if_results)
    
    # Probar PCA + Isolation Forest
    print("\n=== Probando PCA + Isolation Forest ===")
    pca_if_results = test_pca_isolation_forest_hyperparameters(X_train, X_test)
    all_results.extend(pca_if_results)
    
    # Probar Autoencoder
    print("\n=== Probando Autoencoder ===")
    ae_results = test_autoencoder_hyperparameters(X_train, X_test)
    all_results.extend(ae_results)
    
    # Probar One-Class SVM
    print("\n=== Probando One-Class SVM ===")
    svm_results = test_one_class_svm_hyperparameters(X_train, X_test)
    all_results.extend(svm_results)
    
    # Generar reporte
    print("\n=== Generando reporte ===")
    summary = generate_report(all_results)
    
    print(f"\nPruebas completadas. Total de configuraciones probadas: {len(all_results)}")

if __name__ == "__main__":
    main() 