from sklearn.neighbors import LocalOutlierFactor
import numpy as np

def train_lof(X_train, n_neighbors=20, contamination=0.01):
    lof = LocalOutlierFactor(n_neighbors=n_neighbors, contamination=contamination, novelty=True)
    lof.fit(X_train)
    return lof

def predict_lof(model, X_test):
    y_pred = model.predict(X_test)
    return y_pred
