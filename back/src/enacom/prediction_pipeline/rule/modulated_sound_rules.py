import numpy as np
from scipy.signal import find_peaks, savgol_filter

from back.src.enacom.prediction_pipeline.rule.rule_interface import Rule
from back.src.enacom.prediction_pipeline.rule.rules import normalize_powers_array

try:
    import matplotlib.pyplot as plt  # type: ignore
except ImportError:  # pragma: no cover - matplotlib is optional
    plt = None


class StereoModulatedSilenceDetector:
    """
    Detector experimental para el patrón de "estereo modulado en silencio".

    Esta implementación está basada directamente en el trabajo exploratorio
    realizado en `sandbox_estereo_detection.ipynb`. Se traslada a un módulo
    reutilizable para poder integrarlo al pipeline de reglas.
    """

    def __init__(
        self,
        smooth_window: int = 101,
        polyorder: int = 3,
        prom_min: float = 6,
        min_peaks: int = 3,
        symmetry_threshold: float = 0.09,
        spacing_cv_threshold: float = 0.25,
        spacing_regularity_threshold: float = 0.7,
        fixed_group_spacing: int = 50,
    ):
        self.smooth_window = smooth_window
        self.polyorder = polyorder
        self.prom_min = prom_min
        self.min_peaks = min_peaks
        self.symmetry_threshold = symmetry_threshold
        self.spacing_cv_threshold = spacing_cv_threshold
        self.spacing_regularity_threshold = spacing_regularity_threshold
        self.fixed_group_spacing = fixed_group_spacing
        # Tolerancia interna para mantener equidistancia dentro del grupo
        self.internal_tolerance = 0.2

    # ------------------------------------------------------------------
    # Métricas de simetría
    # ------------------------------------------------------------------
    def calcular_simetria(self, peaks, signal_length):
        """
        Calcula el score de simetría de los picos respecto al centro.

        Returns:
            symmetry_score: 0 = perfectamente simétrico, >0 = menos simétrico
        """
        n = signal_length
        mid = n // 2

        # Dividir picos en izquierda y derecha
        peaks_left = peaks[peaks < mid]
        peaks_right = peaks[peaks >= mid]

        if len(peaks_left) == 0 or len(peaks_right) == 0:
            return 1.0  # No hay simetría posible

        # Reflejar los picos de la derecha para comparar con la izquierda
        peaks_right_reflected = n - 1 - peaks_right[::-1]

        # Normalizar posiciones a [0, 1] dentro de cada mitad
        left_norm = peaks_left / mid
        right_norm = peaks_right_reflected / mid

        # Si tienen diferente cantidad, usar el mínimo
        min_len = min(len(left_norm), len(right_norm))
        if min_len == 0:
            return 1.0

        # Calcular RMSE de las posiciones normalizadas
        symmetry_score = np.sqrt(np.mean((left_norm[:min_len] - right_norm[:min_len]) ** 2))

        return symmetry_score

    # ------------------------------------------------------------------
    # Agrupación de picos equidistantes
    # ------------------------------------------------------------------
    def detectar_subgrupos_equidistantes(
        self, peaks, max_cv=0.25, min_peaks_per_group=1
    ):
        """
        Agrupa picos consecutivos que están dentro del threshold de distancia en el EJE X (muestras).
        Si un pico se pasa del threshold, arranca un nuevo grupo.

        Nota importante:
        Todas las distancias se calculan en el eje X (muestras/posiciones). Cuando el grupo
        tiene 1-2 picos se usa una distancia fija; con 3+ picos se usa la distancia promedio
        del grupo (con tolerancia interna fija) para mantener la equidistancia.
        """
        if len(peaks) < min_peaks_per_group:
            return []

        peaks = np.sort(peaks)
        grupos = []
        grupo_actual = [peaks[0]]
        picos_asignados = set([peaks[0]])

        for i in range(1, len(peaks)):
            pico_actual = peaks[i]
            pico_anterior = peaks[i - 1]
            distancia_x = pico_actual - pico_anterior

            if len(grupo_actual) >= 3:
                distancias_grupo = np.diff(grupo_actual)
                distancia_promedio_grupo = np.mean(distancias_grupo)
                tolerance = distancia_promedio_grupo * (1 + self.internal_tolerance)
            else:
                tolerance = self.fixed_group_spacing

            if distancia_x <= tolerance:
                grupo_actual.append(pico_actual)
                picos_asignados.add(pico_actual)
                continue

            # Cerrar grupo actual
            self._cerrar_grupo(
                grupos,
                grupo_actual,
                max_cv=max_cv,
                min_peaks_per_group=min_peaks_per_group,
            )
            grupo_actual = [pico_actual]
            picos_asignados.add(pico_actual)

        # Procesar el último grupo
        self._cerrar_grupo(
            grupos, grupo_actual, max_cv=max_cv, min_peaks_per_group=min_peaks_per_group
        )

        # Verificar picos sin grupo y agregarlos como grupos individuales
        picos_en_grupos = set()
        for grupo in grupos:
            picos_en_grupos.update(grupo)

        picos_sin_grupo = set(peaks) - picos_en_grupos
        for pico in sorted(picos_sin_grupo):
            grupos.append([pico])

        return grupos

    def _cerrar_grupo(self, grupos, grupo_actual, max_cv, min_peaks_per_group):
        if len(grupo_actual) >= 2:
            distancias_x = np.diff(grupo_actual)
            cv = np.std(distancias_x) / (np.mean(distancias_x) + 1e-9)

            if cv < max_cv and len(grupo_actual) >= min_peaks_per_group:
                grupos.append(grupo_actual.copy())
            else:
                grupos.append(grupo_actual.copy())
        else:
            grupos.append(grupo_actual.copy())

    # ------------------------------------------------------------------
    # Simetría entre grupos
    # ------------------------------------------------------------------
    def calcular_simetria_entre_grupos(self, grupos, signal_length, freqs=None):
        """
        Calcula la simetría basándose en el espaciado entre los centroides de cada grupo.
        Compara los espaciados entre centroides de grupos de la izquierda con los de la derecha.
        Excluye grupos que están justo en el centro y valida que haya la misma cantidad de grupos
        a izquierda y derecha. También valida que el espaciado entre grupos sea aproximadamente 19 kHz.

        Args:
            grupos: Lista de grupos de picos
            signal_length: Longitud de la señal en muestras
            freqs: Array de frecuencias (opcional, necesario para validar espaciado en kHz)

        Returns:
            symmetry_score: 0 = perfectamente simétrico, >0 = menos simétrico
            grupos_izquierda: Lista de grupos en la mitad izquierda (para visualización)
            grupos_derecha: Lista de grupos en la mitad derecha (para visualización)
            spacing_khz: Espaciado promedio entre grupos en kHz (None si no se puede calcular)
        """
        n = signal_length
        mid = n // 2
        # Tolerancia para considerar un grupo "en el centro": ±5% del largo de la señal
        center_tolerance = n * 0.05

        if len(grupos) < 2:
            return 1.0, [], [], None

        grupos_ordenados = sorted(grupos, key=lambda g: np.mean(g))
        
        # Separar grupos: izquierda, centro, derecha
        grupos_izq = []
        grupos_centro = []
        grupos_der = []
        
        for g in grupos_ordenados:
            centroide = np.mean(g)
            if abs(centroide - mid) <= center_tolerance:
                # Grupo en el centro, no se cuenta para ningún lado
                grupos_centro.append(g)
            elif centroide < mid:
                grupos_izq.append(g)
            else:
                grupos_der.append(g)
        
        # Validar que haya al menos 2 grupos (mínimo 1 a cada lado)
        # y que haya la misma cantidad de grupos a izquierda y derecha
        if len(grupos_izq) < 1 or len(grupos_der) < 1:
            # Se requiere al menos 1 grupo a cada lado (mínimo 2 grupos)
            return 1.0, grupos_izq, grupos_der, None
        
        if len(grupos_izq) != len(grupos_der):
            # No hay simetría si las cantidades no coinciden
            return 1.0, grupos_izq, grupos_der, None

        centroides_izq = [np.mean(g) for g in grupos_izq]
        centroides_der = [np.mean(g) for g in grupos_der]

        espaciados_izq = np.diff(centroides_izq) if len(centroides_izq) > 1 else []
        espaciados_der = np.diff(centroides_der) if len(centroides_der) > 1 else []

        if len(espaciados_izq) == 0 or len(espaciados_der) == 0:
            if len(grupos_izq) == 1 and len(grupos_der) == 1:
                centroide_izq = centroides_izq[0]
                centroide_der = centroides_der[0]
                dist_izq_al_centro = mid - centroide_izq
                dist_der_al_centro = centroide_der - mid
                if dist_izq_al_centro > 0 and dist_der_al_centro > 0:
                    symmetry_score = abs(dist_izq_al_centro - dist_der_al_centro) / max(
                        dist_izq_al_centro, dist_der_al_centro
                    )
                    # Calcular espaciado en kHz si hay frecuencias
                    spacing_khz = None
                    if freqs is not None and len(freqs) == n:
                        freq_min = np.min(freqs)
                        freq_max = np.max(freqs)
                        freq_range = freq_max - freq_min
                        if freq_range > 1000:
                            freq_resolution_khz = freq_range / n / 1000.0
                        elif freq_range < 1:
                            freq_resolution_khz = freq_range / n * 1000.0
                        else:
                            freq_resolution_khz = freq_range / n
                        # Espaciado promedio entre el grupo izquierdo y derecho
                        spacing_samples = (dist_izq_al_centro + dist_der_al_centro) / 2.0
                        spacing_khz = spacing_samples * freq_resolution_khz
                    return symmetry_score, grupos_izq, grupos_der, spacing_khz
            return 1.0, grupos_izq, grupos_der, None

        espaciados_der_reflected = espaciados_der[::-1]
        min_len = min(len(espaciados_izq), len(espaciados_der_reflected))

        if min_len == 0:
            return 1.0, grupos_izq, grupos_der, None

        esp_promedio = (np.mean(espaciados_izq) + np.mean(espaciados_der_reflected)) / 2.0

        if esp_promedio > 0:
            diferencias = np.abs(espaciados_izq[:min_len] - espaciados_der_reflected[:min_len])
            diferencias_relativas = diferencias / (esp_promedio + 1e-9)
            symmetry_score = np.mean(diferencias_relativas)
        else:
            diferencias = np.abs(espaciados_izq[:min_len] - espaciados_der_reflected[:min_len])
            symmetry_score = np.mean(diferencias) / (n + 1e-9)

        # Validar que el espaciado entre grupos sea aproximadamente 19 kHz
        if freqs is not None and len(freqs) == n:
            # Calcular resolución de frecuencia
            freq_min = np.min(freqs)
            freq_max = np.max(freqs)
            freq_range = freq_max - freq_min
            
            # Detectar unidades y normalizar a kHz
            # Si el rango es muy grande (> 1000), probablemente está en Hz
            # Si el rango es pequeño (< 1), probablemente ya está en MHz
            if freq_range > 1000:
                # Está en Hz, convertir a kHz
                freq_resolution_khz = freq_range / n / 1000.0
            elif freq_range < 1:
                # Está en MHz, convertir a kHz
                freq_resolution_khz = freq_range / n * 1000.0
            else:
                # Asumir que ya está en kHz
                freq_resolution_khz = freq_range / n
            
            # Calcular espaciado promedio en kHz
            spacing_khz = esp_promedio * freq_resolution_khz
            
            # Validar que esté cerca de 19 kHz (tolerancia de ±2 kHz)
            target_spacing = 19.0  # kHz
            spacing_tolerance = 2.0  # kHz
            if abs(spacing_khz - target_spacing) > spacing_tolerance:
                # El espaciado no es de aproximadamente 19 kHz, no es estéreo
                return 1.0, grupos_izq, grupos_der, spacing_khz
        else:
            spacing_khz = None

        return symmetry_score, grupos_izq, grupos_der, spacing_khz

    # ------------------------------------------------------------------
    # Pipeline de detección
    # ------------------------------------------------------------------
    def detectar(self, signal, freqs=None):
        """
        Ejecuta el pipeline y retorna si se detectó el patrón junto con métricas.
        
        Args:
            signal: Array de potencias
            freqs: Array de frecuencias (opcional, necesario para validar espaciado de 19 kHz)
        """
        signal = np.array(signal, dtype=float)
        n = len(signal)

        win = self.smooth_window
        if win >= n:
            win = n - 1 if n % 2 == 0 else n
        if win % 2 == 0:
            win += 1

        envelope = savgol_filter(signal, win, self.polyorder)
        resid = signal - envelope
        resid_abs = np.abs(resid)

        peaks, props = find_peaks(resid_abs, prominence=self.prom_min)
        n_peaks = len(peaks)

        intermediate = {
            "signal": signal,
            "envelope": envelope,
            "resid": resid,
            "resid_abs": resid_abs,
            "peaks": peaks,
            "peak_props": props,
            "n_peaks": n_peaks,
        }

        if n_peaks < self.min_peaks:
            metrics = {
                "n_peaks": n_peaks,
                "symmetry_score": 1.0,
                "spacing_cv": 1.0,
                "spacing_regularity": 0.0,
                "reason": "insufficient_peaks",
                "n_grupos": 0,
            }
            intermediate["metrics"] = metrics
            return False, metrics, intermediate

        grupos = self.detectar_subgrupos_equidistantes(
            peaks, max_cv=self.spacing_cv_threshold, min_peaks_per_group=2
        )
        n_grupos = len(grupos)
        intermediate["grupos"] = grupos
        intermediate["n_grupos"] = n_grupos

        if n_peaks >= 2:
            peak_distances = np.diff(peaks)
            mean_distance = np.mean(peak_distances)
            std_distance = np.std(peak_distances)
            spacing_cv = std_distance / (mean_distance + 1e-9)
            spacing_regularity = 1.0 / (1.0 + spacing_cv * 5)
        else:
            spacing_cv = 1.0
            spacing_regularity = 0.0

        es_equidistante = n_grupos > 0

        if n_grupos >= 2:
            symmetry_score, grupos_izq, grupos_der, spacing_khz = self.calcular_simetria_entre_grupos(grupos, n, freqs)
            intermediate["grupos_izq"] = grupos_izq
            intermediate["grupos_der"] = grupos_der
            # Identificar grupos en el centro para visualización
            n = len(signal)
            mid = n // 2
            center_tolerance = n * 0.05
            grupos_centro = [g for g in grupos if abs(np.mean(g) - mid) <= center_tolerance]
            intermediate["grupos_centro"] = grupos_centro
        else:
            symmetry_score = self.calcular_simetria(peaks, n)
            grupos_izq = []
            grupos_der = []
            spacing_khz = None
            intermediate["grupos_izq"] = grupos_izq
            intermediate["grupos_der"] = grupos_der
            intermediate["grupos_centro"] = []

        es_simetrico = symmetry_score < self.symmetry_threshold
        
        # Validar que haya la misma cantidad de grupos a izquierda y derecha
        grupos_balanceados = len(grupos_izq) == len(grupos_der)
        
        # Si hay solo 1 grupo de picos, no puede ser detectada como estéreo
        if n_grupos == 1:
            detectado = False
        else:
            # Solo detectar si es simétrico, equidistante Y tiene grupos balanceados
            detectado = es_simetrico and es_equidistante and grupos_balanceados

        metrics = {
            "n_peaks": n_peaks,
            "n_grupos": n_grupos,
            "symmetry_score": symmetry_score,
            "spacing_cv": spacing_cv,
            "spacing_regularity": spacing_regularity,
            "es_simetrico": es_simetrico,
            "es_equidistante": es_equidistante,
            "grupos_balanceados": grupos_balanceados,
            "detectado": detectado,
            "n_grupos_izq": len(grupos_izq),
            "n_grupos_der": len(grupos_der),
            "spacing_khz": spacing_khz,
        }
        intermediate["metrics"] = metrics

        return detectado, metrics, intermediate

    # ------------------------------------------------------------------
    # Visualización (opcional)
    # ------------------------------------------------------------------
    def visualizar(self, intermediate_data, save_path=None):
        if plt is None:
            raise ImportError(
                "matplotlib no está instalado. Instálalo para usar el método visualizar()."
            )

        signal = intermediate_data["signal"]
        envelope = intermediate_data["envelope"]
        resid = intermediate_data["resid"]
        resid_abs = intermediate_data["resid_abs"]
        peaks = intermediate_data["peaks"]
        metrics = intermediate_data.get("metrics", {})

        n = len(signal)
        x = np.arange(n)

        fig = plt.figure(figsize=(16, 12))

        ax1 = plt.subplot(3, 2, 1)
        ax1.plot(x, signal, "b-", linewidth=1.5, label="Señal original", alpha=0.7)
        ax1.plot(x, envelope, "r-", linewidth=2, label="Envelope (Savitzky-Golay)", alpha=0.8)
        ax1.set_xlabel("Muestra")
        ax1.set_ylabel("Potencia (dB)")
        ax1.set_title("Paso 1: Señal Original y Envelope")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2 = plt.subplot(3, 2, 2)
        ax2.plot(x, resid, "g-", linewidth=1, label="Residuo", alpha=0.7)
        ax2.axhline(y=0, color="k", linestyle="--", linewidth=0.5, alpha=0.5)
        ax2.set_xlabel("Muestra")
        ax2.set_ylabel("Residuo (dB)")
        ax2.set_title("Paso 2: Residuo (Señal - Envelope)")
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        ax3 = plt.subplot(3, 2, 3)
        ax3.plot(x, resid_abs, "purple", linewidth=1.5, label="|Residuo|", alpha=0.7)
        if len(peaks) > 0:
            ax3.plot(
                peaks,
                resid_abs[peaks],
                "ro",
                markersize=8,
                label=f"Picos detectados ({len(peaks)})",
                zorder=5,
            )
            prominences = intermediate_data["peak_props"].get("prominence", [])
            for peak_idx, prom in zip(peaks, prominences):
                ax3.plot(
                    [peak_idx, peak_idx],
                    [resid_abs[peak_idx] - prom, resid_abs[peak_idx]],
                    "r--",
                    linewidth=1,
                    alpha=0.5,
                )
        ax3.set_xlabel("Muestra")
        ax3.set_ylabel("|Residuo| (dB)")
        ax3.set_title(f"Paso 3: Picos Prominentes (prominencia ≥ {self.prom_min})")
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        ax4 = plt.subplot(3, 2, 4)
        mid = n // 2
        grupos = intermediate_data.get("grupos", [])
        grupos_izq = intermediate_data.get("grupos_izq", [])
        grupos_der = intermediate_data.get("grupos_der", [])
        ax4.plot(x, resid_abs, "gray", linewidth=1, alpha=0.3, label="|Residuo|")
        ax4.axvline(x=mid, color="k", linestyle="--", linewidth=1, alpha=0.5, label="Centro")

        if len(grupos) > 0:
            colors = plt.cm.tab10(np.linspace(0, 1, len(grupos)))
            for i, grupo in enumerate(grupos_izq):
                color = colors[i % len(colors)]
                grupo_array = np.array(grupo)
                ax4.plot(
                    grupo_array,
                    resid_abs[grupo_array],
                    "o",
                    color=color,
                    markersize=10,
                    label=f"Grupo izq {i + 1} ({len(grupo)} picos)",
                    zorder=5,
                )
                ax4.plot(
                    grupo_array,
                    resid_abs[grupo_array],
                    "-",
                    color=color,
                    linewidth=2,
                    alpha=0.5,
                    zorder=4,
                )

            for i, grupo in enumerate(grupos_der):
                color = colors[(len(grupos_izq) + i) % len(colors)]
                grupo_array = np.array(grupo)
                ax4.plot(
                    grupo_array,
                    resid_abs[grupo_array],
                    "s",
                    color=color,
                    markersize=10,
                    label=f"Grupo der {i + 1} ({len(grupo)} picos)",
                    zorder=5,
                )
                ax4.plot(
                    grupo_array,
                    resid_abs[grupo_array],
                    "-",
                    color=color,
                    linewidth=2,
                    alpha=0.5,
                    zorder=4,
                )
        else:
            peaks_left = peaks[peaks < mid]
            peaks_right = peaks[peaks >= mid]
            if len(peaks_left) > 0:
                ax4.plot(
                    peaks_left,
                    resid_abs[peaks_left],
                    "bo",
                    markersize=8,
                    label="Picos izquierda",
                    zorder=5,
                )
            if len(peaks_right) > 0:
                ax4.plot(
                    peaks_right,
                    resid_abs[peaks_right],
                    "go",
                    markersize=8,
                    label="Picos derecha",
                    zorder=5,
                )

        ax4.set_xlabel("Muestra (eje X)")
        ax4.set_ylabel("|Residuo| (dB)")
        ax4.set_title(f"Paso 4: Agrupaciones de Picos (grupos: {len(grupos)})")
        ax4.legend(fontsize=8, loc="best")
        ax4.grid(True, alpha=0.3)

        ax5 = plt.subplot(3, 2, 5)
        if len(grupos) >= 2:
            grupos_ordenados = sorted(grupos, key=lambda g: np.mean(g))
            centroides = [np.mean(g) for g in grupos_ordenados]
            espaciados = np.diff(centroides)

            centroides_izq = [np.mean(g) for g in grupos_izq] if grupos_izq else []
            centroides_der = [np.mean(g) for g in grupos_der] if grupos_der else []
            espaciados_izq = np.diff(centroides_izq) if len(centroides_izq) > 1 else []
            espaciados_der = np.diff(centroides_der) if len(centroides_der) > 1 else []

            x_pos_izq = range(len(espaciados_izq))
            x_pos_der = range(len(espaciados_izq), len(espaciados_izq) + len(espaciados_der))

            if len(espaciados_izq) > 0:
                ax5.bar(
                    x_pos_izq,
                    espaciados_izq,
                    color="blue",
                    alpha=0.7,
                    label=f"Espaciados izq ({len(espaciados_izq)})",
                    width=0.4,
                )

            if len(espaciados_der) > 0:
                ax5.bar(
                    x_pos_der,
                    espaciados_der,
                    color="green",
                    alpha=0.7,
                    label=f"Espaciados der ({len(espaciados_der)})",
                    width=0.4,
                )

            if len(espaciados_der) > 0 and len(espaciados_izq) > 0:
                espaciados_der_reflected = espaciados_der[::-1]
                min_len = min(len(espaciados_izq), len(espaciados_der_reflected))
                x_pos_reflected = np.array(range(min_len)) + 0.4
                ax5.bar(
                    x_pos_reflected,
                    espaciados_der_reflected[:min_len],
                    color="green",
                    alpha=0.3,
                    edgecolor="green",
                    linewidth=2,
                    label="Der reflejado (simetría)",
                    width=0.4,
                    hatch="///",
                )

            if len(espaciados) > 0:
                mean_esp = np.mean(espaciados)
                ax5.axhline(
                    y=mean_esp,
                    color="r",
                    linestyle="--",
                    linewidth=2,
                    label=f"Media: {mean_esp:.1f} muestras",
                )

            symmetry_score = metrics.get("symmetry_score", 1.0)
            ax5.set_xlabel("Índice de espaciado")
            ax5.set_ylabel("Espaciado (muestras - eje X)")
            ax5.set_title(f"Espaciado entre Grupos (simetría: {symmetry_score:.4f})")
            ax5.legend(fontsize=8)
            ax5.grid(True, alpha=0.3, axis="y")
        else:
            if len(peaks) >= 2:
                peak_distances = np.diff(peaks)
                ax5.bar(
                    range(len(peak_distances)),
                    peak_distances,
                    color="orange",
                    alpha=0.7,
                    label="Distancias entre picos",
                )
                mean_dist = np.mean(peak_distances)
                ax5.axhline(
                    y=mean_dist,
                    color="r",
                    linestyle="--",
                    linewidth=2,
                    label=f"Media: {mean_dist:.1f}",
                )
                ax5.set_xlabel("Par de picos consecutivos")
                ax5.set_ylabel("Distancia (muestras)")
                spacing_cv = metrics.get("spacing_cv", 1.0)
                ax5.set_title(f"Equidistancia (CV: {spacing_cv:.4f})")
                ax5.legend()
                ax5.grid(True, alpha=0.3, axis="y")
            else:
                ax5.text(
                    0.5,
                    0.5,
                    "No hay suficientes grupos\npara analizar espaciado",
                    ha="center",
                    va="center",
                    transform=ax5.transAxes,
                    fontsize=12,
                )
                ax5.set_title("Espaciado entre Grupos")

        ax6 = plt.subplot(3, 2, 6)
        ax6.axis("off")

        summary_text = f"""
        RESUMEN DE DETECCIÓN
        {'='*40}

        Picos detectados: {metrics.get('n_peaks', 0)}
        Grupos equidistantes: {metrics.get('n_grupos', 0)}
          → Grupos izquierda: {metrics.get('n_grupos_izq', 0)}
          → Grupos derecha: {metrics.get('n_grupos_der', 0)}

        SIMETRÍA EN ESPACIADO:
          Score: {metrics.get('symmetry_score', 1.0):.4f}
          Umbral: {self.symmetry_threshold}
          Estado: {'✓ SIMÉTRICO' if metrics.get('es_simetrico', False) else '✗ NO SIMÉTRICO'}

        EQUIDISTANCIA:
          CV global: {metrics.get('spacing_cv', 1.0):.4f}
          Umbral CV: {self.spacing_cv_threshold}
          Regularidad: {metrics.get('spacing_regularity', 0.0):.4f}
          Umbral reg.: {self.spacing_regularity_threshold}
          Estado: {'✓ EQUIDISTANTE' if metrics.get('es_equidistante', False) else '✗ NO EQUIDISTANTE'}

        ESPACIADO ENTRE GRUPOS:
          Espaciado promedio: {f"{metrics.get('spacing_khz', 0):.2f} kHz" if metrics.get('spacing_khz') is not None else 'N/A'}
          {'(Objetivo: 19 kHz)' if metrics.get('spacing_khz') is not None else ''}

        {'='*40}
        RESULTADO: {'✓ DETECTADO' if metrics.get('detectado', False) else '✗ NO DETECTADO'}
        {'='*40}
        """

        ax6.text(
            0.1,
            0.5,
            summary_text,
            fontsize=11,
            family="monospace",
            verticalalignment="center",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
        )

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches="tight")
            plt.close()  # Cerrar la figura para liberar memoria
        else:
            plt.show()


