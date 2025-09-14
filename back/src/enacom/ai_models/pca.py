from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
import numpy as np

# Entrena un modelo PCA + Isolation Forest para detección de anomalías

def train_pca_iforest(X_train, n_components=2, contamination=0.01, n_estimators=100, max_samples='auto', random_state=42):
    pca = PCA(n_components=n_components, random_state=random_state)
    X_pca = pca.fit_transform(X_train)
    model = IsolationForest(
        contamination=contamination,
        n_estimators=n_estimators,
        max_samples=max_samples,
        random_state=random_state
    )
    model.fit(X_pca)
    return pca, model


def predict_pca_iforest(pca, model, X_test):
    X_pca = pca.transform(X_test)
    return model.predict(X_pca), model.decision_function(X_pca) 