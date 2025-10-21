class Pipeline:
    def __init__(self, rules):
        self.rules = rules

    def predict(self,signal) -> (int,float):
        pred = 1
        for rule in self.rules:
            prediction = rule.apply(signal)
            pred = prediction
            if prediction == -1:
                return -1, rule.computeConfidence(signal,prediction)
        return 1 , self.rules[::-1].computeConfidence(signal,pred)
