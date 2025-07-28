from sklearn.ensemble import IsolationForest

def train_isolation_forest(X_train, contamination=0.01, n_estimators=100, max_samples='auto', random_state=42):
    model = IsolationForest(
        contamination=contamination,
        n_estimators=n_estimators,
        max_samples=max_samples,
        random_state=random_state
    )
    model.fit(X_train)
    return model

def predect_isolation_forest(model, X_test):
    return model.predict(X_test), model.decision_function(X_test)
