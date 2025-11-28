import joblib
import pickle
from scipy.ndimage import uniform_filter1d

from back.src.enacom.prediction_pipeline.rule.rule_interface import Rule
import numpy as np
from scipy.signal import find_peaks, savgol_filter
from scipy.fft import rfft, rfftfreq

def normalize_powers_array(powers):
    """
    Convierte cualquier array/lista/tupla con strings o floats,
    reemplaza comas por puntos y devuelve un numpy array de floats.
    """
    # Convertir a lista para facilitar procesamiento
    if isinstance(powers, np.ndarray):
        powers = powers.tolist()

    # Normalizar cada elemento
    normalized = []
    for item in powers:
        if isinstance(item, str):
            item = item.replace(",", ".")
        normalized.append(float(item))

    return np.array(normalized, dtype=float)

class SymmetryRule(Rule):

    def __init__(self, smooth_window=101 ,polyorder=3, threshold=0.75,windowsize=32):
        super().__init__("symmetry")
        self.threshold = threshold
        self.smooth_window = smooth_window
        self.polyorder = polyorder
        self.window_size = windowsize


    def detectar_ripple(self, y):
        """
        Devuelve:
            ripple_detectado (True/False)
            n_peaks (cantidad de picos prominentes)
        """

        y = np.array(y, dtype=float)
        n = len(y)
        # -----------------------------------
        # 1) Suavizado Savitzky-Golay (envelope)
        # -----------------------------------
        win = self.smooth_window


        # tamaño válido
        if win >= n:
            win = n - 1 if n % 2 == 0 else n
        if win % 2 == 0:
            win += 1


        envelope = savgol_filter(y, win, self.polyorder)

        # -----------------------------------
        # 2) Residuo y valor absoluto
        # -----------------------------------
        resid = y - envelope
        resid_abs = np.abs(resid)
        return resid_abs

    def apply(self, data):
        y = np.array(data["powers"], dtype=float)
        x = self.detectar_ripple(y)

        mid = len(x) // 2
        left = x[:mid]
        right = x[mid:][::-1]

        m = (len(left) // self.window_size) * self.window_size
        left = left[:m]
        right = right[:m]

        # ---- 2. dividir en ventanas ----
        L = left.reshape(-1, self.window_size)
        R = right.reshape(-1, self.window_size)

        # ---- 3. diferencia por ventana ----
        diffs = np.mean(np.abs(L - R), axis=1)
        print("max: ",max(diffs))

        # ---- 4. si alguna ventana excede el threshold ⇒ ANOMALÍA ----
        if np.any(diffs > self.threshold):
            return -1
        return 1



    def computeConfidence(self, signal, prediction):
        # confianza: qué tan lejos estoy del threshold
        mid = len(signal) // 2
        left = signal[:mid]
        right = signal[mid:][::-1]

        left_n = (left - left.mean()) / (left.std() + 1e-9)
        right_n = (right - right.mean()) / (right.std() + 1e-9)

        rmse = np.sqrt(np.mean((left_n - right_n)**2))

        # mapea RMSE a un valor de 0 a 1
        conf = 1 - min(rmse / (self.threshold*2), 1)

        # si pred es ANOMALIA (-1)
        if prediction == -1:
            conf = 1 - conf

        return round(conf, 2)



    def computeConfidence(self, signal, prediction):
        # confianza: qué tan lejos estoy del threshold
        mid = len(signal) // 2
        left = signal[:mid]
        right = signal[mid:][::-1]

        left_n = (left - left.mean()) / (left.std() + 1e-9)
        right_n = (right - right.mean()) / (right.std() + 1e-9)

        rmse = np.sqrt(np.mean((left_n - right_n)**2))

        # mapea RMSE a un valor de 0 a 1
        conf = 1 - min(rmse / (self.threshold*2), 1)

        # si pred es ANOMALIA (-1)
        if prediction == -1:
            conf = 1 - conf

        return round(conf, 2)

class RippleRule(Rule):

    def __init__(self,
                 smooth_window=101,
                 polyorder=3,
                 prom_min=3.5,     # prominencia mínima para contar ripple
                 min_peaks=1):     # cantidad mínima de picos prominentes
        """
        Detector de ripple basado EXCLUSIVAMENTE en:
           - residuo (señal - tendencia suave)
           - picos prominentes (find_peaks)
        """

        super().__init__("ripple_detector_peaks")

        self.smooth_window = smooth_window
        self.polyorder = polyorder
        self.prom_min = prom_min
        self.min_peaks = min_peaks


    def detectar_ripple(self, y):
        """
        Devuelve:
            ripple_detectado (True/False)
            n_peaks (cantidad de picos prominentes)
        """

        y = np.array(y, dtype=float)
        n = len(y)

        # -----------------------------------
        # 1) Suavizado Savitzky-Golay (envelope)
        # -----------------------------------
        win = self.smooth_window

        # tamaño válido
        if win >= n:
            win = n - 1 if n % 2 == 0 else n
        if win % 2 == 0:
            win += 1

        envelope = savgol_filter(y, win, self.polyorder)

        # -----------------------------------
        # 2) Residuo y valor absoluto
        # -----------------------------------
        resid = y - envelope
        resid_abs = np.abs(resid)

        # -----------------------------------
        # 3) Detección de picos prominentes
        # -----------------------------------
        peaks, props = find_peaks(
            resid_abs,
            prominence=self.prom_min
        )

        n_peaks = len(peaks)

        # -----------------------------------
        # 4) Decisión basada SOLO en peaks
        # -----------------------------------
        hay_ripple = (n_peaks >= self.min_peaks)

        return hay_ripple, n_peaks



    def apply(self, data):
        """
        data:
            {
                "freqs": [...],
                "powers": [...]
            }
        """

        y = np.array(data["powers"], dtype=float)

        ripple, n_peaks = self.detectar_ripple(y)

        # anómala si hay ripple
        if ripple:
            return -1
        else:
            return 1


    def computeConfidence(self, signal, prediction):
        """
        Calcula la confianza basándose en:
        - Cantidad de picos detectados
        - Prominencia promedio de los picos
        """
        y = np.array(signal, dtype=float)
        n = len(y)
        
        # Recalcular el ripple para obtener los picos y sus propiedades
        win = self.smooth_window
        if win >= n:
            win = n - 1 if n % 2 == 0 else n
        if win % 2 == 0:
            win += 1
        
        envelope = savgol_filter(y, win, self.polyorder)
        resid = y - envelope
        resid_abs = np.abs(resid)
        
        # Obtener picos con sus propiedades (incluyendo prominencia)
        peaks, props = find_peaks(
            resid_abs,
            prominence=self.prom_min
        )
        
        n_peaks = len(peaks)
        prominences = props.get("prominence", [])
        mean_prominence = np.mean(prominences) if len(prominences) > 0 else 0
        
        # Calcular confianza basada en cantidad de picos y prominencia
        # Normalizar la cantidad de picos (asumiendo que 5+ picos es muy confiable)
        peaks_score = min(n_peaks / 5.0, 1.0)
        
        # Normalizar la prominencia promedio (asumiendo que prom_min*2 es muy confiable)
        prom_score = min(mean_prominence / (self.prom_min * 2), 1.0) if mean_prominence > 0 else 0
        
        # Combinar ambos scores (promedio ponderado: 60% cantidad, 40% prominencia)
        confidence = 0.6 * peaks_score + 0.4 * prom_score
        
        # Si la predicción es -1 (ripple detectado), usar la confianza directamente
        # Si la predicción es 1 (sin ripple), invertir la confianza
        if prediction == 1:  # Sin ripple
            confidence = 1.0 - confidence
        
        # Asegurar un mínimo de confianza (por ejemplo, 0.5) para evitar valores muy bajos
        confidence = max(0.5, min(1.0, confidence))
        
        return round(confidence * 100, 2)

class HighestPointInMiddleRule(Rule):

    def __init__(self, window=200):
        super().__init__("highest_point_middle")
        self.window = window

    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])

        # Índice del máximo real
        idx_max = np.argmax(signal)

        # Centro del espectro
        mid = len(signal) // 2

        # Ventana alrededor del centro
        left = mid - self.window
        right = mid + self.window

        # Condición: pico dentro de la ventana central
        passed = (left <= idx_max <= right)

        return 1 if passed else -1

    def computeConfidence(self, signal, prediction) -> float:
        return 100

