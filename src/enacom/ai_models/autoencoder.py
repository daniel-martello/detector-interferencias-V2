from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
import numpy as np

# Entrena un autoencoder simple para detección de anomalías usando MLPRegressor

def train_autoencoder(X_train, hidden_layer_sizes=(8,), max_iter=200, random_state=42):
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_train)
    
    # Crear autoencoder usando MLPRegressor
    autoencoder = MLPRegressor(
        hidden_layer_sizes=hidden_layer_sizes,
        max_iter=max_iter,
        random_state=random_state,
        verbose=0
    )
    
    # Entrenar el autoencoder para reconstruir los datos
    autoencoder.fit(X_scaled, X_scaled)
    return scaler, autoencoder

def predict_autoencoder(scaler, autoencoder, X_test, threshold=None):
    X_scaled = scaler.transform(X_test)
    X_pred = autoencoder.predict(X_scaled)
    mse = np.mean(np.power(X_scaled - X_pred, 2), axis=1)
    if threshold is None:
        threshold = np.percentile(mse, 99)  # Por defecto, umbral en el percentil 99
    y_pred = (mse > threshold).astype(int)
    return y_pred, mse 