#!/usr/bin/env python3
"""
Generador de gráficos de frecuencia vs potencia para ENACOM
Solo genera gráficos cuando se detecta una anomalía (predicción = -1)
"""

from datetime import datetime
import plotly.graph_objects as go
import plotly.offline as pyo
from pathlib import Path
import os
import numpy as np

def generate_anomaly_plot(mode: str, freqs: list, powers: list, timestamp: datetime, 
                          prediction: int, output_dir: str = "anomaly_plots") -> str:
    """
    Genera un gráfico de anomalía cuando la predicción es -1
    
    Args:
        mode: Modo del sweep (FM, SMA, etc.)
        freqs: Lista de frecuencias en Hz
        powers: Lista de potencias en dBm
        timestamp: Timestamp del sweep
        prediction: Resultado de la predicción (-1 = anomalía, 1 = normal)
        output_dir: Directorio donde guardar los gráficos de anomalía
        
    Returns:
        str: Ruta del archivo HTML generado o None si no es anomalía
    """
    if prediction != -1:
        return None
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=freqs,
        y=powers,
        mode='lines',
        name=f'{mode} Sweep - ANOMALÍA',
        line=dict(color='#2E86AB', width=1.5),
        hovertemplate='<b>Frecuencia:</b> %{x:,.0f} Hz<br>' +
                     '<b>Potencia:</b> %{y:.1f} dBm<br>' +
                     '<b>Estado:</b> ANOMALÍA DETECTADA<br>' +
                     '<extra></extra>'
    ))
    
    
    fig.update_layout(
        title=f'🚨 ANOMALÍA DETECTADA - {mode} - {timestamp.strftime("%Y-%m-%d %H:%M:%S")}',
        xaxis_title='Frecuencia',
        yaxis_title='Potencia (dBm)',
        template='plotly_white',
        hovermode='x unified',
        showlegend=True,
        height=700,
        width=1200,
        title_font_size=20,
        title_font_color='red',
        plot_bgcolor='rgba(255, 240, 240, 0.1)',
        paper_bgcolor='white'
    )
    
    _configure_axes_for_frequency(fig, freqs, powers)
    _add_anomaly_annotations(fig, freqs, powers, mode)
    
    fig.add_annotation(
        x=0.02, y=0.98,
        xref='paper', yref='paper',
        text=f"<b>ANOMALÍA DETECTADA</b><br>Modo: {mode}<br>Timestamp: {timestamp}<br>Predicción: {prediction}",
        showarrow=False,
        font=dict(size=14, color='red'),
        bgcolor='rgba(255, 200, 200, 0.8)',
        bordercolor='red',
        borderwidth=2
    )
    
    timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
    filename = f"ANOMALIA_{mode}_{timestamp_str}.html"
    filepath = os.path.join(output_dir, filename)
    
    pyo.plot(fig, filename=filepath, auto_open=False)
    
    return filepath

def _configure_axes_for_frequency(fig, freqs, powers):
    """Configura los ejes con mejor escalado para frecuencias"""
    if len(freqs) == 0:
        return
    
    min_freq = min(freqs)
    max_freq = max(freqs)
    freq_range = max_freq - min_freq
    
    if max_freq >= 1_000_000_000:
        unit = "GHz"
        divisor = 1_000_000_000
    elif max_freq >= 1_000_000:
        unit = "MHz"
        divisor = 1_000_000
    elif max_freq >= 1_000:
        unit = "KHz"
        divisor = 1_000
    else:
        unit = "Hz"
        divisor = 1
    
    if len(freqs) <= 10:
        tickvals = freqs
        ticktext = [f"{f/divisor:.3f}" for f in freqs]
        nticks = len(freqs)
    else:
        tickvals = None
        ticktext = None
        nticks = 10
    
    fig.update_xaxes(
        gridcolor='lightgray',
        gridwidth=0.5,
        zeroline=True,
        zerolinecolor='black',
        zerolinewidth=1,
        tickmode='array' if tickvals else 'auto',
        tickvals=tickvals,
        ticktext=ticktext,
        nticks=nticks,
        title=f"Frecuencia ({unit})",
        range=[min_freq - freq_range * 0.05, max_freq + freq_range * 0.05] if freq_range > 0 else None
    )
    
    if len(powers) > 0:
        power_range = max(powers) - min(powers)
        y_margin = max(5, power_range * 0.1)
        fig.update_yaxes(
            gridcolor='lightgray',
            gridwidth=0.5,
            zeroline=True,
            zerolinecolor='black',
            zerolinewidth=1,
            range=[min(powers) - y_margin, max(powers) + y_margin]
        )
    
    if freq_range > 0:
        fig.add_annotation(
            x=0.98, y=0.02,
            xref='paper', yref='paper',
            text=f"Rango: {min_freq/divisor:.3f} - {max_freq/divisor:.3f} {unit}<br>Resolución: {len(freqs)} puntos",
            showarrow=False,
            font=dict(size=10, color='darkred'),
            bgcolor='rgba(255, 200, 200, 0.8)',
            bordercolor='darkred',
            borderwidth=1,
            align='right'
        )

def _add_anomaly_annotations(fig, freqs, powers, mode):
    """Agrega anotaciones para señales anómalas"""
    threshold = -50
    peaks = []
    
    for i in range(1, len(powers) - 1):
        if powers[i] > threshold and powers[i] > powers[i-1] and powers[i] > powers[i+1]:
            peaks.append((freqs[i], powers[i]))
    
    for i, (freq, power) in enumerate(sorted(peaks, key=lambda x: x[1], reverse=True)[:5]):
        freq_mhz = freq / 1_000_000 if freq < 1_000_000_000 else freq / 1_000_000_000
        unit = "MHz" if freq < 1_000_000_000 else "GHz"
        
        fig.add_annotation(
            x=freq,
            y=power + 3,
            text=f"🚨 {freq_mhz:.1f} {unit}<br>Potencia: {power:.1f} dBm",
            showarrow=True,
            arrowhead=2,
            arrowcolor="red",
            arrowwidth=3,
            font=dict(size=12, color="red"),
            bgcolor='rgba(255, 200, 200, 0.8)',
            bordercolor='red',
            borderwidth=1
        )

def check_and_plot_anomaly(mode: str, freqs: list, powers: list, timestamp: datetime, 
                           prediction: int, output_dir: str = "anomaly_plots") -> str:
    """
    Función principal que verifica si hay anomalía y genera el gráfico correspondiente
    
    Args:
        mode: Modo del sweep (FM, SMA, etc.)
        freqs: Lista de frecuencias en Hz
        powers: Lista de potencias en dBm
        timestamp: Timestamp del sweep
        prediction: Resultado de la predicción (-1 = anomalía, 1 = normal)
        output_dir: Directorio donde guardar los gráficos
        
    Returns:
        str: Ruta del archivo HTML generado o None si no es anomalía
    """
    if prediction == -1:
        return generate_anomaly_plot(mode, freqs, powers, timestamp, prediction, output_dir)
    else:
        return None
