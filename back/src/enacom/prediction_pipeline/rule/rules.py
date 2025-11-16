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
    """
    Detecta una anomalía si el promedio de una ventana corta
    supera significativamente el promedio de una ventana larga.

    Esto detecta "colinas" y "regiones" elevadas, no solo picos agudos.
    """

    def __init__(self, short_window=5, long_window=50, db_threshold=10.0):
        # Ventana corta para detectar el pico (tu idea de 5)
        self.short_window = short_window
        # Ventana larga para establecer la línea de base local
        self.long_window = long_window

        # Umbral de diferencia entre los dos promedios
        # (Generalmente más bajo que en tu PeakRule original)
        self.db_threshold = db_threshold

    def apply(self, data) -> int:
        signal = np.array(data["powers"])

        if len(signal) < self.long_window:
            return 1  # No hay suficientes datos para la ventana larga

        # 1. Promedio de la ventana corta (el "pico")
        mean_short = uniform_filter1d(signal, size=self.short_window, mode="reflect")

        # 2. Promedio de la ventana larga (la "línea de base local")
        mean_long = uniform_filter1d(signal, size=self.long_window, mode="reflect")

        # 3. Diferencia entre el pico local y su base local
        diff_db = mean_short - mean_long

        # 4. Comprobar si alguna región supera el umbral
        peaks_mask = diff_db > self.db_threshold

        if np.any(peaks_mask):
            return -1  # Anomalía: se encontró una región de pico

        return 1  # Normal

    def computeConfidence(self, signal, prediction) -> float:
        # Puedes implementar una lógica de confianza más adelante
        return 100