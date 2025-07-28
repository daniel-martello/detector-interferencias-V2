from sklearn.covariance import EllipticEnvelope
import numpy as np

def train_elliptic_envelope(X_train, contamination=0.01):
    ee = EllipticEnvelope(contamination=contamination)
    ee.fit(X_train)
    return ee

def predict_elliptic_envelope(model, X_test):
    y_pred = model.predict(X_test)
    return y_pred 