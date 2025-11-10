import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path
import plotly.graph_objects as go
import plotly.offline as pyo
from back.src.enacom.data_classes.sweep import Sweep
class Plot:

    def generate_frequency_plot(self,sweep: Sweep, output_dir: str = "plots") -> str:
        """
        Genera un gráfico de frecuencia vs potencia y lo guarda en un archivo HTML

        Args:
            sweep: Objeto Sweep con freqs y powers
            output_dir: Directorio donde guardar el gráfico

        Returns:
            str: Ruta del archivo HTML generado
        """
        # Crear directorio si no existe
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Crear el gráfico
        fig = go.Figure()

        # Agregar línea de frecuencia vs potencia
        fig.add_trace(go.Scatter(
            x=sweep.freqs,
            y=sweep.powers,
            mode='lines+markers',
            name=f'{sweep.mode} Sweep',
            line=dict(color='blue', width=1),
            marker=dict(size=0.7, color='red')
        ))

        # Configurar el layout
        fig.update_layout(
            title=f'Análisis de Frecuencia - {sweep.mode}',
            xaxis_title='Frecuencia (Hz)',
            yaxis_title='Potencia (dBm)',
            template='plotly_white',
            hovermode='x unified',
            showlegend=True
        )

        # Configurar ejes
        fig.update_xaxes(
            gridcolor='lightgray',
            gridwidth=0.5,
            zeroline=True,
            zerolinecolor='black',
            zerolinewidth=1
        )

        fig.update_yaxes(
            gridcolor='lightgray',
            gridwidth=0.5,
            zeroline=True,
            zerolinecolor='black',
            zerolinewidth=1
        )

        # Generar nombre de archivo único
        timestamp_str = sweep.timestamp.strftime("%Y%m%d_%H%M%S")
        filename = f"{sweep.mode}_sweep_{timestamp_str}.html"
        filepath = os.path.join(output_dir, filename)

        # Guardar como HTML
        pyo.plot(fig, filename=filepath, auto_open=False)

        return filepath

    def generate_with_matplotlib(self, sweep: Sweep, center, output_dir: str = "plots") -> str:
        """
        Genera un gráfico estilo espectro (similar al que te pasaron) usando matplotlib
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        #print(sweep)
        # Convertir freqs a numpy array
        freqs_array = np.array(sweep.freqs)
        
        # Detectar si las frecuencias están en MHz o Hz
        # Si el máximo es menor a 1000, probablemente ya están en MHz
        max_freq = np.max(freqs_array)
        if max_freq < 1000:
            # Las frecuencias ya están en MHz, usar directamente
            freqs_mhz = freqs_array
        else:
            # Las frecuencias están en Hz, convertir a MHz
            freqs_mhz = freqs_array / 1e6

        plt.figure(figsize=(12, 4))

        # Línea estilo espectro
        plt.plot(
            freqs_mhz,
            sweep.powers,
            color="dodgerblue",
            linewidth=1
        )

        # Etiquetas y estilo
        plt.xlabel("Frecuencia (MHz)", fontsize=12)
        plt.ylabel("Potencia (dBm)", fontsize=12)

        # Configurar eje Y correctamente: valores altos arriba (-60), bajos abajo (-140)
        # En potencia: valores menos negativos son más altos
        # Por ejemplo: -60 dBm > -140 dBm, entonces -60 debe estar arriba
        max_power = max(sweep.powers)  # Por ejemplo: -60 (más alto, menos negativo)
        min_power = min(sweep.powers)  # Por ejemplo: -140 (más bajo, más negativo)
        
        # Establecer límites: primer valor es la parte superior del gráfico
        # Queremos max_power (ej: -60) arriba y min_power (ej: -140) abajo
        plt.ylim(min_power - 5, max_power + 5)  # De abajo (-145) a arriba (-55)

        # Ticks similares al de ellos
        plt.xticks(np.linspace(min(freqs_mhz), max(freqs_mhz), 5))

        # Estilo minimalista (sin grilla pesada)
        plt.grid(False)
        plt.tight_layout()

        # Guardar
        timestamp_str = sweep.timestamp.strftime("%Y%m%d_%H%M%S")
        center_str = f"{center:.2f}".rstrip('0').rstrip('.')
        filename = f"{sweep.mode}_sweep_{center_str}_{timestamp_str}.png"
        filepath = os.path.join(output_dir, filename)
        plt.savefig(filepath, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close()

        return filename