class PreTraiendModelRule(Rule):

    def __init__(self, model_path, range_path, name):
        super().__init__(name)
        self.model = joblib.load(model_path)
        self.range = joblib.load(range_path)

    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])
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

    def __init__(self):
        super().__init__("NoiseThresholdRule")

    def apply(self, data) -> int:
        noise_threshold = data["noise_threshold"]
        signal = normalize_powers_array(data["powers"])
        if np.max(signal) < noise_threshold:
            return 0

    def computeConfidence(self, signal, prediction) -> float:
        return 100

class GaussianShapeRule(Rule):

    GAUSS_A     = 0.8493945491954131
    GAUSS_X0    = -0.005217929255529304
    GAUSS_SIGMA = 0.7901617809341367
    GAUSS_C     = 0.055984127546686316
    N_POINTS    = 1024

    def __init__(self, threshold_rmse=0.25):
        super().__init__("gaussian_shape")
        self.threshold_rmse = threshold_rmse

    # -------------------------
    # Helpers
    # -------------------------

    def normalize_signal(self, x):
        mn, mx = np.min(x), np.max(x)
        return (x - mn) / (mx - mn + 1e-12)

    def reinterpolar(self, freqs, amps):
        # normalizar amplitud
        amps_norm = self.normalize_signal(amps)

        # grilla uniforme
        f_uniform = np.linspace(freqs.min(), freqs.max(), self.N_POINTS)

        # interpolar sobre la grilla
        amp_interp = np.interp(f_uniform, freqs, amps_norm)

        return f_uniform, amp_interp

    def gauss_global(self, xnorm):
        return (self.GAUSS_A *
                np.exp(-((xnorm - self.GAUSS_X0) ** 2) /
                       (2 * (self.GAUSS_SIGMA ** 2))) +
                self.GAUSS_C)


    def apply(self, data):

        freqs = np.array(data["freqs"], dtype=float)
        powers = np.array(data["powers"], dtype=float)

        # 1) Reinterpolar & normalizar amplitud
        f_uniform, y_interp = self.reinterpolar(freqs, powers)

        # 2) Normalizar eje X
        x_norm = (f_uniform - f_uniform.mean()) / (f_uniform.std() + 1e-12)

        # 3) Gaussiana esperada
        y_gauss = self.gauss_global(x_norm)

        # 4) RMSE
        rmse = np.sqrt(np.mean((y_interp - y_gauss) ** 2))

        # regla: “cuanto más cerca de Gauss, más normal”
        passed = rmse < self.threshold_rmse

        if passed:
            return 1
        else:
            return -1

    def computeConfidence(self, signal, prediction):
        """
        Confianza basada en la distancia del RMSE al threshold.
        """
        # Generar freqs normalizados
        n = len(signal)
        freqs = np.linspace(0, 1, n)
        powers = np.array(signal, dtype=float)
        
        # Recalcular RMSE
        f_uniform, y_interp = self.reinterpolar(freqs, powers)
        x_norm = (f_uniform - f_uniform.mean()) / (f_uniform.std() + 1e-12)
        y_gauss = self.gauss_global(x_norm)
        rmse = np.sqrt(np.mean((y_interp - y_gauss) ** 2))
        
        # Mapear RMSE a confianza basado en la distancia al threshold
        # La confianza refleja qué tan lejos está el RMSE del threshold
        # Mayor distancia = mayor confianza, cerca del threshold = menor confianza
        
        if prediction == 1:  # Normal
            # Cuando es normal, rmse < threshold_rmse
            # Distancia desde el threshold: cuanto mayor la distancia, mayor la confianza
            if rmse < self.threshold_rmse:
                distance_from_threshold = self.threshold_rmse - rmse
                # Normalizar: distancia de 0 a threshold → confianza de 0.5 a 1.0
                # Cuando rmse está muy cerca del threshold (distancia pequeña) → confianza baja
                # Cuando rmse está muy lejos del threshold (distancia grande) → confianza alta
                distance_ratio = distance_from_threshold / self.threshold_rmse
                conf = 0.5 + distance_ratio * 0.5  # De 0.5 a 1.0
            else:
                # No debería pasar si prediction == 1, pero por seguridad
                conf = 0.5
        else:  # Anómalo (prediction == -1)
            # Cuando es anómalo, rmse >= threshold_rmse
            # Distancia desde el threshold: cuanto mayor la distancia, mayor la confianza
            if rmse >= self.threshold_rmse:
                distance_from_threshold = rmse - self.threshold_rmse
                # Normalizar: distancia de 0 a threshold → confianza de 0.5 a 1.0
                # Cuando rmse está muy cerca del threshold (distancia pequeña) → confianza baja
                # Cuando rmse está muy lejos del threshold (distancia grande) → confianza alta
                distance_ratio = distance_from_threshold / self.threshold_rmse
                conf = 0.5 + min(distance_ratio, 1.0) * 0.5  # De 0.5 a 1.0
            else:
                # No debería pasar si prediction == -1, pero por seguridad
                conf = 0.5
        
        # Asegurar un mínimo de confianza
        conf = max(0.5, min(1.0, conf))
        return round(conf * 100, 2)

