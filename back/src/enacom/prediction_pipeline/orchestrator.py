from back.src.enacom.prediction_pipeline.pipeline.pipelines_generator import get_fm_pipeline,get_sma_pipeline

class PipelineOrchestrator:
    def __init__(self):
        self.pipelines = {
           "FM": get_fm_pipeline(),
           "SMA": get_sma_pipeline()
        }

    def predict(self, mode, signal) -> (int,float):
        if mode not in self.pipelines:
            raise ValueError(f"Pipeline for mode {mode} not found.")
        pipeline = self.pipelines[mode]
        return pipeline.predict(signal)
