from sklearn.ensemble import IsolationForest

def train_isolation_forest(X_train):
    model = IsolationForest(contamination=0.01, random_state=42)
    model.fit(X_train)
    return model

def predect_isolation_forest(model, X_test):
    return model.predict(X_test), model.decision_function(X_test)
