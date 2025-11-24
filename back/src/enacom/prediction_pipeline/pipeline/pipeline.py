import numpy as np
from back.src.enacom.prediction_pipeline.rule.rules import normalize_powers_array

class Pipeline:
    def __init__(self, rules):
        self.rules = rules

    def predict(self,data) -> (int,float):
        pred = 1
        signal = np.array(data["powers"])
        for rule in self.rules:
            prediction = rule.apply(data)
            pred = prediction
            if prediction == -1 or prediction == 0 or prediction == 2:
                return prediction, rule.computeConfidence(signal,prediction), rule.name
        return 1 , self.rules[-1].computeConfidence(signal,pred), rule.name
