import joblib
from scipy.ndimage import uniform_filter1d

from back.src.enacom.prediction_pipeline.rule.rule_interface import Rule
import numpy as np

class BellShapeRule(Rule):

    def __init__(self, threshold,center,left,right):
        self.threshold = threshold
        self.center = center
        self.left = left
        self.right = right

    def apply(self, data) -> int:
        signal = np.array(data["powers"])
        left = signal[self.left - 5:self.left+5]
        center = signal[self.center - 5:self.center + 5]
        right = signal[self.right - 5:self.right + 5]
        mean_left, mean_center, mean_right = np.mean(left), np.mean(center), np.mean(right)

        if (mean_center - mean_left > self.threshold) and (mean_center - mean_right > self.threshold):
            return 1
        return -1

    def computeConfidence(self, signal, prediction) -> float:
        return 100


class SpuriousRule(Rule):

    def __init__(self, comparison_region,region):
        self.comparison_region = comparison_region
        self.region = region

    def apply(self, data) -> int:
        signal = np.array(data["powers"])
        signal_region = signal[self.region[0]:self.region[1]]
        comparison_point = np.max(signal[self.comparison_region[0]:self.comparison_region[1]])
        if np.max(signal_region) > comparison_point:
            return -1
        return 1

    def computeConfidence(self, signal, prediction) -> float:
        return 100

class PreTraiendModelRule(Rule):

    def __init__(self,model_path,range_path):
        self.model = joblib.load(model_path)
        self.range = joblib.load(range_path)

    def apply(self, data) -> int:
        signal = np.array(data["powers"])
        return self.model.predict(signal.reshape(1, -1))[0]

    def computeConfidence(self, signal, prediction) -> float:
        conf = self.model.decision_function(signal.reshape(1, -1))[0]
        return self._compute(conf,prediction, *self.range)

    def _compute(self, conf, pred, min_score, max_score):
        conf_scaled = (conf - min_score) / (max_score - min_score)
        conf_scaled = np.clip(conf_scaled, 0, 1)

        if pred == -1:
            conf_scaled = 1 - conf_scaled

        return round(conf_scaled * 100, 2)


class NoiseThresholdRule(Rule):
    def apply(self, data) -> int:
        noise_threshold = data["noise_threshold"]
        signal = np.array(data["powers"])
        if np.max(signal) < noise_threshold:
            return 0

    def computeConfidence(self, signal, prediction) -> float:
        return 100


class PeakRule(Rule):
    def _init_(self, window_size=5, threshold_factor=3.0):
        self.window_size = window_size
        self.threshold_factor = threshold_factor

    def apply(self, signal: np.ndarray) -> int:
        """
        Aplica la regla: detecta si hay algún punto cuyo valor
        es mayor que threshold_factor * promedio local.
        """
        if len(signal) < self.window_size:
            return 1  # no hay suficiente información, lo consideramos normal

        # media local suavizada
        local_mean = uniform_filter1d(signal, size=self.window_size, mode='reflect')

        # detección de picos (supera el umbral relativo)
        peaks_mask = signal > self.threshold_factor * local_mean

        # si hay algún pico significativo → anomalía
        if np.any(peaks_mask):
            return -1
        return 1

    def computeConfidence(self, signal, prediction) -> float:
        return 100