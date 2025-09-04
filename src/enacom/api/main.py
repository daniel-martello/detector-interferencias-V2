from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import numpy as np
import plotly.graph_objects as go
import plotly.offline as pyo
import os
from pathlib import Path

# cargar modelo entrenado al inicio
model = joblib.load("if_model.pkl")
sma_model = joblib.load("if_model_SMA.pkl")

class Sweep(BaseModel):
    mode: str
    freqs: list[int]
    powers: list[float]
    timestamp: datetime

app = FastAPI()

@app.post("/predict")
def predict(sweep: Sweep):
    mode = sweep.mode
    arr = np.array(sweep.powers).reshape(1, -1)
    pred = handle_prediction(mode,arr)
    return {
        "mode": sweep.mode,
        "prediction": int(pred[0]),
        "timestamp": sweep.timestamp.strftime("%Y-%m-%d:%H-%M")
    }


def handle_prediction(mode, arr):
    if mode == "FM":
        return model.predict(arr)
    elif mode == "SMA":
        return sma_model.predict(arr)
    else:
        raise Exception(f"Invalid mode: {mode}")

def generate_frequency_plot(sweep: Sweep, output_dir: str = "plots") -> str:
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
        line=dict(color='blue', width=2),
        marker=dict(size=6, color='red')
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

@app.post("/generate-plot")
def generate_plot(sweep: Sweep):
    """
    Endpoint para generar y guardar gráficos de frecuencia vs potencia
    """
    try:
        filepath = generate_frequency_plot(sweep)
        return {
            "success": True,
            "message": "Gráfico generado exitosamente",
            "filepath": filepath,
            "mode": sweep.mode,
            "timestamp": sweep.timestamp.strftime("%Y-%m-%d:%H-%M")
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error al generar el gráfico: {str(e)}",
            "mode": sweep.mode,
            "timestamp": sweep.timestamp.strftime("%Y-%m-%d:%H-%M")
        }