class StereoModulatedSilenceRule(Rule):
    """
    Wrapper que integra el detector al framework de reglas existente.
    """

    def __init__(
        self,
        smooth_window=101,
        polyorder=3,
        prom_min=5,
        min_peaks=3,
        symmetry_threshold=0.09,
        spacing_cv_threshold=0.25,
        spacing_regularity_threshold=0.7,
        fixed_group_spacing=50,
    ):
        super().__init__("stereo_modulated_silence")
        self.detector = StereoModulatedSilenceDetector(
            smooth_window=smooth_window,
            polyorder=polyorder,
            prom_min=prom_min,
            min_peaks=min_peaks,
            symmetry_threshold=symmetry_threshold,
            spacing_cv_threshold=spacing_cv_threshold,
            spacing_regularity_threshold=spacing_regularity_threshold,
            fixed_group_spacing=fixed_group_spacing,
        )
        self._last_metrics = None

    def apply(self, data) -> int:
        signal = normalize_powers_array(data["powers"])
        # Obtener frecuencias si están disponibles (pasar sin convertir, la función detectar las manejará)
        freqs = None
        if "freqs" in data:
            freqs = np.array(data["freqs"], dtype=float)
        detected, metrics, _ = self.detector.detectar(signal, freqs)
        self._last_metrics = metrics
        return 2 if detected else 1

    def computeConfidence(self, signal, prediction) -> float:
        metrics = self._last_metrics

        if metrics is None:
            # Si no hay métricas previas, ejecutar detección rápida
            _, metrics, _ = self.detector.detectar(signal)

        symmetry_score = metrics.get("symmetry_score", 1.0)
        spacing_cv = metrics.get("spacing_cv", 1.0)
        spacing_regularity = metrics.get("spacing_regularity", 0.0)
        n_grupos = metrics.get("n_grupos", 0)

        symmetry_conf = max(
            0.0, 1.0 - symmetry_score / (self.detector.symmetry_threshold + 1e-9)
        )
        spacing_cv_conf = max(
            0.0, 1.0 - spacing_cv / (self.detector.spacing_cv_threshold + 1e-9)
        )
        spacing_reg_conf = min(
            1.0, spacing_regularity / (self.detector.spacing_regularity_threshold + 1e-9)
        )
        group_conf = min(1.0, n_grupos / max(self.detector.min_peaks, 1))

        confidence = np.mean([symmetry_conf, spacing_cv_conf, spacing_reg_conf, group_conf])

        if prediction == 1:
            confidence = 1 - confidence

        return round(float(np.clip(confidence, 0, 1) * 100), 2)