class PeakRule(Rule):
    """
    Detecta una anomalía si el promedio de una ventana corta
    supera significativamente el promedio de una ventana larga.

    Esto detecta "colinas" y "regiones" elevadas, no solo picos agudos.
    """

    def __init__(self, name, short_window=5, long_window=50, db_threshold=8.0):
        # Ventana corta para detectar el pico (tu idea de 5)
        super().__init__(name)
        self.short_window = short_window
        # Ventana larga para establecer la línea de base local
        self.long_window = long_window

        # Umbral de diferencia entre los dos promedios
        # (Generalmente más bajo que en tu PeakRule original)
        self.db_threshold = db_threshold

    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])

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
        """
        Confianza basada en qué tan lejos está la diferencia máxima del threshold.
        """
        signal = normalize_powers_array(signal)
        
        if len(signal) < self.long_window:
            return 50.0  # Confianza baja si no hay suficientes datos
        
        # Recalcular diff_db
        mean_short = uniform_filter1d(signal, size=self.short_window, mode="reflect")
        mean_long = uniform_filter1d(signal, size=self.long_window, mode="reflect")
        diff_db = mean_short - mean_long
        
        # Obtener la diferencia máxima
        max_diff = np.max(diff_db)
        
        # Mapear max_diff a confianza (más determinante)
        # Si max_diff < threshold: confianza alta en normal (cuanto más bajo, más confianza)
        # Si max_diff >= threshold: confianza alta en anomalía (cuanto más alto, más confianza)
        if max_diff < self.db_threshold:
            # Normal: confianza aumenta cuando max_diff disminuye
            # Normalizar: max_diff de 0 a threshold → confianza de 1.0 a 0.75
            # Usar función más agresiva para valores más altos
            ratio = max_diff / self.db_threshold
            conf = 1.0 - (ratio ** 0.5) * 0.25  # De 1.0 a 0.75, pero más rápido hacia 1.0
        else:
            # Anómalo: confianza aumenta cuando max_diff aumenta
            # Normalizar: max_diff de threshold a threshold*1.5 → confianza de 0.75 a 1.0
            excess_ratio = (max_diff - self.db_threshold) / (self.db_threshold * 0.5)
            conf = 0.75 + min(excess_ratio, 1.0) * 0.25  # De 0.75 a 1.0
        
        # Invertir si prediction == 1 (normal)
        if prediction == 1:
            conf = 1.0 - conf
        
        # Aumentar el mínimo de confianza para ser más determinante
        conf = max(0.7, min(1.0, conf))
        return round(conf * 100, 2)

class XGboostRule(Rule):

    def __init__(self, model_path, range_path,name):
        super().__init__(name)
        self.model = joblib.load(model_path)
        self.range = joblib.load(range_path)


    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])
        normalized_signal = normalize_signal(signal)
        features = extract_morpho_features(normalized_signal)
        prediction = self.model.predict(features.reshape(1, -1))[0]
        return self.mapPrediction(prediction)

    def computeConfidence(self, signal, prediction) -> float:
        normalized_signal = normalize_signal(signal)
        features = extract_morpho_features(normalized_signal)
        score_raw = self.model.predict_proba(features.reshape(1, -1))[0][1]
        score_norm = (score_raw - self.range["min"]) / (self.range["max"] - self.range["min"] + 1e-9)
        score_norm = np.clip(score_norm, 0, 1)
        if prediction == 1:
            return score_norm
        else:
            return 1 - score_norm

    def mapPrediction(self,prediction):
        if prediction == 0:
            return 1
        if prediction == 1:
            return -1

class IFRule(Rule):

    def __init__(self, model_path, range_path, name):
        super().__init__(name)
        self.model = joblib.load(model_path)
        self.range = joblib.load(range_path)

    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])
        
        normalized_signal = normalize_signal(signal)
        features = extract_morpho_features(normalized_signal)

        pred = self.model.predict(features.reshape(1, -1))[0]
        return pred  # Isolation Forest ya devuelve 1 (normal) o -1 (anómalo)

    def computeConfidence(self, signal, prediction) -> float:
        normalized_signal = normalize_signal(signal)
        features = extract_morpho_features(normalized_signal)

        # 🔥 MUY IMPORTANTE: usar el MISMO score que usaste para guardar el rango
        score_raw = -self.model.decision_function(features.reshape(1, -1))[0]

        return self._compute(score_raw, prediction, self.range)

    def _compute(self, score_raw, pred, range):
        min_score = range["min"]
        max_score = range["max"]

        # normalizar a 0–1
        conf_scaled = (score_raw - min_score) / (max_score - min_score + 1e-9)
        conf_scaled = np.clip(conf_scaled, 0, 1)

        # Si es normal (pred=1) → confianza = 1 − score
        #Si es anómalo (pred=-1) → confianza = score
        if pred == 1:   # normal
            confidence = 1 - conf_scaled
        else:           # anomalía
            confidence = conf_scaled

        return round(confidence * 100, 2)

