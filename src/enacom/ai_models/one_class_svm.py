from sklearn.svm import OneClassSVM

def train_svm(X_train):
    model = OneClassSVM(kernel='rbf', gamma='auto', nu=0.01)
    model.fit(X_train)
    return model

def predict_svm(model, X_test):
    return model.predict(X_test), model.decision_function(X_test)
