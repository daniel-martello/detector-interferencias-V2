import string

from back.src.enacom.prediction_pipeline.pipeline.pipelines_generator import get_fm_pipeline,get_sma_pipeline, get_fm_250_pipeline

class PipelineOrchestrator:
    def __init__(self):
        self.pipelines = {
           "FM": get_fm_pipeline(),
           "SMA": get_sma_pipeline(),
           "FM_250_KHz": get_fm_250_pipeline()
        }

    def predict(self, data) -> (string,float):
        mode = data["mode"]
        if mode not in self.pipelines:
            raise ValueError(f"Pipeline for mode {mode} not found.")
        pipeline = self.pipelines[mode]
        prediction,confidence, rule = pipeline.predict(data)
        return self.map_prediction_result(prediction), confidence, rule

    def map_prediction_result(self,prediction) -> string:
        if prediction == 1:
            return "Normal"
        elif prediction == -1:
            return "Anomalia"
        elif prediction == 2:
            return "Estereo modulado en silencio"
        else:
            return "Piso de ruido"