class OscillatoryInterferenceRule(Rule):
    """
    Detecta interferencias oscilatorias repetitivas en cualquier parte de la señal.
    Este tipo de interferencia se caracteriza por:
    - Patrones oscilatorios repetitivos con "dientes" hacia abajo
    - Alta periodicidad en el espectro de frecuencias
    - Valles repetitivos con espaciado regular
    - Cambios bruscos y repetitivos en la señal
    """
    
    def __init__(self, 
                 min_oscillations=5,
                 periodicity_threshold=0.17,
                 roughness_ratio_threshold=1.9,
                 valley_prominence=0.05,
                 spacing_cv_threshold=0.5,
                 many_valleys_threshold=15):
        super().__init__("oscillatory_interference")
        self.min_oscillations = min_oscillations
        self.periodicity_threshold = periodicity_threshold
        self.roughness_ratio_threshold = roughness_ratio_threshold
        self.valley_prominence = valley_prominence
        self.spacing_cv_threshold = spacing_cv_threshold
        self.many_valleys_threshold = many_valleys_threshold
    
    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])
        
        if len(signal) < 50:
            return 1  # Señal muy corta, no se puede analizar
        
        # Normalizar la señal para análisis
        signal_norm = normalize_signal(signal)
        
        # Método 1: Detectar periodicidad usando FFT en toda la señal
        fft_vals = np.abs(rfft(signal_norm))
        fft_vals = fft_vals / (np.sum(fft_vals) + 1e-9)
        
        # Buscar picos en el espectro (excluyendo DC)
        if len(fft_vals) > 1:
            spectral_peaks, props = find_peaks(fft_vals[1:], prominence=0.01)
            # Si hay picos significativos en el espectro, indica periodicidad
            max_spectral_peak = np.max(fft_vals[1:]) if len(fft_vals) > 1 else 0
            has_periodicity = max_spectral_peak > self.periodicity_threshold
        else:
            has_periodicity = False
        
        # Método 2: Detectar valles (picos negativos) repetitivos en toda la señal
        # Invertir la señal para detectar valles como picos
        inverted = -signal_norm
        valleys, valley_props = find_peaks(inverted, prominence=self.valley_prominence)
        
        # Contar valles significativos
        n_valleys = len(valleys)
        has_repetitive_valleys = n_valleys >= self.min_oscillations
        
        # Método 3: Analizar regularidad en el espaciado de valles
        # Si los valles están espaciados de manera regular, es más probable que sea una interferencia
        has_regular_spacing = False
        if n_valleys >= 3:
            valley_distances = np.diff(valleys)
            if len(valley_distances) > 0:
                # Coeficiente de variación: si es bajo, los valles están espaciados regularmente
                cv = np.std(valley_distances) / (np.mean(valley_distances) + 1e-9)
                has_regular_spacing = cv < self.spacing_cv_threshold
        
        # Método 4: Comparar rugosidad local vs global
        # Dividir la señal en ventanas y buscar regiones con alta rugosidad
        window_size = len(signal_norm) // 4
        if window_size > 10:
            local_roughness = []
            for i in range(0, len(signal_norm) - window_size, window_size // 2):
                window = signal_norm[i:i+window_size]
                roughness = np.sum(np.abs(np.diff(window))) / len(window)
                local_roughness.append(roughness)
            
            if len(local_roughness) > 0:
                global_roughness = np.sum(np.abs(np.diff(signal_norm))) / len(signal_norm)
                max_local_roughness = np.max(local_roughness)
                # Si alguna región local es significativamente más rugosa que el promedio global
                has_high_roughness = max_local_roughness > global_roughness * self.roughness_ratio_threshold
            else:
                has_high_roughness = False
        else:
            has_high_roughness = False
        
        # Método 5: Análisis de la segunda derivada (cambios bruscos repetitivos)
        dx = np.diff(signal_norm)
        d2x = np.diff(dx)
        # Contar cambios bruscos (segunda derivada alta)
        abrupt_changes = np.sum(np.abs(d2x) > np.std(d2x) * 2)
        has_abrupt_changes = abrupt_changes > len(d2x) * 0.1  # Más del 10% de cambios bruscos
        
        # Combinar evidencia: si hay múltiples indicadores, es una interferencia oscilatoria
        evidence_count = sum([
            has_periodicity,
            has_repetitive_valleys,
            has_regular_spacing,
            has_high_roughness,
            has_abrupt_changes
        ])
        
        # Si hay muchos valles repetitivos, es una señal fuerte de interferencia oscilatoria
        # Ajustar la lógica: si hay muchos valles (>= many_valleys_threshold) y al menos 2 indicadores más
        # O si hay periodicidad clara con otros indicadores
        many_valleys = n_valleys >= self.many_valleys_threshold
        
        # Evidencia fuerte: periodicidad clara CON rugosidad alta O muchos valles (15+) con rugosidad alta
        # Reducir el umbral de "muchos valles" de 20 a 15 para detectar más casos
        # También considerar casos con 12+ valles si tienen rugosidad muy alta (>2.0)
        very_many_valleys = n_valleys >= 15
        many_valleys_with_high_roughness = n_valleys >= 12 and has_high_roughness
        
        # Calcular rugosidad para usar umbral más flexible
        window_size = len(signal_norm) // 4
        roughness_ratio_value = 0
        if window_size > 10:
            local_roughness = []
            for i in range(0, len(signal_norm) - window_size, window_size // 2):
                window = signal_norm[i:i+window_size]
                roughness = np.sum(np.abs(np.diff(window))) / len(window)
                local_roughness.append(roughness)
            if len(local_roughness) > 0:
                global_roughness = np.sum(np.abs(np.diff(signal_norm))) / len(signal_norm)
                max_local_roughness = np.max(local_roughness)
                roughness_ratio_value = max_local_roughness / (global_roughness + 1e-9)
        
        # Si hay periodicidad alta y muchos valles, usar umbral de rugosidad más flexible (1.7 en lugar de 1.9)
        has_moderate_roughness = roughness_ratio_value > 1.7
        
        # Periodicidad muy alta (>0.22) es un indicador muy fuerte de interferencia oscilatoria
        very_high_periodicity = max_spectral_peak > 0.22
        some_valleys = n_valleys >= 9  # Al menos algunos valles
        
        # Evidencia fuerte: 
        # 1. Periodicidad CON rugosidad alta (1.9+)
        # 2. Periodicidad CON rugosidad moderada (1.7+) - caso especial para periodicidad alta
        # 3. Periodicidad muy alta (>0.22) CON algunos valles (9+) - caso especial
        # 4. Periodicidad CON muchos valles (15+) Y rugosidad moderada (1.7+)
        # 5. Muchos valles (15+) con rugosidad alta
        # 6. 12+ valles con rugosidad muy alta
        strong_evidence = (has_periodicity and has_high_roughness) or \
                         (has_periodicity and has_moderate_roughness) or \
                         (very_high_periodicity and some_valleys) or \
                         (has_periodicity and very_many_valleys and has_moderate_roughness) or \
                         (very_many_valleys and has_high_roughness) or \
                         many_valleys_with_high_roughness
        
        # Si hay evidencia fuerte, requerir solo 2 indicadores
        # Si no hay evidencia fuerte, requerir 3 indicadores
        required_evidence = 2 if strong_evidence else 3
        
        if evidence_count >= required_evidence:
            return -1
        
        return 1
    
    def computeConfidence(self, signal, prediction) -> float:
        if prediction == 1:
            return 100.0
        
        # Calcular confianza basada en la fuerza de los indicadores
        signal_norm = normalize_signal(signal)
        
        if len(signal_norm) < 20:
            return 50.0
        
        # Calcular métricas en toda la señal
        fft_vals = np.abs(rfft(signal_norm))
        fft_vals = fft_vals / (np.sum(fft_vals) + 1e-9)
        max_spectral_peak = np.max(fft_vals[1:]) if len(fft_vals) > 1 else 0
        
        inverted = -signal_norm
        valleys, valley_props = find_peaks(inverted, prominence=self.valley_prominence)
        n_valleys = len(valleys)
        
        # Calcular rugosidad global y local
        global_roughness = np.sum(np.abs(np.diff(signal_norm))) / len(signal_norm)
        window_size = len(signal_norm) // 4
        max_local_roughness = global_roughness
        if window_size > 10:
            for i in range(0, len(signal_norm) - window_size, window_size // 2):
                window = signal_norm[i:i+window_size]
                roughness = np.sum(np.abs(np.diff(window))) / len(window)
                max_local_roughness = max(max_local_roughness, roughness)
        
        roughness_ratio = max_local_roughness / (global_roughness + 1e-9)
        
        # Regularidad del espaciado de valles
        spacing_regularity = 0.0
        if n_valleys >= 3:
            valley_distances = np.diff(valleys)
            if len(valley_distances) > 0:
                cv = np.std(valley_distances) / (np.mean(valley_distances) + 1e-9)
                spacing_regularity = max(0, 1.0 - cv / 0.3)  # 1.0 si CV=0, 0 si CV>=0.3
        
        # Normalizar métricas a 0-1
        periodicity_score = min(max_spectral_peak / self.periodicity_threshold, 2.0) / 2.0
        valleys_score = min(n_valleys / (self.min_oscillations * 2), 1.0)
        roughness_score = min((roughness_ratio - 1.0) / (self.roughness_ratio_threshold - 1.0), 1.0)
        
        # Confianza promedio (incluyendo regularidad de espaciado)
        confidence = (periodicity_score + valleys_score + roughness_score + spacing_regularity) / 4.0
        confidence = max(0.5, min(1.0, confidence))  # Clamp entre 0.5 y 1.0
        
        return round(confidence * 100, 2)

def normalize_signal(x):
        min_val = np.min(x)
        max_val = np.max(x)
        if max_val - min_val < 1e-9:
            return np.zeros_like(x)
        return (x - min_val) / (max_val - min_val)

def extract_morpho_features(x):

        # ========================================================
        # Forzar a que x sea un array NumPy 1D
        # ========================================================
        x = np.array(x, dtype=float).flatten()

        dx = np.diff(x)
        d2x = np.diff(dx)

        if len(dx) < 3:
            return np.zeros(18)

        # --------------------------
        # 1) Básicas
        # --------------------------
        energia = np.sum(dx ** 2)
        curv = np.mean(np.abs(d2x))
        max_slope = np.max(np.abs(dx))

        # --------------------------
        # 2) Picos seguros
        # --------------------------
        peaks, props = find_peaks(x, prominence=0.05)
        n_peaks = len(peaks)

        prominences = props.get("prominence", [])
        mean_prom = np.mean(prominences) if len(prominences) > 0 else 0
        mean_peak_dist = np.mean(np.diff(peaks)) if n_peaks > 1 else 0

        # --------------------------
        # 3) FFT
        # --------------------------
        fft_vals = np.abs(rfft(x))
        fft_vals /= (np.sum(fft_vals) + 1e-9)

        freqs = rfftfreq(len(x))
        spectral_centroid = np.sum(freqs * fft_vals)
        spectral_entropy = -np.sum(fft_vals * np.log(fft_vals + 1e-12))

        # --------------------------
        # 4) Rugosidad
        # --------------------------
        rug = np.sum(np.abs(dx))

        # --------------------------
        # 5) Arc length (arreglado)
        # --------------------------
        arc_length = np.sum(np.sqrt(1 + dx ** 2))

        # --------------------------
        # 6) HF/LF ratio
        # --------------------------
        N = len(fft_vals)
        hf = np.sum(fft_vals[int(0.6 * N):])
        lf = np.sum(fft_vals[:int(0.3 * N)])
        hf_lf_ratio = hf / (lf + 1e-9)

        # --------------------------
        # 7) Ajuste lineal (m + R²)
        # --------------------------
        xs = np.arange(len(x))

        try:
            m, b = np.polyfit(xs, x, 1)
        except:
            m, b = 0, np.mean(x)

        y_pred = m * xs + b
        ss_res = np.sum((x - y_pred) ** 2)
        ss_tot = np.sum((x - np.mean(x)) ** 2)
        r2 = 1 - ss_res / (ss_tot + 1e-9)

        # --------------------------
        # 8) Ajuste cuadrático
        # --------------------------
        try:
            coef_quad = np.polyfit(xs, x, 2)[0]
        except:
            coef_quad = 0

        # --------------------------
        # 9) Global stats
        # --------------------------
        mean_level = x.mean()
        std_level = x.std()

        return np.array([
            energia,
            curv,
            max_slope,
            n_peaks,
            spectral_centroid,
            spectral_entropy,
            np.std(dx),
            np.std(d2x),
            rug,
            arc_length,
            hf_lf_ratio,
            mean_prom,
            mean_peak_dist,
            m,
            r2,
            coef_quad,
            mean_level,
            std_level
        ])


class MultiModalRule(Rule):

    def __init__(self, max_allowed_multicuts=3, levels=30):
        super().__init__("MultiModalRule")
        self.max_allowed_multicuts = max_allowed_multicuts
        self.num_levels = levels

    def _smooth_and_norm(self, y):
        y = np.array(y, dtype=float)

        # Suavizado leve (opcional)
        w = min(len(y) // 30 | 1, 51)
        if w >= 5:
            y = savgol_filter(y, w, 3)

        # Normalización a [0, 1]
        y -= y.min()
        if y.max() > 0:
            y /= y.max()

        return y

    def _count_components(self, mask):
        # Cuenta cuántos bloques True hay
        return int(np.sum((~mask[:-1] & mask[1:])) + (mask[0]))

    def apply(self, data) -> int:
        y = self._smooth_and_norm(data["powers"])

        levels = np.linspace(0.35, 0.85, self.num_levels)
        multicuts = 0

        for L in levels:
            mask = (y >= L)
            compon = self._count_components(mask)

            # Normal: compon = 1 (un solo intervalo)
            if compon >= 2:
                multicuts += 1

        self.last_metrics = {
            "multicuts": multicuts
        }

        # Regla final simple
        if multicuts > self.max_allowed_multicuts:
            return -1  # anomalía
        else:
            return 1  # normal

    def computeConfidence(self, signal, prediction) -> float:
        if not hasattr(self, "last_metrics"):
            return 0.5

        multicuts = self.last_metrics["multicuts"]

        # A más multicortes, más confianza en anomalía
        if prediction == -1:
            conf = np.tanh((multicuts - self.max_allowed_multicuts) / 3)
        else:
            conf = np.tanh((self.max_allowed_multicuts - multicuts) / 3)

        return float(max(0.0, min(1.0, conf)))

class AsymmetryRule(Rule):

    def __init__(self, side_len=600, offset=100, threshold=0.16):
        super().__init__("asymmetry")
        self.side_len = side_len
        self.offset = offset
        self.threshold = threshold

    # ======================================================
    # Helpers EXACTOS del script
    # ======================================================
    def _extraer_amplitud(self, signal):
        signal = np.array(signal)
        if signal.ndim == 2:
            return signal[:, 1]
        return signal

    def _detrend_cuadratico(self, y):
        n = len(y)
        x = np.arange(n)

        coeffs = np.polyfit(x, y, 2)
        trend  = np.polyval(coeffs, x)

        y_d = y - trend
        return y_d, coeffs

    def _suavizar_sg(self, y_norm):
        # MISMA FIRMA QUE EL SCRIPT
        return savgol_filter(y_norm, window_length=31, polyorder=3)

    # ======================================================
    # APPLY → devuelve 1 (normal) o -1 (anómala)
    # ======================================================
    def apply(self, data):

        # -------------------------
        # 1) Preprocesamiento
        # -------------------------
        y = self._extraer_amplitud(data["powers"]).astype(float)

        # normalización global EXACTA al script
        y_norm = (y - y.mean()) / (y.std() + 1e-12)

        # suavizado SG EXACTO al script
        y_smooth = self._suavizar_sg(y_norm)

        N = len(y_smooth)
        off = self.offset
        L   = self.side_len

        # -------------------------
        # 2) Cortes EXACTOS
        # -------------------------
        left_raw  = y_smooth[off : off + L]
        right_raw = y_smooth[-off - L : -off][::-1]

        # -------------------------
        # 3) Detrend cuadrático EXACTO
        # -------------------------
        left,  _ = self._detrend_cuadratico(left_raw)
        right, _ = self._detrend_cuadratico(right_raw)

        # -------------------------
        # 4) Métrica EXACTA DEL SCRIPT
        #    (sin normalización individual)
        # -------------------------

        rmse = np.sqrt(np.mean((left - right)**2))
        print("Symmetry RMSE:", rmse)
        # -------------------------
        # 5) Clasificación
        # -------------------------
        return 1 if rmse < self.threshold else -1


    # ======================================================
    # computeConfidence → mismo estilo que otras reglas
    # ======================================================
    def computeConfidence(self, signal, prediction):

        y = self._extraer_amplitud(signal).astype(float)

        # normalización EXACTA al script
        y_norm = (y - y.mean()) / (y.std() + 1e-12)

        # suavizado SG EXACTO
        y_smooth = self._suavizar_sg(y_norm)

        N = len(y_smooth)
        off = self.offset
        L   = self.side_len

        # costados EXACTOS
        left_raw  = y_smooth[off : off + L]
        right_raw = y_smooth[-off - L : -off][::-1]

        left,  _ = self._detrend_cuadratico(left_raw)
        right, _ = self._detrend_cuadratico(right_raw)

        rmse = np.sqrt(np.mean((left - right)**2))

        # mapeo simple a confianza ∈ [0,1]
        conf = 1 - min(rmse / (self.threshold * 2), 1)

        # invertir si es anómala
        if prediction == -1:
            conf = 1 - conf

        return round(conf, 2)

class GaussianGMMRule(Rule):
    """
    Regla basada en Gaussian Mixture Model.
    Usa score_samples para calcular log-likelihood y determinar si es normal o anomalía.
    Retorna: -1 (anomalía) o 1 (normal)
    """
    
    def __init__(self, model_path, name="Gaussian GMM Rule", threshold_percentile=10):
        super().__init__(name)
        # Cargar modelo (puede ser .pkl o .joblib)
        if model_path.suffix == '.pkl':
            with open(model_path, 'rb') as f:
                model_dict = pickle.load(f)
        else:
            model_dict = joblib.load(model_path)
        
        self.model = model_dict['model']
        self.scaler = model_dict['scaler']
        self.threshold_percentile = threshold_percentile
        self.target_length = 1000  # Longitud estándar usada en entrenamiento
        
        # Cargar umbral guardado durante el entrenamiento (si existe)
        if 'threshold' in model_dict:
            self.threshold = model_dict['threshold']
        else:
            # Umbral por defecto si no está guardado
            self.threshold = 5660.0
    
    def _normalize_signal_length(self, signal):
        """Normaliza la señal a la longitud estándar (1000 puntos)."""
        if len(signal) == self.target_length:
            return signal
        
        # Interpolar a longitud fija
        signal_interp = np.interp(
            np.linspace(0, len(signal) - 1, self.target_length),
            np.arange(len(signal)),
            signal
        )
        return signal_interp
    
    def apply(self, data) -> int:
        """
        Aplica el modelo Gaussian GMM.
        Retorna: -1 (anomalía) o 1 (normal)
        """
        signal = normalize_powers_array(data["powers"])
        
        # Normalizar longitud
        signal_normalized = self._normalize_signal_length(signal)
        
        # Escalar
        signal_scaled = self.scaler.transform(signal_normalized.reshape(1, -1))
        
        # Calcular log-likelihood
        score = self.model.score_samples(signal_scaled)[0]
        
        # Usar umbral guardado durante el entrenamiento
        # Para Gaussian GMM, scores más bajos indican menor probabilidad (anomalía)
        # Si el score está por debajo del umbral, es anomalía
        if score < self.threshold:
            return -1  # Anomalía
        else:
            return 1   # Normal
    
    def computeConfidence(self, signal, prediction) -> float:
        """
        Calcula la confianza basada en el log-likelihood score.
        """
        signal = normalize_powers_array(signal)
        
        # Normalizar longitud
        signal_normalized = self._normalize_signal_length(signal)
        
        # Escalar
        signal_scaled = self.scaler.transform(signal_normalized.reshape(1, -1))
        
        # Calcular log-likelihood
        score = self.model.score_samples(signal_scaled)[0]
        
        # Normalizar score a [0, 1] usando percentiles
        # Para Gaussian GMM, los scores son log-likelihoods que pueden ser positivos o negativos
        # Usar un rango típico de scores para normalizar
        # Estos valores podrían ajustarse basándose en estadísticas del entrenamiento
        min_score = 5000  # Valor mínimo esperado (basado en entrenamiento: ~5700)
        max_score = 6000  # Valor máximo esperado
        
        # Normalizar
        score_norm = (score - min_score) / (max_score - min_score + 1e-9)
        score_norm = np.clip(score_norm, 0, 1)
        
        # Si es normal (pred=1), confianza alta = score alto
        # Si es anomalía (pred=-1), confianza alta = score bajo
        if prediction == 1:  # Normal
            confidence = score_norm
        else:  # Anomalía
            confidence = 1 - score_norm
        
        return round(confidence * 100, 2)



import joblib
import numpy as np
from scipy.signal import savgol_filter, find_peaks
from scipy.stats import skew, kurtosis
from scipy.stats import entropy as scipy_entropy


class IsolationForestRule(Rule):

    def __init__(self, model_path, range_path, name):
        super().__init__(name)
        self.model = joblib.load(model_path)   # Isolation Forest entrenado
        self.range = joblib.load(range_path)   # dict {"min":..., "max":...}

    # ==========================================================
    #        -------------   PREPROCESAMIENTO   -------------
    # ==========================================================

    def extraer_amplitud(self, signal):
        """Recibe array 1D o Nx2 (freq, nivel), devuelve vector 1D del nivel."""
        signal = np.asarray(signal, dtype=float)
        # Si es 2D (Nx2), extraer la segunda columna
        if signal.ndim == 2 and signal.shape[1] == 2:
            return signal[:, 1]
        # Si es 1D, devolverlo directamente
        return signal.flatten()

    def detrend_lineal(self, y):
        """Quita pendiente lineal."""
        n = len(y)
        x = np.arange(n)
        a, b = np.polyfit(x, y, 1)
        trend = a * x + b
        return y - trend

    def suavizar(self, y, window=31, polyorder=3):
        """Suavizado opcional Savitzky-Golay."""
        if window >= len(y):
            return y
        return savgol_filter(y, window, polyorder)

    def normalizar_por_senal(self, y):
        """Media 0, desvío 1."""
        mu = y.mean()
        sigma = y.std() + 1e-8
        return (y - mu) / sigma

    def preprocesar_signal(self, signal, smooth=False):
        """
        Pipeline FM:
        1) Extraer amplitud
        2) Detrend lineal
        3) Suavizado opcional
        4) Normalización por señal
        """
        y = self.extraer_amplitud(signal)
        y = self.detrend_lineal(y)

        if smooth:
            y = self.suavizar(y)

        y = self.normalizar_por_senal(y)
        return y

    # ==========================================================
    #        -------------   FEATURE ENGINEERING   -------------
    # ==========================================================

    def extract_features(self, y):
        """
        Extrae 12 features óptimas para espectros FM.
        """
        y = np.asarray(y)
        N = len(y)

        # Pico
        peak_idx = np.argmax(y)
        peak_val = y[peak_idx]

        # FWHM
        half = peak_val / 2
        left = np.where(y[:peak_idx] <= half)[0]
        right = np.where(y[peak_idx:] <= half)[0]

        fwhm_left = peak_idx - left[-1] if len(left) > 0 else 0
        fwhm_right = right[0] if len(right) > 0 else 0
        fwhm = fwhm_left + fwhm_right

        # Ripple
        ripple_peaks, _ = find_peaks(y, distance=5)
        ripple_count = len(ripple_peaks)

        # RMS residual
        smooth = savgol_filter(y, 31, 3)
        residual = y - smooth
        rms_residual = np.sqrt(np.mean(residual**2))

        # Simetría
        left_side = y[:peak_idx]
        right_side = y[peak_idx:]
        L = min(len(left_side), len(right_side))
        corr = np.corrcoef(left_side[:L], right_side[:L])[0, 1] if L > 0 else 0

        # Asimetría global
        sk = skew(y)
        kt = kurtosis(y)

        # Peak-to-peak
        ptp_amp = np.max(y) - np.min(y)

        # Core energy ratio
        core_radius = 40
        i0 = max(0, peak_idx - core_radius)
        i1 = min(N, peak_idx + core_radius)
        core_energy = np.sum(y[i0:i1]**2)
        total_energy = np.sum(y**2) + 1e-8
        core_ratio = core_energy / total_energy

        # Asimetría del ancho
        asym_ratio = fwhm_left / (fwhm_right + 1e-8)

        # FFT centroid (real)
        freqs = np.arange(N)
        energy = y**2
        fft_centroid = np.sum(freqs * energy) / (np.sum(energy) + 1e-8)

        # Entropía espectral
        p = np.abs(y)
        p = p / (np.sum(p) + 1e-12)
        spec_entropy = scipy_entropy(p)

        return np.array([
            peak_val,
            fwhm,
            ripple_count,
            rms_residual,
            corr,
            sk,
            kt,
            ptp_amp,
            core_ratio,
            asym_ratio,
            fft_centroid,
            spec_entropy
        ])

    # ==========================================================
    #                     APPLY (PREDICCIÓN)
    # ==========================================================

    def apply(self, data) -> int:
        """
        data["powers"]: array 1D de potencias
        Isolation Forest devuelve:
         1  = normal
        -1  = anomalía
        """
        # Preprocesamiento FM
        signal = normalize_powers_array(data["powers"])
        normalized_signal = self.preprocesar_signal(signal)

        # Features
        features = self.extract_features(normalized_signal)

        # Predict
        prediction = self.model.predict(features.reshape(1, -1))[0]

        return prediction  # ✔ Convención igual a IF: 1 normal, -1 anómala

    # ==========================================================
    #                    CONFIDENCE SCORE
    # ==========================================================

    def computeConfidence(self, signal, prediction) -> float:
        """
        signal: array 1D de potencias
        score_samples() → score continuo
        """
        # Asegurar que signal es un array 1D
        if isinstance(signal, np.ndarray):
            signal = np.asarray(signal, dtype=float).flatten()
        else:
            signal = normalize_powers_array(signal)
        normalized_signal = self.preprocesar_signal(signal)
        features = self.extract_features(normalized_signal)

        score_raw = self.model.score_samples(features.reshape(1, -1))[0]

        # Normalización usando rango de TRAIN
        score_norm = (score_raw - self.range["min"]) / (self.range["max"] - self.range["min"] + 1e-9)
        score_norm = float(np.clip(score_norm, 0, 1))

        if prediction == 1:     # normal
            return round(score_norm * 100, 2)
        else:                   # anomalía
            return round((1 - score_norm) * 100, 2)

import numpy as np
from scipy.signal import savgol_filter, find_peaks
from scipy.stats import skew, kurtosis, entropy as scipy_entropy



import numpy as np
from scipy.signal import savgol_filter
from scipy.stats import entropy as scipy_entropy
import joblib


import numpy as np
from abc import ABC, abstractmethod
import joblib
from scipy.stats import kurtosis, skew
from scipy.signal import savgol_filter
from scipy.integrate import simpson


class MahalanobisFMRule(Rule):

    def __init__(self, model_path, name="MahalanobisFMRule"):
        super().__init__(name)

        obj = joblib.load(model_path)

        self.scaler = obj["scaler"]
        self.pca = obj["pca"]
        self.mu = obj["mu"]
        self.cov_inv = obj["cov_inv"]
        self.threshold = float(obj["thr"])

    # --------------------------------------------------------------------
    #                     PREPROCESAMIENTO
    # --------------------------------------------------------------------

    def extract_y(self, signal):
        """Acepta Nx2 o vector 1D"""
        signal = np.asarray(signal, dtype=float)
        if signal.ndim == 1:
            return signal.astype(float)
        return signal[:, 1].astype(float)

    # --------------------------------------------------------------------
    #                     FEATURES GLOBALES
    # --------------------------------------------------------------------

    def extract_global_features(self, x):
        return [
            np.mean(x),
            np.std(x),
            np.max(x),
            np.min(x),
            skew(x),
            kurtosis(x),
            np.mean(np.abs(np.diff(x))),
            np.std(np.diff(x))
        ]

    # --------------------------------------------------------------------
    #                     FEATURES LOCALES
    #                      (window = 200)
    # --------------------------------------------------------------------

    def extract_local_features(self, x, window=200):
        N = len(x)
        mid = N // 2

        left = x[mid - window: mid]
        right = x[mid: mid + window]

        if len(left) != window or len(right) != window:
            return [0, 0, 0]

        L = savgol_filter(left, 31, 3)
        R = savgol_filter(right, 31, 3)

        # 1) peak shift
        peak_shift = np.argmax(L) - np.argmax(R)

        # 2) area asymmetry
        area_asym = simpson(L) - simpson(R)

        # 3) slope bias
        slope_bias = np.mean(np.abs(np.diff(L))) - np.mean(np.abs(np.diff(R)))

        return [peak_shift, area_asym, slope_bias]

    # --------------------------------------------------------------------
    #                      FEATURE EXTRACTION COMPLETO
    # --------------------------------------------------------------------

    def extract_features(self, x):
        """Produce exactamente 11 features como en entrenamiento."""
        feats = self.extract_global_features(x)
        feats += self.extract_local_features(x, window=200)
        return np.array(feats, dtype=float).reshape(1, -1)

    # --------------------------------------------------------------------
    #                            APPLY
    # --------------------------------------------------------------------

    def apply(self, data):
        """
        Retorna 1 (normal) o -1 (anomalia)
        """

        y = self.extract_y(data["powers"])

        # Extraer features
        feats = self.extract_features(y)      # (1, 11)

        # scaler → pca
        z = self.scaler.transform(feats)      # (1, 11)
        z = self.pca.transform(z)[0]          # (8,)

        # distancia de Mahalanobis
        diff = z - self.mu
        d2 = float(diff.T @ self.cov_inv @ diff)
        self.last_d2 = d2

        # decisión
        return -1 if d2 > self.threshold else 1

    # --------------------------------------------------------------------
    #                         COMPUTE CONFIDENCE
    # --------------------------------------------------------------------

    def computeConfidence(self, signal, prediction):
        if not hasattr(self, "last_d2"):
            return 0.5

        d2 = self.last_d2
        thr = self.threshold

        if prediction == -1:  # anomalía
            return float(np.clip((d2 / thr) - 1, 0, 1))
        else:                 # normal
            return float(np.clip(1 - (d2 / thr), 0, 1))
