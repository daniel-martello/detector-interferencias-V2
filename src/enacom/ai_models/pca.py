from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
import numpy as np

# Entrena un modelo PCA + Isolation Forest para detección de anomalías

def train_pca_iforest(X_train, n_components=2):
    pca = PCA(n_components=n_components, random_state=42)
    X_pca = pca.fit_transform(X_train)
    model = IsolationForest(contamination=0.01, random_state=42)
    model.fit(X_pca)
    return pca, model

def predict_pca_iforest(pca, model, X_test):
    X_pca = pca.transform(X_test)
    return model.predict(X_pca), model.decision_function(X_pca) 